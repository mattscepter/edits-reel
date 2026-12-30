#!/usr/bin/env python3
"""Take in ALL the footage: probe, find missing files, make small copies, picture sheets and audio for transcription.
Usage: intake.py <raw_dir> <work_dir> [--rotate ID=cw|ccw ...]
Put work_dir under ~/Movies, the only place Edits can import from.
Audio files (a voiceover, a song) are taken in too and transcribed like clips. Lines recorded or generated later go in <work_dir>/voice/: run this again and they join the rest.
HDR clips are turned into normal colour in the small copies (hdr.py).
Writes: clips.json, intake.md, proxy/, sheets/, audio/ (one wav per clip), listen/ (joined wavs, only for transcribing in Edits),
and shotlog.md: one line per clip for you to fill in after looking. coverage.py fails while any line is empty.
Sheets show moments by time, closer together where the picture changes or something loud happens, each marked with its second.""" 
import array, json, math, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hdr import HDR, converts, sdr
AUDIO = (".wav", ".m4a", ".mp3", ".aac", ".aif", ".aiff", ".ogg", ".opus", ".flac"); EXT = (".mp4", ".mov", ".m4v", ".mts", ".mxf", ".mkv") + AUDIO
a = sys.argv[1:]; rot = {}
if "--rotate" in a:
    i = a.index("--rotate"); rot = dict(x.split("=") for x in a[i + 1:]); a = a[:i]
raw, work = (os.path.abspath(os.path.expanduser(x)) for x in a[:2])
for d in ("proxy", "sheets", "audio", "listen", "frames"): os.makedirs(f"{work}/{d}", exist_ok=True)
def run(*c): return subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL)
CHIP = ["-hwaccel", "videotoolbox"] if sys.platform == "darwin" else []      # let the Mac's video chip read the 4K
def ok(*c):
    r = run(*c)
    if r.returncode: raise SystemExit("failed: " + " ".join(c)[:300] + "\n" + r.stderr[-600:])
    return r
files = sorted(os.path.join(r, f) for top in (raw, work + "/voice") for r, _, fs in os.walk(top) for f in fs if f.lower().endswith(EXT) and not f.startswith("._"))
if not files: raise SystemExit("no video or audio files in " + raw)
stems = [os.path.splitext(os.path.basename(f))[0] for f in files]
if len(set(stems)) != len(stems): raise SystemExit("two files share a name; rename one first")
sound = [f.lower().endswith(AUDIO) for f in files]; stems = [re.sub(r"[^\w-]+", "_", s) if a else s for s, a in zip(stems, sound)]
nums = [None if a else re.search(r"(\d+)$", s) for s, a in zip(stems, sound)]
short = [m.group(1) if m else s for m, s in zip(nums, stems)]
ids = short if len(set(short)) == len(short) else stems

def probe(x):
    i, f = x; j = json.loads(ok("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f).stdout)
    if f.lower().endswith(AUDIO): return dict(id=i, file=f, audioOnly=True, width=0, height=0, fps=0, duration=float(j["format"]["duration"]), frames=0, audioTracks=1, timecode=None, created=None, transfer=None, landscape=False, rotate=None)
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
V = [c for c in C if not c.get("audioOnly")]
for p, c in zip(V, V[1:]):
    t0, t1 = tcf(p), tcf(c); tg.append(None if None in (t0, t1) or not p["frames"] else (t1 - t0 - p["frames"]) / round(c["fps"]))
known = [g for g in tg if g is not None]; recrun = bool(known) and sum(abs(g) < .1 for g in known) >= .6 * len(tg)
for k, (p, c) in enumerate(zip(V, V[1:])):
    m = int(c["id"]) - int(p["id"]) - 1 if p["id"].isdigit() and c["id"].isdigit() else 0
    s = tg[k] if recrun and tg[k] is not None and abs(tg[k]) >= .1 else None
    if m > 0 or s: gaps.append(dict(after=p["id"], before=c["id"], files=max(m, 0), seconds=s))

# ---- small copies, sound level, frames
def work_on(c):
    i = c["id"]; px = f"{work}/proxy/{i}.mp4"; c["proxy"] = px; st = os.stat(c["file"]); mark = f"{px}.{c['rotate'] or 'none'}-{st.st_size}-{int(st.st_mtime)}{'-sdr' if converts(c['transfer']) else ''}"      # a replaced original gets a new small copy
    if c.get("audioOnly"): c.pop("proxy")
    elif not (os.path.exists(px) and os.path.exists(mark)):
        for f in os.listdir(work + "/proxy"):
            if f.startswith(i + ".mp4."): os.remove(f"{work}/proxy/{f}")
        first, colour = sdr(c["transfer"]); vf = colour + {"cw": "transpose=1,", "ccw": "transpose=2,"}.get(c["rotate"], "") + "scale='if(gt(iw,ih),960,540)':-2,fps=25,format=yuv420p"
        make = lambda how: ["ffmpeg", "-nostdin", "-v", "error", "-y", *first, *how, "-threads", "3", "-i", c["file"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-f", "mp4", px + ".part"]
        # the chip refuses some pictures in some files and leaves them out without failing, so one complaint means doing that clip the slow way
        fast = CHIP and run(*make(CHIP + ["-xerror"])); got = run("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", px + ".part").stdout.strip(" ,\n") if fast and not fast.returncode and not fast.stderr.strip() else ""
        if not got.isdigit() or c["frames"] and c["fps"] and abs(int(got) - c["frames"] / c["fps"] * 25) > 2: ok(*make([]))
        os.rename(px + ".part", px); open(mark, "w").close()
    d = c["duration"]; c["meanDb"] = c["peakDb"] = None; note = f"{work}/frames/{i}.json"; sig = [c["rotate"], st.st_size, int(st.st_mtime), 2] + ["sdr"] * converts(c["transfer"])
    if os.path.exists(note):      # looked at before, and nothing changed
        N = json.load(open(note))
        if N["sig"] == sig and all(os.path.exists(q[2]) for q in N["looks"]) and (not c["audioTracks"] or os.path.exists(f"{work}/audio/{i}.wav")): c.update(meanDb=N["meanDb"], peakDb=N["peakDb"], looks=N["looks"]); return
    if c["audioTracks"]:
        # every audio track is mixed in, so a voice on a second mic is not lost
        n = c["audioTracks"]; mix = "".join(f"[0:a:{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0,"
        v = run("ffmpeg", "-nostdin", "-hide_banner", "-vn", "-i", c["file"], "-filter_complex", mix + "volumedetect[o]", "-map", "[o]", "-f", "null", "-").stderr
        c["meanDb"], c["peakDb"] = (float(re.search(k + r"_volume: (-?[\d.]+|-inf)", v).group(1)) for k in ("mean", "max"))
        ok("ffmpeg", "-nostdin", "-v", "error", "-y", "-vn", "-i", c["file"], "-filter_complex", mix + "highpass=f=100,dynaudnorm=f=250:g=15:m=60:p=0.8,aresample=48000,aformat=channel_layouts=mono[o]", "-map", "[o]", f"{work}/audio/{i}.wav")
    for f in os.listdir(work + "/frames"):
        if f.startswith(i + "_"): os.remove(f"{work}/frames/{f}")
    keep = lambda: json.dump(dict(sig=sig, meanDb=c["meanDb"], peakDb=c["peakDb"], looks=c.get("looks", [])), open(note, "w"))
    if c.get("audioOnly"): keep(); return
    step = next(s for most, s in ((6, 1), (20, 1.5), (60, 2.5), (180, 4), (1e9, 8)) if d <= most); at = {round(step * (k + .5), 2): "" for k in range(min(90, max(1, int(d / step))))}
    raw4 = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", px, "-an", "-vf", "fps=4,scale=16:28,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; n = 448
    diff = [sum(abs(x - y) for x, y in zip(raw4[k:k + n], raw4[k + n:k + 2 * n])) / n for k in range(0, len(raw4) - 2 * n + 1, n)]
    def add(peaks, why, most):      # the strongest moments that aren't already on the sheet
        for v, t in sorted(peaks, reverse=True):
            if most and all(abs(t - q) > .45 for q in at) and t < d - .1: at[round(t, 2)] = why; most -= 1
    mid = sorted(diff)[len(diff) // 2] if diff else 0; add([(v, (k + 1.6) / 4) for k, v in enumerate(diff) if v > max(6, 2 * mid)], "moves", max(2, len(at) // 3))
    if c["audioTracks"] and d > 8:
        x = array.array("h", subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", c["file"], "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "4000", "-f", "s16le", "-"], capture_output=True).stdout); e = [math.sqrt(sum(s * s for s in x[k:k + 1000]) / 1000) + 1 for k in range(0, len(x) - 1000, 1000)]
        if e: m = sorted(e)[len(e) // 2]; add([(v, k / 4 + .1) for k, v in enumerate(e) if v > 4 * m], "loud", max(1, int(d / 20)))
    c["looks"] = []
    for t, why in sorted(at.items()):
        p = f"{work}/frames/{i}_{t:07.2f}.jpg"; run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", px, "-frames:v", "1", "-q:v", "3", "-vf", "scale=170:302:force_original_aspect_ratio=decrease,pad=170:302:(ow-iw)/2:(oh-ih)/2", p)
        if os.path.exists(p): c["looks"].append([t, why, p])
    keep()
with ThreadPoolExecutor(5) as e: list(e.map(work_on, C))

F, G_ = (ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", z) for z in (19, 15)); cells = [(c, k, *q) for c in C for k, q in enumerate(c.get("looks", []))]; COLS, ROWS = 12, 5
for f in os.listdir(work + "/sheets"): os.remove(f"{work}/sheets/{f}")
for s in range(0, len(cells), COLS * ROWS):
    part = cells[s:s + COLS * ROWS]; im = Image.new("RGB", (COLS * 174, -(-len(part) // COLS) * 330), "white"); dr = ImageDraw.Draw(im)
    for n, (c, k, t, why, p) in enumerate(part):
        x, y = n % COLS * 174, n // COLS * 330; im.paste(Image.open(p), (x + 2, y + 26))
        if k == 0: dr.rectangle((x + 2, y + 2, x + 172, y + 25), fill="#1f6f5f"); dr.text((x + 6, y + 4), f"{c['id'][-11:]}  {c['duration']:.0f}s" + ("  SIDEWAYS?" if c["landscape"] and not c["rotate"] else ""), fill="white", font=F)
        dr.rectangle((x + 2, y + 26, x + 48 + 8 * len(why), y + 43), fill="black"); dr.text((x + 5, y + 27), f"{t:.1f} {why}", fill="white" if not why else "#ffd27a", font=G_)
    im.save(f"{work}/sheets/sheet_{s // (COLS * ROWS) + 1:02d}.jpg", quality=86)
for c in C: c["looks"] = [q[:2] for q in c.get("looks", [])]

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
L += ["", "## Check by eye", f"- Landscape, maybe just a missing rotation flag: {', '.join(ls) or 'none'}", f"- More than one audio track: {', '.join(mt) or 'none'}", f"- No audio track: {', '.join(no) or 'none'}", f"- Nearly silent, so no use for real sound: {', '.join(c['id'] for c in C if c['meanDb'] is not None and c['meanDb'] < -55) or 'none'}", f"- Frame rates: {sorted({c['fps'] for c in V})}. Colour: {sorted({str(c['transfer']) for c in V})}"]
hd = [c for c in V if c["transfer"] in HDR]
if hd: L.append(f"- HDR colour: {len(hd)} clips. " + ("The small copies are in normal colour, and picture.py and cutouts.py convert too." if converts(hd[0]["transfer"]) else "NOT converted, because this ffmpeg has no scale_vt: colours here look flat and greenish. Don't judge or correct colour from these copies."))
L += ["", f"## Next: transcribe all {len(heard)} clips with sound", "Run whisper_transcribe.py on this folder, then transcripts.py."]
old = dict(re.findall(r"^- \*\*(.+?)\*\* \([^)]*\): ?(.*)$", open(work + "/shotlog.md").read(), re.M)) if os.path.exists(work + "/shotlog.md") else {}
open(work + "/shotlog.md", "w").write("# Shot log\n\nFill in every line from the sheets: what happens, the best moment (second), what could be done with it, anything written in the picture. An accident or a look can be the best moment.\n\n" + "\n".join(f"- **{c['id']}** ({c['duration']:.1f} s{', sound only' if c.get('audioOnly') else ''}): {old.get(c['id'], '')}" for c in C) + "\n")
L += [f"Look at every sheet ({len(cells)} moments on {-(-len(cells) // (COLS * ROWS))} sheets) and fill in shotlog.md."] + ([f"Sound files: {', '.join(c['id'] for c in C if c.get('audioOnly'))}"] if any(c.get("audioOnly") for c in C) else [])
open(work + "/intake.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
