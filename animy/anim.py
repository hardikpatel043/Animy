"""Timing helpers: snapping springs, expression tracks, blinks, breathing."""
import math


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def spring(dt, freq=2.6, damp=7.0, over=0.24):
    """Snap 0 -> 1 in one frame, then settle with spring overshoot."""
    if dt < 0:
        return 0.0
    return 1.0 + over * math.exp(-damp * dt) * math.sin(2 * math.pi * freq * dt)


def keys(t, ks, freq=2.6, damp=7.0):
    """Piecewise snapping track: ks=[(t0, v0), (t1, v1)...]; each change snaps
    in one frame then settles with spring overshoot.  Values may be floats or
    tuples of floats."""
    i = 0
    for j in range(len(ks)):
        if t >= ks[j][0]:
            i = j
    if i == 0:
        return ks[0][1]
    a, b = ks[i - 1][1], ks[i][1]
    s = spring(t - ks[i][0], freq, damp)
    if isinstance(b, tuple):
        return tuple(p + (q - p) * s for p, q in zip(a, b))
    return a + (b - a) * s


def step(t, ks):
    """Discrete track (drawing variants): latest value at or before t."""
    v = ks[0][1]
    for tk, vk in ks:
        if t >= tk:
            v = vk
    return v


BLINKABLE = {"neutral", "calm", "resolve", "smug", "grief", "anger", "whisper", "joy"}


def face(t, ks, seed=0, period=2.3):
    """Expression track with automatic blinks on calm-ish faces."""
    name = step(t, ks)
    if name in BLINKABLE:
        ph = (t + seed * 0.37) % period
        if ph < 0.1:
            return "blink"
    return name


def breathe(t, rate=0.28, amp=0.012, seed=0):
    return 1.0 + amp * math.sin(2 * math.pi * rate * t + seed)


def wobble(t, amp=1.0, f=0.7, seed=0):
    return amp * (math.sin(2 * math.pi * f * t + seed) + 0.5 * math.sin(2 * math.pi * f * 2.3 * t + seed * 1.7))
