"""Synthesize the FINAL CUT soundtrack: jingle, projector, SFX and narration mix."""
import wave

import numpy as np

from timeline import *  # noqa: F401,F403

SR = 44100
N = int(END * SR)
rng = np.random.default_rng(4)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def add(track, t0, sig, gain=1.0):
    i = int(t0 * SR)
    if i >= len(track):
        return
    sig = sig[: len(track) - i]
    track[i:i + len(sig)] += sig * gain


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


# ------------------------------------------------------------------ instruments

def pizz(f, dur=0.45):
    t = tt(dur)
    s = sum((1 / k ** 1.3) * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (7 + 4 * k)) for k in range(1, 7))
    return s * np.minimum(1, t / 0.003)


def reed(f, dur):
    t = tt(dur)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    s = np.sin(ph) + 0.38 * np.sin(3 * ph) + 0.18 * np.sin(5 * ph) + 0.08 * np.sin(7 * ph)
    env = np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.06).clip(0)
    return s * env


def brass(f, dur):
    t = tt(dur)
    bright = np.minimum(1, t / 0.08)
    s = sum((1 / k) * np.sin(2 * np.pi * f * k * t) * (bright if k > 3 else 1) for k in range(1, 11))
    env = np.minimum(1, t / 0.04) * np.minimum(1, (dur - t) / 0.12).clip(0)
    return s * env * 0.6


def glock(f, dur=1.2):
    t = tt(dur)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 4)


# ------------------------------------------------------------------ jingle

def jingle():
    m = np.zeros(N)
    beat = 60 / 140
    chords = [(48, (60, 64, 67)), (45, (57, 60, 64)), (41, (57, 60, 65)), (43, (55, 59, 65))]
    phrase_a = [[(76, 1), (79, 1), (84, 1.5), (83, .5)], [(81, 1), (84, 1), (81, 1), (76, 1)],
                [(77, 1), (81, 1), (84, 1.5), (81, .5)], [(79, 1), (77, .5), (76, .5), (74, 1), (71, 1)]]
    phrase_b = phrase_a[:3] + [[(79, 1), (74, 1), (72, 2)]]
    start, stop = LEADER_END, JAM + 1.0
    add(m, start, brass(mtof(60), 0.9) + brass(mtof(64), 0.9) + brass(mtof(67), 0.9), 0.22)
    t0, phrase = start + 0.9, 0
    while t0 < stop:
        mel = phrase_a if phrase % 2 == 0 else phrase_b
        for bar in range(4):
            bt = t0 + bar * 4 * beat
            root, chord = chords[bar]
            for b in range(4):
                tb = bt + b * beat
                if b % 2 == 0:
                    add(m, tb, pizz(mtof(root)), 0.5)
                else:
                    for c in chord:
                        add(m, tb, pizz(mtof(c)), 0.16)
            if bar in (0, 2) and phrase % 2 == 1:
                for c in chord:
                    add(m, bt, brass(mtof(c), beat * 0.9), 0.07)
            tn = bt
            for note, dur in mel[bar]:
                add(m, tn, reed(mtof(note), dur * beat * 0.95), 0.13)
                tn += dur * beat
        t0 += 16 * beat
        phrase += 1
    return m


def tape_stop(x, t0, dur):
    """Slow the signal to a halt starting at t0 (pitch and tempo drop together)."""
    out = x.copy()
    i0 = int(t0 * SR)
    n = len(x) - i0
    tloc = np.arange(n) / SR
    rate = np.clip(1 - tloc / dur, 0, 1) ** 1.3
    src = i0 + np.cumsum(rate)
    out[i0:] = np.interp(src, np.arange(len(x)), x) * (rate > 0.02)
    return out


# ------------------------------------------------------------------ sfx

def noise(dur):
    return rng.normal(0, 1, int(dur * SR))


def thump(f=70, dur=0.5, drop=0.6):
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(f * (1 - drop * t / dur)) / SR
    return np.sin(ph) * np.exp(-t * 9)


def stamp_sfx(heavy=1.0):
    n = noise(0.18) * np.exp(-tt(0.18) * 30)
    s = np.zeros(int(0.6 * SR))
    s[:len(n)] += lowpass(n, 6) * 0.9
    th = thump(90 if heavy < 1 else 60, 0.6)
    return (s + th * 1.2) * heavy


def tok(f=900):
    t = tt(0.12)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.6 * t)) * np.exp(-t * 45)


def boing():
    t = tt(0.5)
    f = 160 + 90 * np.exp(-t * 6) * np.sin(2 * np.pi * 9 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)


def clunk():
    t = tt(1.1)
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
               for f, a, d in ((317, .5, 5), (523, .35, 7), (791, .25, 9), (1240, .15, 12)))
    hit = np.zeros_like(t)
    hn = lowpass(noise(0.08), 4) * np.exp(-tt(0.08) * 40)
    hit[:len(hn)] = hn
    return thump(55, 1.1, 0.3) * 1.3 + ring * 0.5 + hit * 0.8


def zap():
    t = tt(0.35)
    f = 2400 * np.exp(-t * 9) + 200
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + noise(0.35) * 0.3 * np.exp(-t * 14)


def glitch_sfx(dur):
    n = int(dur * SR)
    out = np.zeros(n)
    i = 0
    while i < n:
        k = int(rng.integers(300, 2500))
        out[i:i + k] = np.sign(np.sin(2 * np.pi * rng.uniform(80, 1800) * np.arange(min(k, n - i)) / SR)) * rng.uniform(.2, .6)
        i += k
    return out


def beep(f, dur):
    t = tt(dur)
    return np.sin(2 * np.pi * f * t) * np.minimum(1, (dur - t) / 0.01).clip(0)


def servo(dur):
    t = tt(dur)
    f = 500 + 220 * np.sin(np.pi * t / dur)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.05)


def paper_flap():
    return lowpass(noise(0.09), 3) * np.exp(-tt(0.09) * 35)


def sfx_track():
    s = np.zeros(N)
    add(s, LEADER_POP, beep(1000, 0.05), 0.35)
    for st in STEPS:
        add(s, st, tok(820), 0.35)
        add(s, st + 0.02, lowpass(noise(0.1), 10) * np.exp(-tt(0.1) * 30), 0.25)
        add(s, st + STEP_LEN * 0.95, tok(1300), 0.18)
    for st in STEPS[1:]:
        add(s, st + STEP_LEN * 0.45, boing(), 0.25)
    add(s, APPROVE, stamp_sfx(0.7), 0.6)
    add(s, SHOT3, thump(45, 0.8, 0.2), 0.6)
    add(s, SWEEP[0], servo(SWEEP[1] - SWEEP[0]), 0.06)
    add(s, LOCK, beep(1400, 0.07), 0.2)
    add(s, LOCK + 0.1, beep(1900, 0.09), 0.2)
    add(s, FLASH, zap(), 0.45)
    add(s, FLASH + 0.06, glitch_sfx(GLITCH_END - FLASH - 0.06), 0.18)
    add(s, STAR2, glock(mtof(96)), 0.25)
    add(s, STAR2 + 0.08, glock(mtof(103)), 0.18)
    for k in range(4):
        add(s, WALK[0] + 0.1 + k * 0.28, tok(380), 0.25)
    add(s, REACH[1] - 0.05, tok(600), 0.2)
    add(s, STAMP, stamp_sfx(1.0), 0.9)
    for k in range(6):
        add(s, FOLD[0] + k * (FOLD[1] - FOLD[0]) / 6, paper_flap(), 0.35)
    add(s, FOLD[1], tok(1500), 0.25)
    add(s, BURN, lowpass(noise(CAM - BURN), 2) * np.linspace(0.2, 1, int((CAM - BURN) * SR)), 0.12)
    for c in CLUNKS:
        add(s, c, clunk(), 0.55)
    add(s, INDICATOR, beep(1750, 0.12), 0.12)
    t = tt(2.2)
    add(s, TITLE, np.sin(2 * np.pi * 48 * t) * np.exp(-t * 2.2) + 0.25 * np.sin(2 * np.pi * 96 * t) * np.exp(-t * 3), 0.6)
    return s


def projector():
    p = np.zeros(N)
    n_end = int((CAM + 0.5) * SR)
    t = np.arange(n_end) / SR
    hiss = lowpass(rng.normal(0, 1, n_end), 4) * 0.25
    hum = 0.35 * np.sin(2 * np.pi * 48 * t)
    click = (np.sin(2 * np.pi * 24 * t) > 0.97) * rng.normal(0, 1, n_end) * 0.9
    sig = hiss + hum + click
    env = np.clip((CAM + 0.5 - t) / 0.7, 0, 1)
    jam = (t >= JAM) & (t < BURN)
    sig[jam] += ((np.sin(2 * np.pi * 7 * t[jam]) > 0.6) * rng.normal(0, 1, jam.sum())) * 0.8
    p[:n_end] = sig * env
    return p


def room_tone():
    r = np.zeros(N)
    i0, i1 = int(CAM * SR), int(TITLE * SR)
    n = i1 - i0
    t = np.arange(n) / SR
    fan = lowpass(rng.normal(0, 1, n), 30) * 1.2
    hum = 0.25 * np.sin(2 * np.pi * 60 * t) + 0.1 * np.sin(2 * np.pi * 120 * t)
    r[i0:i1] = (fan + hum) * np.minimum(1, t / 0.05)
    return r


# ------------------------------------------------------------------ narration

def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
        assert w.getframerate() == SR
    return data


def vintage_voice(x):
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    gain = np.clip((freqs - 120) / 200, 0, 1) * np.clip((6000 - freqs) / 2500, 0, 1)
    gain *= 1 + 0.4 * np.exp(-((freqs - 2500) / 900) ** 2)
    y = np.fft.irfft(spec * gain, len(x))
    d = int(0.045 * SR)
    y[d:] += 0.12 * y[:-d]
    return y / (np.abs(y).max() + 1e-9) * 0.85


def ai_voice(k):
    """Deep, metallic synthetic-intelligence timbre built from pre-pitched layers."""
    deep = read_wav(f"audio/vo{k}_deep.wav")
    sub = read_wav(f"audio/vo{k}_sub.wav")
    dry = read_wav(f"audio/vo{k}.wav")
    n = max(len(deep), len(sub), len(dry))
    pad = lambda x: np.pad(x, (0, n - len(x)))  # noqa: E731
    deep, sub, dry = pad(deep), pad(sub), pad(dry)
    t = np.arange(n) / SR
    x = deep + 0.42 * sub + 0.12 * dry
    x = x * (1 - 0.18 + 0.18 * np.sin(2 * np.pi * 42 * t))
    d = int(0.006 * SR)
    comb = x.copy()
    for i in range(1, 4):
        comb[i * d:] += (0.45 ** i) * x[:-i * d]
    flange = 0.0025 + 0.0015 * np.sin(2 * np.pi * 0.35 * t)
    idx = np.clip(np.arange(n) - flange * SR, 0, n - 1)
    y = 0.7 * comb + 0.3 * np.interp(idx, np.arange(n), comb)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * 1.8)
    spec = np.fft.rfft(y)
    f = np.fft.rfftfreq(n, 1 / SR)
    gain = np.clip((f - 50) / 60, 0, 1) * (1 + 0.5 * np.exp(-((f - 140) / 80) ** 2)) * np.clip((9000 - f) / 3000, 0, 1)
    y = np.fft.irfft(spec * gain, n)
    for delay, amp in ((0.09, 0.18), (0.21, 0.09)):
        dd = int(delay * SR)
        y[dd:] += amp * y[:-dd]
    return y / (np.abs(y).max() + 1e-9) * 0.9


def ext_voice(k):
    """User-supplied robot voice: keep its timbre, add a light hall and normalize."""
    y = read_wav(f"audio/ext_vo{k}.wav")
    y = np.pad(y, (0, int(0.4 * SR)))
    for delay, amp in ((0.09, 0.12), (0.21, 0.06)):
        dd = int(delay * SR)
        y[dd:] += amp * y[:-dd]
    return y / (np.abs(y).max() + 1e-9) * 0.9


def narration():
    v = np.zeros(N)
    for k, t0 in EXT_VO.items():
        add(v, t0, ext_voice(k))
    return v


def main():
    voice = narration()
    env = lowpass(np.abs(voice), int(0.08 * SR))
    duck = 1 - 0.45 * np.clip(env / 0.08, 0, 1)
    music = tape_stop(jingle(), JAM, 0.8) * duck
    mixdown = music * 0.275 + voice * 0.95 + sfx_track() + projector() * 0.045 + room_tone() * 0.05
    mixdown = np.tanh(mixdown * 1.1) * 0.92
    pcm = (mixdown * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open("audio/mix.wav", "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())
    print("peak", float(np.abs(mixdown).max()), "seconds", len(pcm) / SR)


if __name__ == "__main__":
    main()
