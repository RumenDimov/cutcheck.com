![CutCheck logo](branding/cutcheck-logo.svg)

# CutCheck Core — Claude Code Plugin

Free local tools for video metadata, loudness, loop similarity, platform safe zones, and a simple content tracker.

## Install

In Claude Code, add the public marketplace and install the plugin:

```text
/plugin marketplace add RumenDimov/cutcheck.com
/plugin install cutcheck@cutcheck-marketplace
```

Run `/cutcheck:doctor` to inspect FFmpeg/FFprobe availability. Python 3.10+ and FFmpeg are required. OCR is optional; to install it, clone the repo and install its extra with `pip install -e ".[ocr]"` from the clone.

The plugin uses Python locally and has no hosted service or API credential requirement. Optional Ollama support is not required for Core.

## CLI

- `cutcheck doctor`
- `cutcheck probe <video>`
- `cutcheck safe-zones <video> --platform tiktok|instagram|youtube-short|youtube-long`
- `cutcheck tracker-init` / `tracker-validate` / `tracker-add`

CutCheck Pro is distributed separately. This Core bundle contains no Pro modules.
