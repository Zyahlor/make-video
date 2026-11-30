"""Hardware-accelerated Skia Ganesh OpenGL GPU rendering backend (RTX / OpenGL)."""
from __future__ import annotations

import atexit
import os
import numpy as np
import skia

from .kit import C, H, LINEAR, OH, OS, OW, W, _lut, hx, radial

_GPU_CTX = None
_GPU_PROBED = False


def gpu_enabled() -> bool:
    return os.environ.get("RM_GPU", "auto").strip().lower() not in ("0", "false", "off", "cpu", "no")


class GPUContext:
    """Headless GLFW + Skia GrDirectContext(OpenGL) surface & GPU post-processing pipeline."""

    def __init__(self, ow: int = OW, oh: int = OH):
        import glfw

        self._glfw = glfw
        if not glfw.init():
            raise RuntimeError("glfw.init() failed")
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        self.win = glfw.create_window(64, 64, "", None, None)
        if not self.win:
            glfw.terminate()
            raise RuntimeError("glfw.create_window() failed")
        glfw.make_context_current(self.win)

        self.ctx = skia.GrDirectContext.MakeGL()
        if self.ctx is None:
            glfw.destroy_window(self.win)
            glfw.terminate()
            raise RuntimeError("skia.GrDirectContext.MakeGL() returned None")

        self.ow, self.oh = int(ow), int(oh)
        self.info = skia.ImageInfo.MakeN32Premul(self.ow, self.oh)
        self.surf = skia.Surface.MakeRenderTarget(self.ctx, skia.Budgeted.kNo, self.info)
        self.scratch = skia.Surface.MakeRenderTarget(self.ctx, skia.Budgeted.kNo, self.info)
        self.bw, self.bh = max(1, self.ow // 4), max(1, self.oh // 4)
        self.bloom_info = skia.ImageInfo.MakeN32Premul(self.bw, self.bh)
        self.bloom_surf = skia.Surface.MakeRenderTarget(self.ctx, skia.Budgeted.kNo, self.bloom_info)
        if not (self.surf and self.scratch and self.bloom_surf):
            self.close()
            raise RuntimeError("Failed to allocate GPU render targets")

        # Precompute GPU color filters matching kit.finish() (4x5 RGBA matrices, 1 GPU instruction)
        c_g, l_g = 0.97, 0.012
        self.grade_cf = skia.ColorFilters.Matrix([
            c_g, 0, 0, 0, l_g,
            0, c_g, 0, 0, l_g,
            0, 0, c_g, 0, l_g,
            0, 0, 0, 1, 0,
        ])
        # Bright-pass for quarter-res bloom: clamp(1.45 * (x - 180/255), 0, 1)
        bp_s, bp_o = 1.45, -1.45 * (180.0 / 255.0)
        self.bright_cf = skia.ColorFilters.Matrix([
            bp_s, 0, 0, 0, bp_o,
            0, bp_s, 0, 0, bp_o,
            0, 0, bp_s, 0, bp_o,
            0, 0, 0, 1, 0,
        ])
        self._vig_shaders: dict[float, skia.Shader] = {}

    def upload_image(self, img: skia.Image | None) -> skia.Image | None:
        """Upload a CPU skia.Image to a GPU texture once; returns original if upload unsupported."""
        if img is None:
            return None
        try:
            tex = img.makeTextureImage(self.ctx)
            return tex if tex is not None else img
        except Exception:
            return img

    def upload_shot(self, shot) -> None:
        """Upload static cached bitmaps of a shot to VRAM once per shot."""
        if getattr(shot, "_gpu_uploaded", False):
            return
        shot.bg = self.upload_image(shot.bg)
        shot.mask = self.upload_image(shot.mask)
        shot.glow = self.upload_image(shot.glow)
        layers = getattr(shot, "layers", None)
        if layers is not None:
            layers.far = self.upload_image(layers.far)
            layers.mid = self.upload_image(layers.mid)
            layers.fg = self.upload_image(layers.fg)
            if layers.occluders:
                layers.occluders = [(zy, self.upload_image(im)) for zy, im in layers.occluders]
        shot._gpu_uploaded = True

    def _vig_shader(self, strength: float) -> skia.Shader:
        key = round(float(strength), 3)
        sh = self._vig_shaders.get(key)
        if sh is None:
            cx, cy = self.ow * 0.5, self.oh * 0.5
            rad = (cx * cx + cy * cy) ** 0.5
            a_edge = int(max(0, min(255, round(key * 255))))
            sh = radial(cx, cy, rad, [hx("#000000", 0), hx("#000000", 0), hx("#000000", a_edge)], [0.0, 0.44, 1.0])
            self._vig_shaders[key] = sh
        return sh

    def finish_gpu(self, bloom: float = 0.40, vig: float = 0.64) -> None:
        """GPU-accelerated equivalent of kit.finish(): quarter-res bloom + contrast/lift LUT + vignette."""
        snap = self.surf.makeImageSnapshot()
        c = self.surf.getCanvas()

        # 1. Grade (contrast + lift LUT) in 1 GPU pass
        p_grade = skia.Paint(ColorFilter=self.grade_cf, BlendMode=skia.BlendMode.kSrc)
        c.drawImage(snap, 0, 0, LINEAR, p_grade)

        # 2. Quarter-res GPU bloom
        if bloom > 0.0:
            bc = self.bloom_surf.getCanvas()
            bc.clear(C((0, 0, 0), 0))
            p_bp = skia.Paint(ColorFilter=self.bright_cf)
            bc.drawImageRect(snap, skia.Rect(0, 0, self.bw, self.bh), LINEAR, p_bp)
            bsnap = self.bloom_surf.makeImageSnapshot()
            p_bloom = skia.Paint(
                BlendMode=skia.BlendMode.kPlus,
                Alphaf=min(1.0, float(bloom) * 0.65),
                ImageFilter=skia.ImageFilters.Blur(7.5 * OS, 7.5 * OS),
            )
            c.drawImageRect(bsnap, skia.Rect(0, 0, self.ow, self.oh), LINEAR, p_bloom)

        # 3. Radial vignette in 1 GPU pass
        if vig > 0.0:
            p_vig = skia.Paint(Shader=self._vig_shader(vig))
            c.drawRect(skia.Rect(0, 0, self.ow, self.oh), p_vig)

    def hblur_gpu(self, sig: float) -> None:
        """Horizontal whip-pan motion blur on GPU."""
        if sig <= 0:
            return
        snap = self.surf.makeImageSnapshot()
        c = self.surf.getCanvas()
        p = skia.Paint(
            BlendMode=skia.BlendMode.kSrc,
            ImageFilter=skia.ImageFilters.Blur(float(sig) * 0.9 * OS, 0.0),
        )
        c.drawImage(snap, 0, 0, LINEAR, p)

    def readback(self, dst_buf: np.ndarray) -> None:
        """Flush GPU commands and copy rendered pixels once into premultiplied numpy buffer."""
        self.surf.flushAndSubmit()
        self.surf.readPixels(self.info, dst_buf, self.ow * 4, 0, 0)
        dst_buf[..., 3] = 255

    def close(self) -> None:
        try:
            if getattr(self, "ctx", None) is not None:
                self.ctx.abandonContext()
                self.ctx = None
        except Exception:
            pass
        try:
            if getattr(self, "win", None) is not None:
                self._glfw.destroy_window(self.win)
                self.win = None
                self._glfw.terminate()
        except Exception:
            pass


def get_gpu_context(ow: int = OW, oh: int = OH) -> GPUContext | None:
    """Return process-wide GPUContext if available and enabled, else None."""
    global _GPU_CTX, _GPU_PROBED
    if not gpu_enabled():
        return None
    if _GPU_CTX is not None and (_GPU_CTX.ow, _GPU_CTX.oh) == (int(ow), int(oh)):
        return _GPU_CTX
    if _GPU_PROBED and _GPU_CTX is None:
        return None
    _GPU_PROBED = True
    try:
        _GPU_CTX = GPUContext(ow, oh)
        atexit.register(_GPU_CTX.close)
        return _GPU_CTX
    except Exception:
        _GPU_CTX = None
        return None
