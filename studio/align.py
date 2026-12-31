"""Per-line cuts for a multi-speaker scene take.

Word timings come from a local CPU recogniser (sherpa-onnx zipformer), matched to the script words.
Each line boundary is then placed in the quietest gap between the last word of one line and the
first word of the next. No API call, so no quota is used.
"""
import difflib, os, subprocess, tempfile
import numpy as np
import soundfile as sf
from lib import TOOLS, norm_words, spoken_text

_rec = None


def _recognizer():
    global _rec
    if _rec is None:
        import sherpa_onnx
        m = os.path.join(TOOLS, "sherpa-onnx-zipformer-en-2023-06-26") + "/"
        _rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=m + "encoder-epoch-99-avg-1.onnx", decoder=m + "decoder-epoch-99-avg-1.onnx",
            joiner=m + "joiner-epoch-99-avg-1.onnx", tokens=m + "tokens.txt", num_threads=2)
    return _rec


def word_starts(wav):
    """[(word, start_seconds)] heard in the file."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "r16.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ac", "1", "-ar", "16000", p], check=True)
        a, _ = sf.read(p, dtype="float32")
    rec = _recognizer()
    st = rec.create_stream(); st.accept_waveform(16000, a); rec.decode_stream(st)
    hyp = []
    for t, x in zip(st.result.tokens, st.result.timestamps):
        if t.startswith(("▁", " ")) or not hyp:
            hyp.append([t.replace("▁", "").strip(), x])
        else:
            hyp[-1][0] += t
    return [(w, s) for w, s in hyp if w]


def word_starts_long(wav, chunk=8.0):
    """word_starts for long takes: the recogniser returns nothing past about 15 s, so feed it pieces cut at pauses."""
    a, sr = sf.read(wav, dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    h = sr // 50
    e = np.sqrt((a[: len(a) // h * h].reshape(-1, h) ** 2).mean(axis=1))
    e = np.convolve(e, np.ones(9) / 9, "same")
    out, t = [], 0
    with tempfile.TemporaryDirectory() as d:
        while t < len(e):
            hi = min(len(e), t + int(chunk * 50))
            cut = hi if hi == len(e) else t + 100 + int(np.argmin(e[t + 100: hi]))
            p = os.path.join(d, "c.wav")
            sf.write(p, np.concatenate([np.zeros(sr // 5), a[t * h: cut * h], np.zeros(sr // 5)]), sr)
            out += [(w, max(0, s - .2) + t / 50) for w, s in word_starts(p)]
            t = cut
    return out


def match_lines(script_lines, heard, total_dur):
    """For each script line return (first_start, last_start, matched_words, total_words).

    Script words are matched to heard words (exact blocks, plus same-length near-misses such as
    "alright"/"all right" noise); words still unmatched get times interpolated between known neighbours.
    """
    words, owner = [], []
    for i, ln in enumerate(script_lines):
        for w in norm_words(spoken_text(ln)):
            for part in (["all", "right"] if w == "alright" else [w]):
                words.append(part); owner.append(i)
    hy = [("".join(c for c in w.lower() if c.isalnum() or c == "'"), s) for w, s in heard]
    sm = difflib.SequenceMatcher(None, words, [h[0] for h in hy], autojunk=False)
    start = [None] * len(words)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for d in range(i2 - i1):
                start[i1 + d] = hy[j1 + d][1]
        elif tag == "replace" and i2 - i1 == j2 - j1:
            for d in range(i2 - i1):
                if difflib.SequenceMatcher(None, words[i1 + d], hy[j1 + d][0]).ratio() >= 0.6:
                    start[i1 + d] = hy[j1 + d][1]
    known = [k for k, v in enumerate(start) if v is not None]
    filled = list(start)
    for k in range(len(words)):
        if filled[k] is None:
            p = max((q for q in known if q < k), default=None)
            n = min((q for q in known if q > k), default=None)
            t0 = start[p] if p is not None else 0.0
            t1 = start[n] if n is not None else total_dur
            lo = p if p is not None else -1
            hi = n if n is not None else len(words)
            filled[k] = t0 + (t1 - t0) * (k - lo) / (hi - lo)
    out = []
    for li in range(len(script_lines)):
        idx = [k for k, o in enumerate(owner) if o == li]
        out.append((min(filled[k] for k in idx), max(filled[k] for k in idx),
                    sum(start[k] is not None for k in idx), len(idx)))
    return out


def quiet_gap(a, sr, t0, t1, floor_db=-42.0, frame=0.01):
    """Middle of the longest quiet stretch inside [t0, t1], or None."""
    lo, hi = int(t0 * sr), int(t1 * sr)
    seg = a[lo:hi]
    n = int(frame * sr)
    if len(seg) < 2 * n:
        return None
    rms = np.sqrt((seg[: len(seg) // n * n].reshape(-1, n) ** 2).mean(axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < floor_db
    best, run = (0, None), 0
    for i, q in enumerate(list(quiet) + [False]):
        if q:
            run += 1
        else:
            if run > best[0]:
                best = (run, i - run)
            run = 0
    if best[0] < 3:  # need >= 30 ms of quiet
        return None
    return t0 + (best[1] + best[0] / 2) * frame


def cut_points(scene_wav, script_lines):
    """Returns (cuts, report): N-1 cut times and per-line match info."""
    a, sr = sf.read(scene_wav, dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    dur = len(a) / sr
    m = match_lines(script_lines, word_starts_long(scene_wav) if dur > 10 else word_starts(scene_wav), dur)
    cuts, notes = [], []
    for i in range(len(script_lines) - 1):
        last_i, first_n = m[i][1], m[i + 1][0]
        if m[i][2] == 0 or m[i + 1][2] == 0:
            notes.append(f"boundary {i+1}: a neighbouring line had no word match, times interpolated")
        t0, t1 = last_i + 0.08, max(first_n - 0.02, last_i + 0.1)
        c = quiet_gap(a, sr, t0, t1)
        if c is None:
            c = (last_i + first_n) / 2
            notes.append(f"boundary {i+1}: no quiet gap, cut at midpoint")
        cuts.append(c)
    return cuts, {"matched": [(x[2], x[3]) for x in m], "notes": notes, "duration": dur}


def write_lines(scene_wav, cuts, ids, outdir, pad=0.03):
    """Cut the scene into one wav per line, trimming outer silence but leaving a short tail."""
    a, sr = sf.read(scene_wav, dtype="float32")
    bounds = [0.0] + list(cuts) + [len(a) / sr]
    paths = []
    for i, lid in enumerate(ids):
        seg = a[int(bounds[i] * sr): int(bounds[i + 1] * sr)]
        env = np.abs(seg if seg.ndim == 1 else seg.mean(axis=1))
        loud = np.where(env > 10 ** (-45 / 20))[0]
        if len(loud):
            seg = seg[max(0, loud[0] - int(pad * sr)): loud[-1] + int(pad * sr)]
        p = os.path.join(outdir, f"{lid}.wav")
        sf.write(p, seg, sr, subtype="PCM_16")
        paths.append(p)
    return paths
