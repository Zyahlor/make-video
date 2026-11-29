"""Generate natural Vietnamese (and English) speech for video voiceovers.

Supports two engines:
- ``edge`` (default): Microsoft Neural TTS via ``edge-tts`` (free, natural breathing,
  zero word repetition, supports Vietnamese & English). Synthesizes paragraph-by-paragraph
  for fluid intonation with clean paragraph pauses, and outputs 44.1 kHz WAV via FFmpeg.
- ``korva``: 100% offline local ONNX TTS fallback (uses short chunks to avoid drift).

Examples:
    venv\\Scripts\\python.exe speak.py "Xin chào bạn." hello.wav
    venv\\Scripts\\python.exe speak.py ..\\work\\my-video\\voice_script.txt ..\\work\\my-video\\voice.wav
    venv\\Scripts\\python.exe speak.py script.txt out.wav --voice hoai_my --speed 1.02
    venv\\Scripts\\python.exe speak.py script.txt out.wav --engine korva --voice hoang_nam
"""

from __future__ import annotations

import argparse
import asyncio
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
_HYPHEN_WORD_RE = re.compile(r"(?<=[A-Za-zÀ-ỹ])-(?=[A-Za-zÀ-ỹ])")
_DASH_PAUSE_RE = re.compile(r"\s*[—–]\s*")
_CLAUSE_BREAK_RE = re.compile(r"(?<=[,;:])\s+")

EDGE_VOICE_ALIASES: dict[str, str] = {
    "nam_minh": "vi-VN-NamMinhNeural",
    "hoang_nam": "vi-VN-NamMinhNeural",  # backwards-compatible alias
    "hoai_my": "vi-VN-HoaiMyNeural",
    "andrew": "en-US-AndrewNeural",
    "brian": "en-US-BrianNeural",
    "aria": "en-US-AriaNeural",
}

TARGET_SR = 44100


def clean_script_paragraphs(raw: str) -> list[str]:
    """Clean raw script text into paragraphs ready for natural TTS."""
    paragraphs: list[str] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = _DASH_PAUSE_RE.sub(", ", line)
        line = _HYPHEN_WORD_RE.sub(" ", line)
        line = line.replace("...", ".").replace("…", ".")
        line = re.sub(r'[""“”()\[\]{}]', "", line)
        line = re.sub(r"\s*,\s*,+", ", ", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            paragraphs.append(line)
    return paragraphs


def trim_and_fade(wav: np.ndarray, sr: int, fade_ms: float = 15.0) -> np.ndarray:
    """Trim dead leading/trailing silence and apply gentle edge fades."""
    wav = np.asarray(wav, dtype=np.float32).copy()
    if wav.size == 0:
        return wav
    frame = max(1, int(0.01 * sr))
    n_frames = len(wav) // frame
    if n_frames > 4:
        rms = np.array(
            [np.sqrt(np.mean(wav[i * frame : (i + 1) * frame] ** 2)) for i in range(n_frames)]
        )
        active = np.where(rms > 0.005)[0]
        if active.size > 0:
            start = max(0, (int(active[0]) - 2) * frame)
            end = min(len(wav), (int(active[-1]) + 4) * frame)
            wav = wav[start:end]
    n_fade = min(len(wav) // 4, int((fade_ms / 1000.0) * sr))
    if n_fade > 0:
        wav[:n_fade] *= np.linspace(0.0, 1.0, n_fade, dtype=np.float32)
        wav[-n_fade:] *= np.linspace(1.0, 0.0, n_fade, dtype=np.float32)
    return wav


def _decode_mp3_to_float32(mp3_path: Path, sr: int = TARGET_SR) -> np.ndarray:
    """Decode MP3 to mono float32 numpy array using ffmpeg."""
    cmd = [
        "ffmpeg",
        "-v", "error",
        "-i", str(mp3_path),
        "-ac", "1",
        "-ar", str(sr),
        "-f", "f32le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


async def _synth_edge_paragraph(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    import edge_tts

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            await asyncio.wait_for(comm.save(str(out_mp3)), timeout=30.0)
            if out_mp3.exists() and out_mp3.stat().st_size > 0:
                return
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"edge-tts failed after 3 attempts: {last_err}")


def synthesize_edge(
    paragraphs: list[str],
    voice_name: str,
    speed: float,
    pitch: str,
    pause_paragraph: float,
) -> tuple[np.ndarray, int]:
    """Synthesize paragraphs with Microsoft Edge Neural TTS."""
    resolved_voice = EDGE_VOICE_ALIASES.get(voice_name.lower(), voice_name)
    rate_pct = int(round((speed - 1.0) * 100))
    rate_str = f"{rate_pct:+d}%"

    print(
        f"[edge-tts] Synthesizing {len(paragraphs)} paragraph(s) "
        f"(voice={resolved_voice}, rate={rate_str}, pitch={pitch})...",
        flush=True,
    )

    pieces: list[np.ndarray] = []
    pause_samples = np.zeros(int(pause_paragraph * TARGET_SR), dtype=np.float32)

    async def _run() -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            for idx, para in enumerate(paragraphs):
                mp3_path = tmp / f"p_{idx:03d}.mp3"
                await _synth_edge_paragraph(para, resolved_voice, rate_str, pitch, mp3_path)
                wav = trim_and_fade(_decode_mp3_to_float32(mp3_path, TARGET_SR), TARGET_SR)
                pieces.append(wav)
                print(f"  [{idx + 1}/{len(paragraphs)}] {len(wav) / TARGET_SR:.1f}s", flush=True)
                if idx < len(paragraphs) - 1 and pause_paragraph > 0:
                    pieces.append(pause_samples)

    asyncio.run(_run())
    full = np.concatenate(pieces)
    peak = float(np.max(np.abs(full))) if full.size else 0.0
    if peak > 0.95:
        full *= 0.95 / peak
    return full, TARGET_SR


def _split_short_korva(sentence: str, max_chars: int) -> list[tuple[str, str]]:
    if len(sentence) <= max_chars:
        return [(sentence, "end")]
    clauses = _CLAUSE_BREAK_RE.split(sentence)
    merged: list[str] = []
    buf = ""
    for clause in clauses:
        if buf and len(buf) + 1 + len(clause) > max_chars:
            merged.append(buf.strip())
            buf = clause
        else:
            buf = f"{buf} {clause}".strip() if buf else clause
    if buf:
        merged.append(buf.strip())

    pieces: list[str] = []
    for piece in merged:
        if len(piece) <= max_chars:
            pieces.append(piece)
            continue
        cur = ""
        for w in piece.split():
            if cur and len(cur) + 1 + len(w) > max_chars:
                pieces.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip() if cur else w
        if cur:
            pieces.append(cur)

    return [(p, "end" if i == len(pieces) - 1 else "clause") for i, p in enumerate(pieces)]


def synthesize_korva(
    paragraphs: list[str],
    voice_name: str,
    speed: float,
    max_chars: int,
    steps: int,
    seed: int,
    pause_paragraph: float,
) -> tuple[np.ndarray, int]:
    """Offline fallback using local Korva ONNX TTS with short chunks."""
    from korvatts import TTS

    model = TTS(assets_dir=Path(__file__).parent / "assets", auto_download=False, device="cpu", num_threads=6)
    style = model.get_voice(voice_name)
    sr = model.sample_rate

    utterances: list[tuple[str, float]] = []
    for p_idx, para in enumerate(paragraphs):
        sents = [s.strip() for s in _SENTENCE_SPLIT_RE.split(para) if s.strip()]
        for s_idx, sent in enumerate(sents):
            is_last_s = s_idx == len(sents) - 1
            is_last_p = p_idx == len(paragraphs) - 1
            for piece, kind in _split_short_korva(sent, max_chars=max_chars):
                if kind == "clause":
                    pause = 0.12
                elif is_last_s and is_last_p:
                    pause = 0.0
                elif is_last_s:
                    pause = pause_paragraph
                else:
                    pause = 0.28
                utterances.append((piece, pause))

    print(f"[korva-offline] Synthesizing {len(utterances)} short chunks (voice={voice_name}, speed={speed})...")
    pieces: list[np.ndarray] = []
    for idx, (chunk, pause_s) in enumerate(utterances, start=1):
        wav, _ = model.synthesize(
            chunk,
            voice=style,
            lang="vi",
            total_steps=steps,
            speed=speed,
            silence_between_chunks=0.0,
            seed=seed + idx,
        )
        pieces.append(trim_and_fade(wav, sr))
        if pause_s > 0:
            pieces.append(np.zeros(int(pause_s * sr), dtype=np.float32))
    return np.concatenate(pieces), sr


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate natural Vietnamese/English speech for videos")
    parser.add_argument("text", nargs="?", help="Text to read, or a UTF-8 .txt file")
    parser.add_argument("output", nargs="?", type=Path, help="Output .wav file")
    parser.add_argument("--engine", choices=["edge", "korva"], default="edge", help="TTS engine (default: edge)")
    parser.add_argument("--voice", default=None, help="Voice name or alias (edge: nam_minh/hoai_my; korva: hoang_nam)")
    parser.add_argument("--speed", type=float, default=0.95, help="Speech speed multiplier (default: 0.95)")
    parser.add_argument("--pitch", default="-18Hz", help="Edge-TTS pitch adjustment, e.g. -18Hz, +0Hz (default: -18Hz)")
    parser.add_argument("--pause-paragraph", type=float, default=0.55, help="Pause between paragraphs in seconds (default: 0.55)")
    parser.add_argument("--max-chars", type=int, default=70, help="Korva offline max chars per chunk (default: 70)")
    parser.add_argument("--steps", type=int, default=32, help="Korva offline steps (default: 32)")
    parser.add_argument("--seed", type=int, default=42, help="Korva offline RNG seed (default: 42)")
    parser.add_argument("--list-voices", action="store_true", help="List available voices and exit")
    args = parser.parse_args()

    if args.list_voices:
        print("Edge-TTS shortcuts:", ", ".join(f"{k} -> {v}" for k, v in EDGE_VOICE_ALIASES.items()))
        from korvatts import TTS
        m = TTS(assets_dir=Path(__file__).parent / "assets", auto_download=False, device="cpu", num_threads=2)
        print("Korva offline voices:", ", ".join(m.list_voices()))
        return

    if not args.text or not args.output:
        parser.error("the following arguments are required: text, output")

    source = Path(args.text)
    raw_text = source.read_text(encoding="utf-8-sig") if source.is_file() else args.text
    paragraphs = clean_script_paragraphs(raw_text)
    if not paragraphs:
        raise SystemExit("No readable text found.")

    voice = args.voice or ("nam_minh" if args.engine == "edge" else "hoang_nam")

    if args.engine == "edge":
        wav, sr = synthesize_edge(
            paragraphs,
            voice_name=voice,
            speed=args.speed,
            pitch=args.pitch,
            pause_paragraph=args.pause_paragraph,
        )
    else:
        wav, sr = synthesize_korva(
            paragraphs,
            voice_name=voice,
            speed=args.speed,
            max_chars=args.max_chars,
            steps=args.steps,
            seed=args.seed,
            pause_paragraph=args.pause_paragraph,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(args.output), wav, sr)
    duration = len(wav) / sr
    print(f"Saved {args.output} ({duration:.1f} s, sr={sr} Hz)")


if __name__ == "__main__":
    main()
