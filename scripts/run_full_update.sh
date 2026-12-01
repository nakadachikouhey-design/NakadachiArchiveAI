#!/bin/zsh
set -e

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"

DRY_RUN=0
for arg in "$@"; do
  if [ "$arg" = "--dry-run" ]; then
    DRY_RUN=1
  fi
done

python3 -B src/scan_archive.py "$@"
if [ "$DRY_RUN" = "1" ]; then
  exit 0
fi

LATEST_DB="$(PYTHONPATH=src python3 -B -c 'import search_archive; print(search_archive.resolve_db_path())')"
if [ ! -f "$LATEST_DB" ]; then
  echo "No archive SQLite database found" >&2
  exit 1
fi

# Historical Works Discovery uses the newest archive database automatically.
python3 -B src/historical_works_discovery.py
python3 -B src/knowledge_engine.py build --db "$LATEST_DB" --limit 50
python3 -B src/assistant_ai.py build-packs --db "$LATEST_DB" --task all --limit 50
