#!/usr/bin/env python3
"""Make one effects track from a list of cues, using earshot (local, free).
Usage: sfx.py <sfx.json> <out.wav>
sfx.json: {"duration": 39.97, "sounds": {"pop": {"make":"a soft bubbly UI pop","peakAt":0.01,"max":0.3,"db":-19}},
           "cues": [{"sound":"pop","at":0.05,"why":"hook text"}]}
"at" is where the sound's peak lands on the locked cut. To redo a sound, change its words or delete its wav in sfx/."""
import hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
src, out = (os.path.abspath(os.path.expanduser(a)) for a in sys.argv[1:3]); D = json.load(open(src)); H = os.path.dirname(src) + "/sfx"; os.makedirs(H, exist_ok=True)
def ff(*a): subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)
def peak(p): return float(re.search(r"max_volume: (-?[\d.]+)", subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", p, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr).group(1))
def make(r):
    s = D["sounds"][r]; dst = f"{H}/{r}_{hashlib.md5(json.dumps(s, sort_keys=True).encode()).hexdigest()[:6]}.wav"; s["file"] = dst
    if os.path.exists(dst): return
    o = subprocess.run(["earshot", "make", s["make"], "-o", f"{H}/_{r}.wav"], capture_output=True, text=True, cwd=H)
    m = re.search(r"^(\S+\.wav): (\S+) \(([\d.]+) s, peak at ([\d.]+) s", o.stdout, re.M)
    if not m: raise SystemExit("earshot: " + o.stdout + o.stderr)
    d = s["peakAt"] - float(m.group(4)); pre = f"adelay={int(d * 1000)}|{int(d * 1000)}," if d > 0 else f"atrim=start={-d:.3f},asetpts=PTS-STARTPTS,"
    ff("-i", os.path.join(H, m.group(1)), "-af", f"aformat=channel_layouts=stereo,aresample=48000,{pre}atrim=end={s['max']},afade=t=out:st={s['max'] - .06:.2f}:d=0.06", dst + ".t.wav")
    ff("-i", dst + ".t.wav", "-af", f"volume={s['db'] - peak(dst + '.t.wav'):.2f}dB", dst); os.remove(dst + ".t.wav")
bad = [c for c in D["cues"] if c["sound"] not in D["sounds"] or not 0 <= c["at"] < D["duration"]]
if bad: sys.exit(f"bad cues: {bad}")
with ThreadPoolExecutor(4) as e: list(e.map(make, D["sounds"]))
a = ["-f", "lavfi", "-t", str(D["duration"]), "-i", "anullsrc=r=48000:cl=stereo"]; f = []
for n, c in enumerate(D["cues"], 1):
    s = D["sounds"][c["sound"]]; a += ["-i", s["file"]]; ms = max(0, round((c["at"] - s["peakAt"]) * 1000)); f.append(f"[{n}]adelay={ms}|{ms}[a{n}]")
k = len(D["cues"]); ff(*a, "-filter_complex", ";".join(f) + ";[0]" + "".join(f"[a{n}]" for n in range(1, k + 1)) + f"amix=inputs={k + 1}:normalize=0:duration=first[m]", "-map", "[m]", out)
print(k, "cues, peak", peak(out), "dB ->", out)
