"""Three "sacred x festival" soundtracks on the same 30 s / 128 BPM timeline.

All three are based on public-domain compositions and performed here from scratch with
synthesis (no recordings, no modern arrangements):

    canon       Pachelbel - Canon in D            -> organ/choir/bells into big-room EDM
    toccata     J.S. Bach - Toccata & Fugue in D minor -> cathedral organ into hard dance
    hallelujah  Handel - "Hallelujah" (Messiah)    -> choir/brass fanfare into festival EDM

    python3 src/music.py              # all three -> output/soundtrack_<style>.wav
    python3 src/music.py canon        # just one

Hits (impacts, kicks, snare roll, 3-2-1, blackout, drop) follow src/timeline.py exactly,
so every version lines up with the same picture.
"""
import sys

import numpy as np

import audio as A
import timeline as tl
from audio import SR, N, ROOT, bp, hp, lp, note, place, tt

rng = np.random.default_rng(7)
HALF = tl.BAR / 2          # one chord per half-bar in the canon


# ------------------------------------------------------------- instruments
def organ(f, length, gain=1.0, bright=1.0):
    n = int(length * SR)
    t = tt(n)
    vib = 1 + 0.0018 * np.sin(2 * np.pi * 5.6 * t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    out = np.zeros(n)
    for h, a in ((0.5, 0.5), (1, 1.0), (2, 0.65), (3, 0.35 * bright), (4, 0.3 * bright), (6, 0.15 * bright), (8, 0.1 * bright)):
        if f * h < SR * 0.45:
            out += a * np.sin(ph * h)
    return out * A.adsr(n, 0.04, 0.1, 0.9, min(0.25, length * 0.3)) * 0.07 * gain


FORMANTS_AH = ((700, 1.0), (1220, 0.55), (2600, 0.25))


def choir(f, length, gain=1.0):
    """Synth choir 'aah': detuned vibrato saws through vowel formants."""
    n = int(length * SR)
    t = tt(n)
    src = np.zeros(n)
    for v in range(5):
        det = 2 ** ((v - 2) * 0.07 / 12)
        vib = 1 + 0.004 * np.sin(2 * np.pi * (4.8 + 0.3 * v) * t + v)
        ph = (rng.random() + np.cumsum(f * det * vib) / SR) % 1.0
        src += 2 * ph - 1
    out = sum(bp(src, fc * 0.85, fc * 1.15) * a for fc, a in FORMANTS_AH)
    breath = bp(rng.standard_normal(n), 1500, 6000) * 0.05
    return (out + breath) * A.adsr(n, 0.18, 0.2, 0.85, min(0.35, length * 0.4)) * 0.12 * gain


def bell(f, length=2.8, gain=1.0):
    """FM church/tubular bell."""
    n = int(length * SR)
    t = tt(n)
    idx = 3.5 * np.exp(-t * 2.5)
    mod = np.sin(2 * np.pi * f * 3.5 * t) * idx
    car = np.sin(2 * np.pi * f * t + mod)
    hum = np.sin(2 * np.pi * f * 0.5 * t) * 0.3 * np.exp(-t * 0.8)
    return (car * np.exp(-t * 1.6) + hum) * 0.18 * gain


def harp(f, length=0.6, gain=1.0):
    n = int(length * SR)
    t = tt(n)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    env = np.exp(-t * 5) * np.clip(t / 0.003, 0, 1)
    return x * env * 0.12 * gain


def brass(f, length, gain=1.0):
    n = int(length * SR)
    x = A.supersaw(f, n, voices=3, detune=0.08)
    env = A.adsr(n, 0.03, 0.08, 0.8, 0.06)
    cut = 900 + 3500 * np.clip(A.tt(n) / 0.08, 0, 1) * np.exp(-A.tt(n) * 2)
    w = (cut - 900) / 3500
    return (lp(x, 4400) * w + lp(x, 900) * (1 - w)) * env * 0.16 * gain


def stab(notes, length, gain=1.0):
    n = int(length * SR)
    out = np.zeros(n)
    for nm in notes:
        f = note(nm)
        out += A.supersaw(f, n) + 0.5 * A.supersaw(f * 2, n, voices=5)
    env = A.adsr(n, 0.004, 0.08, 0.55, 0.04)
    bright, dark = lp(out, 9000), lp(out, 1800)
    w = np.exp(-tt(n) * 9) * 0.75 + 0.1
    return (bright * w + dark * (1 - w)) * env * 0.2 * gain


def lead(f, length, gain=1.0, screech=False):
    n = int(length * SR)
    x = A.supersaw(f, n, voices=7, detune=0.22)
    if screech:  # hard-dance style: driven and band-limited
        x = bp(np.tanh(x * 4), 600, 7000)
    env = A.adsr(n, 0.004, 0.05, 0.75, 0.03)
    return lp(x, 8000) * env * 0.16 * gain


def hard_kick():
    n = int(0.5 * SR)
    t = tt(n)
    f = 48 + 180 * np.exp(-t * 22) + 500 * np.exp(-t * 200)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    x = np.tanh(body * 5) * 0.8
    return lp(x, 5000) * np.clip(1 - t / 0.5, 0, 1) ** 0.5


def timpani(f, length=1.2, gain=1.0):
    n = int(length * SR)
    t = tt(n)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3) + lp(rng.standard_normal(n), 300) * np.exp(-t * 25) * 0.6
    return x * 0.5 * gain


def chord_notes(names, octave_shift=0):
    if not octave_shift:
        return names
    return [n[:-1] + str(int(n[-1]) + octave_shift) for n in names]


# ------------------------------------------------------------- shared drums / fx
def drums_and_fx(kick_fn=A.kick, kick_gain=1.0):
    drums, fx, send = np.zeros(N), np.zeros(N), np.zeros(N)
    for t0 in tl.IMPACTS:
        imp = A.impact()
        place(fx, imp, t0, 0.9)
        place(send, imp, t0, 0.35)
    place(fx, A.reverse_swell(1.2), tl.GANMA[0] - 1.2)
    place(fx, A.reverse_swell(0.9), tl.PEACH[0] - 0.9, 0.8)
    for k in tl.KICKS:
        place(drums, kick_fn(), k, kick_gain * (1.1 if k >= tl.DROP[0] else 0.85))
    for bar in range(2, 6):
        for k in range(4):
            place(drums, A.hat(), tl.T(bar, k + 0.5), 0.8)
    for i, s in enumerate(tl.SNARE_ROLL):
        g = 0.8 + 0.7 * i / len(tl.SNARE_ROLL)
        place(drums, A.snare(), s, g)
        place(send, A.snare(), s, g * 0.5)
    place(fx, A.riser(tl.BLACKOUT[0] - tl.BUILD[0]), tl.BUILD[0], 1.3)
    for t0, _ in tl.COUNTDOWN:
        place(drums, kick_fn(), t0, 0.8 * kick_gain)
    place(fx, A.reverse_swell(tl.BLACKOUT[1] - tl.BLACKOUT[0]), tl.BLACKOUT[0], 1.0)
    place(fx, zero_hit(), tl.BLACKOUT[0], 2.2)       # the "0" is a feature moment: loud
    place(send, zero_hit(), tl.BLACKOUT[0], 0.8)
    for bar in range(8, 14):
        for k in range(4):
            place(drums, A.hat(open_=True), tl.T(bar, k + 0.5), 0.8)
            place(drums, A.hat(), tl.T(bar, k + 0.25), 0.45)
            place(drums, A.hat(), tl.T(bar, k + 0.75), 0.45)
        if bar in (9, 11, 13):
            for s in range(4):
                place(drums, A.snare(), tl.T(bar, 3 + s / 4), 0.35 + s * 0.1)
    for c in tl.CLAPS:
        place(drums, A.clap(), c)
        place(send, A.clap(), c, 0.4)
    # church bell toll on every big impact
    for t0 in tl.IMPACTS:
        b = bell(note("D3"), 3.0, 1.4)
        place(fx, b, t0, 0.8)
        place(send, b, t0, 0.6)
    return drums, fx, send


def cine_hit(tail_only=False):
    """Clean trailer hit: deep sub drop + punchy body + metallic shimmer + airy noise tail.
    Nothing is clipped or tanh-driven, so it stays clean on big systems."""
    n = int(2.8 * SR)
    t = tt(n)
    sub = np.sin(2 * np.pi * np.cumsum(38 + 62 * np.exp(-t * 7)) / SR) * np.exp(-t * 1.6)
    body = lp(rng.standard_normal(n), 900) * np.exp(-t * 30) * 0.6
    metal = np.zeros(n)
    for i, f in enumerate((523.0, 1187.0, 1893.0, 2741.0, 3517.0)):        # inharmonic, cool steel ring
        metal += np.sin(2 * np.pi * f * t + i) * np.exp(-t * (2.2 + 0.6 * i)) / (1 + i * 0.5)
    metal = hp(metal, 400) * 0.12
    air = hp(rng.standard_normal(n), 4000) * np.exp(-t * 2.0) * 0.10
    if tail_only:
        return metal * 0.8 + air
    x = sub * 0.85 + body + metal + air
    x[: int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))
    return x / max(1e-9, np.abs(x).max()) * 0.9


def hud_ticks():
    """Six tiny metallic clicks over 0.15 s (a readout locking in)."""
    n = int(0.25 * SR)
    out = np.zeros(n)
    r = np.random.default_rng(11)
    for i in range(6):
        m = int(0.012 * SR)
        c = hp(r.standard_normal(m), 3500) * np.exp(-tt(m) * 400)
        c += np.sin(2 * np.pi * (2400 + 300 * i) * tt(m)) * np.exp(-tt(m) * 300) * 0.5
        k = int((0.02 + i * 0.025) * SR)
        out[k:k + m] += c * (0.6 + 0.4 * (i == 5))
    return out * 0.5


def whoosh(length, up=False):
    """Filtered-noise air rush. up=True swells into the end (suck-in), else bursts and fades."""
    n = int(length * SR)
    t = tt(n)
    x = rng.standard_normal(n)
    env = (t / length) ** 2.2 if up else np.exp(-t / (length * 0.35)) * np.clip(t / 0.01, 0, 1)
    f0, f1 = (300, 6000) if up else (5000, 400)
    return A.sweep_filter(x, f0, f1, "low") * env * 0.5


def thoom():
    """Deep clean sub 'thoom' (no saturation)."""
    n = int(0.9 * SR)
    t = tt(n)
    x = np.sin(2 * np.pi * np.cumsum(34 + 40 * np.exp(-t * 14)) / SR) * np.exp(-t * 4.5)
    x[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    return x * 0.8


def power_up():
    """Metallic android 'boot' hum: a low electronic swell that locks onto a pitch."""
    n = int(0.7 * SR)
    t = tt(n)
    f = 55 + 55 * (1 - np.exp(-t * 9))
    x = A.saw(f, n) * 0.5 + square(f * 2, n, 0.5) * 0.25
    x = lp(x, 900) * np.exp(-t * 3.0)
    x = np.round(x * 24) / 24                                   # slight digital grit
    return np.tanh(x * 1.6) * 0.5


def pressure_drop():
    """Low sub falling away + dark rumble: the room 'sucks in' before the drop."""
    n = int(0.55 * SR)
    t = tt(n)
    sub = np.sin(2 * np.pi * np.cumsum(58 - 26 * (t / t[-1])) / SR) * np.exp(-t * 2.2) * 0.9
    rum = lp(rng.standard_normal(n), 160) * np.exp(-t * 4) * 0.5
    return np.tanh((sub + rum) * 1.3) * 0.8


def zero_hit():
    """The '0' of the countdown: glassy bell + laser zap + sub drop into the silence."""
    n = int(0.6 * SR)
    t = tt(n)
    ding = np.zeros(n)
    b = bell(note("D6"), 0.6, 1.6) + bell(note("A6"), 0.6, 0.8)
    ding[: len(b)] += b[:n]
    zap_f = 150 + 3200 * np.exp(-t * 18)
    zap = lp(A.saw(zap_f, n), 6000) * np.exp(-t * 9) * 0.35
    sub = np.sin(2 * np.pi * np.cumsum(30 + 150 * np.exp(-t * 6)) / SR) * np.exp(-t * 3.5) * 0.9
    return ding + zap + sub


def filtered_build_stabs(notes_for_hit):
    """Stabs on every snare-roll hit with an opening low-pass (the classic build)."""
    rlen = tl.BLACKOUT[0] - tl.BUILD[0]
    buf = np.zeros(int(rlen * SR))
    for i, s0 in enumerate(tl.SNARE_ROLL):
        place(buf, stab(notes_for_hit(i, s0), tl.BEAT / 4 * 0.9), s0 - tl.BUILD[0], 0.8 + 0.6 * i / len(tl.SNARE_ROLL))
    return A.sweep_filter(buf, 350, 9000, "low", curve=1.6)


# ------------------------------------------------------------- 1) CANON
CANON_PROG = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
CANON_V = {
    "D": ["D3", "F#3", "A3", "D4"], "A": ["C#3", "E3", "A3", "C#4"], "Bm": ["D3", "F#3", "B3", "D4"],
    "F#m": ["C#3", "F#3", "A3", "C#4"], "G": ["D3", "G3", "B3", "D4"],
}
CANON_ROOT = {"D": "D2", "A": "A1", "Bm": "B1", "F#m": "F#1", "G": "G1"}
CANON_THEME = ["F#5", "E5", "D5", "C#5", "B4", "A4", "B4", "C#5"]           # half-note line
CANON_8THS = [["D5", "C#5", "D5", "D4"], ["C#4", "A4", "E4", "F#4"], ["D4", "D5", "C#5", "B4"],
              ["C#5", "F#5", "A5", "B5"], ["G5", "F#5", "E5", "G5"], ["F#5", "E5", "D5", "C#5"],
              ["B4", "A4", "G4", "F#4"], ["E4", "G4", "F#4", "E4"]]


def canon():
    drums, fx, send = drums_and_fx()
    bass, synth = np.zeros(N), np.zeros(N)
    for h in range(32):                      # every half-bar has a chord
        t0 = h * HALF
        ch = CANON_PROG[h % 8]
        v = CANON_V[ch]
        sec_drop = tl.DROP[0] <= t0 < tl.OUTRO[0]
        if t0 >= tl.OUTRO[0] or tl.BLACKOUT[0] <= t0 < tl.DROP[0]:
            continue
        # organ + choir bed throughout (lighter in the drop, where the saws take over)
        for nm in v[:3]:
            place(synth, organ(note(nm), HALF * 1.02, 0.8 if sec_drop else 1.0), t0)
        for nm in chord_notes(v[1:], 1):
            c = choir(note(nm), HALF * 1.05, 0.9 if sec_drop else 0.7)
            place(synth, c, t0)
            place(send, c, t0, 0.5)
        # bells: the half-note theme in the intro and reveals
        if t0 < tl.BUILD[0]:
            b = bell(note(CANON_THEME[h % 8]), 2.0, 1.0 if t0 < tl.GANMA[0] else 0.8)
            place(synth, b, t0)
            place(send, b, t0, 0.6)
        # harp arpeggio (16ths) from GANMA on, an octave up for PEACH
        if tl.GANMA[0] <= t0 < tl.BUILD[0]:
            arp = v + [v[1]]
            up = 1 if t0 >= tl.PEACH[0] else 0
            for s in range(8):
                f = note(chord_notes([arp[[0, 1, 2, 3, 2, 1, 3, 4][s]]], 1 + up)[0])
                place(synth, harp(f), t0 + s * tl.BEAT / 4, 0.9)
                place(send, harp(f), t0 + s * tl.BEAT / 4, 0.4)
            for k in range(2):
                place(bass, A.bass_note(note(CANON_ROOT[ch]), tl.BEAT * 0.45), t0 + (k + 0.5) * tl.BEAT, 0.7)
        # PEACH: the famous 8th-note variation on a bright pluck
        if tl.PEACH[0] <= t0 < tl.BUILD[0]:
            for s, nm in enumerate(CANON_8THS[h % 8]):
                p = A.pluck(note(nm) * 2, 0.22)
                place(synth, p, t0 + s * tl.BEAT / 2, 1.0)
                place(send, p, t0 + s * tl.BEAT / 2, 0.4)
        # DROP: big-room stabs on the canon chords + saw lead playing the 8th-note variation
        if sec_drop:
            for pos, ln in zip((0, 3, 6), (3, 3, 2)):
                st = stab(v, ln * tl.BEAT / 4 * 0.95, 1.1)
                place(synth, st, t0 + pos * tl.BEAT / 4)
                place(send, st, t0 + pos * tl.BEAT / 4, 0.4)
            for s, nm in enumerate(CANON_8THS[h % 8]):
                ld = lead(note(nm) * 2, tl.BEAT / 2 * 0.9, 0.9)
                place(synth, ld, t0 + s * tl.BEAT / 2)
                place(send, ld, t0 + s * tl.BEAT / 2, 0.35)
            for k in range(2):
                place(bass, A.bass_note(note(CANON_ROOT[ch]), tl.BEAT * 0.45), t0 + (k + 0.5) * tl.BEAT)
    # build: stabs follow the snare roll through G-D-G-A, theme fragments climbing
    seq = ["G", "D", "G", "A"]
    st = filtered_build_stabs(lambda i, s0: CANON_V[seq[min(3, int((s0 - tl.BUILD[0]) / HALF))]])
    place(synth, st, tl.BUILD[0], 1.3)
    place(send, st, tl.BUILD[0], 0.5)
    for t0, lab in tl.COUNTDOWN:
        nm = {"3": "A4", "2": "C#5", "1": "E5"}[lab]
        place(synth, bell(note(nm), 1.0, 1.4), t0)
        place(synth, stab(CANON_V["A"], tl.BEAT * 0.8), t0, 0.9)
    # outro: D major ringing out on organ, choir and bells
    n = tl.DURATION - tl.OUTRO[0]
    for nm in ["D3", "A3", "D4", "F#4"]:
        place(synth, organ(note(nm), n, 1.2), tl.OUTRO[0])
    for nm in ["F#4", "A4", "D5"]:
        c = choir(note(nm), n, 1.0)
        place(synth, c, tl.OUTRO[0])
        place(send, c, tl.OUTRO[0], 0.7)
    for i, nm in enumerate(["D5", "A5", "D6"]):
        place(synth, bell(note(nm), 3.0, 1.2), tl.OUTRO[0] + i * tl.BEAT)
    big = stab(CANON_V["D"], n) * np.exp(-tt(int(n * SR)) * 1.0)
    place(synth, big, tl.OUTRO[0], 1.2)
    place(bass, np.sin(2 * np.pi * note("D2") * tt(int(n * SR))) * np.exp(-tt(int(n * SR)) * 1.2), tl.OUTRO[0], 0.9)
    return drums, bass, synth, fx, send


# ------------------------------------------------------------- 2) TOCCATA
TOC_V = {
    "Dm": ["D3", "F3", "A3", "D4"], "A": ["C#3", "E3", "A3", "C#4"], "Bb": ["D3", "F3", "A#3", "D4"],
    "Gm": ["D3", "G3", "A#3", "D4"], "C#dim7": ["C#3", "E3", "G3", "A#3"],
}
TOC_ROOT = {"Dm": "D2", "A": "A1", "Bb": "A#1", "Gm": "G1", "C#dim7": "C#2"}
# drop riff per chord (16th grid, None = rest): the toccata's A-G-A mordent + descending run
TOC_RIFF = {
    "Dm": ["A5", "G5", "A5", None, None, None, "G5", "F5", "E5", "D5", "C#5", None, "D5", None, None, None],
    "Bb": ["A#5", "A5", "A#5", None, None, None, "A5", "G5", "F5", "D5", "F5", None, "A#5", None, None, None],
    "Gm": ["G5", "F5", "G5", None, None, None, "F5", "D5", "A#4", "D5", "G5", None, "A#5", None, None, None],
    "A": ["E5", "D5", "E5", None, "C#5", None, "E5", None, "A5", "G5", "F5", "E5", "D5", "C#5", "D5", "E5"],
}


def toccata():
    drums, fx, send = drums_and_fx(hard_kick, 0.9)
    bass, synth = np.zeros(N), np.zeros(N)

    def org_line(seq, t0, octaves=(0, -1), gain=1.4):
        t = t0
        for nm, dur in seq:
            for o in octaves:
                f = note(nm) * 2 ** o
                place(synth, organ(f, dur * 1.05, gain), t)
                place(send, organ(f, dur * 1.05, gain), t, 0.7)
            t += dur

    # intro: the famous opening (mordent, run, then the big diminished chord over a D pedal)
    org_line([("A5", 0.09), ("G5", 0.09), ("A5", 1.1), ("G5", 0.16), ("F5", 0.16), ("E5", 0.16), ("D5", 0.16),
              ("C#5", 0.42), ("D5", 1.0)], 0.06)
    for nm in TOC_V["C#dim7"] + ["E4", "G4"]:
        place(synth, organ(note(nm), 1.9, 1.3), tl.BAR + 0.55)
        place(send, organ(note(nm), 1.9, 1.3), tl.BAR + 0.55, 0.7)
    place(bass, organ(note("D2"), tl.GANMA[0], 1.6), 0.0)

    # reveals: pulsing fugue-like 16th organ figure, Dm / A per bar
    for bar in range(2, 6):
        ch = "Dm" if bar % 2 == 0 else "A"
        v = TOC_V[ch]
        fig = [v[3], v[2], v[1], v[2]] if ch == "Dm" else [v[3], v[1], v[0], v[1]]
        for s in range(16):
            nm = chord_notes([fig[s % 4]], 1 + (1 if bar >= 4 else 0))[0]
            place(synth, organ(note(nm), tl.BEAT / 4 * 0.9, 0.9, bright=1.3), tl.T(bar, s / 4))
        for nm in v[:3]:
            place(synth, organ(note(nm), tl.BAR, 0.7), tl.T(bar))
        for k in range(4):
            place(bass, A.bass_note(note(TOC_ROOT[ch]), tl.BEAT * 0.4), tl.T(bar, k + 0.5), 0.6)
    # build
    seq = ["Gm", "Gm", "A", "A"]
    st = filtered_build_stabs(lambda i, s0: TOC_V[seq[min(3, int((s0 - tl.BUILD[0]) / HALF))]])
    place(synth, st, tl.BUILD[0], 1.3)
    place(send, st, tl.BUILD[0], 0.5)
    for t0, lab in tl.COUNTDOWN:
        place(synth, organ(note({"3": "A4", "2": "G4", "1": "A4"}[lab]), tl.BEAT * 0.8, 2.0), t0)
        place(synth, stab(TOC_V["C#dim7"], tl.BEAT * 0.8), t0, 0.9)
    # drop: screeching saw riff + organ chords, hard kick carries the low end
    prog = ["Dm", "Bb", "Gm", "A", "Dm", "Bb"]
    for i, ch in enumerate(prog):
        bar = 8 + i
        for s, nm in enumerate(TOC_RIFF[ch]):
            if nm:
                ld = lead(note(nm), tl.BEAT / 4 * 0.95, 1.1, screech=True)
                place(synth, ld, tl.T(bar, s / 4))
                place(send, ld, tl.T(bar, s / 4), 0.3)
        for nm in TOC_V[ch]:
            place(synth, organ(note(nm), tl.BAR, 0.9), tl.T(bar))
        for k in range(4):   # rolling offbeat "tail" bass under the hard kick
            place(bass, A.bass_note(note(TOC_ROOT[ch]), tl.BEAT * 0.4), tl.T(bar, k + 0.5), 0.8)
    # outro: huge D minor organ chord + timpani
    n = tl.DURATION - tl.OUTRO[0]
    for nm in ["D2", "A2", "D3", "F3", "A3", "D4", "F4", "A4", "D5"]:
        place(synth, organ(note(nm), n, 1.2), tl.OUTRO[0])
        place(send, organ(note(nm), n, 1.2), tl.OUTRO[0], 0.6)
    for k in range(3):
        place(drums, timpani(note("D2"), 1.4, 1.2), tl.OUTRO[0] + k * tl.BEAT * 0.5)
    return drums, bass, synth, fx, send


# ------------------------------------------------------------- 3) HALLELUJAH
HAL_V = {
    "D": ["D3", "F#3", "A3", "D4"], "G/D": ["D3", "G3", "B3", "D4"], "A": ["C#3", "E3", "A3", "C#4"],
    "G": ["D3", "G3", "B3", "D4"], "Bm": ["D3", "F#3", "B3", "D4"],
}
HAL_ROOT = {"D": "D2", "G/D": "D2", "A": "A1", "G": "G1", "Bm": "B1"}
# "Hal-le-lu-jah": long, dotted, short, long  (beats) with the neighbour-note shape
HAL_RHYTHM = [(0.0, 1.0), (1.0, 0.75), (1.75, 0.25), (2.0, 1.0)]


def hal_motif(top_notes, chords):
    return list(zip(HAL_RHYTHM, top_notes, chords))


def hallelujah():
    drums, fx, send = drums_and_fx()
    bass, synth = np.zeros(N), np.zeros(N)

    def sing(bar, top, chords, gain=1.0, brass_too=True, beat0=0.0):
        for (b, dur), nm, ch in hal_motif(top, chords):
            t0 = tl.T(bar, beat0 + b)
            d = dur * tl.BEAT * 0.95
            for v in [nm] + chord_notes(HAL_V[ch][1:], 1):
                c = choir(note(v), d + 0.05, gain)
                place(synth, c, t0)
                place(send, c, t0, 0.6)
                if brass_too:
                    place(synth, brass(note(v), d, 0.8 * gain), t0)
            place(drums, timpani(note(HAL_ROOT[ch].replace("1", "2")), 0.8, 0.6 * gain), t0)

    up = ["A4", "A4", "B4", "A4"]
    hi = ["D5", "D5", "E5", "D5"]
    harm = ["D", "D", "G/D", "D"]
    # intro: a cappella-ish choir + organ, then answered a step higher
    sing(0, up, harm, 1.6, brass_too=False)
    sing(1, ["B4", "B4", "C#5", "A4"], ["A", "A", "D", "A"], 1.8, brass_too=False)
    for bar in (0, 1):
        for nm in HAL_V["D"][:3]:
            place(synth, organ(note(nm), tl.BAR, 0.8), tl.T(bar))
    # reveals: fanfare every bar over the kick
    prog = ["D", "A", "D", "G"]
    for i, bar in enumerate(range(2, 6)):
        ch = prog[i]
        top = hi if bar >= 4 else up
        sing(bar, top, [ch, ch, "G/D" if ch == "D" else ch, ch], 0.9)
        for nm in HAL_V[ch][:3]:
            place(synth, organ(note(nm), tl.BAR, 0.7), tl.T(bar))
        for k in range(4):
            place(bass, A.bass_note(note(HAL_ROOT[ch]), tl.BEAT * 0.45), tl.T(bar, k + 0.5), 0.7)
    # build: stabs climb D -> G -> A
    seq = ["D", "G", "A", "A"]
    st = filtered_build_stabs(lambda i, s0: HAL_V[seq[min(3, int((s0 - tl.BUILD[0]) / HALF))]])
    place(synth, st, tl.BUILD[0], 1.3)
    place(send, st, tl.BUILD[0], 0.5)
    for t0, lab in tl.COUNTDOWN:
        nm = {"3": "A4", "2": "C#5", "1": "E5"}[lab]
        for v in [nm, "A3", "E4"]:
            place(synth, choir(note(v), tl.BEAT * 0.8, 1.3), t0)
            place(synth, brass(note(v), tl.BEAT * 0.8, 1.0), t0)
    # drop: "Hal-le-lu-jah" hook shouted at the top of every bar, big-room stabs answer it
    dprog = ["D", "G", "Bm", "A", "D", "G"]
    for i, ch in enumerate(dprog):
        bar = 8 + i
        top = {"D": hi, "G": ["D5", "D5", "E5", "D5"], "Bm": ["D5", "D5", "E5", "F#5"], "A": ["C#5", "C#5", "D5", "E5"]}[ch]
        sing(bar, top, [ch] * 4, 1.1)
        for pos, ln in zip((12, 14), (2, 2)):          # answer stabs in the second half of the bar
            s_ = stab(HAL_V[ch], ln * tl.BEAT / 4 * 0.95, 1.1)
            place(synth, s_, tl.T(bar, pos / 4))
            place(send, s_, tl.T(bar, pos / 4), 0.4)
        for pos in (3, 6, 10):
            place(synth, stab(HAL_V[ch], tl.BEAT * 0.6, 0.8), tl.T(bar, pos / 4))
        for k in range(4):
            place(bass, A.bass_note(note(HAL_ROOT[ch]), tl.BEAT * 0.45), tl.T(bar, k + 0.5))
    # outro: final "Hal-le-lu-jah" with the last syllable held, organ + timpani roll
    sing(14, hi, harm, 1.2)
    n = tl.DURATION - tl.T(14, 2)
    for v in ["D5", "A4", "F#4", "D4"]:
        c = choir(note(v), n, 1.2)
        place(synth, c, tl.T(14, 2))
        place(send, c, tl.T(14, 2), 0.7)
    for nm in ["D2", "A2", "D3", "F#3", "A3", "D4"]:
        place(synth, organ(note(nm), n, 1.1), tl.T(14, 2))
    for k in range(10):
        place(drums, timpani(note("D2"), 0.6, 0.5 + 0.06 * k), tl.T(14, 2) + k * 0.06)
    return drums, bass, synth, fx, send



# ------------------------------------------------------------- futuristic Canon variants
def echo(x, delay, fb=0.38, taps=4):
    """Feedback delay (dotted-8th style echoes)."""
    out = x.copy()
    d = int(delay * SR)
    for k in range(1, taps + 1):
        if d * k >= len(x):
            break
        out[d * k:] += x[: len(x) - d * k] * fb ** k
    return out


def bitcrush(x, bits=6, hold=4):
    q = 2 ** (bits - 1)
    y = np.round(x * q) / q
    return np.repeat(y[::hold], hold)[: len(x)]


def square(f, n, duty=0.5):
    ph = (np.cumsum(np.full(n, f) if np.isscalar(f) else f) / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0)


def trance_pluck(f, length=0.22, gain=1.0):
    n = int(length * SR)
    x = A.supersaw(f, n, voices=3, detune=0.12)
    env = np.exp(-tt(n) * 16)
    bright, dark = lp(x, 7000), lp(x, 900)
    w = np.exp(-tt(n) * 22)
    return (bright * w + dark * (1 - w)) * env * 0.22 * gain


def gallop_bass(f, beat_len, gain=1.0):
    """Trance bass: three 16ths after each kick (the 'rolling' bass)."""
    n = int(beat_len * SR)
    out = np.zeros(n)
    step = n // 4
    for k in (1, 2, 3):
        m = int(step * 0.85)
        seg = (np.sin(2 * np.pi * f * tt(m)) * 0.7 + lp(A.saw(f * 2, m), 700) * 0.5) * A.adsr(m, 0.002, 0.04, 0.7, 0.02)
        out[k * step:k * step + m] += seg
    return out * gain


def gate(x, step, pattern):
    """Rhythmic volume gate: pattern of 1/0 per step (seconds)."""
    n = len(x)
    st = int(step * SR)
    env = np.zeros(n)
    for i in range(0, n, st):
        on = pattern[(i // st) % len(pattern)]
        seg = min(st, n - i)
        e = np.ones(seg) * on
        e[: min(80, seg)] *= np.linspace(0, 1, min(80, seg))
        e[-min(200, seg):] *= np.linspace(1, 0, min(200, seg))
        env[i:i + seg] = e
    return x * env


def chord_saw(notes, length, voices=7, detune=0.2, cutoff=6000):
    n = int(length * SR)
    out = np.zeros(n)
    for nm in notes:
        out += A.supersaw(note(nm), n, voices=voices, detune=detune)
    return lp(out, cutoff) / max(1, len(notes))


def wobble_chord(notes, length, rate, gain=1.0):
    """Future-bass chord: pitch scoops up into the chord, volume/filter wobble."""
    n = int(length * SR)
    t = tt(n)
    bend = 2 ** (-2 / 12 * np.exp(-t * 18))          # scoop up 2 semitones
    out = np.zeros(n)
    for nm in notes:
        for o in (1, 2):
            out += A.supersaw(note(nm) * o * bend, n, voices=5, detune=0.25) * (1 if o == 1 else 0.5)
    lfo = 0.5 + 0.5 * np.cos(2 * np.pi * rate * t)
    bright, dark = lp(out, 8000), lp(out, 700)
    y = bright * lfo + dark * (1 - lfo)
    return y * (0.35 + 0.65 * lfo) * A.adsr(n, 0.01, 0.1, 0.9, 0.05) * 0.09 * gain


def vocal_chop(f, length, gain=1.0, vowel=0):
    """Pitched formant 'oh/ah' chop (future-bass vocal lead)."""
    n = int(length * SR)
    t = tt(n)
    src = A.saw(f * (1 + 0.006 * np.sin(2 * np.pi * 6 * t)), n) + 0.5 * A.saw(f * 1.004, n)
    forms = (((700, 1.0), (1220, 0.6), (2600, 0.3)), ((450, 1.0), (800, 0.7), (2830, 0.25)))[vowel % 2]
    y = sum(bp(src, fc * 0.85, fc * 1.15) * a for fc, a in forms)
    return y * A.adsr(n, 0.008, 0.05, 0.8, 0.04) * 0.5 * gain


def reese(f, length, gain=1.0, move=0.5):
    n = int(length * SR)
    t = tt(n)
    x = A.saw(f, n) + A.saw(f * 1.012, n, 0.3) + 0.6 * np.sin(2 * np.pi * f / 2 * t)
    cut = 300 + 1400 * (0.5 + 0.5 * np.sin(2 * np.pi * move * t))
    w = (cut - 300) / 1400
    y = lp(x, 1700) * w + lp(x, 300) * (1 - w)
    return np.tanh(y * 1.8) * A.adsr(n, 0.01, 0.1, 0.9, 0.05) * 0.35 * gain


def seq_arp(f, length=None, cutoff=3000, gain=1.0):
    length = length or tl.BEAT / 4 * 0.9
    n = int(length * SR)
    x = square(f, n, 0.3) + 0.5 * A.saw(f * 2, n)
    env = np.exp(-tt(n) * 18)
    bright, dark = lp(x, cutoff), lp(x, 500)
    return (bright * env + dark * (1 - env)) * env * 0.12 * gain


def fm_bell(f, length=1.6, gain=1.0):
    n = int(length * SR)
    t = tt(n)
    m = np.sin(2 * np.pi * f * 2.0 * t) * 2.2 * np.exp(-t * 4)
    return np.sin(2 * np.pi * f * t + m) * np.exp(-t * 2.4) * 0.2 * gain


INTRO_CUES = False         # the flourish is now prepended as its own lead-in (src/add_flourish.py)
CARD_TIMES = (3 * tl.BEAT, 9 * tl.BEAT)    # TWO ENERGIES / ONE STAGE appear exactly here (render.py)


def intro_cues(synth, send, bass):
    """'De-re-re-re' flourishes that land exactly on each title card, plus a bell + soft thump on the landing."""
    for k, land in enumerate(CARD_TIMES[:1]):    # only once: into TWO ENERGIES
        if k == 0:   # opening flourish: rises from silence, accelerating into TWO ENERGIES
            notes = ["A4", "B4", "C#5", "D5", "E5", "F#5", "A5", "B5", "C#6", "D6", "E6", "F#6"]
            start = 0.35
        else:        # shorter answer into ONE STAGE
            notes = ["D5", "F#5", "A5", "C#6", "D6", "F#6", "A6"]
            start = land - 0.45
        n = len(notes)
        for i, nm in enumerate(notes):
            u = i / n
            ts = start + (land - start) * (1 - (1 - u) ** 1.8)    # accelerating run
            g = 0.45 + 0.55 * u
            for sig, gg in ((harp(note(nm), 0.7, 1.0), 1.0), (fm_bell(note(nm) * 2, 0.4, 0.35), 0.6)):
                place(synth, sig, ts, g * gg)
                place(send, sig, ts, 0.6 * g)
        # landing: bell chord + harp chord + soft sub thump
        top = ("D6", "A6") if k == 0 else ("F#6", "D7")
        for nm in top:
            b = bell(note(nm), 2.2, 1.0)
            place(synth, b, land)
            place(send, b, land, 0.8)
        for nm in ("D4", "F#4", "A4", "D5"):
            place(synth, harp(note(nm), 1.4, 0.9), land)
        m = int(0.9 * SR)
        thump = np.sin(2 * np.pi * np.cumsum(45 + 60 * np.exp(-tt(m) * 9)) / SR) * np.exp(-tt(m) * 4.5)
        place(bass, thump, land, 0.6)


def canon_variant(style):
    drums, fx, send = drums_and_fx()
    bass, synth = np.zeros(N), np.zeros(N)
    dotted8 = tl.BEAT * 0.75
    lead_bus = np.zeros(N)           # gets the delay / crush treatment at the end

    pre_h = int(round(tl.OFF / HALF))
    for h in range(32 + pre_h):
        t0 = h * HALF
        ci = (h - pre_h) % 8                 # keep the chord grid locked to the drop
        ch = CANON_PROG[ci]
        v = CANON_V[ch]
        root = note(CANON_ROOT[ch])
        prelude = t0 < tl.OFF
        if t0 >= tl.OUTRO[0] or tl.BLACKOUT[0] <= t0 < tl.DROP[0]:
            continue
        intro = t0 < tl.GANMA[0]
        reveal = tl.GANMA[0] <= t0 < tl.BUILD[0]
        peach = tl.PEACH[0] <= t0 < tl.BUILD[0]
        build = tl.BUILD[0] <= t0 < tl.BLACKOUT[0]
        drop = tl.DROP[0] <= t0 < tl.OUTRO[0]
        theme = note(CANON_THEME[ci])
        eighths = [note(nm) for nm in CANON_8THS[ci]]

        if style == "trance":
            if intro or reveal:   # gated shimmer pad
                pad = chord_saw(chord_notes(v, 1), HALF * 1.02, cutoff=2500 + 3000 * (t0 / tl.BUILD[0]))
                place(synth, gate(pad, tl.BEAT / 4, [1, 0, 1, 1, 0, 1, 1, 0]), t0, 0.5)
                place(send, pad, t0, 0.15)
            if intro:
                place(lead_bus, fm_bell(theme, 1.4, 1.2), t0)
            if reveal:
                for k in range(2):
                    place(bass, gallop_bass(root, tl.BEAT), t0 + k * tl.BEAT, 0.8)
                for sidx in range(8):   # 16th pluck arp
                    nm = chord_notes([(v + [v[1]])[[0, 2, 1, 3, 2, 4, 3, 1][sidx]]], 1)[0]
                    place(synth, trance_pluck(note(nm)), t0 + sidx * tl.BEAT / 4, 0.8)
                mel = eighths if peach else [theme]
                for k, f in enumerate(mel):
                    ln = tl.BEAT / 2 * 0.9 if peach else HALF * 0.95
                    place(lead_bus, trance_pluck(f * 2, ln, 1.2) if peach else lead(f, ln, 0.6), t0 + k * tl.BEAT / 2)
            if drop:
                anthem = chord_saw(chord_notes(v, 1) + [v[0]], HALF * 1.02, voices=9, detune=0.28, cutoff=9000)
                place(synth, gate(anthem, tl.BEAT / 4, [1, 1, 0, 1, 1, 0, 1, 1]), t0, 0.9)
                place(send, anthem, t0, 0.3)
                for k in range(2):
                    place(bass, gallop_bass(root, tl.BEAT, 1.1), t0 + k * tl.BEAT)
                for k, f in enumerate(eighths):
                    place(lead_bus, lead(f * 2, tl.BEAT / 2 * 0.92, 1.1), t0 + k * tl.BEAT / 2)

        elif style == "future":
            if intro:   # swelling chords + vocal-chop theme
                sw = chord_saw(chord_notes(v, 1), HALF * 1.02, voices=5, cutoff=3000)
                sw *= np.linspace(0.2, 1, len(sw)) ** 2
                place(synth, sw, t0, 0.8)
                place(send, sw, t0, 0.3)
                place(lead_bus, vocal_chop(theme, HALF * 0.6, 1.0, h), t0)
            if reveal:
                ch_ = chord_saw(chord_notes(v, 1), HALF * 1.02, voices=5, cutoff=5000)
                place(synth, gate(ch_, tl.BEAT / 2, [1, 0, 1, 1]), t0, 0.7)
                for k in range(2):
                    place(bass, A.bass_note(root, tl.BEAT * 0.45), t0 + (k + 0.5) * tl.BEAT, 0.7)
                mel = eighths if peach else [theme, theme * 2 ** (-2 / 12)]
                for k, f in enumerate(mel):
                    step = tl.BEAT / 2 if peach else tl.BEAT
                    place(lead_bus, vocal_chop(f, step * 0.8, 1.1, h + k), t0 + k * step)
            if drop:
                wb = wobble_chord(chord_notes(v, 1), HALF * 1.0, rate=4 / tl.BEAT, gain=1.2)
                place(synth, wb, t0)
                place(send, wb, t0, 0.35)
                sub = np.sin(2 * np.pi * root * tt(int(HALF * SR))) * A.adsr(int(HALF * SR), 0.005, 0.2, 0.8, 0.05)
                place(bass, sub, t0, 0.45)
                for k, f in enumerate(eighths):
                    place(lead_bus, vocal_chop(f * 2, tl.BEAT / 2 * 0.85, 1.0, k), t0 + k * tl.BEAT / 2)
                    place(lead_bus, fm_bell(f * 2, 0.4, 0.6), t0 + k * tl.BEAT / 2)

        else:  # "cyber"
            if reveal:            # sequencer arp + reese only once the artists appear
                op = 600 + 5000 * clamp_(t0 / tl.BUILD[0])
                for sidx in range(8):
                    nm = chord_notes([(v + [v[1]])[[0, 1, 2, 3, 4, 3, 2, 1][sidx]]], 1)[0]
                    place(synth, seq_arp(note(nm), cutoff=op), t0 + sidx * tl.BEAT / 4, 0.9)
                place(bass, reese(root, HALF * 1.0, 1.0, move=0.7), t0)
            if intro:             # gentle, calm opening: soft pad, harp, a distant bell carrying the theme
                pad_ = lp(chord_saw(chord_notes(v, 1), HALF * 1.05, voices=5, detune=0.15, cutoff=900 if prelude else 1400), 1400)
                g_pad = 0.25 + 0.3 * (t0 / tl.OFF) if prelude else 0.55
                place(synth, pad_ * A.adsr(len(pad_), 0.3, 0.2, 0.9, 0.3), t0, g_pad)
                place(send, pad_, t0, 0.3)
                for k in range(2):                       # heartbeat pulse under ONE STAGE (beats 9-15)
                    tk = t0 + k * tl.BEAT
                    if 8 * tl.BEAT - 1e-6 <= tk < 16 * tl.BEAT:          # under ONE STAGE
                        place(drums, A.kick(0.6), tk, 0.25 + 0.5 * (tk - 8 * tl.BEAT) / (8 * tl.BEAT))
                if abs(t0 - 4 * HALF) < 1e-6:            # riser from ONE STAGE into the entrance
                    place(fx, A.riser(tl.INTRO[1] - 8 * tl.BEAT), 8 * tl.BEAT, 0.7)
                for sidx in range(4 if not prelude else 0):   # (as in the approved version)
                    nm = chord_notes([v[[0, 2, 1, 3][sidx]]], 1)[0]
                    place(synth, harp(note(nm), 0.9, 0.9), t0 + sidx * tl.BEAT / 2)
                    place(send, harp(note(nm), 0.9, 0.9), t0 + sidx * tl.BEAT / 2, 0.6)
                b_ = bell(theme, 1.8, 0.7)
                place(synth, b_, t0)
                place(send, b_, t0, 0.8)
            if reveal:
                mel = eighths if peach else [theme]
                for k, f in enumerate(mel):
                    ln = tl.BEAT / 2 * 0.9 if peach else HALF * 0.9
                    x = square(f * (2 if peach else 1), int(ln * SR), 0.25) * A.adsr(int(ln * SR), 0.005, 0.05, 0.7, 0.03) * 0.09
                    place(lead_bus, lp(x, 5000), t0 + k * tl.BEAT / 2)
            if drop:
                # growling reese bass on 8ths with filter stabs
                for k in range(4):
                    g = reese(root, tl.BEAT / 2 * 0.9, 1.3, move=4.0)
                    place(bass, g, t0 + k * tl.BEAT / 2, 1.0 if k % 2 else 0.7)
                st = stab(v, tl.BEAT / 4 * 0.9, 0.9)
                for pos in (0, 3, 6):
                    place(synth, st, t0 + pos * tl.BEAT / 4)
                for k, f in enumerate(eighths):
                    ln = tl.BEAT / 2 * 0.9
                    x = (square(f * 2, int(ln * SR), 0.25) + 0.6 * A.supersaw(f * 2, int(ln * SR), 5, 0.2))
                    x *= A.adsr(int(ln * SR), 0.003, 0.05, 0.75, 0.03) * 0.1
                    place(lead_bus, x, t0 + k * tl.BEAT / 2)
                for sidx in range(8):
                    nm = chord_notes([(v + [v[1]])[[0, 1, 2, 3, 4, 3, 2, 1][sidx]]], 2)[0]
                    place(synth, seq_arp(note(nm), cutoff=6000, gain=0.6), t0 + sidx * tl.BEAT / 4)

    if INTRO_CUES:
        intro_cues(synth, send, bass)

    # build (shared): climbing filtered stabs + theme arps
    seq = ["G", "D", "G", "A"]
    st = filtered_build_stabs(lambda i, s0: CANON_V[seq[min(3, int((s0 - tl.BUILD[0]) / HALF))]])
    place(synth, st, tl.BUILD[0], 1.3)
    place(send, st, tl.BUILD[0], 0.5)
    for t0, lab in tl.COUNTDOWN:
        nm = {"3": "A4", "2": "C#5", "1": "E5"}[lab]
        place(lead_bus, fm_bell(note(nm), 1.0, 1.6), t0)
        place(synth, stab(CANON_V["A"], tl.BEAT * 0.8), t0, 0.9)   # countdown as in the approved version (no organ / church bells)

    # glitch stutters at the end of every 2 drop bars (cyber / future)
    if style in ("cyber", "future"):
        for bar in (9, 11, 13):
            a = int(tl.T(bar, 3) * SR)
            sl = int(tl.BEAT / 8 * SR)
            chunk = synth[a:a + sl].copy()
            for r in range(8):
                synth[a + r * sl:a + (r + 1) * sl] = chunk * (1 - r / 10)

    # lead treatment
    if style == "trance":
        lead_bus = echo(lead_bus, dotted8, 0.35)
    elif style == "future":
        lead_bus = echo(lead_bus, tl.BEAT / 2, 0.3, 3)
    else:
        lead_bus = echo(bitcrush(lead_bus, bits=7, hold=3), dotted8, 0.3, 3)
    synth += lead_bus
    place(send, lead_bus, 0, 0.35)

    # outro: big D chord in the style's own colour + bells
    n = tl.DURATION - tl.OUTRO[0]
    ni = int(n * SR)
    fade = np.exp(-tt(ni) * 0.9)
    fast = np.exp(-tt(ni) * 3.0)                      # the style's chord only punctuates the impact
    if style == "future":
        big = wobble_chord(chord_notes(CANON_V["D"], 1), n, rate=1 / tl.BEAT, gain=1.4) * fast
    elif style == "cyber":
        big = stab(CANON_V["D"], n) * fast
    else:
        big = chord_saw(chord_notes(CANON_V["D"], 1) + ["D3"], n, voices=9, detune=0.28, cutoff=9000) * fast * 0.9
    place(synth, big, tl.OUTRO[0], 1.0)
    place(send, big, tl.OUTRO[0], 0.6)
    sacred_ending(synth, send, bass, drums, fx)
    return drums, bass, synth, fx, send


USE_VOICE = False                # spoken "The show begins." (retired at the client's request; asset kept)
FINAL_HIT = tl.T(15, 2)          # the bright "ta-da" that says: the show starts now


def sacred_ending(synth, send, bass, drums=None, fx=None):
    """Outro that opens up instead of closing: bells sing 'ten, te-re-ren, te-re-ren' over a rising
    G - A - D, a light groove comes back, a riser lifts into a bright D-major 'ta-da' (FINAL_HIT)."""
    t0 = tl.OUTRO[0]
    b = tl.BEAT
    s16 = b / 4
    # soft choir + (quiet) organ bed, chords rising G -> A -> D
    segs = [("G", t0, t0 + 2 * b), ("A", t0 + 2 * b, t0 + 4 * b), ("D", t0 + 4 * b, FINAL_HIT)]
    for ch, a, z in segs:
        v = CANON_V[ch]
        for nm in v[:3]:
            place(synth, organ(note(nm), z - a + 0.05, 0.35), a)
        for nm in chord_notes(v[1:], 1):
            c = choir(note(nm), z - a + 0.1, 0.7)
            place(synth, c, a)
            place(send, c, a, 0.6)
        # bright 16th plucks (hopeful sparkle)
        arp = chord_notes(v, 2)
        k = 0
        tt0 = a
        while tt0 < z - 0.01:
            place(synth, trance_pluck(note(arp[[0, 1, 2, 3, 2, 1][k % 6]]), 0.2, 0.7), tt0)
            tt0 += s16
            k += 1
        n = int((z - a) * SR)
        place(bass, np.sin(2 * np.pi * note(CANON_ROOT[ch]) * tt(n)) * A.adsr(n, 0.01, 0.1, 0.8, 0.05), a, 0.6)
    # the bell melody
    phrase = [
        ("D6", t0 + b, 1.0),
        ("F#5", t0 + 2 * b, 0.5), ("A5", t0 + 2 * b + s16, 0.5), ("D6", t0 + 2 * b + 2 * s16, 1.2),
        ("E6", t0 + 4 * b, 0.5), ("C#6", t0 + 4 * b + s16, 0.5), ("D6", t0 + 4 * b + 2 * s16, 1.2),
    ]
    for nm, ts, ln in phrase:
        f = note(nm)
        for sig, g in ((bell(f, ln, 1.2), 1.0), (harp(f, min(ln, 1.0), 1.3), 0.8), (fm_bell(f * 2, min(ln, 0.8), 0.5), 0.6)):
            place(synth, sig, ts, g)
            place(send, sig, ts, 0.6)
    # the groove comes back: kick on the beat, offbeat hats, claps on 2 & 4
    if drums is not None:
        k = 1
        while t0 + k * b < FINAL_HIT - 0.01:
            place(drums, A.kick(0.8), t0 + k * b, 0.8)
            place(drums, A.hat(open_=True), t0 + (k + 0.5) * b, 0.5)
            if k % 2 == 1:
                place(drums, A.clap(), t0 + k * b, 0.6)
            k += 1
        # snare lift in the last beat before the hit
        for i in range(4):
            place(drums, A.snare(), FINAL_HIT - b + i * s16, 0.4 + i * 0.12)
    if fx is not None:
        rl = FINAL_HIT - (t0 + 4 * b)
        place(fx, A.riser(rl), t0 + 4 * b, 1.0)
    # harp glissando up into the hit
    gl = ["D5", "E5", "F#5", "A5", "B5", "C#6", "D6", "E6", "F#6", "A6", "B6", "D7"]
    for i, nm in enumerate(gl):
        ts = FINAL_HIT - 0.34 + i * 0.028
        place(synth, harp(note(nm), 0.8, 0.8), ts)
        place(send, harp(note(nm), 0.8, 0.8), ts, 0.6)
    # TA-DA: bright D major (add9) stab + bells + crash, ringing to the end
    n = tl.DURATION - FINAL_HIT
    ni = int(n * SR)
    env = np.exp(-tt(ni) * 1.6)
    big = stab(["D4", "E4", "F#4", "A4", "D5"], n, 1.3) * env
    place(synth, big, FINAL_HIT)
    place(send, big, FINAL_HIT, 0.7)
    for nm in ["D6", "A6"]:
        place(synth, bell(note(nm), n, 1.2), FINAL_HIT)
        place(synth, fm_bell(note(nm), n, 0.8), FINAL_HIT)
    for nm in ["F#4", "A4", "D5", "F#5"]:
        c = choir(note(nm), n, 0.9)
        place(synth, c, FINAL_HIT)
        place(send, c, FINAL_HIT, 0.7)
    place(bass, np.sin(2 * np.pi * note("D2") * tt(ni)) * env, FINAL_HIT, 0.9)
    if drums is not None:
        place(drums, A.kick(1.1), FINAL_HIT, 1.0)
        crash = hp(rng.standard_normal(ni), 4000) * np.exp(-tt(ni) * 2.2) * 0.35
        place(drums, crash, FINAL_HIT)


def clamp_(x):
    return max(0.0, min(1.0, x))



# ------------------------------------------------------------- EPIC: dark, cool, cinematic (A minor, 145 BPM)
EPIC_PROG = ["Am", "F", "Dm", "E"]
EPIC_V = {"Am": ["A2", "E3", "A3", "C4"], "F": ["F2", "C3", "F3", "A3"],
          "Dm": ["D2", "A2", "D3", "F3"], "E": ["E2", "B2", "E3", "G#3"]}
EPIC_ROOT = {"Am": "A1", "F": "F1", "Dm": "D2", "E": "E1"}
EPIC_HOOK = {"Am": ["A4", "C5", "E5", "D5"], "F": ["C5", "A4", "F4", "A4"],
             "Dm": ["D5", "F5", "A5", "G5"], "E": ["G#4", "B4", "E5", "B4"]}


def braam(notes, length, gain=1.0):
    """Cinematic low brass 'BWAAM': detuned saws + square, slow bright swell, driven."""
    n = int(length * SR)
    t = tt(n)
    out = np.zeros(n)
    for nm in notes:
        f = note(nm)
        out += A.supersaw(f, n, voices=5, detune=0.12) + 0.6 * square(f, n, 0.5) + 0.5 * A.saw(f / 2, n)
    cut = 250 + 1600 * np.clip(t / 0.18, 0, 1) * np.exp(-t * 1.2)
    w = (cut - 250) / 1600
    y = lp(out, 1900) * w + lp(out, 250) * (1 - w)
    y = np.tanh(y * 1.6) * A.adsr(n, 0.04, 0.3, 0.75, min(0.6, length * 0.4))
    return y * 0.16 * gain


def strings(notes, length, gain=1.0, cutoff=2600):
    n = int(length * SR)
    t = tt(n)
    out = np.zeros(n)
    for nm in notes:
        f = note(nm)
        vib = 1 + 0.003 * np.sin(2 * np.pi * 5.2 * t + f)
        out += A.supersaw(f * vib, n, voices=7, detune=0.16)
    return lp(out, cutoff) * A.adsr(n, 0.25, 0.2, 0.9, min(0.5, length * 0.3)) * 0.07 * gain


def ostinato(f, length, gain=1.0):
    """Short, dark string/saw 8th or 16th note."""
    n = int(length * SR)
    x = A.supersaw(f, n, voices=3, detune=0.1)
    return lp(x, 1500) * A.adsr(n, 0.004, 0.06, 0.5, 0.03) * 0.15 * gain


def taiko(gain=1.0):
    n = int(0.9 * SR)
    t = tt(n)
    body = np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-t * 20)) / SR) * np.exp(-t * 5)
    skin = lp(rng.standard_normal(n), 900) * np.exp(-t * 18) * 0.6
    return np.tanh((body + skin) * 1.5) * 0.8 * gain


def rumble_bass(f, beat_len, gain=1.0):
    """Hard-techno rolling bass: three distorted 16ths after the kick."""
    n = int(beat_len * SR)
    out = np.zeros(n)
    step = n // 4
    for k in (1, 2, 3):
        m = int(step * 0.9)
        seg = np.tanh((np.sin(2 * np.pi * f * tt(m)) + 0.5 * lp(A.saw(f * 2, m), 500)) * 2.2)
        out[k * step:k * step + m] += seg * A.adsr(m, 0.002, 0.03, 0.8, 0.02)
    return out * 0.5 * gain


def tr808(f, length, gain=1.0, glide=0.0):
    """Trap 808: long sine sub with a pitch glide in, saturated so it reads on small speakers."""
    n = int(length * SR)
    t = tt(n)
    fr = f * 2 ** (glide * np.exp(-t * 14) / 12)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR)
    x = np.tanh(x * 2.2) * np.exp(-t * 1.1)
    x[: min(n, 60)] *= np.linspace(0, 1, min(n, 60))
    return x * 0.75 * gain


def gated_snare(gain=1.0):
    """80s snare: body + noise into a short bright gated room."""
    sn = A.snare()
    n = int(0.42 * SR)
    room = np.zeros(n); room[: len(sn)] = sn
    tail = hp(np.random.default_rng(3).standard_normal(n), 1500) * 0.18
    env = np.where(tt(n) < 0.26, 1.0, np.exp(-(tt(n) - 0.26) * 60))
    return (room + tail * env) * gain


def retro_lead(f, length, gain=1.0):
    """Synthwave lead: two detuned saws with vibrato, soft attack."""
    n = int(length * SR)
    t = tt(n)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.15, 0, 1)
    x = A.saw(f * vib, n) + A.saw(f * vib * 1.008, n, 0.4)
    return lp(x, 4200) * A.adsr(n, 0.02, 0.1, 0.85, 0.08) * 0.16 * gain


def hs_kick(f=55.0):
    """Hardstyle kick: punch + a distorted tonal tail at the root."""
    n = int(0.42 * SR)
    t = tt(n)
    fr = f + 220 * np.exp(-t * 30) + 600 * np.exp(-t * 220)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR)
    x = np.tanh(x * 9) * np.exp(-t * 5.0)
    return lp(x, 4500) * 0.8


def growl(f, length, rate, gain=1.0):
    """Dubstep growl: reese through a fast LFO filter + saturation."""
    n = int(length * SR)
    t = tt(n)
    x = A.saw(f, n) + A.saw(f * 1.01, n, 0.3) + 0.8 * square(f / 2, n)
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * rate * t - np.pi / 2)
    y = lp(x, 3500) * lfo + lp(x, 250) * (1 - lfo)
    return np.tanh(y * 2.5) * A.adsr(n, 0.005, 0.05, 0.9, 0.03) * 0.32 * gain


def supersaw_lead(f, length, gain=1.0):
    n = int(length * SR)
    x = A.supersaw(f, n, voices=7, detune=0.22) + 0.5 * A.supersaw(f * 2, n, voices=5, detune=0.18)
    return lp(x, 7500) * A.adsr(n, 0.01, 0.1, 0.85, 0.06) * 0.11 * gain


GENRES = ("hardstyle", "dubstep", "dnb", "bigroom", "psy")


def epic(flavor="epic"):
    """flavor: 'epic' (cinematic), 'techno' (dark minimal acid), 'future' (bright future-bass / EDM).
    Same timeline, hits and sound design in every flavor so the picture stays in sync."""
    drums, bass, synth, fx, send = (np.zeros(N) for _ in range(5))
    TK, FU = flavor == "techno", flavor == "future"
    SW, TR = flavor == "synthwave", flavor == "trap"
    B = tl.BEAT
    # whole timeline per bar (prelude bars are negative)
    pre = int(round(tl.OFF / tl.BAR))
    for bar in range(-pre, 16):
        if bar in tl.SKIP:
            continue
        t0 = tl.T(bar)
        ch = EPIC_PROG[bar % 4]
        v = EPIC_V[ch]
        root = note(EPIC_ROOT[ch])
        L = tl.BAR
        prelude = bar < 0
        cards = 0 <= bar < 2
        reveal = 2 <= bar < 6
        peach = 4 <= bar < 6
        build = 6 <= bar < 8
        drop = 8 <= bar < 14
        if bar >= 14:
            continue
        if SW:                                        # ---- SYNTHWAVE: neon 80s - pads, arps, pulsing bass, gated snare, lead
            pad = chord_saw(chord_notes(v, 1), L * 1.02, voices=7, detune=0.16, cutoff=1500 if prelude else 3200)
            pad = pad * A.adsr(len(pad), 0.25, 0.1, 0.9, 0.2) * (0.45 if prelude else 0.6)
            place(synth, pad, t0); place(send, pad, t0, 0.6)
            arp = [note(n_) for n_ in chord_notes(v, 2)]
            if not prelude:
                for s_ in range(16):                  # 16th arpeggio up/down
                    f_ = arp[[0, 1, 2, 3, 2, 1, 0, 1][s_ % 8] % len(arp)]
                    place(synth, seq_arp(f_, B / 4 * 0.9, 2500 + 2500 * (bar >= 8), 0.8), t0 + s_ * B / 4)
                    place(send, seq_arp(f_, B / 4 * 0.9, 2500, 0.4), t0 + s_ * B / 4 + B * 0.75)   # dotted echo
            if reveal or drop or build:               # 8th-note pulsing bass, octave jumps
                for e in range(8):
                    if t0 + e * B / 2 < tl.BLACKOUT[0] or drop:
                        m = int(B / 2 * 0.85 * SR)
                        f_ = root * (2 if e % 2 else 1)
                        place(bass, lp(A.saw(f_, m), 900) * A.adsr(m, 0.003, 0.08, 0.6, 0.03) * 0.5, t0 + e * B / 2)
            if drop:                                  # lead plays the hook, an octave above
                for k, nm in enumerate(EPIC_HOOK[ch]):
                    ld = retro_lead(note(nm), B * 0.95, 1.3)
                    place(synth, ld, t0 + k * B); place(send, echo(ld, B * 0.75, 0.35, 3), t0 + k * B, 0.5)
                if bar % 2 == 0:
                    place(synth, braam(v[:3], L, 0.5), t0)
            if cards and bar == 1:
                place(fx, A.riser(L), t0, 0.8)
            continue
        if flavor in GENRES and (reveal or drop):     # ---- festival genres: cinematic bed + genre groove
            G = flavor
            place(synth, strings(chord_notes(v, 1 if drop else 0), L * 1.02, 1.1 if drop else 0.8, 3000 if drop else 2200), t0)
            if drop or bar in (2, 4):
                place(synth, braam(v[:3], L * 0.95, 1.1 if drop else 0.9), t0)
                place(send, braam(v[:3], L * 0.95, 1.1), t0, 0.5)
            if drop:
                for nm in chord_notes(v[1:], 1):
                    c = choir(note(nm), L * 1.05, 0.7); place(synth, c, t0); place(send, c, t0, 0.6)
            if G == "hardstyle":
                for k in range(4):                    # off-beat reverse-bass 'dum'
                    m = int(B / 2 * 0.9 * SR)
                    rb = lp(A.saw(root * 2, m), 600) * np.linspace(0.2, 1, m) ** 2 * 0.55
                    place(bass, rb, t0 + (k + 0.5) * B)
                if drop:
                    for k, nm in enumerate(EPIC_HOOK[ch]):
                        ld = supersaw_lead(note(nm), B * 0.9, 1.4)
                        place(synth, ld, t0 + k * B); place(send, ld, t0 + k * B, 0.5)
            elif G == "dubstep":
                rates = (2 / B, 4 / B, 1 / B, 8 / B)
                if drop:
                    for k in range(4):
                        place(bass, growl(root * 2, B * 0.95, rates[(bar + k) % 4], 1.3), t0 + k * B)
                    place(bass, np.sin(2 * np.pi * 45 * tt(int(1.2 * SR))) * np.exp(-tt(int(1.2 * SR)) * 2.5), t0, 1.0)
                else:
                    place(bass, reese(root, L * 0.95, 0.9, move=0.5), t0)
            elif G == "dnb":
                place(bass, reese(root, L * 0.95, 1.2, move=1.2 if drop else 0.4), t0)
                if drop:
                    for k, nm in enumerate(EPIC_HOOK[ch]):
                        ld = lead(note(nm), B * 0.9, 0.9); place(synth, lp(ld, 6000), t0 + k * B); place(send, ld, t0 + k * B, 0.5)
            elif G == "bigroom":
                for k in range(4):
                    place(bass, gallop_bass(root, B, 0.8), t0 + k * B)
                    place(synth, chord_saw(chord_notes(v, 1), B * 0.25, cutoff=7000) * 0.7, t0 + (k + 0.5) * B)
                if drop:
                    for k, nm in enumerate(EPIC_HOOK[ch]):
                        ld = supersaw_lead(note(nm), B * 0.45, 1.6)
                        place(synth, ld, t0 + k * B); place(synth, ld * 0.7, t0 + (k + 0.5) * B); place(send, ld, t0 + k * B, 0.5)
            elif G == "psy":
                for k in range(4):
                    place(bass, gallop_bass(root, B, 1.0), t0 + k * B)
                for s_ in range(16):
                    f_ = root * (4, 4, 6, 4, 8, 4, 6, 3)[s_ % 8]
                    place(synth, seq_arp(f_, B / 4 * 0.85, 1200 + 4500 * abs(np.sin((bar * 16 + s_) * 0.21)), 1.2 if drop else 0.7), t0 + s_ * B / 4)
                if drop:
                    for k in (0, 2):
                        fb = fm_bell(note(EPIC_HOOK[ch][k]), B * 1.8, 1.2); place(synth, fb, t0 + k * B); place(send, fb, t0 + k * B, 0.6)
            continue
        if TR:                                        # ---- TRAP: half-time, 808 slides, dark bells, hat rolls
            if prelude or cards:
                pd = chord_saw(chord_notes(v, 1), L * 1.02, cutoff=1100) * A.adsr(int(L * 1.02 * SR), 0.4, 0.1, 0.9, 0.3) * 0.4
                place(synth, pd, t0); place(send, pd, t0, 0.6)
            if not prelude:                           # dark bell motif (2 per bar, more in the drop)
                motif = EPIC_HOOK[ch]
                hits = range(4) if drop else (0, 2)
                for k in hits:
                    fb = fm_bell(note(motif[k]) / (1 if drop else 2), B * 1.6, 1.4 if drop else 1.0)
                    place(synth, fb, t0 + k * B); place(send, fb, t0 + k * B, 0.6)
            if reveal or drop:                        # 808: downbeat + the 'and' of 3, slide on bar 2
                place(bass, tr808(root, B * 2.4, 1.0, glide=-5 if drop else 0), t0)
                place(bass, tr808(root * (1.5 if bar % 2 else 1.0), B * 1.4, 0.9, glide=7 if bar % 2 else 0), t0 + 2.5 * B)
            if drop:
                c_ = chord_saw(chord_notes(v[1:], 1), L, cutoff=2400) * 0.3
                place(synth, c_, t0); place(send, c_, t0, 0.5)
            if cards and bar == 1:
                place(fx, A.riser(L), t0, 0.8)
            continue
        if prelude and TK:                            # dark rumble + filtered acid ticks
            place(bass, np.sin(2 * np.pi * note("A1") * tt(int(L * SR))) * A.adsr(int(L * SR), 0.5, 0.1, 0.9, 0.3), t0, 0.6)
            for s_ in range(16):
                place(synth, seq_arp(root * 4, B / 4 * 0.6, 900 + 60 * s_, 0.7), t0 + s_ * B / 4)
        elif prelude and FU:                          # airy supersaw pad
            pd = chord_saw(chord_notes(v, 1), L * 1.02, cutoff=1800) * A.adsr(int(L * 1.02 * SR), 0.4, 0.1, 0.9, 0.3) * 0.5
            place(synth, pd, t0); place(send, pd, t0, 0.6)
        elif prelude:                                 # dark drone, low strings, distant choir
            place(bass, np.sin(2 * np.pi * note("A1") * tt(int(L * SR))) * A.adsr(int(L * SR), 0.5, 0.1, 0.9, 0.3), t0, 0.5)
            place(synth, strings(chord_notes(v, 0), L * 1.02, 0.8, 1200), t0)
            for nm in ("A3", "E4"):
                c = choir(note(nm), L * 1.05, 0.5)
                place(synth, c, t0)
                place(send, c, t0, 0.6)
        if cards and (TK or FU):                      # pulse + taiko (same hits as the epic version)
            for k in range(8):
                if TK:
                    place(synth, seq_arp(root * 4, B / 2 * 0.5, 1400, 1.0), t0 + k * B / 2)
                else:
                    place(synth, trance_pluck(root * 4 * (1.5 if k % 2 else 1), B / 2 * 0.9, 0.9), t0 + k * B / 2)
            for k in (0, 2):
                place(drums, taiko(0.7), t0 + k * B)
            if bar == 1:
                for k in range(4):
                    place(drums, hard_kick(), t0 + k * B, 0.3 + 0.12 * k)
                place(fx, A.riser(L), t0, 0.8)
        elif cards:                                   # pulsing low string ostinato + taiko
            place(synth, strings(chord_notes(v, 0), L * 1.02, 1.0, 1600), t0)
            for k in range(8):
                place(synth, ostinato(root * 4, B / 2 * 0.9, 0.9), t0 + k * B / 2)
            for k in (0, 2):
                place(drums, taiko(0.7), t0 + k * B)
            if bar == 0:
                place(synth, braam(v[:3], L, 0.8), t0)
                place(send, braam(v[:3], L, 0.8), t0, 0.4)
            if bar == 1:
                for k in range(4):
                    place(drums, hard_kick(), t0 + k * B, 0.3 + 0.12 * k)
                place(fx, A.riser(L), t0, 0.8)
        if reveal and (TK or FU):
            for k in range(4):
                place(bass, (rumble_bass if TK else gallop_bass)(root, B, 0.9), t0 + k * B)
            arp = chord_notes(v, 1)
            for s_ in range(16):
                f_ = note(arp[[0, 2, 1, 3][s_ % 4]])
                if TK:
                    place(synth, seq_arp(f_ / 2, B / 4 * 0.7, 1200 + 2500 * (s_ / 16), 1.1), t0 + s_ * B / 4)
                else:
                    place(synth, trance_pluck(f_, B / 4 * 0.9, 0.9), t0 + s_ * B / 4)
            if FU:
                pd = chord_saw(chord_notes(v, 1), L, cutoff=2600) * 0.35
                place(synth, gate(pd, B / 4, [0, 1, 1, 1]), t0); place(send, pd, t0, 0.3)
            # cinematic bed: low strings + a braam on each reveal downbeat (scale under the groove)
            place(synth, strings(chord_notes(v, 0), L * 1.02, 0.7, 1800 if TK else 2600), t0)
            if bar in (2, 4):
                place(synth, braam(v[:3], L, 0.9), t0); place(send, braam(v[:3], L, 0.9), t0, 0.4)
        elif reveal:                                  # driving: hard kick, rolling bass, dark arp, strings
            place(synth, strings(chord_notes(v, 1 if peach else 0), L * 1.02, 1.0, 2200), t0)
            for k in range(4):
                place(bass, rumble_bass(root, B, 0.9), t0 + k * B)
            arp = chord_notes(v, 1)
            for s in range(16):
                place(synth, ostinato(note(arp[[0, 2, 1, 3][s % 4]]), B / 4 * 0.85, 0.8), t0 + s * B / 4)
            if peach:
                for nm in chord_notes(v[1:], 1):
                    c = choir(note(nm), L * 1.05, 0.6)
                    place(synth, c, t0)
                    place(send, c, t0, 0.5)
            if bar in (2, 4):
                place(synth, braam(v[:3], L, 1.1), t0)
        if build and (TK or FU):
            for k in range(8 if bar == 6 else 16):
                st = B / 2 if bar == 6 else B / 4
                if t0 + k * st < tl.BLACKOUT[0]:
                    if TK:
                        place(synth, seq_arp(root * 2, st * 0.7, 1500 + 5000 * (bar - 6 + k / 16), 1.2), t0 + k * st)
                    else:
                        place(synth, trance_pluck(root * (4 if bar == 6 else 8), st * 0.85, 1.0), t0 + k * st)
            for k in range(4):
                place(drums, taiko(0.5 + 0.15 * k), t0 + k * B)
            place(synth, strings(chord_notes(v, 1), L * 1.02, 1.1, 2000 + 2500 * (bar - 6)), t0)
            if bar == 7:
                for nm in chord_notes(v[1:], 1):
                    c = choir(note(nm), L, 0.6); place(synth, c, t0); place(send, c, t0, 0.7)
        elif build:                                   # rising strings, toms
            place(synth, strings(chord_notes(v, 1), L * 1.02, 1.2, 2000 + 2500 * (bar - 6)), t0)
            for k in range(8 if bar == 6 else 16):
                st = B / 2 if bar == 6 else B / 4
                if t0 + k * st < tl.BLACKOUT[0]:
                    place(synth, ostinato(root * (4 if bar == 6 else 8), st * 0.85, 1.0), t0 + k * st)
            for k in range(4):
                place(drums, taiko(0.5 + 0.15 * k), t0 + k * B)
        if drop and TK:                               # dark acid techno: reese, off-beat stabs, acid line
            for k in range(4):
                place(bass, reese(root, B / 2 * 0.9, 1.25, move=4.0), t0 + (k + 0.5) * B)
                place(bass, rumble_bass(root, B, 0.7), t0 + k * B)
                place(synth, lp(stab(v[1:], B * 0.22, 1.0), 2600), t0 + (k + 0.5) * B)
            for s_ in range(16):
                f_ = root * (2, 4, 2, 3)[s_ % 4]
                place(synth, seq_arp(f_, B / 4 * 0.8, 900 + 3800 * abs(np.sin((bar * 16 + s_) * 0.35)), 1.3), t0 + s_ * B / 4)
            for s_ in range(16):
                place(drums, lp(A.hat(), 9000), t0 + s_ * B / 4, 0.18 + 0.1 * (s_ % 2))
            place(drums, taiko(0.6), t0)
        if drop and (TK or FU):                       # epic layer under both: braam, strings, choir, wide supersaw
            place(synth, braam(v[:3], L * 0.95, 1.2 if TK else 1.0), t0)
            place(send, braam(v[:3], L * 0.95, 1.2), t0, 0.5)
            place(synth, strings(chord_notes(v, 1), L * 1.02, 1.1, 2400 if TK else 3200), t0)
            for nm in chord_notes(v[1:], 1):
                c = choir(note(nm), L * 1.05, 0.7 if TK else 0.8)
                place(synth, c, t0); place(send, c, t0, 0.7)
            if TK:                                   # a dark hook on top of the acid: low brass-like lead
                for k, nm in enumerate(EPIC_HOOK[ch]):
                    ld = lp(lead(note(nm) / 2, B * 0.9, 0.9), 2600)
                    place(synth, ld, t0 + k * B); place(send, ld, t0 + k * B, 0.45)
            else:                                    # future: soaring supersaw lead doubling the hook
                for k, nm in enumerate(EPIC_HOOK[ch]):
                    ld = lead(note(nm), B * 0.9, 0.7)
                    place(synth, lp(ld, 7000), t0 + k * B); place(send, ld, t0 + k * B, 0.5)
            if bar % 2 == 0:
                place(bass, np.sin(2 * np.pi * 45 * tt(int(0.9 * SR))) * np.exp(-tt(int(0.9 * SR)) * 3.5), t0, 1.0)   # sub drop
        if drop and FU:                             # future bass: wobble chords, vocal chop hook, supersaws
            for k in range(4):
                place(synth, wobble_chord(chord_notes(v[1:], 1), B * 0.95, 2 / B, 1.4), t0 + k * B)
                place(bass, rumble_bass(root, B, 0.8), t0 + k * B)
            for k, nm in enumerate(EPIC_HOOK[ch]):
                vc = vocal_chop(note(nm), B * 0.42, 1.0, vowel=k)
                place(synth, vc, t0 + k * B); place(synth, vc * 0.6, t0 + (k + 0.5) * B)
                place(send, vc, t0 + k * B, 0.5)
            ss = chord_saw(chord_notes(v, 2), L, cutoff=7000) * 0.25
            place(synth, gate(ss, B / 4, [0, 1, 0, 1]), t0); place(send, ss, t0, 0.25)
            place(drums, taiko(0.6), t0)
        elif drop and not TK:                         # huge: braam, choir, strings, hook, reese, hard kick
            place(synth, braam(v[:3], L * 0.95, 1.4), t0)
            place(send, braam(v[:3], L * 0.95, 1.4), t0, 0.4)
            place(synth, strings(chord_notes(v, 1), L * 1.02, 1.4, 3000), t0)
            for nm in chord_notes(v[1:], 1):
                c = choir(note(nm), L * 1.05, 0.9)
                place(synth, c, t0)
                place(send, c, t0, 0.6)
            for k, nm in enumerate(EPIC_HOOK[ch]):
                ld = lead(note(nm), B * 0.9, 0.8)
                place(synth, lp(ld, 5000), t0 + k * B)
                place(send, ld, t0 + k * B, 0.35)
            for k in range(4):
                place(bass, reese(root, B / 2 * 0.9, 1.1, move=3.0), t0 + (k + 0.5) * B)
                place(bass, rumble_bass(root, B, 0.6), t0 + k * B)
            place(drums, taiko(0.8), t0)
            if bar % 2 == 1:
                for k in range(4):
                    place(drums, taiko(0.4 + 0.12 * k), t0 + 3 * B + k * B / 4)
    if SW:                                            # synthwave drums: kick 1 & 3, gated snare 2 & 4, 8th hats
        for bar in tl.bars(2, 6) + list(range(8, 14)):
            for k in range(4):
                if k in (0, 2):
                    place(drums, A.kick(0.9), tl.T(bar, k), 1.0)
                else:
                    place(drums, gated_snare(), tl.T(bar, k), 0.9); place(send, gated_snare(), tl.T(bar, k), 0.5)
                for h in (0, 0.5):
                    place(drums, A.hat(), tl.T(bar, k + h), 0.35 + 0.15 * (h > 0))
    elif TR:                                          # trap drums: kick w/ 808, clap on 3, 16th hats with rolls
        for bar in tl.bars(2, 6) + list(range(8, 14)):
            place(drums, A.kick(1.1), tl.T(bar), 1.0)
            place(drums, A.kick(0.9), tl.T(bar, 2.5), 0.7)
            place(drums, A.clap(), tl.T(bar, 2), 1.0); place(drums, A.snare(), tl.T(bar, 2), 0.6)
            place(send, A.clap(), tl.T(bar, 2), 0.5)
            for s_ in range(16):
                place(drums, A.hat(), tl.T(bar, s_ / 4), 0.35 + 0.15 * (s_ % 2 == 0))
            if bar % 2 == 1:                           # triplet roll into the next bar
                for r in range(6):
                    place(drums, A.hat(), tl.T(bar, 3) + r * tl.BEAT / 6, 0.3 + 0.05 * r)
    if flavor in GENRES:                              # genre drum patterns in the reveals and the drop
        for bar in tl.bars(2, 6) + list(range(8, 14)):
            dr = bar >= 8
            for k in range(4):
                tb = tl.T(bar, k)
                if flavor in ("hardstyle", "bigroom", "psy"):
                    place(drums, hs_kick() if flavor == "hardstyle" else hard_kick(), tb, 1.0 if dr else 0.85)
                    if k in (1, 3) and flavor != "psy":
                        place(drums, A.clap(), tb, 0.9); place(send, A.clap(), tb, 0.4)
                    place(drums, lp(A.hat(open_=True), 9000), tb + tl.BEAT / 2, 0.45)
                elif flavor == "dubstep":
                    if k == 0:
                        place(drums, hard_kick(), tb, 1.0)
                    if k == 2:
                        place(drums, A.snare(), tb, 1.2); place(drums, A.clap(), tb, 0.9); place(send, A.snare(), tb, 0.6)
                    for h in (0, 0.5):
                        place(drums, A.hat(), tb + h * tl.BEAT, 0.3)
                elif flavor == "dnb":
                    if k == 0 or (k == 2 and dr):
                        place(drums, hard_kick(), tb + (0.5 * tl.BEAT if k == 2 else 0), 0.95)
                    if k in (1, 3):
                        place(drums, A.snare(), tb, 1.1); place(send, A.snare(), tb, 0.5)
                    for h in range(4):
                        place(drums, A.hat(), tb + h * tl.BEAT / 4, 0.22 + 0.12 * (h % 2))
    kick_list = [] if (SW or TR or flavor in GENRES) else tl.KICKS
    clap_list = [] if (SW or TR or flavor in GENRES) else tl.CLAPS
    # kicks (hard), claps, dark hats (low-passed)
    for k in kick_list:
        if min(abs(k - i) for i in tl.IMPACTS) < 0.01:      # the hit carries the low end there: no stacking
            continue
        place(drums, hard_kick(), k, 1.0 if k >= tl.DROP[0] else 0.8)
    for c in clap_list:
        place(drums, lp(A.clap(), 4500), c, 0.8)
    for bar in ([] if (SW or TR or flavor in GENRES) else tl.bars(2, 6) + list(range(8, 14))):
        for k in range(4):
            place(drums, lp(A.hat(open_=True), 6000), tl.T(bar, k + 0.5), 0.45)
    # build: snare roll, riser, countdown hits, the '0'
    for i, s_ in enumerate(tl.SNARE_ROLL):
        place(drums, lp(A.snare(), 6000), s_, 0.6 + 0.6 * i / len(tl.SNARE_ROLL))
    place(fx, A.riser(tl.BLACKOUT[0] - tl.BUILD[0]), tl.BUILD[0], 1.1)
    # cinematic impacts: taiko + low braam, one step higher on each hit (no kick, no bells)
    for (t0, lab), ch in zip(tl.COUNTDOWN, (["A1", "E2", "A2"], ["C2", "G2", "C3"], ["E2", "B2", "E3"])):
        place(drums, taiko(1.0), t0, 1.15)
        place(drums, taiko(0.7), t0 + 0.012, 0.8)
        if SW:
            place(drums, gated_snare(1.3), t0); place(send, gated_snare(), t0, 0.7)
            place(synth, chord_saw(ch, tl.BEAT * 0.9, cutoff=3000) * 0.6, t0)
        elif TR:
            place(bass, tr808(note(ch[0]), tl.BEAT * 0.95, 1.1, glide=-12), t0)
            place(drums, A.clap(), t0, 1.0)
        else:
            place(synth, braam(ch, tl.BEAT * 0.95, 1.25), t0)
            place(send, braam(ch, tl.BEAT * 0.95, 0.6), t0)
    # the silent beat: an inhale (reverse swell) and a low pressure drop - nothing bright
    place(fx, A.reverse_swell(tl.BLACKOUT[1] - tl.BLACKOUT[0]), tl.BLACKOUT[0], 1.1)
    place(fx, pressure_drop(), tl.BLACKOUT[0], 1.6)
    place(fx, power_up(), tl.DROP[0], 0.9)            # android boot hum under the drop
    # ---- sound design synced to the picture
    for ts in (tl.GANMA[0], tl.PEACH[0], tl.BUILD[0], tl.DROP[0], tl.T(10), tl.OUTRO[0]):
        place(fx, hud_ticks(), ts + 0.02, 0.35)       # HUD readouts decoding: metallic ticks
    place(fx, whoosh(0.5, up=False), tl.DROP[0], 0.55)                       # warp rush on the drop
    for b in (10, 12):
        place(fx, whoosh(0.35, up=False), tl.T(b) - 0.05, 0.35)
    place(fx, thoom(), tl.DROP[0] + 0.15, 0.8)        # nested triangles complete
    fz0, fz1 = tl.DROP[0] + tl.BEAT + 0.13, tl.DROP[0] + 2 * tl.BEAT
    # (time-freeze suck-in removed together with the freeze)
    place(fx, thoom(), tl.OUTRO[0] + 4 * tl.BEAT + tl.BEAT / 2, 0.6)    # emblem lights (render.FINAL_NOTE)
    # impacts on section hits: a clean cinematic hit (no saturation) - the reveal effect sound
    for t0 in tl.IMPACTS:
        place(fx, cine_hit(), t0, 0.75)
        place(send, cine_hit(tail_only=True), t0, 0.45)
    # outro: last epic chord, taiko roll, ring out
    t0 = tl.OUTRO[0]
    n = tl.DURATION - t0
    if TK or FU:                                     # grand ending under both: braam, choir, strings
        place(synth, braam(["A2", "E3", "A3", "C4"], n, 1.3), t0); place(send, braam(["A2", "E3", "A3", "C4"], n, 1.3), t0, 0.5)
        for nm in ("A3", "C4", "E4", "A4"):
            c = choir(note(nm), n, 0.9); place(synth, c, t0); place(send, c, t0, 0.7)
        place(synth, strings(["A2", "E3", "A3", "C4", "E4"], n, 1.2, 2600), t0)
    if TK:
        place(bass, reese(note("A1"), n, 1.2, move=1.5), t0)
        for k in range(int(n / tl.BEAT)):
            if t0 + k * tl.BEAT < FINAL_HIT - 0.3:
                place(drums, hard_kick(), t0 + k * tl.BEAT, 0.9)
                place(synth, lp(stab(["A3", "C4", "E4"], tl.BEAT * 0.22, 1.0), 2600), t0 + (k + 0.5) * tl.BEAT)
    if flavor in GENRES:                              # genre tail on top of the grand chord below
        for k in range(int(n / tl.BEAT)):
            if t0 + k * tl.BEAT < FINAL_HIT - 0.3:
                place(drums, hs_kick() if flavor == "hardstyle" else hard_kick(), t0 + k * tl.BEAT, 0.8)
        lf = {"hardstyle": supersaw_lead, "bigroom": supersaw_lead, "dnb": lead, "dubstep": lead, "psy": lead}[flavor]
        for k, nm in enumerate(("E5", "D5", "C5", "A4")):
            ld = lf(note(nm), tl.BEAT * (0.9 if k < 3 else 2.4), 1.0)
            place(synth, lp(ld, 6500), t0 + k * tl.BEAT); place(send, ld, t0 + k * tl.BEAT, 0.5)
    if TK:
        pass                                          # (techno's tail is above)
    elif SW:                                          # big neon pad chord + the lead's last phrase + gated snares
        pd = chord_saw(["A2", "E3", "A3", "C4", "E4"], n, voices=7, detune=0.16, cutoff=3600) * A.adsr(int(n * SR), 0.05, 0.2, 0.9, 0.6) * 0.75
        place(synth, pd, t0); place(send, pd, t0, 0.7)
        for k, nm in enumerate(("E5", "D5", "C5", "A4")):
            ld = retro_lead(note(nm), tl.BEAT * (0.95 if k < 3 else 2.5), 1.3)
            place(synth, ld, t0 + k * tl.BEAT); place(send, echo(ld, tl.BEAT * 0.75, 0.35, 3), t0 + k * tl.BEAT, 0.5)
        for k in range(int(n / tl.BEAT)):
            if t0 + k * tl.BEAT < FINAL_HIT - 0.3:
                place(drums, A.kick(0.9) if k % 2 == 0 else gated_snare(), t0 + k * tl.BEAT, 0.9)
    elif TR:                                          # long 808 + dark bells, the last hat roll into the hit
        place(bass, tr808(note("A1"), n, 1.1, glide=-7), t0)
        for k, nm in enumerate(("A4", "C5", "E5", "A5")):
            fb = fm_bell(note(nm), 2.0, 1.4); place(synth, fb, t0 + k * tl.BEAT); place(send, fb, t0 + k * tl.BEAT, 0.6)
        pd = chord_saw(["A2", "E3", "A3", "C4"], n, cutoff=1400) * 0.4
        place(synth, pd, t0); place(send, pd, t0, 0.6)
        for r in range(12):
            if t0 + 2 * tl.BEAT + r * tl.BEAT / 6 < FINAL_HIT:
                place(drums, A.hat(), t0 + 2 * tl.BEAT + r * tl.BEAT / 6, 0.3 + 0.03 * r)
    elif FU:
        w_ = wobble_chord(["A3", "C4", "E4", "A4"], n, 1.5, 1.6)
        place(synth, w_, t0); place(send, w_, t0, 0.6)
        for k, nm in enumerate(("E5", "C5", "A4", "C5")):
            place(synth, vocal_chop(note(nm), tl.BEAT * 0.45, 1.0, vowel=k), t0 + k * tl.BEAT)
    else:
        for nm_set, g in ((["A2", "E3", "A3", "C4"], 1.5),):
            place(synth, braam(nm_set, n, g), t0)
            place(send, braam(nm_set, n, g), t0, 0.5)
        for nm in ("A3", "C4", "E4", "A4"):
            c = choir(note(nm), n, 1.0)
            place(synth, c, t0)
            place(send, c, t0, 0.7)
        place(synth, strings(["A2", "E3", "A3", "C4", "E4"], n, 1.4, 2500), t0)
    for k in range(12):
        place(drums, taiko(0.4 + 0.05 * k), FINAL_HIT - 0.6 + k * 0.05)
    place(drums, taiko(1.2), FINAL_HIT)
    place(fx, A.impact(), FINAL_HIT, 1.0)
    ni = int(n * SR)
    place(bass, np.sin(2 * np.pi * note("A1") * tt(ni)) * np.exp(-tt(ni) * 0.8), t0, 0.9)
    synth = lp(synth, 9000)                           # keep the top end dark (no pop sparkle)
    # system voice: "The show begins." ends right on the final hit; music ducks under it
    vp = ROOT / "assets/audio/voice_the_show_begins.wav"
    if USE_VOICE and vp.exists():
        import wave as _w
        with _w.open(str(vp)) as w_:
            v = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, w_.getnchannels()).mean(1) / 32768
        v = v / (np.abs(v).max() + 1e-9)
        speech = 1.44                                  # spoken part (the rest is echo tail)
        v0 = FINAL_HIT - speech
        place(fx, v, v0, 1.15)
        env = np.zeros(N); i0 = int(v0 * SR); i1 = min(N, i0 + int(speech * SR))
        env[i0:i1] = 1.0
        k_ = int(0.08 * SR); env = np.convolve(env, np.ones(k_) / k_, "same")
        for bus in (synth, send, bass):
            bus *= 1 - 0.5 * env
    return drums, bass, synth, fx, send


STYLES = {"epic": epic, "techno": lambda: epic("techno"), "future": lambda: epic("future"),
          **{g: (lambda g=g: epic(g)) for g in GENRES},
          "synthwave": lambda: epic("synthwave"), "trap": lambda: epic("trap"), "canon": canon, "toccata": toccata, "hallelujah": hallelujah,
          "canon_trance": lambda: canon_variant("trance"),
          "canon_future": lambda: canon_variant("future"),
          "canon_cyber": lambda: canon_variant("cyber")}
# The classical melody has to read clearly over the drums: lift the music bus (~+8 dB)
SYNTH_GAIN = {"hardstyle": 2.2, "dubstep": 2.2, "dnb": 2.3, "bigroom": 2.2, "psy": 2.3, "epic": 2.6, "techno": 2.2, "future": 2.4, "synthwave": 1.6, "trap": 2.0, "canon": 2.5, "toccata": 2.3, "hallelujah": 2.6,
              "canon_trance": 4.5, "canon_future": 2.6, "canon_cyber": 3.6}


def main():
    names = [a for a in sys.argv[1:] if a in STYLES] or list(STYLES)
    for name in names:
        drums, bass, synth, fx, send = STYLES[name]()
        g = SYNTH_GAIN[name]
        A.mixdown(drums, bass, synth * g, fx, send * (1 + (g - 1) * 0.5), ROOT / f"output/soundtrack_{name}.wav",
                  fade_out=0.45 if name.startswith("canon_") else (0.6 if name == "epic" else 1.2))


if __name__ == "__main__":
    main()
