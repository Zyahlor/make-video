# Video Engine Graphics and Workspace Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Increase visual depth while preserving the ink style, centralize projects, and prepare source for GitHub.

**Architecture:** Add cached set depth detail and character contact shadows in the drawing pipeline. Keep the engine's project path API; update only project discovery and documentation for a shared `work/` root. Regenerate previews from the complete set registry.

**Tech Stack:** Python, skia-python, PowerShell, Git.

**Spec:** `docs/superpowers/specs/2026-11-28-video-engine-graphics-workspace-design.md`

## Global Constraints

- Keep `story.json` and project file layout compatible.
- Do not change audio, timing, or TTS rendering.
- Keep generated media, models, and virtual environments out of Git.

## Review Focus

- Project discovery sees both `work/<slug>` and legacy project locations.
- Preview exporter covers every `SETS` entry.
- Lighting and new visual details do not obscure labels or characters.
- Git ignore rules preserve trackable project inputs.
- A source edit invalidates cached shot segments when applicable.

---

### Task 1: Shared project workspace

**Files:** `setup_video.py`, `2d-long-form/SKILL.md`, `work/.gitkeep`.

- [x] Add a failing project discovery check for a project under `work/`.
- [x] Update discovery and rerun the check, retaining legacy discovery.
- [x] Update skill paths and create the `work/` root.

### Task 2: Graphics and previews

**Files:** `2d-long-form/engine/sets.py`, `2d-long-form/engine/shots.py`, `2d-long-form/scripts/preview_sets.py`, `preview-sets/`.

- [x] Capture current preview failure and baseline images.
- [x] Add static background depth detail and character contact shadows without a new per-frame full-screen effect.
- [x] Make preview names cover all sets and regenerate images/contact sheet.
- [x] Inspect representative images and adjust until text and subjects stay readable.

### Task 3: GitHub preparation and documentation

**Files:** `.gitignore`, `README.md`, `2d-long-form/SKILL.md`.

- [x] Add ignore rules for generated data while keeping project inputs trackable.
- [x] Document setup and the `work/<slug>` command pattern.
- [x] Run import, discovery, preview, skill validation, and Git ignore checks.
