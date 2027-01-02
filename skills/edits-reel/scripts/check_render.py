#!/usr/bin/env python3
"""Check a finished picture-and-sound file before anyone sees it.
Usage: check_render.py <video.mp4> --sound sound.json | --no-voice  [--lang hi] [--scenes scenes.json] [--cut cut.json] [--like reference.mp4 ...] [--edits]
  sound   every spoken line must be clear in BOTH channels: Whisper hears each line from its source, then the same moment in each channel.
          The voice alone is lifted out of the mix, to catch a voice on one side only and speech where no line should be.
          --no-voice when nobody speaks. --edits for a mix exported from Edits, where a voice can be recorded in stereo: one-sided sound is then a note, not a fault.
  frames  <video>-sheet.jpg: the whole thing at 3 a second. <video>-cuts.jpg: 3 frames before and 4 after every cut. Look at both.
          Black or frozen moments, and single frames that match neither neighbour, such as a layer missing for one frame.
          Looked at one and it is meant to be there (a jolt, a fast time-lapse)? "known": [[6.4, 6.6, "steps in the time-lapse"]] in cut.json or scenes.json, a second long at most
  pace    shot lengths (scene changes only: a reveal inside a scene isn't counted), next to references if given. Ads made by AI tend to cut slower than people's; a story may hold as long as it has something to hold
Exit code 1 if something is broken. Passing means "not broken", never "good": taste is for the critic and the user."""
import argparse, array, difflib, hashlib, json, math, os, re, subprocess, sys, tempfile
P = argparse.ArgumentParser(); full = lambda p: os.path.abspath(os.path.expanduser(p)); P.add_argument("video", type=full); P.add_argument("--scenes", type=full); P.add_argument("--sound", type=full); P.add_argument("--lang", default="auto"); P.add_argument("--no-voice", action="store_true"); P.add_argument("--edits", action="store_true"); P.add_argument("--cut", type=full); P.add_argument("--like", type=full, nargs="*", default=[]); A = P.parse_args(); bad = []
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import sounds, tempo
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
known = [k for f in (A.cut, A.scenes) if f for k in json.load(open(f)).get("known", [])]; seen = set()
for k in known:
    if len(k) != 3 or not str(k[2]).strip() or not 0 <= k[1] - k[0] <= 1: sys.exit(f'"known" entry {k}: give [from, to, "what it is"], a second long at most')
for i in range(1, len(F) - 1):
    if min(D[i - 1], D[i]) > 4 and min(D[i - 1], D[i]) > 1.5 * diff(F[i - 1], F[i + 1]) + 3:
        why = next((n for n, k in enumerate(known) if k[0] - .02 <= i / fps <= k[1] + .02), None)
        if why is None: bad.append(f"one odd frame at {i / fps:.2f} s: it matches neither neighbour. Look at it; if a layer is missing, render again with PARALLEL=3. If it is meant to be there, list it in \"known\"")
        else: seen.add(why)
for n, k in enumerate(known): print(f"known, {k[0]} to {k[1]} s: {k[2]}" + ("" if n in seen else ". NOTHING ODD THERE NOW: the times may have moved, so take it out or correct it"))
if A.scenes:      # captions drawn by the engine must stay put while they are up
    D_ = json.load(open(A.scenes)); y = (D_.get("captionLook") or {}).get("y", D_.get("captionY", 1430)); band = subprocess.run(["ffmpeg", "-v", "error", "-i", A.video, "-vf", f"scale=1080:1920,crop=640:90:220:{y - 4},format=gray,sobel,scale=32:4:flags=area", "-f", "rawvideo", "-"], capture_output=True).stdout; edge = [sum(band[i:i + 128]) / 128 for i in range(0, len(band) - 127, 128)]; gone = []
    if (D_.get("captionLook") or {}).get("look", "strip" if D_.get("style") == "paper" else "plain") == "plain":
        for c in D_.get("captions", []):      # letters have hard edges. If they vanish, the edges drop at once and come back at once; a new shot behind them changes only once
            a = round(c["from"] * fps) + 1; e = edge[a:round(c["to"] * fps) - 1]; k = 1
            while k < len(e) - 1:
                z = k
                while z < len(e) and e[z] < e[k - 1] * .65 and e[k - 1] - e[z] > 6: z += 1
                if 0 < z - k <= 12 and z < len(e) and e[z] > max(e[k:z]) + .6 * (e[k - 1] - max(e[k:z])): gone += [(a + q) / fps for q in range(k, z)]
                k = max(z, k + 1)
    else:      # on a strip or box: the whole band changes at once and comes back
        g = subprocess.run(["ffmpeg", "-v", "error", "-i", A.video, "-vf", f"scale=1080:1920,crop=640:90:220:{y - 4},scale=64:9:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; g = [g[i:i + 576] for i in range(0, len(g) - 575, 576)]
        for c in D_.get("captions", []):
            a = round(c["from"] * fps) + 1; q = g[a:round(c["to"] * fps) - 1]
            if len(q) < 5: continue
            m = [sorted(k)[len(k) // 2] for k in zip(*q)]; e = [sum(abs(x - z) for x, z in zip(p, m)) / 576 for p in q]; mid = sorted(e)[len(e) // 2]; off = [v > 2.5 * mid + 14 for v in e]; k = 0
            while k < len(off):
                z = k
                while z < len(off) and off[z]: z += 1
                if 0 < z - k <= 12 and 0 < k and z < len(off) and min(abs(e[k] - e[k - 1]), abs(e[z - 1] - e[z])) > 10: gone += [(a + n) / fps for n in range(k, z)]
                k = max(z, k + 1)
    if gone: bad.append(f"captions flicker, first at {gone[0]:.2f} s ({len(gone)} pictures)")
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
            memo = os.path.expanduser("~/.cache/edits-reel/heard.json"); known = json.load(open(memo)) if os.path.exists(memo) else {}; src = lambda v: full(v["file"] if v["file"][0] in "~/" else os.path.join(os.path.dirname(A.sound), v["file"])); key = lambda v: "|".join(map(str, (src(v), int(os.path.getmtime(src(v))), v["in"], v["out"], v.get("speed", 1), A.lang)))
            def listen():      # every new recording in one run, so the model loads once
                new = [n for n in names if not os.path.exists(f"{t}/{n}.wav.txt")]
                W = subprocess.run(["whisper-cli", "-m", model, "-l", A.lang, "-mc", "0", "-np", "-nt", "-otxt", *[f"{t}/{n}.wav" for n in new]], capture_output=True) if new else None
                return "" if not new or not W.returncode and all(os.path.exists(f"{t}/{n}.wav.txt") for n in new) else (W.stderr.decode(errors="replace").strip()[-200:] or "no reason given")
            read = lambda n: clean(open(f"{t}/{n}.wav.txt", errors="replace").read()) if os.path.exists(f"{t}/{n}.wav.txt") else []; low = []; unsure = []; length = lambda v: (v["out"] - v["in"]) / v.get("speed", 1); match = lambda a, b: difflib.SequenceMatcher(None, sounds(a), sounds(b), autojunk=False).ratio()
            if not V: print("no spoken lines listed: checking only for voices that shouldn't be there")
            for n, v in enumerate(V):
                if key(v) not in known: cut(f"{n}_want", src(v), v["in"], v["out"] - v["in"], tempo(v.get('speed', 1)))
                for c, side in enumerate(("left", "right")): cut(f"{n}_{side}", A.video, v["at"] - .05, length(v) + .1, f"pan=mono|c0=c{c}")
            err = listen(); want = {}
            if err: bad.append("sound NOT checked: Whisper failed. " + err); V = []
            for n, v in enumerate(V):
                want[n] = known.get(key(v)) or read(f"{n}_want")
                if want[n]: known[key(v)] = want[n]
            if V: os.makedirs(os.path.dirname(memo), exist_ok=True); json.dump(dict(list(known.items())[-600:]), open(memo, "w"), ensure_ascii=False)
            stutter = lambda w: not w or len(w) > 3 and len(set(w)) < len(w) * .72      # the listener itself trips on this line
            weak = [(n, c, side) for n, v in enumerate(V) if not stutter(want[n]) for c, side in enumerate(("left", "right")) if match(want[n], read(f"{n}_{side}")) < .8]
            for n, c, side in weak: cut(f"{n}_{side}b", A.video, V[n]["at"] - .3, length(V[n]) + .35, f"pan=mono|c0=c{c}")
            if weak: listen()
            for n, v in enumerate(V):
                if stutter(want[n]): unsure.append(f"line {n + 1} at {v['at']:.1f} s"); continue
                for side in ("left", "right"):
                    r, got = max((match(want[n], g), g) for g in (read(f"{n}_{side}"), read(f"{n}_{side}b"))); low.append(r)
                    if r < .72: bad.append(f"line {n + 1} at {v['at']:.1f} s is not clear in the {side} channel ({r * 100:.0f}%). Said: {' '.join(want[n])} | Heard: {' '.join(got) or 'nothing'}")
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
                gap = [b - a if max(a, b) > -35 and any(p - .3 <= i / 10 <= z + .4 for p, z in said) else None for i, (a, b) in enumerate(zip(mid, side))]; odd = []      # judged over 0.8 s at a time: in good mixes the worst stretch was -24, with one voice over another in one ear -13 or more
                for i in range(len(gap) - 7):
                    w = sorted(g for g in gap[i:i + 8] if g is not None)
                    if len(w) >= 5 and w[len(w) // 2] > -18: odd.append(i / 10)
                if odd:
                    ends = [x for x, y in zip(odd, odd[1:] + [1e9]) if y - x > 1]; starts = [x for x, y in zip(odd, [-1e9] + odd) if x - y > 1]; m = "a voice is stronger on one side, from " + ", ".join(f"{a:.1f} to {b + .8:.1f} s" for a, b in list(zip(starts, ends))[:4]) + ": two lines may be over each other in one ear"
                    print("note: " + m) if A.edits else bad.append(m)
                line = [(v["at"], v["at"] + (v["out"] - v["in"]) / v.get("speed", 1)) for v in S.get("voice", []) + S.get("natural", [])]; out = [i / 10 for i, (a, b) in enumerate(zip(mid, side)) if max(a, b) > -38 and not any(p - .25 <= i / 10 <= z + .35 for p, z in line)]; run = []
                for x in out + [1e9]:
                    if run and x - run[-1] > .7:
                        if len(run) >= 5: bad.append(f"speech where there is no line, {run[0]:.1f} to {run[-1]:.1f} s: a repeated line, crew talk, or a line missing from sound.json")
                        run = []
                    run.append(x)
elif not A.no_voice: bad.append("sound NOT checked: give --sound sound.json, or --no-voice if nobody speaks")
print("\n".join("PROBLEM  " + b for b in bad) if bad else "Nothing broken."); sys.exit(bool(bad))
