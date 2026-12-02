"""Environment diagnostics for cutcheck (zero-network local check)."""
from __future__ import annotations

import importlib
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any

from creator_guard.config import has_pro


def _check_binary(name: str, version_arg: str = "-version") -> dict[str, Any]:
    path = shutil.which(name)
    if not path:
        return {"ok": False, "path": None, "detail": f"{name} not found on PATH"}
    try:
        res = subprocess.run([path, version_arg], capture_output=True, text=True, timeout=5)
        first = (res.stdout or res.stderr).strip().splitlines()[0] if (res.stdout or res.stderr) else "ok"
        return {"ok": res.returncode == 0, "path": path, "detail": first[:120]}
    except Exception as exc:
        return {"ok": False, "path": path, "detail": str(exc)}


def _check_import(mod: str, label: str, required_for: str) -> dict[str, Any]:
    try:
        importlib.import_module(mod)
        return {"ok": True, "module": mod, "label": label, "required_for": required_for}
    except ImportError:
        return {"ok": False, "module": mod, "label": label, "required_for": required_for}


def _check_ollama(host: str = "http://localhost:11434") -> dict[str, Any]:
    try:
        with urllib.request.urlopen(host.rstrip("/") + "/api/tags", timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in data.get("models", [])]
            return {"ok": True, "optional": True, "host": host, "models": models}
    except urllib.error.HTTPError as exc:
        exc.close()
        return {"ok": False, "optional": True, "host": host, "models": [], "detail": "Not running (optional; Claude backend works without it)"}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {"ok": False, "optional": True, "host": host, "models": [], "detail": "Not running (optional; Claude backend works without it)"}


def run_doctor(ollama_host: str = "http://localhost:11434") -> dict[str, Any]:
    """Inspect binaries, optional Python packages, Pro tier availability, and optional Ollama."""
    binaries = {
        "ffmpeg": _check_binary("ffmpeg"),
        "ffprobe": _check_binary("ffprobe"),
    }
    packages = [
        _check_import("PIL", "Pillow", "dHash cover/thumbnail deduplication & contact sheets"),
        _check_import("numpy", "NumPy", "SSIM loop similarity & image math"),
        _check_import("rapidocr_onnxruntime", "RapidOCR", "OCR safe-zone & text verification"),
        _check_import("spellchecker", "pyspellchecker", "Offline overlay spellcheck"),
    ]
    ollama = _check_ollama(ollama_host)
    core_ok = binaries["ffmpeg"]["ok"] and binaries["ffprobe"]["ok"]
    return {
        "python": sys.version.split()[0],
        "tier": "pro" if has_pro() else "core",
        "core_ready": core_ok,
        "binaries": binaries,
        "packages": packages,
        "ollama": ollama,
    }


def format_doctor(report: dict[str, Any]) -> str:
    lines = [
        f"CutCheck Doctor (tier: {report['tier']}, Python {report['python']})",
        f"Core ready (FFmpeg/FFprobe): {'YES' if report['core_ready'] else 'NO'}",
        "Tier is determined by installed CutCheck code; optional Python packages do not unlock Pro.",
        "",
        "Binaries:",
    ]
    for name, info in report["binaries"].items():
        mark = "OK  " if info["ok"] else "MISS"
        lines.append(f"  [{mark}] {name}: {info['detail']}")
    lines.append("\nOptional Python packages (`pip install cutcheck[all]`):")
    for pkg in report["packages"]:
        mark = "OK  " if pkg["ok"] else "MISS"
        lines.append(f"  [{mark}] {pkg['label']} -> {pkg['required_for']}")
    ol = report["ollama"]
    lines.append("\nOptional local AI (Ollama):")
    if ol["ok"]:
        lines.append(f"  [OK  ] {ol['host']} (models: {', '.join(ol['models']) or 'none pulled'})")
    else:
        lines.append(f"  [SKIP] {ol['detail']}")
    return "\n".join(lines)
