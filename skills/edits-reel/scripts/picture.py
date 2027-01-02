#!/usr/bin/env python3
"""Make the picture of a cut straight from the original files: no Edits, no effects. 1080x1920, 30 a second, silent.
Usage: picture.py <work_dir> <cut.json> <out.mp4>       add sound with assemble.py (its sound.json comes from coverage.py --sound)
HDR clips come out in normal colour. Uses each shot's lut, speed, hold and the clip's rotation. "x": 0 to 1 moves the crop of a wide clip (0.5 is the middle)."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hdr import sdr, unlabelled
if len(sys.argv) != 4: sys.exit(__doc__)
full = lambda p: os.path.abspath(os.path.expanduser(p)); work, cut, out = map(full, sys.argv[1:]); C = {c["id"]: c for c in json.load(open(work + "/clips.json"))["clips"]}; S = json.load(open(cut))["shots"]; F = 30; t = 0
for s in S: d = (s["out"] - s["in"]) / s.get("speed", 1) + s.get("hold", 0); s["n"] = round((t + d) * F) - round(t * F); t += d
if os.path.exists(out): sys.exit(out + " exists. Use another name.")
with tempfile.TemporaryDirectory() as tmp:
    def one(q):
        i, s = q; c = C[s["clip"]]; k = s.get("speed", 1); h = s.get("hold", 0); first, colour = sdr(c.get("transfer")); vf = colour + {"cw": "transpose=1,", "ccw": "transpose=2,"}.get(c.get("rotate"), "") + f"setpts=(PTS-STARTPTS)/{k},fps={F},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos:out_range=tv:out_color_matrix=bt709{':in_color_matrix=bt709' * unlabelled(c['file'])},crop=1080:1920:(iw-ow)*{s.get('x', .5)}:(ih-oh)/2,setsar=1" + (f",lut3d=file='{full(s['lut'])}'" if s.get("lut") else "") + f",tpad=stop_mode=clone:stop_duration={h + 1},trim=end_frame={s['n']},format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709:chroma_location=left"
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *first, "-ss", f"{s['in']:.3f}", "-t", f"{s['out'] - s['in']:.3f}", "-i", c["file"], "-an", "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "15", f"{tmp}/{i:03d}.mp4"], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f"shot {i + 1}: {r.stderr[-400:]}")
    with ThreadPoolExecutor(3) as e: list(e.map(one, enumerate(S)))
    open(tmp + "/l.txt", "w").write("".join(f"file '{tmp}/{i:03d}.mp4'\n" for i in range(len(S)))); subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", tmp + "/l.txt", "-c", "copy", "-movflags", "+faststart", out], check=True)
got = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).decode().split(",")[0]); print(f"{out}: {len(S)} shots, {got:.2f} s"); sys.exit(abs(got - t) > .1)
