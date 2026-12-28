/*
 * clan_chest_hook.cpp
 *
 * LD_PRELOAD helper for Champions of Regnum.
 *
 * The game statically links LuaJIT and its own game code.  Internal calls such
 * as ScriptManager::run_script() cannot be interposed with LD_PRELOAD, but the
 * engine exports EntityManager methods and the Lua API in its dynamic symbol
 * table.  We hook glXSwapBuffers (libGL, called once per rendered frame on the
 * main thread) and, while the client is in game:
 *
 *     1. EntityManager::get_entity("game_core", 0)
 *     2. read the client gameplay lua_State* from the LuaEntity fields using
 *        the same selection logic as LuaEntity::run_script()
 *     3. luaL_loadstring(luaL_loadstring, our hook source) + lua_pcall()
 *
 * Using the Lua C API directly avoids the engine's custom global dofile(),
 * which is replaced by ScriptManager::setup_state() with an archive-aware
 * loader.  The injected Lua source wraps ClanChest.update(dds) and dumps the
 * complete item list to JSON.
 *
 * This is a runtime hook only.  It does not modify scripts.ngz or any file the
 * client checks for integrity.
 */

#include <dlfcn.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <time.h>
#include <stdint.h>

// ---------------------------------------------------------------------------
// Configuration
// ---------------------------------------------------------------------------

/* run_with_capture.sh exports both variables with absolute paths derived from
 * its own location.  These relative fallbacks keep the library free of any
 * machine-specific paths when it is loaded manually. */
static const char *kDefaultOutDir = "data";
static const char *kDefaultHookLua = "scripts/clan_chest_hook.lua";

static const char *get_out_dir(void) {
    const char *v = getenv("CLAN_CHEST_OUT_DIR");
    return (v && *v) ? v : kDefaultOutDir;
}

static const char *get_hook_lua(void) {
    const char *v = getenv("CLAN_CHEST_HOOK_LUA");
    return (v && *v) ? v : kDefaultHookLua;
}

// ---------------------------------------------------------------------------
// Logging
// ---------------------------------------------------------------------------

static FILE *g_log = NULL;
static int g_log_tried = 0;
static volatile int g_installed = 0;
static int g_last_entity_state = -1;
static int g_logged_resolve_failure = 0;

// A tiny variadic logger without pulling in any C++ formatting.
static void logf(const char *fmt, ...) {
    if (!g_log_tried) {
        g_log_tried = 1;
        char path[4096];
        snprintf(path, sizeof(path), "%s/clan_chest_hook_native.log", get_out_dir());
        g_log = fopen(path, "a");
    }
    if (!g_log) return;

    char stamp[64];
    time_t now = time(NULL);
    struct tm tmv;
    localtime_r(&now, &tmv);
    strftime(stamp, sizeof(stamp), "%Y-%m-%d %H:%M:%S", &tmv);

    fprintf(g_log, "[%s pid=%d] ", stamp, (int)getpid());
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fputc('\n', g_log);
    fflush(g_log);
}

// ---------------------------------------------------------------------------
// Real libGL function and game symbols
// ---------------------------------------------------------------------------

typedef void (*glx_swap_t)(void *, unsigned long);
static glx_swap_t g_real_swap = NULL;

typedef void *(*em_get_singleton_t)(void);
typedef void *(*em_get_entity_t)(void *, const char *, int);

typedef int (*lua_loadstring_t)(void *, const char *);
typedef int (*lua_pcall_t)(void *, int, int, int);
typedef int (*lua_gettop_t)(void *);
typedef void (*lua_settop_t)(void *, int);
typedef const char *(*lua_tolstring_t)(void *, int, size_t *);

static em_get_singleton_t g_get_singleton = NULL;
static em_get_entity_t g_get_entity = NULL;
static lua_loadstring_t g_lua_loadstring = NULL;
static lua_pcall_t g_lua_pcall = NULL;
static lua_gettop_t g_lua_gettop = NULL;
static lua_settop_t g_lua_settop = NULL;
static lua_tolstring_t g_lua_tolstring = NULL;
static int g_resolve_tried = 0;
static int g_resolve_ok = 0;

static void resolve_libgl(void) {
    if (g_real_swap) return;
    g_real_swap = (glx_swap_t)dlsym(RTLD_NEXT, "glXSwapBuffers");
    if (!g_real_swap) {
        void *h = dlopen("libGL.so.1", RTLD_LAZY | RTLD_NOLOAD);
        if (h) {
            g_real_swap = (glx_swap_t)dlsym(h, "glXSwapBuffers");
        }
    }
}

static int resolve_game_symbols(void) {
    if (g_resolve_tried) return g_resolve_ok;
    g_resolve_tried = 1;

    g_get_singleton = (em_get_singleton_t)dlsym(
        RTLD_DEFAULT, "_ZN13EntityManager22get_singleton_instanceEv");
    g_get_entity = (em_get_entity_t)dlsym(
        RTLD_DEFAULT, "_ZN13EntityManager10get_entityEPKci");
    g_lua_loadstring = (lua_loadstring_t)dlsym(RTLD_DEFAULT, "luaL_loadstring");
    g_lua_pcall = (lua_pcall_t)dlsym(RTLD_DEFAULT, "lua_pcall");
    g_lua_gettop = (lua_gettop_t)dlsym(RTLD_DEFAULT, "lua_gettop");
    g_lua_settop = (lua_settop_t)dlsym(RTLD_DEFAULT, "lua_settop");
    g_lua_tolstring = (lua_tolstring_t)dlsym(RTLD_DEFAULT, "lua_tolstring");

    if (g_get_singleton && g_get_entity && g_lua_loadstring && g_lua_pcall &&
        g_lua_gettop && g_lua_settop && g_lua_tolstring) {
        g_resolve_ok = 1;
        logf("resolved game symbols (EntityManager + Lua C API)");
        return 1;
    }

    if (!g_logged_resolve_failure) {
        g_logged_resolve_failure = 1;
        logf("game symbols not found (singleton=%p get_entity=%p "
             "loadstring=%p pcall=%p gettop=%p settop=%p tolstring=%p); "
             "this process is probably not the game client",
             (void *)g_get_singleton, (void *)g_get_entity,
             (void *)g_lua_loadstring, (void *)g_lua_pcall,
             (void *)g_lua_gettop, (void *)g_lua_settop,
             (void *)g_lua_tolstring);
    }
    return 0;
}

// ---------------------------------------------------------------------------
// Lua source file and LuaEntity state selection
// ---------------------------------------------------------------------------

static char *read_whole_file(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    if (fseek(f, 0, SEEK_END) != 0) {
        fclose(f);
        return NULL;
    }
    long n = ftell(f);
    if (n < 0) {
        fclose(f);
        return NULL;
    }
    if (fseek(f, 0, SEEK_SET) != 0) {
        fclose(f);
        return NULL;
    }
    char *buf = (char *)malloc((size_t)n + 1);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    size_t got = fread(buf, 1, (size_t)n, f);
    fclose(f);
    buf[got] = '\0';
    return buf;
}

// LuaEntity keeps its Lua state in a small state list.  This mirrors the
// selection logic in LuaEntity::run_script / Console::execute_gameplay_command.
// The game_core entity is a LuaEntity, so its fields are at these offsets.
static void *select_lua_state(void *entity) {
    char *base = (char *)entity;
    void *p240 = *(void **)(base + 0x240);

    if (p240 == *(void **)(base + 0x220)) {
        return *(void **)(base + 0x200);
    }
    if (p240 == *(void **)(base + 0x248)) {
        void *p258 = *(void **)(base + 0x258);
        if (!p258) return NULL;
        void *u = *(void **)((char *)p258 - 8);
        if (!u) return NULL;
        return *(void **)((char *)u + 0x1F8);
    }
    if (!p240) return NULL;
    return *(void **)((char *)p240 - 8);
}

// ---------------------------------------------------------------------------
// Injection
// ---------------------------------------------------------------------------

static void check_marker(void) {
    char path[4096];
    snprintf(path, sizeof(path), "%s/clan_chest_hook_installed.txt", get_out_dir());
    if (access(path, F_OK) == 0) {
        if (!g_installed) {
            g_installed = 1;
            logf("installation marker found; hook is active, no further retries");
        }
    }
}

static void maybe_inject(void) {
    if (g_installed) return;

    static time_t last_attempt = 0;
    time_t now = time(NULL);
    if (now == last_attempt) return;
    if (last_attempt != 0 && now - last_attempt < 2) return;
    last_attempt = now;

    check_marker();
    if (g_installed) return;

    if (access(get_hook_lua(), R_OK) != 0) {
        static int warned = 0;
        if (!warned) {
            warned = 1;
            logf("hook lua file not readable: %s", get_hook_lua());
        }
        return;
    }

    if (!resolve_game_symbols()) return;

    void *em = g_get_singleton();
    if (!em) {
        logf("EntityManager singleton is null");
        return;
    }

    void *entity = g_get_entity(em, "game_core", 0);
    int entity_state = entity ? 1 : 0;
    if (entity_state != g_last_entity_state) {
        g_last_entity_state = entity_state;
        logf("game_core entity %s", entity ? "is available" : "is not available yet");
    }
    if (!entity) return;

    void *lua_state = select_lua_state(entity);
    static void *last_state = NULL;
    if (lua_state != last_state) {
        last_state = lua_state;
        logf("selected client Lua state %p", lua_state);
    }
    if (!lua_state) {
        static int warned = 0;
        if (!warned) {
            warned = 1;
            logf("could not select a Lua state from game_core yet");
        }
        return;
    }

    char *source = read_whole_file(get_hook_lua());
    if (!source) {
        static int warned = 0;
        if (!warned) {
            warned = 1;
            logf("failed to read hook lua source: %s", get_hook_lua());
        }
        return;
    }

    int top = g_lua_gettop(lua_state);
    int rc = g_lua_loadstring(lua_state, source);
    free(source);
    if (rc != 0) {
        const char *err = g_lua_tolstring(lua_state, -1, NULL);
        logf("luaL_loadstring failed (%d): %s", rc, err ? err : "(no message)");
        g_lua_settop(lua_state, top);
        return;
    }

    rc = g_lua_pcall(lua_state, 0, 0, 0);
    if (rc != 0) {
        const char *err = g_lua_tolstring(lua_state, -1, NULL);
        logf("lua_pcall failed (%d): %s", rc, err ? err : "(no message)");
        g_lua_settop(lua_state, top);
        return;
    }
    g_lua_settop(lua_state, top);

    check_marker();
    if (g_installed) {
        logf("Lua hook installed successfully");
    }
}

extern "C" void glXSwapBuffers(void *dpy, unsigned long drawable) {
    resolve_libgl();
    if (g_real_swap) {
        g_real_swap(dpy, drawable);
    }
    // Run after the swap: the frame has finished and the main thread is about
    // to return to the event loop.  This is a safe point to touch the client's
    // Lua state.
    maybe_inject();
}

__attribute__((constructor))
static void clan_chest_hook_init(void) {
    // Log once at load; this also tells us whether the launcher passed the
    // preload through to the actual game process.
    logf("clan_chest_hook.so loaded");
    logf("out_dir=%s hook_lua=%s", get_out_dir(), get_hook_lua());
}
