"""Claude Code PreToolUse hook for common publish.py live-upload invocations."""
from __future__ import annotations

import json
import re
import sys

RISKY_UPLOAD = re.compile(r"\bpublish\.py\b", re.I)
LIVE_FLAG = re.compile(r"(--upload|--apply)\b")


def evaluate_command(command: str) -> tuple[bool, str | None]:
    """Return (allowed, block_reason). Only flags live publish/upload scripts lacking confirmation."""
    if RISKY_UPLOAD.search(command) and LIVE_FLAG.search(command):
        return (
            False,
            "CutCheck blocked a publish.py command with a live flag (--upload/--apply). "
            "Review the command and run it manually only when you intend to publish.",
        )
    return True, None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except ValueError:
        return 0
    command = (payload.get("tool_input") or {}).get("command", "")
    allowed, reason = evaluate_command(command)
    if not allowed:
        print(json.dumps({"decision": "block", "reason": reason}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
