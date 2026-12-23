#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 euskali
"""Soft notes and velocity, heard: tests/scripts/soft.txt plays a SOFT kick on step 1 and a plain one on step 5 (from
7 s), then four kicks over MIDI, of velocity 127, 100, 50 and 1 (from 9.5 s, half a second apart). SOFT must be five
eighths of plain; velocity 100 as plain, 127 half as loud again, 50 and 1 quieter in turn, and 1 still there.

    sh tests/run_host.sh tests/scripts/soft.txt && python3 tests/soft_test.py
"""
import array
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FS = 44100


def main():
    w = wave.open(str(ROOT / "build" / "host" / "twirl.wav"))
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        a.byteswap()
    x = a[0::2]

    def peak(ms, long):
        return max(abs(v) for v in x[(ms - 50) * FS // 1000:(ms + long) * FS // 1000])   # (from a little before)

    soft, plain = peak(7000, 400), peak(7600, 400)      # 100 BPM: step 5 is 600 ms after step 1
    hit = {v: peak(t, 400) for v, t in ((127, 9500), (100, 10000), (50, 10500), (1, 11000))}
    bad = 0
    for what, r, lo, hi in (("SOFT, of plain", soft / plain, 0.58, 0.67), ("velocity 100, of plain", hit[100] / plain, 0.97, 1.03),
                            ("velocity 127, of plain", hit[127] / plain, 1.4, 1.6), ("velocity 50, of plain", hit[50] / plain, 0.55, 0.67),
                            ("velocity 1, of plain", hit[1] / plain, 0.15, 0.3)):
        ok = lo <= r <= hi
        bad += not ok
        print("  %s  %-24s %.2f (%.2f to %.2f)" % ("ok " if ok else "NOT", what, r, lo, hi))
    ok = max(abs(v) for v in x) < 32767
    print("  %s  all under full scale" % ("ok " if ok else "NOT"))
    sys.exit(1 if bad or not ok else 0)


if __name__ == "__main__":
    main()
