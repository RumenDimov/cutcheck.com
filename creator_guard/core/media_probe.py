"""FFmpeg/FFprobe media inspection: metadata, -14 LUFS loudness, SSIM loop check, frame & sheet extraction."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def run_ffmpeg(*args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["ffmpeg", "-v", "error", *args], capture_output=True, check=check)


def probe_video(video_path: str | Path) -> dict[str, Any]:
    """Return duration, width, height, fps, and has_audio via ffprobe."""
    path = str(video_path)
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    data = json.loads(res.stdout)
    video_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise RuntimeError(f"No video stream found in {path}")
    rate = video_stream.get("r_frame_rate", "30/1")
    num, den = (rate.split("/") + ["1"])[:2]
    fps = float(num) / max(float(den), 1.0)
    return {
        "duration": float(data["format"]["duration"]),
        "width": int(video_stream["width"]),
        "height": int(video_stream["height"]),
        "fps": round(fps, 3),
        "has_audio": any(s.get("codec_type") == "audio" for s in data.get("streams", [])),
    }


def measure_loudness(video_path: str | Path) -> dict[str, float] | None:
    """Measure integrated LUFS, true peak (dBTP), and LRA via ffmpeg loudnorm."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "info", "-i", str(video_path), "-vn",
         "-af", "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not match:
        return None
    data = json.loads(match.group(0))
    return {
        "lufs": float(data["input_i"]),
        "tp": float(data["input_tp"]),
        "lra": float(data["input_lra"]),
    }


def check_loudness(
    video_path: str | Path,
    target_lufs: float = -14.0,
    tolerance: float = 1.0,
    max_tp: float = -1.5,
) -> dict[str, Any]:
    """Grade audio loudness against target LUFS and true-peak ceiling."""
    m = measure_loudness(video_path)
    if m is None:
        return {"id": "loudness", "status": "REVIEW", "detail": "no audio stream or loudnorm measurement unavailable"}
    ok_i = abs(m["lufs"] - target_lufs) <= tolerance
    ok_tp = m["tp"] <= max_tp
    status = "PASS" if (ok_i and ok_tp) else "FAIL"
    return {
        "id": "loudness",
        "status": status,
        "detail": f"{m['lufs']:.1f} LUFS (target {target_lufs}±{tolerance}), TP {m['tp']:.1f} dBTP (max {max_tp})",
        "metrics": m,
    }


def frame_png(video_path: str | Path, timestamp_s: float) -> bytes:
    """Extract a single frame at timestamp_s as PNG bytes."""
    return run_ffmpeg("-ss", f"{max(0.0, timestamp_s):.3f}", "-i", str(video_path),
                      "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-").stdout


def loop_ssim(video_path: str | Path, duration_s: float | None = None) -> float | None:
    """Compare first frame (0.0s) vs last frame (duration - 0.08s) via FFmpeg SSIM filter."""
    dur = duration_s if duration_s is not None else probe_video(video_path)["duration"]
    last_t = max(0.0, dur - 0.08)
    with tempfile.TemporaryDirectory() as tmp:
        p0 = Path(tmp) / "f0.png"
        p1 = Path(tmp) / "f1.png"
        run_ffmpeg("-ss", "0", "-i", str(video_path), "-frames:v", "1", "-vf", "scale=540:960:force_original_aspect_ratio=decrease", "-y", str(p0))
        run_ffmpeg("-ss", f"{last_t:.3f}", "-i", str(video_path), "-frames:v", "1", "-vf", "scale=540:960:force_original_aspect_ratio=decrease", "-y", str(p1))
        res = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(p0), "-i", str(p1), "-lavfi", "ssim", "-f", "null", "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    match = re.search(r"All:([0-9.]+)", res.stderr)
    return float(match.group(1)) if match else None


def extract_contact_sheet(video_path: str | Path, out_image: str | Path, count: int = 9, cols: int = 3) -> Path:
    """Create a timestamped-order contact sheet grid for Claude visual inspection."""
    meta = probe_video(video_path)
    dur = max(meta["duration"], 0.1)
    rows = max(1, (count + cols - 1) // cols)
    fps = count / dur
    out = Path(out_image)
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = f"fps={fps:.4f},scale=360:-2,tile={cols}x{rows}"
    run_ffmpeg("-i", str(video_path), "-frames:v", "1", "-vf", vf, "-y", str(out))
    return out
