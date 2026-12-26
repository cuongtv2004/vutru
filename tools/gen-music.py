#!/usr/bin/env python3
"""
Tạo nhạc nền êm, không lời cho site (assets/music.mp3) — tổng hợp hoàn toàn bằng code,
không dùng mẫu âm thanh hay bản nhạc của ai.

    python -m pip install numpy lameenc
    python tools/gen-music.py            # ghi assets/music.mp3

Cấu trúc: 3 vòng hợp âm Cmaj7 – Am7 – Fmaj7 – G6 (mỗi hợp âm 8 giây) gồm nền pad,
bass nhẹ và tiếng chuông thưa theo ngũ cung Đô. Cuối bài nhỏ dần để phát lặp không bị giật.
"""
import os
import numpy as np
import lameenc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR, CHORD, ROUNDS = 44100, 8.0, 3
CHORDS = [[48, 55, 60, 64, 71], [45, 52, 60, 64, 67], [41, 53, 57, 60, 64], [43, 50, 59, 62, 64]]   # số nốt MIDI
LENGTH = int(SR * CHORD * len(CHORDS) * ROUNDS)
rng = np.random.default_rng(9)
mix = np.zeros((LENGTH, 2))
freq = lambda midi: 440.0 * 2 ** ((midi - 69) / 12)


def add(start, sig, pan):
    """Cộng một nốt vào bản nhạc; phần dư ở cuối vòng về đầu."""
    idx = (int(start * SR) + np.arange(len(sig))) % LENGTH
    mix[idx, 0] += sig * np.cos(pan * np.pi / 2)
    mix[idx, 1] += sig * np.sin(pan * np.pi / 2)


def pad(midi, seconds, gain):
    t = np.arange(int(seconds * SR)) / SR
    env = np.minimum(1, t / 3.0) * np.minimum(1, (seconds - t) / 3.5)
    env = 0.5 - 0.5 * np.cos(np.pi * env)
    f, out = freq(midi), np.zeros(len(t))
    for detune in (-0.0016, 0.0, 0.0019):                       # ba lớp hơi lệch nhau cho ấm
        for k, a in ((1, 1.0), (2, 0.22), (3, 0.07)):
            out += a * np.sin(2 * np.pi * f * (1 + detune) * k * t + rng.uniform(0, 6.28))
    return gain * env * out * (1 + 0.08 * np.sin(2 * np.pi * 0.13 * t + rng.uniform(0, 6.28)))


def bell(midi, gain):
    t, f = np.arange(int(5 * SR)) / SR, freq(midi)
    tone = np.sin(2*np.pi*f*t) * np.exp(-t*1.1) + 0.28*np.sin(2*np.pi*2*f*t) * np.exp(-t*2.2) + 0.08*np.sin(2*np.pi*3.01*f*t) * np.exp(-t*4)
    return gain * tone * np.minimum(1, t / 0.02) * np.minimum(1, (5 - t) / 0.5)


SCALE = [72, 74, 76, 79, 81, 84]                                 # Đô Rê Mi Son La Đô
pos = 2
for r in range(ROUNDS):
    for c, chord in enumerate(CHORDS):
        start = (r * len(CHORDS) + c) * CHORD
        for n, midi in enumerate(chord):
            add(start - 1.5, pad(midi, CHORD + 3.5, 0.030 if n else 0.045), 0.2 + 0.15 * n)
        for beat in ([1, 4], [1, 3, 5.5], [2, 4, 6])[(r + c) % 3]:
            pos = int(np.clip(pos + rng.choice([-1, 1, 1, -2, 2, -1]), 0, len(SCALE) - 1))
            pan = rng.uniform(0.25, 0.75)
            for echo, g in ((0, 0.085), (0.75, 0.035), (1.5, 0.016)):
                add(start + beat + echo, bell(SCALE[pos], g), pan if not echo else 1 - pan)

# vang nhẹ: nhân chập vòng với nhiễu tắt dần -> đầu và cuối bài liền nhau
n = int(3.2 * SR); decay = np.exp(-np.arange(n) / SR * 2.0)
for ch in range(2):
    ir = np.zeros(LENGTH); noise = rng.standard_normal(n)
    noise = np.convolve(noise, np.ones(12) / 12, mode="same")     # bớt chói
    ir[:n] = noise * decay; ir /= np.sqrt(np.sum(ir ** 2))
    wet = np.fft.irfft(np.fft.rfft(mix[:, ch]) * np.fft.rfft(ir), LENGTH)
    mix[:, ch] = 0.75 * mix[:, ch] + 0.30 * wet

mix *= 0.085 / np.sqrt(np.mean(mix ** 2))                         # âm lượng vừa phải
peak = np.abs(mix).max()
if peak > 0.7:
    mix *= 0.7 / peak
t = np.arange(LENGTH) / SR
mix *= (np.minimum(1, t / 2.0) * np.minimum(1, (LENGTH / SR - t) / 3.0))[:, None]

enc = lameenc.Encoder()
enc.set_bit_rate(112); enc.set_in_sample_rate(SR); enc.set_channels(2); enc.set_quality(2)
data = enc.encode((mix * 32767).astype("<i2").tobytes()) + enc.flush()
out = os.path.join(ROOT, "assets", "music.mp3")
with open(out, "wb") as fh:
    fh.write(data)
print(f"{out}: {len(data)} bytes, {LENGTH / SR:.0f}s, peak {np.abs(mix).max():.2f}, rms {np.sqrt(np.mean(mix ** 2)):.3f}")
