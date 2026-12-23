#!/usr/bin/env python3
"""Post-render speech QC: transcribe the finished reel and check that every spoken caption is audible in full.

    uvx --from mlx-whisper python bin/speech-qc.py <reel.mp4> <spec.json>

Captions marked "spoken": true are the words someone says on screen. For each one the reel's own audio is
transcribed (whisper large-v3-turbo, word times) and every caption word of 3+ letters must be heard within
the caption's window (start - 0.6 s .. end + 0.9 s). A missing or clipped word ("vegetari-") fails the reel.
Whisper mishears proper nouns: list accepted spellings in the spec as "qc_aliases": {"Beirut": ["Beirut", "Bayrut"]}.
bin/spec-reel.py runs this after the master render and refuses to export on a failure.
"""
import difflib, json, re, subprocess, sys, tempfile
from pathlib import Path

import mlx_whisper


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    reel, spec_path = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text())
    caps = [c for c in spec.get("captions", []) if c.get("spoken")]
    if not caps:
        print("speech qc: no spoken captions in spec, nothing to check")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(reel), "-vn", "-ac", "1", "-ar", "16000",
                        str(wav)], check=True)
        # no caption prompt: a prompt would let whisper "hear" a word that was clipped off
        r = mlx_whisper.transcribe(str(wav), path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                                   word_timestamps=True, condition_on_previous_text=False, language="en")
    words = [(w["start"], w["end"], norm(w["word"]), w.get("probability", 1.0))
             for s in r["segments"] for w in s.get("words", [])]
    alias = {norm(k): [norm(x) for x in v] for k, v in spec.get("qc_aliases", {}).items()}

    def missing(want, got):
        miss = []
        for w in want:
            ok = any(abs(len(cand) - len(g)) <= 1 and difflib.SequenceMatcher(None, cand, g).ratio() >= 0.85
                     for cand in [w] + alias.get(w, []) for g in got)  # whole word: "vegetari" is not "vegetarian"
            if not ok:
                miss.append(w)
        return miss

    def window(c):
        """Re-hear one caption on its own (padded window, large-v3): a long-form pass drops the first word
        after a hard cut, so a miss there is only a failure if the isolated window misses it too."""
        a, b = max(0.0, c["start"] - 0.4), c["end"] + 0.6
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp) / "w.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i",
                            str(reel), "-vn", "-ac", "1", "-ar", "16000", str(w)], check=True)
            rr = mlx_whisper.transcribe(str(w), path_or_hf_repo="mlx-community/whisper-large-v3-mlx",
                                        word_timestamps=True, condition_on_previous_text=False, language="en")
        return [norm(x["word"]) for s in rr["segments"] for x in s.get("words", [])]

    fails = 0
    for c in caps:
        want = [norm(w) for w in " ".join(c["lines"]).split()]
        want = [w for w in want if len(w) >= 3]
        heard = [w for w in words if c["start"] - 0.6 <= w[0] <= c["end"] + 0.9]
        got = [h[2] for h in heard]
        miss = missing(want, got)
        line = " / ".join(c["lines"])
        if miss:
            got2 = window(c)
            miss2 = missing(want, got2)
            if miss2:
                fails += 1
                print(f"SPEECH FAIL {c['start']:.2f}-{c['end']:.2f} '{line}': not heard clearly: {', '.join(miss2)}"
                      f"   (long pass: {' '.join(got)} | isolated: {' '.join(got2)})")
            else:
                print(f"ok   {c['start']:.2f}-{c['end']:.2f} '{line}'  (re-heard in isolation: {' '.join(got2)})")
        else:
            print(f"ok   {c['start']:.2f}-{c['end']:.2f} '{line}'")
    print("speech qc:", "FAIL" if fails else "PASS", f"({len(caps) - fails}/{len(caps)} spoken captions heard in full)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
