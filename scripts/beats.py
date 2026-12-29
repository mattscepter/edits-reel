#!/usr/bin/env python3
"""Find a music track's beat, and how far each cut is from it.
Usage: beats.py <music> [--start 0] [--cuts 1.1,3.8,7.4]
Prints the tempo, how clear the beat is, beat times, and the nearest beat for each cut. Move a cut only if no word is touched."""
import argparse, array, math, os, subprocess
P = argparse.ArgumentParser(); P.add_argument("music"); P.add_argument("--start", type=float, default=0); P.add_argument("--cuts", default=""); A = P.parse_args()
x = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-ss", str(A.start), "-i", os.path.expanduser(A.music), "-t", "60", "-af", "lowpass=f=140", "-ac", "1", "-ar", "4000", "-f", "s16le", "-"], capture_output=True, check=True).stdout)
h = 20; e = [math.sqrt(sum(v * v for v in x[i:i + 2 * h]) / h) for i in range(0, len(x) - 2 * h, h)]; o = [max(0, math.log(e[i + 2] + 60) - math.log(e[i] + 60)) for i in range(len(e) - 2)]; mean = sum(o) / len(o) or 1; best = (0, 0, 0)
for q in range(700, 1400):      # 86 to 171 beats a minute, in steps fine enough not to drift over a reel
    T = q / 10
    for ph in range(0, int(T), 2):
        k = [max(o[int(t)], o[int(t) + 1]) for t in (ph + n * T for n in range(int((len(o) - 2 - ph) / T)))]; s = sum(k) / len(k)
        if s > best[0]: best = (s, T * .005, ph * .005)
s, T, ph = best; clear = s / mean; print(f"{60 / T:.1f} beats a minute, one every {T:.3f} s, first at {ph:.2f} s. Beat is {'clear' if clear > 5 else 'fairly clear' if clear > 3 else 'WEAK: do not force cuts onto it'}")
print("beats:", " ".join(f"{ph + n * T:.2f}" for n in range(int(min(45, len(o) * .005) / T))))
for c in [float(v) for v in A.cuts.split(",") if v]: n = round((c - ph) / T); print(f"cut {c:.2f} -> {ph + n * T:.3f} ({ph + n * T - c:+.2f} s)")
