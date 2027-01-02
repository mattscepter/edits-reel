#!/usr/bin/env python3
"""Loudness pass on an Edits export, then check the finished file. Never overwrites.
Usage: finish.py <export.mp4> <draft_vN.mp4> <expected_seconds>"""
import json, os, re, subprocess, sys
src, dst, want = sys.argv[1], sys.argv[2], float(sys.argv[3])
if os.path.exists(dst): sys.exit(dst + " exists. Use the next draft number.")
def loud(p, extra=""):
    t = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", p, "-vn", "-af", extra + "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
    return float(re.search(r"I:\s+(-?[\d.]+)", t).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+)", t).group(1))
comp = "acompressor=threshold=-20dB:ratio=2:attack=8:release=160,"; base = -14 - loud(src, comp)[0]; tmp = dst + ".part.mp4"
for ceil in (0.82, 0.74, 0.66, 0.58):      # AAC adds peaks back, so lower the ceiling until the finished file is safe
    lim = f",alimiter=limit={ceil}:level=disabled:attack=3:release=60"; gain = base
    for _ in range(3): gain += -14 - loud(src, f"{comp}volume={gain:.2f}dB{lim},")[0]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-c:v", "copy", "-af", f"{comp}volume={gain:.2f}dB{lim}", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", tmp], check=True)
    if loud(tmp)[1] <= -1: break
os.rename(tmp, dst)
j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", dst])); v = next(s for s in j["streams"] if s["codec_type"] == "video"); d = float(j["format"]["duration"]); i, pk = loud(dst)
R = [("size", f"{v['width']}x{v['height']}", (v["width"], v["height"]) == (1080, 1920)), ("length", f"{d:.2f} s", abs(d - want) < .1), ("loudness", f"{i} LUFS", abs(i + 14) <= 1), ("peak", f"{pk} dBTP", pk <= -1)]
for n, x, good in R: print("ok  " if good else "FAIL", n, x)
sys.exit(not all(r[2] for r in R))
