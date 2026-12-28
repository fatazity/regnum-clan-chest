#!/usr/bin/env python3
"""Extract Champions of Regnum item text tables from the local game data.

The game ships its localized text tables inside dataN.sdb, indexed by
dataN.idx.  Only the TEXT::eng_* tables are needed here: item names and
descriptions are plain key/value tables, which gives us a local catalog for
verifying OCR output and for normalising item names.

Usage:
    python3 extract_item_catalog.py [--data-dir ~/regnum] [--out data/item_catalog.json]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import struct
from pathlib import Path

PREFIX = b"\x04\x00\x00\x00TEXT"


def _parse_table(sdb: bytes, offset: int, subname: bytes) -> dict[str, str]:
    """Parse one TEXT:: sub-resource from the SDB at *offset*.

    Layout (measured against data5.sdb):
        INDXPAR ... header ...
        <len32> "TEXT" <len32> <subname>
        16 zero bytes
        repeat:
            <len32> key <byte 0x02> <len32> <len bytes of value>
    """
    head = PREFIX + struct.pack("<I", len(subname)) + subname
    pos = sdb.find(head, offset, offset + 8192)
    if pos < 0:
        raise ValueError(f"TEXT header not found for {subname!r} at {offset:#x}")
    p = pos + len(head)
    # 16 alignment bytes between the header and the first entry.
    if sdb[p:p + 16] != b"\x00" * 16:
        raise ValueError(f"unexpected alignment bytes for {subname!r}")
    p += 16

    entries: dict[str, str] = {}
    while p + 8 <= len(sdb):
        keylen = struct.unpack_from("<I", sdb, p)[0]
        if not (0 < keylen <= 64):
            break
        key_bytes = sdb[p + 4:p + 4 + keylen]
        if len(key_bytes) != keylen or any(b < 0x20 or b > 0x7E for b in key_bytes):
            break
        p += 4 + keylen
        if sdb[p] != 2:
            break
        p += 1
        vallen = struct.unpack_from("<I", sdb, p)[0]
        p += 4
        if p + vallen > len(sdb):
            break
        value = sdb[p:p + vallen].decode("utf-8", "replace")
        p += vallen
        entries[key_bytes.decode("ascii")] = value
    return entries


def extract(data_dir: Path, lang: str = "eng") -> dict:
    idx_path = data_dir / "data5.idx"
    sdb_path = data_dir / "data5.sdb"
    idx = idx_path.read_bytes()
    sdb = sdb_path.read_bytes()

    tables: dict[str, dict[str, str]] = {}
    needle = f"TEXT::{lang}_".encode("ascii")
    start = 0
    while True:
        j = idx.find(needle, start)
        if j < 0:
            break
        name_end = idx.find(b"\x00", j)
        subname = idx[j:name_end].decode("latin1")
        # The resource record stores offset/sizeA/sizeB before the subname.
        offset = struct.unpack_from("<I", idx, j - 14)[0]
        try:
            tables[subname] = _parse_table(sdb, offset, subname.split("::", 1)[1].encode("ascii"))
        except ValueError as exc:
            print(f"warning: {subname}: {exc}")
        start = j + 1

    names = tables.get(f"TEXT::{lang}_item_template_display_name", {})
    descriptions = tables.get(f"TEXT::{lang}_item_template_description", {})

    items = {}
    for template_id, name in names.items():
        items[template_id] = {
            "template_id": template_id,
            "name": name,
            "description": descriptions.get(template_id, ""),
        }

    return {
        "source": {
            "data_files": ["data5.idx", "data5.sdb"],
            "language": lang,
            "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "note": "Names/descriptions only. Numeric item stats are server-side "
                    "(Hole_DB_Client); capture them from the in-game tooltip.",
        },
        "counts": {
            "names": len(names),
            "descriptions": len(descriptions),
            "items": len(items),
        },
        "items": items,
        "tables": tables,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(Path.home() / "regnum"))
    ap.add_argument("--lang", default="eng")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data" / "item_catalog.json"))
    args = ap.parse_args()

    result = extract(Path(args.data_dir), args.lang)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KiB)")
    print("counts:", result["counts"])


if __name__ == "__main__":
    main()
