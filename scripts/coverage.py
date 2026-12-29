#!/usr/bin/env python3
"""Account for every clip: used, or skipped with a reason. Fails if any clip has neither.
Usage: coverage.py <work_dir> <cut.json> [out.md]
cut.json: {"shots":[{"clip","in","out","what","lut"?}], "skipped":[{"clips":["4091"], "group":"Worth a look|Other take|Repeat|Unusable", "why":"..."}]}"""
import json, os, sys
work, cut = (os.path.abspath(os.path.expanduser(a)) for a in sys.argv[1:3]); J = json.load(open(work + "/clips.json")); D = json.load(open(cut)); D.setdefault("skipped", []); C = {c["id"]: c for c in J["clips"]}
bad = []; used = []; t = 0; rows = []
for n, s in enumerate(D["shots"], 1):
    c = C.get(s["clip"])
    if not c: bad.append(f"shot {n}: no clip {s['clip']}"); continue
    if not 0 <= s["in"] < s["out"] <= c["duration"] + .02: bad.append(f"shot {n}: {s['in']}-{s['out']} is outside {s['clip']} ({c['duration']:.2f} s)")
    L = s["out"] - s["in"]; rows.append(f"{n} | {t:.2f}-{t + L:.2f} | {s['clip']} {s['in']}-{s['out']} | {s['what']}"); t += L; used.append(s["clip"])
sk = {}
for g in D["skipped"]:
    if not g.get("why", "").strip(): bad.append(f"no reason for {g['clips']}")
    for i in g["clips"]:
        if i not in C: bad.append("skipped list has unknown clip " + i)
        if i in used or i in sk: bad.append(i + " is listed twice")
        sk[i] = g
left = [i for i in C if i not in used and i not in sk]
if left: bad.append("NOT ACCOUNTED FOR: " + ", ".join(left))
L = [f"# Cut: {len(rows)} shots, {t:.2f} s, from {len(set(used))} of {len(C)} clips", "", *rows, "", "# Skipped"]
for g in D["skipped"]: L.append(f"- **{g['group']}** {', '.join(g['clips'])}: {g['why']}")
L += ["", "# Never received"] + ([f"- {g['files']} file(s) between {g['after']} and {g['before']}" + (f", {g['seconds']:.0f} s recorded" if g["seconds"] else "") for g in J["gaps"]] or ["- Nothing missing"])
txt = "\n".join(L) + "\n"
if len(sys.argv) > 3: open(os.path.expanduser(sys.argv[3]), "w").write(txt)
print(txt); print("\n".join(bad) if bad else "Every clip is accounted for."); sys.exit(bool(bad))
