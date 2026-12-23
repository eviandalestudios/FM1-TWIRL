#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 euskali
"""The screen keeps up with the music (firmware/src/screen_diff.h): tests/scripts/screen.txt plays the demo song at 200
BPM, a step every 75 ms, on the tracks and in the editor. The panel takes 77 ms for a whole screen, so only what moved
may be sent: on average under a quarter of a step's time, and never more than a step's.

    DINGHY_LCD=1 sh tests/run_host.sh tests/scripts/screen.txt && python3 tests/screen_test.py
"""
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "build" / "host" / "twirl-lcd.txt"
STEP = 75
WHOLE = 240 * 240 * 16 / 12000                   # ms, at 12 MHz


def main():
    sent = [tuple(map(int, s.split())) for s in LOG.read_text().splitlines()]
    bad = 0
    ok = any(w == 240 and h == 240 for _, _, _, w, h in sent)
    print("  %s  the first view goes out whole" % ("ok " if ok else "NOT"))
    bad += not ok
    for what, t0, t1 in (("the tracks", 2500, 4450), ("the editor", 5000, 6950)):
        ms = [sum(w * h for t, _, _, w, h in sent if a <= t < a + STEP) * 16 / 12000 for a in range(t0, t1, STEP)]
        mean = sum(ms) / len(ms)
        ok = 0 < mean < STEP / 4 and max(ms) < STEP
        bad += not ok
        print("  %s  %s: %.1f ms of sending a step, at most %.1f (a whole screen: %.0f)" % ("ok " if ok else "NOT", what, mean, max(ms), WHOLE))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
