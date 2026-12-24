"""Replication shim: scripts/he2lerobot.py calls
    iio.imopen(path, "w", plugin="ffmpeg", fps=30, codec="libx264", macro_block_size=None)
but no released imageio (checked 2.36.1, 2.38.0) registers a v3 plugin named "ffmpeg"
(only the legacy "FFMPEG", whose constructor rejects fps/codec), so the call raises
"`ffmpeg` is not a registered plugin name". This registers a minimal v3-style "ffmpeg" writer
on top of imageio-ffmpeg (loaded from sitecustomize.py; upstream files are left untouched).
"""
import numpy as np


class FFmpegWriterPlugin:
    def __init__(self, request, fps=30, codec="libx264", macro_block_size=16, quality=None,
                 pix_fmt_out="yuv420p", **kwargs):
        self._path = request.get_local_filename()
        self._kw = dict(fps=fps, codec=codec, macro_block_size=macro_block_size or 1,
                        pix_fmt_out=pix_fmt_out, quality=quality)
        self._gen = None

    def write(self, ndimage, **kwargs):
        import imageio_ffmpeg
        frames = np.asarray(ndimage)
        if frames.ndim == 3:
            frames = frames[None]
        for fr in frames:
            fr = np.ascontiguousarray(fr[..., :3].astype(np.uint8))
            if self._gen is None:
                h, w = fr.shape[:2]
                self._gen = imageio_ffmpeg.write_frames(self._path, (w, h), **self._kw)
                self._gen.send(None)
            self._gen.send(fr)

    def close(self):
        if self._gen is not None:
            self._gen.close()
            self._gen = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def register():
    import imageio.config as cfg
    if "ffmpeg" not in cfg.known_plugins:
        cfg.known_plugins["ffmpeg"] = cfg.PluginConfig(
            name="ffmpeg", class_name="FFmpegWriterPlugin", module_name="he_imageio_ffmpeg_shim")
