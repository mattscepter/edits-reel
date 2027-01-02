#!/usr/bin/env python3
"""Build the storyboard: one self-contained page that plays the locked cut scene by scene.
Usage: storyboard.py <work_dir> <cut.json> <storyboard.json> <out.html>
Review of the edited draft, same page, before the final export:
       storyboard.py ... <out.html> --review <draft_v1.mp4> [--graphics graphics.json] [--sfx sfx.json] [--captions captions.json] [--scenes scenes.json] [--title "Name: final review"]
  --scenes takes captions and on-screen words from the scene engine. Use it instead of --graphics and --captions when the reel was made without Edits.
  The page is named after the file: draft_v3.mp4 is "Draft 3". --version "..." gives another name.
  It plays the draft and lists every motion graphic, caption and sound in the scene where it starts.
No cut yet, or no footage or ffmpeg here: same page, played on a clock with a picture or placeholder per scene:
       storyboard.py --plan <storyboard.json> <out.html>
  Scenes then take "secs" (default: from the length of "say") and "image" (a .jpg/.png of the clip) instead of "shots".
cut.json is the locked cut, with its voice layer, speeds and holds (see coverage.py). Add "lut": "<file.cube>" to a shot to show corrected colour.
storyboard.json: {"id","title","scenes":[{"shots":2, "k", "desc", ...}]}
  shots      how many shots of the cut this scene covers, in order (default 1)
  k          footage face label quote chart list broll headline punch number post notes phone screenshot text split
  desc       one plain sentence: what the viewer sees
  why        what this scene does for the viewer. "Looks good" is not a reason. Not shown on the page
  hear       what carries it: voice, natural, music, effect or silence. Not shown on the page
             Leaving out text, sound and transition is a real choice: a held shot with its own sound can be the strongest scene
  say        the spoken line, in the spelling captions will use. Leave out when nobody speaks
  text       words on screen (*word* = accent, \\n = new line, " · " between list items); textLow: true puts them low
  on         the word the text appears on (must be in "say")
  sound      none movement arrival build-up text tick emphasis ambience     transition  none dissolve fade blur zoom_in zoom_out
             zoom_in_out quick_pan slide_left slide_up wipe_left wipe_timeline light_wipe fade_flicker shake. For either, "other:your words" also works
  query      what to look for, when k is broll      question  {"ask","options":[...]}"""
import argparse, base64, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
P = argparse.ArgumentParser(); path = lambda a: os.path.abspath(os.path.expanduser(a))
P.add_argument("files", nargs="+", type=path); P.add_argument("--plan", action="store_true")
for a in ("--review", "--graphics", "--sfx", "--captions", "--scenes"): P.add_argument(a, type=path)
P.add_argument("--title")
P.add_argument("--version"); A = P.parse_args()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import tempo
num = lambda b: float(b.decode().strip().split(",")[0])      # some ffprobe versions end the line with a comma
def stop(m): sys.exit(m + "\nFix this and run it again. Do not write a storyboard page by hand: this script is the only way to make one.")
def load(f, why):
    if not os.path.exists(f): stop(f"{f} is missing. {why}")
    try: return json.load(open(f))
    except ValueError as e: stop(f"{f} is not valid JSON: {e}")
numbered = re.search(r"draft_v(\d+)", os.path.basename(A.review or "")); said = re.fullmatch(r"Draft (\d+)", A.version or "")
if numbered and said and numbered[1] != said[1]: stop(f"the page would say {A.version}, but the file is {os.path.basename(A.review)}. Use the same number, or people talk about the wrong draft.")
A.version = A.version or (f"Draft {numbered[1]}" if numbered else "Draft")
if len(A.files) != (2 if A.plan else 4): stop("needs --plan <storyboard.json> <out.html>, or <work_dir> <cut.json> <storyboard.json> <out.html>")
if A.plan and A.review: stop("--review needs the cut, so it can't be used with --plan")
work, cutf, src, out = [None, None] * A.plan + A.files
D = load(src, "Write the scenes first; the format is at the top of this script.")
if not D.get("scenes") or not D.get("id") or not D.get("title"): stop(f'{src} needs "id", "title" and at least one scene in "scenes"')
NOCUT = "If there is no cut yet, use --plan."
if A.plan:      # one stand-in shot per scene
    C = {}; shots = []
    for x in D["scenes"]: x["shots"] = 1; shots.append({"clip": None, "in": 0, "out": float(x.get("secs") or max(2, len(x.get("say", "").split()) / 2.6 + .4))})
else:
    C = {c["id"]: c for c in load(work + "/clips.json", "Run intake.py on the footage first. " + NOCUT)["clips"]}; shots = load(cutf, NOCUT).get("shots")
    if not shots: stop(f"{cutf} has no shots. {NOCUT}")
    for s in shots:
        if s["clip"] not in C: stop(f"clip {s['clip']} is in the cut but not in {work}/clips.json. Run intake.py on it.")
        if not A.review and not os.path.exists(C[s["clip"]]["proxy"]): stop(f"the small copy of clip {s['clip']} is missing ({C[s['clip']]['proxy']}). Run intake.py again.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): stop("ffmpeg is not installed. See references/setup.md, or use --plan for a page without video.")
heard = json.load(open(work + "/words.json")) if work and os.path.exists(work + "/words.json") else {}
KINDS = "footage face label quote chart list broll headline punch number post notes phone screenshot text split".split(); bad = []
SOUNDS = "none movement arrival build-up text tick emphasis ambience".split()
CUTS = "none dissolve fade blur zoom_in zoom_out zoom_in_out quick_pan slide_left slide_up wipe_left wipe_timeline light_wipe fade_flicker shake".split(); FPS = 30
cutd = {} if A.plan else load(cutf, NOCUT); voice = cutd.get("voice", []); natural = cutd.get("natural", []); layered = bool(voice or natural or any("own" in s for s in shots)); long = lambda s: (s["out"] - s["in"]) / s.get("speed", 1) + s.get("hold", 0); HEAR = "voice natural music effect silence".split()
if voice: spoken = [dict(s=v["at"] + (w["s"] - v["in"]) / v.get("speed", 1)) for v in voice for w in heard.get(v["clip"], []) if v["in"] - .05 <= w["s"] < v["out"]]
t = 0
for s in shots:      # whole frames, so the page and the video agree
    s["f"] = round((t + long(s)) * FPS) - round(t * FPS); s["start"] = round(t * FPS) / FPS; t += long(s)
total = sum(s["f"] for s in shots) / FPS; beats = []; k = i = 0
whole = voice and sum(len(x.get('say', '').split()) for x in D['scenes']) == len(spoken)      # every word matches one heard, so scenes may split a line anywhere
for n, x in enumerate(D["scenes"], 1):
    own = shots[k:k + x.get("shots", 1)]; k += x.get("shots", 1)
    if len(own) != x.get("shots", 1): bad.append(f"scene {n}: runs past the end of the cut"); break
    a, e = own[0]["start"], own[-1]["start"] + own[-1]["f"] / FPS
    if x.get("k") not in KINDS: bad.append(f"scene {n}: unknown k {x.get('k')}")
    if not x.get("desc", "").strip(): bad.append(f"scene {n}: needs desc")
    for key, ok in (("sound", SOUNDS), ("transition", CUTS)):
        if x.get(key, "none") not in ok and not str(x[key]).startswith("other:"): bad.append(f"scene {n}: unknown {key} {x[key]}. Use one of {' '.join(ok)}, or other:your words")
    if not A.review and (len(x.get("why", "").split()) < 3 or x.get("hear") not in HEAR): bad.append(f"scene {n}: needs why (what it does for the viewer) and hear ({' '.join(HEAR)})")
    say = x.get("say", "").split()
    real = [w["s"] for w in spoken if a - .05 <= w["s"] < e - .05] if voice else [s["start"] + (w["s"] - s["in"]) / s.get("speed", 1) for s in own for w in heard.get(s["clip"], []) if s["in"] - .1 <= w["s"] < s["out"]]
    if say and whole: times = [w['s'] for w in spoken[i:i + len(say)]]
    elif say and len(real) == len(say): times = real
    else:      # different spelling or word count: spread the line over the scene
        size = [len(w) + 2 for w in say]; times = [a + .1 + (e - a - .3) * sum(size[:q]) / sum(size) for q in range(len(say))]
        if say and not A.plan: print(f"scene {n}: heard {len(real)} words, line has {len(say)}; caption times are estimated")
    ws = [dict(i=i + q, t=w, s=round(z, 2)) for q, (w, z) in enumerate(zip(say, times))]; i += len(ws); anchor = ws[0]["i"] if ws else None
    if x.get("on"):
        hit = [w["i"] for w in ws if w["t"].strip(".,!?").lower() == x["on"].lower()]
        if hit: anchor = hit[0]
        else: bad.append(f"scene {n}: '{x['on']}' is not in the line")
    beats.append(dict(n=n, s=round(a, 3), e=round(e, 3), k=x.get("k"), desc=x.get("desc", ""), onscreen=x.get("text", ""), textLow=x.get("textLow", False), sound=x.get("sound", "none"), transition=x.get("transition", "none"), query=x.get("query", ""), question=x.get("question"), anchor=anchor, words=ws))
if not bad and k != len(shots): bad.append(f"scenes cover {k} of {len(shots)} shots")
if bad: stop("\n".join(bad))

if A.review:
    dur = lambda f: num(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
    if abs(dur(A.review) - total) > .1: sys.exit(f"the draft is {dur(A.review):.2f} s but cut.json adds up to {total:.2f}. Update cut.json to the cut that was exported.")
    def add(t, layer):
        b = next((b for b in beats if t < b["e"] - .001), beats[-1]); b.setdefault("layers", []).append(dict(at=round(t, 2), **layer))
    if A.graphics:
        for c in json.load(open(A.graphics))["clips"]:
            p = c["props"]; title = c["kind"] == "title"; words = {w["i"]: w["text"] for w in c.get("words", [])}
            if title: txt = "\n".join(r["text"] for r in p["rows"])
            elif p.get("lines"): txt = "\n".join(l.get("text") or " ".join(words.get(q, "") for q in range(l["fromWord"], l["toWord"] + 1)) for l in p["lines"])
            else: txt = "\n".join(" ".join(str(x[k]) for k in ("value", "label", "text") if x.get(k) is not None) for x in p.get("items") or p.get("bars") or [])
            txt = txt.replace("*", ""); y = p.get("y", .5)
            add(c["start"], dict(id=c["id"], type="graphic", name=txt.split("\n")[0], text=txt, card=not title, motion=p.get("motion", "rise"), place="top" if y < .35 else "middle" if y < .62 else "bottom", size="same"))
    if A.captions:
        for n, c in enumerate(json.load(open(A.captions)), 1): add(c["s"], dict(id=f"c{n}", type="caption", name=c["text"], text=c["text"]))
    if A.scenes:
        E = json.load(open(A.scenes)); n = 0
        for c in E.get("captions", []): n += 1; txt = " ".join(w for w, _ in c["words"]); add(c["from"], dict(id=f"c{n}", type="caption", name=txt, text=txt))
        def words_of(ls, name, a):
            for q, l in enumerate(ls, 1):
                b = l.get("from", a); txt = l.get("text") or "\n".join(x["text"] for x in l.get("lines", []))
                if l["type"] in ("word", "count", "strip", "stamp", "letters", "bunting", "note", "print") and txt:
                    if l["type"] == "count": txt = txt.replace("#", str(l.get("b", "")))
                    y = l.get("y", 900); y = y[0][1] if isinstance(y, list) else y; add(b, dict(id=f"{name}.{q}", type="graphic", name=txt.split("\n")[0], text=txt, card=False, motion=l.get("enter", "rise"), place="top" if y < 670 else "middle" if y < 1190 else "bottom", size="same"))
                if l.get("layers"): words_of(l["layers"], f"{name}.{q}", b)
        for q, x in enumerate(E["scenes"], 1): words_of(x["layers"], f"scene{q}", x["from"])
    if A.sfx:
        F = json.load(open(A.sfx)); KNOWN = dict(pop="text", hit="arrival", swish="movement", whoosh="movement", tick="tick", riser="build-up")
        for n, c in enumerate(F["cues"], 1): add(c["at"], dict(id=f"s{n}", type="sound", name=c["why"], sound=KNOWN.get(c["sound"], "other:" + F["sounds"][c["sound"]]["make"])))

clip = None
if A.plan:
    for b, x in zip(beats, D["scenes"]):
        if x.get("image"):
            f = os.path.join(os.path.dirname(src), os.path.expanduser(x["image"]))
            if not os.path.exists(f): stop(f"scene {b['n']}: picture {f} is missing")
            raw = open(f, "rb").read()
            if len(raw) > 1e6: stop(f"scene {b['n']}: picture is over 1 MB. Make it about 540 pixels wide.")
            b["still"] = f"data:image/{'png' if f.lower().endswith('png') else 'jpeg'};base64," + base64.b64encode(raw).decode()
        else:
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 162 288"><rect width="162" height="288" fill="#2a3331"/><text x="81" y="160" fill="#a9b8b4" font-family="sans-serif" font-size="48" text-anchor="middle">{b["n"]}</text></svg>'
            b["still"] = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode(); b["blank"] = True
else:
  with tempfile.TemporaryDirectory() as tmp:
      inp, f = [], []
      for q, s in enumerate(shots):
          c = C[s["clip"]]; d = s["f"] / FPS; k = s.get("speed", 1); hold = s.get("hold", 0); inp += ["-ss", f"{s['in']:.3f}", "-t", f"{(d - hold) * k + (0 if hold else .2):.3f}", "-i", c["proxy"]]
          lut = "lut3d=file='%s'," % os.path.expanduser(s["lut"]) if s.get("lut") else ""
          f.append(f"[{q}:v]{lut}scale=540:960:force_original_aspect_ratio=increase,crop=540:960,setsar=1,setpts=(PTS-STARTPTS)/{k},fps={FPS},tpad=stop_mode=clone:stop_duration={hold + 1},trim=end_frame={s['f']},setpts=PTS-STARTPTS[v{q}]")
          f.append((f"[{q}:a]aresample=48000,aformat=channel_layouts=mono,{tempo(k)},volume={s.get('own', 0) if layered else 1},apad," if c.get("audioTracks", 1) else "anullsrc=r=48000:cl=mono,") + f"atrim=end={d:.5f},asetpts=PTS-STARTPTS[a{q}]")
      f.append("".join(f"[v{q}][a{q}]" for q in range(len(shots))) + f"concat=n={len(shots)}:v=1:a=1[v][m0]")
      for q, v in enumerate(voice):      # the voice layer, over whatever is on screen
        inp += ["-ss", f"{v['in']:.3f}", "-t", f"{v['out'] - v['in']:.3f}", "-i", f"{work}/audio/{v['clip']}.wav"]; f.append(f"[{len(shots) + q}:a]aresample=48000,aformat=channel_layouts=mono,volume=-6dB,{tempo(v.get('speed', 1))},adelay={round(v['at'] * 1000)}:all=1[v_{q}]")
      for q, v in enumerate(natural, len(voice)):
        inp += ["-ss", f"{v['in']:.3f}", "-t", f"{v['out'] - v['in']:.3f}", "-i", C[v["clip"]].get("proxy") or C[v["clip"]]["file"]]; f.append(f"[{len(shots) + q}:a]aresample=48000,aformat=channel_layouts=mono,volume={v.get('level', 1)},adelay={round(v['at'] * 1000)}:all=1[v_{q}]")
      loud = max([C[s["clip"]].get("peakDb") or -60 for s in shots + natural if s.get("own") or "at" in s] or [-60]); lift = 3 if voice else 9 if not layered else round(max(0, min(24, -4 - loud)), 1)      # only natural sound: lift it all by the same amount
      n_ = len(voice) + len(natural); f.append("[m0]" + "".join(f"[v_{q}]" for q in range(n_)) + f"amix={n_ + 1}:normalize=0:duration=first[m];[m]volume={lift}dB,alimiter=limit=0.8:level=disabled[a]")
      mp4 = tmp + "/cut.mp4"
      if A.review:      # text has to be readable, so a larger picture, with the bit rate set by what fits in one page
          rate = min(1700, int(7 * 8000 / total) - 110)
          r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", A.review, "-vf", "scale=720:1280", "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-maxrate", f"{rate}k", "-bufsize", f"{2 * rate}k", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "110k", "-movflags", "+faststart", mp4], capture_output=True, text=True)
      else: r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-maxrate", "1100k", "-bufsize", "2200k", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "80k", "-movflags", "+faststart", mp4], capture_output=True, text=True)
      if r.returncode: sys.exit("could not build the cut video: " + r.stderr[-800:])
      got = num(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", mp4]))
      if abs(got - total) > .05: sys.exit(f"cut video is {got:.2f} s, expected {total:.2f}")
      def still(b):
          j = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{b['s'] + (b['e'] - b['s']) * .6:.2f}", "-i", mp4, "-frames:v", "1", "-vf", "scale=162:-2", "-q:v", "4", "-f", "mjpeg", "-"], check=True, capture_output=True).stdout
          b["still"] = "data:image/jpeg;base64," + base64.b64encode(j).decode()
      with ThreadPoolExecutor(6) as ex: list(ex.map(still, beats))
      clip = base64.b64encode(open(mp4, "rb").read()).decode()
if A.review: D["id"] += "-review-" + re.sub(r"\W+", "-", A.version.lower())
# A page rebuilt after notes were acted on is a new round: the id changes with what the page shows, so notes and a "sent" mark from the round before don't follow it.
D["id"] += "-" + hashlib.sha1(json.dumps([{k: v for k, v in b.items() if k != "still"} for b in beats], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
if A.title: D["title"] = A.title
elif A.review: D["title"] = re.sub(r"[\s:,-]*storyboard\s*$", "", D["title"], flags=re.I) + ": " + A.version
data = "window.STORYBOARD = " + json.dumps(dict(id=D["id"], title=D["title"], mode="review" if A.review else "plan", version=A.version, duration=round(total, 3), beats=beats, video=clip), ensure_ascii=False).replace("<", "\\u003c") + ";"
tpl = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets/storyboard"); read = lambda n: open(f"{tpl}/{n}").read()
esc = D["title"].replace("&", "&amp;").replace("<", "&lt;"); h = read("index.html")
for a, b in (("<title>Reel storyboard</title>", f"<title>{esc}</title>"), ('<link rel="stylesheet" href="styles.css">', "<style>\n" + read("styles.css") + "</style>"),
             ('<script src="app.js"></script>', "<script>\n" + read("app.js") + "</script>"), ('<script src="round.js"></script>', "<script>\n" + read("round.js") + "</script>"), ('<script src="beats.js"></script>', f"<script>{data}</script>")):
    assert h.count(a) == 1, a
    h = h.replace(a, b)
if len(h) > 15.5e6: sys.exit("page is too big to publish; raise crf in this script")
os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w").write(h)
print(len(beats), "scenes,", sum(bool(b["question"]) for b in beats), "with a question,", f"{total:.2f} s,", round(len(h) / 1e6, 1), "MB ->", out)
