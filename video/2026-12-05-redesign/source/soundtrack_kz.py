"""Soundtrack for the Kazakh 2oiyn video, driven by timing_kz.js and an optional voice-over.

usage: python3 soundtrack_kz.py [--timing timing_kz.js] [--voice vo_fit.wav] [--out mix.wav]
  * scene bounds + per-scene time warp come from timing_kz.js (same file the page reads);
    every SFX / music cue is written in "design" scene time and mapped through the warp,
    so sound stays in sync with the animation after retiming;
  * with --voice, the voice track (already placed on the final timeline) is mixed on top,
    music/SFX are ducked under it and set ~10 dB below the voice; output is -14 LUFS / -1 dBTP.
numpy only (+ ffmpeg for decoding and loudness).
"""
import numpy as np, wave, sys, json, re, subprocess, argparse, os

ap = argparse.ArgumentParser()
ap.add_argument('--timing', default='timing_kz.js')
ap.add_argument('--voice', default=None)
ap.add_argument('--out', default='mix.wav')
ap.add_argument('--music-below-voice', type=float, default=10.0, help='dB the music bed sits under the voice')
args = ap.parse_args()

DESIGN = {'s0': [0, 18.7], 's4': [18.7, 27.1], 's5': [27.1, 35.1], 's6': [35.1, 48.1], 's7': [48.1, 56.1], 's8': [56.1, 62.1], 's9': [62.1, 68.7]}
TIM = {'duration': 68.7, 'scenes': dict(DESIGN), 'warp': {}}
if os.path.exists(args.timing):
    js = open(args.timing).read()
    TIM.update(json.loads(re.search(r'=\s*(\{.*\})\s*;?\s*$', js, re.S).group(1)))
SCN = {k: TIM['scenes'].get(k, v) for k, v in DESIGN.items()}
WARP = TIM.get('warp', {}) or {}


def at(sc, d):
    """absolute time of design-local time d in scene sc (inverse of the page's warpLocal)."""
    a0 = SCN[sc][0]
    W = WARP.get(sc)
    if not W:
        return a0 + d
    if d <= W[0][1]:
        return a0 + W[0][0] + (d - W[0][1])
    for (x0, y0), (x1, y1) in zip(W[:-1], W[1:]):
        if d <= y1 and y1 > y0:
            return a0 + x0 + (d - y0) * (x1 - x0) / (y1 - y0)
    return a0 + W[-1][0] + (d - W[-1][1])


SR = 48000
DUR = float(TIM['duration'])
N = int((DUR + 0.5) * SR)
rng = np.random.default_rng(7)
music = np.zeros((N, 2))
sfx = np.zeros((N, 2))

def T(d):
    return np.arange(int(d * SR)) / SR


def add(buf, start, sig, gain=1.0, pan=0.0):
    if sig.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        sig = np.stack([sig * l * 1.414, sig * r * 1.414], 1)
    i = int(round(start * SR))
    if i < 0:
        sig = sig[-i:]; i = 0
    j = min(len(buf), i + len(sig))
    if j > i:
        buf[i:j] += sig[: j - i] * gain


def fft_filter(x, lo=None, hi=None, order=2):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = np.ones_like(f)
    if hi:
        H *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        H *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if x.ndim == 2:
        H = H[:, None]
    return np.fft.irfft(X * H, len(x), axis=0)


def tv_filter(x, fc_lo, fc_hi, n=1024, hop=256):
    """Time-varying band filter. fc_lo/fc_hi: arrays (per sample) or None."""
    win = np.hanning(n)
    out = np.zeros(len(x) + n)
    norm = np.zeros(len(x) + n)
    f = np.fft.rfftfreq(n, 1 / SR)
    xp = np.concatenate([x, np.zeros(n)])
    for s in range(0, len(x), hop):
        fr = xp[s : s + n] * win
        c = min(s + n // 2, len(x) - 1)
        H = np.ones_like(f)
        if fc_hi is not None:
            H *= 1 / np.sqrt(1 + (f / fc_hi[c]) ** 4)
        if fc_lo is not None:
            H *= 1 / np.sqrt(1 + (fc_lo[c] / np.maximum(f, 1e-3)) ** 4)
        out[s : s + n] += np.fft.irfft(np.fft.rfft(fr) * H, n) * win
        norm[s : s + n] += win ** 2
    return out[: len(x)] / np.maximum(norm[: len(x)], 1e-3)


def env(d, a=0.005, rel=None, k=None):
    t = T(d)
    e = np.minimum(1, t / max(a, 1e-4))
    if k is not None:
        e *= np.exp(-t * k)
    if rel:
        e *= np.clip((d - t) / rel, 0, 1)
    return e


def saw(f, d, harm=14):
    t = T(d); s = np.zeros_like(t)
    for h in range(1, harm + 1):
        if f * h > 16000:
            break
        s += np.sin(2 * np.pi * f * h * t) / h
    return s * 0.6


def note(n):  # midi -> Hz
    return 440 * 2 ** ((n - 69) / 12)


# ---------------- instruments ----------------
def pad(midis, d, bright=2200, gain=0.12):
    L = np.zeros(int(d * SR)); R = np.zeros_like(L)
    for m in midis:
        f = note(m)
        L += saw(f * 0.997, d) + saw(f * 1.004, d) * 0.7
        R += saw(f * 1.003, d) + saw(f * 0.995, d) * 0.7
    e = env(d, a=0.35, rel=0.5)
    st = np.stack([L * e, R * e], 1)
    return fft_filter(st, hi=bright, order=2) * gain


def pluck(m, d=0.5, gain=0.18, k=9):
    t = T(d); f = note(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 18) + 0.2 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 30)
    return s * env(d, a=0.002, k=k) * gain


def bell(m, d=1.6, gain=0.16):
    t = T(d); f = note(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 4) + 0.15 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 8)
    return s * env(d, a=0.002, k=2.6) * gain


def bass(m, d, gain=0.32):
    t = T(d); f = note(m)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return s * env(d, a=0.008, rel=0.06, k=2.0) * gain


def kick(gain=0.6, d=0.42):
    t = T(d)
    fr = 45 + 95 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.sin(ph) * np.exp(-t * 9) + rng.standard_normal(len(t)) * np.exp(-t * 400) * 0.25
    return s * gain


def clap(gain=0.22):
    d = 0.25; t = T(d)
    n = rng.standard_normal(len(t))
    e = np.zeros_like(t)
    for o in (0, 0.012, 0.024):
        e += (t >= o) * np.exp(-np.maximum(t - o, 0) * (60 if o < 0.02 else 18))
    s = fft_filter(n * e, lo=900, hi=4200)
    return s * gain


def hat(gain=0.06, d=0.05):
    t = T(d)
    return fft_filter(rng.standard_normal(len(t)), lo=7000) * np.exp(-t * 90) * gain


def impact(gain=0.9, d=1.6, low=1.0):
    t = T(d)
    fr = 32 + 90 * np.exp(-t * 14)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.sin(ph) * np.exp(-t * 3.2) * low
    nz = fft_filter(rng.standard_normal(len(t)), hi=2600) * np.exp(-t * 9) * 0.5
    return (s + nz) * gain


def whoosh(d=0.45, gain=0.22, up=True):
    t = T(d)
    n = rng.standard_normal(len(t))
    x = t / d
    fc = (500 + 5500 * (x if up else 1 - x) ** 1.5)
    s = tv_filter(n, fc * 0.45, fc)
    e = np.sin(np.pi * x) ** 1.6
    return s * e * gain


def riser(d=1.2, gain=0.25):
    t = T(d); x = t / d
    n = rng.standard_normal(len(t))
    fc = 300 + 7000 * x ** 2
    s = tv_filter(n, fc * 0.3, fc) * x ** 2
    tone = np.sin(2 * np.pi * np.cumsum(200 + 500 * x ** 2) / SR) * x ** 2 * 0.25
    return (s + tone) * gain


def click(gain=0.25):
    t = T(0.03)
    s = fft_filter(rng.standard_normal(len(t)), lo=2500) * np.exp(-t * 500) + np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 350) * 0.5
    return s * gain


def pop(f0=500, f1=1100, gain=0.22, d=0.12):
    t = T(d)
    fr = f0 + (f1 - f0) * (1 - np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 30) * gain


def key(gain=0.05):
    t = T(0.02)
    return fft_filter(rng.standard_normal(len(t)), lo=1800, hi=6000) * np.exp(-t * 350) * gain * rng.uniform(0.6, 1.0)


def downsweep(d=1.4, gain=0.18):
    t = T(d); x = t / d
    fr = 1000 * (0.2 ** x)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * (1 - x) ** 0.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t))
    return s * env(d, a=0.05) * gain


def tick(gain=0.05):
    t = T(0.015)
    return np.sin(2 * np.pi * 4200 * t) * np.exp(-t * 600) * gain


# ---------------- MUSIC ----------------
add(music, 0.0, riser(max(0.3, at('s0', 0.7)), gain=0.2))
G0 = at('s0', 0.7)
INTRO_END = at('s0', 13.8)
FULL_START = at('s0', 16.3)
GEND = SCN['s8'][0]
prog = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]  # C G Am F
roots = [48, 43, 45, 41]
bar = 0
while G0 + bar * 2.0 < GEND - 0.01:
    b0 = G0 + bar * 2.0
    ch = prog[bar % 4]
    intro = b0 < INTRO_END - 0.1
    breakdown = INTRO_END - 0.1 <= b0 < FULL_START - 0.1
    blen = min(2.0, GEND - b0) + 0.4
    add(music, b0, pad([m - 12 for m in ch] + [ch[0]], blen, bright=1900 if breakdown else 2600, gain=0.085 if breakdown else 0.075))
    for k in range(16):
        tt = b0 + k * 0.125
        if tt >= GEND or breakdown:
            break
        if k % 2 == 1:
            add(music, tt, bass(roots[bar % 4], 0.22, gain=0.24 if intro else 0.26))
        arp = [ch[0] + 12, ch[2] + 12, ch[1] + 24, ch[2] + 12]
        if not intro or k % 2 == 0:
            add(music, tt, pluck(arp[k % 4], 0.35, gain=0.055 if k % 2 else 0.075), pan=-0.3 if k % 2 else 0.3)
    for beat in range(4):
        tt = b0 + beat * 0.5
        if tt >= GEND or breakdown:
            break
        if intro:
            if b0 >= G0 + 1.9:
                add(music, tt + 0.25, hat(0.04), pan=0.35)
            if b0 >= at('s0', 6.3) - 0.1 and beat in (0, 2):
                add(music, tt, kick(0.32))
        else:
            add(music, tt, kick(0.5))
            if beat in (1, 3):
                add(music, tt, clap(0.16), pan=0.05)
            add(music, tt + 0.25, hat(0.05), pan=0.35)
            add(music, tt, hat(0.03), pan=-0.35)
    bar += 1
add(music, FULL_START - 1.2, riser(1.2, gain=0.26))

a8, b8 = SCN['s8']
add(music, a8, pad([45, 52, 57, 60], (b8 - a8) / 2 + 0.2, bright=1500, gain=0.1))
add(music, a8 + (b8 - a8) / 2, pad([41, 48, 53, 57], (b8 - a8) / 2 + 0.2, bright=1800, gain=0.1))
k8 = a8
while k8 < b8 - 0.01:
    add(music, k8, kick(0.28, 0.3)); k8 += 0.5
add(music, b8 - 1.2, riser(1.2, gain=0.24))

a9 = SCN['s9'][0]
add(music, a9, pad([48, 55, 60, 64, 67], DUR - a9, bright=3200, gain=0.11))
add(music, a9, bass(36, max(1.0, DUR - a9 - 1.1), gain=0.3))
for i, m in enumerate([72, 76, 79, 84, 79, 76, 79, 84]):
    add(music, at('s9', 0.3) + i * 0.25, bell(m, 1.8, gain=0.07), pan=-0.4 + 0.1 * i)
add(music, at('s9', 3.8), bell(88, 3.0, gain=0.06))
add(music, at('s9', 4.0), bell(84, 3.0, gain=0.05))

# ---------------- SFX (design-local times per scene) ----------------
for sc in ['s4', 's5', 's6', 's7', 's8', 's9']:
    add(sfx, SCN[sc][0] - 0.22, whoosh(0.45, 0.2))
S = lambda sc, d, sig, **kw: add(sfx, at(sc, d), sig, **kw)
S('s0', 0.0, whoosh(0.6, 0.18)); S('s0', 0.68, impact(0.6, 1.4))
S('s0', 0.25, pop(380, 520, 0.12), pan=-0.5); S('s0', 0.40, pop(520, 900, 0.14), pan=0.5); S('s0', 0.55, pop(600, 1100, 0.14))
S('s0', 0.30, whoosh(0.45, 0.11), pan=-0.5); S('s0', 0.45, whoosh(0.45, 0.11), pan=0.5)
S('s0', 1.4, whoosh(1.2, 0.07))
S('s0', 3.0, pop(420, 300, 0.18), pan=-0.4); S('s0', 4.6, pop(600, 1200, 0.15), pan=0.4); S('s0', 4.62, bell(84, 1.2, gain=0.08), pan=0.4)
S('s0', 6.08, whoosh(0.45, 0.18)); S('s0', 6.4, pop(500, 900, 0.12))
S('s0', 6.85, pop(700, 650, 0.15, 0.08), pan=-0.4); S('s0', 9.4, pop(800, 1400, 0.18), pan=0.4); S('s0', 9.42, bell(93, 1.2, gain=0.06), pan=0.4)
for t0 in [7.6, 8.05, 8.5]:
    S('s0', t0, pop(470, 380, 0.15), pan=-0.45)
for i, t0 in enumerate([10.0, 10.45, 10.9, 11.35]):
    S('s0', t0 + 0.05, bell([79, 83, 86, 91][i], 1.0, gain=0.07), pan=0.45)
S('s0', 8.9, pop(280, 200, 0.22, 0.16), pan=-0.4); S('s0', 11.9, pop(600, 1200, 0.15), pan=0.4); S('s0', 11.92, bell(88, 1.4, gain=0.09), pan=0.4)
S('s0', 13.9, whoosh(0.6, 0.22)); S('s0', 14.35, impact(0.6, 1.0)); S('s0', 15.25, impact(0.78, 1.6)); S('s0', 15.27, bell(91, 1.6, gain=0.05))
for i in range(11):
    S('s0', 16.1 + i * 0.05, pop(700 + i * 40, 1300 + i * 60, 0.06), pan=-0.7 + i * 0.14)
S('s0', 17.0, pop(500, 800, 0.1))

for c in [1.75, 3.45, 5.15, 7.5]:
    S('s4', c, click(0.3))
for i, a in enumerate([1.85, 3.55, 5.25]):
    S('s4', a, pop(520, 1040, 0.18)); S('s4', a + 0.55, bell([84, 88, 91][i], 1.0, gain=0.11))
S('s4', 2.3, whoosh(0.35, 0.14))

for i, s0_ in enumerate([1.3, 2.7, 4.1]):
    for k in range(10):
        S('s5', s0_ + k * 0.07, tick(0.05))
    S('s5', s0_ + 0.75, bell([79, 83, 86][i], 1.2, gain=0.1))
S('s5', 3.2, pop(600, 1200, 0.15)); S('s5', 4.7, pop(600, 1300, 0.16))

S('s6', 0.75, whoosh(0.5, 0.12))
S('s6', 1.65, click(0.3)); S('s6', 1.75, pop(500, 900, 0.14)); S('s6', 2.55, click(0.3))
for k in range(10):
    S('s6', 2.7 + k * 0.06, key(0.07), pan=0.1)
for k in range(70):
    S('s6', 3.6 + k * (3.3 / 70) + rng.uniform(-0.01, 0.01), key(0.055), pan=rng.uniform(-0.2, 0.2))
S('s6', 7.95, click(0.32)); S('s6', 8.0, whoosh(0.5, 0.2)); S('s6', 8.95, pop(800, 1400, 0.2)); S('s6', 8.97, bell(93, 1.2, gain=0.07))
S('s6', 9.9, tick(0.07)); S('s6', 9.98, tick(0.07))

for i in range(3):
    S('s7', 0.4 + i * 0.16, whoosh(0.4, 0.12, up=True), pan=(i - 1) * 0.5)
S('s7', 5.0, whoosh(0.5, 0.1, up=False))
for i, t0 in enumerate([1.8, 3.0, 3.5]):
    S('s7', t0, pop(520 + i * 80, 900 + i * 120, 0.08), pan=(i - 1) * 0.5)

S('s8', 0.3, impact(0.85, 1.6)); S('s8', 1.8, downsweep(1.4, 0.16)); S('s8', 3.2, bell(91, 1.4, gain=0.1))
for i in range(4):
    S('s8', 3.3 + i * 0.12, pop(500 + i * 120, 1000 + i * 150, 0.12))

for i in range(11):
    S('s9', 0.05 + i * 0.06, pop(700 + i * 40, 1300 + i * 60, 0.07), pan=rng.uniform(-0.6, 0.6))
S('s9', 0.3, impact(0.7, 1.8)); S('s9', 3.2, pop(500, 1000, 0.16))

# ---------------- reverb ----------------
def reverb(x, rt=1.6, wet=0.22):
    n = int(rt * SR); t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t * 6.9 / rt)[:, None]
    ir = fft_filter(ir, hi=5000)
    ir /= np.sqrt((ir ** 2).sum(0))
    nf = 1 << (len(x) + n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nf, axis=0) * np.fft.rfft(ir, nf, axis=0), nf, axis=0)[: len(x)]
    return x + y * wet

music = reverb(music, 1.8, 0.35) * 0.6
sfx = reverb(sfx, 1.2, 0.18)
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)

# ---------------- voice + ducking ----------------
voice = np.zeros((N, 2))
active = np.zeros(N, bool)
if args.voice:
    pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', args.voice, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(pcm, np.float32).reshape(-1, 2).astype(np.float64)
    voice[: min(N, len(v))] = v[:N]
    # envelope follower (10 ms attack, 350 ms release) on a 5 ms grid
    hop = int(0.005 * SR)
    fr = np.sqrt((voice[: N // hop * hop].mean(1).reshape(-1, hop) ** 2).mean(1))
    thr = 10 ** (-40 / 20)
    env = np.zeros_like(fr); e = 0.0
    for i, x in enumerate(fr):
        e = x if x > e else e * np.exp(-0.005 / 0.35)
        env[i] = e
    on = np.clip((20 * np.log10(env + 1e-9) + 40) / 10, 0, 1)      # 0 below -40 dBFS, 1 above -30 dBFS
    duck = np.repeat(1 - 0.45 * on, hop)                          # about -5 dB under speech
    duck = np.concatenate([duck, np.full(N - len(duck), duck[-1] if len(duck) else 1.0)])
    active = np.repeat(on > 0.5, hop); active = np.concatenate([active, np.zeros(N - len(active), bool)])
    music *= duck[:, None]
    sfx *= (1 - 0.3 * (1 - duck) / 0.45)[:, None]
    # place the music bed `music-below-voice` dB under the voice while it speaks
    vm, mm = db(voice[active]), db(music[active])
    g = 10 ** ((vm - args.music_below_voice - mm) / 20)
    music *= g; sfx *= g
mix = music + sfx + voice
t = np.arange(N) / SR
mix *= np.clip((DUR - t) / 1.2, 0, 1)[:, None]
mix = np.tanh(mix * 1.1) / 1.1
mix = mix / np.abs(mix).max() * 0.89

raw = args.out.replace('.wav', '_raw.wav')
with wave.open(raw, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix[: int(DUR * SR)] * 32767).astype('<i2').tobytes())
# two-pass loudness normalisation to -14 LUFS / -1 dBTP
st = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = json.loads(st[st.rindex('{'): st.rindex('}') + 1])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, '-af',
                f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
                '-ar', str(SR), args.out], check=True)
print('wrote', args.out, 'duration', DUR)
print('scene      voice   music   sfx    (dB RMS; music should be 8-12 dB under voice while speaking)')
for sc, (a, b) in SCN.items():
    sl = slice(int(a * SR), int(b * SR)); act = active[sl]
    vv = db(voice[sl][act]) if act.any() else float('nan'); mmv = db(music[sl][act]) if act.any() else db(music[sl])
    print(f'{sc} {a:6.2f}-{b:6.2f}  {vv:6.1f}  {mmv:6.1f}  {db(sfx[sl]):6.1f}')
