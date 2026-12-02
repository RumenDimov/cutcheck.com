# CutCheck Core — Claude Code Plugin

Free local tools for video metadata, loudness, loop similarity, platform safe zones, and a simple content tracker.

## Install

Add this folder as a local plugin marketplace, then install `cutcheck`. Run `/cutcheck:doctor` to inspect FFmpeg/FFprobe availability. Python 3.10+ and FFmpeg are required; OCR extras are optional (`pip install -e ".[ocr]"`).

The plugin uses Python locally and has no hosted service or API credential requirement. Optional Ollama support is not required for Core.

## CLI

- `cutcheck doctor`
- `cutcheck probe <video>`
- `cutcheck safe-zones <video> --platform tiktok|instagram|youtube-short|youtube-long`
- `cutcheck tracker-init` / `tracker-validate` / `tracker-add`

CutCheck Pro is distributed separately. This Core bundle contains no Pro modules.
