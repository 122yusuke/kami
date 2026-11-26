"""Synthesise an original 30 s festival-style (big-room EDM) soundtrack.

Everything is generated from scratch with numpy (no samples), so there are no
third-party music rights involved.

    python3 src/audio.py  ->  output/soundtrack.wav (48 kHz, stereo, 24-bit)
"""
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt, sosfiltfilt

import timeline as tl

SR = 48000
N = int(tl.DURATION * SR)
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(19)


# ---------------------------------------------------------------- helpers
def note(name: str) -> float:
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
             "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    pitch, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + names[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


def tt(n):
    return np.arange(n) / SR


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR * 0.45), "low", fs=SR, output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def sweep_filter(x, f0, f1, kind="high", block=512, curve=2.0):
    """Time-varying Butterworth filter (cutoff moves f0 -> f1 exponentially)."""
    out = np.zeros_like(x)
    zi = None
    n = len(x)
    for i in range(0, n, block):
        p = (i / max(n - 1, 1)) ** curve
        fc = f0 * (f1 / f0) ** p
        sos = butter(2, min(fc, SR * 0.45), kind, fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[i:i + block], zi = sosfilt(sos, x[i:i + block], zi=zi)
    return out


def saw(freq, n, phase=0.0):
    ph = (phase + np.cumsum(np.full(n, freq) if np.isscalar(freq) else freq) / SR) % 1.0
    return 2.0 * ph - 1.0


def supersaw(freq, n, voices=7, detune=0.18):
    out = np.zeros(n)
    for v in range(voices):
        d = (v - (voices - 1) / 2) / ((voices - 1) / 2)
        out += saw(freq * 2 ** (d * detune / 12), n, rng.random())
    return out / voices


def place(buf, sig, t0, gain=1.0):
    i = int(round(t0 * SR))
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def adsr(n, a=0.005, d=0.1, s=0.6, r=0.05):
    env = np.full(n, s)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = max(1, min(na, n))          # attack can't be longer than the note
    env[:na] = np.linspace(0, 1, na)
    env[na:na + nd] = np.linspace(1, s, len(env[na:na + nd]))
    if nr > 0:
        env[-nr:] *= np.linspace(1, 0, min(nr, n))
    return env


def reverb(x, seconds=2.2, decay=3.5, seed=0):
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = r.standard_normal(n) * np.exp(-decay * tt(n) / seconds * 3)
    ir = lp(ir, 7000)
    ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]


# ---------------------------------------------------------------- instruments
def kick(punch=1.0):
    n = int(0.45 * SR)
    t = tt(n)
    f = 45 + 120 * np.exp(-t * 28) + 300 * np.exp(-t * 180)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-t * 400) * 0.4
    return np.tanh((body + click) * 1.8 * punch) * 0.9


def clap():
    n = int(0.35 * SR)
    t = tt(n)
    noise = bp(rng.standard_normal(n), 900, 5000)
    env = np.zeros(n)
    for k, off in enumerate((0, 0.009, 0.018, 0.027)):
        i = int(off * SR)
        env[i:] += np.exp(-tt(n - i) * (60 if k < 3 else 14))
    return noise * env * 0.5


def snare():
    n = int(0.22 * SR)
    t = tt(n)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    noise = bp(rng.standard_normal(n), 1200, 9000) * np.exp(-t * 22)
    return (tone * 0.5 + noise) * 0.55


def hat(open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    t = tt(n)
    return hp(rng.standard_normal(n), 8000) * np.exp(-t * (14 if open_ else 70)) * 0.25


def impact():
    n = int(3.5 * SR)
    t = tt(n)
    boom = np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-t * 5)) / SR) * np.exp(-t * 1.4)
    crash = hp(rng.standard_normal(n), 3000) * np.exp(-t * 1.6) * 0.35
    thump = lp(rng.standard_normal(n), 200) * np.exp(-t * 12) * 2.0
    return np.tanh((boom * 1.4 + crash + thump) * 1.3)


def reverse_swell(length):
    n = int(length * SR)
    t = tt(n)
    x = hp(rng.standard_normal(n), 2000) * (t / length) ** 3
    return sweep_filter(x, 400, 12000, "high") * 0.6


def riser(length):
    n = int(length * SR)
    t = tt(n)
    p = t / length
    noise = sweep_filter(rng.standard_normal(n), 300, 9000, "high", curve=1.5) * p ** 2
    pitch = 220 * 2 ** (p * 3)  # 3 octaves up
    tone = supersaw(pitch, n, voices=5, detune=0.3)
    tone = sweep_filter(tone, 400, 9000, "low", curve=1.5) * p ** 2.5
    return noise * 0.5 + tone * 0.35


CHORDS = {
    "Am": ["A3", "C4", "E4", "A4"],
    "F": ["F3", "A3", "C4", "F4"],
    "C": ["G3", "C4", "E4", "G4"],
    "G": ["G3", "B3", "D4", "G4"],
}
ROOTS = {"Am": "A1", "F": "F1", "C": "C2", "G": "G1"}


def stab(chord, length):
    n = int(length * SR)
    out = np.zeros(n)
    for nm in CHORDS[chord]:
        f = note(nm)
        out += supersaw(f, n) + 0.5 * supersaw(f * 2, n, voices=5)
    env = adsr(n, 0.004, 0.08, 0.55, 0.04)
    cut = 2500 + 5500 * np.exp(-tt(n) * 9)
    # cheap dynamic filter: blend bright and dark versions with the envelope
    bright, dark = lp(out, 9000), lp(out, 1800)
    w = (cut - 1800) / (9000 - 1800)
    return (bright * w + dark * (1 - w)) * env * 0.22


def pluck(f, length=0.18):
    n = int(length * SR)
    x = saw(f, n) + 0.6 * saw(f * 1.005, n)
    return lp(x, 4500) * np.exp(-tt(n) * 18) * 0.25


def bass_note(f, length):
    n = int(length * SR)
    sub = np.sin(2 * np.pi * f * tt(n))
    grit = lp(saw(f * 2, n), 900)
    return (sub * 0.8 + grit * 0.35) * adsr(n, 0.003, 0.05, 0.8, 0.03)


def pad(chord, length):
    n = int(length * SR)
    out = np.zeros(n)
    for nm in CHORDS[chord][:3]:
        out += supersaw(note(nm), n, voices=5, detune=0.25)
    return lp(out, 1200) * adsr(n, 0.6, 0.2, 0.9, 0.5) * 0.18


# ---------------------------------------------------------------- arrangement
def build():
    drums = np.zeros(N)
    bass = np.zeros(N)
    synth = np.zeros(N)
    fx = np.zeros(N)
    send = np.zeros(N)  # reverb send

    # Intro: low drone + rumble, reverse swell into GANMA
    n = int(tl.INTRO[1] * SR)
    t = tt(n)
    drone = (np.sin(2 * np.pi * note("A1") * t) * 0.5 + lp(supersaw(note("A2"), n, 5, 0.3), 500) * 0.6)
    drone *= np.clip(t / 2.0, 0, 1) * 0.5
    place(synth, drone, 0)
    place(synth, pad("Am", tl.BAR * 2), 0, 0.8)
    place(fx, lp(rng.standard_normal(n), 120) * np.clip(t / 3, 0, 1) * 1.2, 0)
    # little glitch ticks on the two intro text cards
    for t0 in (0.0, tl.BAR):
        place(fx, hat(True) * 0.8, t0 + 0.02)
        place(send, hat(True) * 1.2, t0 + 0.02)
    place(fx, reverse_swell(1.2), tl.GANMA[0] - 1.2)

    # Impacts
    for t0 in tl.IMPACTS:
        imp = impact()
        place(fx, imp, t0, 0.9)
        place(send, imp, t0, 0.35)
    for t0 in (tl.PEACH[0],):
        place(fx, reverse_swell(0.9), t0 - 0.9, 0.8)

    # Kicks
    for k in tl.KICKS:
        place(drums, kick(1.1 if k >= tl.DROP[0] else 0.9), k)

    # Reveals: offbeat hats, arp plucks, pad
    for bar in range(2, 6):
        chord = "Am" if bar % 2 == 0 else "F"
        place(synth, pad(chord, tl.BAR), tl.T(bar), 1.0)
        for s in range(16):
            if bar < 4 and s % 2:      # GANMA: 8ths, darker
                continue
            nm = CHORDS[chord][[0, 2, 1, 3][s % 4]]
            f = note(nm) * (2 if bar >= 4 else 1)
            p = pluck(f)
            place(synth, p, tl.T(bar, s / 4), 0.9)
            place(send, p, tl.T(bar, s / 4), 0.4)
        for k in range(4):
            place(drums, hat(), tl.T(bar, k + 0.5))
            # rolling sub on offbeats
            place(bass, bass_note(note(ROOTS[chord]), tl.BEAT * 0.45), tl.T(bar, k + 0.5), 0.7)

    # Build: snare roll, stabs climbing, riser, then silence
    for i, s in enumerate(tl.SNARE_ROLL):
        g = 0.8 + 0.7 * i / len(tl.SNARE_ROLL)
        place(drums, snare(), s, g)
        place(send, snare(), s, g * 0.5)
    rlen = tl.BLACKOUT[0] - tl.BUILD[0]
    place(fx, riser(rlen), tl.BUILD[0], 1.4)
    # climbing filtered stabs: 8ths in bar 6, 16ths in bar 7 (follow the snare roll)
    nb = int(rlen * SR)
    stabs = np.zeros(nb)
    for i, s0 in enumerate(tl.SNARE_ROLL):
        chord = "Am" if s0 < tl.T(7) else "F"
        place(stabs, stab(chord, tl.BEAT / 4 * 0.9), s0 - tl.BUILD[0], 0.8 + 0.6 * i / len(tl.SNARE_ROLL))
    stabs = sweep_filter(stabs, 350, 9000, "low", curve=1.6)
    place(synth, stabs, tl.BUILD[0], 1.3)
    place(send, stabs, tl.BUILD[0], 0.5)
    for bar, chord in ((6, "Am"), (7, "F")):
        place(synth, pad(chord, tl.BAR), tl.T(bar), 1.2)
    # countdown hits
    for t0, _ in tl.COUNTDOWN:
        place(drums, kick(1.0), t0, 0.8)
        st = stab("Am", tl.BEAT * 0.8)
        place(synth, st, t0, 0.9)
        place(send, st, t0, 0.5)
    # reverse swell in the blackout (the only sound in the gap)
    place(fx, reverse_swell(tl.BLACKOUT[1] - tl.BLACKOUT[0]), tl.BLACKOUT[0], 1.0)

    # DROP
    stab_pattern = [0, 3, 6, 10, 12, 14]          # 16th positions in a bar
    stab_len = [3, 3, 4, 2, 2, 2]
    for i, chord in enumerate(tl.PROGRESSION):
        bar = 8 + i
        for pos, ln in zip(stab_pattern, stab_len):
            st = stab(chord, ln * tl.BEAT / 4 * 0.95)
            place(synth, st, tl.T(bar, pos / 4))
            place(send, st, tl.T(bar, pos / 4), 0.45)
        for k in range(4):
            place(bass, bass_note(note(ROOTS[chord]), tl.BEAT * 0.45), tl.T(bar, k + 0.5))
            place(drums, hat(open_=True), tl.T(bar, k + 0.5), 0.8)
            place(drums, hat(), tl.T(bar, k + 0.25), 0.5)
            place(drums, hat(), tl.T(bar, k + 0.75), 0.5)
        if bar in (9, 11, 13):  # small fill at the end of every 2 bars
            for s in range(4):
                place(drums, snare(), tl.T(bar, 3 + s / 4), 0.35 + s * 0.1)
    for c in tl.CLAPS:
        place(drums, clap(), c)
        place(send, clap(), c, 0.4)
    # rapid-cut section: glitch stutter ticks on every cut
    for c in tl.CUTS:
        place(fx, hp(rng.standard_normal(int(0.05 * SR)), 4000) * 0.3, c)

    # OUTRO: one last big chord ringing out
    n = int((tl.DURATION - tl.OUTRO[0]) * SR)
    big = stab("Am", n / SR) * np.exp(-tt(n) * 0.9) * 1.4
    place(synth, big, tl.OUTRO[0])
    place(send, big, tl.OUTRO[0], 0.7)
    place(bass, np.sin(2 * np.pi * note("A1") * tt(n)) * np.exp(-tt(n) * 1.2), tl.OUTRO[0], 0.9)

    return drums, bass, synth, fx, send


def sidechain_env():
    env = np.ones(N)
    n = int(tl.BEAT * SR)
    shape = 1 - 0.75 * np.exp(-tt(n) / 0.09)
    for k in tl.KICKS:
        i = int(k * SR)
        j = min(N, i + n)
        env[i:j] = np.minimum(env[i:j], shape[: j - i])
    return env


def _smooth_min(g, attack, release):
    """Gain smoothing: falls fast (attack), recovers slowly (release); both in samples."""
    out = np.empty_like(g)
    a_a, a_r = np.exp(-1 / max(1, attack)), np.exp(-1 / max(1, release))
    y = 1.0
    for i, v in enumerate(g):
        y = a_a * y + (1 - a_a) * v if v < y else a_r * y + (1 - a_r) * v
        out[i] = y
    return out


def _env(x, win):
    """Moving max of |x| over a centred window (look-ahead peak detector)."""
    from scipy.ndimage import maximum_filter1d
    return maximum_filter1d(np.abs(x), size=win, mode="nearest")


def master(st, ceiling_db=-1.5, target_rms_db=-10.0):
    """Clean, loud-safe master: no clipping on big systems.
    - steep high-pass at 30 Hz (no speaker-killing infrasonics)
    - mono low end below 120 Hz + its own slow compressor (the sub cannot spike the master)
    - look-ahead true-peak limiter (oversampled detection) instead of a tanh soft-clip
    - final ceiling -2 dBTP so AAC/MP3 encoding and playback DSP never overshoot 0 dBFS"""
    sos_hp = butter(4, 30, "hp", fs=SR, output="sos")
    st = sosfiltfilt(sos_hp, st, axis=0)
    sos_lo = butter(4, 120, "lp", fs=SR, output="sos")
    low = sosfiltfilt(sos_lo, st, axis=0)
    high = st - low
    low_m = low.mean(1)
    # low-band compressor: 4:1 above the band's 80th-percentile envelope, 10 ms attack / 150 ms release
    env = np.sqrt(sosfilt(butter(1, 12, fs=SR, output="sos"), low_m ** 2).clip(1e-12))
    thr = np.percentile(env, 80)
    g = np.where(env > thr, (thr / env) ** (1 - 1 / 4), 1.0)
    g = _smooth_min(g[::16], 10 * SR / 1000 / 16, 150 * SR / 1000 / 16).repeat(16)[: len(low_m)]
    low_m = low_m * g * 1.15
    st = high + low_m[:, None]
    # gain staging: bring the RMS to target, then limit the peaks
    rms = np.sqrt(np.mean(st ** 2))
    st *= 10 ** (target_rms_db / 20) / max(rms, 1e-9)
    ceil = 10 ** (ceiling_db / 20)
    up = resample_poly(st, 4, 1, axis=0)
    pk = np.abs(up).max(1).reshape(-1, 4).max(1)[: len(st)]       # true-peak per sample
    look = int(0.003 * SR)
    pk = _env(pk, 2 * look + 1)
    g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    g = _smooth_min(g[::8], 0.5 * SR / 1000 / 8 + 1, 90 * SR / 1000 / 8).repeat(8)[: len(st)]
    st = st * g[:, None]
    print(f"  limiter: max gain reduction {20*np.log10(max(g.min(),1e-9)):.1f} dB, "
          f"time >3 dB GR {np.mean(g < 10**(-3/20))*100:.1f}%")
    tp = np.max(np.abs(resample_poly(st, 4, 1, axis=0)))
    if tp > ceil:                                                    # safety: never above the ceiling
        st *= ceil / tp
    return st


def mixdown(drums, bass, synth, fx, send, out, sc=None, fade_out=1.2):
    """Sidechain, reverb, stereo width, soft-clip master, true-peak normalise, write 24-bit WAV."""
    sc = sidechain_env() if sc is None else sc
    wet_l = reverb(send, seed=1)
    wet_r = reverb(send, seed=2)
    dry = drums * 1.0 + bass * sc * 0.9 + synth * sc * 1.0 + fx * 0.9
    # slight stereo width on the synth bus via a short Haas delay
    d = int(0.012 * SR)
    synth_r = np.concatenate([np.zeros(d), (synth * sc)[:-d]])
    left = dry + wet_l * 0.35
    right = dry - synth * sc * 0.25 + synth_r * 0.25 + wet_r * 0.35
    st = np.stack([left, right], 1)
    st = master(st)
    # fades: 5 ms in, outro tail out over last 1.2 s
    fade = np.ones(N)
    fade[: int(0.005 * SR)] = np.linspace(0, 1, int(0.005 * SR))
    nf = int(fade_out * SR)
    fade[-nf:] = np.linspace(1, 0, nf) ** 2
    st *= fade[:, None]

    out = Path(out)
    out.parent.mkdir(exist_ok=True)
    pcm = (st * (2 ** 23 - 1)).astype(np.int32)
    raw = np.zeros((N, 2, 3), np.uint8)
    for b in range(3):
        raw[..., b] = (pcm >> (8 * b)) & 0xFF
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(raw.tobytes())
    print("wrote", out)


def main():
    mixdown(*build(), ROOT / "output/soundtrack.wav")


if __name__ == "__main__":
    main()
