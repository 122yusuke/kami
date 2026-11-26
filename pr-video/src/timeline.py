"""Shared timeline: 128 BPM. A 2-bar atmospheric prelude (3.75 s) sits before bar 0,
so the whole piece is 18 bars = 33.75 s (set INTRO_EXTRA_BARS = 0 for the 30 s cut).

Audio and video read the same event lists so every hit lines up with the picture.

  bar 0-1   (0.00-3.75)   INTRO   "TWO ENERGIES / ONE STAGE"
  bar 2-3   (3.75-7.50)   GANMA   reveal
  bar 4-5   (7.50-11.25)  PEACH   reveal
  bar 6-7   (11.25-15.00) BUILD   snare roll, riser, 3-2-1, blackout
  bar 8-13  (15.00-26.25) DROP    hero / rapid cuts / hero
  bar 14-15 (26.25-30.00) OUTRO   logo lock-up
"""
BPM = 145
BEAT = 60.0 / BPM          # 0.46875
BAR = BEAT * 4             # 1.875
INTRO_EXTRA_BARS = 2       # calm prelude before "TWO ENERGIES"
OFF = INTRO_EXTRA_BARS * BAR
FPS = 30


# Logical bar numbers are kept (bars 2-3 GANMA, 4-5 PEACH ...), but each reveal now lasts ONE bar:
# logical bars 3 and 5 are skipped, so everything from bar 6 on plays 2 bars (8 beats) earlier.
SKIP = (3, 5)


def real_bar(bar: float) -> float:
    b = int(bar // 1)
    return bar - sum(1 for s in SKIP if s < b or (s == b))


def T(bar: float, beat: float = 0.0) -> float:
    return OFF + (real_bar(bar) * 4 + beat) * BEAT


def bars(lo, hi):
    """Logical bars in [lo, hi) that are actually played."""
    return [b for b in range(lo, hi) if b not in SKIP]


DURATION = T(16)


# Section boundaries
INTRO = (0.0, T(2))
GANMA = (T(2), T(4))
PEACH = (T(4), T(6))
BUILD = (T(6), T(8))
DROP = (T(8), T(14))
OUTRO = (T(14), DURATION)
BLACKOUT = (T(7, 3), T(8))   # last beat before the drop: silence + black

# Big impacts (boom + crash + white flash)
IMPACTS = [T(2), T(4), T(8), T(14)]

# Kicks: four-on-the-floor in the reveals, first build bar, and the drop
KICKS = [T(b, k) for b in bars(2, 7) for k in range(4)] + \
        [T(b, k) for b in range(8, 14) for k in range(4)]

# Snare roll in the build (quarters -> 8ths -> 16ths), stops at the blackout
SNARE_ROLL = [T(6, k) for k in (0, 1)] + \
             [T(6, 2 + k * 0.5) for k in range(4)] + \
             [T(7, k * 0.25) for k in range(12)]

# Drop claps on 2 and 4
CLAPS = [T(b, k) for b in range(8, 14) for k in (1, 3)]

# Countdown hits (bar 7 beats 0,1,2)
COUNTDOWN = [(T(7, 0), "3"), (T(7, 1), "2"), (T(7, 2), "1")]

# Rapid-cut section inside the drop (bars 10-11): one cut per beat
CUTS = [T(b, k) for b in (10, 11) for k in range(4)]

# Drop chord progression (A minor): one chord per bar for bars 8..13
PROGRESSION = ["Am", "F", "C", "G", "Am", "F"]


def last_event(t: float, events) -> float:
    """Time since the most recent event at or before t (inf if none)."""
    best = float("inf")
    for e in events:
        if e <= t:
            best = t - e
        else:
            break
    return best
