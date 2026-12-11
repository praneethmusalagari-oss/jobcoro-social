"""Soft, warm music beds, one style per page, timed to the reel: calm intro, groove when the checks
start, a chime as each check unlocks, a lift at the call to action.
A real licensed track wins if present: tools/music/<page-slug>.mp3 (e.g. itfresher-jobs.mp3)."""
import os, subprocess, wave
import numpy as np

SR, DUR, BEAT = 44100, 9, 60 / 124
HERE = os.path.dirname(os.path.abspath(__file__))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def tt(sec): return np.arange(int(sec * SR)) / SR

# ---- instruments
def keys(m, sec=1.6):      # electric piano
    t = tt(sec); f = hz(m)
    s = np.sin(2 * np.pi * f * t + 1.3 * np.exp(-t * 6) * np.sin(2 * np.pi * f * t))
    return s * np.exp(-t * 2.2) * np.minimum(1, t / 0.006) * (1 + 0.12 * np.sin(2 * np.pi * 4.5 * t))
def piano(m, sec=1.6):
    t = tt(sec); f = hz(m)
    s = sum(np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * t) * np.exp(-t * (1.6 + h * 0.9)) / h ** 1.4 for h in range(1, 7))
    return s * np.minimum(1, t / 0.004)
def guitar(m, sec=1.4):    # plucked string (Karplus-Strong)
    n = int(sec * SR); p = max(2, int(SR / hz(m)))
    rng = np.random.default_rng(m); buf = np.convolve(rng.uniform(-1, 1, p), np.ones(4) / 4, "same")
    out = np.empty(n)
    for i in range(0, n, p):
        seg = buf[:n - i]; out[i:i + len(seg)] = seg
        buf = 0.996 * 0.5 * (buf + np.roll(buf, 1))
    return out * np.minimum(1, (sec - tt(sec)[:n]) / 0.05)
def marimba(m, sec=0.7):
    t = tt(sec); f = hz(m)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.3 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 22)) * np.minimum(1, t / 0.003)
def bell(m, sec=1.8):
    t = tt(sec); f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4)) * np.exp(-t * 2.4) * np.minimum(1, t / 0.004)
def pad(m, sec):
    t = tt(sec); f = hz(m)
    s = sum(np.sin(2 * np.pi * f * 2 ** (d / 1200) * h * t) / h ** 2 for d in (-7, 0, 7) for h in (1, 2, 3))
    return s / 3 * np.minimum(1, t / 0.5) * np.minimum(1, (sec - t) / 0.4)
def bass(m, sec=0.42):
    t = tt(sec); f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.5) * np.minimum(1, t / 0.008) * np.minimum(1, (sec - t) / 0.03)
def kick():
    t = tt(0.35)
    return np.sin(2 * np.pi * np.cumsum(46 + 70 * np.exp(-t * 28)) / SR) * np.exp(-t * 11)
def noise(sec, seed, width):
    n = np.random.default_rng(seed).standard_normal(int(sec * SR))
    return n - np.convolve(n, np.ones(width) / width, "same")
def snap():  t = tt(0.16); return np.convolve(noise(0.16, 2, 12), np.ones(3) / 3, "same") * np.exp(-t * 32)
def rim():   t = tt(0.07); return (np.sin(2 * np.pi * 820 * t) + 0.5 * noise(0.07, 4, 6)) * np.exp(-t * 90)
def shaker(): t = tt(0.09); return noise(0.09, 5, 3) * np.sin(np.pi * t / 0.09) ** 2

# ---- styles: chords are warm 7th/9th voicings
C = {"Cmaj7": [48, 55, 59, 64], "Am7": [45, 55, 60, 64], "Fmaj7": [41, 57, 60, 64], "G6": [43, 55, 59, 64],
     "Dm9": [50, 57, 60, 64], "Em7": [52, 55, 59, 62], "Bbmaj7": [46, 57, 62, 65], "Gm7": [43, 58, 62, 65],
     "Ebmaj7": [51, 58, 62, 67], "A7": [45, 55, 61, 64]}
STYLES = {  # page: (lead, chords, drums, pattern, pad level)
    "itfresher.jobs": ("marimba", ["Am7", "Fmaj7", "Cmaj7", "G6"], "tight", "arp", 0.5),
    "offcampus.jobs.india": ("keys", ["Dm9", "Bbmaj7", "Fmaj7", "A7"], "lofi", "stab", 0.6),
    "fresherjobs.daily": ("guitar", ["Cmaj7", "G6", "Am7", "Fmaj7"], "soft", "strum", 0.3),
    "freshers.hiringnow": ("piano", ["Am7", "Fmaj7", "G6", "Em7"], "drive", "pulse", 0.5),
    "graduatejobs.hub": ("piano", ["Fmaj7", "Em7", "Dm9", "Cmaj7"], "none", "arp", 0.8),
    "nonit.fresherjobs": ("guitar", ["G6", "Em7", "Cmaj7", "Dm9"], "tight", "arp", 0.3),
    "bpo.fresherjobs": ("bell", ["Ebmaj7", "Cmaj7", "Fmaj7", "Gm7"], "soft", "sparse", 0.9),
    "workfromhome.jobs.in": ("keys", ["Cmaj7", "Am7", "Dm9", "G6"], "lofi", "arp", 0.6),
    "engineering.fresherjobs": ("marimba", ["Gm7", "Ebmaj7", "Bbmaj7", "Fmaj7"], "drive", "pulse", 0.6),
    "firstjob.alerts": ("keys", ["Fmaj7", "G6", "Em7", "Am7"], "soft", "stab", 0.5),
}
LEADS = {"keys": keys, "piano": piano, "guitar": guitar, "marimba": marimba, "bell": bell}

def reverb(x, seed, amount=0.22):
    n = int(1.3 * SR)
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-np.arange(n) / SR * 4.2)
    ir = np.convolve(ir, np.ones(14) / 14, "same"); ir /= np.sqrt(np.sum(ir ** 2))
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:len(x)]
    return x * (1 - amount) + wet * amount

def make(path, page, seed=0):
    real = os.path.join(HERE, "music", page.replace(".", "-") + ".mp3")
    if os.path.exists(real):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", real, "-t", str(DUR), "-af",
                        f"loudnorm=I=-15:TP=-1.5,afade=t=out:st={DUR - 0.8}:d=0.8", "-ar", str(SR), "-ac", "2", path], check=True)
        return "file"
    lead_name, names, drums, pattern, pad_level = STYLES.get(page, STYLES["offcampus.jobs.india"])
    lead = LEADS[lead_name]
    shift = [0, 2, -2][seed % 3]           # the same page varies key between its reels
    chords = [[m + shift for m in C[n]] for n in names]
    mel, low, perc = np.zeros(SR * DUR), np.zeros(SR * DUR), np.zeros(SR * DUR)
    def add(bus, at, sig, g):
        i = int(at * SR)
        if 0 <= i < len(bus): bus[i:i + len(sig[:len(bus) - i])] += sig[:len(bus) - i] * g
    nbeats = int(DUR / BEAT) + 1
    for bar in range(int(nbeats / 4) + 1):
        ch = chords[bar % 4]; t0 = bar * 4 * BEAT; b = t0 / BEAT
        for m in ch[1:]: add(mel, t0, pad(m, 4 * BEAT + 0.3), 0.05 * pad_level)
        notes = [m + 12 for m in ch[1:]]
        if pattern == "arp":
            for i, k in enumerate([0, 1, 2, 1, 2, 0, 2, 1]): add(mel, t0 + i * BEAT / 2, lead(notes[k] + (12 if i == 4 else 0)), 0.2)
        elif pattern == "strum":
            for off, g in ((0, 0.2), (1.5, 0.13), (2.5, 0.17)):
                for i, m in enumerate([ch[0] + 12] + notes): add(mel, t0 + off * BEAT + i * 0.018, lead(m), g * 0.8)
        elif pattern == "stab":
            for off, g in ((0, 0.18), (1.5, 0.12), (2.75, 0.1)):
                for i, m in enumerate(notes): add(mel, t0 + off * BEAT + i * 0.012, lead(m), g)
        elif pattern == "pulse":
            for i in range(8):
                for m in notes[:2]: add(mel, t0 + i * BEAT / 2, lead(m, 0.7), 0.12 if i % 2 == 0 else 0.07)
            add(mel, t0 + 1.5 * BEAT, lead(notes[2] + 12), 0.14)
        else:
            for off, k in ((0, 0), (1, 2), (2.5, 1)): add(mel, t0 + off * BEAT, lead(notes[k] + 12), 0.17)
        for off in (0, 1.5, 2) if drums in ("drive", "lofi") else (0, 2):
            if t0 + off * BEAT >= 5 * BEAT: add(low, t0 + off * BEAT, bass(ch[0] - 12 if ch[0] > 47 else ch[0]), 0.34)
    for b in range(5, nbeats):               # groove enters with the checks
        at = b * BEAT; swing = 0.09 * BEAT if drums == "lofi" else 0
        if drums == "none": break
        if drums == "drive" or (b - 5) % 2 == 0: add(perc, at, kick(), 0.5 if drums != "soft" else 0.36)
        if (b - 5) % 2 == 1: add(perc, at, rim() if drums in ("soft", "tight") else snap(), 0.16)
        for q in range(2 if drums != "tight" else 4):
            add(perc, at + q * BEAT / (2 if drums != "tight" else 4) + (swing if q else 0), shaker(), 0.05 if q else 0.03)
    root = chords[0][1] + 24
    for i, at in enumerate((6, 8.5, 11)):    # chime on each unlocked check
        add(mel, at * BEAT, bell(root + [0, 4, 7][i], 1.2), 0.13)
    for i, m in enumerate([m + 24 for m in chords[1][1:]]):   # lift at the call to action
        add(mel, 13 * BEAT + i * 0.05, bell(m), 0.1)
    t = tt(DUR)
    fade = np.minimum(1, t / 0.03) * np.minimum(1, (DUR - t) / 0.7)
    left = (reverb(mel, 1, 0.3) + low + reverb(perc, 3, 0.08)) * fade
    right = (reverb(mel, 2, 0.3) + low + reverb(perc, 4, 0.08)) * fade
    st = np.stack([left, right], 1)
    st = np.tanh(st * (0.16 / (np.sqrt(np.mean(st ** 2)) + 1e-9)))     # even loudness, gentle limit
    st = (st / max(1.0, np.abs(st).max() / 0.89) * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    return lead_name
