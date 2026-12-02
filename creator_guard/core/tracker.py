"""Brand-free content piece, post, and metrics tracker (adapted from channel-core)."""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

PLATFORMS = {"TikTok": "TT", "Instagram": "IG", "Facebook": "FB", "YouTube Shorts": "YS", "YouTube": "YT"}
PIECE_STATUS = ["To make", "Ready", "Posted"]
POST_STATUS = ["To make", "Ready", "Scheduled", "Posted", "Planned", "Check", "Dropped"]


def _load(tracker_dir: Path, name: str) -> list[dict[str, Any]]:
    path = tracker_dir / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _save(tracker_dir: Path, name: str, rows: list[dict[str, Any]]) -> None:
    tracker_dir.mkdir(parents=True, exist_ok=True)
    (tracker_dir / f"{name}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")


def init_tracker(tracker_dir: Path, prefix: str = "VID", slots: list[str] | None = None, pillars: list[str] | None = None) -> Path:
    tracker_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = tracker_dir / "tracker_config.json"
    if not cfg_path.exists():
        cfg = {
            "prefix": prefix,
            "slots": slots or ["Main", "Short"],
            "pillars": pillars,
            "platforms": list(PLATFORMS),
        }
        cfg_path.write_text(json.dumps(cfg, indent=1, ensure_ascii=False), encoding="utf-8")
    for table in ("pieces", "posts", "metrics"):
        if not (tracker_dir / f"{table}.json").exists():
            _save(tracker_dir, table, [])
    return tracker_dir


def add_piece(
    tracker_dir: Path,
    item: str,
    hook: str = "",
    slot: str = "Main",
    pillar: str | None = None,
    platforms: list[str] | None = None,
) -> dict[str, Any]:
    cfg = json.loads((tracker_dir / "tracker_config.json").read_text(encoding="utf-8"))
    prefix = cfg["prefix"]
    pieces = _load(tracker_dir, "pieces")
    posts = _load(tracker_dir, "posts")
    num = len(pieces) + 1
    pid = f"{prefix}-{num:03d}"
    piece = {
        "id": pid,
        "slot": slot,
        "pillar": pillar,
        "item": item,
        "hook": hook,
        "status": "To make",
        "created_on": datetime.date.today().isoformat(),
    }
    pieces.append(piece)
    for plat in platforms or cfg.get("platforms") or ["YouTube Shorts"]:
        code = PLATFORMS.get(plat, plat[:2].upper())
        posts.append({
            "post_id": f"{pid}-{code}",
            "piece_id": pid,
            "platform": plat,
            "status": "To make",
            "title": "",
            "caption": "",
            "description": "",
            "posted_date": None,
        })
    _save(tracker_dir, "pieces", pieces)
    _save(tracker_dir, "posts", posts)
    return piece


def validate_tracker(tracker_dir: Path) -> tuple[list[str], list[str]]:
    cfg = json.loads((tracker_dir / "tracker_config.json").read_text(encoding="utf-8"))
    pieces, posts, metrics = _load(tracker_dir, "pieces"), _load(tracker_dir, "posts"), _load(tracker_dir, "metrics")
    errs: list[str] = []
    warns: list[str] = []
    pids = {p["id"] for p in pieces}
    if len(pids) != len(pieces):
        errs.append("duplicate piece ids")
    for p in pieces:
        if p.get("slot") not in cfg.get("slots", []):
            errs.append(f"{p['id']}: invalid slot {p.get('slot')!r}")
        if p.get("status") not in PIECE_STATUS:
            errs.append(f"{p['id']}: invalid status {p.get('status')!r}")
    seen_posts = set()
    for q in posts:
        pid = q.get("post_id")
        if pid in seen_posts:
            errs.append(f"duplicate post_id {pid}")
        seen_posts.add(pid)
        if q.get("piece_id") not in pids:
            errs.append(f"{pid}: unknown piece_id {q.get('piece_id')!r}")
        if q.get("status") not in POST_STATUS:
            errs.append(f"{pid}: invalid status {q.get('status')!r}")
        if q.get("status") == "Posted" and not q.get("posted_date"):
            warns.append(f"{pid}: Posted without posted_date")
    return errs, warns
