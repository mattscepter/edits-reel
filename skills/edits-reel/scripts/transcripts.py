#!/usr/bin/env python3
"""Put the transcripts together clip by clip and prove that every clip with sound was covered.
Usage: transcripts.py <work_dir>
Reads what whisper_transcribe.py wrote: listen/clip_<id>.json (plain pass) and listen/hint_<id>.json (second pass with a hint).
The plain pass gives the words and times. The hinted one is shown beside it, and only takes over where the plain pass is doubtful.
Also reads Edits transcripts saved by collect_transcripts.py: listen/<group>.json, or listen/clip_<id>.json for one clip.
Writes words.json (clip-relative seconds, word ends pulled back to where the sound stops) and transcript.md."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
work = os.path.abspath(os.path.expanduser(sys.argv[1])); J = json.load(open(work + "/clips.json")); C = {c["id"]: c for c in J["clips"]}
unsure = {}
def words(p, i=None):
    d = json.load(open(p))
    if isinstance(d, list): d = json.loads(d[0]["text"])
    if not d.get("ok") or "words" not in d: raise SystemExit(p + " is not a finished transcript")
    if d.get("doubt") and d["words"]: unsure[i] = d["doubt"] + ", Whisper heard: " + " ".join(x["text"] for x in d["words"][:25]); return []
    return [x for x in d["words"] if re.search(r"\w", x["text"])]
W = {}; missing = []; crammed = {}; inside = {}
for g in J["groups"]:
    p = f"{work}/listen/{g['name']}.json"
    if not os.path.exists(p):
        if not all(os.path.exists(f"{work}/listen/clip_{i}.json") for i, _, _ in g["clips"]): missing.append(g["name"])
        continue
    ws = words(p)
    # Quiet recordings come back with real words crammed into the first seconds. The words count, their times don't.
    total = g["clips"][-1][1] + g["clips"][-1][2]; span = ws[-1]["end"] - ws[0]["start"] if ws else 0
    if len(ws) > 7 and len(ws) / max(span, .1) > 5.5 and total > 3 * span:
        crammed[g["name"]] = " ".join(x["text"] for x in ws)
        for i, _, _ in g["clips"]: W[i] = []; inside[i] = g["name"]
        continue
    # Edits sometimes stretches a word across the gap between two clips. If the next word follows straight on, it belongs to the later clip, unless it ends a sentence.
    for x, nx in zip(ws, ws[1:] + [None]):
        if any(x["start"] < t < x["end"] - .05 for _, t, _ in g["clips"][1:]) and x["text"][-1] not in ".?!।" and nx and nx["start"] - x["end"] < .3: x["start"] = max(x["start"], x["end"] - .25)
    for i, t, d in g["clips"]:
        W[i] = [dict(t=x["text"], s=round(x["start"] - t, 3), e=round(min(x["end"] - t, d), 3)) for x in ws if t - .05 <= x["start"] < t + d]
for i in C:
    p = f"{work}/listen/clip_{i}.json"
    if os.path.exists(p): inside.pop(i, None); W[i] = [dict(t=x["text"], s=round(x["start"], 3), e=round(min(x["end"], C[i]["duration"]), 3)) for x in words(p, i)]
second = {}
for i in C:
    p = f"{work}/listen/hint_{i}.json"
    if not os.path.exists(p): continue
    d = json.load(open(p)); second[i] = " ".join(x["text"] for x in d["words"])
    if not d.get("doubt") and d["words"] and (i in unsure and "silent" not in unsure[i] or i not in W):
        W[i] = [dict(t=x["text"], s=x["start"], e=min(x["end"], C[i]["duration"])) for x in d["words"]]; unsure.pop(i, None); second[i] += "  (used: the plain pass was doubtful)"
def tidy(i):
    if not W.get(i): return i, 0
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", f"{work}/audio/{i}.wav", "-af", "silencedetect=noise=-32dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True).stderr
    n = 0
    for s in map(float, re.findall(r"silence_start: (-?[\d.]+)", r)):
        for w in W[i]:
            if w["s"] + .06 < s < w["e"] - .03: w["e"] = round(s, 3); n += 1
    return i, n
with ThreadPoolExecutor(8) as e: moved = sum(n for _, n in e.map(tidy, list(W)))
def state(i):
    c, w = C[i], W.get(i)
    if not c["audioTracks"]: return "NO AUDIO TRACK"
    if w is None: return "NOT TRANSCRIBED"
    if i in unsure: return unsure[i]
    if not w: return "see " + inside[i] + " below" if i in inside else "no words"
    span = max(w[-1]["e"] - w[0]["s"], .1)
    return "GARBLED, transcribe alone" if len(w) > 7 and len(w) / span > 6 else ""
S = {i: state(i) for i in C}
json.dump(W, open(work + "/words.json", "w"), ensure_ascii=False, indent=1)
L = ["# What is said in every clip", ""] + [f"- **{i}** ({C[i]['duration']:.1f} s, {C[i]['meanDb']} dB) " + " ".join(x["t"] for x in W.get(i) or []) + (f"  [{S[i]}]" if S[i] else "") + (f"\n    - with hint: {second[i]}" if second.get(i) else "") for i in C]
if crammed: L += ["", "## Heard, but Edits lost the timing, so the clip is not known"] + [f"- **{k}**: {v}" for k, v in crammed.items()]
open(work + "/transcript.md", "w").write("\n".join(L) + "\n")
def show(k): return ", ".join(i for i in C if S[i].startswith(k)) or "none"
print(f"{sum(bool(W.get(i)) for i in C)} of {len(C)} clips have words; {moved} word ends corrected")
print("Not transcribed:", show("NOT"), "| groups missing:", ", ".join(missing) or "none"); print("Garbled:", show("GARBLED"))
silent = [i for i in unsure if "silent" in unsure[i]]
print("Not trusted, run again with --hint or ask:", ", ".join(i for i in unsure if i not in silent) or "none")
if silent: print(f"Almost silent, any words ignored: {len(silent)} clips. Check the picture sheets: is anyone talking in", ", ".join(silent) + "?")
if crammed: print("Timing lost in:", ", ".join(crammed), "- read them in transcript.md. Crew talk only: fine. Anything like a script line: transcribe those clips alone.")
holes = []      # sound going on, and not one word written down
for i in C:
    if not W.get(i) or not os.path.exists(f"{work}/audio/{i}.wav"): continue
    q = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", f"{work}/audio/{i}.wav", "-af", "silencedetect=noise=-32dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr; quiet = list(zip(map(float, re.findall(r"silence_start: (-?[\d.]+)", q)), map(float, re.findall(r"silence_end: (-?[\d.]+)", q))))
    e = [0] + [x for w in W[i] for x in (w["s"], w["e"])] + [C[i]["duration"]]
    for a, b in zip(e[::2], e[1::2]):
        if b - a > 2 and (b - a) - sum(max(0, min(b, y) - max(a, x)) for x, y in quiet) > 1.5: holes.append(f"{i} from {a:.1f} to {b:.1f} s")
if holes: print("SOUND BUT NO WORDS, listen to each alone with whisper_transcribe.py --piece <clip>:<from>-<to>, then run this again:", "; ".join(holes[:12]) + (f" and {len(holes) - 12} more" if len(holes) > 12 else ""))
print("Loud but no words (listen again alone):", ", ".join(i for i in C if S[i] == "no words" and C[i]["meanDb"] > -40) or "none")
sys.exit(1 if missing or any(v.startswith("NOT") for v in S.values()) else 0)
