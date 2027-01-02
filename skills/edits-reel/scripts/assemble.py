#!/usr/bin/env python3
"""Put voice, music and effects under a picture from the scene engine.
Usage: assemble.py <picture.mp4> <sound.json> <out.mp4>
sound.json: {"voice":[{"file":"~/.../4096.MP4","in":0.95,"out":3.65,"at":1.214,"speed":1.0}],
             "music":{"file":"track.wav","start":0,"db":-4}, "sfx":"sfx_track.wav", "fadeOut":0.43,
             "natural":[{"file":"~/.../run.MP4","in":3,"out":9,"at":0,"level":0.8}]}      natural sound: breath, street, sizzle
Natural clips keep their loudness relative to each other, so a quiet stair stays quieter than a party. "evenNatural": true levels them instead.
"loudness" is the target for the whole reel: -14, or -18 when there is only natural sound.
Voice and natural are written for you by coverage.py --sound.
Voice comes from the camera files, every line is brought to the same level, and sits in the middle of both channels. Music dips just before each line, not after, or the first word is lost. Effects dip too.
Prints how far the voice stands above everything else; aim for 6 dB or more on most half-seconds. Then run check_render.py."""
import array, json, math, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speech import tempo
if len(sys.argv) != 4: sys.exit(__doc__)
full = lambda p: os.path.abspath(os.path.expanduser(p)); pic, sj, out = map(full, sys.argv[1:]); S = json.load(open(sj)); here = lambda p: full(p if p[0] in "~/" else os.path.join(os.path.dirname(sj), p))
def ff(*a): r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", *a], capture_output=True, text=True); return r.stderr if r.returncode == 0 else sys.exit(r.stderr[-900:])
T = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", pic]).decode().strip().strip(",")); F = "aformat=channel_layouts=stereo:sample_rates=48000"
end = -1
for v in sorted(S.get("voice", []), key=lambda v: v["at"]):
    if v["at"] < end - .02: sys.exit(f"voice lines overlap at {v['at']} s: the one before runs to {end:.2f} s")
    end = v["at"] + (v["out"] - v["in"]) / v.get("speed", 1)
if os.path.exists(out) and os.path.samefile(pic, out): sys.exit("the output would overwrite the picture file")
def rms(f, h=8000):
    x = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout); return [20 * math.log10(max(1, math.sqrt(sum(v * v for v in x[i:i + h]) / h)) / 32768) for i in range(0, len(x) - h, h)]
with tempfile.TemporaryDirectory() as t:
    a = ["-f", "lavfi", "-t", f"{T}", "-i", "anullsrc=r=48000:cl=mono"]; f = []; V = S.get("voice", [])
    for n, v in enumerate(V):      # each line to plain mono first: some cameras leave the channel layout unnamed, and a delay then moves only one side
        ff("-ss", str(v["in"]), "-t", str(v["out"] - v["in"]), "-i", here(v["file"]), "-vn", "-ac", "1", "-ar", "48000", "-af", f"highpass=f=90,dynaudnorm=f=200:g=9:m=8:p=0.8,{tempo(v.get('speed', 1))}", f"{t}/v{n}.wav"); loud = sorted(rms(f"{t}/v{n}.wav", 1600))[-max(1, int((v["out"] - v["in"]) * 10 * .6)):]; gain = max(-8, min(14, -15 - sum(loud) / len(loud))); print(f"line {n + 1} at {v['at']} s: {gain:+.1f} dB"); d = (v["out"] - v["in"]) / v.get("speed", 1); a += ["-i", f"{t}/v{n}.wav"]
        f.append(f"[{n + 1}]volume={gain:.1f}dB,alimiter=limit=0.85:level=disabled,afade=t=in:d=0.03,afade=t=out:st={d - .08:.3f}:d=0.08,adelay={round(v['at'] * 1000)}:all=1[v{n}]")
    ff(*a, "-filter_complex", ";".join(f + ["[0]" + "".join(f"[v{n}]" for n in range(len(V))) + f"amix={len(V) + 1}:normalize=0:duration=first,pan=stereo|c0=c0|c1=c0[o]"]), "-map", "[o]", t + "/voice.wav")
    N = S.get("natural", []); na = ["-f", "lavfi", "-t", f"{T}", "-i", "anullsrc=r=48000:cl=stereo"]; nf = []
    for n, v in enumerate(N):
        ff("-ss", str(v["in"]), "-t", str(v["out"] - v["in"]), "-i", here(v["file"]), "-vn", "-ac", "2", "-ar", "48000", "-af", f"highpass=f=70,{tempo(v.get('speed', 1))}", f"{t}/n{n}.wav"); d = (v["out"] - v["in"]) / v.get("speed", 1); na += ["-i", f"{t}/n{n}.wav"]; v["peak"] = max(rms(f"{t}/n{n}.wav", 1600) or [-60])
    for n, v in enumerate(N):
        peak = v["peak"] if S.get("evenNatural") else max(q["peak"] for q in N); d = (v["out"] - v["in"]) / v.get("speed", 1)
        if v["peak"] < -50: print(f"natural sound {n + 1} at {v['at']:.1f} s is nearly silent: boosting it brings up hiss")
        nf.append(f"[{n + 1}]volume={min(24, -16 - peak):.1f}dB,volume={v.get('level', 1)},afade=t=in:d=0.12,afade=t=out:st={max(0, d - .15):.3f}:d=0.15,adelay={round(v['at'] * 1000)}:all=1[n{n}]")
    ff(*na, "-filter_complex", ";".join(nf + ["[0]" + "".join(f"[n{n}]" for n in range(len(N))) + f"amix={len(N) + 1}:normalize=0:duration=first[o]"]), "-map", "[o]", t + "/nat.wav")
    m = S.get("music"); inp = ["-i", t + "/voice.wav"] + (["-ss", str(m.get("start", 0)), "-i", here(m["file"])] if m else ["-f", "lavfi", "-i", "anullsrc"]) + (["-i", here(S["sfx"])] if S.get("sfx") else ["-f", "lavfi", "-i", "anullsrc"]) + ["-i", t + "/nat.wav"]
    ff(*inp, "-filter_complex", f"[0]asplit[k0][j];[k0]atrim=start=0.2,asetpts=PTS-STARTPTS,apad,atrim=end={T}[k];[1]{F},apad,atrim=end={T},volume={m.get('db', -4) if m else 0}dB[m];[m][k]sidechaincompress=threshold=0.04:ratio=2.8:attack=60:release=350[a];[2]{F},apad,atrim=end={T}[s0];[s0][3]amix=2:normalize=0:duration=first[s];[s][j]sidechaincompress=threshold=0.05:ratio=2.5:attack=5:release=120[b];[a][b]amix=2:normalize=0,atrim=end={T}[o]", "-map", "[o]", t + "/bed.wav")
    fo = S.get("fadeOut", .43); ff("-i", t + "/voice.wav", "-i", t + "/bed.wav", "-filter_complex", f"amix=2:normalize=0,afade=t=out:st={T - fo:.3f}:d={fo},alimiter=limit=0.8:level=disabled[o]", "-map", "[o]", t + "/mix.wav")
    lufs = lambda p: float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ff("-i", p, "-af", "ebur128", "-f", "null", "-"))[-1])
    ff("-i", pic, "-i", t + "/mix.wav", "-map", "0:v", "-map", "1:a", "-af", f"volume={min(26, S.get('loudness', -14 if V or m else -18) - lufs(t + '/mix.wav')):.2f}dB,alimiter=limit=0.8:level=disabled", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{T}", "-movflags", "+faststart", out)
    v, b = rms(t + "/voice.wav"), rms(t + "/bed.wav"); gap = [round(p - q) for p, q in zip(v, b) if p > -45]; print(f"{out}: {T:.2f} s, {lufs(out):.1f} LUFS")
    if gap: print("voice above music and effects, each half-second (dB):", *gap); low = sum(g < 6 for g in gap); print(f"{low} of {len(gap)} are under 6 dB" + (": lower the music, or move an effect off a word" if low > len(gap) * .25 else ""))
