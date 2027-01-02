#!/usr/bin/env python3
"""Follow a flat surface through a moving shot, so words can be printed on it (the "print" layer). Runs on this Mac.
Usage: track.py <layers dir> <clip> <second> "x,y x,y x,y x,y" <out.json> [--from s] [--to s] [--fix 5.9 "x,y x,y x,y x,y"]...
  second   a moment in the camera file when the whole surface is in view and sharp
  corners  top left, top right, bottom right, bottom left, in 1080x1920 pixels, read off <layers>/<clip>/full/NNNN.jpg
  --fix    the right corners at another moment, as often as needed, for when it drifts. It works inwards from each side
Run cutouts.py on the clip first (without "cut" is fine). Keep the stretch short, and end it before a hand crosses the surface: that is what makes it drift.
Then look at the sheet it makes. The red outline must sit on the surface in every picture."""
import argparse, hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
P = argparse.ArgumentParser(); full = lambda p: os.path.abspath(os.path.expanduser(p))
for n in ("layers", "clip"): P.add_argument(n)
P.add_argument("second", type=float); P.add_argument("corners"); P.add_argument("out", type=full)
P.add_argument("--from", dest="a", type=float); P.add_argument("--to", dest="b", type=float); P.add_argument("--fix", nargs=2, action="append", default=[]); A = P.parse_args(); D = full(A.layers)
m = json.load(open(D + "/media.json")).get(A.clip) or sys.exit(f"{A.clip} is not in {D}/media.json. Run cutouts.py on it first")
at = lambda s: max(0, min(m["frames"] - 1, round((s - m["offset"]) * m["fps"]))); KEY = {at(float(s)): [float(v) for p in c.split() for v in p.split(",")] for s, c in [(A.second, A.corners), *A.fix]}
if any(len(q) != 8 for q in KEY.values()): sys.exit('give four corners as "x,y x,y x,y x,y"')
src = os.path.dirname(os.path.abspath(__file__)) + "/track.swift"; tool = os.path.expanduser("~/.cache/edits-reel/track-") + hashlib.md5(open(src, "rb").read()).hexdigest()[:8]
if not os.path.exists(tool): os.makedirs(os.path.dirname(tool), exist_ok=True); r = subprocess.run(["swiftc", "-O", "-suppress-warnings", src, "-o", tool], capture_output=True, text=True); r.returncode and sys.exit("could not build the tracker: " + r.stderr[-400:])
lo, hi = at(A.a if A.a is not None else -1e9), at(A.b if A.b is not None else 1e9); ks = sorted(KEY); T = {}
def follow(k):
    near = [x for x in ks if x < k][-1:] + [x for x in ks if x > k][:1]; a = max([x for x in near if x < k] or [lo]); b = min([x for x in near if x > k] or [hi])
    r = subprocess.run([tool, f"{D}/{A.clip}/full", str(k), str(min(a, k)), str(max(b, k)), *map(str, KEY[k])], capture_output=True, text=True); r.returncode and sys.exit("tracking failed: " + r.stderr[-300:])
    return {int(p[0]): [float(v) for v in p[1:]] for p in (l.split() for l in r.stdout.splitlines())}
with ThreadPoolExecutor(4) as e: T = dict(zip(ks, e.map(follow, ks)))
Q = {}
for n in range(lo, hi + 1):
    a = max([k for k in ks if k <= n] or [None], key=lambda k: -1 if k is None else k); b = min([k for k in ks if k >= n] or [None], key=lambda k: 1e9 if k is None else k); u, v = T.get(a, {}).get(n), T.get(b, {}).get(n)
    if u and v and a != b: w = (n - a) / (b - a); w = w * w * (3 - 2 * w); Q[n] = [x * (1 - w) + y * w for x, y in zip(u, v)]      # trust whichever known moment is nearer
    elif u or v: Q[n] = u or v
if not Q: sys.exit("nothing followed: check the times")
S = {n: [round(sum(Q[k][i] for k in range(n - 2, n + 3) if k in Q) / sum(k in Q for k in range(n - 2, n + 3)), 1) for i in range(8)] for n in Q}      # take the shake out
json.dump(dict(clip=A.clip, quads=[S.get(n) for n in range(m["frames"])]), open(A.out, "w")); sec = lambda n: m["offset"] + n / m["fps"]
size = lambda v: abs(sum(v[i] * v[(i + 3) % 8] - v[(i + 2) % 8] * v[i + 1] for i in range(0, 8, 2))) / 2
jump = [n for n in sorted(S) if n - 1 in S and (abs(size(S[n]) / max(1, size(S[n - 1])) - 1) > .06 or max(abs(x - y) for x, y in zip(S[n], S[n - 1])) > 45)]
ns = sorted(S); pick = [ns[round(k * (len(ns) - 1) / 9)] for k in range(10)]; sheet = Image.new("RGB", (5 * 304, 2 * 538))
for k, n in enumerate(pick):
    im = Image.open(f"{D}/{A.clip}/full/{n:04d}.jpg").convert("RGB"); d = ImageDraw.Draw(im); v = S[n]; d.line([tuple(v[j:j + 2]) for j in (0, 2, 4, 6, 0)], fill=(255, 0, 0), width=9); im = im.resize((300, 533)); ImageDraw.Draw(im).text((6, 6), f"{sec(n):.2f} s", fill=(255, 0, 0)); sheet.paste(im, (k % 5 * 304, k // 5 * 538))
sheet.save(os.path.splitext(A.out)[0] + ".jpg", quality=88)
if len(S) < hi - lo + 1: print(f"lost the surface: followed only {sec(ns[0]):.2f} to {sec(ns[-1]):.2f} s")
if jump: print(f"JUMPS at {sec(jump[0]):.2f} s: something crossed it, or it left the picture. End before that with --to, start after it with --from, or give the right corners there with --fix")
print(f"{len(S)} pictures. Look at {os.path.splitext(A.out)[0]}.jpg: the outline must stay on the surface")
