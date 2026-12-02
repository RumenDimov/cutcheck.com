"""Unified CLI for CutCheck (Open-Core + optional Pro modules)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from creator_guard.config import has_pro
from creator_guard.core.media_probe import check_loudness, extract_contact_sheet, frame_png, loop_ssim, probe_video
from creator_guard.core.safe_zones import check_frame_safe_zones
from creator_guard.core.tracker import add_piece, init_tracker, validate_tracker
from creator_guard.doctor import format_doctor, run_doctor


def _require_pro(feature: str) -> None:
    if not has_pro():
        raise SystemExit(f"{feature} requires CutCheck Pro. Install Pro or see MONETIZATION.md.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cutcheck", description="Pre-publish video QC, anti-repetition, and claim verification.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="Check local dependencies (FFmpeg, OCR, Pillow, optional Ollama)")
    p_doc.add_argument("--json", action="store_true")

    p_pr = sub.add_parser("probe", help="Check video metadata, -14 LUFS loudness, and optional loop SSIM")
    p_pr.add_argument("video")
    p_pr.add_argument("--loop", action="store_true")
    p_pr.add_argument("--sheet", help="Write 3x3 contact sheet image to this path")

    p_sz = sub.add_parser("safe-zones", help="Run OCR safe-zone & edge-clipping check at a timestamp")
    p_sz.add_argument("video")
    p_sz.add_argument("--platform", default="tiktok", choices=["tiktok", "instagram", "youtube-short", "youtube-long"])
    p_sz.add_argument("--at", type=float, default=0.0)

    p_qc = sub.add_parser("qc", help="[Pro] Full video QC + contact sheet + OCR/spell/safe-zone report")
    p_qc.add_argument("video")
    p_qc.add_argument("--platform", choices=["tiktok", "instagram", "youtube-short", "youtube-long"])
    p_qc.add_argument("--config")
    p_qc.add_argument("--expect", action="append")
    p_qc.add_argument("--out")
    p_qc.add_argument("--step", type=float, default=1.5)
    p_qc.add_argument("--backend", default="claude", choices=["claude", "ollama"])
    p_qc.add_argument("--model", default="qwen3-vl:8b-instruct")
    p_qc.add_argument("--no-spell", action="store_true")
    p_qc.add_argument("--no-ocr", action="store_true")

    p_var = sub.add_parser("variety", help="[Pro] Check script/film/cover/title against prior episodes")
    p_var.add_argument("script")
    p_var.add_argument("--film")
    p_var.add_argument("--thumb")
    p_var.add_argument("--title")
    p_var.add_argument("--episodes-dir")
    p_var.add_argument("--output-dir")
    p_var.add_argument("--config")

    p_fg = sub.add_parser("fact-gate", help="[Pro] Verify script claims & spoken/written literals against evidence register")
    p_fg.add_argument("script")
    p_fg.add_argument("--register")
    p_fg.add_argument("--claims", help="JSON file of Claude-extracted claims [{seg, claim, evidence}]")
    p_fg.add_argument("--out")
    p_fg.add_argument("--config")
    p_fg.add_argument("--backend", default="claude", choices=["claude", "ollama"])
    p_fg.add_argument("--model", default="gpt-oss:20b")
    p_fg.add_argument("--seed", type=int, default=7)

    p_cc = sub.add_parser("claimcheck", help="[Pro] Verify numbers and study mentions against claims.json")
    p_cc.add_argument("--tracker", default="Tracker")
    p_cc.add_argument("--register")
    p_cc.add_argument("--all", action="store_true")

    p_ti = sub.add_parser("tracker-init", help="Initialize a local Tracker folder")
    p_ti.add_argument("dir", nargs="?", default="Tracker")
    p_ti.add_argument("--prefix", default="VID")

    p_tv = sub.add_parser("tracker-validate", help="Validate Tracker JSON files")
    p_tv.add_argument("dir", nargs="?", default="Tracker")

    p_ta = sub.add_parser("tracker-add", help="Add a piece + platform posts to Tracker")
    p_ta.add_argument("item")
    p_ta.add_argument("--dir", default="Tracker")
    p_ta.add_argument("--hook", default="")
    p_ta.add_argument("--slot", default="Main")

    a = ap.parse_args(argv)

    if a.cmd == "doctor":
        rep = run_doctor()
        print(json.dumps(rep, indent=2) if a.json else format_doctor(rep))
        return 0 if rep["core_ready"] else 1

    if a.cmd == "probe":
        meta = probe_video(a.video)
        loud = check_loudness(a.video)
        out = {"meta": meta, "loudness": loud}
        if a.loop:
            out["loop_ssim"] = loop_ssim(a.video, meta["duration"])
        if a.sheet:
            out["contact_sheet"] = str(extract_contact_sheet(a.video, a.sheet))
        print(json.dumps(out, indent=2))
        return 0 if loud["status"] != "FAIL" else 1

    if a.cmd == "safe-zones":
        meta = probe_video(a.video)
        png = frame_png(a.video, a.at)
        res = check_frame_safe_zones(png, meta["width"], meta["height"], platform=a.platform)
        print(json.dumps(res, indent=2))
        return 1 if res["clipped"] else 0

    if a.cmd == "qc":
        _require_pro("qc")
        from creator_guard.pro.qc_video import run_qc
        rep = run_qc(
            a.video, platform=a.platform, config_path=a.config, expect=a.expect,
            out_dir=a.out, step=a.step, backend=a.backend, model=a.model,
            no_spell=a.no_spell, no_ocr=a.no_ocr,
        )
        print(Path(rep["report_md"]).read_text(encoding="utf-8"))
        return 1 if rep["verdict"] == "FAIL" else 0

    if a.cmd == "variety":
        _require_pro("variety")
        from creator_guard.pro.variety_check import check_variety, format_variety
        rep = check_variety(
            a.script, film_path=a.film, thumb_path=a.thumb, title=a.title,
            episodes_dir=a.episodes_dir, output_dir=a.output_dir, config_path=a.config,
        )
        print(format_variety(rep))
        return 0

    if a.cmd == "fact-gate":
        _require_pro("fact-gate")
        from creator_guard.pro.fact_gate import run_fact_gate
        rep = run_fact_gate(
            a.script, register_path=a.register, claims_path=a.claims, out_path=a.out,
            config_path=a.config, backend=a.backend, model=a.model, seed=a.seed,
        )
        print("\n".join(rep["lines"]))
        return 0 if rep["ok"] else 1

    if a.cmd == "claimcheck":
        _require_pro("claimcheck")
        from creator_guard.pro.claimcheck import run_claimcheck
        rep = run_claimcheck(a.tracker, register_path=a.register, check_all=a.all)
        print(json.dumps(rep, indent=2))
        return 0 if rep["ok"] else 1

    if a.cmd == "tracker-init":
        p = init_tracker(Path(a.dir), prefix=a.prefix)
        print(f"Initialized tracker at {p}")
        return 0

    if a.cmd == "tracker-validate":
        errs, warns = validate_tracker(Path(a.dir))
        for w in warns:
            print(f"WARN: {w}")
        for e in errs:
            print(f"ERR:  {e}")
        print("OK" if not errs else f"{len(errs)} error(s)")
        return 1 if errs else 0

    if a.cmd == "tracker-add":
        piece = add_piece(Path(a.dir), item=a.item, hook=a.hook, slot=a.slot)
        print(json.dumps(piece, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
