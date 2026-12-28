[English](README.md) | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | **Deutsch** | [Español](README.es.md)

> Dies ist eine Übersetzung; die maßgebliche Version ist die [englische README](README.md).

# Champions of Regnum · Clan-Truhen-Filter

Öffentliche, schreibgeschützte Filterseiten für die Clan-Truhen von **Champions of Regnum**. Wählen Sie einen Clan, durchsuchen Sie die Gegenstände und filtern Sie nach Seltenheit, Klasse, Stufe und Attributen. Die Seiten sind statisch; Anmeldung, Installation und Backend sind nicht erforderlich.

![Fallen Angels Clan-Truhen-Seite](tests/fallen-angels-screenshot.png)

---

## Seiten öffnen

- **Clan-Index:** https://fatazity.github.io/regnum-clan-chest/
- **Fallen Angels:** https://fatazity.github.io/regnum-clan-chest/fallen-angels.html

Aktueller Stand: **Fallen Angels**, **246 Gegenstände**, erfasst am **2026-12-28 um 09:21 UTC**.

Die Seiten zeigen einen zu diesem Zeitpunkt erfassten Stand; sie sind keine Live-Ansicht der Clan-Truhe.

---

## Was Sie tun können

- Nach Gegenstandsnamen, Beschreibung, Attributen, Klasse, Material oder Gegenstands-ID suchen.
- Nach Kategorie, Qualität, Seltenheit, Material und Gegenstandsstufe filtern.
- Prüfen, ob ein Gegenstand für Ihre Klasse, Unterklasse und Stufe nutzbar ist.
- Gegenstände mit einem bestimmten Attribut und einem Mindestwert finden.
- Nach Name, Gegenstandsstufe, benötigter Stufe, Qualität, Seltenheit oder Menge sortieren.
- **Raw data** auf einer Gegenstandskarte aufklappen, um die vollständigen Rohdaten zu sehen.

Die Oberflächentexte können zwischen Englisch und Spanisch umgeschaltet werden; die Gegenstandsdaten bleiben in der Sprache des Spiels, in der sie erfasst wurden.

Beispielfilter (Fallen Angels, 246 Gegenstände):

| Filter | Ergebnis |
|---|---:|
| Seltenheit = Legendary | 11 |
| Klasse = Warrior, Meine Stufe = 60 | 117 |
| Attribut = Critical chance, Min = 30 | 18 |
| Seltenheit = Magical, Kategorie = Hammers | 6 |
| Suche = staff | 37 |

---

## Inhalt einer Seite

Jede Gegenstandskarte zeigt Name, Qualität und Seltenheit, Material und Kategorie, Gegenstandsstufe, erforderliche Klasse/Unterklasse und Stufe, Gewicht, Reichweite, Haltbarkeit, Angriffsgeschwindigkeit und Modifikatoren. Gegenstände, die nur eine Unterklasse nennen, werden der übergeordneten Klasse zugeordnet (z. B. erscheinen Barbarian-Gegenstände unter Warrior).

Die veröffentlichten Daten umfassen nur Gegenstände aus Clan-Truhen. Spieler-, Mail-, Besitzer- oder Kontofelder sind nicht enthalten.

---

## Statische Seiten

- Jeder Clan hat eine vollständig eigenständige HTML-Seite.
- Die Seiten funktionieren ohne Server, Anmeldung oder Installation und können als Lesezeichen gespeichert oder geteilt werden.
- Der Clan-Index verlinkt auf jede verfügbare Clan-Seite.
- Wenn ein Clan in mehreren Spielsprachen veröffentlicht ist, erscheint jede Version als eigene Karte im Clan-Index; ein Abzeichen auf der Karte zeigt die Datensprache.
