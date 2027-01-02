#!/usr/bin/env python3
"""Check the cut before anyone sees it: every clip accounted for, every selling point made, voice and picture that fit together.
Usage: coverage.py <work_dir> <cut.json> [out.md] [--sound sound.json]
cut.json: {"kind": "ad|talking|story",
  "points":  [{"point":"Free cutlery","line":7} | {"point":...,"shot":12} | {"point":...,"graphic":"FREE, on the box"} | {"point":...,"left out":"client says not yet"}],
  "voice":   [{"clip":"voiceover","in":32.4,"out":38.2,"at":34.0,"speed":1.0,"say":"Every package includes free cutlery"}],
  "shots":   [{"clip":"4086","in":1.3,"out":2.5,"what":"plates lifted","speed":1.0,"hold":0,"own":0.5,"lut":"x.cube","who":["host","man in red"]}],
  "skipped": [{"clips":["4091"],"group":"Worth a look|Not this story|Other take|Repeat|Unusable","why":"..."}]}
  voice   its own layer over any picture. "at" is the second in the reel. A line said on camera is listed here too, with the same speed as its shot.
          Without "voice" and without any "own", every shot plays its own sound.
  own     how loud a shot's own sound is under or without the voice, 0 to 1. Leave out for silent.
  who     the people you can recognise in the shot, by a plain name. It counts them, because the same guest in four shots makes a party look small.
  "natural": [{"clip":"4082","in":2,"out":7,"at":3.5,"level":0.8}]   real sound laid under other pictures, so it can run across a cut
  speed   1.06 plays 6% faster. hold: seconds the last picture stays.
--sound writes the voice and natural sound as sound.json for assemble.py and check_render.py; music and effects already in that file are kept."""
import json, os, re, sys
a = sys.argv[1:]; snd = None
if "--sound" in a: i = a.index("--sound"); snd = os.path.abspath(os.path.expanduser(a[i + 1])); del a[i:i + 2]
if len(a) < 2: sys.exit(__doc__)
work, cut = (os.path.abspath(os.path.expanduser(x)) for x in a[:2]); J = json.load(open(work + "/clips.json")); D = json.load(open(cut)); C = {c["id"]: c for c in J["clips"]}; skipped = D.get("skipped", [])
bad = []; warn = []; used = []; t = 0; rows = []; amb = []; lines = D.get("voice", []); length = lambda s: (s["out"] - s["in"]) / s.get("speed", 1) + s.get("hold", 0)
def fits(name, s):
    c = C.get(s["clip"])
    if not c: bad.append(f"{name}: no clip {s['clip']}"); return False
    if not 0 <= s["in"] < s["out"] <= c["duration"] + .02: bad.append(f"{name}: {s['in']}-{s['out']} is outside {s['clip']} ({c['duration']:.2f} s)")
    used.append(s["clip"]); return True
for n, s in enumerate(D["shots"], 1):
    if not fits(f"shot {n}", s): continue
    if C[s["clip"]].get("audioOnly"): bad.append(f"shot {n}: {s['clip']} has no picture; put it in voice")
    L = length(s); extra = "".join([f" x{s['speed']}" if s.get("speed", 1) != 1 else "", f" hold {s['hold']}s" if s.get("hold") else ""]); rows.append(f"{n} | {t:.2f}-{t + L:.2f} | {s['clip']} {s['in']}-{s['out']}{extra} | {s['what']}")
    if s.get("own"): amb.append(dict(file=C[s["clip"]]["file"], **{"in": s["in"], "out": s["out"]}, at=round(t, 4), speed=s.get("speed", 1), level=s["own"]))
    s["start"] = t; t += L
for n, s in enumerate(D.get("natural", []), 1):
    if fits(f"natural {n}", s): amb.append(dict(file=C[s["clip"]]["file"], **{"in": s["in"], "out": s["out"]}, at=s["at"], speed=1, level=s.get("level", 1)))
end = -1; said = []
for n, v in enumerate(lines, 1):
    if not fits(f"line {n}", v): continue
    L = length(v); said.append(f"{n} | {v['at']:.2f}-{v['at'] + L:.2f} | {v['clip']} | {v.get('say', '')}")
    if v["at"] < end - .02: bad.append(f"line {n} starts at {v['at']:.2f} s, before the one above ends ({end:.2f})")
    end = v["at"] + L
    for k, s in enumerate(D["shots"], 1):      # said on camera: mouth and sound must match
        if s["clip"] == v["clip"] and "start" in s and s["start"] < end and v["at"] < s["start"] + length(s) and s["in"] < v["out"] and v["in"] < s["out"]:
            off = (v["at"] - v["in"] / v.get("speed", 1)) - (s["start"] - s["in"] / s.get("speed", 1))
            if s.get("speed", 1) != v.get("speed", 1) or abs(off) > .06: bad.append(f"line {n} and shot {k} are the same clip but out of step ({off:+.2f} s, speeds {v.get('speed', 1)} and {s.get('speed', 1)})")
if end > t + .02: bad.append(f"the voice runs to {end:.2f} s but the picture ends at {t:.2f}")
if D.get("kind") not in ("ad", "talking", "story"): bad.append('say what this is: "kind": "ad", "talking" or "story" (references/kinds.md)')
pts = []
for p in D.get("points", []):
    ok = next((k for k in ("line", "shot", "graphic", "left out") if p.get(k)), None)
    if not ok: bad.append(f"POINT NOT MADE: {p['point']}")
    elif ok == "line" and not 1 <= p[ok] <= len(lines) or ok == "shot" and not 1 <= p[ok] <= len(D["shots"]): bad.append(f"point \"{p['point']}\": there is no {ok} {p[ok]}")
    else: pts.append(f"- {p['point']}: " + (f"line {p[ok]}" if ok == "line" else f"shot {p[ok]}" if ok == "shot" else f"on screen: {p[ok]}" if ok == "graphic" else f"LEFT OUT, {p[ok]}"))
if D.get("kind") == "ad" and not D.get("points"): bad.append('an ad needs its selling points listed in "points", each with the line, shot or graphic that makes it')
sk = {}
for g in skipped:
    if len(g.get("why", "").split()) < 3: bad.append(f"no real reason for {', '.join(g['clips'])}: \"{g.get('why', '')}\"")
    for i in g["clips"]:
        if i not in C: bad.append("skipped list has unknown clip " + i)
        if i in used or i in sk: bad.append(i + " is listed twice")
        sk[i] = g
left = [i for i in C if i not in used and i not in sk]
if left: bad.append("NOT ACCOUNTED FOR: " + ", ".join(left))
if os.path.exists(work + "/shotlog.md"):
    blank = [i for i, x in re.findall(r"^- \*\*(.+?)\*\* \([^)]*\): ?(.*)$", open(work + "/shotlog.md").read(), re.M) if not x.strip()]
    if blank: bad.append(f"shotlog.md is empty for {len(blank)} clips: " + ", ".join(blank[:20]) + (" ..." if len(blank) > 20 else ""))
many = {i: sum(s["clip"] == i for s in D["shots"]) for i in used}
if any(v > 2 for v in many.values()): warn.append("used more than twice: " + ", ".join(f"{i} ({v}x)" for i, v in many.items() if v > 2))
faces = {}
for n, s in enumerate(D["shots"], 1):
    for p in s.get("who", []): faces.setdefault(p, []).append(n)
if faces: warn.append("people: " + ", ".join(f"{p} in {len(v)}" for p, v in sorted(faces.items(), key=lambda x: -len(x[1]))) + (". Is that right, or does it look like the same few people?" if any(len(v) > 3 for v in faces.values()) else ""))
elif D.get("kind") != "talking": warn.append('nobody is named in "who", so people who appear too often are not counted')
L = [f"# Cut: {len(rows)} shots, {t:.2f} s, from {len(set(used))} of {len(C)} clips", "", *rows] + (["", "# Voice", *said] if said else []) + (["", "# Selling points", *pts] if pts else []) + ["", "# Skipped"]
for g in sorted(skipped, key=lambda g: g["group"] != "Worth a look"): L.append(f"- **{g['group']}** {', '.join(g['clips'])}: {g['why']}")
L += ["", "# Never received"] + ([f"- {g['files']} file(s) between {g['after']} and {g['before']}" + (f", {g['seconds']:.0f} s recorded" if g["seconds"] else "") for g in J["gaps"]] or ["- Nothing missing"])
txt = "\n".join(L) + "\n"
if len(a) > 2: open(os.path.expanduser(a[2]), "w").write(txt)
if snd and not bad:
    S = json.load(open(snd)) if os.path.exists(snd) else {}; heard = json.load(open(work + "/words.json")) if os.path.exists(work + "/words.json") else {}
    own = [dict(clip=s["clip"], at=s["start"], **{k: s.get(k, 1) for k in ("in", "out", "speed")}) for s in D["shots"] if not s.get("own") and any(s["in"] <= w["s"] < s["out"] for w in heard.get(s["clip"], []))]      # no voice layer: the shots that talk
    S["voice"] = [dict(file=C[v["clip"]]["file"], at=round(v["at"], 4), speed=v.get("speed", 1), **{"in": v["in"], "out": v["out"]}) for v in (lines or own)]; S["natural"] = amb; json.dump(S, open(snd, "w"), indent=1, ensure_ascii=False); print("wrote", snd)
print(txt); print("\n".join("note: " + w for w in warn)) if warn else None; print("\n".join(bad) if bad else "The cut holds together: every clip accounted for" + (", every point made." if pts else ".")); sys.exit(bool(bad))
