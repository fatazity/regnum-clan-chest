#!/usr/bin/env python3
"""Query the recursive crafting bill of materials (BOM) for an item.

Looks up an item by name or template_id in data/recipes.json (built by
tools/export_recipes.py from a live crafting capture) and recursively expands
its needed_items, since a material may itself be the product of another
recipe. Prints a tree view and a flattened, summed materials table.

A recipe's result_item is a bare template_id (not an unpacked item record),
so display names come entirely from data/item_catalog.json; an id with no
catalog entry (this happens for some "enhancement" recipe results) falls
back to "item #<template_id>".

Usage:
    python3 tools/bom.py "Long bow"
    python3 tools/bom.py 80001
    python3 tools/bom.py "Long bow" --qty 3
    python3 tools/bom.py 80001 --recipes /tmp/recipes_test.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RECIPES = ROOT / "data" / "recipes.json"
DEFAULT_CATALOG = ROOT / "data" / "item_catalog.json"
MAX_DEPTH = 20


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


class BomIndex:
    def __init__(self, recipes_path: Path, catalog_path: Path):
        recipes_doc = load_json(recipes_path)
        catalog_doc = load_json(catalog_path)

        self.recipes_by_template_id: dict[int, dict] = {}
        self.name_to_template_ids: dict[str, list[int]] = {}
        self.catalog_names: dict[int, str] = {}
        # material name (lowercase) -> result template_ids of recipes that
        # consume it. Only consulted when the caller opts into matching by
        # material (see resolve_query's match_materials param) -- a plain
        # ingredient like "Enchantment" is used by dozens of recipes, so this
        # is noisy by default and not searched unless asked for.
        self.material_name_to_result_ids: dict[str, set[int]] = {}

        for entry in (catalog_doc.get("items") or {}).values():
            tid = entry.get("template_id")
            name = entry.get("name")
            if tid is None or not name:
                continue
            tid = int(tid)
            self.catalog_names[tid] = name
            self.name_to_template_ids.setdefault(name.lower(), []).append(tid)

        for recipe in (recipes_doc.get("recipes") or {}).values():
            tid = recipe.get("result_item_template_id")
            if tid is None:
                continue
            tid = int(tid)
            if tid in self.recipes_by_template_id:
                # Prefer whichever version actually has materials captured.
                if self.recipes_by_template_id[tid].get("needed_items"):
                    continue
            self.recipes_by_template_id[tid] = recipe

        for tid, recipe in self.recipes_by_template_id.items():
            display_name = recipe.get("result_display_name")
            if display_name:
                self.name_to_template_ids.setdefault(display_name.lower(), []).append(tid)
            for item in recipe.get("needed_items") or []:
                mat_tid = item.get("template_id")
                if mat_tid is None:
                    continue
                mat_name = self.catalog_names.get(int(mat_tid))
                if mat_name:
                    self.material_name_to_result_ids.setdefault(mat_name.lower(), set()).add(tid)

    def name_of(self, template_id: int) -> str:
        # result_item on a recipe is a bare template_id (no embedded name),
        # so the catalog is the primary source of display names. Some
        # "enhancement" results have no catalog entry at all; for those,
        # tools/export_recipes.py derives a "To <main material>" name from
        # the recipe's own ingredients (see result_display_name), and only
        # "item #<id>" is left as the final fallback.
        if template_id in self.catalog_names:
            return self.catalog_names[template_id]
        recipe = self.recipes_by_template_id.get(template_id)
        if recipe and recipe.get("result_display_name"):
            return recipe["result_display_name"]
        return f"item #{template_id}"

    def resolve_query(self, query: str, match_materials: bool = False) -> int:
        query = query.strip()
        if query.lstrip("-").isdigit():
            return int(query)

        needle = query.lower()
        candidates: dict[int, str] = {}
        exact = self.name_to_template_ids.get(needle)
        if exact:
            for tid in exact:
                candidates[tid] = self.name_of(tid)
        else:
            for name_lower, tids in self.name_to_template_ids.items():
                if needle in name_lower:
                    for tid in tids:
                        candidates[tid] = self.name_of(tid)

        if match_materials:
            for mat_name_lower, result_ids in self.material_name_to_result_ids.items():
                if needle in mat_name_lower:
                    for tid in result_ids:
                        candidates.setdefault(tid, self.name_of(tid))

        if not candidates:
            raise ValueError(f"no item found matching {query!r}")
        if len(candidates) == 1:
            return next(iter(candidates))

        # The same display name can cover several template_ids (different
        # tiers/variants of the same base item share a name in the catalog).
        # If only one of them actually has a captured recipe, that's almost
        # certainly the one being asked about.
        with_recipe = [tid for tid in candidates if tid in self.recipes_by_template_id]
        if len(with_recipe) == 1:
            return with_recipe[0]

        lines = "\n".join(
            f"  {tid}: {name}" + ("" if tid in self.recipes_by_template_id else "  (no recipe captured)")
            for tid, name in sorted(candidates.items())
        )
        raise ValueError(f"ambiguous name {query!r}, matches multiple items:\n{lines}\npass a template_id instead")


def expand(index: BomIndex, template_id: int, quantity: float, stack: list[int]) -> dict:
    node = {
        "template_id": template_id,
        "name": index.name_of(template_id),
        "quantity": quantity,
    }

    if template_id in stack:
        node["cycle"] = True
        return node
    if len(stack) >= MAX_DEPTH:
        node["max_depth_reached"] = True
        return node

    recipe = index.recipes_by_template_id.get(template_id)
    if recipe is None:
        node["raw_material"] = True
        return node

    needed = recipe.get("needed_items") or []
    if not needed:
        node["recipe_known_no_materials_captured"] = True
        return node

    children = []
    for item in needed:
        child_tid = item.get("template_id")
        if child_tid is None:
            continue
        child_tid = int(child_tid)
        per_unit = item.get("quantity")
        unknown_qty = per_unit is None
        per_unit = per_unit if per_unit is not None else 1
        child = expand(index, child_tid, quantity * per_unit, stack + [template_id])
        if unknown_qty:
            child["quantity_unknown"] = True
        children.append(child)
    node["children"] = children
    return node


def print_tree(node: dict, indent: int = 0) -> None:
    prefix = "  " * indent
    qty = node["quantity"]
    qty_str = f"{qty:g}"
    flags = []
    if node.get("quantity_unknown"):
        flags.append("qty unknown, assumed 1x")
    if node.get("recipe_known_no_materials_captured"):
        flags.append("recipe known, but its materials have not been captured yet")
    if node.get("cycle"):
        flags.append("CYCLE DETECTED, stopped expanding")
    if node.get("max_depth_reached"):
        flags.append("max depth reached, stopped expanding")
    suffix = f"  [{'; '.join(flags)}]" if flags else ""
    print(f"{prefix}- {qty_str}x {node['name']} (#{node['template_id']}){suffix}")
    for child in node.get("children", []):
        print_tree(child, indent + 1)


def flatten(node: dict, totals: dict[int, dict]) -> None:
    children = node.get("children")
    if not children:
        # Only count actual leaves (raw materials / unresolved) in the flat total,
        # not intermediate crafted items that get fully broken down further.
        if node.get("raw_material") or node.get("recipe_known_no_materials_captured") or node.get("cycle") or node.get("max_depth_reached"):
            entry = totals.setdefault(node["template_id"], {"name": node["name"], "quantity": 0.0, "quantity_unknown": False})
            entry["quantity"] += node["quantity"]
            if node.get("quantity_unknown"):
                entry["quantity_unknown"] = True
        return
    for child in children:
        flatten(child, totals)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("item", help="item name (substring ok if unambiguous) or template_id")
    parser.add_argument("--qty", type=float, default=1, help="how many of the top-level item to craft (default 1)")
    parser.add_argument("--recipes", default=str(DEFAULT_RECIPES), help="path to recipes.json")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG), help="path to item_catalog.json")
    parser.add_argument("--match-materials", action="store_true",
                         help="also match the query against ingredient names, not just result names "
                              "(off by default: a common ingredient like Enchantment would otherwise "
                              "match dozens of unrelated recipes)")
    args = parser.parse_args()

    index = BomIndex(Path(args.recipes), Path(args.catalog))
    try:
        template_id = index.resolve_query(args.item, match_materials=args.match_materials)
    except ValueError as exc:
        return fail(str(exc))

    if template_id not in index.recipes_by_template_id:
        return fail(f"no known recipe produces {index.name_of(template_id)!r} (#{template_id}); "
                     "nothing to expand. Capture this recipe with run_with_crafting_capture.sh "
                     "and re-run tools/export_recipes.py.")

    tree = expand(index, template_id, args.qty, [])

    print(f"=== BOM for {tree['quantity']:g}x {tree['name']} (#{template_id}) ===\n")
    print_tree(tree)

    totals: dict[int, dict] = {}
    flatten(tree, totals)
    print("\n=== Flattened materials ===")
    if not totals:
        print("(nothing -- every ingredient fully expands into other recipes)")
    for tid, info in sorted(totals.items(), key=lambda kv: kv[1]["name"].lower()):
        unknown = " (quantity unknown for at least one source, see tree)" if info["quantity_unknown"] else ""
        print(f"  {info['quantity']:g}x {info['name']} (#{tid}){unknown}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
