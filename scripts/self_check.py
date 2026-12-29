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
scenes = [dict(k="footage", desc="Coffee is poured.", say="The best coffee in town", text="Best coffee", on="coffee"), dict(k="list", desc="The menu.", text="Coffee · Cake", secs=2)]
with tempfile.TemporaryDirectory() as t:
    w = lambda n, d: json.dump(d, open(f"{t}/{n}", "w"))
    w("s.json", dict(id="check", title="Check", scenes=scenes)); page("storyboard without video", "--plan", t + "/s.json", t + "/plan.html")
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=4", "-f", "lavfi", "-i", "sine=d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", t + "/a.mp4")
        w("clips.json", dict(clips=[dict(id="a", proxy=t + "/a.mp4", duration=4)])); w("cut.json", dict(shots=[{"clip": "a", "in": 0, "out": 2}, {"clip": "a", "in": 2, "out": 4}]))
        page("storyboard with video", t, t + "/cut.json", t + "/s.json", t + "/cut.html")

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
