#!/bin/zsh -l
# Double-click to rebuild the next session's PDF from its run sheet and cast sheet, and open it.
cd "${0:A:h}" || exit 1
uv run --quiet _Tools/print_session.py "$@"
