# Nakadachi Archive AI

Nakadachi Archive AI provides on-demand local archive search for ChatGPT, Work, and Codex.

Search opens the index read-only and leaves source files in their existing locations.

## Local locations

- Code repository: https://github.com/nakadachikouhey-design/NakadachiArchiveAI
- Mac checkout: `/Users/phikohey/KIO/NakadachiArchiveAI`
- Generated indexes, knowledge runs, assistant packs, state and logs: `/Users/phikohey/NakadachiArchiveAI`
- These directories have different responsibilities; do not merge or delete one as a duplicate.
- Output retention and protected recovery data: [storage retention](docs/storage-retention.md).

## Structure

```text
NakadachiArchiveAI/
├── README.md
├── requirements.txt
├── config/
│   ├── config.yaml
│   └── project_profiles.json
├── scripts/
│   ├── run_archive.sh
│   ├── run_assistant.sh
│   ├── run_knowledge_engine.sh
│   └── run_full_update.sh
└── src/
    ├── ai_classifier.py
    ├── assistant_ai.py
    ├── classify_rules.py
    ├── exporter.py
    ├── extractors.py
    ├── knowledge_engine.py
    ├── scan_archive.py
    └── search_archive.py
```

## Run Indexing

```bash
cd "/Users/phikohey/KIO/NakadachiArchiveAI"
./scripts/run_archive.sh
```

Safe preflight:

```bash
./scripts/run_archive.sh --dry-run --limit 100
```

Full update for the index, Knowledge Engine, and all AI assistant packs:

```bash
./scripts/run_full_update.sh
```

The search service starts on request through MCP stdio. Scheduled refresh and the local-node GitHub monitor, retry, and repair commands have been retired.

Outputs are written to:

```text
~/NakadachiArchiveAI/output/
~/NakadachiArchiveAI/logs/
~/NakadachiArchiveAI/state/
```

Generated files include:

- `archive_index.csv`
- `archive_index.json`
- `archive_index.sqlite`
- `duplicate_report.csv`
- `duplicate_report.json`
- `summary.md`

Existing output files are not overwritten; timestamped files are created. After a successful export, timestamped `archive_index_*` and `duplicate_report_*` outputs retain the latest three generations. Files with the same timestamp form one generation, including SQLite sidecar files. Older generations are deleted only after all normal files for the new generation exist, and every deletion is written to the application log. A failed or incomplete generation does not trigger deletion. Untimestamped baseline files, summaries, and other output files are unchanged.

## Search

```bash
python3 src/search_archive.py search "KIO"
python3 src/search_archive.py context "大阪文化万博 助成金" --limit 8
python3 src/search_archive.py related "ロクソフェス" --format markdown
python3 src/search_archive.py inspect --format markdown
```

The SQLite database includes the `ai_search_documents` view for direct AI/SQL access.

By default, CLI search and historical discovery select the newest usable timestamped SQLite index by generation name. CLI search accepts `--db` to select a specific file.

```bash
python3 src/kio_mcp_server.py
python3 src/historical_works_discovery.py
```

MCP exposes `archive_search` for SQLite search and `file_search` for current files and folders on mounted volumes, including `/Volumes/Trancend`. Historical discovery generates reports when explicitly invoked. CLI search can return JSON on request with `--format json`.

## AI Knowledge Engine

```bash
./scripts/run_knowledge_engine.sh
python3 -B src/knowledge_engine.py status
```

Knowledge Engine outputs are written to timestamped folders:

```text
~/NakadachiArchiveAI/knowledge_engine/run_YYYYMMDD_HHMMSS/
```

Each run contains:

- `knowledge_manifest.json`
- `AI_KNOWLEDGE_ENGINE.md`
- `knowledge_graph.json`
- `knowledge_engine.sqlite`
- `project_maps/*.md`
- `task_briefs/*.md`

AI should start from `knowledge_manifest.json`, open the relevant project map, then use the task brief for planning, marketing, sales, grant applications, presentation creation, or decision support.

## AI Business Assistant

```bash
./scripts/run_assistant.sh list-projects
./scripts/run_assistant.sh ask "KIOの助成金申請に使える実績資料を探して申請骨子を作る"
./scripts/run_assistant.sh brief osaka_fringe --task grant --limit 12
./scripts/run_assistant.sh ask "ロクソドンタブラックの営業用プレゼン構成を作る" --task presentation --limit 12
./scripts/run_assistant.sh build-packs --task all
```

Assistant outputs are written to:

```text
~/NakadachiArchiveAI/assistant_output/
```

Current project profiles:

- KIO
- ロクソドンタブラック
- Osaka Fringe / 大阪文化万博
- Osaka Culture Quest
- なにわ大賞
- TACT/FEST
- 阿倍野区民センター

Assistant packets include retrieved evidence, related materials, task frames, and practical draft outputs for:

- 企画立案
- マーケティング
- 営業・提案
- 助成金申請
- 資料作成
- プレゼン資料作成
- 意思決定

The assistant uses the latest generated SQLite index automatically. It searches indexed file metadata, extracted text, OCR text, and AI classification fields, then creates evidence-backed drafts without changing source files.

## Safety

- Source files are read-only inputs.
- Existing folder structures are never changed.
- Symbolic links are not followed.
- Missing optional scan roots, such as an unplugged HDD, are warnings rather than file-processing errors.
- Permission errors are logged and scanning continues.
- Automatic refresh only creates indexes, knowledge maps, logs, and state files under `~/NakadachiArchiveAI/`.

## Optional System Tools

The system works with Python standard library only. Optional tools improve extraction:

- `pdftotext`: PDF text extraction
- `tesseract`: OCR
- `ffprobe`: video/audio metadata
- `mdls`: macOS metadata fallback
