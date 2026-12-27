"""Tạo hiệu ứng âm thanh cho video bằng numpy, không dùng file của ai: python cong_cu/tao_am_thanh.py"""
import wave
from pathlib import Path
import numpy as np

SR, RA = 48000, Path(__file__).resolve().parent.parent / "public" / "am"
rng = np.random.default_rng(7)


def ghi(ten, x, dinh):
    x = x / np.abs(x).max() * dinh
    n = min(480, len(x) // 4)
    x[-n:] *= np.linspace(1, 0, n)
    with wave.open(str(RA / f"{ten}.wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())


def t(giay):
    return np.arange(int(giay * SR)) / SR


def loc(x, thap, cao):
    X, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * np.exp(-((f / cao) ** 4)) * (1 - np.exp(-((f / thap) ** 4))), len(x))


def chuong(tan, dai, tat):
    u = t(dai)
    return sum(a * np.sin(2 * np.pi * tan * k * u) * np.exp(-u * tat * k) for k, a in ((1, 1), (2, .28), (3.01, .1))) * np.minimum(1, u / .004)


# bấm chuột: hai tiếng tách ngắn
u = t(.12); n = loc(rng.standard_normal(len(u)), 1200, 6500)
ghi("bam", n * (np.exp(-u * 420) + .55 * np.where(u > .06, np.exp(-(u - .06) * 480), 0)), .5)
# chuyển cảnh: hơi gió nhẹ
u = t(.55); w = np.sin(np.pi * u / .55) ** 2
ghi("luot", loc(rng.standard_normal(len(u)), 250, 1600) * w + .5 * loc(rng.standard_normal(len(u)), 900, 3800) * w ** 3, .22)
# đặt một mảnh rập xuống vải: tiếng cộp mềm
u = t(.16)
ghi("dat", np.sin(2 * np.pi * (150 * u + 1.2 * (1 - np.exp(-u * 60)))) * np.exp(-u * 38) + .25 * loc(rng.standard_normal(len(u)), 400, 2500) * np.exp(-u * 120), .4)
# số giảm: một nốt trong
ghi("giam", chuong(880, .5, 9), .28)
# hiện một mục
ghi("hien", chuong(587, .3, 16), .2)
# đạt: hai nốt đi lên
x = np.zeros(int(1.1 * SR)); a, b = chuong(659, .9, 5), chuong(988, .95, 4.5)
x[:len(a)] += a; x[int(.12 * SR):int(.12 * SR) + len(b)] += b
ghi("dat_yeu_cau", x, .34)
# lỗi: hai nốt trầm
x = np.zeros(int(.6 * SR)); a, b = chuong(233, .3, 9), chuong(196, .4, 8)
x[:len(a)] += a; x[int(.14 * SR):int(.14 * SR) + len(b)] += b
ghi("loi", x, .42)
# kết: hợp âm nhẹ
x = np.zeros(int(3 * SR))
for i, f0 in enumerate((262, 392, 523, 659)):
    c = chuong(f0, 2.6, 1.5); k = int(i * .07 * SR); x[k:k + len(c)] += c
ghi("ket", x, .36)
