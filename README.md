**English** | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md)

# Clan Chest Capture + Filter Web

A capture tool for **Champions of Regnum** clan chests and an English filter site that can be published to **GitHub Pages**.

- No OCR and no item-by-item hovering.
- No changes to `scripts.ngz`; uses a client runtime hook.
- One clan per page, fully self-contained HTML (data, CSS and JS inline). No backend required.
- Current data: **Fallen Angels**, 246 items (captured 2026-12-28 09:21 UTC).

![Fallen Angels clan chest page](tests/fallen-angels-screenshot.png)

---

## Status

- ✅ Live capture succeeded. `data/clan_chest_capture.json` contains the complete Fallen Angels 246-item data.
- ✅ `data/clan_chest_hook_native.log` shows `game_core entity is available`, `selected client Lua state ...` and `Lua hook installed successfully`.
- ✅ `data/clan_chest_hook_lua.log` shows the hook installed and 246 items captured when the chest was opened.
- ✅ The English filter web is done; `web/` is the development version and `docs/` is the publishable single-HTML static version.
- ✅ GitHub Pages output generated: `docs/index.html`, `docs/fallen-angels.html`, `docs/.nojekyll`.
- ✅ Headless Chrome verified the single HTML opened via `file://`: filters, search, sorting and lazy-loading Raw data work.
- ✅ GitHub Pages: https://fatazity.github.io/regnum-clan-chest/ (repo: `fatazity/regnum-clan-chest`).

---

## View the result

### Single HTML (no backend)

Open:

```text
docs/fallen-angels.html
```

Or after deployment:

```text
https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
```

`docs/index.html` is the clan index and can later link to other clan pages.

### Development version (local server)

```sh
cd /path/to/regnum-clan-chest
./serve_web.sh
# open http://127.0.0.1:8765/web/
```

The development version keeps the Load JSON / Reload capture / Sample data / Auto reload tools; these are hidden in the published single HTML.

---

## Capture again (requires the game)

```sh
cd /path/to/regnum-clan-chest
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

Pipeline:

1. `run_with_capture.sh` adds `native/libclanchest.so` to `LD_PRELOAD` (keeping the existing `regnum-hideproc.so`).
2. The library hooks `glXSwapBuffers`; after the frame it gets the `game_core` entity and the client gameplay `lua_State*`.
3. It loads `scripts/clan_chest_hook.lua` with the exported Lua C API (`luaL_loadstring` / `lua_pcall`).
4. The Lua hook wraps `ClanChest.update(dds)`: it lets the official update fill the global `ClanChestItems`, then serializes the full array to JSON.

`ClanChestItems` entries are the full tables produced by `unpack_inventory_item()` (name, quality, material, subcategory, modifiers, required classes/level/subclass, weight, durability, values, and more), not just the icons shown by the UI.

> `run_with_capture.sh` intentionally skips the backup/promote flow from your original `launch.sh` so the capture test is isolated. If you want that flow, integrate it separately.

### Capture notes

- This is runtime instrumentation that injects into the client process; it does not modify game files, but it may still be considered client modification by anti-cheat or the terms of service. Assess the account risk yourself and test on `regnum2` first.
- The capture relies on the current client binary's exported symbols and `LuaEntity` offsets; a game update may require re-checking them.
- Three items in the capture have the game's fallback string `[err][item_quality][-1]` as their quality; the static build removes it.
- A few modifiers are not in the text tables (`2_9`, `14_27`, category 30, etc.). The web labels them as `Normal Protection` and `Armor Set`; category 30 item flags are not shown as stats but remain in Raw data.
- In the current capture, `meta.language` is an empty table; the static build removes it.

---

## Build the GitHub Pages site

### Build everything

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
- CSS, JavaScript and item data are inline; no JSON fetch and no server required.
- It works when opened via `file://` and when deployed to GitHub Pages.
- Raw data for each item is generated when its `<details>` is opened, so the initial DOM stays small.

### Add or update another clan

1. Capture once to produce `data/clan_chest_capture.json`.
2. Copy it to the per-clan file:

   ```sh
   cp data/clan_chest_capture.json data/clans/fallen-angels.json
   ```

   Other clans can use `data/clans/<slug>.json`.

3. Add an entry to `clans.json`:

   ```json
   {
     "slug": "fallen-angels",
     "name": "Fallen Angels",
     "source": "data/clans/fallen-angels.json"
   }
   ```

   - `slug` becomes the file name, e.g. `docs/fallen-angels.html`.
   - `name` is the clan name shown on the page.
   - `source` is relative to `clans.json`.

4. Rebuild:

   ```sh
   python3 tools/build_site.py
   ```

5. Commit and push `docs/`.

The build script verifies that an `items` array exists and refuses `meta.sample = true`, so mock data cannot be published as a clan.

### GitHub Pages configuration

1. Push this repo to GitHub.
2. Repo → **Settings → Pages**.
3. Build and deployment → Source: **Deploy from a branch**.
4. Select branch `main` (or your default branch) and folder **`/docs`**.
5. After saving, the site URL is:

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   The root serves `docs/index.html`; the Fallen Angels page is at `docs/fallen-angels.html`.

> If you want the root to show Fallen Angels directly, copy `docs/fallen-angels.html` over `docs/index.html`, or change the index to your preferred entry page. The default is a clan index so you can add more clans later.

Public note: publishing to public GitHub Pages makes the clan chest data public. In this Fallen Angels capture, `mail_sender`, `mail_subject`, `mail_content`, `original_owner` and similar fields are empty; still confirm that the clan is happy to have this data public.

---

## Filter features (English UI)

- Search: name, description, stats, class, material, template/instance ID (multiple keywords separated by spaces; all must match)
- Category, Quality, Rarity, Material
- Item level Min/Max
- Usability: usable by class, subclass, my level (items that only list a subclass are mapped back to the parent class, e.g. Barbarian → Warrior)
- Stat + Minimum stat value
- Sort: name, item level, required level, quality, rarity, count
- Each card: rarity/quality badges, requirements, weight (kg), range, durability, attack speed (Ultra fast … Ultra slow), stackable/equipable, modifiers
- Raw data can be expanded to view the full JSON
- Static pages are English and use UTC times; crafting quality and kind rarity are shown separately

Verified filter counts (Fallen Angels, 246 items):

| Filter | Result |
|---|---:|
| Rarity = Legendary | 11 |
| Class = Warrior, My level = 60 | 117 |
| Stat = Critical chance, Min = 30 | 18 |
| Rarity = Magical, Category = Hammers | 6 |
| Search = staff | 37 |

---

## Filter web source

- `web/index.html`, `web/app.js`, `web/style.css`: shared development source; also the template for the static build.
- `tools/build_site.py`: combines `web/` and per-clan JSON into a single HTML and generates `docs/index.html`.
- `clans.json`: clan list.
- `docs/`: build output for GitHub Pages.
- `data/clans/fallen-angels.json`: raw Fallen Angels capture (source for the static build).
- `data/clan_chest_capture.json`: latest raw capture.
- `data/sample_capture.json`: mock sample (10 items) for the development UI.
- `data/item_catalog.json`: 5,758 item text entries extracted from `data5.sdb`, useful for checking names/descriptions/stat labels.

---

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

---

## Verification

- `luajit tests/test_hook.lua`: mock `ClanChest.update` / `ClanChestItems`; checks JSON, quality/material/rarity, modifier names and the marker.
- `tests/fake_game`: synthetic `EntityManager` / Lua API symbols and fake entity fields; checks preload symbol resolution, lua_State selection, hook loading and marker stop.
- Live game: Fallen Angels 246 items captured; native and Lua logs OK.
- `node --check web/app.js` and `python3 -m py_compile tools/build_site.py`.
- Headless Chrome opened `docs/fallen-angels.html` via `file://`: title, Source, UTC capture time, 246 items, filter counts and lazy Raw data all work.
- Headless Chrome opened `web/` via HTTP and confirmed the dev fetch flow still works.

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

---

## File structure

```text
clan-chest/
├── README.md
├── README.zh-TW.md
├── README.fr.md
├── README.de.md
├── README.es.md
├── clans.json                       # clan list (used by static build)
├── build.sh                         # build native/libclanchest.so
├── run_with_capture.sh              # launch game with preload
├── serve_web.sh                     # serve the development filter UI
├── native/
│   ├── clan_chest_hook.cpp          # LD_PRELOAD capture library
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # hook in the client Lua state
│   └── extract_item_catalog.py      # extract item text from data5.sdb
├── tools/
│   └── build_site.py                # generate docs/ single HTML + index
├── web/
│   ├── index.html                   # dev/filter template (English)
│   ├── app.js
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
    ├── fallen-angels-screenshot.png
    └── index-screenshot.png
```

---

## Why not other methods

- **Modify `scripts.ngz`**: the client's ResourceManager checks local resources against the server list and re-downloads anything that differs.
- **OCR + hover**: requires moving the mouse from cell to cell, slow and automation; this project reads the client Lua state directly.
- **In-game console**: the game has a built-in console, but its toggle key is not in the current bindable settings list; this hook does not depend on it.

---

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
| game crashes | use the original launcher first, then try `GAME_DIR=/path/to/regnum2`; keep the native log |

---

## Risks and limitations

- Runtime client instrumentation may be disallowed by anti-cheat or the terms of service; assess the risk yourself and test with `regnum2` first.
- The hook relies on the current client binary's exported symbols and `LuaEntity` offsets; it may need re-checking after a game update.
- Each `ClanChest.update` overwrites the same capture JSON; there is no history. Add versioned copies if you need history.
- `data/sample_capture.json` is mock data; `tools/build_site.py` refuses to publish data with `meta.sample = true`.
- Before making a public GitHub Pages site, confirm that the clan agrees to publicize the chest contents; the personal fields (mail/owner) in this capture are empty.
