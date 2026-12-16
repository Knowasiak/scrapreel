#!/usr/bin/env python3
"""voice.py: record the whole script as ONE take, then write down when every word is spoken.

    python voice.py takes [--voice bf_emma] [--n 3]        Kokoro (Mac, Windows, Linux): audio/take1.wav ...
    python voice.py design "a calm alto narrator" [--n 4]  Qwen3-TTS on Apple silicon (pip install mlx-audio): describe any voice
    python voice.py use audio/take2.wav                    choose a take (or your own recording): audio/voice.wav + audio/words.json

One take, because separate takes drift in tone and the glitches would then sound like different people.
"""
import argparse
import json
import os
import shutil
import subprocess
import urllib.request

CACHE = os.path.expanduser('~/.cache/scrapreel')
KOKORO = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'


def script():
    f = json.load(open('film.json'))
    return ' '.join(b.get('speak', b.get('say', '')) for b in f['beats']).replace('  ', ' ')


def fetch(name):
    p = f'{CACHE}/{name}'
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        print('downloading', name, '(once)')
        urllib.request.urlretrieve(KOKORO + name, p + '.part')
        os.replace(p + '.part', p)
    return p


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('cmd', choices=['takes', 'design', 'use'])
    a.add_argument('arg', nargs='?')
    a.add_argument('--voice', default='bf_emma')
    a.add_argument('--n', type=int, default=3)
    a.add_argument('--speed', type=float, default=1.0)
    o = a.parse_args()
    os.makedirs('audio', exist_ok=True)
    if o.cmd == 'takes':
        import soundfile as sf
        from kokoro_onnx import Kokoro
        k = Kokoro(fetch('kokoro-v1.0.int8.onnx'), fetch('voices-v1.0.bin'))
        for i in range(o.n):
            sp = o.speed * (1 + .07 * (i - (o.n - 1) / 2))
            y, sr = k.create(script(), voice=o.voice, speed=sp, lang='en-gb' if o.voice[0] == 'b' else 'en-us')
            sf.write(f'audio/take{i + 1}.wav', y, sr)
            print(f'audio/take{i + 1}.wav  {len(y) / sr:.1f} s  speed {sp:.2f}')
    elif o.cmd == 'design':
        import numpy as np
        import soundfile as sf
        from mlx_audio.tts.utils import load_model
        m = load_model(os.environ.get('SCRAPREEL_QWEN', 'mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit'))
        for i in range(o.n):
            r = list(m.generate_voice_design(text=script(), language='English', instruct=o.arg or 'A smooth alto narrator, dry and confident, crisp delivery, close microphone.', temperature=.62 + .05 * i))
            y = np.concatenate([np.array(x.audio) for x in r])
            sf.write(f'audio/take{i + 1}.wav', y, r[0].sample_rate)
            print(f'audio/take{i + 1}.wav  {len(y) / r[0].sample_rate:.1f} s')
    else:
        from faster_whisper import WhisperModel
        if os.path.abspath(o.arg) != os.path.abspath('audio/voice.wav'):
            if o.arg.lower().endswith('.wav'):
                shutil.copy(o.arg, 'audio/voice.wav')
            else:
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', o.arg, '-ac', '1', 'audio/voice.wav'], check=True)
        import librosa
        y, _ = librosa.load('audio/voice.wav', sr=16000)      # hand over samples: avoids version trouble between faster-whisper and PyAV
        s, _ = WhisperModel('small.en', device='cpu', compute_type='int8').transcribe(y, word_timestamps=True)
        w = [[x.word.strip(), round(float(x.start), 3), round(float(x.end), 3)] for q in s for x in q.words]
        json.dump(w, open('audio/words.json', 'w'))
        print('script:', script())
        print('heard: ', ' '.join(x[0] for x in w))


if __name__ == '__main__':
    main()
