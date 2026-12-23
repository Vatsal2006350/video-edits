#!/usr/bin/env python3
"""splice-check: refuse speech cuts that land inside a word.

Whisper word ends are often 50-150 ms early (soft endings: the "-ties" of "universities",
final s/t/k, trailing vowels), so a cut placed on a whisper timestamp clips the word.
This tool snaps each cut to a real silence valley in the source audio and FAILS any edge
that still sits on speech energy.

Library use (from a cut script):
    from importlib.machinery import SourceFileLoader
    sc = SourceFileLoader('sc', '<repo>/bin/splice-check.py').load_module()
    env = sc.Envelope('voice16k.wav')              # any mono/stereo audio ffmpeg can read
    a, b = env.snap_start(a), env.snap_end(b)      # move into the nearest silence
    sc.gate(env, pieces)                           # raises SystemExit on a clipped edge

CLI:  splice-check.py <audio> <pieces.json>       # pieces = [{"a":..,"b":..}, ...] in source seconds
      exit 1 + a table of bad edges if any cut is inside speech.
Pieces may carry "exact_a"/"exact_b": true (start/end edge) for a deliberate mid-phrase splice that was verified by ear/whisper;
those are reported as NOTE, never silently passed.
"""
import json, subprocess, sys
import numpy as np

HOP = 0.005          # 5 ms analysis grid
WIN = 0.020          # 20 ms RMS window
QUIET_DB = 9.0       # an edge is "silent" if within this many dB of the noise floor
TAIL = 0.040         # an END edge must stay quiet for this long after the cut (catches clipped tails)
HEAD = 0.030         # a START edge must be quiet for this long before the cut


class Envelope:
    def __init__(self, path, sr=16000):
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                                         capture_output=True, check=True).stdout, np.float32)
        hop, win = int(HOP * sr), int(WIN * sr)
        p = np.convolve(x.astype(np.float64) ** 2, np.ones(win) / win, 'same')[::hop]
        self.db = 10 * np.log10(p + 1e-12)
        self.floor = float(np.percentile(self.db, 8))
        self.thr = self.floor + QUIET_DB

    def _i(self, t): return int(round(t / HOP))
    def quiet(self, t0, t1):
        i0, i1 = max(0, self._i(t0)), min(len(self.db), max(self._i(t0) + 1, self._i(t1)))
        return bool(np.all(self.db[i0:i1] < self.thr))
    def level(self, t): return float(self.db[min(len(self.db) - 1, max(0, self._i(t)))])

    def snap_end(self, b, back=0.04, fwd=0.25):
        """First point at/after b (allowing a tiny step back) where the next TAIL is silent."""
        t = b - back
        while t <= b + fwd:
            if self.quiet(t, t + TAIL): return round(t + 0.012, 3)    # land just inside the silence
            t += HOP
        return b                                                       # gate will flag it

    def snap_start(self, a, back=0.25, fwd=0.04):
        """Last point at/before a (allowing a tiny step forward) where the previous HEAD is silent."""
        t = a + fwd
        while t >= a - back:
            if self.quiet(t - HEAD, t): return round(t - 0.012, 3)
            t -= HOP
        return a


def check(env, pieces):
    bad, notes = [], []
    for k, p in enumerate(pieces):
        # an edge that continues straight into the next/previous piece (<= 20 ms apart in the source) is not a cut
        cont_end = k + 1 < len(pieces) and abs(pieces[k + 1]['a'] - p['b']) <= 0.02
        cont_start = k > 0 and abs(p['a'] - pieces[k - 1]['b']) <= 0.02
        for edge, t, ok, ex in (('start', p['a'], env.quiet(p['a'] - HEAD, p['a'] + 0.005), p.get('exact_a')),
                                ('end', p['b'], env.quiet(p['b'] - 0.005, p['b'] + TAIL), p.get('exact_b'))):
            row = (k, edge, round(t, 3), round(env.level(t) - env.floor, 1), p.get('seg', ''))
            if ok or (edge == 'end' and cont_end) or (edge == 'start' and cont_start): continue
            (notes if ex else bad).append(row)
    return bad, notes


def gate(env, pieces):
    bad, notes = check(env, pieces)
    for k, edge, t, lv, seg in notes:
        print(f'  NOTE piece {k} {edge} {t}s is a deliberate splice inside speech (+{lv} dB over floor) [{seg}]')
    if bad:
        print('SPLICE-CHECK FAIL: cuts inside speech (a word will sound clipped):')
        for k, edge, t, lv, seg in bad: print(f'  piece {k} {edge} at {t}s  +{lv} dB over floor  [{seg}]')
        raise SystemExit(1)
    print(f'splice-check OK: {len(pieces)} pieces, {2 * len(pieces)} edges in silence (floor {env.floor:.1f} dB)')


if __name__ == '__main__':
    if len(sys.argv) != 3: print(__doc__); sys.exit(2)
    gate(Envelope(sys.argv[1]), json.load(open(sys.argv[2])))
