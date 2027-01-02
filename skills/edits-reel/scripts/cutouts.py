#!/usr/bin/env python3
"""Prepare shots for the scene engine: full frames, and people or objects cut out of them. Runs on this Mac, free, macOS 14 or later.
Usage: cutouts.py <clips.json> <layers dir>
clips.json: {"clips":[{"id":"4096","file":"~/Movies/.../4096.MP4","from":0.6,"to":3.8,"lut":"x.cube","cut":"object","paper":true,
                       "rotate":"ccw", "erase":[[0,890],[620,1325],[0,1920]]}]}
  cut    object (a person and what they hold, or a thing) | person | leave out for footage used whole
  paper  also make the version with a cream paper rim
  erase  a polygon in 1080x1920 pixels to remove from the cut-out, such as a stray hand
Makes <layers dir>/<id>/{full,cut,paper}/NNNN.* and media.json. It marks where a cut-out breaks (half a person vanishes);
scenes.mjs refuses to use those moments. Look at the sheet it makes before building anything on it. Finished clips are skipped.
HDR clips come out in normal colour."""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hdr import converts, sdr, transfer
full = lambda p: os.path.abspath(os.path.expanduser(p)); FPS = 50; W, H = 1080, 1920
def run(*c): r = subprocess.run(c, capture_output=True, text=True); return r.stdout.strip() if r.returncode == 0 else sys.exit(f"{c[0]} failed: {r.stderr[-600:]}")
def paint(j):
    d, mask, name, erase, paper = j; im = Image.open(f"{d}/full/{name}.jpg").convert("RGB"); m = Image.open(f"{mask}/{name}.png").convert("L").resize(im.size)
    m = m.point(lambda v: max(0, min(255, int((v - 40) * 1.35))))
    if erase: k = Image.new("L", im.size, 255); ImageDraw.Draw(k).polygon([tuple(p) for p in erase], fill=0); m = ImageChops.multiply(m, k.filter(ImageFilter.GaussianBlur(1.5)))
    im.putalpha(m); im.save(f"{d}/cut/{name}.webp", quality=88, method=1); small = m.resize((W // 2, H // 2))
    if paper:
        s = small.point(lambda v: 255 if v > 110 else 0).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: max(0, min(255, (v - 90) * 4))).resize(im.size)
        rim = Image.new("RGBA", im.size, (250, 244, 232, 0)); rim.putalpha(s); Image.alpha_composite(rim, im).save(f"{d}/paper/{name}.webp", quality=86, method=1)
    t = small.resize((27, 48)); px = list(t.getdata()); return [sum(px[r * 27:(r + 8) * 27]) / 255 / 216 for r in range(0, 48, 8)]
def breaks(cover):      # one band of the picture jumps away from its neighbours in time
    n = len(cover); bad = []
    for i in range(n):
        near = [cover[j] for j in range(max(0, i - 14), min(n, i + 15)) if abs(i - j) > 2]
        if any(sorted(c[b] for c in near)[len(near) // 2] - cover[i][b] > .3 for b in range(6)): bad.append(i)
    out = []
    for i in bad:
        if out and i - out[-1][1] <= 5: out[-1][1] = i
        else: out.append([i, i])
    return out
if __name__ == "__main__":
    src, dst = full(sys.argv[1]), full(sys.argv[2]); os.makedirs(dst, exist_ok=True); clips = json.load(open(src))["clips"]; mj = dst + "/media.json"; media = json.load(open(mj)) if os.path.exists(mj) else {}
    light = {c["id"]: transfer(full(c["file"])) for c in clips}; sig = lambda c: hashlib.md5((json.dumps(c, sort_keys=True) + ("sdr" if converts(light[c["id"]]) else "")).encode()).hexdigest()[:8]; todo = [c for c in clips if media.get(c["id"], {}).get("sig") != sig(c)]
    if not os.path.exists(dst + "/paper.png"):
        a = Image.effect_noise((W, H), 38).filter(ImageFilter.GaussianBlur(.7)); b = Image.effect_noise((W // 6, H // 6), 60).resize((W, H), Image.BICUBIC); Image.blend(a, b, .35).point(lambda v: max(0, min(255, int(236 + (v - 128) * .55)))).save(dst + "/paper.png")
    with tempfile.TemporaryDirectory() as tmp:
        tool = tmp + "/cutout"
        if any(c.get("cut") for c in todo): run("swiftc", "-O", "-suppress-warnings", os.path.dirname(os.path.abspath(__file__)) + "/cutout.swift", "-o", tool)
        def grab(c):
            d = f"{dst}/{c['id']}"; shutil.rmtree(d, ignore_errors=True); [os.makedirs(f"{d}/{k}") for k in ["full"] + ["cut"] * bool(c.get("cut")) + ["paper"] * bool(c.get("cut") and c.get("paper"))]
            first, colour = sdr(light[c["id"]]); vf = colour + {"ccw": "transpose=2,", "cw": "transpose=1,"}.get(c.get("rotate"), "") + f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}" + (f",lut3d=file='{full(c['lut'])}'" if c.get("lut") else "") + ",format=yuv420p"
            v = f"{tmp}/{c['id']}.mp4"; run("ffmpeg", "-nostdin", "-v", "error", "-y", *first, "-ss", str(c["from"]), "-t", str(c["to"] - c["from"]), "-i", full(c["file"]), "-an", "-vf", vf, "-c:v", "h264_videotoolbox", "-b:v", "60M", v)
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", v, "-q:v", "2", "-start_number", "0", d + "/full/%04d.jpg"); return v
        with ThreadPoolExecutor(3) as e: vids = dict(zip([c["id"] for c in todo], e.map(grab, todo)))
        def mask(c): m = f"{tmp}/m_{c['id']}"; os.makedirs(m); run(tool, c["cut"], vids[c["id"]], m)
        with ThreadPoolExecutor(3) as e: list(e.map(mask, [c for c in todo if c.get("cut")]))
        with ProcessPoolExecutor(max(2, (os.cpu_count() or 4) - 2)) as e:
            for c in todo:
                d = f"{dst}/{c['id']}"; n = len(os.listdir(d + "/full")); br = []
                if c.get("cut"):
                    names = [f"{i:04d}" for i in range(n) if os.path.exists(f"{tmp}/m_{c['id']}/{i:04d}.png")]; n = len(names)
                    br = [[round(c["from"] + a / FPS, 2), round(c["from"] + (b + 1) / FPS, 2)] for a, b in breaks(list(e.map(paint, [(d, f"{tmp}/m_{c['id']}", x, c.get("erase"), c.get("paper")) for x in names], chunksize=8)))]
                media[c["id"]] = dict(offset=c["from"], fps=FPS, frames=n, kinds=sorted(os.listdir(d)), breaks=br, sig=sig(c)); json.dump(media, open(mj, "w"), indent=1)
                print(c["id"], n, "frames", "/".join(media[c["id"]]["kinds"]), ("  CUT-OUT BREAKS at " + ", ".join(f"{a}-{b} s" for a, b in br)) if br else "", flush=True)
    cut = [c["id"] for c in clips if c.get("cut")]
    if cut:
        S = Image.new("RGB", (8 * 184, len(cut) * 324), (32, 160, 72))
        for r, i in enumerate(cut):
            for k in range(8):
                f = Image.open(f"{dst}/{i}/{'paper' if 'paper' in media[i]['kinds'] else 'cut'}/{round(k * (media[i]['frames'] - 1) / 7):04d}.webp").resize((180, 320)); S.paste(f, (k * 184, r * 324), f)
        S.save(dst + "/cutouts.jpg", quality=88); print("look at", dst + "/cutouts.jpg")
