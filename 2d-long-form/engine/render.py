"""Frame rendering: per-shot MP4 segments in parallel (resumable), contact sheets, concat."""
import hashlib, json, math, os, random, subprocess, sys, time
import numpy as np, skia
from .kit import *
from .assets import project_assets_digest
from .timeline import Timeline
from .timing import load_audio
from . import shots as SH
from .camera import apply_angle_offset
from .gpu import get_gpu_context, gpu_enabled

_G = {}


class Env:
    """Voice loudness on the output clock -> mouth shapes (open/mid/closed held 3 frames)."""
    def __init__(self, tl, voice_path, cache=None):
        digest = hashlib.sha256()
        with open(voice_path, 'rb') as source:
            for block in iter(lambda: source.read(1024 * 1024), b''): digest.update(block)
        digest.update(json.dumps([tl.total_frames, tl.voice_segments(), FPS]).encode())
        key = digest.hexdigest()
        if cache and os.path.exists(cache):
            with open(cache, encoding="utf-8") as source:
                cached = json.load(source)
            if isinstance(cached, dict) and cached.get('key') == key:
                self.track = cached['track']; self.key = key; return
        x = load_audio(voice_path, 16000); sr = 16000; N = tl.total_frames; hop = sr / FPS
        rms = np.zeros(N)
        for (a, b, o) in tl.voice_segments():
            seg = x[int(a * sr):int(b * sr)]; f0 = int(round(o * FPS)); n = int(len(seg) / hop)
            for i in range(n):
                f = f0 + i
                if 0 <= f < N: rms[f] = np.sqrt(np.mean(seg[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12)
        m = np.percentile(rms[rms > 0], 97) if (rms > 0).any() else 1.0; out = []; cur = 'closed'; held = 3
        for v in rms:
            tgt = 'open' if v > .45 * m else 'mid' if v > .14 * m else 'closed'
            if tgt != cur and held >= 3: cur = tgt; held = 0
            held += 1; out.append(cur)
        self.track = out; self.key = key
        if cache:
            with open(cache + ".tmp", "w", encoding="utf-8") as target:
                json.dump({'key': key, 'track': out}, target)
            os.replace(cache + ".tmp", cache)

    def mouth(self, t):
        f = int(round(t * FPS)); return self.track[f] if 0 <= f < len(self.track) else 'closed'


def load_project(P):
    _G["custom_digest"] = SH.load_custom_shots(P)
    _G["assets_digest"] = project_assets_digest(P)
    with open(os.path.join(P, "story.json"), encoding="utf-8") as f:
        story = json.load(f)
    with open(os.path.join(P, "timing.json"), encoding="utf-8") as f:
        timing = json.load(f)
    tl = Timeline(story, timing, project_dir=P)
    cast = {k: make_look(v) for k, v in story.get("cast", {}).items()}
    for sh in story["shots"]:  # validate cast ids early
        ids = [d.get("id") for d in sh.get("chars", [])] + [sh.get("who"), sh.get("fore_who")]
        for s in ("left", "right", "top", "bottom"):
            panel = sh.get(s) or {}
            if isinstance(panel, dict):
                ids.append(panel.get("who"))
                ids.extend(d.get("id") for d in panel.get("chars", []))
        for i in ids:
            if i and i not in cast: raise SystemExit(f"shot uses unknown cast id '{i}'. Cast: {', '.join(cast)}")
    return story, tl, cast


def voice_path(P):
    for f in sorted(os.listdir(P)):
        if f.lower().startswith("voice.") or f.lower().startswith("voiceover."): return os.path.join(P, f)
    raise SystemExit("no voice.* file in project folder")


def setup(P):
    if _G.get("P") == P: return
    story, tl, cast = load_project(P); os.makedirs(os.path.join(P, "work"), exist_ok=True)
    env = Env(tl, voice_path(P), os.path.join(P, "work", "mouth.json"))
    _G.update(P=P, story=story, tl=tl, cast=cast, env=env)


WORLD = ("wide", "dialogue", "walk", "medium", "closeup", "ots", "pov", "skyline", "crowd", "map")
DEFAULT_SET = dict(
    wide="office", dialogue="office", walk="street", medium="office", closeup="office",
    ots="office", pov="street", skyline="skyline", crowd="void", map="map",
)


def whip_flags(tl):
    """Whip pans only on a change of place between two world shots (or into/out of a map or skyline).
    Graphics shots (icon, list, counter, chart, versus, table, title) hard-cut. "whip": true/false overrides."""
    out = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; n = tl.shots[i + 1]["spec"] if i + 1 < len(tl.shots) else None; auto = False
        if n and sp.get("kind", "wide") in WORLD and n.get("kind", "wide") in WORLD:
            a = sp.get("set", DEFAULT_SET[sp.get("kind", "wide")]); b = n.get("set", DEFAULT_SET[n.get("kind", "wide")])
            auto = a != b or "map" in (sp.get("kind"), n.get("kind")) or "skyline" in (sp.get("kind"), n.get("kind"))
        out.append(bool(sp.get("whip", auto)) and not sp.get("polaroid"))
    return out


class Frame:
    """Per-shot frame buffers: GPU render target when available, else CPU raster surfaces."""
    def __init__(self, use_gpu: bool = False):
        self.gpu = get_gpu_context(OW, OH) if use_gpu else None
        if self.gpu is not None:
            self.buf = np.empty((OH, OW, 4), dtype=np.uint8)
            self.surf = self.gpu.surf
            self.mbuf = self.msurf = self.gbuf = self.gsurf = None
        else:
            self.buf, self.surf = np_surface(); self.mbuf, self.msurf = np_surface(); self.gbuf, self.gsurf = np_surface()
        self.frozen = None; self.hero = None

    def image(self):
        if self.gpu is not None:
            return self.surf.makeImageSnapshot()
        return np_image(self.buf.copy())


def _cam(c, z, fx, fy, rot, dx=0.0, dy=0.0):
    c.save(); c.scale(OS, OS); c.translate(W / 2 + dx, H / 2 + dy); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)


def draw_frame(shot, fr_, f, whip_in, whip_out):
    """Draw frame f of a shot into fr_.buf (HxWx4 uint8, native skia order)."""
    c = fr_.surf.getCanvas(); t = f / FPS; u = (f - shot.f0) / max(shot.f1 - shot.f0 - 1, 1)
    z, fx, fy, rot = shot.camera(u); wx = sig = 0
    if whip_out and shot.f1 - f <= 5: wx = -((6 - (shot.f1 - f)) ** 2) * 34; sig = (6 - (shot.f1 - f)) * 16
    if whip_in and f - shot.f0 < 4: wx = (4 - (f - shot.f0)) ** 2 * 52; sig = (4 - (f - shot.f0)) * 18
    shx = shy = 0
    for st in shot.shakes:
        if st <= t < st + .35: d = 1 - (t - st) / .35; shx += 16 * d * math.sin(t * 90); shy += 12 * d * math.cos(t * 77)
    pol = shot.pol
    if pol and t >= pol["t"] and fr_.frozen is not None:
        img = fr_.frozen
    else:
        dx, dy = wx + shx, shy
        if abs(rot) > 1e-4 and (dx or dy):
            # Whip/shake shifts the viewport after the angle solver. Re-clamp the
            # equivalent world-space center so tilted transitions retain overscan.
            rad = math.radians(rot)
            fx -= (math.cos(rad) * dx + math.sin(rad) * dy) / z
            fy -= (-math.sin(rad) * dx + math.cos(rad) * dy) / z
            z, fx, fy, rot = apply_angle_offset("eye", z, fx, fy, rot, SH.PADX, SH.PADY)
            dx = dy = 0
        shot._cam_offset = (fx - W * 0.5, fy - H * 0.5)
        if fr_.gpu is not None:
            fr_.gpu.upload_shot(shot)
            c.clear(C((0, 0, 0))); _cam(c, z, fx, fy, rot, dx, dy); shot.world(c, t); c.restore()
            if shot.mask is not None:
                _cam(c, z, fx, fy, rot, dx, dy)
                c.drawImage(shot.mask, -SH.PADX, -SH.PADY, LINEAR, skia.Paint(BlendMode=skia.BlendMode.kMultiply))
                c.restore()
            if shot.glow is not None:
                _cam(c, z, fx, fy, rot, dx, dy)
                c.drawImage(shot.glow, -SH.PADX, -SH.PADY, LINEAR, skia.Paint(BlendMode=skia.BlendMode.kPlus))
                c.restore()
            _cam(c, z, fx, fy, rot, dx, dy); shot.over(c, t); c.restore()
            if not shot.card:
                fr_.gpu.finish_gpu(bloom=.4, vig=shot.vig)
        else:
            c.clear(C((0, 0, 0))); _cam(c, z, fx, fy, rot, dx, dy); shot.world(c, t); c.restore()
            if shot.mask is not None:
                mc = fr_.msurf.getCanvas(); mc.clear(C((255, 255, 255))); _cam(mc, z, fx, fy, rot, dx, dy); mc.drawImage(shot.mask, -SH.PADX, -SH.PADY, LINEAR); mc.restore()
                multiply_into(fr_.buf, fr_.mbuf)
            if shot.glow is not None:
                gc = fr_.gsurf.getCanvas(); gc.clear(C((0, 0, 0))); _cam(gc, z, fx, fy, rot, dx, dy); gc.drawImage(shot.glow, -SH.PADX, -SH.PADY, LINEAR); gc.restore()
                add_into(fr_.buf, fr_.gbuf)
            _cam(c, z, fx, fy, rot, dx, dy); shot.over(c, t); c.restore()
            if not shot.card: finish(fr_.buf, bloom=.4, vig=shot.vig)
        c.save(); c.scale(OS, OS); shot.screen(c, t); c.restore(); img = None
        if pol and t >= pol["t"]:
            fr_.frozen = fr_.image(); a = shot.actor(pol.get("who"))
            fr_.hero = ((a.head[0] - fx) * z + W / 2, (a.head[1] + 60 - fy) * z + H / 2) if a else (W / 2, H / 2)
            img = fr_.frozen
    if img is not None:
        c.clear(C((12, 12, 22))); k = ease_out((t - pol["t"]) / .32)
        c.save(); c.scale(OS, OS); c.translate(W / 2, H / 2 - 56 * k); c.rotate(-4.0 * k); sc = 1 - .33 * k; c.scale(sc, sc)
        for i, a_ in enumerate((40, 30, 22)):  # soft drop shadow without a full-frame blur
            o = 14 + i * 10; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-W / 2 - 44 + o, -H / 2 - 44 + o, W / 2 + 44 + o, H / 2 + 170 + o), 12, 12), fp((0, 0, 0), a_))
        c.drawRect(skia.Rect(-W / 2 - 44, -H / 2 - 44, W / 2 + 44, H / 2 + 170), fp('#F7F2E6'))
        c.drawImageRect(img, skia.Rect(-W / 2, -H / 2, W / 2, H / 2), LINEAR)
        c.drawRect(skia.Rect(-W / 2, -H / 2, W / 2, H / 2), ink(4, INK, 160))
        hx_, hy_ = fr_.hero; hx_ -= W / 2; hy_ -= H / 2
        if t > pol["t"] + .3:
            cu = min((t - pol["t"] - .3) / .4, 1); r_ = skia.Path(); r_.addArc(skia.Rect(hx_ - 190, hy_ - 200, hx_ + 200, hy_ + 260), -110, 352.0 * ease(cu)); c.drawPath(r_, ink(18, RED))
        if t > pol["t"] + .68 and pol.get("caption"):
            cap = pol["caption"]; label(c, cap, -W / 2 + 40, H / 2 + 128, fit_size(cap, 118, W - 80, FONT_HAND), RED, font=FONT_HAND, skew=0, alpha=min((t - pol["t"] - .68) / .12, 1))
        c.restore(); fl = max(0, 1 - (t - pol["t"]) / .22)
        if fl > 0: c.drawRect(skia.Rect(0, 0, W, H), fp('#FFFFFF', 255 * fl))
    if fr_.gpu is not None:
        if sig > 0:
            fr_.gpu.hblur_gpu(sig)
        fr_.gpu.readback(fr_.buf)
    else:
        if sig > 0: hblur(fr_.buf, sig)
        fr_.buf[..., 3] = 255


def seg_hash(tl, i, whips):
    s = tl.shots[i]; prev = whips[i - 1] if i else False
    h = json.dumps([s["spec"], s["f0"], s["f1"], whips[i], prev, VERSION, _G["env"].key,
                    _G["story"].get("cast", {}), _G["story"].get("template", ""),
                    _G["story"].get("modifiers"),
                    _G.get("custom_digest", ""), _G.get("assets_digest", "")],
                   sort_keys=True, default=str)
    return hashlib.md5(h.encode()).hexdigest()[:12]


VERSION = "rm12-p0-cinematic-thumb-audio"
SEGS = "segs" if RES == 1080 else f"segs{RES}"


def _has_nvenc():
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], stderr=subprocess.DEVNULL, text=True)
        return "h264_nvenc" in out
    except Exception:
        return False


_USE_NVENC = _has_nvenc()


def render_shot(args):
    P, i = args; setup(P); tl = _G["tl"]; whips = whip_flags(tl); out = os.path.join(P, "work", SEGS, f"{i:04d}.mp4")
    h = seg_hash(tl, i, whips); stamp_f = out + ".ok"
    if os.path.exists(out) and os.path.exists(stamp_f) and open(stamp_f).read() == h: return i, "cached", 0.0
    t_start = time.time(); shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"]); fr_ = Frame(use_gpu=True)
    tmp = out + ".tmp.mp4"
    vcodec = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19", "-b:v", "0"] if _USE_NVENC else ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-threads", "2"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", PIX_FMT, "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                          *vcodec, "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for f in range(shot.f0, shot.f1):
        draw_frame(shot, fr_, f, i > 0 and whips[i - 1], whips[i])
        p.stdin.write(fr_.buf.data)
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError(f"ffmpeg failed on shot {i}")
    os.replace(tmp, out); open(stamp_f, "w").write(h)
    return i, "rendered", time.time() - t_start


def render_all(P, jobs=None, only=None):
    setup(P); tl = _G["tl"]; os.makedirs(os.path.join(P, "work", SEGS), exist_ok=True)
    idx = list(range(len(tl.shots))) if only is None else only
    idx.sort(key=lambda i: -(tl.shots[i]["f1"] - tl.shots[i]["f0"]))  # longest first balances the pool
    jobs = jobs or max(1, (os.cpu_count() or 2) - (0 if (os.cpu_count() or 2) <= 2 else 1))
    use_gpu = gpu_enabled()
    if use_gpu:
        jobs = min(jobs, 3)
        print(f"[render] backend=GPU (Skia OpenGL + {'NVENC' if _USE_NVENC else 'x264'}), workers={jobs}, res={OW}x{OH}", flush=True)
    elif _USE_NVENC:
        jobs = min(jobs, 5)
    t0 = time.time(); done = 0; frames = sum(tl.shots[i]["f1"] - tl.shots[i]["f0"] for i in idx); fdone = 0
    if jobs == 1:
        it = (render_shot((P, i)) for i in idx)
    else:
        import multiprocessing as mp
        pool = mp.get_context("spawn").Pool(jobs); it = pool.imap_unordered(render_shot, [(P, i) for i in idx])
    for i, st, dt in it:
        done += 1; fdone += tl.shots[i]["f1"] - tl.shots[i]["f0"]; el = time.time() - t0
        eta = el / max(fdone, 1) * (frames - fdone)
        print(f"[{done}/{len(idx)}] shot {i} {st} {dt:.0f}s | {fdone / FPS:.0f}/{frames / FPS:.0f}s of video | ETA {eta / 60:.1f} min", flush=True)
    if jobs != 1: pool.close(); pool.join()
    concat(P)


def concat(P):
    setup(P); tl = _G["tl"]; segs = os.path.join(P, "work", SEGS)
    missing = [i for i in range(len(tl.shots)) if not os.path.exists(os.path.join(segs, f"{i:04d}.mp4"))]
    if missing: print("not rendered yet:", missing); return False
    lst = os.path.join(P, "work", "list.txt")
    with open(lst, "w") as fh:
        for i in range(len(tl.shots)): fh.write(f"file '{SEGS}/{i:04d}.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(P, "work", "video.mp4")], check=True)
    print("video ->", os.path.join(P, "work", "video.mp4")); return True


def shot_caption(shot, spoken):
    """Use the final script's sentence indices, with an explicit silent marker."""
    if not shot["sents"]:
        return "[silent card]"
    return " ".join(spoken[i] for i in shot["sents"] if 0 <= i < len(spoken)) or "[script unavailable]"


def caption_lines(text, font, width):
    """At most two measured lines; even unbroken text cannot spill into another tile."""
    lines, remaining = [], " ".join(text.split())
    while remaining and len(lines) < 2:
        if font.measureText(remaining) <= width:
            lines.append(remaining)
            break
        n = 1
        while n < len(remaining) and font.measureText(remaining[:n + 1] + "…") <= width:
            n += 1
        if len(lines) == 1:
            lines.append(remaining[:n].rstrip() + "…")
            break
        boundary = remaining.rfind(" ", 0, n + 1)
        cut = boundary if boundary > 0 else n
        lines.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    return lines


def stills(P, which=None, fracs=(.5,), per_sheet=24, out_name="sheet"):
    """Contact sheet(s) of mid-frames. which: list of shot indices (default all)."""
    setup(P); tl = _G["tl"]; whips = whip_flags(tl); idx = which if which is not None else list(range(len(tl.shots)))
    from .timing import sentences
    script_path = os.path.join(P, "script.txt")
    with open(script_path, encoding="utf-8") as source:
        spoken = sentences(source.read())
    tiles = []
    for i in idx:
        shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"])
        for q in fracs:
            f = shot.f0 + int((shot.f1 - shot.f0 - 1) * q); fr_ = Frame()
            if shot.pol and f / FPS >= shot.pol["t"]: draw_frame(shot, fr_, int(shot.pol["t"] * FPS + 1), False, False)
            draw_frame(shot, fr_, f, False, False); tiles.append((i, shot.kind, f, fr_.image()))
    tw, th, cols = 480, 270, 4; paths = []
    for s0 in range(0, len(tiles), per_sheet):
        chunk = tiles[s0:s0 + per_sheet]; rows = math.ceil(len(chunk) / cols)
        sheet = skia.Surface(cols * tw, rows * (th + 76)); c = sheet.getCanvas(); c.clear(C((20, 20, 26)))
        for j, (i, kind, f, img) in enumerate(chunk):
            x, y = (j % cols) * tw, (j // cols) * (th + 76)
            c.drawImageRect(img, skia.Rect(x + 2, y + 2, x + tw - 2, y + th - 2), skia.SamplingOptions(skia.FilterMode.kLinear))
            shot = tl.shots[i]
            setname = shot["spec"].get("set") or DEFAULT_SET.get(kind, "void")
            header = f"#{i} {kind} [{setname}]  {f / FPS:.1f}s"
            c.drawString(header, x + 8, y + th + 22, skia.Font(KALAM, fit_size(header, 20, tw - 16, KALAM)), fp('#FFFFFF'))
            font = skia.Font(FONT_HAND, 17)
            for line_i, text in enumerate(caption_lines(shot_caption(shot, spoken), font, tw - 16)):
                c.drawString(text, x + 8, y + th + 44 + line_i * 21, font, fp('#CFC9BC'))
        pth = os.path.join(P, "work", f"{out_name}_{s0 // per_sheet + 1}.jpg"); sheet.makeImageSnapshot().save(pth, skia.kJPEG); paths.append(pth)
    print("\n".join(paths)); return paths
