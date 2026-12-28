[English](README.md) | **繁體中文** | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md)

> 本 README 為翻譯版本；以 [English README](README.md) 為主版本。

# Champions of Regnum · 氏族寶箱篩選器

**Champions of Regnum** 氏族寶箱的公開唯讀篩選頁面。選擇氏族後，可以搜尋物品，並依稀有度、職業、等級與屬性篩選。頁面是靜態的，不需要登入、安裝或後端。

![Fallen Angels 氏族寶箱頁面](tests/fallen-angels-screenshot.png)

---

## 開啟頁面

- **氏族首頁：** https://fatazity.github.io/regnum-clan-chest/
- **Fallen Angels：** https://fatazity.github.io/regnum-clan-chest/fallen-angels.html

目前的快照：**Fallen Angels**，共 **246 件物品**，擷取時間為 **2026-12-28 09:21 UTC**。

這些頁面是擷取當下的快照，不是氏族寶箱的即時狀態。

---

## 你可以做什麼

- 依物品名稱、描述、屬性、職業、材質或物品 ID 搜尋。
- 依分類、品質、稀有度、材質與物品等級篩選。
- 確認物品是否符合自己的職業、副職業與等級。
- 找出具有指定屬性且數值達標的物品。
- 依名稱、物品等級、需求等級、品質、稀有度或數量排序。
- 在物品卡片上展開 **Raw data**，查看完整原始資料。

介面標籤可切換英文與西班牙文；物品資料維持擷取時的遊戲語言。

篩選結果範例（Fallen Angels，246 件）：

| 篩選條件 | 結果 |
|---|---:|
| 稀有度 = Legendary | 11 |
| 職業 = Warrior，我的等級 = 60 | 117 |
| 屬性 = Critical chance，最小值 = 30 | 18 |
| 稀有度 = Magical，分類 = Hammers | 6 |
| 搜尋 = staff | 37 |

---

## 頁面包含哪些資料

每張物品卡片會顯示名稱、品質與稀有度、材質與分類、物品等級、需求職業／副職業與等級、重量、射程、耐久、攻擊速度與 modifier。只列出副職業的物品會對應到上層職業（例如 Barbarian 物品會歸在 Warrior 下）。

公開資料只包含氏族寶箱物品，不包含玩家、郵件、擁有者或帳號欄位。

---

## 靜態頁面

- 每個氏族有一個完全獨立的 HTML 頁面。
- 頁面不需要伺服器、登入或安裝，也能加入書籤或分享。
- 氏族首頁會列出所有可用的氏族頁面。
- 如果同一個氏族有兩種以上的遊戲語言版本，每個版本都會在氏族首頁顯示為獨立的卡片；卡片上的標記會顯示資料語言。
