#!/usr/bin/env python3
"""Validate the normalized Hogwarts Legacy Polish dialogue manifest."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

REQUIRED_COLUMNS = {"wem_id", "polish_text", "voice", "enabled"}
ID_PATTERN = re.compile(r"^[0-9]+$")
TRUE_VALUES = {"1", "true", "yes", "y"}
FALSE_VALUES = {"0", "false", "no", "n", ""}


def is_enabled(value: str | None) -> bool:
    normalized = (value or "").strip().lower()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    raise ValueError(f"unrecognized enabled value: {value!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()

    if not args.manifest.is_file():
        print(f"ERROR: manifest not found: {args.manifest}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    enabled_count = 0
    disabled_count = 0

    try:
        with args.manifest.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            columns = set(reader.fieldnames or [])
            missing = REQUIRED_COLUMNS - columns
            if missing:
                print(
                    "ERROR: missing CSV columns: " + ", ".join(sorted(missing)),
                    file=sys.stderr,
                )
                return 2

            for line_number, row in enumerate(reader, start=2):
                wem_id = (row.get("wem_id") or "").strip()
                character = (row.get("character") or "").strip()
                polish_text = (row.get("polish_text") or "").strip()
                voice = (row.get("voice") or "").strip()

                try:
                    enabled = is_enabled(row.get("enabled"))
                except ValueError as exc:
                    errors.append(f"line {line_number}: {exc}")
                    continue

                if not wem_id:
                    errors.append(f"line {line_number}: wem_id is empty")
                    continue
                if not ID_PATTERN.fullmatch(wem_id):
                    errors.append(
                        f"line {line_number}: wem_id must be a decimal numeric media ID, got {wem_id!r}"
                    )
                    continue
                if wem_id in seen_ids:
                    errors.append(f"line {line_number}: duplicate wem_id {wem_id}")
                    continue
                seen_ids.add(wem_id)

                if not enabled:
                    disabled_count += 1
                    continue

                enabled_count += 1
                if not polish_text:
                    errors.append(f"line {line_number}: enabled row has empty polish_text")
                if not voice:
                    errors.append(f"line {line_number}: enabled row has empty voice")
                if not character:
                    warnings.append(f"line {line_number}: character label is empty")
                if not (row.get("source_text") or "").strip():
                    warnings.append(f"line {line_number}: source_text is empty")

    except (OSError, UnicodeError, csv.Error) as exc:
        print(f"ERROR: could not read manifest: {exc}", file=sys.stderr)
        return 2

    if not seen_ids:
        warnings.append("manifest contains no dialogue rows yet")

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    print(
        f"Manifest summary: {enabled_count} enabled, "
        f"{disabled_count} disabled, {len(seen_ids)} unique media IDs."
    )
    if errors:
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
