#!/usr/bin/env python3
"""Transcribe every clip on this Mac with whisper.cpp. Nothing is uploaded.
Usage: whisper_transcribe.py <work_dir> [--lang hi] [--only 4117,4145] [--hint "..."] [--model <ggml file>]
Run intake.py first and transcripts.py after each pass. Run it in the background: 78 short clips took about three minutes.
Pass 1, no hint: every clip, closest to what was said. Writes listen/clip_<id>.json.
Pass 2, --hint: the talking clips again. Give it the script lines as captions should spell them, e.g. "Toh aap apne guest count...".
  It recovers doubtful clips and writes Hinglish in Latin letters. Writes listen/hint_<id>.json beside the first.
  Careful: it can lean towards the hint, or translate a line into English. Pass 1 decides which words were said.
Finds whisper-cli on the PATH, or uses WHISPER_CLI. Model: --model, WHISPER_MODEL, or the largest in ~/.cache/whisper-cpp/."""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
P = argparse.ArgumentParser(); P.add_argument("work"); P.add_argument("--lang", default="hi"); P.add_argument("--model"); P.add_argument("--only"); P.add_argument("--hint", default=""); A = P.parse_args()
work = os.path.abspath(os.path.expanduser(A.work)); exe = os.environ.get("WHISPER_CLI") or shutil.which("whisper-cli")
found = sorted(glob.glob(os.path.expanduser("~/.cache/whisper-cpp/ggml-*.bin")), key=os.path.getsize); model = A.model or os.environ.get("WHISPER_MODEL") or (found[-1] if found else None)
if not exe or not model: sys.exit("whisper is not set up: see references/setup.md, section Whisper")
if ".en" in os.path.basename(model) and A.lang != "en": sys.exit("this model only knows English; Hindi needs a multilingual one (no .en in the name)")
J = json.load(open(work + "/clips.json")); C = {c["id"]: c for c in J["clips"]}; only = A.only.split(",") if A.only else None
todo = [i for i, c in C.items() if c["audioTracks"] and (not only or i in only)]
kind = re.sub(r"-q\d.*$", "", os.path.basename(model)[5:-4]).replace("-", ".")      # ggml-large-v3-turbo.bin -> large.v3.turbo, picks the timing table
LAG = .08      # the precise timings run this much late, measured against Edits on 100 words

def words(raw, i):
    out = []
    for s in raw.get("transcription", []):
        ts = [t for t in s["tokens"] if not t["text"].startswith("[_")]; starts = [t for n, t in enumerate(ts) if n == 0 or t["text"].startswith(" ")]; parts = s["text"].split()
        if len(parts) != len(starts):      # odd spacing: share the segment out evenly
            a, b = s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000; at = [a + (b - a) * n / max(1, len(parts)) for n in range(len(parts))]
        else: at = [t["t_dtw"] / 100 - LAG if t.get("t_dtw", -1) >= 0 else t["offsets"]["from"] / 1000 for t in starts]
        out += [dict(text=w, start=max(0, x)) for w, x in zip(parts, at)]
    keep, note = [], False      # drop (music), [silence], *cough*
    for w in out:
        note = note or w["text"][0] in "([*"
        if not note: keep.append(w)
        if w["text"][-1] in ")]*": note = False
    # a word can't start in silence: move it to where the sound begins
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", f"{work}/audio/{i}.wav", "-af", "silencedetect=noise=-32dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True).stderr
    quiet = list(zip(map(float, re.findall(r"silence_start: (-?[\d.]+)", r)), map(float, re.findall(r"silence_end: (-?[\d.]+)", r))))
    d = C[i]["duration"]
    for n, w in enumerate(keep):
        room = keep[n + 1]["start"] if n + 1 < len(keep) else d
        for a, b in quiet:
            if a <= w["start"] < b - .03 and b < room + .3: w["start"] = b
    for n in range(1, len(keep)): keep[n]["start"] = max(keep[n]["start"], keep[n - 1]["start"] + .03)
    for n, w in enumerate(keep): w["start"] = round(min(w["start"], d), 3); w["end"] = round(min(keep[n + 1]["start"] if n + 1 < len(keep) else d, d), 3)
    return keep

def doubt(i, w):      # Whisper makes words up in near silence, and sometimes repeats itself
    t = [x["text"].strip(".,?!।") for x in w]
    loop = any(t[a:a + n] == t[a + n:a + 2 * n] == t[a + 2 * n:a + 3 * n] for n in (1, 2, 3, 4) for a in range(len(t) - 3 * n + 1))
    return "almost silent clip" if C[i]["meanDb"] < -45 else "repeats itself" if loop else ""

with tempfile.TemporaryDirectory() as tmp:
    def wav(i): subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"{work}/audio/{i}.wav", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", f"{tmp}/{i}.wav"], check=True)
    with ThreadPoolExecutor(6) as e: list(e.map(wav, todo))
    # one run for all files, so the model loads once
    r = subprocess.run([exe, "-m", model, "-l", A.lang, "-np", "-sns", "-nfa", "-dtw", kind, "-ojf", *(["--prompt", A.hint] if A.hint else ["-mc", "0"]), *[f"{tmp}/{i}.wav" for i in todo]], capture_output=True, text=True)   # -mc 0 stops repeats but also ignores the hint
    if r.returncode: sys.exit("whisper failed: " + r.stderr[-600:])
    for i in todo:
        w = words(json.load(open(f"{tmp}/{i}.wav.json", errors="replace")), i); d = doubt(i, w)
        json.dump(dict(ok=True, engine="whisper", doubt=d, words=w), open(f"{work}/listen/{'hint' if A.hint else 'clip'}_{i}.json", "w"), ensure_ascii=False)
        print(i, " ".join(x["text"] for x in w) or "(nothing)", f"  [DOUBTFUL: {d}]" if d else "")
