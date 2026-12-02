"""Claude Code PreToolUse safety hook: blocks unguarded live upload commands unless --dry-run or QC verified."""
from __future__ import annotations

import json
import re
import sys

RISKY_UPLOAD = re.compile(r"\b(publish\.py|ig_insights\.py\s+publish)\b")
LIVE_FLAG = re.compile(r"(--upload|--apply)\b")


def evaluate_command(command: str) -> tuple[bool, str | None]:
    """Return (allowed, block_reason). Only flags live publish/upload scripts lacking confirmation."""
    if RISKY_UPLOAD.search(command) and LIVE_FLAG.search(command):
        return (
            False,
            "CutCheck safety hook: live upload flag (--upload/--apply) detected. "
            "Run dry-run + /cutcheck:qc + /cutcheck:fact-check first, and let the user confirm live publishing.",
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
