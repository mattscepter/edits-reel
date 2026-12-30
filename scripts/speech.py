"""How words sound, whatever script they are written in. And one way to change speed. Shared by the other scripts."""
import re
# Whisper may write one word as "guest" or "\u0917\u0947\u0938\u094d\u091f", so compare how words sound: consonants only, similar ones merged.
HI = dict(zip("\u0915\u0916\u0917\u0918\u0919\u091a\u091b\u091c\u091d\u091e\u091f\u0920\u0921\u0922\u0923\u0924\u0925\u0926\u0927\u0928\u092a\u092b\u092c\u092d\u092e\u092f\u0930\u0932\u0935\u0936\u0937\u0938\u0939\u0902\u0901", "KKKKNKKKKNTTTTNTTTTNPPPPMYRLVSSSHNN")); LA = dict(zip("ckgqjxtdpbfmnrlvwszy", "KKKKKSTTPPPMNRLVVSSY"))
def sounds(words):
    words = [w if any("\u0900" <= c <= "\u097f" for c in w) else w.replace("tch", "k").replace("ch", "k").replace("x", "ks").replace("tion", "sn").replace("sh", "s") for w in words]
    s = "".join((HI if any("\u0900" <= c <= "\u097f" for c in w) else LA).get(c, "") for w in words for c in w); s = re.sub("[YH]", "", s); return re.sub(r"(.)\1+", r"\1", s)
def tempo(k):      # ffmpeg's atempo stops at half speed, so go in steps
    out = []
    while k < .5: out.append("atempo=0.5"); k /= .5
    return ",".join(out + [f"atempo={k:g}"])
