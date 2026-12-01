"""Time every script word against the recorded voiceover (faster-whisper),
then write audio/alignment.json for film.script.timing().

usage: python3 tools/align.py path/to/voiceover.(wav|mp3|m4a)
"""
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from film import script as SC


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main(path):
    from faster_whisper import WhisperModel
    m = WhisperModel("base.en", device="cpu", compute_type="int8")
    prompt = " ".join(SC.LINES)
    segs, info = m.transcribe(path, word_timestamps=True, initial_prompt=prompt, vad_filter=False)
    heard = []
    for s in segs:
        for w in s.words:
            for piece in w.word.strip().replace("-", " ").split():
                heard.append((norm(piece), w.start, w.end))
    W = SC.words()
    # script words; hyphenated words map to their first piece
    script = [norm(w.replace("-", " ").split()[0]) for _, w in W]
    sm = difflib.SequenceMatcher(a=script, b=[h[0] for h in heard], autojunk=False)
    times = [None] * len(W)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (heard[b + k][1], heard[b + k][2])
    # interpolate words whisper missed, in proportion to word length
    known = [i for i, t in enumerate(times) if t]
    if not known:
        raise SystemExit("no words matched - is this the right recording?")
    for i in range(len(W)):
        if times[i]:
            continue
        lo = max([k for k in known if k < i], default=None)
        hi = min([k for k in known if k > i], default=None)
        t0 = times[lo][1] if lo is not None else 0.0
        t1 = times[hi][0] if hi is not None else t0 + 0.3 * (i - (lo or 0))
        span = list(range((lo + 1) if lo is not None else 0, hi if hi is not None else len(W)))
        lens = [len(W[j][1]) for j in span]
        tot = sum(lens) or 1
        acc = t0
        for j, L in zip(span, lens):
            d = (t1 - t0) * L / tot
            if not times[j]:
                times[j] = (acc, acc + d * 0.9)
            acc += d
    out = [dict(w=w, line=li, t0=round(t[0], 3), t1=round(t[1], 3)) for (li, w), t in zip(W, times)]
    matched = sum(n for _, _, n in sm.get_matching_blocks())
    os.makedirs(os.path.dirname(SC.ALIGN), exist_ok=True)
    with open(SC.ALIGN, "w") as f:
        json.dump(out, f, indent=1)
    print(f"matched {matched}/{len(W)} words by ear; audio ends {out[-1]['t1']:.2f}s; wrote {SC.ALIGN}")


if __name__ == "__main__":
    main(sys.argv[1])
