![CutCheck Core logo](branding/cutcheck-logo.svg)

# CutCheck Core — Claude Code Plugin

Free local tools for creators who want a repeatable last check before publishing. CutCheck Core inspects video metadata, audio loudness, loop similarity, platform safe zones, and a simple content tracker. It helps you review your own work; it does not create or edit videos.

## What it includes

- Video metadata, loudness, and loop-similarity checks.
- Platform safe-zone checks for YouTube, TikTok, and Instagram Reels.
- A simple local creator tracker.
- A Claude Code pre-tool hook that blocks common `publish.py --upload` or `publish.py --apply` commands so accidental live publishing is less likely.

## Install in Claude Code

In a Claude Code session, add the public marketplace and install the plugin:

```text
/plugin marketplace add RumenDimov/cutcheck.com
/plugin install cutcheck@cutcheck-marketplace
```

Run `/cutcheck:doctor` to check FFmpeg and FFprobe availability. Python 3.10 or newer and FFmpeg/FFprobe are required. OCR is optional; install it from a local clone with `pip install -e ".[ocr]"`.

## Local processing and data

The MCP server and checks run locally through Python. Video and script content is not uploaded to a CutCheck-hosted service. `cutcheck doctor` may query the optional Ollama endpoint configured by the user; the default is local (`localhost`). The plugin does not require API credentials.

## CutCheck Pro

CutCheck Pro is a separate paid download with additional pre-publish review workflows. It is not included in this Core plugin. See [CutCheck Pro](https://rumendimov.github.io/cutcheck-pro-site/) for its features and purchase information.

## Licence

CutCheck Core is released under the MIT License. See [LICENSE](LICENSE).
