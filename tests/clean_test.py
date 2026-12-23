#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 euskali
"""Twirl's square, saw and triangle sounds are clean, measured: tests/scripts/clean.txt played on the host
(build/host/twirl.wav).

    sh tests/run_host.sh tests/scripts/clean.txt && python3 tests/clean_test.py

A square or a saw drawn frame by frame has false tones in it, under the note too (BUZZ at C7 had them 7 dB under it),
as its overtones past 22 kHz fold back. The firmware mends each edge (edges() in twirl.c): next to nothing sounds under
the note. And more notes at once than full scale holds are bent towards it (out_top in platform.c), not cut off flat."""
import array
import math
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FS = 44100
NAMES = ["BEEP", "BUZZ", "BASS", "GAME", "HONK", "HORN"]


def level(s, hz):               # how strong one pitch is in it
    n, c = len(s), 2 * math.cos(2 * math.pi * hz / FS)
    s1 = s2 = 0.0
    for v in s:
        s1, s2 = v + c * s1 - s2, s1
    return math.sqrt(max(s1 * s1 + s2 * s2 - c * s1 * s2, 0.0)) * 4 / n


def main():
    w = wave.open(str(ROOT / "build" / "host" / "twirl.wav"))
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        a.byteswap()
    x, bad, n = a[0::2], 0, 4410
    win = [0.42 - 0.5 * math.cos(2 * math.pi * i / (n - 1)) + 0.08 * math.cos(4 * math.pi * i / (n - 1)) for i in range(n)]
    for i, name in enumerate(NAMES):
        t = (500 + 1500 * i + 300) * FS // 1000
        s = [v * k for v, k in zip(x[t:t + n], win)]
        own = level(s, 2093.0)
        db = 20 * math.log10(max(max(level(s, hz) for hz in range(60, 1950, 15)), 0.01) / max(own, 0.01))
        ok = own > 100 and db < -60
        print("  %s  %s at C7: nothing false under the note (the most is %.0f dB)" % ("ok " if ok else "NOT", name, db))
        bad += not ok
    s = x[9500 * FS // 1000:10500 * FS // 1000]
    top = max(abs(v) for v in s)
    flat = max(sum(1 for v in s[i:i + 8] if abs(v) == top) for i in range(0, len(s) - 8))
    ok = 24576 < top < 32767 and flat < 4
    print("  %s  eight loud notes at once: bent under full scale, not cut off flat (the top is %d, %d frames of it in a row)" % ("ok " if ok else "NOT", top, flat))
    bad += not ok
    if bad:
        raise SystemExit("%d of the clean checks failed" % bad)


main()
