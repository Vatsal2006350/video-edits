#!/usr/bin/env python3
"""voice-restore.py: clean a far / noisy phone-mic voice (tripod across a table, airport hall) WITHOUT losing words.

  python3 bin/voice-restore.py IN.(mov|wav) OUT.wav [--mode blend|mf48|gan] [--score]

blend (default): 0.6 x ClearVoice MossFormer2_SE_48K + 0.4 x DeepFilterNet3 --atten-lim 16.
mf48:  MossFormer2_SE_48K alone (cleaner, a few consonants smeared).
gan:   MossFormerGAN_SE_16K -> MossFormer2_SR_48K. Best DNSMOS but it HALLUCINATES phonemes on a far voice
       ("people should not be afraid or shy" -> "the book did not create a sad, scary series"). Don't ship it on speech.
Measured on one wide tripod take, DNSMOS OVRL / whisper large-v3 vs raw words:
  raw 1.09 all words · DF full (old chain) 2.09 drops words · DF lim16 2.09 ~all · mf48 2.55 2 words wrong
  · blend 2.27 ~all · gan->SR 2.79 garbled.
Always QC the result with whisper against the raw transcript. Local only; models download from HF once.
"""
import os, sys, shutil, subprocess, tempfile, wave
import numpy as np

CV = """import sys
from clearvoice import ClearVoice
task, model, i, o = sys.argv[1:5]
ClearVoice(task=task, model_names=[model])(input_path=i, online_write=True, output_path=o)
"""
MOS = """import os, sys, numpy as np, soundfile as sf, librosa
from speechmos import dnsmos
for p in sys.argv[1:]:
    x, sr = sf.read(p); x = x.mean(1) if x.ndim > 1 else x
    x = librosa.resample(x[:sr * 30], orig_sr=sr, target_sr=16000); x = x / (np.abs(x).max() + 1e-9) * 0.9
    r = dnsmos.run(x, 16000)
    print(f"{os.path.basename(p):28s} SIG {r['sig_mos']:.2f} BAK {r['bak_mos']:.2f} OVRL {r['ovrl_mos']:.2f}")
"""
UV = ['uvx', '--python', '3.11', '--with', 'numpy<2']
SR = 48000
CH, OV = 14 * SR, SR          # ClearVoice's long-audio paths crash past ~20 s ("Undefined type Double"): chunk it


def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)


def rd(p):
    q = p + '.s16.wav'; ff('-i', p, '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', q)
    with wave.open(q) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768


def wr(p, x):
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def clearvoice(tmp, task, model, x, rate=SR):
    """run a ClearVoice model over x in overlapping 14 s chunks, equal-power crossfaded."""
    i, o = os.path.join(tmp, f'in_{model}'), os.path.join(tmp, f'out_{model}')
    os.makedirs(i, exist_ok=True)
    starts = list(range(0, max(1, len(x) - OV), CH - OV))
    for k, s in enumerate(starts): wr(os.path.join(i, f'c{k:03d}.wav'), x[s:s + CH])
    subprocess.run(UV + ['--with', 'clearvoice', 'python', os.path.join(tmp, 'cv.py'), task, model, i, o],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    y = np.zeros(len(x), np.float32); ws = np.zeros(len(x), np.float32)
    for k, s in enumerate(starts):
        seg = rd(os.path.join(o, model, f'c{k:03d}.wav'))[:min(CH, len(x) - s)]; n = len(seg)
        win = np.ones(n, np.float32)
        if k > 0: win[:OV] = np.sin(np.linspace(0, np.pi / 2, OV)) ** 2
        if s + CH < len(x): win[n - OV:] = np.cos(np.linspace(0, np.pi / 2, OV)) ** 2
        y[s:s + n] += seg * win; ws[s:s + n] += win
    return y / np.maximum(ws, 1e-6)


def deepfilter(tmp, raw, lim):
    o = os.path.join(tmp, f'df{lim}')
    subprocess.run(['uvx', '--python', '3.11', '--from', 'deepfilternet', '--with', 'torch==2.2.2', '--with',
                    'torchaudio==2.2.2', '--with', 'numpy<2', '--with', 'soundfile', 'deepFilter', '--atten-lim', str(lim),
                    raw, '-o', o], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return rd(os.path.join(o, os.path.basename(raw).replace('.wav', '_DeepFilterNet3.wav')))


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    mode = sys.argv[sys.argv.index('--mode') + 1] if '--mode' in sys.argv else 'blend'
    tmp = tempfile.mkdtemp(prefix='vrestore_')
    open(os.path.join(tmp, 'cv.py'), 'w').write(CV)
    raw = os.path.join(tmp, 'v.wav'); ff('-i', src, '-map', '0:a:0', '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', raw)
    x = rd(raw)
    if mode == 'gan':
        g = clearvoice(tmp, 'speech_enhancement', 'MossFormerGAN_SE_16K', x)
        y = clearvoice(tmp, 'speech_super_resolution', 'MossFormer2_SR_48K', g)
    else:
        y = clearvoice(tmp, 'speech_enhancement', 'MossFormer2_SE_48K', x)
        if mode == 'blend':
            d = deepfilter(tmp, raw, 16); n = min(len(y), len(d))
            y = 0.6 * y[:n] + 0.4 * d[:n]
            if n < len(x): y = np.concatenate([y, np.zeros(len(x) - n, np.float32)])
    y = y[:len(x)]
    wr(out, y)
    if '--score' in sys.argv:
        open(os.path.join(tmp, 'mos.py'), 'w').write(MOS)
        subprocess.run(UV + ['--with', 'speechmos', '--with', 'onnxruntime', '--with', 'librosa', '--with', 'soundfile',
                             'python', os.path.join(tmp, 'mos.py'), raw, out], stderr=subprocess.DEVNULL)
    shutil.rmtree(tmp, ignore_errors=True)
    print('->', out, f'({mode})')


if __name__ == '__main__':
    main()
