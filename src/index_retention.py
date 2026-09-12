"""Retention for timestamped, reproducible archive output generations."""
from __future__ import annotations

import logging
import re
from pathlib import Path


KEEP_GENERATIONS = 3
STAMP_PATTERN = r"\d{8}_\d{6}"
GENERATION_FILE = re.compile(
    r"^(archive_index|duplicate_report)_(" + STAMP_PATTERN + r")"
    r"(\.csv|\.json|\.sqlite|\.sqlite-shm|\.sqlite-wal)$"
)
REQUIRED_OUTPUTS = {
    "archive_index": (".csv", ".json", ".sqlite"),
    "duplicate_report": (".csv", ".json"),
}


def prune_output_generations(
    output_dir: Path,
    completed_stamp: str,
    keep: int = KEEP_GENERATIONS,
    logger: logging.Logger | None = None,
) -> list[Path]:
    """Delete generations older than ``keep`` after a complete new export."""
    log = logger or logging.getLogger(__name__)
    output_dir = Path(output_dir)
    if keep < 1:
        raise ValueError("keep must be at least 1")
    if not re.fullmatch(STAMP_PATTERN, completed_stamp):
        raise ValueError(f"invalid generation timestamp: {completed_stamp}")
    if output_dir.is_symlink():
        log.warning("Output retention skipped for symlink directory: %s", output_dir)
        return []

    # Fail closed unless every normal output from the just-completed export exists.
    for family, suffixes in REQUIRED_OUTPUTS.items():
        for suffix in suffixes:
            path = output_dir / f"{family}_{completed_stamp}{suffix}"
            if not path.is_file() or path.is_symlink():
                log.warning("Output retention skipped; completed generation is incomplete: %s", path)
                return []

    generations: dict[str, dict[str, list[Path]]] = {
        family: {} for family in REQUIRED_OUTPUTS
    }
    for path in output_dir.iterdir():
        match = GENERATION_FILE.fullmatch(path.name)
        if match and path.is_file() and not path.is_symlink():
            family, stamp = match.group(1), match.group(2)
            generations[family].setdefault(stamp, []).append(path)

    deleted: list[Path] = []
    for family, by_stamp in generations.items():
        stamps = sorted(by_stamp, reverse=True)
        for stamp in stamps[keep:]:
            removed_generation: list[Path] = []
            for path in sorted(by_stamp[stamp]):
                try:
                    path.unlink()
                except OSError:
                    log.exception("Output retention failed to delete: %s", path)
                else:
                    deleted.append(path)
                    removed_generation.append(path)
                    log.info("Output retention deleted: %s", path)
            if removed_generation:
                log.info(
                    "Output retention removed %s generation %s (%d files)",
                    family,
                    stamp,
                    len(removed_generation),
                )

    return deleted
