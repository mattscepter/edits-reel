#!/usr/bin/env python3
"""Check everything the edits-reel workflow needs. Read-only: installs nothing, prints no keys.
Projects live in ~/Reels, or wherever REELS_HOME or the 'Projects folder:' line in ~/.config/edits-reel/local.md says.
Usage: check_setup.py      Exit code 1 if something required is missing. How to fix each line: references/setup.md"""
import glob, os, platform, re, shutil, subprocess, sys
H = os.path.expanduser; L = H("~/.config/edits-reel/local.md")
set_in = re.search(r"^Projects folder:\s*(.+?)\s*$", open(L).read(), re.M) if os.path.exists(L) else None
V = os.path.abspath(H(os.environ.get("REELS_HOME") or (set_in and set_in[1]) or "~/Reels")); G = V + "/graphics-engine"; rows = []
def out(*c):
    try: r = subprocess.run(c, capture_output=True, text=True, timeout=20); return r.stdout + r.stderr
    except Exception: return ""
def add(need, name, good, info): rows.append((need, name, bool(good), info))
def ver(cmd, *a): return (re.search(r"\d+(\.\d+)+", out(cmd, *a)) or [""])[0] if shutil.which(cmd) else ""
R, O = "required", "optional"
add(R, "Mac with Apple silicon", platform.machine() == "arm64", platform.mac_ver()[0])
add(R, "Homebrew", shutil.which("brew"), ver("brew", "--version"))
v = ver("ffmpeg", "-version"); f = out("ffmpeg", "-hide_banner", "-filters") if v else ""; e = out("ffmpeg", "-hide_banner", "-encoders") if v else ""
miss = [x for x in ("lut3d", "ebur128", "alimiter", "dynaudnorm", "silencedetect", "tpad") if f" {x} " not in f] + [x for x in ("libx264", "hevc_videotoolbox") if x not in e]
add(R, "ffmpeg with the parts used", v and not miss, v + (" lacks " + ", ".join(miss) if miss and v else ""))
add(O, "ffmpeg can convert HDR phone clips", " scale_vt " in f, "" if " scale_vt " in f else "without it iPhone HDR clips look flat; brew upgrade ffmpeg")
add(R, "Python 3.9 or later", sys.version_info >= (3, 9), platform.python_version())
try: import PIL; add(R, "Pillow", True, PIL.__version__)
except ImportError: add(R, "Pillow", False, "")
add(R, "Node 18 or later", int((ver("node", "-v") or "0").split(".")[0]) >= 18, ver("node", "-v"))
add(R, "Google Chrome", os.path.exists("/Applications/Google Chrome.app"), "renders the graphics")
ed = "/Applications/Edits.app"; add(R, "Edits app", os.path.exists(ed), out("defaults", "read", ed + "/Contents/Info", "CFBundleShortVersionString").strip() if os.path.exists(ed) else "")
run = any(l.startswith("Edits") for l in out("lsof", "-nP", "-iTCP", "-sTCP:LISTEN").splitlines())
add(R, "Edits automation is on", run, "listening" if run else "open Edits, then Settings > Automation")
add(R, "Graphics engine", os.path.exists(G + "/render.mjs"), G.replace(H("~"), "~"))
nm = G + "/node_modules"; ok = all(os.path.exists(f"{nm}/{m}") for m in ("remotion", "@remotion/renderer", "@remotion/bundler", "@remotion/google-fonts", "react"))
real = os.path.realpath(nm); add(R, "Graphics engine packages", ok, "" if real.startswith(os.path.realpath(G)) else "BORROWED from " + real.replace(H("~"), "~") + "; breaks if that project is deleted")
mine = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets/graphics-engine/"); read = lambda p: open(p).read() if os.path.exists(p) else ""
eng = ["scenes.mjs"] + ["src/scenes/" + n for n in ("Scenes.tsx", "kit.tsx", "index.tsx")]; same = all(read(mine + n) == read(f"{G}/{n}") for n in eng)
add(R, "Scene engine, same version as this skill", same, "" if same else "copy scenes.mjs and src/scenes from this skill's assets/graphics-engine, unless you changed them on purpose")
add(R, "Cut-outs (swiftc, macOS 14 or later)", shutil.which("swiftc") and int((platform.mac_ver()[0] or "0").split(".")[0]) >= 14, "xcode-select --install" if not shutil.which("swiftc") else "")
add(R, "uv", shutil.which("uv"), ver("uv", "--version")); add(R, "earshot (sound effects)", shutil.which("earshot") or os.path.exists(H("~/.local/bin/earshot")), "")
free = shutil.disk_usage(H("~")).free / 1e9; add(R, "Disk space (40 GB free)", free > 40, f"{free:.0f} GB free")
m = glob.glob(H("~/.cache/whisper-cpp/ggml-*.bin")); multi = [x for x in m if ".en" not in os.path.basename(x)]
add(R, "Whisper (transcribes on this Mac)", shutil.which("whisper-cli") and multi, "ready" if shutil.which("whisper-cli") and multi else ("no multilingual model" if shutil.which("whisper-cli") else "whisper-cli not installed"))
keys = {l.split("=")[0].strip() for l in open(V + "/.env") if "=" in l and l.split("=", 1)[1].strip()} if os.path.exists(V + "/.env") else set()
add(O, "PIXABAY_KEY (free stock clips)", "PIXABAY_KEY" in keys, "in " + V.replace(H("~"), "~") + "/.env"); add(O, "FAL_KEY (paid AI clips, only if asked)", "FAL_KEY" in keys, "in " + V.replace(H("~"), "~") + "/.env")
for need in (R, O):
    print(need.upper())
    for n, name, good, info in rows:
        if n == need: print(f"  {'ok     ' if good else 'MISSING'}  {name}" + (f"  ({info})" if info else ""))
print("\nClaude checks these itself: Edits tools in this session (mcp__edits__*), Google Drive connector if the footage is there.")
sys.exit(any(n == R and not g for n, _, g, _ in rows))
