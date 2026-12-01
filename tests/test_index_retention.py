import logging
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import ANY, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from exporter import ArchiveExporter
from index_retention import prune_output_generations


class RetentionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.stamps = [f"2026090{day}_000000" for day in range(1, 6)]
        self.suffixes = {
            "archive_index": (".csv", ".json", ".sqlite", ".sqlite-shm", ".sqlite-wal"),
            "duplicate_report": (".csv", ".json"),
        }
        for stamp in self.stamps:
            for family, suffixes in self.suffixes.items():
                for suffix in suffixes:
                    (self.root / f"{family}_{stamp}{suffix}").write_text(stamp)
        (self.root / "archive_index.sqlite").write_text("baseline")
        (self.root / "summary_20260901_000000.md").write_text("summary")
        (self.root / "original.mov").write_bytes(b"original")

    def test_keeps_latest_three_generations_and_logs_deletions(self) -> None:
        with self.assertLogs("retention-test", logging.INFO) as captured:
            deleted = prune_output_generations(
                self.root,
                self.stamps[-1],
                logger=logging.getLogger("retention-test"),
            )

        self.assertEqual(len(deleted), 14)
        for family, suffixes in self.suffixes.items():
            for stamp in self.stamps[:2]:
                for suffix in suffixes:
                    self.assertFalse((self.root / f"{family}_{stamp}{suffix}").exists())
            for stamp in self.stamps[-3:]:
                for suffix in suffixes:
                    self.assertTrue((self.root / f"{family}_{stamp}{suffix}").exists())
        self.assertIn("Output retention deleted:", "\n".join(captured.output))
        self.assertEqual((self.root / "archive_index.sqlite").read_text(), "baseline")
        self.assertEqual((self.root / "original.mov").read_bytes(), b"original")
        self.assertTrue((self.root / "summary_20260901_000000.md").exists())

    def test_incomplete_new_generation_preserves_existing_generations(self) -> None:
        missing = self.root / f"duplicate_report_{self.stamps[-1]}.json"
        missing.unlink()

        deleted = prune_output_generations(self.root, self.stamps[-1])

        self.assertEqual(deleted, [])
        self.assertTrue((self.root / f"archive_index_{self.stamps[0]}.sqlite").exists())
        self.assertTrue((self.root / f"duplicate_report_{self.stamps[0]}.csv").exists())

    def test_export_failure_does_not_start_retention(self) -> None:
        exporter = ArchiveExporter(
            self.root / "failed-export",
            datetime(2026, 9, 12, 12, 0, 0),
            {},
        )
        with patch.object(exporter, "_write_duplicate_reports", side_effect=RuntimeError("failed")):
            with patch("index_retention.prune_output_generations") as prune:
                with self.assertRaises(RuntimeError):
                    exporter.finish(datetime(2026, 9, 12, 12, 1, 0), [])
                prune.assert_not_called()
        exporter._db.close()

    def test_successful_timestamped_export_starts_retention(self) -> None:
        output_dir = self.root / "successful-export"
        output_dir.mkdir()
        for name in ("archive_index.csv", "archive_index.json", "archive_index.sqlite", "summary.md"):
            (output_dir / name).write_text("baseline")
        exporter = ArchiveExporter(
            output_dir,
            datetime(2026, 9, 12, 12, 0, 0),
            {},
        )

        with patch("index_retention.prune_output_generations") as prune:
            exporter.finish(datetime(2026, 9, 12, 12, 1, 0), [])

        prune.assert_called_once_with(
            output_dir,
            "20260912_120000",
            logger=ANY,
        )

    def test_retention_error_does_not_change_export_success(self) -> None:
        output_dir = self.root / "retention-error"
        output_dir.mkdir()
        for name in ("archive_index.csv", "archive_index.json", "archive_index.sqlite", "summary.md"):
            (output_dir / name).write_text("baseline")
        exporter = ArchiveExporter(
            output_dir,
            datetime(2026, 9, 12, 13, 0, 0),
            {},
        )

        with patch(
            "index_retention.prune_output_generations",
            side_effect=RuntimeError("retention failed"),
        ):
            with self.assertLogs("exporter", logging.ERROR):
                outputs = exporter.finish(datetime(2026, 9, 12, 13, 1, 0), [])

        self.assertTrue(outputs["sqlite"].exists())


if __name__ == "__main__":
    unittest.main()
