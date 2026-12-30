#!/usr/bin/env python3
"""Do the captions say what was really said? Compares every caption with what Whisper heard without a hint, by sound, not spelling.
Usage: check_captions.py <work_dir> <cut.json> <scenes.json | captions.json>
A hint or a script pulls captions towards what somebody typed, so a name spelled wrong there ends up wrong in every caption.
Two spellings in the same letters must match closely. Across scripts (guest, \u0917\u0947\u0938\u094d\u091f) only the sound can be compared, so names are always listed for you to confirm.
Lists each difference for you to settle by listening again or asking. Needs the "voice" list in cut.json and the plain Whisper pass."""
import difflib, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import sounds
if len(sys.argv) != 4: sys.exit(__doc__)
work, cut, cap = (os.path.abspath(os.path.expanduser(x)) for x in sys.argv[1:]); V = json.load(open(cut)).get("voice", []); D = json.load(open(cap)); odd = 0; seen = 0; names = {}
words = [(w, t) for c in D["captions"] for w, t in c["words"]] if isinstance(D, dict) else [(w, c["s"] + (c["e"] - c["s"]) * k / len(c["text"].split())) for c in D for k, w in enumerate(c["text"].split())]
if not V: sys.exit("cut.json has no voice list, so there is nothing to compare with")
tidy = lambda w: re.sub(r"[^\w\u0900-\u097f]", "", w)
for n, v in enumerate(V, 1):
    p = f"{work}/listen/clip_{v['clip']}.json"
    if not os.path.exists(p): print(f"line {n}: no plain Whisper pass for {v['clip']}"); odd += 1; continue
    heard = [x["text"] for x in json.load(open(p))["words"] if v["in"] - .12 <= x["start"] < v["out"] - .02 and tidy(x["text"])]; end = v["at"] + (v["out"] - v["in"]) / v.get("speed", 1); shown = [w for w, t in words if v["at"] - .12 <= t < end - .02 and tidy(w)]
    if not heard: print(f"line {n} at {v['at']:.1f} s: the plain pass heard nothing here. Run whisper_transcribe.py {work} --piece {v['clip']}:{v['in']}-{v['out']}"); odd += 1; continue
    low = lambda ws: [tidy(w).lower() for w in ws]; hindi = lambda w: any("\u0900" <= c <= "\u097f" for c in w); a, b = [sounds([w]) for w in low(shown)], [sounds([w]) for w in low(heard)]; seen += len(shown); pairs = []
    ratio = lambda x, y: difflib.SequenceMatcher(None, x, y, autojunk=False).ratio()
    def tell(x, y): return f"line {n} at {v['at']:.1f} s: caption \"{' '.join(x) or '-'}\", heard \"{' '.join(y) or '-'}\""
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        x, y = "".join(a[i:j]), "".join(b[k:l])
        if op == "equal" or j - i == l - k: pairs += zip(shown[i:j], heard[k:l]); continue
        if ratio(x, y) >= .75 or not x and len(y) < 2 or not y and len(x) < 2: continue
        odd += 1; print(tell(shown[i:j], heard[k:l]))
    for p, q in pairs:
        c, d = low([p]), low([q]); same = hindi(p) == hindi(q)
        if c == d: continue
        if same and ratio(c[0], d[0]) < .9 or not same and ratio(sounds(c), sounds(d)) < .6: odd += 1; print(tell([p], [q]))
        elif p[0].isupper() and p != shown[0] and not same: names.setdefault(tidy(p), set()).add(tidy(q))
late = []      # a highlighted word looks wrong if it lights up in a pause
for n, v in enumerate(V, 1):
    p = f"{work}/audio/{v['clip']}.wav"
    if not os.path.exists(p) or not isinstance(D, dict): continue
    q = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", str(max(0, v["in"] - .1)), "-t", str(v["out"] - v["in"] + .2), "-i", p, "-af", "silencedetect=noise=-36dB:d=0.08", "-f", "null", "-"], capture_output=True, text=True).stderr; k = v.get("speed", 1); o = max(0, v["in"] - .1); end = v["at"] + (v["out"] - v["in"]) / k
    gaps = [(v["at"] + (o + float(a) - v["in"]) / k, v["at"] + (o + float(b) - v["in"]) / k) for a, b in zip(re.findall(r"silence_start: (-?[\d.]+)", q), re.findall(r"silence_end: (-?[\d.]+)", q))]
    for w, t in words:
        g = next((b for a, b in gaps if v["at"] - .05 <= t < end and a + .02 <= t < b - .07), None)
        if g: late.append(f"\"{w}\" at {t:.2f} s, sound starts at {g:.2f}")
if names: print("names to confirm, caption (heard): " + "; ".join(f"{k} ({', '.join(sorted(v))})" for k, v in names.items()))
if late: print("words timed inside a pause, move them to where the sound starts: " + "; ".join(late[:12]) + (f" and {len(late) - 12} more" if len(late) > 12 else ""))
print(f"{seen} caption words compared, {odd} to settle" if odd else f"{seen} caption words, all sound like what was said"); sys.exit(bool(odd))
