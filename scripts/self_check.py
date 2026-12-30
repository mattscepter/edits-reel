#!/usr/bin/env python3
"""Check the skill itself before a commit or after an install. Needs only Python; tests real video too if ffmpeg is there.
Usage: self_check.py      Exit code 1 if anything is wrong."""
import json, os, re, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []; done = []
read = lambda p: open(os.path.join(R, p), encoding="utf-8").read()
def run(*c): return subprocess.run(c, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
def git(*a): r = run("git", "-C", R, *a); return r.stdout if r.returncode == 0 else ""
files = [f for f in (git("ls-files", "-co", "--exclude-standard").splitlines() if os.path.exists(R + "/.git") else
         [os.path.relpath(os.path.join(d, f), R) for d, _, fs in os.walk(R) for f in fs]) if os.path.isfile(os.path.join(R, f)) and f != "local.md" and "__pycache__" not in f]

# 1. every script and file the instructions mention is here
for f in files:
    if f.endswith(".py"):
        try: compile(read(f), f, "exec")
        except SyntaxError as e: bad.append(f"{f}: {e}")
for doc in ["SKILL.md"] + [f for f in files if f.startswith("references/")]:
    for p in set(re.findall(r"\b((?:scripts|references|assets)/[\w./-]+\.\w+)", read(doc))):
        if not os.path.exists(os.path.join(R, p)): bad.append(f"{doc} mentions {p}, which is missing")
known = set(re.findall(r"^WORK\.(\w+) =", read("assets/graphics-engine/src/scenes/Scenes.tsx"), re.M))
def layers(ls):
    for l in ls: yield l["type"]; yield from layers(l.get("layers", []))
for f in [f for f in files if f.startswith("assets/scenes.")]:
    for x in {t for s in json.loads(read(f))["scenes"] for t in layers(s["layers"])} - known: bad.append(f"{f} uses an unknown layer: {x}")
for x in known - set(re.findall(r"`(\w+)`", read("references/effects.md"))): bad.append(f"references/effects.md does not explain the layer {x}")
done.append("files and effects")

# 2. the storyboard is the real template
def page(name, *args):
    r = run(sys.executable, R + "/scripts/storyboard.py", *args)
    if r.returncode: bad.append(f"{name} did not build: {(r.stderr or r.stdout).strip()[-400:]}"); return
    h = open(args[-1], encoding="utf-8").read()
    if read("assets/storyboard/app.js") not in h or read("assets/storyboard/styles.css") not in h: bad.append(f"{name} is not the template")
    done.append(name)
scenes = [dict(k="footage", why="shows what is sold", hear="voice", desc="Coffee is poured.", say="The best coffee in town", text="Best coffee", on="coffee"), dict(k="list", why="shows there is a choice", hear="music", desc="The menu.", text="Coffee · Cake", secs=2)]
with tempfile.TemporaryDirectory() as t:
    w = lambda n, d: json.dump(d, open(f"{t}/{n}", "w"))
    w("s.json", dict(id="check", title="Check", scenes=scenes)); page("storyboard without video", "--plan", t + "/s.json", t + "/plan.html")
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=4", "-f", "lavfi", "-i", "sine=d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", t + "/a.mp4")
        w("clips.json", dict(clips=[dict(id="a", proxy=t + "/a.mp4", duration=4)])); w("cut.json", dict(shots=[{"clip": "a", "in": 0, "out": 2, "speed": 1.25, "hold": .4}, {"clip": "a", "in": 2, "out": 3, "speed": .4, "own": .5}]))
        page("storyboard with video", t, t + "/cut.json", t + "/s.json", t + "/cut.html")

# 2b. mistakes that once got through
with tempfile.TemporaryDirectory() as t:
    clip = dict(id="a", file="a.mp4", duration=10); json.dump(dict(clips=[clip, dict(clip, id="b"), dict(clip, id="vo", audioOnly=True)], gaps=[]), open(t + "/clips.json", "w"))
    good = dict(kind="ad", points=[dict(point="Free delivery", line=1)], voice=[{"clip": "vo", "in": 0, "out": 2, "at": 1}], shots=[{"clip": "a", "in": 0, "out": 6, "what": "x", "speed": 1.5}], skipped=[dict(clips=["b"], group="Repeat", why="Same as a, but shaky")])
    def cut(name, want, **change): json.dump(dict(good, **change), open(t + "/c.json", "w")); o = run(sys.executable, R + "/scripts/coverage.py", t, t + "/c.json").stdout; bad.extend([] if want in o else [f"coverage.py: {name}"])
    cut("a sound cut is refused", "holds together"); cut("speed is ignored", "1 shots, 4.00 s"); cut("a missing selling point passes", "POINT NOT MADE", points=[dict(point="Price")]); cut("an unread clip passes", "NOT ACCOUNTED FOR", skipped=[]); cut("overlapping lines pass", "before the one above ends", voice=good["voice"] + [{"clip": "vo", "in": 3, "out": 4, "at": 2}])
    if shutil.which("ffmpeg"):
        os.makedirs(t + "/bin"); open(t + "/bin/whisper-cli", "w").write("#!/bin/sh\nexit 1\n"); os.chmod(t + "/bin/whisper-cli", 0o755)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=2", "-f", "lavfi", "-i", "sine=d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", t + "/v.mp4"); json.dump(dict(voice=[{"file": t + "/v.mp4", "in": 0, "out": 1, "at": .5}]), open(t + "/s.json", "w"))
        for extra in (["--sound", t + "/s.json"], []):
            o = subprocess.run([sys.executable, R + "/scripts/check_render.py", t + "/v.mp4", *extra], capture_output=True, text=True, env=dict(os.environ, PATH=t + "/bin:" + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1"))
            if not o.returncode or "NOT checked" not in o.stdout: bad.append("check_render.py passes when the sound was never checked")
    if shutil.which("ffmpeg"):      # letters that vanish for three pictures in the middle of a caption
        bars = ",".join(f"drawbox=x={60 + 12 * k}:y=360:w=5:h=18:color=white:t=fill:enable='FLICKER'" for k in range(12))
        json.dump(dict(captionLook=dict(look="plain", y=1430), captions=[{"from": .1, "to": 1.8, "words": [["a", .1]]}], scenes=[]), open(t + "/cap.json", "w"))
        for name, on, want in (("steady", "1", 0), ("vanishing", "not(between(n,24,26))", 1)):
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=270x480:r=30:d=2", "-vf", bars.replace("FLICKER", on), "-c:v", "libx264", "-pix_fmt", "yuv420p", t + f"/{name}.mp4")
            o = run(sys.executable, R + "/scripts/check_render.py", t + f"/{name}.mp4", "--no-voice", "--scenes", t + "/cap.json")
            if ("captions flicker" in o.stdout) != bool(want): bad.append(f"check_render.py is wrong about {name} captions: " + (o.stderr or o.stdout)[-200:])
    if shutil.which("ffmpeg"):      # one odd picture must be caught, unless someone looked at it and said what it is
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=2", "-vf", "drawbox=color=white:t=fill:enable='eq(n,30)'", "-c:v", "libx264", "-pix_fmt", "yuv420p", t + "/odd.mp4")
        for known, want in (([], True), ([[.95, 1.05, "a flash"]], False), ([[.2, .3, "somewhere else"]], True)):
            json.dump(dict(shots=[], known=known), open(t + "/k.json", "w")); o = run(sys.executable, R + "/scripts/check_render.py", t + "/odd.mp4", "--no-voice", "--cut", t + "/k.json")
            if ("PROBLEM  one odd frame" in o.stdout) != want or (known and "known, " not in o.stdout): bad.append(f"check_render.py is wrong about an odd frame with known={known}: " + (o.stderr or o.stdout)[-200:])
        sys.path.insert(0, R + "/scripts"); sys.dont_write_bytecode = True; from hdr import sdr      # HDR in, normal colour out, and normal clips left alone
        first, colour = sdr("arib-std-b67")
        if sdr("bt709") != ([], ""): bad.append("hdr.py touches normal clips")
        if colour:
            r = run("ffmpeg", "-nostdin", "-v", "error", "-y", *first, "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=1", "-vf", "format=yuv420p10le,setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc:range=tv," + colour + "format=yuv420p", "-c:v", "libx264", t + "/sdr.mp4")
            p = run("ffprobe", "-v", "error", "-count_packets", "-show_entries", "stream=color_space,color_transfer,nb_read_packets", "-of", "csv=p=0", t + "/sdr.mp4").stdout.strip(" ,\n")
            if p != "bt709,bt709,30": bad.append(f"hdr.py does not give normal colour: {p} {r.stderr[-200:]}")
    if shutil.which("ffmpeg"):      # a clip with no colour label must keep its colours
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "smptehdbars=s=1080x1920:r=30:d=1", "-vf", "format=yuv420p,setparams=colorspace=unknown:color_primaries=unknown:color_trc=unknown", "-c:v", "libx264", t + "/plain.mp4")
        json.dump(dict(clips=[dict(id="p", file=t + "/plain.mp4", duration=1)]), open(t + "/clips.json", "w")); json.dump(dict(shots=[{"clip": "p", "in": 0, "out": .5}]), open(t + "/p.json", "w")); o = run(sys.executable, R + "/scripts/picture.py", t, t + "/p.json", t + "/pic.mp4")
        a, b = (subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-frames:v", "1", "-vf", "scale=54:96:flags=area,format=yuv420p", "-f", "rawvideo", "-"], capture_output=True).stdout for f in (t + "/plain.mp4", t + "/pic.mp4"))
        if len(a) != len(b) or sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a)) > 1: bad.append("picture.py shifts the colours of a clip with no colour label: " + o.stderr[-200:])
done.append("past mistakes")

# 3. nothing private
mine = os.path.expanduser("~/.config/edits-reel/local.md"); local = open(mine, encoding="utf-8").read() if os.path.exists(mine) else ""
words = [w.strip() for l in re.findall(r"^Never publish:(.*)$", local, re.M) for w in l.split(",") if w.strip()]
rules = [("a home folder path", r"/Users/\w+|/home/\w+"), ("an email address", r"[\w.+-]+@[\w-]+\.(?:com|net|org|in|io|co)\b"), ("a key", r"(?:_KEY|TOKEN|SECRET)\s*=\s*['\"]?[\w-]{12,}|Bearer [\w-]{12,}|\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}")]
rules += [("a private word", r"(?<!\w)" + re.escape(w) + r"(?!\w)") for w in words]
for f in files:
    if re.search(r"\.(mov|mp4|wav|mp3|zip|env|cube)$|(^|/)\.env$", f, re.I): bad.append(f"{f} does not belong in the skill")
    if f == "scripts/self_check.py": continue
    try: s = read(f)
    except UnicodeDecodeError: continue
    for what, rule in rules:
        for m in re.finditer(rule, s, re.I if what == "a private word" else 0): bad.append(f"{f}:{s[:m.start()].count(chr(10)) + 1} has {what}")
done.append("private details" + ("" if words else " (add a 'Never publish:' line to ~/.config/edits-reel/local.md to check client names too)"))
print("Checked: " + "; ".join(done)); print("\n".join("PROBLEM  " + b for b in bad) if bad else "All good."); sys.exit(bool(bad))
