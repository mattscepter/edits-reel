#!/usr/bin/env python3
"""Check a finished picture-and-sound file before anyone sees it.
Usage: check_render.py <video.mp4> --sound sound.json | --no-voice  [--lang hi] [--scenes scenes.json] [--cut cut.json] [--like reference.mp4 ...] [--edits]
  sound   every spoken line must be clear in BOTH channels: Whisper hears each line from its source, then the same moment in each channel.
          The voice alone is lifted out of the mix, to catch a voice on one side only and speech where no line should be.
          --no-voice when nobody speaks. --edits for a mix exported from Edits, where a voice can be recorded in stereo: one-sided sound is then a note, not a fault.
  frames  <video>-sheet.jpg: the whole thing at 3 a second. <video>-cuts.jpg: 3 frames before and 4 after every cut. Look at both.
          Black or frozen moments, and single frames that match neither neighbour, such as a layer missing for one frame
  pace    shot lengths (scene changes only: a reveal inside a scene isn't counted), next to references if given. Ads made by AI tend to cut slower than people's; a story may hold as long as it has something to hold
Exit code 1 if something is broken. Passing means "not broken", never "good": taste is for the critic and the user."""
import argparse, array, difflib, hashlib, json, math, os, re, subprocess, sys, tempfile
P = argparse.ArgumentParser(); full = lambda p: os.path.abspath(os.path.expanduser(p)); P.add_argument("video", type=full); P.add_argument("--scenes", type=full); P.add_argument("--sound", type=full); P.add_argument("--lang", default="auto"); P.add_argument("--no-voice", action="store_true"); P.add_argument("--edits", action="store_true"); P.add_argument("--cut", type=full); P.add_argument("--like", type=full, nargs="*", default=[]); A = P.parse_args(); bad = []
# Whisper may write one word as "guest" or "\u0917\u0947\u0938\u094d\u091f", so compare how words sound: consonants only, similar ones merged.
HI = dict(zip("\u0915\u0916\u0917\u0918\u0919\u091a\u091b\u091c\u091d\u091e\u091f\u0920\u0921\u0922\u0923\u0924\u0925\u0926\u0927\u0928\u092a\u092b\u092c\u092d\u092e\u092f\u0930\u0932\u0935\u0936\u0937\u0938\u0939\u0902\u0901", "KKKKNKKKKNTTTTNTTTTNPPPPMYRLVSSSHNN")); LA = dict(zip("ckgqjxtdpbfmnrlvwszy", "KKKKKSTTPPPMNRLVVSSY"))
def sounds(words):
    s = "".join((HI if any("\u0900" <= c <= "\u097f" for c in w) else LA).get(c, "") for w in words for c in w); s = re.sub("[YH]", "", s); return re.sub(r"(.)\1+", r"\1", s)
def ff(*a): r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", *a], capture_output=True, text=True); return r.stderr if r.returncode == 0 else sys.exit(r.stderr[-700:])
probe = lambda f, s, e: subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", e, "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip().strip(",")
T = float(probe(A.video, "v", "stream=duration")); num, den = probe(A.video, "v", "stream=avg_frame_rate").split("/"); fps = int(num) / int(den)
def found(f): return [float(t) for t in re.findall(r"pts_time:([\d.]+)", ff("-i", f, "-an", "-vf", "scale=270:-2,select='gt(scene,0.28)',showinfo", "-f", "null", "-"))]
def shots(cuts, end): e = [0] + [c for c in cuts if .1 < c < end - .1] + [end]; return [b - a for a, b in zip(e, e[1:])]
cuts = [s["from"] for s in json.load(open(A.scenes))["scenes"]][1:] if A.scenes else found(A.video)
log = ff("-i", A.video, "-an", "-vf", "blackdetect=d=0.03,freezedetect=n=-60dB:d=0.5", "-f", "null", "-")
holds = []; t = 0
if A.cut:
    for s in json.load(open(A.cut))["shots"]: d = (s["out"] - s["in"]) / s.get("speed", 1); holds += [(t + d - .3, t + d + s["hold"])] if s.get("hold") else []; t += d + s.get("hold", 0)
if A.scenes: holds += [tuple(q) for q in json.load(open(A.scenes)).get("holds", [])]      # planned still moments: [[from, to], ...]
for k, name in (("black_start", "black frame"), ("freeze_start", "picture freezes")):
    for t in map(float, re.findall(k + r": ?([\d.]+)", log)):
        if not (k[0] == "f" and any(a <= t <= b for a, b in holds)): bad.append(f"{name} at {t:.2f} s" + (" (if it is meant to hold, say so: hold in cut.json, or holds in scenes.json)" if k[0] == "f" else ""))
n = 54 * 96; raw = subprocess.run(["ffmpeg", "-v", "error", "-i", A.video, "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; F = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]; diff = lambda a, b: sum(abs(x - y) for x, y in zip(a, b)) / n; D = [diff(a, b) for a, b in zip(F, F[1:])]
for i in range(1, len(F) - 1):
    if min(D[i - 1], D[i]) > 4 and min(D[i - 1], D[i]) > 1.5 * diff(F[i - 1], F[i + 1]) + 3: bad.append(f"one odd frame at {i / fps:.2f} s: it matches neither neighbour. Look at it; if a layer is missing, render again with PARALLEL=3")
whole = os.path.splitext(A.video)[0] + "-sheet.jpg"; many = max(1, round(T * 3)); ff("-i", A.video, "-an", "-vf", f"fps=3,scale=180:-2,tile={min(12, many)}x{-(-many // 12)}:padding=4", "-frames:v", "1", "-update", "1", whole); print("look at", whole)
if cuts:
    rows = len(cuts); sel = "+".join(f"between(n,{round(c * fps) - 3},{round(c * fps) + 3})" for c in cuts); sheet = os.path.splitext(A.video)[0] + "-cuts.jpg"
    ff("-i", A.video, "-an", "-vf", f"select='{sel}',scale=200:-2,tile={14 if rows > 1 else 7}x{(rows + 1) // 2}:padding=4", "-fps_mode", "vfr", "-frames:v", "1", "-update", "1", sheet); print("look at", sheet)
s = shots(cuts, T); print(f"pace: {len(s)} shots in {T:.1f} s, average {T / len(s):.1f} s, longest {max(s):.1f} s")
for f in A.like: t = float(probe(f, "v", "stream=duration")); r = shots(found(f), t); print(f"      {os.path.basename(f)}: average {t / len(r):.1f} s, longest {max(r):.1f} s")
if A.sound:
    S = json.load(open(A.sound)); model = os.path.expanduser("~/.cache/whisper-cpp/ggml-large-v3-turbo.bin"); clean = lambda t: re.sub(r"[^\w\u0900-\u097F]+", " ", t.lower()).split()
    if not os.path.exists(model): bad.append("sound NOT checked: Whisper is missing (references/setup.md)")
    else:
        with tempfile.TemporaryDirectory() as t:      # every line alone from its source, then the same moment in each channel; one run, so the model loads once
            V = sorted(S.get("voice", []), key=lambda v: v["at"]); names = []
            def cut(name, src, start, dur, af): ff("-ss", f"{max(0, start):.3f}", "-t", f"{dur:.3f}", "-i", src, "-vn", "-af", af + ",apad=pad_dur=0.8", "-ac", "1", "-ar", "16000", f"{t}/{name}.wav"); names.append(name)
            for n, v in enumerate(V):
                f = v["file"]; k = v.get("speed", 1); d = (v["out"] - v["in"]) / k; cut(f"{n}_want", full(f if f[0] in "~/" else os.path.join(os.path.dirname(A.sound), f)), v["in"], v["out"] - v["in"], f"atempo={k}")
                for c, side in enumerate(("left", "right")): [cut(f"{n}_{side}{q}", A.video, v["at"] - lead, d + lead + .05, f"pan=mono|c0=c{c}") for q, lead in (("", .05), ("b", .3))]
            if not V: print("no spoken lines listed: checking only for voices that shouldn't be there")
            W = subprocess.run(["true"] if not V else ["whisper-cli", "-m", model, "-l", A.lang, "-mc", "0", "-np", "-nt", "-otxt", *[f"{t}/{n}.wav" for n in names]], capture_output=True)
            if W.returncode or any(not os.path.exists(f"{t}/{n}.wav.txt") for n in names): bad.append("sound NOT checked: Whisper failed. " + W.stderr.decode(errors="replace").strip()[-200:]); V = []
            read = lambda n: clean(open(f"{t}/{n}.wav.txt", errors="replace").read()) if os.path.exists(f"{t}/{n}.wav.txt") else []; low = []; unsure = []
            for n, v in enumerate(V):
                want = read(f"{n}_want")
                if not want or len(want) > 3 and len(set(want)) < len(want) * .72: unsure.append(f"line {n + 1} at {v['at']:.1f} s"); continue      # the listener itself stutters on this one
                for side in ("left", "right"):
                    r, got = max((difflib.SequenceMatcher(None, sounds(want), sounds(g), autojunk=False).ratio(), g) for g in (read(f"{n}_{side}"), read(f"{n}_{side}b"))); low.append(r)
                    if r < .72: bad.append(f"line {n + 1} at {v['at']:.1f} s is not clear in the {side} channel ({r * 100:.0f}%). Said: {' '.join(want)} | Heard: {' '.join(got) or 'nothing'}")
            if V and not low: bad.append("sound NOT checked: Whisper heard no words in any line. Is --lang right?")
            if unsure: print("could not check by listening, play these yourself: " + "; ".join(unsure))
            if low: print(f"sound: {len(V)} lines checked in each channel, average match {sum(low) / len(low) * 100:.0f}%, weakest {min(low) * 100:.0f}%")
            # the voice on its own
            tool = os.path.expanduser("~/.cache/edits-reel/voice_only-") + hashlib.md5(open(os.path.dirname(os.path.abspath(__file__)) + "/voice_only.swift", "rb").read()).hexdigest()[:8]
            if not os.path.exists(tool): os.makedirs(os.path.dirname(tool), exist_ok=True); subprocess.run(["swiftc", "-O", "-suppress-warnings", os.path.dirname(os.path.abspath(__file__)) + "/voice_only.swift", "-o", tool], capture_output=True)
            ff("-i", A.video, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_f32le", t + "/all.wav")
            if not os.path.exists(tool) or subprocess.run([tool, t + "/all.wav", t + "/only.wav"], capture_output=True).returncode: bad.append("extra voices NOT checked: could not separate the voice (needs swiftc and macOS 13 or later)")
            else:
                def level(af): x = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.0764", "-i", t + "/only.wav", "-af", af, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout); return [20 * math.log10(max(1, math.sqrt(sum(v * v for v in x[i:i + 1600]) / 1600)) / 32768) for i in range(0, len(x) - 1600, 1600)]
                mid, side = level("pan=mono|c0=0.5*c0+0.5*c1"), level("pan=mono|c0=0.5*c0-0.5*c1"); said = [(v["at"], v["at"] + (v["out"] - v["in"]) / v.get("speed", 1)) for v in S.get("voice", [])]      # natural sound may well come from one side; a spoken line may not
                gap = [(b - a, i / 10) for i, (a, b) in enumerate(zip(mid, side)) if max(a, b) > -35 and any(p - .3 <= i / 10 <= z + .4 for p, z in said)]; q = sorted(g for g, _ in gap)
                if q and q[int(len(q) * .9)] > -18:
                    worst = max(gap)[1]; m = f"a voice is stronger on one side, most at {worst:.1f} s: two lines may be over each other in one ear"
                    print("note: " + m) if A.edits else bad.append(m)
                line = [(v["at"], v["at"] + (v["out"] - v["in"]) / v.get("speed", 1)) for v in S.get("voice", []) + S.get("natural", [])]; out = [i / 10 for i, (a, b) in enumerate(zip(mid, side)) if max(a, b) > -38 and not any(p - .25 <= i / 10 <= z + .35 for p, z in line)]; run = []
                for x in out + [1e9]:
                    if run and x - run[-1] > .7:
                        if len(run) >= 5: bad.append(f"speech where there is no line, {run[0]:.1f} to {run[-1]:.1f} s: a repeated line, crew talk, or a line missing from sound.json")
                        run = []
                    run.append(x)
elif not A.no_voice: bad.append("sound NOT checked: give --sound sound.json, or --no-voice if nobody speaks")
print("\n".join("PROBLEM  " + b for b in bad) if bad else "Nothing broken."); sys.exit(bool(bad))
