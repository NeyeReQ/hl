from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "tools" / "validate_manifest.py"
HEADERS = ["wem_id", "character", "source_text", "polish_text", "voice", "enabled", "notes"]


class ManifestValidatorTests(unittest.TestCase):
    def run_validator(self, rows: list[dict[str, str]]) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest = Path(temp_dir) / "dialogue.csv"
            with manifest.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=HEADERS)
                writer.writeheader()
                writer.writerows(rows)

            return subprocess.run(
                [sys.executable, str(VALIDATOR), "--manifest", str(manifest)],
                capture_output=True,
                text=True,
                check=False,
            )

    def test_valid_enabled_row_passes(self) -> None:
        result = self.run_validator([{
            "wem_id": "123456789",
            "character": "Example",
            "source_text": "Original",
            "polish_text": "Polski tekst",
            "voice": "pl-PL-MarekNeural",
            "enabled": "true",
            "notes": "",
        }])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Validation passed", result.stdout)

    def test_enabled_row_without_polish_text_fails(self) -> None:
        result = self.run_validator([{
            "wem_id": "123456789",
            "character": "Example",
            "source_text": "Original",
            "polish_text": "",
            "voice": "pl-PL-MarekNeural",
            "enabled": "true",
            "notes": "",
        }])
        self.assertEqual(result.returncode, 1)
        self.assertIn("empty polish_text", result.stderr)

    def test_duplicate_media_id_fails(self) -> None:
        first = {
            "wem_id": "123456789",
            "character": "A",
            "source_text": "One",
            "polish_text": "Jeden",
            "voice": "pl-PL-MarekNeural",
            "enabled": "true",
            "notes": "",
        }
        second = dict(first, character="B")
        result = self.run_validator([first, second])
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate wem_id", result.stderr)

    def test_unknown_enabled_value_fails(self) -> None:
        result = self.run_validator([{
            "wem_id": "123456789",
            "character": "Example",
            "source_text": "Original",
            "polish_text": "Polski tekst",
            "voice": "pl-PL-MarekNeural",
            "enabled": "sometimes",
            "notes": "",
        }])
        self.assertEqual(result.returncode, 1)
        self.assertIn("unrecognized enabled value", result.stderr)


if __name__ == "__main__":
    unittest.main()
