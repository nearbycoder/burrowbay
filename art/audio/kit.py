import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
rng = np.random.default_rng(11)
def t(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR * .45), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, min(b, SR * .45)], 'band', fs=SR, output='sos'), x)
def dec(d, k): return np.exp(-t(d) * k)
def env(d, a, r):
    n = int(d * SR); e = np.ones(n); na, nr = max(1, int(a * SR)), max(1, int(r * SR)); na = min(na, n); nr = min(nr, n); e[:na] *= np.linspace(0, 1, na) ** .7; e[-nr:] *= np.linspace(1, 0, nr) ** 1.6; return e
def sweep(d, f0, f1, p=1.0): x = t(d) / d; f = f0 * (f1 / f0) ** (x ** p); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def mix(*xs):
    n = max(len(x) + o for x, o in [(x if isinstance(x, tuple) else (x, 0)) for x in xs]); y = np.zeros(n)
    for x in xs: x, o = x if isinstance(x, tuple) else (x, 0); y[o:o + len(x)] += x
    return y
def at(x, s): return (x, int(s * SR))
def rev(x, d=.8, w=.25, bright=5000):
    ir = lp(noise(d) * dec(d, 6.5 / d), bright); ir /= np.sqrt((ir ** 2).sum()); return mix(x, w * fftconvolve(x, ir))
def norm(x, p=.8): return x / (np.abs(x).max() + 1e-9) * p
def fadeout(x, d=.01): n = int(d * SR); x = x.copy(); x[-n:] *= np.linspace(1, 0, n); return x
def grains(d, rate, f0, f1, gd=.012):
    """crackly paper: many tiny filtered noise ticks"""
    y = np.zeros(int(d * SR) + SR // 10); k = rng.poisson(rate * d)
    for _ in range(k): g = noise(gd) * dec(gd, 320); o = int(rng.random() * d * SR); y[o:o + len(g)] += g * rng.random() ** 2
    return bp(y, f0, f1)[:int(d * SR)]
def bell(f, d, k=5, parts=((1, 1), (2.76, .5), (5.4, .25), (8.9, .12))): x = t(d); return sum(a * np.sin(2 * np.pi * f * r * x) * np.exp(-x * k * (1 + i * .6)) for i, (r, a) in enumerate(parts))
def vib(f, d, v=1): x = t(d); return v * (np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2) + .32 * np.sin(2 * np.pi * f * 4 * x) * np.exp(-x * 7) + .08 * np.sin(2 * np.pi * f * 10 * x) * np.exp(-x * 18)) * (1 + .18 * np.sin(2 * np.pi * 5.2 * x)) * env(d, .002, .05)
def loop(x, f=.25):
    n = int(f * SR); a = x[:-n].copy(); w = np.linspace(0, 1, n); a[:n] = x[:n] * np.sqrt(w) + x[-n:] * np.sqrt(1 - w); return a
def midi(m): return 440 * 2 ** ((m - 69) / 12)
