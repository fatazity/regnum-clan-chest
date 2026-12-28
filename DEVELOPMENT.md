# Development notes

Maintainer notes for the clan chest capture pipeline, the filter UI and the static GitHub Pages build. End users only need the pages linked in [README.md](README.md).

## Published pages

- **Clan index:** https://fatazity.github.io/regnum-clan-chest/
- **Fallen Angels:** https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
- **Current snapshot:** **Fallen Angels**, **246 items**, captured **2026-12-28 09:21 UTC**.
- **Hosting:** GitHub Pages from branch `main`, folder `/docs`.

The published pages are self-contained static HTML; no backend is involved.

## Current status

- ✅ Live capture succeeded. `data/clan_chest_capture.json` contains the complete Fallen Angels data.
- ✅ Native and Lua hook logs show a successful install and capture.
- ✅ The filter UI and static build were verified with headless Chrome, including filter counts and lazy Raw data.
- ✅ The filter page and clan index have an interface language selector (English / Español). Item data language comes from the capture, not from this selector.
- ✅ Separate language versions of one clan are separate cards and pages; each card shows an `EN` / `ES` language badge.
- ✅ The export helper copies the latest capture, derives or accepts a slug, updates the manifest and runs the build.
- ✅ GitHub Pages is enabled from `main` / `docs`.

## Repository layout

```text
regnum-clan-chest/
├── README.md
├── README.zh-TW.md
├── README.fr.md
├── README.de.md
├── README.es.md
├── DEVELOPMENT.md
├── clans.json                       # clan/language versions + site defaults
├── build.sh                         # build native/libclanchest.so
├── run_with_capture.sh              # launch the game with the preload
├── serve_web.sh                     # serve the development filter UI
├── native/
│   ├── clan_chest_hook.cpp          # LD_PRELOAD capture library
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # hook in the client Lua state
│   └── extract_item_catalog.py      # extract item text from data5.sdb
├── tools/
│   ├── build_site.py                # generate docs/ single HTML + index
│   └── export_clan.py               # export a capture as a clan/language page + build
├── web/
│   ├── index.html                   # dev/filter template
│   ├── app.js
│   ├── index_i18n.js                # clan index interface language switch
│   ├── locales.js                   # interface strings (en, es)
│   └── style.css
├── data/
│   ├── clan_chest_capture.json      # latest capture
│   ├── clans/
│   │   └── fallen-angels.json       # Fallen Angels capture
│   ├── sample_capture.json          # mock sample
│   └── item_catalog.json
├── docs/                            # GitHub Pages output
│   ├── index.html
│   ├── fallen-angels.html
│   └── .nojekyll
└── tests/
    ├── test_hook.lua
    ├── fake_game.cpp
    ├── dummy_glx.c
    ├── dummy_main.c
    ├── fallen-angels-screenshot.png
    └── index-screenshot.png
```

## Local viewing

The generated page can be opened directly from the repository:

```text
docs/fallen-angels.html
```

No server is required. CSS, JavaScript and all item records are embedded in that single file.

For the development UI, run from the repository root:

```sh
./serve_web.sh
# open http://127.0.0.1:8765/web/
```

The development UI keeps the Load JSON / Reload capture / Sample data / Auto reload controls; these are hidden in the published single HTML.

## Capture

**Maintainer-only:** the capture tool launches the game client with a preload library. It is not needed to view the published pages.

From the repository root:

```sh
./run_with_capture.sh
```

Log in to the game and **open the Clan Chest**; this overwrites:

```text
data/clan_chest_capture.json
```

Test against a secondary installation:

```sh
GAME_DIR=/path/to/regnum2 ./run_with_capture.sh
```

The wrapper starts `rolauncher` from `GAME_DIR` (default `$HOME/regnum` is used when `GAME_DIR` is not set) with the preload chain. It exports `CLAN_CHEST_OUT_DIR` (default `data/`) and `CLAN_CHEST_HOOK_LUA` (the repository's hook script) for the preload library.

Pipeline:

1. `run_with_capture.sh` adds `native/libclanchest.so` to `LD_PRELOAD` and preserves existing `LD_PRELOAD` entries.
2. The library hooks `glXSwapBuffers`; after the frame it gets the `game_core` entity and the client gameplay `lua_State*`.
3. It loads `scripts/clan_chest_hook.lua` with the exported Lua C API (`luaL_loadstring` / `lua_pcall`).
4. The Lua hook wraps `ClanChest.update(dds)`: it lets the official update fill the global `ClanChestItems`, then serializes the full array to JSON.

`ClanChestItems` entries are the full tables produced by `unpack_inventory_item()` (name, quality, material, subcategory, modifiers, required classes/level/subclass, weight, durability, values, and more), not just the icons shown by the UI.

> The wrapper intentionally starts `rolauncher` directly instead of calling the game's `launch.sh`, so the capture test is isolated. If you rely on a custom launch flow (backup/promote, etc.), integrate it separately.

### Capture notes

- This is runtime instrumentation that injects into the client process; it does not modify game files, but it may still be considered client modification by anti-cheat or the terms of service. Assess the account risk yourself and test on a secondary installation first.
- The capture relies on the current client binary's exported symbols and `LuaEntity` offsets; a game update may require re-checking them.
- Three items in the current capture have the game's fallback string `[err][item_quality][-1]` as their quality; the static build removes it.
- A few modifiers are not in the text tables (`2_9`, `14_27`, category 30, etc.). The web labels them as `Normal Protection` and `Armor Set`; category 30 item flags are not shown as stats but remain in Raw data.
- In the current capture, `meta.language` is an empty table; the static build removes it.
- The build also drops the unused legacy `category_name` field, which contained text-manager error strings.
- The item text language is the language selected in the game client at login. The export helper records that version's language and uses it as the default interface language; game item text is not translated by the site.

## Build the GitHub Pages site

### Build everything

From the repository root:

```sh
python3 tools/build_site.py
```

Output:

```text
docs/
├── index.html              # clan index
├── fallen-angels.html      # single self-contained page (CSS + JS + full data)
└── .nojekyll
```

- `docs/fallen-angels.html` is about 1.0 MiB because all 246 item records are embedded.
- CSS, JavaScript, interface locale data and item data are inline; no JSON fetch and no server required.
- It works when opened via `file://` and when deployed to GitHub Pages.
- Raw data for each item is generated when its `<details>` is opened, so the initial DOM stays small.

### Export another clan or language version

**Recommended flow:**

1. Start the game with the interface language you want for the data, open the Clan Chest, and let the capture finish. This writes `data/clan_chest_capture.json`. The item names and other game text are whatever the client language is; do not translate them.
2. From the repository root, run:

   ```sh
   python3 tools/export_clan.py --name "Fallen Angels" --lang es
   ```

   The helper:
   - copies the latest capture to `data/clans/<slug>.json`;
   - adds or updates a `clans.json` entry with `name`, `lang` and `source`;
   - runs `tools/build_site.py` unless `--no-build` is used.

   `--slug` is optional. The helper derives one from the clan name; if that name already exists in another language, it uses `<name-slug>-<lang>`, for example `fallen-angels-es`. Pass `--slug fallen-angels-es` if you want to choose the URL explicitly.
3. Review `docs/<slug>.html` and `docs/index.html`.
4. Commit and push the data, `clans.json` and `docs/`. GitHub Pages publishes automatically.

You do not manually rename or copy the generated HTML. The build writes `docs/<slug>.html` and updates the clan index from the manifest.

- Each capture overwrites `data/clan_chest_capture.json`. Run the export helper after every capture before starting the next game-language capture; the helper saves the version under `data/clans/<slug>.json`.
- Re-exporting the same clan in the same language updates the same entry and slug.
- A second language of the same clan becomes a separate card and page. For example, English uses `fallen-angels` and Spanish can use `fallen-angels-es`; each card has a language badge (`EN` / `ES`).
- If `--slug` is omitted, the first version of a name uses the name-derived slug and later language versions get the `-<lang>` suffix. Pass `--slug` when you want to choose the URL explicitly.
- `--lang` must be an interface language supported by `web/locales.js` (`en` and `es` currently). It sets the page's default interface language; visitors can switch interface labels without changing the data.
- `default_lang` in `clans.json` sets the clan index's default interface language.
- The clan index title follows the active interface locale's `site_title` in `web/locales.js`; `site_title` in `clans.json` is the fallback when a locale does not define one.
- To add another interface language, add a locale object in `web/locales.js`. The low-level build also accepts a data `lang` without a matching UI locale, but prints a warning and falls back to the site default for interface text.

Manual alternative: copy `data/clan_chest_capture.json` to `data/clans/<slug>.json`, then add or update an entry like this in `clans.json`:

```json
{
  "slug": "fallen-angels-es",
  "name": "Fallen Angels",
  "lang": "es",
  "source": "data/clans/fallen-angels-es.json"
}
```

Then run `python3 tools/build_site.py`. The result is the same; the helper just names and registers the files for you.

The build script verifies that an `items` array exists and refuses `meta.sample = true`, so mock data cannot be published as a clan.

### GitHub Pages configuration

1. Push this repo to GitHub.
2. Repo → **Settings → Pages**.
3. Build and deployment → Source: **Deploy from a branch**.
4. Select branch `main` (or the default branch) and folder **`/docs`**.
5. After saving, the site URL is:

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   The root serves `docs/index.html`; the Fallen Angels page is at `docs/fallen-angels.html`.

> If you want the root to show Fallen Angels directly, copy `docs/fallen-angels.html` over `docs/index.html`, or change the index to your preferred entry page. The default is a clan index so you can add more clans later.

Public note: publishing to public GitHub Pages makes the clan chest data public. In this Fallen Angels capture, `mail_sender`, `mail_subject`, `mail_content`, `original_owner` and similar fields are empty; still confirm that the clan is happy to have this data public.

## Filter web source

- `web/index.html`, `web/app.js`, `web/style.css`: shared development source; also the template for the static build.
- `web/locales.js`: interface strings for English and Español. Add a locale object here to support another interface language.
- `web/index_i18n.js`: interface language switching for the generated clan index.
- `tools/build_site.py`: combines `web/` and per-clan JSON into a single HTML and generates `docs/index.html`.
- `tools/export_clan.py`: copies a capture, records `name` / `lang` / `slug` in the manifest, and runs the build.
- `clans.json`: clan/language versions, `default_lang`, and source paths.
- `docs/`: build output for GitHub Pages.
- `data/clans/fallen-angels.json`: raw Fallen Angels capture (source for the static build).
- `data/clan_chest_capture.json`: latest raw capture.
- `data/sample_capture.json`: mock sample (10 items) for the development UI.
- `data/item_catalog.json`: 5,758 item text entries extracted from `data5.sdb`, useful for checking names/descriptions/stat labels.

## Verification

- `luajit tests/test_hook.lua` (with `CLAN_CHEST_OUT_DIR` set): mock `ClanChest.update` / `ClanChestItems`; checks JSON, quality/material/rarity, modifier names and the marker.
- `tests/fake_game`: synthetic `EntityManager` / Lua API symbols and fake entity fields; checks preload symbol resolution, lua_State selection, hook loading and marker stop.
- Live game: Fallen Angels 246 items captured; native and Lua logs OK.
- `node --check` on `web/app.js`, `web/locales.js` and `web/index_i18n.js`; `python3 -m py_compile` on the tools.
- Headless Chrome opened `docs/fallen-angels.html` via `file://`: title, Source, UTC capture time, 246 items, filter counts and lazy Raw data all work.
- Headless Chrome switched the filter page from English to Español: interface labels, page title, H1, data-meta labels and generated card labels changed, while the item data language stayed as captured. The Legendary filter still returned 11 items after the switch.
- Headless Chrome switched the clan index language and verified its page title, brand heading, subtitle, card metadata, footer and labels.
- A two-entry test manifest (`en` and `es` entries for the same clan) produced two cards with `EN` / `ES` badges; the Spanish entry's page defaulted to Español and kept its own language setting while allowing the interface toggle.
- The export helper was tested on a temporary repository copy: a new Spanish card derived `fallen-angels-es`, re-exporting updated it without duplicating, new clans derived `clan-dorado` / `clan-dorado-en`, and unsupported languages and conflicting explicit slugs were rejected.
- Headless Chrome opened `web/` via HTTP and confirmed the dev fetch flow still works.

Test commands:

```sh
mkdir -p /tmp/clan_chest_test
CLAN_CHEST_OUT_DIR=/tmp/clan_chest_test luajit tests/test_hook.lua

mkdir -p /tmp/clan_chest_fake
CLAN_CHEST_OUT_DIR=/tmp/clan_chest_fake \
CLAN_CHEST_HOOK_LUA="$PWD/scripts/clan_chest_hook.lua" \
LD_PRELOAD="$PWD/native/libclanchest.so" \
tests/fake_game
```

### Rebuilding test fixtures

```sh
gcc -shared -fPIC -o tests/libdummyglx.so tests/dummy_glx.c
gcc -o tests/dummy_main tests/dummy_main.c -Ltests -ldummyglx -Wl,-rpath,'$ORIGIN'
g++ -rdynamic -o tests/fake_game tests/fake_game.cpp -Ltests -ldummyglx -Wl,-rpath,'$ORIGIN'
```

`tests/fake_game` must export its fake symbols (`-rdynamic`) so the preload library can resolve them.

### Manual rebuild / checks

```sh
# Rebuild the single HTML
python3 tools/build_site.py

# Or rebuild the native preload first
./build.sh

# Open the development version
./serve_web.sh
# http://127.0.0.1:8765/web/

# Check the current capture
python3 - <<'EOF'
import json
d=json.load(open('data/clan_chest_capture.json'))
print(len(d['items']), 'items', d['meta'])
EOF
```

## Why not other methods

- **Modify `scripts.ngz`**: the client's ResourceManager checks local resources against the server list and re-downloads anything that differs.
- **OCR + hover**: requires moving the mouse from cell to cell, slow and automation; this project reads the client Lua state directly.
- **In-game console**: the game has a built-in console, but its toggle key is not in the current bindable settings list; this hook does not depend on it.

## If a future game update breaks capture

Check two logs first:

```text
data/clan_chest_hook_native.log
data/clan_chest_hook_lua.log
```

| Symptom | Direction |
|---|---|
| native log only has the launcher pid | `rolauncher` did not pass `LD_PRELOAD` to the actual game process |
| no `game_core entity is available` | not logged in yet, or the `game_core` entity state/name changed |
| `selected client Lua state` but no installation marker | the selected state has no `ClanChest`, or UI scripts are not loaded yet |
| marker exists but no capture | the Clan Chest has not been opened, or `ClanChest.update` was not triggered |
| game crashes | use the original launcher first, then try a secondary installation; keep the native log |

## Risks and limitations

- Runtime client instrumentation may be disallowed by anti-cheat or the terms of service; assess the risk yourself and test on a secondary installation first.
- The hook relies on the current client binary's exported symbols and `LuaEntity` offsets; it may need re-checking after a game update.
- Each `ClanChest.update` overwrites the same capture JSON; there is no history. Add versioned copies if you need history.
- `data/sample_capture.json` is mock data; `tools/build_site.py` refuses to publish data with `meta.sample = true`.
- Before making a public GitHub Pages site, confirm that the clan agrees to publicize the chest contents; the personal fields (mail/owner) in this capture are empty.

## Last live capture log excerpt

```text
[... pid=257633] clan_chest_hook.so loaded
[... pid=257633] resolved game symbols (EntityManager + Lua C API)
[... pid=257633] game_core entity is available
[... pid=257633] selected client Lua state 0x7769b40b9380
[... pid=257633] installation marker found; hook is active, no further retries
[... pid=257633] Lua hook installed successfully
```

```text
2026-12-28 17:15:21 installed runtime hook on ClanChest.update
2026-12-28 17:17:37 captured 246 item(s) -> .../data/clan_chest_capture.json
2026-12-28 17:21:19 captured 246 item(s) -> .../data/clan_chest_capture.json
```

## README translations

`README.md` is the English source of truth and is written for end users. The Traditional Chinese, French, German and Spanish README files mirror its user-facing content; keep them in sync when the published-page description changes. These development notes are English-only.

The README languages and the filter interface languages are separate. Interface languages live in `web/locales.js`; README translations live in `README.<locale>.md`.
