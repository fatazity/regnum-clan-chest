#!/usr/bin/env python3
"""Build the static Crafting BOM page for GitHub Pages.

Reads data/recipes.json (built by tools/export_recipes.py) and trims
data/item_catalog.json down to just the template_ids the recipes actually
reference (every result item and every needed material) -- the full catalog
is ~3.9 MiB, but a real capture (273 recipes) only ever needs ~350 names out
of it, a few KiB. Both get embedded into a self-contained docs/crafting.html
built from web/crafting.html + web/crafting.js + web/style.css, the same
"no fetch, no server" philosophy tools/build_site.py uses for clan pages.

Usage:
    python3 tools/build_bom_site.py
    python3 tools/build_bom_site.py --recipes data/recipes.json --catalog data/item_catalog.json --out docs

Also called from tools/build_site.py so a single `python3 tools/build_site.py`
rebuilds the whole docs/ output, clan pages and the crafting page together.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
DEFAULT_RECIPES = ROOT / "data" / "recipes.json"
DEFAULT_CATALOG = ROOT / "data" / "item_catalog.json"

STYLESHEET_TAG = '<link rel="stylesheet" href="style.css">'
SCRIPT_TAG = '<script src="crafting.js"></script>'


def js_json(value: object) -> str:
    """Compact JSON that is also safe inside an inline <script>.

    Duplicated from build_site.py's helper of the same name (rather than
    imported) so this module has no import-time dependency on build_site.py,
    which itself imports this module to build everything with one command.
    """
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def referenced_template_ids(recipes: dict) -> set[int]:
    ids: set[int] = set()
    for recipe in recipes.values():
        if not isinstance(recipe, dict):
            continue
        tid = recipe.get("result_item_template_id")
        if tid is not None:
            ids.add(int(tid))
        for item in recipe.get("needed_items") or []:
            if isinstance(item, dict) and item.get("template_id") is not None:
                ids.add(int(item["template_id"]))
    return ids


def trimmed_catalog_names(catalog_items: dict, ids: set[int]) -> dict[str, str]:
    out: dict[str, str] = {}
    for entry in catalog_items.values():
        if not isinstance(entry, dict):
            continue
        tid = entry.get("template_id")
        name = entry.get("name")
        if tid is None or not name:
            continue
        if int(tid) in ids:
            out[str(tid)] = name
    return out


def build_page(recipes_doc: dict, catalog_names: dict[str, str]) -> str:
    template = (WEB_DIR / "crafting.html").read_text(encoding="utf-8")
    css = (WEB_DIR / "style.css").read_text(encoding="utf-8")
    js = (WEB_DIR / "crafting.js").read_text(encoding="utf-8")

    if STYLESHEET_TAG not in template:
        raise ValueError(f"missing stylesheet tag in {WEB_DIR / 'crafting.html'}")
    if SCRIPT_TAG not in template:
        raise ValueError(f"missing bom script tag in {WEB_DIR / 'crafting.html'}")
    if "</script" in js.lower():
        raise ValueError("web/crafting.js contains </script and cannot be inlined safely")

    page = template
    data_script = (
        "<script>\n"
        "window.BOM_STATIC = true;\n"
        f"window.BOM_RECIPES_DATA = {js_json(recipes_doc)};\n"
        f"window.BOM_CATALOG_NAMES = {js_json(catalog_names)};\n"
        "</script>\n"
    )
    page = page.replace(STYLESHEET_TAG, f"<style>\n{css}\n</style>")
    page = page.replace(SCRIPT_TAG, data_script + "<script>\n" + js + "\n</script>")

    if STYLESHEET_TAG in page or SCRIPT_TAG in page:
        raise ValueError("failed to inline every external web asset")
    return page


def build(out_dir: Path, recipes_path: Path = DEFAULT_RECIPES, catalog_path: Path = DEFAULT_CATALOG) -> bool:
    """Write docs/crafting.html. Returns False (and prints a warning, not an
    error) if data/recipes.json does not exist yet -- a fresh checkout before
    any crafting capture should still be able to build the rest of the site."""
    if not recipes_path.is_file():
        print(f"skipping crafting page: {recipes_path} not found "
              "(run tools/export_recipes.py after a crafting capture)", file=sys.stderr)
        return False

    recipes_doc = json.loads(recipes_path.read_text(encoding="utf-8"))
    catalog_doc = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else {"items": {}}

    ids = referenced_template_ids(recipes_doc.get("recipes") or {})
    catalog_names = trimmed_catalog_names(catalog_doc.get("items") or {}, ids)

    page = build_page(recipes_doc, catalog_names)
    out_path = out_dir / "crafting.html"
    out_path.write_text(page, encoding="utf-8")
    recipe_count = len(recipes_doc.get("recipes") or {})
    print(f"wrote {out_path} ({out_path.stat().st_size / 1024:.0f} KiB, "
          f"{recipe_count} recipes, {len(catalog_names)} referenced item names)")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--recipes", default=str(DEFAULT_RECIPES))
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    parser.add_argument("--out", default=str(ROOT / "docs"))
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        ok = build(out_dir, Path(args.recipes), Path(args.catalog))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
