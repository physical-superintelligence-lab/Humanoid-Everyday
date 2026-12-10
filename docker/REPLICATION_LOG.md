---
venue: ICRA
year: 2026
repo: ausbxuse__Humanoid-Everyday
url: https://github.com/ausbxuse/Humanoid-Everyday
commit: 7c427fd
paper: "Humanoid Everyday: A Comprehensive Robotic Dataset for Open-World Humanoid Manipulation"
languages: Python
ros: none
upstream_docker: none
replication_files: Dockerfile, .dockerignore, docker/fetch_task.sh, docker/demo/run_demo.sh, docker/demo/run_demo.py, docker/shim/he_imageio_ffmpeg_shim.py, docker/shim/sitecustomize.py
base_image: python:3.10-slim-bookworm
gpu_required: "no"
data: downloaded 1 task zip compress_a_small_air_pump_g1 (G1, 2.44 GB zip / 3.3 GB extracted) from the authors' public Dropbox per-task links
demo: Dataloader over all 40 episodes of one task (schema/dims/rate/tactile checks, sampled RGB+depth+LiDAR loading), README example, headless display_* helpers, he2lerobot conversion of 2 episodes to LeRobot parquet+mp4
run_command: docker build --progress=plain -t osrr/ausbxuse__humanoid-everyday:demo . && docker/fetch_task.sh $D compress_a_small_air_pump_g1 && docker run --rm --name osrr_he_demo -u $(id -u):$(id -g) -e HOME=/tmp -v $D:/data osrr/ausbxuse__humanoid-everyday:demo
result: success
result_detail: "compress_a_small_air_pump_g1: 40 episodes (1 empty), 12261 frames at 29.98 Hz, G1 dims 14 arm/15 leg/14 hand/18 tactile sensors, README states/actions 28-d, LiDAR 6.5-7.0k pts, 304 RGB/depth/LiDAR frames loaded; he2lerobot 2 eps -> 602 rows + mp4; 17/17 checks PASS"
fixes: he2lerobot.py imopen(plugin="ffmpeg") not registered in any imageio -> sitecustomize shim registering an imageio-ffmpeg v3 writer; Pillow undeclared dependency added; display_* GUI calls replaced by file writers in the demo; empty episode_0 (data.json == []) skipped for README example/conversion (he2lerobot would assert on it)
image_size: 2.42 GB
build_minutes: 13
work_minutes: 25
date: "2026-12-06"
---

## Summary

Humanoid Everyday is a dataset paper (Unitree G1/H1 teleoperated demonstrations, 260 tasks, 40 episodes per
task, 30 Hz, RGB + depth + LiDAR + joints/IMU/odometry/tactile + teleop actions). The repository contains only
a dataloader (`humanoid_everyday.Dataloader`) for the raw per-task zips and a converter to LeRobot format
(`scripts/he2lerobot.py`); no model/training code. I containerised it (CPU-only, python 3.10 + open3d 0.18),
downloaded one publicly available task zip (2.44 GB, no account) and ran a headless demo that exercises the
dataloader over the whole task, checks the schema/dimensions/rate against README/paper, runs the README example
and the `display_*` helpers headlessly, and converts two episodes with `he2lerobot.py`. All 17 checks pass.
One upstream bug in `he2lerobot.py` (unregistered imageio plugin name) had to be worked around in Docker.

## Repository

- `humanoid_everyday/core.py`: `Dataloader(zip)` extracts the zip next to itself, indexes every `data.json`,
  random access `ds[episode][step]`; decodes RGB (PIL), lzma-compressed uint16 depth, PCD LiDAR (open3d).
- `humanoid_everyday/test.py`: README example with a hard-coded zip path.
- `scripts/he2lerobot.py`: raw -> LeRobot v2.0 (parquet per episode, h264 mp4, meta json), optional HF push.
- No Dockerfile, no tests, no CI. Python only; setup.py declares numpy/open3d/tqdm (Pillow missing).

## Steps

1. Read README/core.py/he2lerobot.py.
2. Data: the HF LeRobot datasets (`USC-GVL/*`, redirecting to `USC-PSI-Lab/*`) are public but are already
   converted (the repo dataloader cannot read them). The raw per-task zips are linked from the authors' Google
   sheet (public CSV export: 259 task rows, 127 G1 / 132 H1, 7 categories). Probing all 259 Dropbox links:
   only 6 returned a file; the others served "Dropbox - Link Temporarily Disabled" (traffic limit). Smallest
   available: `compress_a_small_air_pump_g1` (2.44 GB) -> downloaded in ~10 min (`docker/fetch_task.sh` automates
   this and has `--list`). Archive: 39,446 files, 3.3 GB extracted, 40 episode folders.
3. `Dockerfile`: python:3.10-slim-bookworm + libgomp/libGL/libX11 for open3d, `numpy<2 open3d==0.18.0 tqdm pillow
   imageio[ffmpeg] pandas datasets==3.2.0 huggingface_hub pyarrow`, `pip install .`. Build 13 min, almost all
   of it slow apt mirror downloads (host load avg ~6-11 during the build, parallel replications).
4. First run: crashed in my script because `episode_0` has an empty `data.json` (`[]`): 0 frames. Made the demo
   report empty episodes and use non-empty ones for the README example/display/conversion.
5. Second run: everything OK except `he2lerobot.py`:
   `ValueError: \`ffmpeg\` is not a registered plugin name.` from
   `iio.imopen(vid_path, "w", plugin="ffmpeg", fps=FPS, codec="libx264", macro_block_size=None)`. imageio 2.36.1 and
   2.38.0 only register the legacy `FFMPEG` (whose constructor rejects `fps`) and `pyav`. Fix (no upstream edit):
   `docker/shim/` with a `sitecustomize.py` (on `PYTHONPATH`) registering a small v3 "ffmpeg" writer plugin backed by
   `imageio_ffmpeg.write_frames`; verified 20-frame h264 30 fps round trip.
6. Third run: PASS (17/17). Decoded the produced mp4 (285 frames 480x640x3, mean intensity 113) and viewed the
   PNG written by `display_image` (egocentric view of the air pump on the floor).

## Result

Run time ~2 min with `--cpus 3` (host load average 23-32 during the run, other replications in parallel;
indexing 40 JSON files took 67 s of that, 12.6 s on a quieter host).

```
Finished indexing 40 episodes.
[demo] empty episodes (data.json == []): 1 ['episode_0']
[demo] robot_type values: ['g1']
[demo] episodes=40 (non-empty 39) frames=12261 len (non-empty) min/mean/max=266/314.4/498
[demo] recording rate (from 'time'): mean 29.98 Hz, min 29.60, max 30.00
[demo] mean episode duration: 10.5 s
[demo] OK   dim states.arm_state==14 got [14]
[demo] OK   dim states.leg_state==15 got [15]
[demo] OK   dim states.hand_state==14 got [14]
[demo] OK   recording rate ~30 Hz median 30.00 Hz
[demo] OK   G1 tactile: 9 sensors per hand got [18]
[demo] loaded 304 full frames (RGB+depth+LiDAR) in 4.6s, errors=0
[demo] LiDAR points/frame: min 6528 mean 6672 max 7008 (README: ~6k)
[demo] README example: robot=G1 states (28,) actions (28,) image (480, 640, 3) depth (480, 640) lidar (6528, 3)
[demo] display_* wrote /data/demo_out/display_image.png ((640, 480))
[demo] display_* wrote /data/demo_out/display_1.ply (291548)
[demo] display_* wrote /data/demo_out/display_2.ply (6528)
Kept 2/2 episodes, total 602 frames
[demo] info.json: robot_type=g1 episodes=2 frames=602 fps=30
[demo] stats.json[g1] action dim=28
[demo] parquet ep0 (raw episode_19): rows=285 (raw frames 285), action dim=28, lidar pts[0]=4683, mp4=0.4 MB, action matches raw (hand+arm order)=True
[demo] parquet ep1 (raw episode_6): rows=317 (raw frames 317), action dim=28, lidar pts[0]=4781, mp4=0.5 MB, action matches raw (hand+arm order)=True
[demo] 17/17 checks passed
[demo] RESULT: PASS
```

Comparison with paper/README for this task: 40 episodes per task (matches; 1 of them has an empty data.json), 30 Hz
(measured 29.98 Hz), all listed modalities present (RGB 480x640x3, depth uint16 480x640, LiDAR ~6k points, joints,
IMU, odometry, 9 tactile sensors per hand for G1, teleop head/hand poses, IK solution, feed-forward torques); G1
state/action dims 28 as stated in README. Task sheet lists 259 tasks (paper/README: 260).

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/ausbxuse__Humanoid-Everyday.git
cd ausbxuse__Humanoid-Everyday
docker build --progress=plain -t osrr/ausbxuse__humanoid-everyday:demo .
D=$PWD/he_data
docker/fetch_task.sh $D compress_a_small_air_pump_g1      # or: docker/fetch_task.sh --list
docker run --rm --name osrr_he_demo -u $(id -u):$(id -g) -e HOME=/tmp -v $D:/data \
  osrr/ausbxuse__humanoid-everyday:demo                   # [/data/<task>.zip] to use another task
```
Outputs go to `$D/demo_out` (PNG/PLY from display_*, `lerobot_build/`); the zip is extracted to `$D/<task>/`.

## Limitations / notes

- Only one G1 task (~0.5% of the dataset) was tested; no H1 task was available in a small size (the only
  reachable H1 zip was 4.1 GB, and most Dropbox links were "Temporarily Disabled"), so the H1 branch (12-dim
  hand representation conversion) was not exercised on real data. Policy learning/evaluation is out of scope.
- Upstream issues found: `he2lerobot.py` uses an imageio plugin name ("ffmpeg") that imageio does not register
  (shimmed); the converter asserts on empty episodes (`No valid rows`), so converting this full task as shipped
  would crash on `episode_0` (empty data.json); he2lerobot action order is hand+arm whereas README builds arm+hand;
  he2lerobot drops all-zero LiDAR points (4.7k vs 6.5k points/frame from the Dataloader); `display_depth_point_cloud`
  uses hard-coded intrinsics (not the per-robot ones in README) and a per-pixel Python loop; Pillow is an undeclared
  dependency; `Dataloader` always re-extracts the zip into its parent folder (needs write access, ~1.35x zip size).
- CPU-only throughout (no GPU needed). The `--push` HF upload path was not exercised (needs an account).
