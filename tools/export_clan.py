#!/usr/bin/env python3
"""Export the latest clan chest capture as a published clan page.

The game hook writes the capture. This helper copies it into ``data/clans``,
records the clan name, language and output slug in ``clans.json``, and runs the
static-site build. The page's default interface language follows ``--lang``.
Interface labels can be switched by the visitor; game item data is not
translated.

The capture language must match the language selected in the game client.

Examples:
    python3 tools/export_clan.py --name "Fallen Angels" --lang es
    python3 tools/export_clan.py --name "Fallen Angels" --lang es --slug fallen-angels-es
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CAPTURE = ROOT / "data" / "clan_chest_capture.json"
MANIFEST = ROOT / "clans.json"
CLAN_DATA_DIR = ROOT / "data" / "clans"
BUILD_SCRIPT = ROOT / "tools" / "build_site.py"
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_site import load_locales, slugify  # noqa: E402


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def load_capture(path: Path) -> dict:
    if not path.is_file():
        raise ValueError(f"capture file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("capture JSON is missing an items array")
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    if meta.get("sample"):
        raise ValueError("refusing to export sample data (meta.sample = true)")
    return data


def load_manifest() -> dict:
    if not MANIFEST.is_file():
        raise ValueError("clans.json not found")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(manifest.get("clans"), list):
        raise ValueError("clans.json is missing a clans array")
    return manifest


def choose_slug(
    name: str,
    lang: str,
    requested: str | None,
    clans: list[dict],
) -> tuple[str, dict | None]:
    """Return the output slug and the existing entry to update, if any."""
    by_slug = {
        str(entry.get("slug")): entry
        for entry in clans
        if isinstance(entry, dict) and entry.get("slug")
    }

    same_name_lang = [
        entry for entry in clans
        if isinstance(entry, dict)
        and str(entry.get("name") or "").strip() == name
        and str(entry.get("lang") or "en") == lang
    ]

    if requested:
        slug = requested
    elif same_name_lang:
        if len(same_name_lang) > 1:
            raise ValueError(
                f"multiple manifest entries already use name {name!r} and language {lang!r}; "
                "pass --slug to choose the entry to update"
            )
        slug = str(same_name_lang[0].get("slug") or "")
    else:
        base = slugify(name)
        used = set(by_slug)
        candidate = base if base not in used else f"{base}-{lang}"
        if candidate in used:
            raise ValueError(
                f"derived slug {candidate!r} is already in use; pass --slug"
            )
        slug = candidate

    if not SLUG_RE.fullmatch(slug):
        raise ValueError(f"invalid slug: {slug!r}")
    if slug == "index":
        raise ValueError("slug 'index' is reserved for the clan index")

    existing = by_slug.get(slug)
    if existing:
        existing_name = str(existing.get("name") or "").strip()
        existing_lang = str(existing.get("lang") or "en")
        if existing_name != name:
            raise ValueError(
                f"slug {slug!r} is already used by {existing_name!r}; choose another slug"
            )
        if existing_lang != lang:
            raise ValueError(
                f"slug {slug!r} already exists for language {existing_lang!r}; "
                "choose another --slug (or omit --slug to derive one)"
            )
    return slug, existing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="display name of the clan")
    parser.add_argument("--lang", required=True, help="language of this captured data version")
    parser.add_argument("--slug", help="output slug (default: derived from the clan name and language)")
    parser.add_argument("--capture", default=str(DEFAULT_CAPTURE), help="capture file to export")
    parser.add_argument("--no-build", action="store_true", help="update files but do not run the site build")
    args = parser.parse_args()

    name = args.name.strip()
    lang = args.lang.strip()
    if not name:
        return fail("--name must not be empty")

    try:
        locales, _ = load_locales()
    except ValueError as exc:
        return fail(str(exc))
    if lang not in locales:
        supported = ", ".join(sorted(locales))
        return fail(f"unsupported language {lang!r}; UI languages: {supported}")

    capture_path = Path(args.capture)
    if not capture_path.is_absolute():
        capture_path = ROOT / capture_path

    try:
        data = load_capture(capture_path)
        manifest = load_manifest()
        clans = manifest["clans"]
        slug, existing = choose_slug(name, lang, args.slug, clans)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return fail(str(exc))

    destination = CLAN_DATA_DIR / f"{slug}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(capture_path, destination)

    source = f"data/clans/{slug}.json"
    if existing is None:
        clans.append({
            "slug": slug,
            "name": name,
            "lang": lang,
            "source": source,
        })
        action = "added"
    else:
        existing["name"] = name
        existing["lang"] = lang
        existing["source"] = source
        action = "updated"

    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    captured_at = (data.get("meta") or {}).get("captured_at") if isinstance(data.get("meta"), dict) else None
    print(f"wrote data/clans/{slug}.json ({len(data['items'])} items)")
    print(f"{action} clans.json entry: slug={slug}, name={name}, lang={lang}")
    if captured_at:
        print(f"capture timestamp: {captured_at}")

    if args.no_build:
        print("skipped build (--no-build); run python3 tools/build_site.py before publishing")
    else:
        print("building site...")
        result = subprocess.run([sys.executable, str(BUILD_SCRIPT)], check=False)
        if result.returncode != 0:
            print("site build failed; files were updated but docs/ may be stale", file=sys.stderr)
            return result.returncode
        print(f"review docs/{slug}.html and docs/index.html, then commit and push the changes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
