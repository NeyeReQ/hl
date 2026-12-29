#!/usr/bin/env python3
"""Generate one Polish TTS MP3 for every enabled row in a dialogue CSV."""

from __future__ import annotations

import argparse
import asyncio
import csv
import re
import sys
from pathlib import Path

import edge_tts

ID_PATTERN = re.compile(r"^[0-9]+$")
TRUE_VALUES = {"1", "true", "yes", "y"}
FALSE_VALUES = {"0", "false", "no", "n", ""}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--rate", default="+0%", help="Speaking rate, e.g. -10%% or +5%%")
    parser.add_argument("--volume", default="+0%", help="Volume adjustment, e.g. +0%%")
    parser.add_argument("--pitch", default="+0Hz", help="Pitch adjustment, e.g. -2Hz")
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def enabled(value: str | None) -> bool:
    normalized = (value or "").strip().lower()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    raise ValueError(f"unrecognized enabled value: {value!r}")


def load_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Manifest not found: {path}")

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"wem_id", "polish_text", "voice", "enabled"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))

        for line_number, raw in enumerate(reader, start=2):
            row = {key: (value or "").strip() for key, value in raw.items() if key}
            if not enabled(row.get("enabled")):
                continue
            media_id = row.get("wem_id", "")
            text = row.get("polish_text", "")
            voice = row.get("voice", "")
            if not ID_PATTERN.fullmatch(media_id):
                raise ValueError(
                    f"Line {line_number}: wem_id must be a decimal numeric ID, got {media_id!r}"
                )
            if media_id in seen:
                raise ValueError(f"Line {line_number}: duplicate wem_id {media_id}")
            if not text:
                raise ValueError(f"Line {line_number}: polish_text is empty for {media_id}")
            if not voice:
                raise ValueError(f"Line {line_number}: voice is empty for {media_id}")
            seen.add(media_id)
            rows.append(row)
    return rows


async def generate_one(
    row: dict[str, str],
    output_dir: Path,
    semaphore: asyncio.Semaphore,
    args: argparse.Namespace,
) -> tuple[str, bool, str]:
    media_id = row["wem_id"]
    destination = output_dir / f"{media_id}.mp3"
    if destination.exists() and not args.overwrite:
        return media_id, False, "already exists (skipped)"

    async with semaphore:
        temporary = output_dir / f"{media_id}.partial.mp3"
        last_error: Exception | None = None
        for attempt in range(1, args.retries + 1):
            try:
                communicate = edge_tts.Communicate(
                    text=row["polish_text"],
                    voice=row["voice"],
                    rate=args.rate,
                    volume=args.volume,
                    pitch=args.pitch,
                )
                await communicate.save(str(temporary))
                if not temporary.is_file() or temporary.stat().st_size == 0:
                    raise RuntimeError("TTS returned an empty audio file")
                temporary.replace(destination)
                return media_id, True, f"generated with {row['voice']}"
            except Exception as exc:  # provider/network errors need a retry
                last_error = exc
                temporary.unlink(missing_ok=True)
                if attempt < args.retries:
                    await asyncio.sleep(min(2 ** attempt, 10))

        return media_id, False, f"FAILED after {args.retries} attempt(s): {last_error}"


async def run(args: argparse.Namespace) -> int:
    if args.concurrency < 1:
        print("ERROR: --concurrency must be at least 1", file=sys.stderr)
        return 2
    if args.retries < 1:
        print("ERROR: --retries must be at least 1", file=sys.stderr)
        return 2

    try:
        rows = load_rows(args.manifest)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    args.output.mkdir(parents=True, exist_ok=True)
    semaphore = asyncio.Semaphore(args.concurrency)
    tasks = [
        generate_one(row, args.output, semaphore, args)
        for row in rows
    ]

    generated = 0
    skipped = 0
    failed = 0
    for result in await asyncio.gather(*tasks):
        media_id, created, message = result
        print(f"{media_id}: {message}")
        if message.startswith("FAILED"):
            failed += 1
        elif created:
            generated += 1
        else:
            skipped += 1

    print(
        f"Finished: {generated} generated, {skipped} skipped, "
        f"{failed} failed, {len(rows)} enabled rows."
    )
    return 1 if failed else 0


def main() -> int:
    return asyncio.run(run(parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
