# Storage and retention

Updated: 2026-10-29 JST. This document describes the current implementation and the conditions for later housekeeping; it does not enable a new deletion job.

## Ownership

- `/Users/phikohey/KIO/NakadachiArchiveAI`: application code.
- `/Users/phikohey/NakadachiArchiveAI`: generated data and operational state.
- Original archive materials remain read-only. Runtime directories are not duplicate source checkouts.

## Existing index retention

`src/index_retention.py` keeps three timestamped generations of `archive_index` and `duplicate_report`. `src/exporter.py` calls it only after the new export finishes and closes SQLite. A generation includes the corresponding SQLite sidecars. Untimestamped baseline files, summaries, knowledge-engine runs and assistant packs are outside this rule.

## Protected data

Preserve `state/`, `agent_state/`, migration backups, active locks, logs needed for diagnosis, and referenced output generations. Do not delete a SQLite database separately from a recovery-consistent set of its WAL/SHM files. Old launch and repair state may still be needed for diagnosis. Confirm that any historical writer has stopped before changing its data.

## Future retention review

Before archiving old `knowledge_engine/run_*` or `assistant_output` generations, identify the latest successful generation, baseline releases and referenced evidence. Record original path, generation, checksum, archive location and recovery method. Set a retention period only after these dependencies and an independently usable backup are confirmed. Do not apply the index's three-generation policy to these other outputs by assumption.

For logs, rotate closed historical files with a defined retention period; preserve the current writer's log. The 2026-10-29 maintenance did not change jobs or runtime-data retention.

## On-demand search

CLI search, historical discovery, and MCP archive search read only SQLite. Keep the latest verified database and a verified previous generation for recovery. A fallback index can be selected with `search_archive.py --db`. The timestamped CSV and JSON exports are generated from SQLite by the legacy exporter. Verify references outside the search service and restore capability before removing those exports. Validate a snapshot with `PRAGMA integrity_check` before promoting it or removing its fallback.
