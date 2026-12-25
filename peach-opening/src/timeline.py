"""Single source of truth for picture and sound: 150 BPM, beat = 0.4 s (24 frames @ 60 fps), 60.0 s."""
BPM, FPS, DUR = 150, 60, 60.0
BEAT = 60/BPM; BAR = 4*BEAT; S16 = BEAT/4
EYE, HALL, GROOVE, BUILD, DROP1, BREAK, DROP2, END = (b*BAR for b in (0, 4, 8, 14, 18, 26, 30, 36))
GAP1 = DROP1-2*BEAT                 # silence before the first drop ("PEACH")
GAP2 = DROP2-1*BEAT
STAB = (0, 3, 6, 10, 12)            # rave-stab rhythm inside a bar (16ths)
STAB_ALT = (0, 3, 6, 8, 10, 13, 14)
def in_range(t, a, b): return a <= t < b
def kicks():
    """times of every kick (used for picture punches too)"""
    k = []
    for b in range(8, 14): k += [b*BAR+i*BEAT for i in range(4)]
    for b in range(14, 16): k += [b*BAR+i*BEAT for i in range(4)]
    k += [16*BAR+i*BEAT/2 for i in range(8)]                            # doubles up in the build
    for b in range(18, 26):
        k += [b*BAR+i*BEAT for i in range(4)] if b not in (21, 25) else [b*BAR+i*S16 for i in (0, 4, 8, 11, 14)]
    for b in range(30, 36):
        k += [b*BAR+i*BEAT for i in range(4)] if b != 35 else [b*BAR+i*S16 for i in (0, 4, 8, 10, 12, 13, 14, 15)]
    return k+[END]
def stabs(): return [b*BAR+s*S16 for b in list(range(18, 26)) for s in (STAB if b % 2 == 0 else STAB_ALT)]
