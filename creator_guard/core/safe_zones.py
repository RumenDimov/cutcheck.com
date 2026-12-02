"""Platform safe-zone geometry, RapidOCR bounding-box extraction, and edge-clipping checks."""
from __future__ import annotations

import io
from typing import Any

from creator_guard.config import load_playbook

_OCR_ENGINE = None


def _get_ocr():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def ocr_boxes(png_bytes: bytes) -> list[list[Any]]:
    """Run RapidOCR on PNG bytes, returning [[x0, y0, x1, y1, text, conf], ...]."""
    try:
        engine = _get_ocr()
    except ImportError as exc:
        raise RuntimeError("RapidOCR is not installed; install `cutcheck[ocr]`") from exc
    import numpy as np
    from PIL import Image

    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    scale = 2 if max(im.size) < 2000 else 1
    if scale > 1:
        im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    result, _ = engine(np.array(im))
    boxes: list[list[Any]] = []
    for box, txt, conf in result or []:
        xs = [p[0] / scale for p in box]
        ys = [p[1] / scale for p in box]
        boxes.append([min(xs), min(ys), max(xs), max(ys), txt, float(conf)])
    return boxes


def check_boxes_against_zone(
    boxes: list[list[Any]],
    width: int,
    height: int,
    safe_zone_px: dict[str, Any],
    base_res: tuple[int, int] = (1080, 1920),
) -> tuple[list[str], list[str]]:
    """Check OCR bounding boxes against scaled platform safe zones and frame edges.

    Returns (zone_hits, clipped_hits).
    """
    sx = width / base_res[0]
    sy = height / base_res[1]
    edge = max(8.0, 0.008 * width)
    zone_hits: list[str] = []
    clipped: list[str] = []

    for x0, y0, x1, y1, text, _conf in boxes:
        where: list[str] = []
        if y0 < safe_zone_px.get("top", 0) * sy:
            where.append("top bar")
        if y1 > height - safe_zone_px.get("bottom", 0) * sy:
            where.append("bottom (caption/buttons)")
        if x1 > width - safe_zone_px.get("right", 0) * sx and y1 > height * 0.35:
            where.append("right button rail")
        if x0 < safe_zone_px.get("left", 0) * sx:
            where.append("left edge")
        if where:
            zone_hits.append(f"{text!r} in {', '.join(where)}")
        if x0 <= edge or x1 >= width - edge:
            side = "left" if x0 <= edge else "right"
            clipped.append(f"{text!r} touches the {side} edge")
    return zone_hits, clipped


def check_frame_safe_zones(
    png_bytes: bytes,
    width: int,
    height: int,
    platform: str = "tiktok",
) -> dict[str, Any]:
    """Run OCR + safe-zone check on one frame PNG."""
    pb = load_playbook(platform)
    zone = pb.get("safe_zone_px", {})
    base_res = (1920, 1080) if platform == "youtube-long" else (1080, 1920)
    boxes = ocr_boxes(png_bytes)
    zone_hits, clipped = check_boxes_against_zone(boxes, width, height, zone, base_res=base_res)
    return {
        "platform": platform,
        "boxes": boxes,
        "zone_hits": zone_hits,
        "clipped": clipped,
    }
