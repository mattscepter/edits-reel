#!/usr/bin/env python3
"""Keep reels from all looking alike. A small list of what each finished reel looked like, in the projects folder.
Usage: look.py check <scenes.json> [--brand <client>]        before building: warns if the idea or its tricks were used lately
       look.py add <scenes.json> "<reel name>" "<the idea, one sentence>" [--brand <client>]        after approval
Reels for one brand should share colours and fonts. They should not share the idea."""
import json, os, re, sys
from collections import Counter
a = sys.argv[1:]; brand = ""
if "--brand" in a: i = a.index("--brand"); brand = a[i + 1]; del a[i:i + 2]
if len(a) < 2 or a[0] not in ("check", "add") or a[0] == "add" and len(a) < 4: sys.exit(__doc__)
H = os.path.expanduser; L = H("~/.config/edits-reel/local.md"); m = re.search(r"^Projects folder:\s*(.+?)\s*$", open(L).read(), re.M) if os.path.exists(L) else None
F = os.path.join(H(os.environ.get("REELS_HOME") or (m and m[1]) or "~/Reels"), "looks.json"); past = json.load(open(F)) if os.path.exists(F) else []
D = json.load(open(H(a[1]))); n = Counter(); plain = {"clip", "shadeBottom", "group", "card"}
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(H(a[1]))), H(D["brand"])))) if D.get("brand") else {}
def walk(ls):
    for l in ls: n.update([l["type"] + (":" + l["enter"] if l.get("enter") else "") + (" hollow" if l.get("hollow") else "") + (" crossed out" if l.get("strike") else "") + (" behind someone" if l["type"] == "word" and any(q.get("kind") == "cut" for q in ls[ls.index(l) + 1:]) else "")] if l["type"] not in plain else []); walk(l.get("layers", []))
for s in D["scenes"]: walk(s["layers"])
me = dict(brand=brand, style=D.get("style", ""), fonts=sorted({**B.get("fonts", {}), **D.get("fonts", {})}.values()), accent=({**B.get("colors", {}), **D.get("colors", {})}).get("accent"), tricks=[k for k, _ in n.most_common(9) if k not in ("word", "word:fade", "word:still", "strip")][:5])
if a[0] == "add":
    past = [p for p in past if p["reel"] != a[2]] + [dict(reel=a[2], idea=a[3], **me)]; json.dump(past, open(F, "w"), indent=1, ensure_ascii=False); print(f"{len(past)} reels in {F}"); sys.exit()
print("this one:", ", ".join(me["tricks"]) or "no graphics"); hit = False
for p in past[-6:]:
    same = [t for t in me["tricks"][:4] if t in p["tricks"][:4]]; look = p["brand"] != brand and (p["accent"] == me["accent"] or set(p["fonts"]) & set(me["fonts"]))
    if len(same) >= 3 or look: hit = True; print(f"CLOSE TO {p['reel']} ({p['idea']}): " + "; ".join(([f"same tricks: {', '.join(same)}"] if len(same) >= 3 else []) + (["another client's colours or fonts"] if look else [])))
if not hit: print("nothing like it in the last", min(6, len(past)), "reels")
