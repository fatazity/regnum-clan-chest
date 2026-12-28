[English](README.md) | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | **Deutsch** | [Español](README.es.md)

> Dies ist eine Übersetzung; die maßgebliche Version ist die [englische README](README.md).

# Clan-Truhe erfassen + Filter-Webseite

Ein Erfassungswerkzeug für die Clan-Truhen von **Champions of Regnum** und eine englischsprachige Filter-Webseite, die auf **GitHub Pages** veröffentlicht werden kann.

- Kein OCR und kein zeilenweises Hover-Testen.
- Keine Änderungen an `scripts.ngz`; nutzt einen Client-Runtime-Hook.
- Ein Clan pro Seite, vollständig eigenständiges HTML (Daten, CSS und JS inline). Kein Backend erforderlich.
- Aktuelle Daten: **Fallen Angels**, 246 Gegenstände (erfasst am 2026-12-28 09:21 UTC).

![Fallen Angels Clan-Truhen-Seite](tests/fallen-angels-screenshot.png)

---

## Status

- ✅ Live-Erfassung erfolgreich. `data/clan_chest_capture.json` enthält die vollständigen 246 Gegenstände von Fallen Angels.
- ✅ `data/clan_chest_hook_native.log` zeigt `game_core entity is available`, `selected client Lua state ...` und `Lua hook installed successfully`.
- ✅ `data/clan_chest_hook_lua.log` zeigt den installierten Hook und 246 erfasste Gegenstände beim Öffnen der Truhe.
- ✅ Die englische Filter-Webseite ist fertig; `web/` ist die Entwicklungsversion und `docs/` die veröffentlichbare statische Single-HTML-Version.
- ✅ GitHub-Pages-Ausgabe erzeugt: `docs/index.html`, `docs/fallen-angels.html`, `docs/.nojekyll`.
- ✅ Headless Chrome hat das Single-HTML über `file://` geprüft: Filter, Suche, Sortierung und das verzögerte Laden der Rohdaten funktionieren.
- ✅ GitHub Pages: https://fatazity.github.io/regnum-clan-chest/ (Repo: `fatazity/regnum-clan-chest`).

---

## Ergebnis ansehen

### Single-HTML (ohne Backend)

Öffnen:

```text
docs/fallen-angels.html
```

Oder nach dem Deployment:

```text
https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
```

`docs/index.html` ist der Clan-Index und kann später auf weitere Clan-Seiten verweisen.

### Entwicklungsversion (lokaler Server)

```sh
cd /path/to/regnum-clan-chest
./serve_web.sh
# open http://127.0.0.1:8765/web/
```

Die Entwicklungsversion enthält die Werkzeuge Load JSON / Reload capture / Sample data / Auto reload; im veröffentlichten Single-HTML sind sie ausgeblendet.

---

## Erneut erfassen (Spiel erforderlich)

```sh
cd /path/to/regnum-clan-chest
./run_with_capture.sh
```

Im Spiel anmelden und die **Clan-Truhe öffnen**; dadurch wird überschrieben:

```text
data/clan_chest_capture.json
```

Mit einer zweiten Installation testen:

```sh
GAME_DIR=/path/to/regnum2 ./run_with_capture.sh
```

Ablauf:

1. `run_with_capture.sh` fügt `native/libclanchest.so` zu `LD_PRELOAD` hinzu (das vorhandene `regnum-hideproc.so` bleibt erhalten).
2. Die Bibliothek hakt `glXSwapBuffers` ab; nach dem Frame holt sie die Entität `game_core` und den `lua_State*` des Spiel-Clients.
3. Sie lädt `scripts/clan_chest_hook.lua` über die exportierte Lua-C-API (`luaL_loadstring` / `lua_pcall`).
4. Der Lua-Hook umschließt `ClanChest.update(dds)`: er lässt das offizielle Update das globale `ClanChestItems` füllen und serialisiert danach das gesamte Array als JSON.

Einträge in `ClanChestItems` sind die vollständigen Tabellen aus `unpack_inventory_item()` (Name, Qualität, Material, Unterkategorie, Modifikatoren, erforderliche Klassen/Stufe/Unterklasse, Gewicht, Haltbarkeit, Werte und mehr), nicht nur die von der Oberfläche angezeigten Symbole.

> `run_with_capture.sh` überspringt absichtlich den Backup-/Promote-Ablauf aus Ihrer ursprünglichen `launch.sh`, damit der Erfassungstest isoliert bleibt. Wenn Sie diesen Ablauf möchten, binden Sie ihn separat ein.

### Hinweise zur Erfassung

- Es handelt sich um Runtime-Instrumentierung, die in den Client-Prozess injiziert; sie ändert keine Spieldateien, kann aber von Anti-Cheat oder den Nutzungsbedingungen als Client-Modifikation angesehen werden. Bewerten Sie das Kontorisiko selbst und testen Sie zuerst mit `regnum2`.
- Die Erfassung hängt von den exportierten Symbolen der aktuellen Client-Binary und den `LuaEntity`-Offsets ab; nach einem Spielupdate müssen sie möglicherweise erneut geprüft werden.
- Drei Gegenstände der Erfassung haben die Fallback-Zeichenkette des Spiels `[err][item_quality][-1]` als Qualität; die statische Generierung entfernt sie.
- Einige Modifikatoren fehlen in den Texttabellen (`2_9`, `14_27`, Kategorie 30 usw.). Die Webseite beschriftet sie als `Normal Protection` und `Armor Set`; Gegenstandsflags der Kategorie 30 werden nicht als Attribute angezeigt, bleiben aber in den Rohdaten erhalten.
- In der aktuellen Erfassung ist `meta.language` eine leere Tabelle; die statische Generierung entfernt sie.

---

## GitHub-Pages-Seite generieren

### Alles generieren

```sh
python3 tools/build_site.py
```

Ausgabe:

```text
docs/
├── index.html              # Clan-Index
├── fallen-angels.html      # einzelne eigenständige Seite (CSS + JS + vollständige Daten)
└── .nojekyll
```

- `docs/fallen-angels.html` ist etwa 1,0 MiB groß, weil alle 246 Gegenstandsdaten eingebettet sind.
- CSS, JavaScript und Gegenstandsdaten sind inline; kein JSON-Fetch und kein Server erforderlich.
- Funktioniert beim Öffnen über `file://` und beim Deployment auf GitHub Pages.
- Die Rohdaten jedes Gegenstands werden erst beim Öffnen seines `<details>` erzeugt, damit das ursprüngliche DOM klein bleibt.

### Weiteren Clan hinzufügen oder aktualisieren

1. Einmal erfassen, um `data/clan_chest_capture.json` zu erzeugen.
2. In die Datei des Clans kopieren:

   ```sh
   cp data/clan_chest_capture.json data/clans/fallen-angels.json
   ```

   Andere Clans können `data/clans/<slug>.json` verwenden.

3. Einen Eintrag in `clans.json` hinzufügen:

   ```json
   {
     "slug": "fallen-angels",
     "name": "Fallen Angels",
     "source": "data/clans/fallen-angels.json"
   }
   ```

   - `slug` wird zum Dateinamen, z. B. `docs/fallen-angels.html`.
   - `name` ist der auf der Seite angezeigte Clan-Name.
   - `source` ist relativ zu `clans.json`.

4. Neu generieren:

   ```sh
   python3 tools/build_site.py
   ```

5. `docs/` committen und pushen.

Das Build-Skript prüft, ob ein `items`-Array existiert, und lehnt `meta.sample = true` ab, damit Mock-Daten nicht als Clan veröffentlicht werden können.

### GitHub-Pages-Konfiguration

1. Dieses Repo zu GitHub pushen.
2. Repo → **Settings → Pages**.
3. Build and deployment → Source: **Deploy from a branch**.
4. Branch `main` (oder Ihren Standard-Branch) und Ordner **`/docs`** auswählen.
5. Nach dem Speichern lautet die Seiten-URL:

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   Die Wurzel liefert `docs/index.html`; die Fallen-Angels-Seite liegt unter `docs/fallen-angels.html`.

> Wenn die Wurzel direkt Fallen Angels anzeigen soll, kopieren Sie `docs/fallen-angels.html` über `docs/index.html` oder ändern Sie den Index auf Ihre bevorzugte Einstiegsseite. Standardmäßig ist es ein Clan-Index, damit später weitere Clans hinzugefügt werden können.

Öffentlicher Hinweis: Durch die Veröffentlichung auf öffentlichem GitHub Pages werden die Clan-Truhendaten öffentlich. In dieser Fallen-Angels-Erfassung sind `mail_sender`, `mail_subject`, `mail_content`, `original_owner` und ähnliche Felder leer; bestätigen Sie dennoch, dass der Clan mit der Veröffentlichung einverstanden ist.

---

## Filterfunktionen (englische Oberfläche)

- Suche: Name, Beschreibung, Attribute, Klasse, Material, Template-/Instanz-ID (mehrere Schlüsselwörter durch Leerzeichen getrennt; alle müssen passen)
- Kategorie, Qualität, Seltenheit, Material
- Gegenstandsstufe Min/Max
- Nutzbarkeit: nutzbar je Klasse, Unterklasse, meine Stufe (Gegenstände, die nur eine Unterklasse nennen, werden der übergeordneten Klasse zugeordnet, z. B. Barbarian → Warrior)
- Attribut + Mindestwert des Attributs
- Sortieren: Name, Gegenstandsstufe, benötigte Stufe, Qualität, Seltenheit, Menge
- Jede Karte: Seltenheits-/Qualitäts-Badges, Anforderungen, Gewicht (kg), Reichweite, Haltbarkeit, Angriffsgeschwindigkeit (Ultra fast … Ultra slow), stapelbar/ausrüstbar, Modifikatoren
- Rohdaten können aufgeklappt werden, um das vollständige JSON zu sehen
- Statische Seiten sind englisch und verwenden UTC-Zeiten; Herstellungsqualität und Art-Seltenheit werden getrennt angezeigt

Geprüfte Filterzählungen (Fallen Angels, 246 Gegenstände):

| Filter | Ergebnis |
|---|---:|
| Seltenheit = Legendary | 11 |
| Klasse = Warrior, Meine Stufe = 60 | 117 |
| Attribut = Critical chance, Min = 30 | 18 |
| Seltenheit = Magical, Kategorie = Hammers | 6 |
| Suche = staff | 37 |

---

## Quellcode der Filter-Webseite

- `web/index.html`, `web/app.js`, `web/style.css`: gemeinsame Entwicklungsquelle; zugleich Vorlage für die statische Generierung.
- `tools/build_site.py`: kombiniert `web/` und das JSON je Clan zu einem Single-HTML und erzeugt `docs/index.html`.
- `clans.json`: Clan-Liste.
- `docs/`: Build-Ausgabe für GitHub Pages.
- `data/clans/fallen-angels.json`: Roh-Erfassung von Fallen Angels (Quelle der statischen Generierung).
- `data/clan_chest_capture.json`: letzte Roh-Erfassung.
- `data/sample_capture.json`: Mock-Beispiel (10 Gegenstände) für die Entwicklungs-Oberfläche.
- `data/item_catalog.json`: 5.758 Gegenstandstexteinträge aus `data5.sdb`, nützlich zur Prüfung von Namen/Beschreibungen/Attributbezeichnungen.

---

## Auszug aus dem letzten Live-Erfassungslog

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

## Verifikation

- `luajit tests/test_hook.lua`: simuliert `ClanChest.update` / `ClanChestItems`; prüft JSON, Qualität/Material/Seltenheit, Modifikatornamen und den Marker.
- `tests/fake_game`: synthetische `EntityManager`- / Lua-API-Symbole und gefälschte Entitätsfelder; prüft die Symbolauflösung des Preloads, die lua_State-Auswahl, das Laden des Hooks und den Stopp bei Marker.
- Live-Spiel: 246 Fallen-Angels-Gegenstände erfasst; native und Lua-Logs OK.
- `node --check web/app.js` und `python3 -m py_compile tools/build_site.py`.
- Headless Chrome hat `docs/fallen-angels.html` über `file://` geöffnet: Titel, Source, UTC-Erfassungszeit, 246 Gegenstände, Filterzählungen und verzögerte Rohdaten funktionieren alle.
- Headless Chrome hat `web/` über HTTP geöffnet und bestätigt, dass der Fetch-Ablauf der Entwicklungsversion weiterhin funktioniert.

### Manuelles Neubauen / Prüfen

```sh
# Single-HTML neu bauen
python3 tools/build_site.py

# Oder zuerst den nativen Preload neu bauen
./build.sh

# Entwicklungsversion öffnen
./serve_web.sh
# http://127.0.0.1:8765/web/

# Aktuelle Erfassung prüfen
python3 - <<'EOF'
import json
d=json.load(open('data/clan_chest_capture.json'))
print(len(d['items']), 'items', d['meta'])
EOF
```

---

## Dateistruktur

```text
clan-chest/
├── README.md
├── README.zh-TW.md
├── README.fr.md
├── README.de.md
├── README.es.md
├── clans.json                       # Clan-Liste (von der statischen Generierung genutzt)
├── build.sh                         # baut native/libclanchest.so
├── run_with_capture.sh              # startet das Spiel mit Preload
├── serve_web.sh                     # serviert die Entwicklungs-Filteroberfläche
├── native/
│   ├── clan_chest_hook.cpp          # LD_PRELOAD-Erfassungsbibliothek
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # Hook im Lua-Zustand des Clients
│   └── extract_item_catalog.py      # extrahiert Gegenstandstexte aus data5.sdb
├── tools/
│   └── build_site.py                # erzeugt docs/ Single-HTML + Index
├── web/
│   ├── index.html                   # Dev-/Filtervorlage (englisch)
│   ├── app.js
│   └── style.css
├── data/
│   ├── clan_chest_capture.json      # letzte Erfassung
│   ├── clans/
│   │   └── fallen-angels.json       # Fallen-Angels-Erfassung
│   ├── sample_capture.json          # Mock-Beispiel
│   └── item_catalog.json
├── docs/                            # GitHub-Pages-Ausgabe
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

## Warum keine anderen Methoden

- **`scripts.ngz` ändern**: Der ResourceManager des Clients vergleicht lokale Ressourcen mit der Serverliste und lädt alles, was abweicht, erneut herunter.
- **OCR + Hover**: erfordert das Bewegen der Maus von Zelle zu Zelle, langsam und Automatisierung; dieses Projekt liest den Lua-Zustand des Clients direkt.
- **Spielkonsole**: Das Spiel hat eine eingebaute Konsole, aber ihre Umschalttaste steht nicht in der aktuellen Liste der belegbaren Einstellungen; dieser Hook hängt nicht davon ab.

---

## Wenn ein künftiges Spielupdate die Erfassung bricht

Prüfen Sie zuerst zwei Logs:

```text
data/clan_chest_hook_native.log
data/clan_chest_hook_lua.log
```

| Symptom | Richtung |
|---|---|
| das native Log enthält nur die Launcher-PID | `rolauncher` hat `LD_PRELOAD` nicht an den eigentlichen Spielprozess weitergegeben |
| kein `game_core entity is available` | noch nicht angemeldet, oder Zustand/Name der `game_core`-Entität hat sich geändert |
| `selected client Lua state`, aber kein Installationsmarker | der ausgewählte Zustand hat kein `ClanChest`, oder UI-Skripte sind noch nicht geladen |
| Marker vorhanden, aber keine Erfassung | die Clan-Truhe wurde nicht geöffnet, oder `ClanChest.update` wurde nicht ausgelöst |
| das Spiel stürzt ab | zuerst den ursprünglichen Launcher verwenden, dann `GAME_DIR=/path/to/regnum2` testen; nativen Log aufbewahren |

---

## Risiken und Einschränkungen

- Clientseitige Runtime-Instrumentierung kann durch Anti-Cheat oder die Nutzungsbedingungen untersagt sein; bewerten Sie das Risiko selbst und testen Sie zuerst mit `regnum2`.
- Der Hook hängt von den exportierten Symbolen der aktuellen Client-Binary und den `LuaEntity`-Offsets ab; er muss nach einem Spielupdate möglicherweise erneut geprüft werden.
- Jedes `ClanChest.update` überschreibt dieselbe Capture-JSON; es gibt keinen Verlauf. Fügen Sie versionierte Kopien hinzu, wenn Sie einen Verlauf benötigen.
- `data/sample_capture.json` sind Mock-Daten; `tools/build_site.py` weigert sich, Daten mit `meta.sample = true` zu veröffentlichen.
- Bevor Sie eine öffentliche GitHub-Pages-Seite erstellen, bestätigen Sie, dass der Clan der Veröffentlichung des Truheninhalts zustimmt; die persönlichen Felder (Mail/Owner) dieser Erfassung sind leer.
