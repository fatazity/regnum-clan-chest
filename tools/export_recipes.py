#!/usr/bin/env python3
"""Normalize a crafting capture into the persistent recipe database.

scripts/crafting_hook.lua writes a raw capture (data/crafting_capture.json)
containing every CraftingMain.update snapshot seen during one game session,
exactly as the window object's "recipes" field looked at that moment. This
tool turns that into a flat, queryable database (data/recipes.json), merging
across every snapshot in the capture, *and* across capture runs: it loads the
existing data/recipes.json (if any) and overlays newer, more complete data on
top instead of overwriting it.

Confirmed shape (from a live capture on 2027-01-02, see DEVELOPMENT.md):

- The window's "recipes" field is grouped by category: a list of 4 lists
  (one per ctype: 1=material, 2=weapon, 3=enhancement, 4=armour), not a flat
  list of recipes. This tool flattens that (and tolerates an already-flat
  list, in case a future capture looks different).
- Each recipe is a flat record with "result_item" as a bare template_id
  (int, not an unpacked item table -- display names come entirely from
  data/item_catalog.json), and its materials as two *parallel* arrays:
  "needed_items" (template_ids) and "needed_qty" (matching quantities),
  paired up by index rather than a list of {id, qty} objects.

Usage:
    python3 tools/export_recipes.py
    python3 tools/export_recipes.py --capture data/sample_crafting_capture.json --out /tmp/recipes_test.json
    python3 tools/export_recipes.py --fresh    # ignore the existing recipes.json and start over
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CAPTURE = ROOT / "data" / "crafting_capture.json"
DEFAULT_OUT = ROOT / "data" / "recipes.json"
DEFAULT_CATALOG = ROOT / "data" / "item_catalog.json"

# Confirmed against a live capture: XML presentation order (material, weapon,
# enhancement, armour) matches ctype 1..4, cross-checked by looking up result
# items/materials of each group in data/item_catalog.json.
CTYPE_NAMES = {1: "material", 2: "weapon", 3: "enhancement", 4: "armour"}

# Some recipes (observed in "enhancement") produce a result_item template_id
# that has no data/item_catalog.json entry at all -- e.g. "Alloy Steel to
# Xymerald" (base item #56 + 10x Xymerald + 5x Enchantment -> item #55, none
# of the base/result ids are in the catalog). Without a name, these recipes
# are invisible in any name-based search. Derive a synthetic
# "To <main material>" name from the recipe's own materials: the generic
# enchantment catalyst present in nearly every enhancement recipe is excluded
# so the *distinctive* ingredient (Fine cotton fabric, Xymerald, ...) is what
# shows up, matching how players already refer to these recipes in-game.
ENCHANTMENT_RE = re.compile(r"enchantment", re.IGNORECASE)

# A material's raw/refined *form* doesn't carry over to what it becomes once
# upgraded -- "Alloy steel ingot" enhanced into something new isn't still an
# ingot, "Hardened wood plank" isn't still a plank -- so these trailing
# word(s) are dropped from the synthetic name. Longer phrases listed first so
# "wood plank" is stripped as a unit rather than leaving a dangling "wood".
# Never drops every word (e.g. plain "Xymerald" stays as-is).
FORM_WORD_SUFFIXES = (
    ("wood", "planks"), ("wood", "plank"),
    ("ingots",), ("ingot",),
    ("fabric",),
)


def strip_form_word(name: str) -> str:
    words = name.split()
    for suffix in FORM_WORD_SUFFIXES:
        n = len(suffix)
        if len(words) > n and tuple(w.lower() for w in words[-n:]) == suffix:
            return " ".join(words[:-n])
    return name

# Passed through unchanged onto each normalized recipe entry.
PASSTHROUGH_FIELDS = (
    "recipe_id", "ctype", "clevel", "cexp", "ctime", "gold_cost", "wmc_cost",
    "success_chance", "icon", "add_ons", "add_on_quantities", "total_add_ons",
)


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def flatten_recipes(raw_recipes, warnings: list[str]) -> list[dict]:
    """The window's "recipes" field groups recipes by category (a list of
    4 lists). Flatten that one level; tolerate an already-flat list of
    recipe dicts too, in case this differs in a future capture."""
    flat: list[dict] = []
    for entry in raw_recipes:
        if isinstance(entry, dict):
            flat.append(entry)
        elif isinstance(entry, list):
            for inner in entry:
                if isinstance(inner, dict):
                    flat.append(inner)
                else:
                    warnings.append(f"skipped non-dict recipe inside a category group: {inner!r}")
        else:
            warnings.append(f"skipped unrecognized entry in recipes: {entry!r}")
    return flat


def recipe_key(raw: dict) -> str | None:
    if raw.get("recipe_id") is not None:
        return f"recipe:{raw['recipe_id']}"
    result_item = raw.get("result_item")
    if isinstance(result_item, dict) and result_item.get("template_id") is not None:
        return f"item:{result_item['template_id']}"
    if isinstance(result_item, int):
        return f"item:{result_item}"
    return None


def result_item_template_id(raw: dict) -> int | None:
    result_item = raw.get("result_item")
    if isinstance(result_item, int):
        return result_item
    if isinstance(result_item, dict):
        return result_item.get("template_id")
    return None


def load_catalog_names(path: Path) -> dict[str, str]:
    """template_id (string key) -> display name. Tolerant of a missing file:
    callers treat an empty map the same as "no name available"."""
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    names: dict[str, str] = {}
    for entry in (data.get("items") or {}).values():
        if isinstance(entry, dict) and entry.get("template_id") is not None and entry.get("name"):
            names[str(entry["template_id"])] = entry["name"]
    return names


def derive_display_name(needed_items: list[dict], catalog_names: dict[str, str]) -> str | None:
    candidates = []
    for item in needed_items:
        tid = item.get("template_id")
        if tid is None:
            continue
        name = catalog_names.get(str(tid))
        if not name or ENCHANTMENT_RE.search(name):
            continue
        candidates.append((item.get("quantity") or 0, name))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return f"To {strip_form_word(candidates[0][1])}"


def normalize_needed_items(raw: dict, warnings: list[str], recipe_label: str) -> list[dict]:
    needed_items = raw.get("needed_items")
    needed_qty = raw.get("needed_qty")

    if isinstance(needed_items, list) and needed_items and isinstance(needed_items[0], dict):
        # Defensive fallback, in case a different recipe category ever uses
        # the {template_id, quantity}-object shape instead of parallel arrays.
        result = []
        for entry in needed_items:
            tid = entry.get("template_id") or entry.get("item_id") or entry.get("material_id")
            qty = entry.get("needed_qty") or entry.get("amount") or entry.get("count") or entry.get("qty")
            if tid is None:
                warnings.append(f"{recipe_label}: needed item object with no recognizable id field: {entry!r}")
                continue
            if qty is None:
                warnings.append(f"{recipe_label}: material {tid} has no recognizable quantity field; recorded with quantity=null")
            result.append({"template_id": tid, "quantity": qty})
        return result

    if not isinstance(needed_items, list):
        if needed_items not in (None, []):
            warnings.append(f"{recipe_label}: needed_items is not a list: {needed_items!r}")
        return []

    if not isinstance(needed_qty, list):
        if needed_items:
            warnings.append(f"{recipe_label}: needed_items present ({needed_items!r}) but needed_qty is not a list: {needed_qty!r}")
        return [{"template_id": tid, "quantity": None} for tid in needed_items]

    if len(needed_items) != len(needed_qty):
        warnings.append(
            f"{recipe_label}: needed_items ({len(needed_items)}) and needed_qty ({len(needed_qty)}) "
            "have different lengths; pairing what overlaps"
        )

    result = []
    for i, tid in enumerate(needed_items):
        qty = needed_qty[i] if i < len(needed_qty) else None
        result.append({"template_id": tid, "quantity": qty})
    return result


def normalize_recipe(raw: dict, warnings: list[str], catalog_names: dict[str, str]) -> tuple[str, dict] | None:
    key = recipe_key(raw)
    if key is None:
        warnings.append(f"recipe with no recipe_id and no usable result_item: {raw!r}")
        return None

    tid = result_item_template_id(raw)
    if tid is None:
        warnings.append(f"{key}: could not determine a result_item template_id: {raw!r}")

    needed_items = normalize_needed_items(raw, warnings, key)

    entry = {field: raw[field] for field in PASSTHROUGH_FIELDS if field in raw}
    entry["ctype_name"] = CTYPE_NAMES.get(raw.get("ctype"))
    entry["result_item_template_id"] = tid
    entry["needed_items"] = needed_items
    # Only for "enhancement" (ctype 3): that's the category with unnamed
    # result items in practice, and the "To <material>" / form-word-stripping
    # heuristic is tailored to how those recipes are described in-game. Don't
    # apply it to material/weapon/armour results missing a name for some
    # other reason -- "To X" wouldn't make sense there.
    entry["result_display_name"] = (
        derive_display_name(needed_items, catalog_names) if raw.get("ctype") == 3 else None
    )
    return key, entry


def merge_recipe(existing: dict | None, new: dict) -> dict:
    """Overlay `new`'s non-empty fields onto `existing`, keeping anything
    `existing` has that `new` does not (e.g. from an earlier, more complete
    capture session)."""
    if existing is None:
        return new
    merged = dict(existing)
    for k, v in new.items():
        if v is None:
            continue
        if k == "needed_items":
            if v:  # prefer a non-empty needed_items list over an empty one
                merged[k] = v
            continue
        merged[k] = v
    return merged


def load_capture(path: Path) -> list[dict]:
    if not path.is_file():
        raise ValueError(f"capture file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    snapshots = data.get("snapshots")
    if not isinstance(snapshots, list):
        raise ValueError("capture JSON is missing a snapshots array")
    return snapshots


def load_existing(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    recipes = data.get("recipes")
    if not isinstance(recipes, dict):
        return {}
    return recipes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capture", default=str(DEFAULT_CAPTURE), help="capture file to import")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="persistent recipe database to update")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG),
                         help="item catalog used to derive a display name for unnamed result items")
    parser.add_argument("--fresh", action="store_true", help="ignore the existing --out file and start over")
    args = parser.parse_args()

    capture_path = Path(args.capture)
    out_path = Path(args.out)
    catalog_names = load_catalog_names(Path(args.catalog))

    try:
        snapshots = load_capture(capture_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return fail(str(exc))

    recipes: dict[str, dict] = {} if args.fresh else load_existing(out_path)
    warnings: list[str] = []
    new_count = 0
    updated_count = 0

    for snapshot in snapshots:
        raw_recipes = snapshot.get("recipes") if isinstance(snapshot, dict) else None
        if not isinstance(raw_recipes, list):
            continue
        for raw in flatten_recipes(raw_recipes, warnings):
            normalized = normalize_recipe(raw, warnings, catalog_names)
            if normalized is None:
                continue
            key, entry = normalized
            if key in recipes:
                recipes[key] = merge_recipe(recipes[key], entry)
                updated_count += 1
            else:
                recipes[key] = entry
                new_count += 1

    out = {
        "schema": "clan-chest-recipes/1",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "recipes": recipes,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"wrote {out_path} ({len(recipes)} known recipe(s))")
    print(f"this run: {new_count} new, {updated_count} updated/merged from {len(snapshots)} snapshot(s)")
    incomplete = [k for k, r in recipes.items() if not r.get("needed_items")]
    if incomplete:
        print(f"{len(incomplete)} recipe(s) still have no needed_items captured: {', '.join(incomplete[:10])}"
              + (" ..." if len(incomplete) > 10 else ""))
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
