"""Zero-install launcher for CutCheck PreToolUse hook (works with `python -I`)."""
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from creator_guard.hooks_guard import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
