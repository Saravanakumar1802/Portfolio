"""Gives the character his voice: speaks every line and notes when each sound
and each word is heard, so that lips and speech bubble can follow it exactly.

  python speak.py <model dir> src/assets/voice [id ...]

The voice is Kokoro-82M (Apache 2.0). The model folder holds model.onnx,
tokenizer.json and voices/*.bin from huggingface.co/onnx-community/
Kokoro-82M-v1.0-ONNX-timestamped, the edition that also tells how long it holds
every sound. Needs onnxruntime, numpy, scipy and lameenc.

lines.json has the words as the page shows them (src/data/site.js), each with
its pronunciation in Kokoro's alphabet: ˈ and ˌ mark stress, A I O W Y are the
sounds in "day", "my", "go", "now" and "boy".

Writes <id>.mp3 per line and voice.json:
  text → id, length, onset (first sound, to undo the delay MP3 adds),
         words [start, end], sounds [sound, start, end, loudness, stressed]
"""
import json
import os
import sys

import lameenc
import numpy as np
import onnxruntime as ort
from scipy.signal import butter, sosfiltfilt

MODEL, OUT, *ONLY = sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 24000
FRAME = 600  # samples per unit of duration
# Two male voices mixed: the clear one and the younger, livelier one.
VOICE = {'am_michael': 0.5, 'am_fenrir': 0.5}
SPEED = 0.94  # unless a line sets its own
# The sound comes out a little ahead of the durations the model reports
# (measured on its s, z and sh sounds).
AHEAD = 0.0525
LEAD, TAIL = 0.04, 0.12  # silence kept at both ends
LOUDNESS = -19.0  # dB, average while he speaks
STRESS, STOPS = 'ˈˌ', ',.!?:;—…'

vocab = json.load(open(os.path.join(MODEL, 'tokenizer.json'), encoding='utf8'))['model']['vocab']
session = ort.InferenceSession(os.path.join(MODEL, 'model.onnx'), providers=['CPUExecutionProvider'])
styles = {v: np.fromfile(os.path.join(MODEL, 'voices', v + '.bin'), np.float32).reshape(-1, 256) for v in VOICE}


def synthesise(sounds, speed):
    ids = [0] + [vocab[c] for c in sounds] + [0]
    style = sum(w * styles[v][len(sounds)] for v, w in VOICE.items())[None].astype(np.float32)
    feed = dict(input_ids=np.array([ids], np.int64), style=style, speed=np.array([speed], np.float32))
    wave, held = (a.reshape(-1) for a in session.run(['waveform', 'durations'], feed))
    held = np.maximum(1, np.round(held)).astype(int)
    assert held.sum() * FRAME == len(wave)
    return wave.astype(np.float64), np.r_[0, np.cumsum(held)] * FRAME / RATE - AHEAD


def change(wave, hop=60, size=360):
    """How much the sound changes at every moment (2.5 ms steps)."""
    pad = np.pad(wave, size)
    at = np.arange(0, len(wave), hop)
    window = np.hanning(size)
    look = lambda c: np.log(np.abs(np.fft.rfft(pad[c[:, None] + np.arange(size)] * window, axis=1)) ** 2 + 1e-4)  # noqa: E731
    flux = np.abs(look(at + size) - look(at)).mean(1)  # just after against just before
    return at / RATE, flux / flux.max()


def snap(edges, wave):
    """Moves each border between two sounds to where the audio really changes."""
    t, flux = change(wave)
    out = edges.copy()
    for i in range(1, len(edges) - 1):
        near = np.abs(t - edges[i]) < 0.024
        if near.any():
            out[i] = t[near][(flux[near] * np.exp(-0.5 * ((t[near] - edges[i]) / 0.014) ** 2)).argmax()]
    return np.maximum.accumulate(out)


def polish(wave):
    """No rumble, even loudness, no clipping."""
    wave = sosfiltfilt(butter(2, 70, 'highpass', fs=RATE, output='sos'), wave)
    level = np.sqrt(np.convolve(wave**2, np.ones(480) / 480, 'same'))
    spoken = level > level.max() * 0.1
    # Evens out loud and quiet words a little (1.6 : 1), slowly enough to stay unheard.
    slow = np.sqrt(np.convolve(wave**2, np.hanning(4800) / np.hanning(4800).sum(), 'same')) + 1e-4
    wave = wave * np.clip((slow / np.sqrt((wave[spoken] ** 2).mean())) ** (1 / 1.6 - 1), 0.6, 1.5)
    wave *= 10 ** (LOUDNESS / 20) / np.sqrt((wave[spoken] ** 2).mean())
    top = 0.82
    over = np.abs(wave) > top * 0.75  # soft shoulder instead of a hard limit
    wave[over] = np.sign(wave[over]) * top * (0.75 + 0.25 * np.tanh((np.abs(wave[over]) / top - 0.75) / 0.25))
    return wave


def mp3(wave):
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(64)
    encoder.set_in_sample_rate(RATE)
    encoder.set_channels(1)
    encoder.set_quality(2)
    encoder.silence()
    data = encoder.encode((wave * 32767).astype('<i2').tobytes())
    return bytes(data + encoder.flush())


def onset(wave):
    """First moment louder than a tenth of the loudest (same rule in lib/voice.js)."""
    return int(np.argmax(np.abs(wave) > np.abs(wave).max() * 0.1)) / RATE


def build(line):
    spoken = [(i, p) for i, (_, p) in enumerate(line['words']) if p]
    sounds, owner = '', []
    for i, p in spoken:
        gap = ' ' if sounds else ''
        sounds += gap + p
        owner += [None] * len(gap) + [i] * len(p)
    wave, edges = synthesise(sounds, line.get('speed', SPEED))
    # edges[k + 1] … edges[k + 2]: character k (the first unit is the silence before it)
    phones = []
    carry, stressed = None, 0
    for k, c in enumerate(sounds):
        a, b = edges[k + 1], edges[k + 2]
        if c in STRESS:  # the mark takes time too; it belongs to the sound after it
            carry, stressed = a if carry is None else carry, 1 if c == 'ˈ' else 0
        elif c == ' ' and phones and phones[-1][0] != '_':
            phones[-1][2] = carry = (a + b) / 2  # words run into each other
        elif c == ' ' or c in STOPS:
            if phones[-1][0] == '_':
                phones[-1][2] = b
            else:
                phones.append(['_', a, b, 0, None])
        else:
            phones.append([c, a if carry is None else carry, b, stressed, owner[k]])
            carry, stressed = None, 0
    borders = snap(np.array([p[1] for p in phones] + [phones[-1][2]]), wave)
    for p, a, b in zip(phones, borders, borders[1:]):
        p[1], p[2] = a, b

    # The sounds that count: keep a breath of silence around them.
    loud = np.sqrt(np.convolve(wave**2, np.ones(240) / 240, 'same'))
    heard = np.nonzero(loud > loud.max() * 0.012)[0]
    start = max(0, heard[0] - int(LEAD * RATE))
    wave = polish(wave)[start : heard[-1] + int(TAIL * RATE)]
    fade = np.linspace(0, 1, int(0.008 * RATE))
    wave[: len(fade)] *= fade
    wave[-len(fade) * 4 :] *= np.linspace(1, 0, len(fade) * 4)
    length, shift = len(wave) / RATE, start / RATE

    level = lambda a, b: np.sqrt((wave[int(a * RATE) : max(int(b * RATE), int(a * RATE) + 60)] ** 2).mean() + 1e-9)  # noqa: E731
    out, words = [], {}
    for c, a, b, mark, word in phones:
        a, b = np.clip([a - shift, b - shift], 0, length)
        if b - a < 1e-3:
            continue
        out.append([c, a, b, level(a, b) if c != '_' else 0, mark])
        if word is not None:
            words[word] = [min(a, words.get(word, [9e9])[0]), b]
    top = np.percentile([p[3] for p in out], 92)
    out = [[c, round(a, 3), round(b, 3), round(float(np.clip(1 + 20 * np.log10(max(v, 1e-5) / top) / 26, 0, 1)), 2), m] for c, a, b, v, m in out]
    # What is written but not spoken (a waving hand) shows with the word before.
    for i in range(len(line['words'])):
        words.setdefault(i, [words[i - 1][1]] * 2 if i else [0, 0])
    timed = [[round(float(v), 3) for v in words[i]] for i in range(len(line['words']))]
    return wave, dict(id=line['id'], length=round(length, 3), onset=round(onset(wave), 4), words=timed, sounds=out)


os.makedirs(OUT, exist_ok=True)
index = os.path.join(OUT, 'voice.json')
lines = json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf8'))
known = json.load(open(index, encoding='utf8')) if ONLY and os.path.exists(index) else {}
for line in lines:
    text = ' '.join(word for word, _ in line['words'])
    if ONLY and line['id'] not in ONLY:
        continue
    wave, notes = build(line)
    data = mp3(wave)
    open(os.path.join(OUT, line['id'] + '.mp3'), 'wb').write(data)
    known[text] = notes
    print(f"{line['id']:11s} {notes['length']:.2f} s {len(data) / 1024:5.1f} kB  {len(notes['sounds'])} sounds  {text}".encode('ascii', 'ignore').decode())
order = [' '.join(word for word, _ in line['words']) for line in lines]
with open(index, 'w', encoding='utf8', newline='\n') as f:
    f.write('{\n' + ',\n'.join(f'  {json.dumps(t, ensure_ascii=False)}: {json.dumps(known[t], ensure_ascii=False, separators=(",", ":"))}' for t in order if t in known) + '\n}\n')
