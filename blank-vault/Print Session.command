#!/bin/zsh -l
# Double-click to rebuild the next session's PDF from its run sheet and cast sheet, and open it.
cd "${0:A:h}" || exit 1
if ! command -v uv >/dev/null; then
  echo "Nothing printed: this needs uv. Install it from https://docs.astral.sh/uv/ then try again."
  echo "Or print from Obsidian: open each sheet and run Export to PDF from the command palette."
  exit 1
fi
uv run --quiet _Tools/print_session.py "$@"
