"""Headless replication demo for Humanoid Everyday (dataset paper, ICRA 2026).

1. Loads a downloaded task zip with the repository's `humanoid_everyday.Dataloader` (as in README/test.py).
2. Walks every episode / frame of the low-dim stream and loads RGB, depth and LiDAR for a sample
   of frames; checks the schema, dimensions and recording rate against README/paper.
3. Runs the README example (states/actions construction, batch loading episode[0:4]).
4. Runs the display_* helpers headlessly (open3d window / PIL viewer replaced by file writers).
5. Converts 2 episodes with scripts/he2lerobot.py (no --push) and checks the parquet/mp4/meta output.
Prints "[demo] RESULT: PASS|FAIL".
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image

from humanoid_everyday import Dataloader

p = argparse.ArgumentParser()
p.add_argument("zip")
p.add_argument("--out", default=None, help="output dir (default: <zip dir>/demo_out)")
p.add_argument("--heavy-every", type=int, default=50, help="load image/depth/lidar every N frames")
p.add_argument("--convert-episodes", type=int, default=2)
args = p.parse_args()

out = Path(args.out or os.path.join(os.path.dirname(os.path.abspath(args.zip)), "demo_out"))
out.mkdir(parents=True, exist_ok=True)
checks = []


def check(name, ok, info=""):
    checks.append((name, bool(ok)))
    print(f"[demo] {'OK  ' if ok else 'FAIL'} {name} {info}")


t0 = time.time()
ds = Dataloader(args.zip)
print(f"[demo] Dataloader indexed {len(ds)} episodes in {time.time()-t0:.1f}s")
check("episodes indexed", len(ds) > 0, f"n={len(ds)} (README: 40 episodes per task)")

# ---------------------------------------------------------------- low-dim pass over all frames
lens, rates, dims = [], [], {}
robot_types = set()
def note(k, v):
    dims.setdefault(k, set()).add(v)

for e in range(len(ds)):
    ep = ds[e]
    meta = ep.frames_meta
    lens.append(len(meta))
    t = np.array([f["time"] for f in meta], dtype=np.float64)
    if len(t) > 1:
        rates.append((len(t) - 1) / (t[-1] - t[0]))
    for f in meta:
        st, ac = f["states"], f["actions"]
        rt = f.get("robot_type", st.get("robot_type") if isinstance(st, dict) else None)
        robot_types.add(str(rt) if rt is not None else "H1 (no robot_type field)")
        for k in ("arm_state", "leg_state", "hand_state"):
            note(f"states.{k}", len(st[k]))
        note("states.hand_pressure_state(#sensors)", len(st.get("hand_pressure_state") or []))
        for k in ("quaternion", "accelerometer", "gyroscope", "rpy"):
            note(f"states.imu.{k}", len(st["imu"][k]))
        for k in ("position", "velocity", "rpy", "quat"):
            note(f"states.odometry.{k}", len(st["odometry"][k]))
        for k in ("left_angles", "right_angles", "sol_q", "tau_ff"):
            note(f"actions.{k}", len(ac[k]))
        for k in ("head_rmat", "left_pose", "right_pose"):
            note(f"actions.{k}", str(np.asarray(ac[k]).shape))

lens = np.array(lens); rates = np.array(rates)
empty = [os.path.basename(ds.episodes_index[e][0]) for e in range(len(ds)) if lens[e] == 0]
nonempty = [e for e in range(len(ds)) if lens[e] > 0]
print(f"[demo] empty episodes (data.json == []): {len(empty)} {empty}")
print(f"[demo] robot_type values: {sorted(robot_types)}")
ne = lens[lens > 0]
print(f"[demo] episodes={len(lens)} (non-empty {len(ne)}) frames={lens.sum()} len (non-empty) min/mean/max={ne.min()}/{ne.mean():.1f}/{ne.max()}")
print(f"[demo] recording rate (from 'time'): mean {rates.mean():.2f} Hz, min {rates.min():.2f}, max {rates.max():.2f}")
print(f"[demo] mean episode duration: {(lens[lens > 0] / rates).mean():.1f} s")
for k, v in dims.items():
    print(f"[demo]   {k:40s} {sorted(v)}")
is_g1 = any("g1" in r.lower() for r in robot_types)
exp = {"states.arm_state": 14, "states.leg_state": 15 if is_g1 else 13, "states.hand_state": 14 if is_g1 else 12,
       "states.imu.quaternion": 4, "states.odometry.position": 3, "actions.sol_q": 14,
       "actions.left_angles": 7 if is_g1 else 12}
for k, n in exp.items():
    check(f"dim {k}=={n}", dims.get(k) == {n}, f"got {sorted(dims.get(k, []))}")
check("recording rate ~30 Hz", 25 <= np.median(rates) <= 35, f"median {np.median(rates):.2f} Hz")
check("non-empty episodes", len(nonempty) > 0, f"{len(nonempty)}/{len(ds)}")
if is_g1:
    check("G1 tactile: 9 sensors per hand", dims["states.hand_pressure_state(#sensors)"] == {18},
          f"got {sorted(dims['states.hand_pressure_state(#sensors)'])}")

# ---------------------------------------------------------------- high-dim sample
t0 = time.time(); n_heavy = 0; npts = []; missing = 0
for e in nonempty:
    ep = ds[e]
    for i in list(range(0, len(ep), args.heavy_every)) + [len(ep) - 1]:
        try:
            fr = ep[i]
        except Exception as ex:  # noqa
            missing += 1; print(f"[demo] load error ep{e} step{i}: {ex}"); continue
        n_heavy += 1
        assert fr["image"].shape == (480, 640, 3) and fr["image"].dtype == np.uint8
        assert fr["depth"].shape == (480, 640) and fr["depth"].dtype == np.uint16
        assert fr["lidar"].ndim == 2 and fr["lidar"].shape[1] == 3
        npts.append(fr["lidar"].shape[0])
npts = np.array(npts)
print(f"[demo] loaded {n_heavy} full frames (RGB+depth+LiDAR) in {time.time()-t0:.1f}s, errors={missing}")
print(f"[demo] LiDAR points/frame: min {npts.min()} mean {npts.mean():.0f} max {npts.max()} (README: ~6k)")
check("RGB/depth/LiDAR frames load", n_heavy > 0 and missing == 0)
check("LiDAR ~6k points", 3000 <= np.median(npts) <= 12000, f"median {np.median(npts):.0f}")

# ---------------------------------------------------------------- README example (test.py logic)
episode = ds[nonempty[1] if len(nonempty) > 1 else nonempty[0]]
robot_type = "G1" if "robot_type" in episode[0] else "H1"
states = np.array(episode[0]["states"]["arm_state"] + episode[0]["states"]["hand_state"])
if robot_type == "H1":
    lq, rq = episode[0]["actions"]["left_angles"], episode[0]["actions"]["right_angles"]
    conv = lambda q: [1.7 - q[i] for i in [4, 6, 2, 0]] + [1.2 - q[8], 0.5 - q[9]]
    hand_actions = conv(lq) + conv(rq)
else:
    hand_actions = episode[0]["actions"]["left_angles"] + episode[0]["actions"]["right_angles"]
actions = np.array(episode[0]["actions"]["sol_q"] + hand_actions)
print(f"[demo] README example: robot={robot_type} states {states.shape} actions {actions.shape} "
      f"image {episode[0]['image'].shape} depth {episode[0]['depth'].shape} lidar {episode[0]['lidar'].shape}")
batch = episode[0:4]
print(f"[demo] batch episode[0:4]: {len(batch)} frames, image {batch[1]['image'].shape}")
n_exp = 28 if robot_type == "G1" else 26
check(f"README states/actions dim {n_exp}", states.shape == (n_exp,) and actions.shape == (n_exp,))
check("batch loading", len(batch) == 4)

# ---------------------------------------------------------------- display_* headless
saved = []
def _draw(geoms, *a, **k):
    pc = [g for g in geoms if isinstance(g, o3d.geometry.PointCloud)][0]
    f = out / f"display_{len(saved)}.ply"; o3d.io.write_point_cloud(str(f), pc); saved.append((f, len(pc.points)))
o3d.visualization.draw_geometries = _draw
Image.Image.show = lambda self, *a, **k: (self.save(out / "display_image.png"), saved.append((out / "display_image.png", self.size)))
t0 = time.time()
e0 = nonempty[0]
ds.display_image(e0, 1); ds.display_depth_point_cloud(e0, 1); ds.display_lidar_point_cloud(e0, 1)
for f, n in saved:
    print(f"[demo] display_* wrote {f} ({n})")
print(f"[demo] display_* took {time.time()-t0:.1f}s")
check("display_image/depth/lidar (headless)", len(saved) == 3 and all(f.exists() for f, _ in saved))

# ---------------------------------------------------------------- he2lerobot on a subset
task = Path(args.zip).stem
root = out / "he_raw_subset"
tdir = root / "demo_category" / task
tdir.mkdir(parents=True, exist_ok=True)
n_conv = min(args.convert_episodes, len(ds))
conv_eps = nonempty[:n_conv]  # he2lerobot asserts on empty episodes, so pick non-empty ones
for j, e in enumerate(conv_eps):
    src = Path(ds.episodes_index[e][0]); link = tdir / f"episode_{j}"
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(src)
work = out / "lerobot_build"
subprocess.run(["rm", "-rf", str(work)])
t0 = time.time()
r = subprocess.run([sys.executable, "he2lerobot.py", "--data-root", str(root), "--work-dir", str(work),
                    "--num-workers", str(min(2, n_conv))], cwd="/opt/humanoid_everyday/scripts")
print(f"[demo] he2lerobot exit={r.returncode} in {time.time()-t0:.1f}s")
ok = r.returncode == 0
if ok:
    import pandas as pd
    info = json.loads((work / "meta" / "info.json").read_text())
    print(f"[demo] info.json: robot_type={info['robot_type']} episodes={info['total_episodes']} frames={info['total_frames']} fps={info['fps']}")
    stats = json.loads((work / "meta" / "stats.json").read_text())
    for rt, s in stats.items():
        print(f"[demo] stats.json[{rt}] action dim={len(s['action_mean'])}")
    for j, e in enumerate(conv_eps):
        df = pd.read_parquet(work / "data" / "chunk-000" / f"episode_{j:06d}.parquet")
        vid = work / "videos" / "chunk-000" / "egocentric" / f"episode_{j:06d}.mp4"
        frames = ds[e].frames_meta
        a0 = np.asarray(df["action"].iloc[0], dtype=np.float32)
        f0 = frames[0]["actions"]
        ref = np.array(f0["left_angles"] + f0["right_angles"] + f0["sol_q"], dtype=np.float32) if robot_type == "G1" else None
        match = ref is None or np.allclose(a0, ref, atol=1e-5)
        print(f"[demo] parquet ep{j} (raw {os.path.basename(ds.episodes_index[e][0])}): rows={len(df)} (raw frames {len(frames)}), action dim={len(a0)}, "
              f"lidar pts[0]={len(df['observation.lidar'].iloc[0])}, mp4={vid.stat().st_size/1e6:.1f} MB, "
              f"action matches raw (hand+arm order)={match}")
        ok &= len(df) == len(frames) and vid.exists() and match and len(a0) == n_exp
check("he2lerobot conversion", ok)

npass = sum(c for _, c in checks)
print(f"[demo] {npass}/{len(checks)} checks passed")
print(f"[demo] RESULT: {'PASS' if npass == len(checks) else 'FAIL'}")
sys.exit(0 if npass == len(checks) else 1)
