"""Zero-dependency stdio MCP server exposing CutCheck Core (+ Pro when installed) tools."""
from __future__ import annotations

import json
import sys
from typing import Any

from creator_guard import __version__
from creator_guard.config import has_pro
from creator_guard.core.media_probe import check_loudness, extract_contact_sheet, frame_png, loop_ssim, probe_video
from creator_guard.core.safe_zones import check_frame_safe_zones
from creator_guard.doctor import run_doctor


def _tools() -> list[dict[str, Any]]:
    tools: list[dict[str, Any]] = [
        {
            "name": "cutcheck_doctor",
            "description": "Check installed binaries (ffmpeg/ffprobe), Python OCR/spellcheck packages, Pro tier status, and optional Ollama.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "cutcheck_probe",
            "description": "Inspect a video's duration, resolution, fps, -14 LUFS loudness, optional loop SSIM, and optional 3x3 contact sheet.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "video": {"type": "string"},
                    "loop": {"type": "boolean"},
                    "sheet_out": {"type": "string"},
                },
                "required": ["video"],
            },
        },
        {
            "name": "cutcheck_safe_zones",
            "description": "Run RapidOCR on a video frame and check overlay text against TikTok/Instagram/YouTube safe zones.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "video": {"type": "string"},
                    "platform": {"type": "string", "enum": ["tiktok", "instagram", "youtube-short", "youtube-long"]},
                    "at_seconds": {"type": "number"},
                },
                "required": ["video"],
            },
        },
    ]
    if has_pro():
        tools += [
            {
                "name": "cutcheck_qc",
                "description": "[Pro] Run full pre-publish video QC (loudness, OCR safe zones, clipping, spellcheck, frame-1 hook, loop SSIM, contact sheet).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "video": {"type": "string"},
                        "platform": {"type": "string", "enum": ["tiktok", "instagram", "youtube-short", "youtube-long"]},
                        "config_path": {"type": "string"},
                        "expect": {"type": "array", "items": {"type": "string"}},
                        "backend": {"type": "string", "enum": ["claude", "ollama"]},
                    },
                    "required": ["video"],
                },
            },
            {
                "name": "cutcheck_variety",
                "description": "[Pro] Compare script/film/cover/title against prior episodes to prevent repetitive-content flags.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "script": {"type": "string"},
                        "film": {"type": "string"},
                        "thumb": {"type": "string"},
                        "title": {"type": "string"},
                        "episodes_dir": {"type": "string"},
                        "output_dir": {"type": "string"},
                    },
                    "required": ["script"],
                },
            },
            {
                "name": "cutcheck_fact_gate",
                "description": "[Pro] Verify script claims and spoken/written phone numbers & URLs against an evidence register.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "script": {"type": "string"},
                        "register": {"type": "string"},
                        "claims": {"type": "string"},
                        "backend": {"type": "string", "enum": ["claude", "ollama"]},
                    },
                    "required": ["script"],
                },
            },
            {
                "name": "cutcheck_claimcheck",
                "description": "[Pro] Verify numeric claims and study mentions across Tracker posts/pieces against claims.json.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "tracker_dir": {"type": "string"},
                        "register": {"type": "string"},
                        "all": {"type": "boolean"},
                    },
                    "required": ["tracker_dir"],
                },
            },
        ]
    return tools


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "cutcheck_doctor":
        return run_doctor()
    if name == "cutcheck_probe":
        meta = probe_video(args["video"])
        res: dict[str, Any] = {"meta": meta, "loudness": check_loudness(args["video"])}
        if args.get("loop"):
            res["loop_ssim"] = loop_ssim(args["video"], meta["duration"])
        if args.get("sheet_out"):
            res["contact_sheet"] = str(extract_contact_sheet(args["video"], args["sheet_out"]))
        return res
    if name == "cutcheck_safe_zones":
        meta = probe_video(args["video"])
        png = frame_png(args["video"], float(args.get("at_seconds", 0.0)))
        return check_frame_safe_zones(png, meta["width"], meta["height"], platform=args.get("platform", "tiktok"))

    if not has_pro():
        raise ValueError(f"Tool {name!r} requires CutCheck Pro.")

    if name == "cutcheck_qc":
        from creator_guard.pro.qc_video import run_qc
        return run_qc(
            args["video"], platform=args.get("platform"), config_path=args.get("config_path"),
            expect=args.get("expect"), backend=args.get("backend", "claude"),
        )
    if name == "cutcheck_variety":
        from creator_guard.pro.variety_check import check_variety
        return check_variety(
            args["script"], film_path=args.get("film"), thumb_path=args.get("thumb"),
            title=args.get("title"), episodes_dir=args.get("episodes_dir"), output_dir=args.get("output_dir"),
        )
    if name == "cutcheck_fact_gate":
        from creator_guard.pro.fact_gate import run_fact_gate
        return run_fact_gate(
            args["script"], register_path=args.get("register"),
            claims_path=args.get("claims"), backend=args.get("backend", "claude"),
        )
    if name == "cutcheck_claimcheck":
        from creator_guard.pro.claimcheck import run_claimcheck
        return run_claimcheck(args["tracker_dir"], register_path=args.get("register"), check_all=bool(args.get("all")))

    raise ValueError(f"Unknown tool: {name}")


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message; returns response dict or None for notifications."""
    method = msg.get("method")
    msg_id = msg.get("id")
    if method == "notifications/initialized" or msg_id is None:
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "cutcheck", "version": __version__},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": _tools()}}
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            data = _call_tool(params["name"], params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2, ensure_ascii=False)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
