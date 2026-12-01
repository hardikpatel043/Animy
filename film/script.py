"""Approved script + word timing.

Until the voiceover is uploaded, word times are estimated in proportion to
word length with punctuation pauses, paced at ~3.5 words/s.  When the
recording arrives, `load_alignment()` replaces these with measured times.
"""
import json
import os
import re

TITLE = "He Lost All Ten Heads for One Stolen Queen"

LINES = [
    "A ten-headed king is stealing a queen out of the sky.",
    "She rips off her jewels and lets them fall.",
    "An old vulture attacks. The king cuts off its wings.",
    "She is Sita.",
    "Her husband, Rama, is a prince exiled to the forest.",
    "Minutes ago, a golden deer lured him away.",
    "The deer was a demon in disguise.",
    "Rama wants one thing: his wife back.",
    "But the king, Ravana, has taken her to Lanka, an island across the sea.",
    "So Rama finds an army of monkeys.",
    "They have her fallen jewels.",
    "Their strongest, Hanuman, crosses the ocean in one leap.",
    "He finds Sita in a garden and shows her Rama's ring.",
    "The demons set his tail on fire.",
    "He uses it to burn their city.",
    "Back home, Ravana's brother begs him: give her back.",
    "Ravana throws him out.",
    "So the brother walks to Rama's side.",
    "The monkeys build a bridge across the sea, stone by stone.",
    "The war begins.",
    "Rama cuts off one of Ravana's heads.",
    "It grows back.",
    "He cuts again. It grows again.",
    "Then the brother whispers the secret:",
    "\"Strike the navel. His life is hidden there.\"",
    "One arrow.",
    "The king falls.",
    "Ten heads, and not one of them would listen.",
]

ALIGN = os.path.join(os.path.dirname(__file__), "..", "audio", "alignment.json")


def words():
    out = []
    for li, line in enumerate(LINES):
        for w in line.split():
            out.append((li, w))
    return out


def _syll(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    if not w:
        return 1
    v = re.findall(r"[aeiouy]+", w)
    n = len(v)
    if w.endswith("e") and n > 1 and not w.endswith("le"):
        n -= 1
    return max(1, n)


def estimate(start=0.25, speech=57.0):
    """Return list of dicts {w, line, t0, t1} with estimated times."""
    W = words()
    weights = []
    pauses = []
    for i, (li, w) in enumerate(W):
        weights.append(0.55 + 0.45 * _syll(w))
        p = 0.0
        if w.endswith((",",)):
            p = 0.16
        elif w.endswith((":",)):
            p = 0.28
        elif w.endswith((".", "\"", "?", "!")):
            p = 0.34
        nxt = W[i + 1][0] if i + 1 < len(W) else None
        if nxt is not None and nxt != li:
            p += 0.12
            if nxt == len(LINES) - 1:
                p += 0.5   # beat before the last line
        pauses.append(p)
    talk = speech - sum(pauses)
    k = talk / sum(weights)
    t = start
    out = []
    for (li, w), wt, p in zip(W, weights, pauses):
        d = wt * k
        out.append(dict(w=w, line=li, t0=round(t, 3), t1=round(t + d, 3)))
        t += d + p
    return out


def timing():
    if os.path.exists(ALIGN):
        with open(ALIGN) as f:
            return json.load(f)
    return estimate()


def word_index(line, nth=0):
    """Index of the nth word of a line."""
    idx = [i for i, (li, _) in enumerate(words()) if li == line]
    return idx[nth]


def find(line, token):
    """Index of first word in line that starts with token (case-insensitive)."""
    for i, (li, w) in enumerate(words()):
        if li == line and re.sub(r"[^a-z']", "", w.lower()).startswith(token.lower()):
            return i
    raise KeyError((line, token))


def captions(T=None):
    """Chunk the words into 1-3 word captions; return [(t0, t1, text)]."""
    T = T or timing()
    WEAK = {"a", "an", "the", "of", "to", "her", "his", "and", "in", "its", "their", "is", "one", "by", "on", "it", "so", "but", "then", "them"}
    chunks = []
    cur = []
    for i, x in enumerate(T):
        cur.append(i)
        w = x["w"]
        bare = re.sub(r"[^a-z]", "", w.lower())
        end = w.endswith((",", ".", ":", "\"", "?", "!"))
        nxt_line = i + 1 < len(T) and T[i + 1]["line"] != x["line"]
        text_len = sum(len(T[j]["w"]) for j in cur)
        if end or nxt_line:
            chunks.append(cur)
            cur = []
        elif len(cur) == 3 or (len(cur) == 2 and text_len > 11):
            if bare in WEAK and len(cur) > 1:
                chunks.append(cur[:-1])
                cur = [cur[-1]]
            else:
                chunks.append(cur)
                cur = []
    if cur:
        chunks.append(cur)
    out = []
    for k, c in enumerate(chunks):
        t0 = T[c[0]]["t0"]
        t1 = T[chunks[k + 1][0]]["t0"] if k + 1 < len(chunks) else T[c[-1]]["t1"] + 1.2
        t1 = min(t1, T[c[-1]]["t1"] + 0.9)
        text = " ".join(T[j]["w"] for j in c).replace("\"", "")
        out.append((t0, t1, text))
    return out
