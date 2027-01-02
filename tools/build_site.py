#!/usr/bin/env python3
"""Build the static GitHub Pages site.

For every clan in ``clans.json`` this script reads a capture JSON, cleans a few
display-only values (e.g. the game's "[err][item_quality][-1]" fallback), and
embeds the complete item data into one self-contained HTML file.  The page has
no server-side dependency: CSS, JavaScript and item data are all inline.

It also writes ``index.html`` with links to every clan page and a ``.nojekyll``
marker so GitHub Pages serves the files as-is.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_bom_site  # noqa: E402

STYLESHEET_TAG = '<link rel="stylesheet" href="style.css">'
SCRIPT_TAG = '<script src="app.js"></script>'
LOCALES_SCRIPT_TAG = '<script src="locales.js"></script>'
LOCALES_FILE = WEB_DIR / "locales.js"
INDEX_SCRIPT_FILE = WEB_DIR / "index_i18n.js"
LANG_RE = re.compile(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{2,8})*")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def js_string(value: str) -> str:
    """A JavaScript string literal safe to place inside an inline <script>."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def js_json(value: object) -> str:
    """Compact JSON that is also safe inside an inline <script>."""
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def load_locales() -> tuple[dict, str]:
    raw = LOCALES_FILE.read_text(encoding="utf-8")
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("web/locales.js does not contain a locale object")
    try:
        locales = json.loads(raw[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"web/locales.js is not valid JSON: {exc}") from exc
    if not isinstance(locales, dict) or not locales:
        raise ValueError("web/locales.js is empty or invalid")
    return locales, raw


def pick_language(locales: dict, preferred: str) -> str:
    if preferred in locales:
        return preferred
    if "en" in locales:
        return "en"
    return next(iter(locales), "en")


def locale_strings(locales: dict, lang: str) -> dict:
    entry = locales.get(lang) or locales.get("en") or next(iter(locales.values()), {})
    if not isinstance(entry, dict):
        return {}
    strings = entry.get("strings")
    return strings if isinstance(strings, dict) else {}


def tr(locales: dict, lang: str, key: str, **values: object) -> str:
    text = locale_strings(locales, lang).get(key)
    if text is None:
        text = locale_strings(locales, "en").get(key)
    if text is None:
        text = key
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def format_captured_at(value: object) -> str:
    if not value:
        return ""
    try:
        raw = str(value).replace("Z", "+00:00")
        dt = _dt.datetime.fromisoformat(raw)
        if dt.tzinfo is not None:
            dt = dt.astimezone(_dt.timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except (TypeError, ValueError):
        return str(value)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "clan"


# ---------------------------------------------------------------------------
# Capture cleanup
# ---------------------------------------------------------------------------

def clean_text(value: object) -> object:
    if isinstance(value, str) and value.startswith("[err]"):
        return ""
    return value


def clean_capture(data: dict, clan_name: str, clan_slug: str, lang: str) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("capture JSON is missing an items array")

    meta = data.get("meta")
    if not isinstance(meta, dict):
        meta = {}
        data["meta"] = meta

    if meta.get("sample"):
        raise ValueError(
            "capture looks like sample data (meta.sample = true); refusing to publish it as a clan"
        )

    # The game state reports a language table here; it is not useful and may
    # contain only unserialisable values.  The clan name is the useful label.
    meta.pop("language", None)
    meta.pop("sample", None)
    meta["clan"] = clan_name
    meta["clan_slug"] = clan_slug
    meta["lang"] = lang
    meta["item_count"] = len(data["items"])

    cleaned_fields = 0
    for item in data["items"]:
        if not isinstance(item, dict):
            continue
        # This field was added by an early version of the Lua hook and always
        # contained game text-manager error strings such as
        # "[err][item_category][1]".  The numeric category and subcategory
        # names are the useful values, so drop it from published data.
        item.pop("category_name", None)
        for key in (
            "quality_name",
            "material_name",
            "subcategory_name",
            "required_subclass_name",
            "rarity_name",
            "name",
        ):
            value = item.get(key)
            if isinstance(value, str) and value.startswith("[err]"):
                item[key] = ""
                cleaned_fields += 1
        modifiers = item.get("modifiers")
        if isinstance(modifiers, list):
            for modifier in modifiers:
                if isinstance(modifier, dict):
                    value = modifier.get("name")
                    if isinstance(value, str) and value.startswith("[err]"):
                        key = (str(modifier.get("category")), str(modifier.get("type")))
                        fallback = {
                            ("2", "9"): "Normal Protection",
                            ("14", "27"): "Armor Set",
                        }.get(key)
                        modifier["name"] = fallback or ""
                        cleaned_fields += 1

    meta["cleaned_error_fields"] = cleaned_fields
    return data


# ---------------------------------------------------------------------------
# Per-clan page
# ---------------------------------------------------------------------------

def build_clan_page(
    clan_name: str,
    data: dict,
    lang: str,
    ui_lang: str,
    locales: dict,
    locales_js: str,
) -> str:
    template = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    css = (WEB_DIR / "style.css").read_text(encoding="utf-8")
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

    if STYLESHEET_TAG not in template:
        raise ValueError(f"missing stylesheet tag in {WEB_DIR / 'index.html'}")
    if SCRIPT_TAG not in template:
        raise ValueError(f"missing app script tag in {WEB_DIR / 'index.html'}")
    if LOCALES_SCRIPT_TAG not in template:
        raise ValueError(f"missing locales script tag in {WEB_DIR / 'index.html'}")
    if "</script" in js.lower() or "</script" in locales_js.lower():
        raise ValueError("an inline script contains </script and cannot be inlined safely")

    page = template

    title_text = tr(locales, ui_lang, "page_title_clan", clan=clan_name)
    heading_text = tr(locales, ui_lang, "app_title_clan", clan=clan_name)
    page = page.replace('<html lang="en">', f'<html lang="{html.escape(ui_lang)}">')
    page = page.replace("<title>Clan Chest Filter</title>",
                        f"<title>{html.escape(title_text)}</title>")
    page = page.replace(
        '<h1 id="app-title">Clan Chest Filter</h1>',
        f'<h1 id="app-title">{html.escape(heading_text)}</h1>',
    )
    page = page.replace("<body>", '<body class="static">')

    data_script = (
        "<script>\n"
        "window.CLAN_CHEST_STATIC = true;\n"
        f"window.CLAN_CHEST_CLAN = {js_string(clan_name)};\n"
        f"window.CLAN_CHEST_LANG = {js_string(lang)};\n"
        f"window.CLAN_CHEST_DEFAULT_UI_LANG = {js_string(ui_lang)};\n"
        'window.CLAN_CHEST_INDEX_URL = "./index.html";\n'
        f"window.CLAN_CHEST_DATA = {js_json(data)};\n"
        "</script>\n"
    )

    page = page.replace(STYLESHEET_TAG, f"<style>\n{css}\n</style>")
    page = page.replace(LOCALES_SCRIPT_TAG, "<script>\n" + locales_js + "\n</script>")
    page = page.replace(SCRIPT_TAG, data_script + "<script>\n" + js + "\n</script>")

    if STYLESHEET_TAG in page or SCRIPT_TAG in page or LOCALES_SCRIPT_TAG in page:
        raise ValueError("failed to inline every external web asset")

    return page


# ---------------------------------------------------------------------------
# Index page
# ---------------------------------------------------------------------------

INDEX_STYLE = """
:root {
  color-scheme: dark;
  --bg: #0d1117;
  --panel: #161b22;
  --border: #30363d;
  --text: #e6edf3;
  --muted: #8b949e;
  --accent: #58a6ff;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  background: var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans TC", sans-serif;
  line-height: 1.5;
}
.wrap { max-width: 900px; margin: 0 auto; padding: 56px 20px; }
h1 { margin: 0 0 6px; font-size: 28px; letter-spacing: 0.02em; }
.index-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px 20px;
}
.lang-box {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 12px;
}
.lang-box select {
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 4px 8px;
  font: inherit;
}
.lang-badge {
  display: inline-block;
  padding: 1px 7px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
}
.sub { color: var(--muted); font-size: 14px; margin-bottom: 30px; }
.clans {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 16px;
}
a.clan {
  display: block;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px;
  color: inherit;
  text-decoration: none;
  transition: border-color 120ms ease, transform 120ms ease;
}
a.clan:hover { border-color: var(--accent); transform: translateY(-1px); }
.clan-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.clan-name { color: var(--accent); font-size: 18px; font-weight: 600; }
.clan-meta { color: var(--muted); font-size: 12px; margin-top: 6px; }
.clan-open { color: var(--text); font-size: 13px; margin-top: 14px; }
.foot { color: var(--muted); font-size: 12px; margin-top: 42px; }
.empty { color: var(--muted); border: 1px dashed var(--border); border-radius: 10px; padding: 28px; }
.tools { margin-top: 26px; }
a.tool-link {
  display: block;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 18px;
  color: inherit;
  text-decoration: none;
  transition: border-color 120ms ease, transform 120ms ease;
}
a.tool-link:hover { border-color: var(--accent); transform: translateY(-1px); }
.tool-name { display: block; color: var(--accent); font-size: 15px; font-weight: 600; }
.tool-sub { display: block; color: var(--muted); font-size: 12px; margin-top: 4px; }
""".strip()


def build_index(
    site_title: str,
    clans: list[dict],
    locales: dict,
    default_lang: str,
    locales_js: str,
    index_js: str,
    crafting_built: bool = False,
) -> str:
    cards = []
    for clan in clans:
        name = html.escape(str(clan["name"]))
        slug = html.escape(str(clan["slug"]))
        lang = str(clan.get("lang") or "en")
        item_count = int(clan.get("item_count") or 0)
        captured = html.escape(format_captured_at(clan.get("captured_at")))
        items_text = html.escape(tr(locales, default_lang, "index_items", count=item_count))
        meta_parts = [
            f'<span data-i18n="index_items" data-count="{item_count}">{items_text}</span>'
        ]
        if captured:
            captured_text = html.escape(tr(locales, default_lang, "captured_prefix", date=captured))
            meta_parts.append(
                f'<span data-i18n="captured_prefix" data-date="{captured}">{captured_text}</span>'
            )
        lang_title = html.escape(tr(locales, default_lang, "data_language_title"))
        open_text = html.escape(tr(locales, default_lang, "index_open"))
        cards.append(
            f'<a class="clan" href="./{slug}.html">'
            f'<div class="clan-head">'
            f'<div class="clan-name">{name}</div>'
            f'<span class="lang-badge" data-i18n-title="data_language_title" title="{lang_title}">{html.escape(lang.upper())}</span>'
            f'</div>'
            f'<div class="clan-meta">{" · ".join(meta_parts)}</div>'
            f'<div class="clan-open" data-i18n="index_open">{open_text}</div>'
            f"</a>"
        )

    if cards:
        body = '<div class="clans">' + "".join(cards) + "</div>"
    else:
        body = (
            '<div class="empty" data-i18n="index_empty">'
            f"{html.escape(tr(locales, default_lang, 'index_empty'))}</div>"
        )

    tools_section = ""
    if crafting_built:
        tools_section = (
            '<div class="tools">'
            '<a class="tool-link" href="./crafting.html">'
            '<span class="tool-name">Crafting BOM calculator</span>'
            '<span class="tool-sub">Recursive bill of materials for craftable items</span>'
            "</a>"
            "</div>"
        )

    language_label = html.escape(tr(locales, default_lang, "ui_language"))
    language_title = html.escape(tr(locales, default_lang, "ui_language_title"))
    subtitle = html.escape(tr(locales, default_lang, "index_subtitle"))
    footer = html.escape(tr(locales, default_lang, "index_footer"))
    localized_site_title = locale_strings(locales, default_lang).get("site_title") or site_title

    return f"""<!doctype html>
<html lang="{html.escape(default_lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(localized_site_title)}</title>
  <style>
{INDEX_STYLE}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="index-head">
      <h1 id="site-title">{html.escape(localized_site_title)}</h1>
      <div class="lang-box">
        <label for="ui-language" data-i18n="ui_language">{language_label}</label>
        <select id="ui-language" data-i18n-title="ui_language_title" title="{language_title}"></select>
      </div>
    </div>
    <div class="sub" data-i18n="index_subtitle">{subtitle}</div>
    {body}
    {tools_section}
    <div class="foot" data-i18n="index_footer">{footer}</div>
  </div>
  <script>
{locales_js}
  </script>
  <script>
window.CLAN_CHEST_INDEX_DEFAULT_LANG = {js_string(default_lang)};
window.CLAN_CHEST_SITE_TITLE = {js_string(site_title)};
  </script>
  <script>
{index_js}
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(ROOT / "clans.json"))
    parser.add_argument("--out", default=str(ROOT / "docs"))
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    out_dir = Path(args.out).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    site_title = str(manifest.get("site_title") or "Clan Chest Filters")
    try:
        locales, locales_js = load_locales()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    index_js = INDEX_SCRIPT_FILE.read_text(encoding="utf-8")
    if "</script" in locales_js.lower() or "</script" in index_js.lower():
        print("a locale or index script contains </script and cannot be inlined safely",
              file=sys.stderr)
        return 1

    requested_default_lang = str(manifest.get("default_lang") or "en").strip()
    default_lang = requested_default_lang if requested_default_lang in locales else pick_language(locales, "en")
    if requested_default_lang not in locales:
        print(
            f"warning: manifest default_lang {requested_default_lang!r} has no UI locale; "
            f"using {default_lang!r} for the index.",
            file=sys.stderr,
        )

    raw_clans = manifest.get("clans")
    if not isinstance(raw_clans, list):
        print("manifest is missing a clans array", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)

    built = []
    seen_slugs = set()
    for entry in raw_clans:
        if not isinstance(entry, dict):
            print("skip invalid clan entry", file=sys.stderr)
            continue

        name = str(entry.get("name") or "").strip()
        slug = str(entry.get("slug") or slugify(name))
        source = entry.get("source")
        if not name or not source:
            print("skip clan entry without name/source", file=sys.stderr)
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            print(f"invalid slug for {name!r}: {slug!r}", file=sys.stderr)
            return 1
        if slug == "index":
            print(f"slug 'index' is reserved for the clan index ({name!r})", file=sys.stderr)
            return 1
        if slug in seen_slugs:
            print(f"duplicate slug: {slug}", file=sys.stderr)
            return 1
        seen_slugs.add(slug)

        lang = str(entry.get("lang") or "en").strip()
        if not LANG_RE.fullmatch(lang):
            print(f"invalid language for {name!r}: {lang!r}", file=sys.stderr)
            return 1
        ui_lang = lang if lang in locales else default_lang
        if lang not in locales:
            print(
                f"warning: no UI locale for {lang!r} ({name}); using {ui_lang!r} for interface text.",
                file=sys.stderr,
            )

        source_path = (manifest_path.parent / source).resolve()
        try:
            data = json.loads(source_path.read_text(encoding="utf-8"))
            data = clean_capture(data, name, slug, lang)
        except Exception as exc:  # noqa: BLE001 - report a useful build error
            print(f"{name}: {exc}", file=sys.stderr)
            return 1

        page = build_clan_page(name, data, lang, ui_lang, locales, locales_js)
        output_path = out_dir / f"{slug}.html"
        output_path.write_text(page, encoding="utf-8")
        built.append({
            "slug": slug,
            "name": name,
            "lang": lang,
            "item_count": len(data["items"]),
            "captured_at": data.get("meta", {}).get("captured_at"),
        })
        print(f"wrote {output_path} ({output_path.stat().st_size / 1024:.0f} KiB, "
              f"{len(data['items'])} items, {lang})")

    try:
        crafting_built = build_bom_site.build(out_dir)
    except Exception as exc:  # noqa: BLE001 - never let the crafting page break the clan build
        print(f"warning: crafting page build failed: {exc}", file=sys.stderr)
        crafting_built = False

    index_path = out_dir / "index.html"
    index_path.write_text(
        build_index(site_title, built, locales, default_lang, locales_js, index_js, crafting_built),
        encoding="utf-8",
    )
    print(f"wrote {index_path}")

    # Without this, GitHub Pages' Jekyll pass may ignore files/directories that
    # start with an underscore or otherwise rewrite the static output.
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    print("wrote .nojekyll")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
