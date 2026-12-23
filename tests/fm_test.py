#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 euskali
"""Twirl's four-sine sounds (S_FM), measured: tests/scripts/fm.txt played on the host (build/host/twirl.wav).

    sh tests/run_host.sh tests/scripts/fm.txt && python3 tests/fm_test.py

A key hit harder is brighter, not only louder. And a high note stays in tune with itself: next to nothing sounds under
its own pitch (half of it for MAGIC, whose bell is out of tune on purpose), as it would if its overtones went past what
44.1 kHz can hold and folded back."""
import array
import math
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FS = 44100
NAMES = ["PIANO", "BRASS", "SLAP", "CLOUD", "MAGIC"]


def part(x, t, n):
    a = int(t * FS / 1000)
    return x[a:a + n]


def weight(s):                  # how much of it is high: the size of its frame-to-frame steps over its own size
    return math.sqrt(sum((s[i] - s[i - 1]) ** 2 for i in range(1, len(s))) / max(sum(v * v for v in s), 1))


def level(s, hz):               # how strong one pitch is in it
    n, c = len(s), 2 * math.cos(2 * math.pi * hz / FS)
    s1 = s2 = 0.0
    for i, v in enumerate(s):
        s1, s2 = v * (0.5 - 0.5 * math.cos(2 * math.pi * i / (n - 1))) + c * s1 - s2, s1
    return math.sqrt(max(s1 * s1 + s2 * s2 - c * s1 * s2, 0.0)) * 4 / n


def main():
    w = wave.open(str(ROOT / "build" / "host" / "twirl.wav"))
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        a.byteswap()
    x, bad = a[0::2], 0
    hit = [part(x, t + 30, 4410) for t in (500, 2000, 3500)]
    tops, wts = [max(map(abs, s)) for s in hit], [weight(s) for s in hit]
    ok = tops[0] < tops[1] < tops[2] and wts[0] * 1.1 < wts[1] and wts[1] * 1.05 < wts[2]
    print("  %s  PIANO hit softly, as the keys do, hard: louder (%d, %d, %d) and brighter (%.3f, %.3f, %.3f)" % (("ok " if ok else "NOT",) + tuple(tops) + tuple(wts)))
    bad += not ok
    for i, name in enumerate(NAMES):
        s = part(x, 5500 + 2000 * i + 200, 4410)
        f = 3520.0
        own = max(level(s, f * k) for k in (1, 2))
        low = max(level(s, hz) for hz in range(100, int(f * (0.45 if name == "MAGIC" else 0.93)), 20))
        db = 20 * math.log10(max(low, 0.01) / max(own, 0.01))
        ok = own > 100 and db < -40
        print("  %s  %s at A7: nothing folded back under it (the most is %.0f dB)" % ("ok " if ok else "NOT", name, db))
        bad += not ok
    if bad:
        raise SystemExit("%d of the four-sine checks failed" % bad)


main()
