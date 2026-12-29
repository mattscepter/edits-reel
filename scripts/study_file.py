#!/usr/bin/env python3
"""Study a reference video the user has shared as a file. Nothing is uploaded.
Usage: study_file.py <video> [<video> ...] [--lang hi] [--out <folder>]
For each: <name>-study.jpg (3 pictures a second), the cuts and pace, how much is speech, and what is said (Whisper, if installed)."""
import argparse, os, re, subprocess, tempfile
P = argparse.ArgumentParser(); P.add_argument("videos", nargs="+"); P.add_argument("--lang", default="auto"); P.add_argument("--out"); A = P.parse_args(); model = os.path.expanduser("~/.cache/whisper-cpp/ggml-large-v3-turbo.bin")
def ff(*a): return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", *a], capture_output=True, text=True, errors="replace").stderr
for f in map(lambda p: os.path.abspath(os.path.expanduser(p)), A.videos):
    T = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode().split(",")[0]); out = os.path.expanduser(A.out or os.path.dirname(f)); os.makedirs(out, exist_ok=True); name = os.path.splitext(os.path.basename(f))[0]; n = max(1, round(T * 3)); sheet = f"{out}/{name}-study.jpg"
    ff("-i", f, "-an", "-vf", f"fps=3,scale=180:-2,tile={min(12, n)}x{-(-n // 12)}:padding=4", "-frames:v", "1", "-update", "1", sheet)
    cuts = [float(t) for t in re.findall(r"pts_time:([\d.]+)", ff("-i", f, "-an", "-vf", "scale=270:-2,select='gt(scene,0.28)',showinfo", "-f", "null", "-"))]; cuts = [c for i, c in enumerate(cuts) if c > .15 and (not i or c - cuts[i - 1] > .15)]
    e = [0] + cuts + [T]; shots = [b - a for a, b in zip(e, e[1:])]; print(f"\n== {name}\n{T:.1f} s, about {len(shots)} shots, average {T / len(shots):.1f} s, longest {max(shots):.1f} s, {sum(c <= 3 for c in cuts)} cuts in the first 3 s\nlook at {sheet}\ncuts: " + " ".join(f"{c:.1f}" for c in cuts))
    if os.path.exists(model):
        with tempfile.TemporaryDirectory() as t:
            ff("-i", f, "-vn", "-ac", "1", "-ar", "16000", t + "/a.wav")
            if os.path.exists(t + "/a.wav"): print("said:", subprocess.run(["whisper-cli", "-m", model, "-l", A.lang, "-mc", "0", "-np", "-f", t + "/a.wav"], capture_output=True, text=True, errors="replace").stdout.strip() or "(no speech)")
            else: print("said: (no sound)")
