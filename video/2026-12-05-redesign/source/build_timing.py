"""Fit the Kazakh video to a voice-over: writes timing_kz.js (scene bounds + per-scene time warp) and vo_fit.wav.

usage:
  python3 build_timing.py --voice vo.mp3 [--asr vo.mp3.asr.json] [--cuts 5.2,13.0,...]   # one take of the whole script
  python3 build_timing.py --clips p1.mp3 p2.mp3 ... p9.mp3                                # one clip per paragraph
  options: --script voice_script_kz.txt --out-timing timing_kz.js --out-voice vo_fit.wav

How it works
  * voice_script_kz.txt has 9 paragraphs (blank-line separated, [tags] ignored). Paragraph k goes to SPEC[k]'s scene.
  * One take: the take is cut into 9 paragraph clips at pauses. With --asr (tools/asr.py output, word timestamps)
    the cut points come from the transcript; without it, from the longest pauses near the expected spot.
    --cuts overrides with 8 explicit times (seconds in the take).
  * Every anchor is "this script word should land on this design time of the scene". Word times come from the
    ASR (aligned to the script, fuzzy) or, without ASR, from the character position inside the paragraph clip.
  * Per scene the anchors become a piecewise-linear warp [[actual_local, design_local], ...] that the page
    (index_kz.html, warpLocal) and soundtrack_kz.py (at) both read. Big stretches become holds, not slow motion.
Prints a report: per-scene layout, every anchor with its stretch factor, warnings, and a snap.cjs line to check.
"""
import argparse, difflib, json, os, re, subprocess, sys, wave
import numpy as np

# ------------------------------------------------------------------ the plan
# design scene lengths (index_kz.html SC, before retiming)
DESIGN = {'s0': 18.7, 's4': 8.4, 's5': 8.0, 's6': 13.0, 's7': 8.0, 's8': 6.0, 's9': 6.6}
ORDER = ['s0', 's4', 's5', 's6', 's7', 's8', 's9']
# one entry per paragraph, in script order:
#   scene, beat = design time of the visual beat that should start BEAT_LEAD s before the paragraph's first word
#   (None: the paragraph simply starts the scene), anchors = [(script word, design time it lands on), ...] in order.
#   A word may list alternatives with '|' (e.g. the ASR writes '13' for 'он үш').
SPEC = [
    ('s0', None, [('Бұрын', 2.95), ('Енді', 4.55)]),                                                   # round 1: sites
    ('s0', 6.3, [('Бұрын', 6.85), ('қалғанын', 7.6), ('Енді', 9.35), ('ойындар', 10.0), ('сомасы', 11.35)]),  # round 2: message
    ('s0', 14.0, [('Ойындарды', 14.35), ('бір', 15.25)]),                                                # finale
    ('s4', None, [('басумен', 1.75), ('Қанша', 3.45), ('тіркелусіз', 5.15)]),                         # three games into the cart
    ('s5', None, [('бір', 1.3), ('екі', 2.7), ('үш', 4.1)]),                                            # 30 / 50 / 70 thousand
    ('s6', None, [('Форматы', 1.65), ('күнін', 2.55), ('хабарлама', 3.6), ('батырмасын', 7.95), ('Чат', 8.95)]),
    ('s7', None, [('Телефоннан', 0.2), ('себет', 1.8), ('әр', 3.0)]),
    ('s8', None, [('он|13', 0.3)]),
    ('s9', None, [('2oiyn|Екіойын|Екі', 0.35), ('Ойындарды', 1.0), ('Сілтеме', 3.2)]),
]
# design-time windows where nothing is animating: a long pause in the voice becomes a hold (freeze) inside one of
# these; where there is none, the stretch is spread evenly (slow motion). s7/s9 float all the time: no windows.
QUIET = {'s0': [(5.4, 6.3), (7.35, 7.6), (12.7, 14.0)], 's4': [(6.2, 6.4), (8.0, 8.4)],
         's5': [(2.1, 2.7), (3.75, 4.1), (5.2, 8.0)], 's6': [(9.7, 9.9), (10.9, 13.0)], 's8': [(4.5, 6.0)]}
MAX_SPEED = 1.4             # never play the animation faster than this to catch up with the voice: delay the paragraph
VOICE_START = 0.45          # first word of a scene's first paragraph, after the scene cut
BEAT_LEAD = 0.45            # a paragraph's visual beat starts this long before its first word
WORD_LEAD = 0.08            # visuals land this long before the anchored word
PARA_GAP = 0.45             # silence between two paragraphs inside one scene (s0)
TAIL = 0.7                  # scene keeps going at least this long after its voice ends
END_TAIL = 2.2              # ... and after the last words of the video
MAX_STRETCH = 1.8           # slower than this -> hold (freeze) in a QUIET window instead of slow motion
SR = 48000


def die(msg):
    print('ERROR:', msg); sys.exit(1)


def load(path):
    pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).astype(np.float64)


FOLD = str.maketrans('әғқңөұүһіё', 'агкноуухие')


def norm(w):
    w = re.sub(r'[^\w]', '', w.lower()).translate(FOLD)
    return w[:5]


def frames_db(x, hop=0.01):
    h = int(hop * SR); n = len(x) // h
    r = np.sqrt((x[: n * h].reshape(n, h) ** 2).mean(1)) + 1e-9
    return 20 * np.log10(r), hop


def speech_bounds(x):
    db, hop = frames_db(x)
    ref = np.percentile(db, 95)
    on = np.where(db > ref - 38)[0]
    if not len(on):
        return 0.0, len(x) / SR
    return max(0.0, on[0] * hop - 0.03), min(len(x) / SR, (on[-1] + 1) * hop + 0.12)


def silences(x, min_len=0.18):
    db, hop = frames_db(x)
    ref = np.percentile(db, 95)
    quiet = db < ref - 32
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * hop >= min_len:
                out.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return out


def read_script(path):
    paras = [p for p in re.split(r'\n\s*\n', open(path, encoding='utf-8').read().strip()) if p.strip()]
    paras = [re.sub(r'\[[^\]]*\]', '', p).strip() for p in paras]
    if len(paras) != len(SPEC):
        die(f'{path}: {len(paras)} paragraphs, SPEC has {len(SPEC)}')
    return paras


def tokens(text):
    out = []
    for m in re.finditer(r'[\w\-]+', text):
        out.append((m.group(0), m.start()))
    return out


def asr_words(path, offset=0.0):
    words = []
    for seg in json.load(open(path, encoding='utf-8')):
        for w in seg.get('words', []):
            for k, part in enumerate(re.findall(r'[\w\-]+', w['w'])):
                words.append((part, w['s'] + offset, w['e'] + offset))
    return words


def align(script_tokens, words):
    """time (start) of every script token, from fuzzy-matched ASR words; unmatched ones interpolated by characters."""
    a = [norm(t) for t, _ in script_tokens]
    b = [norm(w) for w, _, _ in words]
    t = [None] * len(a)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            t[blk.a + k] = words[blk.b + k][1]
    known = [i for i, v in enumerate(t) if v is not None]
    if len(known) < 2:
        return None, 0.0
    chars = [c for _, c in script_tokens]
    for i in range(len(t)):
        if t[i] is None:
            lo = max([k for k in known if k < i], default=None)
            hi = min([k for k in known if k > i], default=None)
            if lo is None:
                lo, hi = known[0], known[1]
            elif hi is None:
                lo, hi = known[-2], known[-1]
            f = (chars[i] - chars[lo]) / max(1, chars[hi] - chars[lo])
            t[i] = t[lo] + f * (t[hi] - t[lo])
    # keep monotone
    for i in range(1, len(t)):
        t[i] = max(t[i], t[i - 1])
    return t, len(known) / len(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--voice'); ap.add_argument('--asr'); ap.add_argument('--cuts')
    ap.add_argument('--clips', nargs='+')
    ap.add_argument('--script', default='voice_script_kz.txt')
    ap.add_argument('--out-timing', default='timing_kz.js'); ap.add_argument('--out-voice', default='vo_fit.wav')
    args = ap.parse_args()
    paras = read_script(args.script)
    ptoks = [tokens(p) for p in paras]

    # ---------------- paragraph clips + word times (clip-local) ----------------
    clips, wtimes = [], []
    if args.clips:
        if len(args.clips) != len(paras):
            die(f'--clips needs {len(paras)} files')
        for k, f in enumerate(args.clips):
            x = load(f); s0, s1 = speech_bounds(x)
            clips.append(x[int(s0 * SR): int(s1 * SR)])
            wt = None
            if os.path.exists(f + '.asr.json'):
                wt, cov = align(ptoks[k], asr_words(f + '.asr.json', -s0))
                print(f'P{k + 1}: ASR matched {cov:.0%} of words')
            wtimes.append(wt)
    elif args.voice:
        x = load(args.voice)
        full = len(x) / SR
        allt = [(t, c, k) for k, pt in enumerate(ptoks) for t, c in pt]
        gt = None
        if args.asr:
            gt, cov = align([(t, i) for i, (t, _, _) in enumerate(allt)], asr_words(args.asr))
            print(f'ASR matched {cov:.0%} of script words' + ('  <-- low: check the take is the right text' if cov < 0.5 else ''))
        sil = silences(x)
        first = [sum(len(p) for p in ptoks[:k]) for k in range(len(ptoks))]
        if args.cuts:
            cuts = [float(v) for v in args.cuts.split(',')]
            if len(cuts) != len(paras) - 1:
                die(f'--cuts needs {len(paras) - 1} times')
        else:
            cuts = []
            sb0, sb1 = speech_bounds(x)
            total_chars = sum(len(p) for p in paras)
            for k in range(1, len(paras)):
                if gt:
                    lo, hi = gt[first[k] - 1], gt[first[k]]
                    exp = hi - 0.15
                    win = [s for s in sil if s[1] > lo + 0.1 and s[0] < hi + 0.25]
                else:
                    exp = sb0 + (sb1 - sb0) * sum(len(p) for p in paras[:k]) / total_chars
                    win = [s for s in sil if abs((s[0] + s[1]) / 2 - exp) < 1.6]
                if win:
                    s = max(win, key=lambda s: (s[1] - s[0]) - 0.15 * abs((s[0] + s[1]) / 2 - exp))
                    cuts.append((s[0] + s[1]) / 2)
                else:
                    print(f'  warning: no pause found before P{k + 1} near {exp:.2f}s, cutting there')
                    cuts.append(exp)
        bounds = [0.0] + cuts + [full]
        print('cuts in the take:', ', '.join(f'{c:.2f}' for c in cuts))
        for k in range(len(paras)):
            a, b = int(bounds[k] * SR), int(bounds[k + 1] * SR)
            seg = x[a:b]; s0, s1 = speech_bounds(seg)
            clips.append(seg[int(s0 * SR): int(s1 * SR)])
            off = bounds[k] + s0
            if gt:
                wtimes.append([v - off for v in gt[first[k]: first[k] + len(ptoks[k])]])
            else:
                wtimes.append(None)
            print(f'  P{k + 1}: {bounds[k]:6.2f}-{bounds[k + 1]:6.2f}  speech {len(clips[-1]) / SR:5.2f}s  "{paras[k][:55]}..."')
    else:
        die('give --voice or --clips')

    for k in range(len(paras)):
        if wtimes[k] is None:      # no ASR: by character position inside the clip
            L = len(clips[k]) / SR; n = len(paras[k])
            wtimes[k] = [L * c / n for _, c in ptoks[k]]

    def word_time(k, word, after):
        alts = [norm(w) for w in word.split('|')]
        for i, (t, _) in enumerate(ptoks[k]):
            if i > after and norm(t) in alts:
                return i, wtimes[k][i]
        return None, None

    # ---------------- layout ----------------
    scenes, warp, place, report, warns = {}, {}, [], [], []
    t_abs = 0.0
    for sc in ORDER:
        idx = [k for k, s in enumerate(SPEC) if s[0] == sc]
        pts = []           # (actual_local, design_local)
        cur = VOICE_START
        vend = 0.0
        for n, k in enumerate(idx):
            _, beat, anchors = SPEC[k]
            v0 = cur if n == 0 else max(cur, vend + PARA_GAP)
            # the paragraph's first visual point must not need more than MAX_SPEED to catch up: delay the voice
            la, ld = pts[-1] if pts else (0.0, 0.0)
            if beat is not None:
                first_rel, first_d = -BEAT_LEAD, beat
            else:
                i0, w0 = word_time(k, anchors[0][0], -1) if anchors else (None, None)
                first_rel, first_d = (w0 - WORD_LEAD, anchors[0][1]) if i0 is not None else (0.0, 0.0)
            v0 = max(v0, la + (first_d - ld) / MAX_SPEED - first_rel)
            if beat is not None:
                pts.append((v0 - BEAT_LEAD, beat))
            last_i = -1
            for word, d in anchors:
                i, wt = word_time(k, word, last_i)
                if i is None:
                    warns.append(f'{sc}: anchor word "{word}" not found in P{k + 1}'); continue
                last_i = i
                pts.append((v0 + wt - WORD_LEAD, d))
            place.append((sc, k, v0))
            vend = v0 + len(clips[k]) / SR
            cur = vend
        # clean: strictly increasing in both clocks
        pts.sort()
        clean = []
        for a, d in pts:
            if clean and (a <= clean[-1][0] + 0.05 or d <= clean[-1][1]):
                warns.append(f'{sc}: dropped anchor ({a:.2f} -> {d:.2f}), out of order'); continue
            clean.append((a, d))
        D = DESIGN[sc]
        tail = END_TAIL if sc == ORDER[-1] else TAIL
        # start: empty pre-roll of up to 0.6 s if the first anchor needs it, else start compressed/at 0
        a1, d1 = clean[0] if clean else (0.0, 0.0)
        if a1 - d1 > 0.6:
            clean.insert(0, (0.6, 0.0))       # 0.6 s empty pre-roll, then a gentle stretch up to the first anchor
        elif a1 - d1 <= 0:
            clean.insert(0, (0.0, 0.0))       # voice is early: compress the opening a little
        # else: up to 0.6 s of empty pre-roll at normal speed (design time < 0 before the scene's elements arrive)
        aL, dL = clean[-1]
        end = aL + (D - dL)
        if end < vend + tail:
            end = vend + tail
            clean.append((end, D))
        # expand big stretches into holds
        W = [clean[0]]
        for (a0, d0), (a1, d1) in zip(clean[:-1], clean[1:]):
            A, Dd = a1 - a0, d1 - d0
            if A / Dd > MAX_STRETCH:
                ov = [(max(q0, d0), min(q1, d1)) for q0, q1 in QUIET.get(sc, []) if min(q1, d1) - max(q0, d0) > 0.05]
                if ov:
                    q0, q1 = max(ov, key=lambda o: o[1] - o[0])
                    h = (q0 + q1) / 2 - d0
                    W += [(a0 + h, d0 + h), (a1 - (Dd - h), d0 + h)]
            W.append((a1, d1))
        scenes[sc] = [round(t_abs, 3), round(t_abs + end, 3)]
        warp[sc] = [[round(a, 3), round(d, 3)] for a, d in W]
        report.append((sc, t_abs, end, D, clean, W))
        t_abs += end

    dur = round(t_abs, 3)
    # ---------------- outputs ----------------
    out = np.zeros(int((dur + 0.5) * SR))
    for sc, k, v0 in place:
        i = int((scenes[sc][0] + v0) * SR); c = clips[k]
        out[i: i + len(c)] += c[: len(out) - i]
    with wave.open(args.out_voice, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        s = np.clip(out, -1, 1)
        w.writeframes((np.stack([s, s], 1) * 32767).astype('<i2').tobytes())
    T = {'duration': dur, 'scenes': scenes, 'warp': warp}
    with open(args.out_timing, 'w') as f:
        f.write('window.TIMING = ' + json.dumps(T, ensure_ascii=False) + ';\n')

    print(f'\nwrote {args.out_timing} and {args.out_voice}: duration {dur:.2f}s (design {sum(DESIGN.values()):.1f}s)')
    checks = []
    for sc, a0, end, D, clean, W in report:
        print(f'\n{sc}: {a0:6.2f} -> {a0 + end:6.2f}  ({end:.2f}s, design {D:.1f}s)')
        for (x0, y0), (x1, y1) in zip(W[:-1], W[1:]):
            sp = (y1 - y0) / (x1 - x0)
            tag = 'HOLD' if sp == 0 else ('slow' if sp < 1 / MAX_STRETCH else ('FAST' if sp > 1.7 else ''))
            print(f'   actual {a0 + x0:6.2f}-{a0 + x1:6.2f}  design {y0:5.2f}-{y1:5.2f}  speed {sp:4.2f} {tag}')
            if tag == 'FAST':
                warns.append(f'{sc}: design {y0:.2f}-{y1:.2f} plays {sp:.1f}x fast (voice is quicker than the animation there)')
        checks += [round(a0 + x, 2) for x, _ in clean]
    for sc, k, v0 in place:
        print(f'P{k + 1} -> {sc} at {scenes[sc][0] + v0:6.2f}s ({len(clips[k]) / SR:.2f}s)')
    if warns:
        print('\nWARNINGS'); [print(' -', w) for w in warns]
    print('\ncheck the anchors with:\n  PAGE=index_kz.html node snap.cjs check_kz.png ' + ' '.join(f'{c:.2f}' for c in checks[:24]))


if __name__ == '__main__':
    main()
