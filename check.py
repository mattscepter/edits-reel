#!/usr/bin/env python3
"""Check the whole repo before a commit: every skill is well formed, each skill's own check passes, nothing private is in any file.
Usage: check.py      Exit code 1 if anything is wrong."""
import os, re, subprocess, sys
R = os.path.dirname(os.path.abspath(__file__)); bad = []; done = []
def run(*c): return subprocess.run(c, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
files = [f for f in run("git", "-C", R, "ls-files", "-co", "--exclude-standard").stdout.splitlines() if os.path.isfile(os.path.join(R, f))]

# 1. the layout: no skill at the root, every skill folder is a real skill
if os.path.exists(R + "/SKILL.md"): bad.append("SKILL.md at the root: installers would then see only that one skill")
skills = sorted(d for d in os.listdir(R + "/skills") if os.path.isdir(f"{R}/skills/{d}"))
for s in skills:
    p = f"{R}/skills/{s}/SKILL.md"
    if not os.path.exists(p): bad.append(f"skills/{s} has no SKILL.md"); continue
    head = re.match(r"---\n(.*?)\n---\n", open(p, encoding="utf-8").read(), re.S)
    name = re.search(r"^name:\s*(\S+)\s*$", head.group(1), re.M) if head else None
    if not name or name.group(1) != s: bad.append(f"skills/{s}/SKILL.md: its name must be '{s}', the same as its folder")
    if not head or not re.search(r"^description:\s*\S", head.group(1), re.M): bad.append(f"skills/{s}/SKILL.md has no description")
    if s not in open(R + "/README.md", encoding="utf-8").read(): bad.append(f"README.md does not mention the skill {s}")
done.append(f"{len(skills)} skills: " + ", ".join(skills))

# 2. scripts: shell scripts parse and can be run, each skill's own check passes
for f in files:
    if f.endswith(".sh"):
        r = run("bash", "-n", os.path.join(R, f))
        if r.returncode: bad.append(f"{f}: {r.stderr.strip()[:200]}")
        if not os.access(os.path.join(R, f), os.X_OK): bad.append(f"{f} is not marked as runnable (chmod +x)")
for s in skills:
    c = f"{R}/skills/{s}/scripts/self_check.py"
    if os.path.exists(c):
        r = run(sys.executable, c)
        if r.returncode: bad += [f"skills/{s}: " + l.replace("PROBLEM  ", "") for l in (r.stdout + r.stderr).splitlines() if l.startswith("PROBLEM") or "Error" in l] or [f"skills/{s}: its self_check failed"]
        done.append(f"{s} self-check")

# 3. nothing private, in any file of the repo
mine = os.path.expanduser("~/.config/edits-reel/local.md"); local = open(mine, encoding="utf-8").read() if os.path.exists(mine) else ""
words = [w.strip() for l in re.findall(r"^Never publish:(.*)$", local, re.M) for w in l.split(",") if w.strip()]
rules = [("a home folder path", r"/Users/\w+|/home/\w+"), ("an email address", r"[\w.+-]+@[\w-]+\.(?:com|net|org|in|io|co)\b"), ("a key", r"(?:_KEY|TOKEN|SECRET)\s*=\s*['\"]?[\w-]{12,}|Bearer [\w-]{12,}|\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}")]
rules += [("a private word", r"(?<!\w)" + re.escape(w) + r"(?!\w)") for w in words]
for f in files:
    if re.search(r"\.(mov|mp4|wav|mp3|zip|env|cube|skill)$|(^|/)(\.env|local\.md)$", f, re.I): bad.append(f"{f} does not belong in the repo")
    if f in ("check.py", "skills/edits-reel/scripts/self_check.py"): continue
    try: s = open(os.path.join(R, f), encoding="utf-8").read()
    except UnicodeDecodeError: continue
    for what, rule in rules:
        for m in re.finditer(rule, s, re.I if what == "a private word" else 0): bad.append(f"{f}:{s[:m.start()].count(chr(10)) + 1} has {what}")
done.append(f"private details in {len(files)} files" + ("" if words else " (add a 'Never publish:' line to ~/.config/edits-reel/local.md to check client names too)"))
print("Checked: " + "; ".join(done)); print("\n".join("PROBLEM  " + b for b in bad) if bad else "All good."); sys.exit(bool(bad))
