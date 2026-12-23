#!/usr/bin/env python3
"""Speech-cut gate: refuse a reel whose speech is cut inside a word or overlaps other speech.

Used by bin/spec-reel.py before any rendering, and on its own:
    python3 bin/speech_gate.py <spec.json>          # prints every speech piece, exits 1 on a problem

Speech pieces are
  * segments with "audio" >= 0.5 (a shot whose own sound is someone talking), checked at the source in/out;
    mark a loud shot that is only room/water sound with "ambience": true;
  * "voice" entries. Give them "from": {"src", "in", "out"} so the cut is checked on the source take
    (the cleaned wav has fades that hide a clipped word); without it the wav's own head/tail is checked.
A cut is bad when the voice-band (150-8000 Hz, so f/s/th fricatives count) level within +-30 ms of it is above the piece's speech
level (90th percentile) minus 18 dB, i.e. a syllable is still sounding. The gate prints the nearest clean
point within 0.4 s. It also refuses two pieces whose voiced spans overlap in the reel, and a crossfade
that runs over the first or last word of a talking shot. Set "allow_speech_cuts": true in a spec only for
a deliberate mid-word cut (stutter edit), never to silence the check.
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np

HOP = 0.01
MARGIN = 18.0      # dB below the piece's speech level that counts as "between words"
WIN = 0.03         # +- window around a cut
FPS = 30


def envelope(path, a=0.0, b=None):
    """Voice-band level in dB per 10 ms frame of [a, b] of the file's first audio stream."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, a):.3f}"]
    if b is not None:
        cmd += ["-to", f"{b:.3f}"]
    cmd += ["-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
            "-af", "highpass=f=150", "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    n = int(16000 * HOP)
    k = len(x) // n
    if k == 0:
        return np.full(1, -120.0)
    fr = x[: k * n].reshape(k, n)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)


def at(db, t):
    """Max level within +-WIN of time t (seconds from the start of db)."""
    i0, i1 = int(round((t - WIN) / HOP)), int(round((t + WIN) / HOP)) + 1
    i0, i1 = max(0, i0), min(len(db), i1)
    return float(db[i0:i1].max()) if i1 > i0 else -120.0


def nearest_clean(db, t, thr, reach=0.4):
    best = None
    for k in range(int(reach / HOP) + 1):
        for s in (t - k * HOP, t + k * HOP):
            if 0 <= s <= len(db) * HOP and at(db, s) <= thr:
                return s
    return best


def piece(path, a, b, pad=0.45):
    """Envelope around [a, b] with padding; returns (db, offset of a inside db, level, threshold)."""
    lo = max(0.0, a - pad)
    db = envelope(path, lo, b + pad)
    ia, ib = int((a - lo) / HOP), int((b - lo) / HOP)
    inner = db[ia:ib] if ib > ia else db
    level = float(np.percentile(inner, 90))
    return db, a - lo, level, max(level - MARGIN, -50.0)


def snap(path, a, b, reach=0.5, pre=0.06, widen=True):
    """Move a speech piece's in/out into the nearest gap between words, preferring to widen it
    (in earlier, out later) so no syllable is lost; widen=False searches inward first, to drop a
    word on purpose (e.g. start at "finally", not on the word before). Returns (a, b) rounded to 10 ms."""
    db, off, level, thr = piece(path, a, b, pad=reach + 0.1)

    def clean(t):
        return at(db, off + (t - a)) <= thr

    def find(t, first, second):
        for k in range(int(reach / HOP) + 1):
            s = t + first * k * HOP
            if s >= 0 and clean(s):
                return s
        for k in range(int(reach / HOP) + 1):
            s = t + second * k * HOP
            if s >= 0 and clean(s):
                return s
        return t

    # a clip that starts on a word (recording began mid-sentence) keeps its first frame: nothing earlier exists
    a2 = 0.0 if (a <= 0.05 and widen) else (find(a, -1, +1) if widen else find(a, +1, -1))
    b2 = find(b, +1, -1) if widen else find(b, -1, +1)
    # leave a few quiet frames before the first word so the onset is never clipped
    if widen and clean(max(0.0, a2 - pre)):
        a2 = max(0.0, a2 - pre)
    return round(a2, 2), round(b2, 2)


def voiced(db, off, dur, thr):
    """First/last voiced time inside the piece (seconds from piece start), or None."""
    i0, i1 = int(off / HOP), int((off + dur) / HOP)
    idx = np.nonzero(db[i0:i1] > thr)[0]
    if not len(idx):
        return None
    return idx[0] * HOP, (idx[-1] + 1) * HOP


def starts(segments):
    """Reel start of every segment, mirroring spec-reel's join (frame-rounded, xfades overlap)."""
    t, out = 0.0, []
    for i, s in enumerate(segments):
        d = round(((s["out"] - s["in"]) / s.get("speed", 1.0) if "out" in s else s["dur"]) * FPS) / FPS
        tr = s.get("into", {"type": "cut"})
        if i and tr.get("type", "cut") != "cut":
            t -= tr.get("d", 0.4)
        out.append((t, d, tr))
        t += d
    return out


def check(spec, find, log=print):
    problems, spans = [], []
    segs = spec["segments"]
    pos = starts(segs)
    for i, s in enumerate(segs):
        if s.get("audio", 1.0) < 0.5 or "out" not in s or s.get("ambience"):
            continue
        src = find(s["src"])
        sp = s.get("speed", 1.0)
        db, off, level, thr = piece(src, s["in"], s["out"])
        name = f"seg {i} {s['src']} {s['in']}-{s['out']}"
        for label, t in (("in", s["in"]), ("out", s["out"])):
            if label == "in" and t <= 0.02:
                continue  # first frame of the recording: cannot start any earlier
            lv = at(db, off + (t - s["in"]))
            if lv > thr:
                fix = nearest_clean(db, off + (t - s["in"]), thr)
                sug = f"; nearest clean {label} {s['in'] + fix - off:.2f}" if fix is not None else ""
                problems.append(f"{name}: {label} cut at {t} is inside speech ({lv:.0f} dB, words end below {thr:.0f}){sug}")
        v = voiced(db, off, s["out"] - s["in"], thr)
        if v:
            r0, dur, tr = pos[i]
            a, b = r0 + v[0] / sp, r0 + v[1] / sp
            spans.append((a, b, name))
            if tr.get("type", "cut") != "cut" and v[0] / sp < tr.get("d", 0.4):
                problems.append(f"{name}: the {tr['type']} into it ({tr.get('d', 0.4)} s) runs over its first word")
            if i + 1 < len(segs):
                nt = segs[i + 1].get("into", {"type": "cut"})
                if nt.get("type", "cut") != "cut" and (dur - v[1] / sp) < nt.get("d", 0.4):
                    problems.append(f"{name}: the {nt['type']} out of it runs over its last word")
        log(f"  speech {name}: level {level:.0f} dB, voiced {v}")
    for j, vo in enumerate(spec.get("voice", [])):
        fr = vo.get("from")
        name = f"voice {j} {Path(vo['file']).name}"
        if fr:
            src = find(fr["src"])
            db, off, level, thr = piece(src, fr["in"], fr["out"])
            for label, t in (("in", fr["in"]), ("out", fr["out"])):
                if label == "in" and t <= 0.02:
                    continue  # first frame of the recording
                lv = at(db, off + (t - fr["in"]))
                if lv > thr:
                    fix = nearest_clean(db, off + (t - fr["in"]), thr)
                    sug = f"; nearest clean {label} {fr['in'] + fix - off:.2f}" if fix is not None else ""
                    problems.append(f"{name} ({fr['src']}): {label} cut at {t} is inside speech ({lv:.0f} dB > {thr:.0f}){sug}")
            v = voiced(db, off, fr["out"] - fr["in"], thr)
        else:
            path = Path(vo["file"]).expanduser()
            db = envelope(path)
            level = float(np.percentile(db, 90))
            thr = max(level - MARGIN, -50.0)
            dur = len(db) * HOP
            for label, t in (("head", 0.02), ("tail", dur - 0.08)):
                if at(db, t) > thr:
                    problems.append(f"{name}: {label} of the file is mid-word ({at(db, t):.0f} dB > {thr:.0f})")
            v = voiced(db, 0.0, dur, thr)
        if v:
            spans.append((vo["start"] + v[0], vo["start"] + v[1], name))
        log(f"  speech {name}: level {level:.0f} dB, voiced {v}")
    spans.sort()
    for (a0, b0, n0), (a1, b1, n1) in zip(spans, spans[1:]):
        if a1 < b0 - 0.05:
            problems.append(f"{n1} starts talking at {a1:.2f}s while {n0} is still talking (until {b0:.2f}s)")
    return problems


if __name__ == "__main__":
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text())
    root = Path(__file__).resolve().parents[1]
    dirs = [Path(d).expanduser() if Path(d).expanduser().is_absolute() else root / d for d in spec.get("search", [])]
    work = Path(spec.get("work_dir", ".work")).expanduser()
    dirs += [(work if work.is_absolute() else root / work) / "raw", Path.home() / "Downloads"]

    def find(name):
        for d in dirs:
            if (d / name).exists():
                return d / name
        raise FileNotFoundError(name)

    probs = check(spec, find)
    for p in probs:
        print("SPEECH CUT:", p)
    print("speech gate:", "FAIL" if probs else "PASS")
    sys.exit(1 if probs else 0)
