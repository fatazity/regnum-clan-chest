// Synthetic stand-in for the game's exported symbols, used to exercise the
// LD_PRELOAD hook without starting the actual game.
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stddef.h>

struct FakeEntity { char pad[0x300]; };
static FakeEntity g_entity;
static int g_manager_dummy = 1;
static int g_load_calls = 0;
static int g_pcall_calls = 0;

extern "C" void* _ZN13EntityManager22get_singleton_instanceEv(void) {
    return &g_manager_dummy;
}
extern "C" void* _ZN13EntityManager10get_entityEPKci(void* self, const char* name, int idx) {
    (void)self; (void)idx;
    fprintf(stderr, "[fake] get_entity(%s)\n", name ? name : "(null)");
    if (name && strcmp(name, "game_core") == 0) return &g_entity;
    return NULL;
}
extern "C" int luaL_loadstring(void* L, const char* s) {
    g_load_calls++;
    fprintf(stderr, "[fake] luaL_loadstring(L=%p, source_len=%zu)\n", L, strlen(s));
    return 0;
}
extern "C" int lua_pcall(void* L, int nargs, int nresults, int errfunc) {
    g_pcall_calls++;
    fprintf(stderr, "[fake] lua_pcall(L=%p, nargs=%d, nresults=%d, errfunc=%d)\n",
            L, nargs, nresults, errfunc);
    const char* out = getenv("CLAN_CHEST_OUT_DIR");
    if (out) {
        char path[4096];
        snprintf(path, sizeof(path), "%s/clan_chest_hook_installed.txt", out);
        FILE* f = fopen(path, "w");
        if (f) { fputs("installed by fake lua_pcall\n", f); fclose(f); }
    }
    return 0;
}
extern "C" int lua_gettop(void* L) { (void)L; return 0; }
extern "C" void lua_settop(void* L, int idx) { (void)L; (void)idx; }
extern "C" const char* lua_tolstring(void* L, int idx, size_t* len) {
    (void)L; (void)idx; if (len) *len = 4; return "err";
}

extern "C" void glXSwapBuffers(void* dpy, unsigned long drawable);

int main(void) {
    // Branch 1 of the LuaEntity state-selection logic: p240 == p220.
    *(void**)((char*)&g_entity + 0x200) = (void*)0x12345678;
    *(void**)((char*)&g_entity + 0x220) = (void*)0x1111;
    *(void**)((char*)&g_entity + 0x240) = (void*)0x1111;
    *(void**)((char*)&g_entity + 0x248) = (void*)0x2222;
    *(void**)((char*)&g_entity + 0x258) = (void*)0x3333;

    glXSwapBuffers(NULL, 0);
    fprintf(stderr, "[fake] load_calls=%d pcall_calls=%d\n", g_load_calls, g_pcall_calls);
    return (g_load_calls == 1 && g_pcall_calls == 1) ? 0 : 2;
}
