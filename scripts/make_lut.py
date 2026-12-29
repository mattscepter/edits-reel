#!/usr/bin/env python3
"""Turn an ffmpeg colour filter into a .cube file for Edits.
Usage: make_lut.py <name> "<ffmpeg filter>" <out.cube>
Example filter: colorchannelmixer=rr=0.95:gg=1.01:bb=1.09,curves=all='0/0 0.25/0.235 0.6/0.64 1/1',eq=saturation=1.08"""
import array, subprocess, sys
name, vf, out = sys.argv[1:4]; N = 33
a = array.array("H", (round(v * 65535 / (N - 1)) for b in range(N) for g in range(N) for r in range(N) for v in (r, g, b)))
r = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{N * N}x{N}", "-i", "-", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], input=a.tobytes(), capture_output=True)
if r.returncode: sys.exit(r.stderr.decode())
o = array.array("H"); o.frombytes(r.stdout); assert len(o) == 3 * N ** 3
with open(out, "w") as f:
    f.write(f'TITLE "{name}"\nLUT_3D_SIZE {N}\n')
    for i in range(0, len(o), 3): f.write("%.6f %.6f %.6f\n" % tuple(v / 65535 for v in o[i:i + 3]))
print(out)
