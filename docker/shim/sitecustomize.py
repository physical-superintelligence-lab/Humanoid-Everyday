# Replication: register the "ffmpeg" imageio v3 writer used by scripts/he2lerobot.py (see shim module).
try:
    import he_imageio_ffmpeg_shim
    he_imageio_ffmpeg_shim.register()
except Exception as e:  # never break interpreter start-up
    import sys
    print(f"[sitecustomize] ffmpeg shim not registered: {e}", file=sys.stderr)
