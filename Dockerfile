#### CPU-only, headless replication image for Humanoid Everyday (ICRA 2026) -- dataset paper.
####
#### The repository ships the `humanoid_everyday` dataloader (raw per-task zip -> episodes/frames with
#### RGB, uint16 depth (lzma), LiDAR PCD, joint/IMU/odometry/tactile/teleop actions) and
#### `scripts/he2lerobot.py` (raw tasks -> LeRobot v2.0 parquet + mp4). No GPU, no training.
####
#### Build (from the repository root):
####   docker build --progress=plain -t osrr/ausbxuse__humanoid-everyday:demo .
####
#### Data: one task zip from the authors' public Dropbox (per-task links in their Google sheet, see
#### docker/fetch_task.sh). Many per-task links are "Temporarily Disabled" (Dropbox traffic limit);
#### compress_a_small_air_pump_g1 (2.4 GB, G1) was reachable on 2026-12-06:
####   docker/fetch_task.sh /path/to/data compress_a_small_air_pump_g1
####
#### Run the headless demo (dataloader over all episodes, schema/shape/rate checks, headless versions
#### of display_* helpers, he2lerobot conversion of 2 episodes; prints "[demo] RESULT: PASS|FAIL"):
####   docker run --rm --name osrr_he_demo -v /path/to/data:/data \
####     osrr/ausbxuse__humanoid-everyday:demo [/data/compress_a_small_air_pump_g1.zip]
#### Outputs (PLY point clouds, PNG, LeRobot build) are written under /data/demo_out.
#### Note: the upstream Dataloader extracts the zip next to itself, so /data must be writable.
FROM python:3.10-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1
# open3d (CPU wheel) needs libgomp/libGL/libX11 at import time even when nothing is shown.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 libgl1 libglib2.0-0 libx11-6 libxext6 libxrender1 libusb-1.0-0 unzip curl \
    && rm -rf /var/lib/apt/lists/*

# Dataloader deps (setup.py lists numpy/open3d/tqdm; Pillow is used but not declared) +
# he2lerobot.py deps (imageio[ffmpeg], pandas, datasets, huggingface_hub; push to HF is never used).
RUN pip install "numpy<2" "open3d==0.18.0" tqdm pillow \
        "imageio[ffmpeg]==2.36.1" "pandas<2.3" "datasets==3.2.0" "huggingface_hub<0.30" pyarrow

WORKDIR /opt/humanoid_everyday
COPY . /opt/humanoid_everyday
RUN pip install --no-deps . && chmod +x docker/demo/*.sh docker/*.sh
# Fix for he2lerobot.py: imageio has no v3 plugin named "ffmpeg" -> register a small shim (docker/shim).
ENV PYTHONPATH=/opt/humanoid_everyday/docker/shim

ENTRYPOINT ["/opt/humanoid_everyday/docker/demo/run_demo.sh"]
CMD ["/data/compress_a_small_air_pump_g1.zip"]
