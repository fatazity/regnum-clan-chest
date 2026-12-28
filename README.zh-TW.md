[English](README.md) | **繁體中文** | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md)

> 本 README 為翻譯版本；以 [English README](README.md) 為主版本。

# Clan Chest Capture + Filter Web

**Champions of Regnum** 的氏族寶箱（Clan Chest）擷取器，以及可發佈到 **GitHub Pages** 的英文 filter 靜態頁。

- 不用 OCR、不用逐格 hover。
- 不改 `scripts.ngz`；走 client runtime hook。
- 結果是一頁一個氏族、完全自包含的 HTML（資料、CSS、JS 全部內嵌），不需要後端。
- 目前資料：**Fallen Angels**，246 件物品（擷取時間 2026-12-28 09:21 UTC）。

![Fallen Angels clan chest page](tests/fallen-angels-screenshot.png)

---

## 目前狀態

- ✅ Live 擷取已成功。`data/clan_chest_capture.json` 是 Fallen Angels 的完整 246 件資料。
- ✅ `data/clan_chest_hook_native.log` 顯示：`game_core entity is available`、`selected client Lua state ...`、`Lua hook installed successfully`。
- ✅ `data/clan_chest_hook_lua.log` 顯示 hook installed，並在開啟寶箱時 captured 246 items。
- ✅ 英文 filter web 已完成；`web/` 是開發版，`docs/` 是可發佈的單一 HTML 靜態版。
- ✅ 已產生 GitHub Pages 輸出：`docs/index.html`、`docs/fallen-angels.html`、`docs/.nojekyll`。
- ✅ 已用 headless Chrome 驗證直接開 `file://` 的單一 HTML，不需要 server；filter 搜尋/篩選/排序與 Raw data 延遲載入都正常。
- ✅ GitHub Pages：https://fatazity.github.io/regnum-clan-chest/ （repo：`fatazity/regnum-clan-chest`）。

---

## 立即查看結果

### 單一 HTML（不用後端）

直接打開：

```text
docs/fallen-angels.html
```

或直接部署後開：

```text
https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
```

`docs/index.html` 是氏族首頁（clan index），可以之後放不同 clan 的連結。

### 開發版（需要本機 server）

```sh
cd /path/to/regnum-clan-chest
./serve_web.sh
# 開 http://127.0.0.1:8765/web/
```

開發版保留「Load JSON / Reload capture / Sample data / Auto reload」等工具；這些在發佈用的單一 HTML 裡會被隱藏。

---

## 重新擷取（需要遊戲）

```sh
cd /path/to/regnum-clan-chest
./run_with_capture.sh
```

登入遊戲、**打開氏族寶箱**，就會覆寫：

```text
data/clan_chest_capture.json
```

次要安裝測試：

```sh
GAME_DIR=/path/to/regnum2 ./run_with_capture.sh
```

pipeline：

1. `run_with_capture.sh` 將 `native/libclanchest.so` 加進 `LD_PRELOAD`（保留原本的 `regnum-hideproc.so`）。
2. 攔截 `glXSwapBuffers`，在 frame 結束後取得 `game_core` entity 與 client gameplay 的 `lua_State*`。
3. 用遊戲匯出的 Lua C API（`luaL_loadstring` / `lua_pcall`）載入 `scripts/clan_chest_hook.lua`。
4. Lua hook 包住 `ClanChest.update(dds)`：先讓官方 update 填好全域 `ClanChestItems`，再把完整陣列序列化為 JSON。

原本 `ClanChest.update` 收到的 `ClanChestItems` 每個 item 都是 `unpack_inventory_item()` 的完整 table，包含 name、quality、material、subcategory、modifiers、required classes/level/subclass、重量、耐久、數值等；不是只有 UI 用的 icon。

> `run_with_capture.sh` 為了專心測試擷取，沒有跑你原本 `launch.sh` 裡的備份／promote 流程。要整合可以再處理。

### 擷取相關注意

- 這是 runtime instrumentation，會注入 client process；不像改檔案一樣留痕，但仍可能被反外掛或服務條款視為 client 修改。請自行評估帳號風險，可先用 `regnum2` 測試。
- 依賴目前 client binary 的 exported symbols 與 `LuaEntity` 欄位 offset；遊戲更新後可能需要重新確認。
- 擷取檔的 `quality_name` 有 3 件是遊戲 lookup 的 fallback 字串（`[err][item_quality][-1]`），發佈 static site 時 build script 會清掉。
- 少數 modifier 不在文字表（`2_9`、`14_27`、category 30 等）：web 已用遊戲常數標成 `Normal Protection`、`Armor Set`，category 30 的物品內部旗標不當作屬性顯示，原始資料仍保留在 Raw data。
- `data/clan_chest_capture.json` 目前在 `meta.language` 會是空 table，實際發佈時 build script 會移除這個不必要欄位。

---

## 建立 GitHub Pages 靜態版

### 一次 build

```sh
python3 tools/build_site.py
```

輸出：

```text
docs/
├── index.html              # clan index
├── fallen-angels.html      # 單一自包含頁面（CSS + JS + 完整資料）
└── .nojekyll
```

- `docs/fallen-angels.html` 約 1.0 MiB，因為完整 246 件資料都內嵌在頁面裡。
- CSS、JavaScript、item data 全部內嵌；不需要 JSON fetch、不需要 server。
- 直接 `file://` 開也能用；部署到 GitHub Pages 也可用。
- 每張 item 的 Raw data 會延遲到點開 `<details>` 時才產生，避免初始 DOM 過大。

### 新增／更新其他 clan

1. 擷取一次，得到 `data/clan_chest_capture.json`。
2. 複製到 per-clan 檔案：

   ```sh
   cp data/clan_chest_capture.json data/clans/fallen-angels.json
   ```

   之後其他 clan 可以用 `data/clans/<slug>.json`。

3. 在 `clans.json` 加一條：

   ```json
   {
     "slug": "fallen-angels",
     "name": "Fallen Angels",
     "source": "data/clans/fallen-angels.json"
   }
   ```

   - `slug` 會變成檔名，例如 `docs/fallen-angels.html`。
   - `name` 是頁面上顯示的氏族名稱。
   - `source` 相對 `clans.json` 的位置。

4. 重新產生：

   ```sh
   python3 tools/build_site.py
   ```

5. Commit / push `docs/`。

build script 會檢查 `items` 陣列存在，並拒絕 `meta.sample = true` 的範例資料，避免把 mock 當成真實 clan 發佈。

### GitHub Pages 設定

1. 把這個 repo push 到 GitHub。
2. Repo → **Settings → Pages**。
3. Build and deployment → Source：**Deploy from a branch**。
4. Branch 選 `main`（或你的預設分支），資料夾選 **`/docs`**。
5. 儲存後網址通常是：

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   首頁是 `docs/index.html`；Fallen Angels 在 `docs/fallen-angels.html`。

> 如果只想讓首頁直接顯示 Fallen Angels，可以把 `docs/fallen-angels.html` 另存成 `docs/index.html`，或把 index 改成你的入口頁。現在預設是 clan index，方便之後增加其他氏族。

公開注意：放到公開的 GitHub Pages 就等於把該氏族寶箱物品資料公開。這次 Fallen Angels capture 的 `mail_sender`、`mail_subject`、`mail_content`、`original_owner` 等欄位都是空的；但公開前仍請確認你願意公開這份氏族資料。

---

## Filter 功能（英文 UI）

- Search：名稱、描述、屬性、職業、材質、template/instance ID（多關鍵字空白分隔，全部符合）
- Category、Quality、Rarity、Material
- Item level Min/Max
- Usability：Usable by class、Subclass、My level（會把只列 subclass 的物品反推回父職業；例如 Barbarian → Warrior）
- Stat + Minimum stat value
- Sort：名稱、物品等級、需求等級、Quality、Rarity、數量
- 每張卡片：rarity/quality badge、需求、重量（kg）、射程、耐久、Attack speed（Ultra fast…Ultra slow）、stackable/equipable、modifiers
- Raw data 可展開看完整 JSON
- 靜態頁面為英文、UTC 時間；品質（crafting quality）與稀有度（kind rarity）分開顯示

已驗證的 filter 數字（Fallen Angels 246 件）：

| Filter | Result |
|---|---:|
| Rarity = Legendary | 11 |
| Class = Warrior、My level = 60 | 117 |
| Stat = Critical chance、Min = 30 | 18 |
| Rarity = Magical、Category = Hammers | 6 |
| Search = staff | 37 |

---

## Filter web 原始碼

- `web/index.html`、`web/app.js`、`web/style.css`：共用開發版原始碼，也是 static build 的 template。
- `tools/build_site.py`：把 `web/` 與 per-clan JSON 合成單一 HTML，並產生 `docs/index.html`。
- `clans.json`：氏族清單。
- `docs/`：build 產物，給 GitHub Pages。
- `data/clans/fallen-angels.json`：Fallen Angels 的原始擷取資料（static build 的 source）。
- `data/clan_chest_capture.json`：最近一次擷取的原始檔。
- `data/sample_capture.json`：mock 範例（10 件），給開發版 UI 測試。
- `data/item_catalog.json`：從 `data5.sdb` 抽出的 5758 個物品文字表，僅供查名稱/描述/屬性標籤參考。

---

## 上一次 live 擷取的 log 摘要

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

## 已做的驗證

- `luajit tests/test_hook.lua`：mock `ClanChest.update` / `ClanChestItems`，確認 JSON、品質/材質/稀有度、modifier 名稱、marker。
- `tests/fake_game`：合成 `EntityManager` / Lua API 符號和假 entity 欄位，確認 preload 能解析符號、選到正確 lua_State、載入 hook、marker 後停止重試。
- Live game：Fallen Angels 246 件成功擷取，native/lua log 都正常。
- `node --check web/app.js` 與 `python3 -m py_compile tools/build_site.py`。
- Headless Chrome 直接開 `docs/fallen-angels.html`（`file://`）：
  - 標題、Source、UTC 擷取時間、246 件、filter counts、Raw data 延遲載入都正常。
- Headless Chrome 開 `web/`（HTTP）確認 dev fetch 流程仍正常。

### 手動重建 / 檢查

```sh
# 重新 build 單一 HTML
python3 tools/build_site.py

# 或先重新 build native preload
./build.sh

# 開啟 dev 版
./serve_web.sh
# http://127.0.0.1:8765/web/

# 看目前的擷取資料
python3 - <<'EOF'
import json
d=json.load(open('data/clan_chest_capture.json'))
print(len(d['items']), 'items', d['meta'])
EOF
```

---

## 檔案結構

```text
clan-chest/
├── README.md
├── clans.json                       # 氏族清單（static build 用）
├── build.sh                         # 編譯 native/libclanchest.so
├── run_with_capture.sh              # 用 preload 啟動遊戲
├── serve_web.sh                     # 開 dev 版 filter http server
├── native/
│   ├── clan_chest_hook.cpp          # LD_PRELOAD 擷取器
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # client Lua state 裡的 hook
│   └── extract_item_catalog.py      # 從 data5.sdb 抽物品文字表
├── tools/
│   └── build_site.py                # 產生 docs/ 單一 HTML + index
├── web/
│   ├── index.html                   # dev/filter template（英文）
│   ├── app.js
│   └── style.css
├── data/
│   ├── clan_chest_capture.json      # 最近一次擷取
│   ├── clans/
│   │   └── fallen-angels.json       # Fallen Angels 的擷取資料
│   ├── sample_capture.json          # mock 範例
│   └── item_catalog.json
├── docs/                            # GitHub Pages 輸出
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

## 為什麼不是其他方法

- **改 `scripts.ngz`**：client 的 ResourceManager 會比對伺服器端資源清單，內容不同就被重新下載覆蓋。
- **OCR + hover**：需要逐格模擬滑鼠，速度慢且是自動化操作；這次直接從 client Lua state 攔截。
- **遊戲 console**：遊戲確實有內建 console，但它的 toggle 鍵不在目前可綁定的設定清單裡；這次的 hook 不依賴 console。

---

## 若之後遊戲更新導致擷取失敗

先看兩個 log：

```text
data/clan_chest_hook_native.log
data/clan_chest_hook_lua.log
```

| 現象 | 方向 |
|---|---|
| native log 只有 launcher pid | `rolauncher` 沒把 `LD_PRELOAD` 傳給真正的 game process |
| 沒有 `game_core entity is available` | 尚未登入，或 `game_core` entity 狀態／名稱改變 |
| 有 `selected client Lua state` 但沒有 installation marker | 選到的 state 裡沒有 `ClanChest`，或 UI scripts 尚未載入 |
| marker 出現但沒有 capture | 還沒打開氏族寶箱，或這次沒有觸發 `ClanChest.update` |
| 遊戲 crash | 先用原本啟動方式，再考慮 `GAME_DIR=/path/to/regnum2`；保留 native log |

---

## 風險與限制

- Runtime client instrumentation 可能被反外掛／服務條款視為不允許；請自行評估，建議先用 `regnum2` 測試。
- 依賴目前 client binary 的 exported symbols 與 `LuaEntity` 欄位 offset；遊戲更新後可能要重新確認。
- 每次 `ClanChest.update` 會覆寫同一個 capture JSON，沒有保留歷史版本；要歷史可以另外加。
- `data/sample_capture.json` 是 mock 資料；`tools/build_site.py` 會拒絕把 `meta.sample = true` 的資料發佈成 clan page。
- 公開 GitHub Pages 前，請確認氏族同意公開寶箱內容；這次 capture 的個資相關欄位（mail/owner）都是空的。
