#!/usr/bin/env python3
"""Validate and normalise the shared migration inventory used by the Labs home and catalogue."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITES = ROOT / "content/data/sites.json"
STATS = ROOT / "content/data/migration-stats.json"


def normalise(entry: dict) -> dict:
    entry = dict(entry)
    value = entry.get("page_count")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0 or int(value) != value:
        raise ValueError(f"{entry.get('slug')}: page_count must be a positive integer, got {value!r}")
    entry["page_count"] = int(value)
    expected_label = f"{entry['page_count']:,} pages"
    label = entry.get("corpus_label")
    if label is None:
        entry["corpus_label"] = expected_label
    elif label != expected_label:
        raise ValueError(f"{entry.get('slug')}: corpus_label must be standardised as {expected_label!r}, got {label!r}")
    for key in ("name", "slug", "page", "description", "category", "status", "upstream_framework"):
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            raise ValueError(f"{entry.get('slug')}: missing {key}")
    return entry


def load_and_validate(path: Path = SITES, stats_path: Path = STATS) -> tuple[list[dict], dict]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("migration inventory must be a non-empty JSON list")
    entries = [normalise(e) for e in entries]
    slugs = [e["slug"] for e in entries]
    if len(slugs) != len(set(slugs)):
        raise ValueError("duplicate migration slug in inventory")
    archives_path = ROOT / "content/data/archives.json"
    if archives_path.exists():
        archives = json.loads(archives_path.read_text(encoding="utf-8")).get("histories", [])
        archived_slugs = {a["slug"] for a in archives}
        overlap = sorted(archived_slugs & set(slugs))
        if overlap:
            raise ValueError(f"historical report pages double-counted in inventory: {overlap}")
        consolidated = {a.get("consolidated") for a in archives if a.get("consolidated")}
        missing = sorted(consolidated - set(slugs))
        if missing:
            raise ValueError(f"consolidated report missing from inventory: {missing}")
    ordered = sorted(entries, key=lambda e: (-e["page_count"], e["slug"]))
    if entries != ordered:
        raise ValueError("migration inventory must be sorted by numeric page_count descending")
    total = sum(e["page_count"] for e in entries)
    stats = {
        "experiments": len(entries),
        "verified_pages": total,
        "verified_pages_label": f"{total:,}",
        "largest_slug": ordered[0]["slug"],
        "largest_page_count": ordered[0]["page_count"],
        "largest_corpus_label": ordered[0]["corpus_label"],
    }
    if stats_path.exists():
        current = json.loads(stats_path.read_text(encoding="utf-8"))
        if current != stats:
            raise ValueError("migration-stats.json is out of date; run scripts/migration_inventory.py --write")
    else:
        raise ValueError("migration-stats.json is missing; run scripts/migration_inventory.py --write")
    return entries, stats


def write() -> tuple[list[dict], dict]:
    entries = json.loads(SITES.read_text(encoding="utf-8"))
    entries = [normalise(e) for e in entries]
    entries.sort(key=lambda e: (-e["page_count"], e["slug"]))
    total = sum(e["page_count"] for e in entries)
    stats = {
        "experiments": len(entries),
        "verified_pages": total,
        "verified_pages_label": f"{total:,}",
        "largest_slug": entries[0]["slug"],
        "largest_page_count": entries[0]["page_count"],
        "largest_corpus_label": entries[0]["corpus_label"],
    }
    SITES.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    STATS.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return entries, stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="normalise/sort inventory and rewrite aggregate stats")
    args = ap.parse_args()
    if args.write:
        entries, stats = write()
    else:
        entries, stats = load_and_validate()
    print(json.dumps({"experiments": stats["experiments"], "verified_pages": stats["verified_pages"], "largest": entries[0]["name"]}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
