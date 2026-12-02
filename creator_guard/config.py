"""Project configuration and playbook loader (zero hardcoded user paths)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PACKAGE_DIR = Path(__file__).resolve().parent
PLAYBOOKS_DIR = PACKAGE_DIR / "playbooks"

DEFAULT_CONFIG: dict[str, Any] = {
    "project": "default",
    "episodes_dir": "episodes",
    "output_dir": "output",
    "evidence_register": "evidence-register.md",
    "claims_register": "claims.json",
    "tracker_dir": "Tracker",
    "qc": {
        "frame1_hook": False,
        "loop": False,
        "bans": [],
        "words": [],
        "lufs_target": -14.0,
        "lufs_tolerance": 1.0,
        "true_peak_max": -1.5,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def find_config(start: Path | None = None) -> Path | None:
    """Walk upward from start (or cwd) looking for cutcheck.json."""
    cur = (start or Path.cwd()).resolve()
    if cur.is_file():
        cur = cur.parent
    for directory in (cur, *cur.parents):
        candidate = directory / "cutcheck.json"
        if candidate.is_file():
            return candidate
    return None


def load_config(config_path: str | Path | None = None, start: Path | None = None) -> tuple[dict[str, Any], Path]:
    """Load cutcheck.json merged with DEFAULT_CONFIG, returning (config, project_root)."""
    path = Path(config_path).resolve() if config_path else find_config(start)
    if path is None:
        return json.loads(json.dumps(DEFAULT_CONFIG)), (start or Path.cwd()).resolve()
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Config at {path} must be a JSON object")
    return _deep_merge(DEFAULT_CONFIG, raw), path.parent


def load_playbook(platform: str) -> dict[str, Any]:
    """Load a bundled platform playbook JSON by id (tiktok, instagram, youtube-short, youtube-long, common)."""
    target = PLAYBOOKS_DIR / f"{platform}.json"
    if not target.is_file():
        available = ", ".join(sorted(p.stem for p in PLAYBOOKS_DIR.glob("*.json")))
        raise ValueError(f"Unknown playbook {platform!r}; available: {available}")
    return json.loads(target.read_text(encoding="utf-8"))


def has_pro() -> bool:
    """True when Pro modules are installed alongside Core."""
    try:
        import importlib
        importlib.import_module("creator_guard.pro.qc_video")
        return True
    except ImportError:
        return False
