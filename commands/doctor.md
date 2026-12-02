---
description: Check FFmpeg, FFprobe, optional Python packages, Core/Pro code tier, and optional Ollama availability.
---

Run `cutcheck_doctor` (via MCP tool or `python -I -m creator_guard doctor`) and report:
1. Whether Core (`ffmpeg`/`ffprobe`) is ready.
2. Which optional Python packages (`RapidOCR`, `pyspellchecker`, `Pillow`, `NumPy`) are installed, and the one-line `pip install` command if any are missing. Explain that these extras do not enable Pro; Pro status depends on whether the Pro modules are installed.
3. Whether local Ollama is running (clarify it is strictly optional when using Claude Code).
