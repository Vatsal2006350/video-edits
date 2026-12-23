#!/usr/bin/env python3
"""th-cut.py <job.json> -- tighten a talking-head take: drop pauses, zoom-cut at breaks, Rec.709, frame-exact.

job.json:
  {"src": "~/Movies/take.mov", "work": "out/take/work",
   "start": 0.4, "end": 55.6,               # optional trim of the take
   "noise_db": -38, "min_pause": 0.28,      # silencedetect: pauses at least this long are removed
   "pad_in": 0.08, "pad_out": 0.14,         # keep this much air around each phrase
   "zooms": [1.0, 1.08], "zoom_gap": 0.42,  # alternate punch-in when the removed pause was >= zoom_gap
   "face": [540, 760], "keep": [[a, b], ...]}  # optional: never cut inside these source ranges

Writes work/base.mp4 (video only), work/voice.wav (-16 LUFS mono), work/cut.json (source<->edit map).
Every segment is decoded to exactly round(d*30) frames and its audio padded/trimmed to the same length,
then joined with the concat *filter* (the concat demuxer duplicated frames -> lip-sync drift).
"""
import json, os, re, subprocess, sys

TM = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
      "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def silences(src, a, b, noise, dmin):
    out = subprocess.run(['ffmpeg', '-nostats', '-ss', str(a), '-t', str(b - a), '-i', src, '-af',
                          f'highpass=f=80,silencedetect=noise={noise}dB:d={dmin}', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    st = [float(x) + a for x in re.findall(r'silence_start: ([0-9.]+)', out)]
    en = [float(x) + a for x in re.findall(r'silence_end: ([0-9.]+)', out)]
    return list(zip(st, en + [b] * (len(st) - len(en))))


def zoom_vf(z, face):
    if z == 1.0: return 'null'
    w, h = round(1080 / z / 2) * 2, round(1920 / z / 2) * 2
    x = min(max(face[0] - w // 2, 0), 1080 - w); y = min(max(face[1] - int(h * face[1] / 1920), 0), 1920 - h)
    return f'crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos'


def main():
    job = json.load(open(sys.argv[1])); src = os.path.expanduser(job['src'])
    work = job['work']; os.makedirs(work, exist_ok=True)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                               capture_output=True, text=True).stdout)
    a0, b0 = job.get('start', 0.0), job.get('end', dur)
    sil = silences(src, a0, b0, job.get('noise_db', -38), job.get('min_pause', 0.28))
    pin, pout = job.get('pad_in', 0.08), job.get('pad_out', 0.14)
    keep = job.get('keep', [])
    segs = []; cur = a0
    for s, e in sil:
        if any(k0 < s < k1 or k0 < e < k1 for k0, k1 in keep): continue
        if s <= a0 + 0.01:   # leading silence
            cur = max(a0, e - pin); continue
        segs.append([cur, min(s + pout, b0), e - s]); cur = e - pin
    if cur < b0 - 0.1: segs.append([cur, b0, 0])
    zooms = job.get('zooms', [1.0, 1.08]); zgap = job.get('zoom_gap', 0.42); zi = 0
    parts = []; t = 0.0; log = []
    for i, (a, b, gap_after) in enumerate(segs):
        a = round(a * 30) / 30; n = max(1, round((b - a) * 30)); d = n / 30
        z = zooms[zi % len(zooms)]
        out = os.path.join(work, f'seg{i:02d}.mov')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{d + 0.1:.3f}', '-i', src,
                        '-vf', f'{TM},{zoom_vf(z, job.get("face", [540, 760]))},fps=30,setsar=1', '-frames:v', str(n),
                        '-af', f'aresample=48000,afade=t=in:d=0.012,afade=t=out:st={d - 0.025:.3f}:d=0.025,apad,atrim=0:{d:.6f}',
                        '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p',
                        '-c:a', 'pcm_s16le', '-ac', '1', out], check=True)
        parts.append(out); log.append({'i': i, 'src_in': a, 'src_out': a + d, 'edit_in': round(t, 4), 'frames': n, 'zoom': z})
        t += d
        if gap_after >= zgap: zi += 1
    ins = sum((['-i', p] for p in parts), [])
    fc = ''.join(f'[{k}:v]' for k in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0[v]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-c:v', 'libx264', '-crf', '12',
                    '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                    '-colorspace', 'bt709', os.path.join(work, 'base.mp4')], check=True)
    fa = ''.join(f'[{k}:a]' for k in range(len(parts))) + f'concat=n={len(parts)}:v=0:a=1,highpass=f=70,loudnorm=I=-16:TP=-2:LRA=9[a]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fa, '-map', '[a]', '-ar', '48000', '-ac', '1',
                    os.path.join(work, 'voice.wav')], check=True)
    for p in parts: os.remove(p)
    frames = sum(l['frames'] for l in log)
    json.dump({'src': src, 'segments': log, 'frames': frames, 'duration': frames / 30}, open(os.path.join(work, 'cut.json'), 'w'), indent=1)
    print(f'{len(log)} segments, {frames} frames = {frames / 30:.2f}s (source {b0 - a0:.1f}s)')


if __name__ == '__main__':
    main()
