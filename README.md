**English** | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md)

# Champions of Regnum · Clan Chest Filters

Public, read-only filter pages for **Champions of Regnum** clan chests. Pick a clan, search the items, and filter by rarity, class, level and stats. The pages are static and need no login, installation or backend.

![Fallen Angels clan chest page](tests/fallen-angels-screenshot.png)

---

## Open the pages

- **Clan index:** https://fatazity.github.io/regnum-tools/
- **Fallen Angels:** https://fatazity.github.io/regnum-tools/fallen-angels.html
- **Crafting BOM calculator:** https://fatazity.github.io/regnum-tools/crafting.html — pick a craftable item and see the full recursive list of materials needed, with a quantity field to scale the amounts.

Current snapshot: **Fallen Angels**, **246 items**, captured **2026-12-28 09:21 UTC**.

The pages show a snapshot captured at that time; they are not a live view of the clan chest.

---

## What you can do

- Search by item name, description, stats, class, material or item ID.
- Filter by category, quality, rarity, material and item level.
- Check whether an item is usable by your class, subclass and level.
- Find items with a specific stat and a minimum stat value.
- Sort by name, item level, required level, quality, rarity or count.
- Expand **Raw data** on an item card to view its complete underlying data.

The interface labels can be switched between English and Español. The item data stays in the language in which it was captured.

Example filters (Fallen Angels, 246 items):

| Filter | Result |
|---|---:|
| Rarity = Legendary | 11 |
| Class = Warrior, My level = 60 | 117 |
| Stat = Critical chance, Min = 30 | 18 |
| Rarity = Magical, Category = Hammers | 6 |
| Search = staff | 37 |

---

## What is in a page

Each item card shows the item's name, quality and rarity, material and category, item level, required class/subclass and level, weight, range, durability, attack speed, and modifiers. Items that only list a subclass are matched to the parent class (for example, Barbarian items are shown under Warrior).

The published data covers clan chest items only. No player, mail, owner or account fields are included.

---

## Static pages

- Each clan has one self-contained HTML page.
- Pages work without a server, login or installation and can be bookmarked or shared.
- The clan index links to every available clan page.
- If a clan is published in more than one game language, each version appears as a separate card on the clan index; the card badge shows the data language.
