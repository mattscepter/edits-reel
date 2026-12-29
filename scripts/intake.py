#!/usr/bin/env python3
"""Take in ALL the footage: probe, find missing files, make small copies, picture sheets and audio for transcription.
Usage: intake.py <raw_dir> <work_dir> [--rotate ID=cw|ccw ...]
Put work_dir under ~/Movies, the only place Edits can import from.
Writes: clips.json, intake.md, proxy/, sheets/, audio/ (one wav per clip), listen/ (joined wavs, only for transcribing in Edits)."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from PIL import Image, ImageDraw, ImageFont
EXT = (".mp4", ".mov", ".m4v", ".mts", ".mxf", ".mkv")
a = sys.argv[1:]; rot = {}
if "--rotate" in a:
    i = a.index("--rotate"); rot = dict(x.split("=") for x in a[i + 1:]); a = a[:i]
raw, work = (os.path.abspath(os.path.expanduser(x)) for x in a[:2])
for d in ("proxy", "sheets", "audio", "listen", "frames"): os.makedirs(f"{work}/{d}", exist_ok=True)
def run(*c): return subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL)
def ok(*c):
    r = run(*c)
    if r.returncode: raise SystemExit("failed: " + " ".join(c)[:300] + "\n" + r.stderr[-600:])
    return r
files = sorted(os.path.join(r, f) for r, _, fs in os.walk(raw) for f in fs if f.lower().endswith(EXT) and not f.startswith("._"))
if not files: raise SystemExit("no video files in " + raw)
stems = [os.path.splitext(os.path.basename(f))[0] for f in files]
if len(set(stems)) != len(stems): raise SystemExit("two files share a name; rename one first")
nums = [re.search(r"(\d+)$", s) for s in stems]
short = [m.group(1) if m else s for m, s in zip(nums, stems)]
ids = short if len(set(short)) == len(short) else stems

def probe(x):
    i, f = x; j = json.loads(ok("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); au = [s for s in j["streams"] if s["codec_type"] == "audio"]
    r = int(next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0)); w, h = v["width"], v["height"]
    if r % 180: w, h = h, w
    n, d = map(int, v["avg_frame_rate"].split("/")); fps = n / d
    tc = next((s["tags"]["timecode"] for s in j["streams"] if "timecode" in s.get("tags", {})), j["format"].get("tags", {}).get("timecode"))
    return dict(id=i, file=f, width=w, height=h, fps=round(fps, 3), duration=float(j["format"]["duration"]), frames=int(v.get("nb_frames", 0)), audioTracks=len(au), timecode=tc,
                created=j["format"].get("tags", {}).get("creation_time"), transfer=v.get("color_transfer"), landscape=w > h, rotate=rot.get(i))
with ThreadPoolExecutor(8) as e: C = list(e.map(probe, zip(ids, files)))

# ---- missing footage: gaps in file numbers, and gaps in timecode when the camera only counts while recording
def tcf(c):
    if not c["timecode"]: return None
    h, m, s, f = map(int, re.split("[:;.]", c["timecode"])); return (h * 3600 + m * 60 + s) * round(c["fps"]) + f
gaps = []; tg = []
for p, c in zip(C, C[1:]):
    t0, t1 = tcf(p), tcf(c); tg.append(None if None in (t0, t1) or not p["frames"] else (t1 - t0 - p["frames"]) / round(c["fps"]))
known = [g for g in tg if g is not None]; recrun = bool(known) and sum(abs(g) < .1 for g in known) >= .6 * len(tg)
for k, (p, c) in enumerate(zip(C, C[1:])):
    m = int(c["id"]) - int(p["id"]) - 1 if p["id"].isdigit() and c["id"].isdigit() else 0
    s = tg[k] if recrun and tg[k] is not None and abs(tg[k]) >= .1 else None
    if m > 0 or s: gaps.append(dict(after=p["id"], before=c["id"], files=max(m, 0), seconds=s))

# ---- small copies, sound level, frames
def work_on(c):
    i = c["id"]; px = f"{work}/proxy/{i}.mp4"; c["proxy"] = px; mark = px + "." + (c["rotate"] or "none")
    if not (os.path.exists(px) and os.path.exists(mark)):
        for f in os.listdir(work + "/proxy"):
            if f.startswith(i + ".mp4."): os.remove(f"{work}/proxy/{f}")
        vf = {"cw": "transpose=1,", "ccw": "transpose=2,"}.get(c["rotate"], "") + "scale='if(gt(iw,ih),960,540)':-2,fps=25,format=yuv420p"
        ok("ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "3", "-i", c["file"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-f", "mp4", px + ".part")
        os.rename(px + ".part", px); open(mark, "w").close()
    d = c["duration"]; c["meanDb"] = c["peakDb"] = None
    if c["audioTracks"]:
        # every audio track is mixed in, so a voice on a second mic is not lost
        n = c["audioTracks"]; mix = "".join(f"[0:a:{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0,"
        v = run("ffmpeg", "-nostdin", "-hide_banner", "-i", c["file"], "-filter_complex", mix + "volumedetect[o]", "-map", "[o]", "-f", "null", "-").stderr
        c["meanDb"], c["peakDb"] = (float(re.search(k + r"_volume: (-?[\d.]+|-inf)", v).group(1)) for k in ("mean", "max"))
        ok("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", c["file"], "-filter_complex", mix + "highpass=f=100,dynaudnorm=f=250:g=15:m=60:p=0.8,aresample=48000,aformat=channel_layouts=mono[o]", "-map", "[o]", f"{work}/audio/{i}.wav")
    for k in range(8):
        ok("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "%.2f" % (d * (k + .4) / 8), "-i", px, "-frames:v", "1", "-vf", "scale=135:240:force_original_aspect_ratio=decrease,pad=135:240:(ow-iw)/2:(oh-ih)/2", f"{work}/frames/{i}_{k}.png")
with ThreadPoolExecutor(5) as e: list(e.map(work_on, C))

F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22); W = 8 * 135 + 20
for s in range(0, len(C), 12):
    im = Image.new("RGB", (2 * W, 6 * 268), "white"); dr = ImageDraw.Draw(im)
    for k, c in enumerate(C[s:s + 12]):
        x, y = k % 2 * W, k // 2 * 268; dr.text((x + 4, y + 2), f"{c['id']}  {c['duration']:.1f}s" + ("  LANDSCAPE" if c["landscape"] and not c["rotate"] else ""), fill="black", font=F)
        for q in range(8): im.paste(Image.open(f"{work}/frames/{c['id']}_{q}.png"), (x + q * 135, y + 27))
    im.save(f"{work}/sheets/sheet_{s // 12 + 1:02d}.jpg", quality=88)

# ---- joined audio: loud and quiet clips apart, short groups, because long quiet files come back blank or garbled
G = []; heard = [c for c in C if c["audioTracks"]]
for kind, cs in (("loud", [c for c in heard if c["meanDb"] >= -45]), ("quiet", [c for c in heard if c["meanDb"] < -45])):
    cur, t = [], 0
    for c in cs + [None]:
        if c is None or (cur and t + c["duration"] > 90):
            if cur: G.append(dict(name=f"{kind}_{sum(g['name'].startswith(kind) for g in G) + 1:02d}", clips=cur))
            cur, t = [], 0
        if c: cur.append([c["id"], round(t, 3), round(c["duration"], 3)]); t += c["duration"] + 1.5
def join(g):
    inp = []; f = ""
    for k, (i, t, d) in enumerate(g["clips"]): inp += ["-i", f"{work}/audio/{i}.wav"]; f += f"[{k}]apad,atrim=0:{d + 1.5:.3f}[a{k}];"
    g["file"] = f"{work}/listen/{g['name']}.wav"
    ok("ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", f + "".join(f"[a{k}]" for k in range(len(g["clips"]))) + f"concat=n={len(g['clips'])}:v=0:a=1[o]", "-map", "[o]", g["file"])
with ThreadPoolExecutor(4) as e: list(e.map(join, G))
json.dump(dict(raw=raw, recordRun=recrun, gaps=gaps, clips=C, groups=G), open(work + "/clips.json", "w"), indent=1)

L = [f"# Intake: {len(C)} clips, {sum(c['duration'] for c in C) / 60:.1f} min", ""]
L += ["## Missing footage"] + ([f"- After {g['after']}, before {g['before']}: {g['files']} file number(s)" + (f", {g['seconds']:.1f} s recorded" if g["seconds"] else "") for g in gaps] or ["- None found"])
if not recrun: L.append("- Timecode did not run clip to clip, so only file numbers were checked.")
ls = [c["id"] for c in C if c["landscape"] and not c["rotate"]]; mt = [c["id"] for c in C if c["audioTracks"] > 1]; no = [c["id"] for c in C if not c["audioTracks"]]
L += ["", "## Check by eye", f"- Landscape, maybe just a missing rotation flag: {', '.join(ls) or 'none'}", f"- More than one audio track: {', '.join(mt) or 'none'}", f"- No audio track: {', '.join(no) or 'none'}", f"- Frame rates: {sorted({c['fps'] for c in C})}. Colour: {sorted({str(c['transfer']) for c in C})}"]
L += ["", f"## Next: transcribe all {len(heard)} clips with sound", "Run whisper_transcribe.py on this folder, then transcripts.py."]
open(work + "/intake.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
