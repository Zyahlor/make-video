# 2D Long Form Video Workspace

This workspace contains a code-drawn 2D animation engine, a TTS helper, and independent video projects. The shared `work/` directory holds projects; each project retains the engine's normal `lang.txt`, `script.txt`, `story.json`, voice, render cache, and output layout.

Use [MASTER-PROMPT.txt](MASTER-PROMPT.txt) to develop ideas and scripts across genres. The former finance and breaking-news prompt is kept as [an archive](MASTER-PROMPT-TIN-NONG-TAI-CHINH.txt).

```text
2d-long-form/       animation engine and SKILL.md
korva-tts/          optional Vietnamese TTS helper
work/<slug>/        one video project
preview-sets/       generated previews for all reusable sets
setup_video.py      setup and project cleanup utility
```

## Setup

Use Python 3.10 or newer and FFmpeg. On Windows, run `python setup_video.py` to check and install the local engine and TTS environments. On Linux, `2d-long-form/scripts/setup.sh <lang>` prepares the engine for `en`, `vi`, `fr`, or `de`. The large downloaded models and virtual environments stay local and are ignored by Git.

## Project commands

Create `work/<slug>/` and place `lang.txt` (`en`, `vi`, `fr`, or `de`) and UTF-8 `script.txt` there. Add `story.json` and `voice.wav` when ready. From `2d-long-form/`, run the engine with that project path:

```powershell
..\local-tts\venv\Scripts\python.exe -m engine sentences ..\work\my-video
..\local-tts\venv\Scripts\python.exe -m engine align ..\work\my-video
..\local-tts\venv\Scripts\python.exe -m engine plan ..\work\my-video
..\local-tts\venv\Scripts\python.exe -m engine stills ..\work\my-video
..\local-tts\venv\Scripts\python.exe -m engine all ..\work\my-video
```

On Linux, replace the Python executable with the one configured by `setup.sh`. See [SKILL.md](2d-long-form/SKILL.md) and [story format](2d-long-form/references/story-format.md) for the complete workflow.

To regenerate the set previews, run `python scripts/preview_sets.py ../preview-sets` from `2d-long-form/` with the engine environment. The exporter creates a labeled image for every registered set and a contact sheet.

Before publishing, review the project inputs in `work/` for private text. Render caches, voices, videos, downloaded models, and local environments are excluded by `.gitignore`.
