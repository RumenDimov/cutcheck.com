"""Zero-install launcher for the CutCheck stdio MCP server (works with `python -I`)."""
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from creator_guard.mcp_server import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
