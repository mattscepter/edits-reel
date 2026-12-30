"""HDR phone footage (HLG or PQ, most iPhones) into normal colour. Read as it is, it comes out flat and greenish. Used by intake.py, picture.py and cutouts.py.
Done by the Mac's video chip while the clip is read: full size, every frame, no extra files. Within about 2 levels of 255 of Apple's own converter. The last step only corrects the label, which the chip leaves as HDR."""
import functools, subprocess
HDR = ("arib-std-b67", "smpte2084")
@functools.lru_cache(None)
def able(): return " scale_vt " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
def transfer(f): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip().strip(",")
def unlabelled(f): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_space", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip(" ,\n") in ("", "unknown")      # stock clips and screen recordings: ffmpeg would guess the old TV standard and shift the colours
def converts(t): return t in HDR and able()
def sdr(t):      # t: the clip's transfer. Gives what goes before -i, and what goes first in -vf. Both empty for normal clips
    return (["-init_hw_device", "videotoolbox=vt", "-filter_hw_device", "vt"], "format=p010le,hwupload,scale_vt=color_matrix=bt709:color_primaries=bt709:color_transfer=bt709,hwdownload,format=p010le,setparams=colorspace=bt709,") if converts(t) else ([], "")
