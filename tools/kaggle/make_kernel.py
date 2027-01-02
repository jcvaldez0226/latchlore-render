"""Build a self-contained Kaggle script kernel that renders one LatchLore job on a free Kaggle GPU (Cycles).
Usage (GitHub Actions): python tools/kaggle/make_kernel.py render-jobs/kaggle-<name>.json build/kernel
No secrets here: the Kaggle token comes from the KAGGLE_API_TOKEN secret in the workflow.

Job JSON:
  {"out_name": "001-park-at-60", "scene": "render-jobs/scenes/001-park-at-60.py", "fps": 24, "duration": 52.4,
   "res": [1080, 1920], "samples": 24, "frame_start": 0, "frame_end": null, "stills": [0.0, 12.5],
   "assets": [{"url": "https://dl.polyhaven.org/...1k.hdr", "name": "lab.hdr"}]}
The scene file defines build(ll, sc, ctx) -> state and animate(state, t). With "stills" only those times are
rendered (look tests); otherwise every frame is rendered and encoded to <out_name>.mp4.
"""
import json, sys, pathlib, base64

job_path, out_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
root = pathlib.Path(__file__).resolve().parent.parent.parent
job = json.loads(job_path.read_text())
out_dir.mkdir(parents=True, exist_ok=True)
files = {"ll.py": (root / "blender" / "ll.py").read_bytes(), "scene.py": (root / job["scene"]).read_bytes()}
for p in list((root / "brand" / "fonts").glob("*.ttf")) + [root / "brand" / "dial-psi.png"]:
    files["brand/" + p.name] = p.read_bytes()
blob = {k: base64.b64encode(v).decode() for k, v in files.items()}

kernel = f'''
import subprocess, sys, json, time, pathlib, base64, shutil, traceback, urllib.request
t_all = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "bpy", "imageio-ffmpeg"], check=True)
subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader > /kaggle/working/gpu.txt || true", shell=True)
W = pathlib.Path("/kaggle/working"); SRC = pathlib.Path("/tmp/ll_src"); FR = pathlib.Path("/tmp/ll_frames")   # /kaggle/src is read-only
for d in (SRC / "brand", SRC / "assets", FR): d.mkdir(parents=True, exist_ok=True)
for name, b in json.loads({json.dumps(json.dumps(blob))}).items():
    (SRC / name).write_bytes(base64.b64decode(b))
JOB = json.loads({json.dumps(json.dumps(job))})
res = {{"job": {{k: v for k, v in JOB.items()}}, "gpu": (W / "gpu.txt").read_text().strip()}}
try:
    for a in JOB.get("assets", []):
        try:
            rq = urllib.request.Request(a["url"], headers={{"User-Agent": "Mozilla/5.0 latchlore-render"}})
            (SRC / "assets" / a["name"]).write_bytes(urllib.request.urlopen(rq, timeout=120).read())
            res.setdefault("assets_ok", []).append(a["name"])
        except Exception as e:
            res.setdefault("assets_failed", []).append(a["name"] + ": " + repr(e)[:200])
    sys.path.insert(0, str(SRC))
    import bpy, ll, scene
    res["blender"] = bpy.app.version_string
    sc = ll.reset()
    w, h = JOB.get("res", [1080, 1920])
    ll.setup_render(sc, w, h, JOB.get("samples", 24), gpu=True)
    sc.cycles.denoiser = "OPENIMAGEDENOISE"     # OptiX denoiser failed on Kaggle T4 (Curio tests)
    try: sc.cycles.denoising_use_gpu = True
    except Exception: pass
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    ctx = {{"brand": str(SRC / "brand"), "assets": str(SRC / "assets"), "font": str(SRC / "brand" / "BarlowCondensed-ExtraBold.ttf")}}
    state = scene.build(ll, sc, ctx)
    fps = JOB.get("fps", 24); times = []
    def shoot(t, path):
        scene.animate(state, t); bpy.context.view_layer.update()
        sc.render.filepath = str(path); t1 = time.time(); bpy.ops.render.render(write_still=True); times.append(time.time() - t1)
    if JOB.get("stills"):
        for i, t in enumerate(JOB["stills"]):
            shoot(t, W / f"still_{{i:02d}}.jpg")
        res["stills"] = len(times)
    else:
        n = int(round(JOB["duration"] * fps)); f0 = JOB.get("frame_start") or 0; f1 = min(n, JOB.get("frame_end") or n)
        for f in range(f0, f1):
            shoot(f / fps, FR / f"f_{{f:05d}}.jpg")
            if f % 50 == 0: print("frame", f, "of", f1, round(times[-1], 2), "s", flush=True)
        import imageio_ffmpeg
        out = W / (JOB["out_name"] + ".mp4")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-framerate", str(fps), "-start_number", str(f0), "-i", str(FR / "f_%05d.jpg"),
                        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", str(out)], check=True)
        res["mp4"] = out.name; res["mp4_bytes"] = out.stat().st_size
        for k, f in enumerate([f0, (f0 + f1) // 2, f1 - 1]):
            shutil.copy(FR / f"f_{{f:05d}}.jpg", W / f"preview_{{k}}.jpg")
    res.update(frames=len(times), sec_per_frame_first=round(times[0], 2), sec_per_frame_avg=round(sum(times) / len(times), 2))
except Exception:
    res["error"] = traceback.format_exc()[-3000:]
res["total_s"] = round(time.time() - t_all, 1)
(W / "result.json").write_text(json.dumps(res, indent=2))
print(json.dumps(res, indent=2))
'''
(out_dir / "latchlore_render.py").write_text(kernel)
user = job.get("kaggle_user", "johnvaldez26")
slug = job.get("kernel_slug", "latchlore-render")  # separate kernel from Curio's "curio-render"; override if a version is stuck QUEUED on Kaggle
(out_dir / "kernel-metadata.json").write_text(json.dumps({
    "id": f"{user}/{slug}", "title": slug, "code_file": "latchlore_render.py", "language": "python",
    "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
    "machine_shape": job.get("machine_shape", "NvidiaTeslaT4"),
    "dataset_sources": [], "competition_sources": [], "kernel_sources": []}, indent=2))
print("kernel written:", user + "/" + slug, "files:", list(files))
