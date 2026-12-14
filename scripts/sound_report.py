# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.24", "pillow>=10"]
# ///
"""Thaddeus Nettle's sound kit: turn audio recordings into evidence he can read.

For each WAV it writes a spectrogram picture and a set of measurements, and it
builds one listening sheet: an HTML page with every clip and a default set of
ratings for a human listener, whose answers come back as JSON.

This is measuring and looking, not listening. The report says so.

Usage:
    uv run --python python3.12 scripts/sound_report.py CLIP.wav [CLIP.wav ...] --out DIR
        [--title "SLOOP 2.8.5"] [--note "C4" ...] [--clip-seconds 8]

    --note       the note a clip is meant to play (C4, A#3...), one per clip in order, or "-"
    --clip-seconds  clips in the listening sheet are cut to this length (default 8)

Writes, in DIR:
    <name>.png          spectrogram (log frequency, dB) over a waveform strip
    <name>.json         the measurements
    report.md           every clip's measurements in one table, with the method
    listen.html         the listening sheet (needs ffmpeg for the short MP3 clips; WAV copies otherwise)
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


# ---------- reading ----------

def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """Return (samples as float32 [n, channels] in -1..1, sample rate). PCM 16/24/32 and float32."""
    try:
        with wave.open(str(path), "rb") as w:
            ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(n)
        if sw == 2:
            x = np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0
        elif sw == 3:
            b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
            v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
            v = np.where(v & 0x800000, v - 0x1000000, v)
            x = v.astype(np.float32) / 8388608.0
        elif sw == 4:
            x = np.frombuffer(raw, "<i4").astype(np.float32) / 2147483648.0
        else:
            raise ValueError(f"{sw * 8}-bit PCM")
        return x.reshape(-1, ch), sr
    except wave.Error:
        pass
    # float WAV (format 3), which the wave module refuses: read the chunks by hand
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("not a WAV file")
    i, fmt, body = 12, None, None
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], int.from_bytes(data[i + 4:i + 8], "little")
        if cid == b"fmt ":
            fmt = data[i + 8:i + 8 + size]
        elif cid == b"data":
            body = data[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    if fmt is None or body is None:
        raise ValueError("no fmt or data chunk")
    tag, ch, sr = int.from_bytes(fmt[0:2], "little"), int.from_bytes(fmt[2:4], "little"), int.from_bytes(fmt[4:8], "little")
    bits = int.from_bytes(fmt[14:16], "little")
    if tag == 0xFFFE:
        tag = int.from_bytes(fmt[24:26], "little")
    if tag == 3 and bits == 32:
        x = np.frombuffer(body, "<f4").astype(np.float32)
    elif tag == 3 and bits == 64:
        x = np.frombuffer(body, "<f8").astype(np.float32)
    else:
        raise ValueError(f"WAV format {tag}, {bits}-bit")
    return x[: len(x) // ch * ch].reshape(-1, ch), sr


# ---------- measurements ----------

def db(v: float, floor: float = -150.0) -> float:
    return round(max(floor, 20 * math.log10(max(v, 1e-12))), 1)


def biquad(x: np.ndarray, b, a) -> np.ndarray:
    """Direct form I, one channel. Slow in pure Python, so run it on blocks via lfilter-like recursion."""
    y = np.zeros_like(x, dtype=np.float64)
    b0, b1, b2 = b
    _, a1, a2 = a
    x1 = x2 = y1 = y2 = 0.0
    xs = x.astype(np.float64)
    for i in range(len(xs)):
        xi = xs[i]
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, xi, y1, yi
        y[i] = yi
    return y


def k_weight_coeffs(sr: int):
    """ITU-R BS.1770 K-weighting, the two stages recomputed for any sample rate."""
    f0, g, q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    k = math.tan(math.pi * f0 / sr)
    vh = 10 ** (g / 20)
    vb = vh ** 0.4996667741545416
    a0 = 1 + k / q + k * k
    s1 = ((vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0), \
         (1.0, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0)
    f0, q = 38.13547087602444, 0.5003270373238773
    k = math.tan(math.pi * f0 / sr)
    a0 = 1 + k / q + k * k
    s2 = (1.0, -2.0, 1.0), (1.0, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0)
    return s1, s2


def loudness(x: np.ndarray, sr: int) -> dict:
    """Integrated loudness (LUFS, gated as BS.1770-4) and the loudest 3 s window (short-term max)."""
    # decimate the work: K-weight each channel (pure Python loop, so cap at 60 s)
    x = x[: sr * 60]
    (b1, a1), (b2, a2) = k_weight_coeffs(sr)
    kw = np.stack([biquad(biquad(x[:, c], b1, a1), b2, a2) for c in range(x.shape[1])], axis=1)
    blk, hop = int(0.4 * sr), int(0.1 * sr)
    if len(kw) < blk:
        return {"integrated_lufs": None, "short_term_max_lufs": None}
    ms = np.array([np.mean(kw[i:i + blk] ** 2, axis=0).sum() for i in range(0, len(kw) - blk + 1, hop)])
    lk = -0.691 + 10 * np.log10(np.maximum(ms, 1e-15))
    g = ms[lk > -70]
    if len(g) == 0:
        integ = None
    else:
        rel = -0.691 + 10 * math.log10(g.mean()) - 10
        g2 = ms[(lk > -70) & (lk > rel)]
        integ = round(-0.691 + 10 * math.log10(g2.mean()), 1) if len(g2) else None
    st = int(3 * sr)
    stm = None
    if len(kw) >= st:
        e = np.cumsum(np.concatenate([[0.0], (kw ** 2).sum(axis=1)]))
        w = (e[st:] - e[:-st])[:: hop] / st
        stm = round(float(-0.691 + 10 * np.log10(max(w.max(), 1e-15))), 1)
    return {"integrated_lufs": integ, "short_term_max_lufs": stm}


def true_peak(x: np.ndarray) -> float:
    """Peak after 4x oversampling by FFT zero-padding, in dBTP (the first 60 s)."""
    x = x[: 48000 * 60]
    pk = 0.0
    for c in range(x.shape[1]):
        n = len(x)
        X = np.fft.rfft(x[:, c])
        Y = np.zeros(2 * n + 1, complex)
        Y[: len(X)] = X
        y = np.fft.irfft(Y, 4 * n) * 4
        pk = max(pk, float(np.abs(y).max()))
    return db(pk)


def spectrum(mono: np.ndarray, sr: int, n: int = 8192):
    """Average power spectrum (Hann, 50 % overlap)."""
    if len(mono) < n:
        mono = np.pad(mono, (0, n - len(mono)))
    win = np.hanning(n)
    frames = [mono[i:i + n] * win for i in range(0, len(mono) - n + 1, n // 2)]
    p = np.mean([np.abs(np.fft.rfft(f)) ** 2 for f in frames], axis=0)
    return np.fft.rfftfreq(n, 1 / sr), p


def pitch(mono: np.ndarray, sr: int) -> dict | None:
    """Fundamental by autocorrelation on the loudest 200 ms, 30 Hz to 2 kHz."""
    w = int(0.2 * sr)
    if len(mono) < w * 2:
        return None
    env = np.convolve(mono ** 2, np.ones(w) / w, "valid")
    i = int(np.argmax(env))
    seg = mono[i:i + w] * np.hanning(w)
    if np.sqrt(np.mean(seg ** 2)) < 1e-3:
        return None
    ac = np.fft.irfft(np.abs(np.fft.rfft(seg, 2 * w)) ** 2)[:w]
    lo, hi = int(sr / 2000), int(sr / 30)
    if hi >= len(ac):
        return None
    lag = lo + int(np.argmax(ac[lo:hi]))
    lag0 = lag
    if lag <= lo + 1 or lag >= hi - 1:
        return {"hz": None, "clarity": 0.0}
    clarity = float(ac[lag] / ac[0]) if ac[0] > 0 else 0
    if clarity < 0.5:
        return {"hz": None, "clarity": round(clarity, 2)}
    if 1 <= lag < len(ac) - 1:   # parabolic interpolation
        a, b, c = ac[lag - 1], ac[lag], ac[lag + 1]
        lag = lag + 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) else lag
    if not (lo * 0.5 < lag < hi * 1.5):
        lag = lo + int(np.argmax(ac[lo:hi]))
    hz = sr / lag
    m = 69 + 12 * math.log2(hz / 440)
    near = round(m)
    return {"hz": round(hz, 2), "note": f"{NOTES[near % 12]}{near // 12 - 1}", "cents_off": round((m - near) * 100, 1),
            "clarity": round(clarity, 2)}


def note_to_hz(name: str) -> float | None:
    name = name.strip().upper().replace("♯", "#")
    flats = {"DB": "C#", "EB": "D#", "GB": "F#", "AB": "G#", "BB": "A#"}
    for k, v in flats.items():
        if name.startswith(k):
            name = v + name[2:]
    for i, nm in sorted(enumerate(NOTES), key=lambda t: -len(t[1])):
        if name.startswith(nm):
            try:
                octave = int(name[len(nm):])
            except ValueError:
                return None
            return 440 * 2 ** ((i + 12 * (octave + 1) - 69) / 12)
    return None


def envelope_times(mono: np.ndarray, sr: int) -> dict:
    """Attack (10 % to 90 % of the peak envelope) and the time from the peak to 40 dB below it."""
    h = max(1, int(0.002 * sr))
    env = np.sqrt(np.convolve(mono ** 2, np.ones(h) / h, "same"))
    pk_i = int(np.argmax(env))
    pk = env[pk_i]
    if pk <= 0:
        return {}
    before = env[: pk_i + 1]
    t10 = np.argmax(before >= 0.1 * pk)
    t90 = np.argmax(before >= 0.9 * pk)
    after = env[pk_i:]
    below = np.nonzero(after < pk * 0.01)[0]
    return {"attack_ms": round((t90 - t10) / sr * 1000, 1),
            "decay_to_minus40_ms": round(below[0] / sr * 1000, 1) if len(below) else None}


def clicks(mono: np.ndarray, sr: int) -> list[float]:
    """Times (s) of sudden broadband bursts: 1 ms blocks whose high-frequency energy (second difference)
    is far above the median of the 60 ms around them. Reliable in gaps, tails and soft or dark sounds;
    a click inside a bright, buzzy note can hide in it, so a listener still matters. The first and
    last 10 ms are skipped."""
    d2 = np.diff(mono, 2) ** 2
    b = max(8, int(0.001 * sr))
    k = len(d2) // b
    if k < 80:
        return []
    e = d2[: k * b].reshape(k, b).sum(axis=1) + 1e-14
    half = 30
    pad = np.pad(e, half, mode="edge")
    win = np.lib.stride_tricks.sliding_window_view(pad, 2 * half + 1)
    med = np.median(win, axis=1)[:k]
    loud = e > max(float(np.median(e)) * 4, 1e-10)
    amp = np.abs(mono[: k * b + 2])[: k * b].reshape(k, b).max(axis=1)
    loud &= amp > 0.003                                  # ignore anything under about -50 dBFS
    hits = np.nonzero((e > 10 * med) & loud)[0]
    out, last = [], -10**9
    for i in hits:
        if i < 10 or i > k - 15:
            continue
        if e[i + 3: i + 13].mean() > 0.1 * e[i]:          # still bright 3-13 ms later: a hit (hat, snare), not a click
            last = i
            continue
        if i - last > 20:
            out.append(round(i * b / sr, 3))
        last = i
    return out[:200]


def dropouts(mono: np.ndarray, sr: int) -> list[float]:
    """Times (s) where the sound stops dead for 1 ms or more in the middle of a loud passage: the
    samples go to exactly zero with sound on both sides, as when an audio buffer is missed."""
    n = int(0.001 * sr)
    if len(mono) < 20 * n:
        return []
    still = mono == 0
    edges = np.diff(np.concatenate([[0], still.astype(np.int8), [0]]))
    starts, ends = np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]
    w = int(0.01 * sr)
    out = []
    for s0, e0 in zip(starts, ends):
        if e0 - s0 < n or e0 - s0 > 100 * n or s0 < w or e0 + w > len(mono):   # 1 to 100 ms: longer is a rest
            continue
        before, after = mono[s0 - w: s0], mono[e0: e0 + w]
        if min(np.sqrt(np.mean(before ** 2)), np.sqrt(np.mean(after ** 2))) > 0.01:
            out.append(round(s0 / sr, 3))
    return out[:50]


# ---------- the audio check ----------
# Each check returns (level, finding). Levels: "ok", "watch" (look at the spectrogram, ask a listener),
# "problem" (a fault unless the sound was meant to do it: a bitcrusher crushes, a vinyl preset crackles).

def frames(mono: np.ndarray, sr: int, ms: float = 50.0):
    n = int(sr * ms / 1000)
    k = len(mono) // n
    return mono[: k * n].reshape(k, n) if k else mono[None, :]


def check_internal_clipping(x: np.ndarray) -> tuple[str, str, dict]:
    """Flat tops: runs of 3+ samples held at the same value at the very top of the waveform.
    At full scale that is output clipping; below it, something clipped inside and was turned down after."""
    peak = float(np.abs(x).max())
    if peak <= 0:
        return "ok", "silent", {}
    held = 0
    for c in range(x.shape[1]):
        a = x[:, c]
        top = np.abs(a) >= peak * 0.98
        same = np.concatenate([[False], np.abs(np.diff(a)) < max(1e-7, peak * 1e-5)])
        run = top & same & np.concatenate([[False], top[:-1]])
        # a run of length L contributes L-1 'same' samples; count samples in runs of 3+
        edges = np.diff(np.concatenate([[0], run.astype(np.int8), [0]]))
        starts, ends = np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]
        held += int(sum(e - s + 1 for s, e in zip(starts, ends) if e - s >= 2))
    frac = held / x.size
    ev = {"flat_top_samples": held, "flat_top_pct": round(100 * frac, 3), "peak_dbfs": db(peak)}
    if held < 6:
        return "ok", "no flat tops", ev
    where = "at full scale: output clipping" if peak >= 0.999 else \
        f"at {db(peak)} dBFS, below full scale: clipped inside, then turned down"
    level = "problem" if frac > 0.0005 else "watch"
    return level, f"{held} samples held flat at the peak, {where}", ev


def check_distortion(mono: np.ndarray, sr: int, f: np.ndarray, p: np.ndarray, m: dict) -> tuple[str, str, dict]:
    """For a clip with a clear pitch: energy that is not on the harmonics. Folded-back aliasing and
    intermodulation land between the harmonics; clean synth tones, even bright ones, do not."""
    pi = m.get("pitch") or {}
    f0 = pi.get("hz")
    if not f0 or (pi.get("clarity") or 0) < 0.85:
        return "ok", "no clear single pitch, so not measured", {}
    ce = pi.get("cents_from_expected")
    if ce is None or abs((ce + 600) % 1200 - 600) > 60:
        return "ok", "measured only on a single note named with --note", {}
    f0 = note_to_hz(pi["expected"]) * 2 ** (((ce + 600) % 1200 - 600) / 1200)   # octave slips forgiven
    w = int(0.3 * sr)
    if len(mono) < w:
        return "ok", "too short to measure", {}
    env = np.convolve(mono ** 2, np.ones(w) / w, "valid")
    i = int(np.argmax(env))
    seg = mono[i:i + w]
    nn = np.arange(w) / (w - 1)
    bh = 0.35875 - 0.48829 * np.cos(2 * np.pi * nn) + 0.14128 * np.cos(4 * np.pi * nn) - 0.01168 * np.cos(6 * np.pi * nn)
    N = 1 << int(math.ceil(math.log2(w * 2)))
    p = np.abs(np.fft.rfft(seg * bh, N)) ** 2
    f = np.fft.rfftfreq(N, 1 / sr)
    lo = f0 * 0.75
    band = (f >= lo) & (f < min(sr / 2, 16000))
    on = np.zeros_like(f, dtype=bool)
    k = 1
    while k * f0 < min(sr / 2, 16000):
        on |= np.abs(f - k * f0) <= max(f0 * 0.03, 4 * sr / w)
        k += 1
    harm = float(p[band & on].max()) if np.any(band & on) else 0.0
    offp = float(p[band & ~on].max()) if np.any(band & ~on) else 0.0
    spur = 10 * math.log10(max(offp, 1e-30) / max(harm, 1e-30))
    below = float(p[(f >= 30) & (f < f0 * 0.8)].sum()) / (float(p[f >= 30].sum()) or 1.0)
    ev = {"strongest_between_harmonics_db": round(spur, 1), "below_fundamental_pct": round(100 * below, 2)}
    if spur > -40 or below > 0.05:
        return "watch", f"a tone {round(spur)} dB under the loudest harmonic sits between the harmonics: " \
                        "aliasing or intermodulation, or partials the sound is built with (bells, tines, FM); " \
                        "the spectrogram tells which", ev
    if spur > -55:
        return "watch", f"a tone {round(spur)} dB under the loudest harmonic sits between the harmonics", ev
    return "ok", f"clean: nothing between the harmonics above {round(spur)} dB", ev


def check_noise(mono: np.ndarray, sr: int) -> tuple[str, str, dict]:
    """Hiss and hum where the sound is quiet. Needs quiet moments: gaps, tails, the end of the clip."""
    fr = frames(mono, sr)
    lev = np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12
    top = float(np.percentile(lev, 95))
    quiet = fr[lev < top * 10 ** (-20 / 20)]          # gaps and tails: 20 dB under the loud part
    ev: dict = {"quiet_windows": int(len(quiet))}
    if len(quiet) < 4:
        return "ok", "no quiet moments to measure the noise in (record a gap or a tail)", ev
    ql = np.sqrt(np.mean(quiet ** 2, axis=1))
    quiet = quiet[ql <= np.percentile(ql, 50)]       # the quieter half of them
    floor = float(np.sqrt(np.mean(quiet ** 2)))
    spec = np.mean([np.abs(np.fft.rfft(q * np.hanning(len(q)))) ** 2 for q in quiet], axis=0) + 1e-20
    flat = float(np.exp(np.mean(np.log(spec[1:]))) / np.mean(spec[1:]))   # 1 = white noise, ~0 = tones
    # hum is looked for in the longest unbroken quiet stretch: pieces cut from here and there would scramble its phase
    low, best_run, run0 = lev < top * 10 ** (-20 / 20), (0, 0), None
    for i in range(len(low) + 1):
        if i < len(low) and low[i]:
            run0 = i if run0 is None else run0
        elif run0 is not None:
            best_run, run0 = max(best_run, (i - run0, run0)), None
    cat = fr[best_run[1]: best_run[1] + best_run[0]].ravel()
    cs = np.abs(np.fft.rfft(cat * np.hanning(len(cat)))) ** 2 + 1e-20
    cf = np.fft.rfftfreq(len(cat), 1 / sr)
    hum = None
    for base in (50, 60):
        on_ = (np.abs(cf - base) <= 1.5)
        near = (np.abs(cf - base) > 3) & (np.abs(cf - base) <= 12)
        if not on_.any() or not near.any():          # too little quiet to tell 50 Hz from its neighbours
            continue
        if cs[on_].max() > 100 * np.median(cs[near]) and cs[on_].max() > 1e-3 * cs.max():
            hum = base if hum is None or cs[on_].max() > best else hum
            best = cs[on_].max() if hum == base else best
    ev.update({"floor_dbfs": db(floor), "flatness": round(flat, 2), "hum_hz": hum,
               "floor_below_loud_db": round(db(top) - db(floor), 1)})
    kind = "hiss" if flat > 0.25 else "tonal residue" if flat < 0.05 else "noise"
    if hum:
        return "problem", f"hum at {hum} Hz in the quiet parts", ev
    if flat < 0.05:
        return "ok", f"the quiet parts are the sound's own tails (tonal, {db(floor)} dBFS), not noise", ev
    if db(floor) > -55:
        return "problem", f"{kind} at {db(floor)} dBFS in the quiet parts", ev
    if db(floor) > -70 and flat > 0.25:
        return "watch", f"hiss at {db(floor)} dBFS in the quiet parts", ev
    return "ok", f"quiet parts at {db(floor)} dBFS", ev


def check_crackle(mono: np.ndarray, sr: int, clicks_s: list[float], onsets: list[float]) -> tuple[str, str, dict]:
    """Clicks that are not note starts. One or two can be a note ending badly; many is crackle."""
    gaps = dropouts(mono, sr)
    # attack clicks: a burst of high frequencies in a note's first 5 ms, against its next 20-100 ms
    d2 = np.diff(mono, 2) ** 2
    bursts = []
    for o in onsets:
        i = int(o * sr)
        win = np.abs(mono[i: i + int(0.04 * sr)])
        if len(win) == 0 or win.max() <= 0:
            continue
        i += int(np.argmax(win > 0.1 * win.max()))          # the first real sound of the note
        a, b = d2[i: i + int(0.005 * sr)], d2[i + int(0.02 * sr): i + int(0.1 * sr)]
        if len(a) and len(b) and b.mean() > 0 and np.abs(mono[i: i + int(0.1 * sr)]).max() > 0.01:
            bursts.append(round(10 * math.log10((a.mean() + 1e-20) / b.mean()), 1))
    stray = [c for c in clicks_s if all(not (o - 0.01 <= c <= o + 0.06) for o in onsets)]
    rate = len(stray) / max(len(mono) / sr, 1e-9)
    ev = {"stray_clicks": len(stray), "per_second": round(rate, 2), "at_s": stray[:10], "dropouts_at_s": gaps[:10],
          "attack_burst_db": max(bursts) if bursts else None}
    if rate > 1.0 or len(stray) >= 4:
        return "problem", f"crackle: {len(stray)} clicks away from note starts ({ev['per_second']}/s)", ev
    if gaps:
        return "problem", f"{len(gaps)} dropout(s), the sound cut dead mid-note, at " \
                          f"{', '.join(f'{g:g}' for g in gaps[:5])} s", ev
    if stray:
        return "watch", f"{len(stray)} click(s) away from note starts, at {', '.join(f'{s:g}' for s in stray[:5])} s", ev
    if bursts and max(bursts) >= 12:
        return "watch", f"note starts {max(bursts)} dB brighter in their first 5 ms than after: an attack click, " \
                        "or a deliberately sharp attack", ev
    return "ok", "no clicks away from note starts" + (f"; attacks +{max(bursts)} dB" if bursts else ""), ev


def check_quality(x: np.ndarray, sr: int, f: np.ndarray, p: np.ndarray) -> tuple[str, str, dict]:
    """Bandwidth (where the highs stop), resolution (how fine the steps of the waveform are), DC."""
    sm = np.convolve(p, np.ones(9) / 9, "same")
    ref = float(np.percentile(sm[(f > 100) & (f < 4000)], 99)) if np.any((f > 100) & (f < 4000)) else float(sm.max())
    live = np.nonzero(sm > ref * 1e-7)[0]                           # 70 dB under the strong part
    bw = float(f[live[-1]]) if len(live) else 0.0
    vals = np.unique(np.round(x[np.abs(x) > 1e-6].ravel().astype(np.float64), 9))
    bits = None
    if len(vals) > 16:
        step = float(np.min(np.diff(vals)))
        rng = float(vals[-1] - vals[0])
        bits = round(math.log2(rng / step), 1) if step > 0 else None
    dc = float(x.mean())
    ev = {"bandwidth_hz": round(bw), "resolution_bits": bits, "dc_offset": round(dc, 5),
          "nyquist_hz": sr // 2}
    notes = []
    level = "ok"
    if bits is not None and bits < 12:
        level, notes = "problem", notes + [f"coarse steps, about {bits} bits"]
    if bw < 8000:
        level = "problem" if level == "problem" else "watch"
        notes.append(f"nothing above {bw / 1000:.1f} kHz (a low sample rate, or a dark sound)")
    if abs(dc) > 0.01:
        level = "watch" if level == "ok" else level
        notes.append(f"DC offset {dc:+.3f}")
    if not notes:
        return "ok", f"full range to {bw / 1000:.1f} kHz" + (f", {bits} bits" if bits else ""), ev
    return level, "; ".join(notes), ev


def check_interest(mono: np.ndarray, sr: int) -> tuple[str, str, dict]:
    """How much the sound changes and how much is in it. A measure of movement and density, not taste:
    a held test note should be static, and a static sound can be beautiful."""
    fr = frames(mono, sr)
    lev = np.sqrt(np.mean(fr ** 2, axis=1))
    on = lev > max(float(lev.max()) * 10 ** (-30 / 20), 1e-6)
    if on.sum() < 6:
        return "ok", "too short or too quiet to judge movement", {}
    S = np.abs(np.fft.rfft(fr[on] * np.hanning(fr.shape[1]), axis=1)) + 1e-12
    ff = np.fft.rfftfreq(fr.shape[1], 1 / sr)
    cen = (S ** 2 * ff).sum(axis=1) / (S ** 2).sum(axis=1)
    cen_oct = float(np.std(np.log2(np.maximum(cen, 20))))
    lev_db = 20 * np.log10(lev[on])
    dyn = float(np.std(lev_db))
    Sn = S / S.sum(axis=1, keepdims=True)
    flux = float(np.mean(np.sum(np.abs(np.diff(Sn, axis=0)), axis=1))) / 2   # 0 = same shape, 1 = all new
    avg = np.mean(S ** 2, axis=0)
    pk = (avg[1:-1] > avg[:-2]) & (avg[1:-1] > avg[2:]) & (avg[1:-1] > avg.max() * 1e-4)
    partials = int(pk.sum())
    flat = float(np.exp(np.mean(np.log(avg[1:]))) / np.mean(avg[1:]))
    ev = {"centroid_movement_oct": round(cen_oct, 3), "level_movement_db": round(dyn, 1),
          "spectral_change": round(flux, 3), "peaks_within_40db": partials, "flatness": round(flat, 3)}
    moving = cen_oct > 0.25 or flux > 0.25 or dyn > 6
    still = cen_oct < 0.05 and flux < 0.08 and dyn < 2
    movement = "evolving" if moving else "static" if still else "some movement"
    richness = "dense / noisy" if flat > 0.3 else "rich" if partials >= 25 else "sparse" if partials < 6 else "moderate"
    ev.update({"movement": movement, "richness": richness})
    level = "watch" if still and richness == "sparse" else "ok"
    return level, f"{movement}, {richness}" + (" (little changes and little is in it: plain, or a test tone)"
                                                if level == "watch" else ""), ev


def onset_times(mono: np.ndarray, sr: int) -> list[float]:
    """Note starts: the 30 ms after a point holds 4x the energy of the 30 ms before it. A lone click
    is too short to do that, so clicks are not mistaken for notes. The clip's own start counts."""
    h = int(0.005 * sr)
    w = int(0.03 * sr)
    if len(mono) < 2 * w:
        return [0.0]
    c = np.concatenate([[0.0], np.cumsum(mono.astype(np.float64) ** 2)])
    loud0 = float(np.sqrt(np.mean(mono[:w].astype(np.float64) ** 2))) > 0.02
    out, last = ([0.0], 0.0) if loud0 else ([], -1.0)
    for i in range(w, len(mono) - w, h):
        before = (c[i] - c[i - w]) / w
        after = (c[i + w] - c[i]) / w
        if after > 4e-4 and after > 4 * before + 1e-9:
            t = i / sr
            if t - last > 0.05:
                out.append(round(t, 3))
            last = t
    return out


def audio_check(x: np.ndarray, sr: int, f: np.ndarray, p: np.ndarray, m: dict) -> dict:
    mono = x.mean(axis=1)
    on = onset_times(mono, sr)
    res = {}
    for name, (lvl, txt, ev) in {
        "clipping": check_internal_clipping(x),
        "distortion": check_distortion(mono, sr, f, p, m),
        "noise": check_noise(mono, sr),
        "crackle": check_crackle(mono, sr, m.get("possible_clicks_s", []), on),
        "quality": check_quality(x, sr, f, p),
        "interest": check_interest(mono, sr),
    }.items():
        res[name] = {"level": lvl, "finding": txt, **ev}
    return res


def analyse(x: np.ndarray, sr: int, want_note: str | None) -> dict:
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max())
    rms = float(np.sqrt(np.mean(x ** 2)))
    f, p = spectrum(mono, sr)
    tot = p.sum() or 1.0
    bands = {"sub 20-60": (20, 60), "bass 60-250": (60, 250), "low-mid 250-500": (250, 500),
             "mid 500-2k": (500, 2000), "high-mid 2k-6k": (2000, 6000), "air 6k-20k": (6000, 20000)}
    band_pct = {k: round(100 * float(p[(f >= lo) & (f < hi)].sum() / tot), 1) for k, (lo, hi) in bands.items()}
    centroid = float((f * p).sum() / tot)
    # noise floor: the quietest 10 % of 50 ms windows
    w = int(0.05 * sr)
    wins = [np.sqrt(np.mean(mono[i:i + w] ** 2)) for i in range(0, max(1, len(mono) - w), w)]
    floor = float(np.percentile(wins, 10)) if wins else 0.0
    m = {
        "seconds": round(len(x) / sr, 2), "sample_rate": sr, "channels": int(x.shape[1]),
        "peak_dbfs": db(peak), "true_peak_dbtp": true_peak(x), "rms_dbfs": db(rms),
        "crest_db": round(db(peak) - db(rms), 1) if rms > 0 else None,
        "clipped_samples": int(np.sum(np.abs(x) >= 0.999)),
        "dc_offset": round(float(mono.mean()), 5),
        "noise_floor_dbfs": db(floor),
        "spectral_centroid_hz": round(centroid),
        "band_energy_pct": band_pct,
    }
    m.update(loudness(x, sr))
    if x.shape[1] == 2:
        l, r = x[:, 0], x[:, 1]
        den = math.sqrt(float((l * l).sum() * (r * r).sum())) or 1.0
        mid, side = (l + r) / 2, (l - r) / 2
        m["stereo_correlation"] = round(float((l * r).sum()) / den, 3)
        m["side_to_mid_db"] = round(db(float(np.sqrt(np.mean(side ** 2)))) - db(float(np.sqrt(np.mean(mid ** 2)))), 1)
    m["pitch"] = pitch(mono, sr)
    if want_note and m["pitch"] and m["pitch"].get("hz"):
        target = note_to_hz(want_note)
        if target:
            m["pitch"]["expected"] = want_note
            m["pitch"]["cents_from_expected"] = round(1200 * math.log2(m["pitch"]["hz"] / target), 1)
    m.update(envelope_times(mono, sr))
    m["possible_clicks_s"] = clicks(mono, sr)
    m["check"] = audio_check(x, sr, f, p, m)
    return m


# ---------- pictures ----------

def colormap(v: np.ndarray) -> np.ndarray:
    """0..1 to RGB: black, deep blue, magenta, orange, pale yellow."""
    stops = np.array([[0, 0, 0], [30, 20, 90], [150, 30, 120], [240, 120, 40], [255, 240, 180]], float)
    v = np.clip(v, 0, 1) * (len(stops) - 1)
    i = np.minimum(v.astype(int), len(stops) - 2)
    t = (v - i)[..., None]
    return (stops[i] * (1 - t) + stops[i + 1] * t).astype(np.uint8)


def draw(x: np.ndarray, sr: int, title: str, out: Path) -> None:
    W, H, WAVE_H, PAD = 1200, 420, 110, 46
    mono = x.mean(axis=1)
    n = 4096
    hop = max(64, (len(mono) - n) // W) if len(mono) > n else 64
    mono_p = np.pad(mono, (0, max(0, n - len(mono))))
    win = np.hanning(n)
    cols = [np.abs(np.fft.rfft(mono_p[i:i + n] * win)) for i in range(0, max(1, len(mono_p) - n + 1), hop)]
    S = 20 * np.log10(np.array(cols).T + 1e-9)
    S -= S.max()
    freqs = np.fft.rfftfreq(n, 1 / sr)
    fmin, fmax = 20.0, min(20000.0, sr / 2)
    rows = np.geomspace(fmin, fmax, H)
    idx = np.clip(np.searchsorted(freqs, rows), 0, len(freqs) - 1)
    img = S[idx][::-1]                                      # low frequencies at the bottom
    img = colormap((img + 90) / 90)                          # 90 dB range
    spec = Image.fromarray(img).resize((W, H), Image.NEAREST)
    canvas = Image.new("RGB", (W + PAD, H + WAVE_H + 60), (18, 16, 14))
    canvas.paste(spec, (PAD, 30))
    d = ImageDraw.Draw(canvas)
    d.text((PAD, 8), f"{title}  ·  spectrogram, 20 Hz-{fmax / 1000:.0f} kHz log, 90 dB range  ·  "
                     f"{len(mono) / sr:.2f} s", fill=(235, 225, 200))
    for fr in (50, 100, 250, 500, 1000, 2500, 5000, 10000):
        if fmin < fr < fmax:
            y = 30 + H - 1 - int(H * math.log(fr / fmin) / math.log(fmax / fmin))
            d.line([(PAD - 5, y), (PAD + W, y)], fill=(70, 66, 60))
            d.text((2, y - 6), f"{fr // 1000}k" if fr >= 1000 else str(fr), fill=(200, 190, 170))
    secs = len(mono) / sr
    step = 0.5 if secs <= 5 else 1 if secs <= 12 else 5
    t = 0.0
    while t <= secs:
        xx = PAD + int(W * t / secs)
        d.line([(xx, 30 + H), (xx, 30 + H + WAVE_H)], fill=(50, 47, 43))
        d.text((xx + 2, 30 + H + WAVE_H + 4), f"{t:g}s", fill=(200, 190, 170))
        t += step
    # waveform strip: min / max per pixel column
    y0 = 30 + H + WAVE_H // 2
    seg = np.array_split(mono, W) if len(mono) >= W else [mono]
    for i, s in enumerate(seg):
        if len(s):
            a, b = float(s.min()), float(s.max())
            d.line([(PAD + i, y0 - int(b * WAVE_H / 2)), (PAD + i, y0 - int(a * WAVE_H / 2))], fill=(240, 160, 70))
    d.line([(PAD, y0), (PAD + W, y0)], fill=(90, 84, 76))
    canvas.save(out)


# ---------- listening sheet ----------

RATINGS = [
    ("overall", "Overall, do you like it?", ["1", "2", "3", "4", "5"], "1 not at all, 5 very much"),
    ("brightness", "Tone", ["too dark", "a bit dark", "balanced", "a bit bright", "too bright"], ""),
    ("clarity", "Clarity", ["muddy", "a bit muddy", "clear", "very clear"], "can you pick out each part?"),
    ("punch", "Punch / weight", ["weak", "fine", "strong", "n/a"], "drums and basses"),
    ("noise", "Clicks, pops or crackle", ["none", "one or two", "many"], "note where, in the comment"),
    ("distortion", "Distortion", ["clean", "warm", "gritty", "harsh, unwanted"], ""),
    ("character", "Character", ["could be any synth", "a little", "distinct", "unmistakable"], "would you know it again?"),
    ("tuning", "Tuning", ["in tune", "slightly off", "clearly off", "n/a"], ""),
]


def make_clip(src: Path, dst_dir: Path, seconds: float) -> str:
    """A short MP3 for the sheet if ffmpeg is there, else a WAV copy."""
    if shutil.which("ffmpeg"):
        dst = dst_dir / (src.stem + ".mp3")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-t", str(seconds),
                            "-af", f"afade=t=out:st={max(0.0, seconds - 0.3)}:d=0.3", "-b:a", "192k", str(dst)])
        if r.returncode == 0:
            return dst.name
    dst = dst_dir / src.name
    if dst.resolve() != src.resolve():
        shutil.copyfile(src, dst)
    return dst.name


def sheet(title: str, clips: list[tuple[str, str, dict]], out: Path) -> None:
    """clips: (id, audio file, measurements)."""
    def esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

    blocks = []
    for cid, audio, m in clips:
        rows = []
        for key, label, opts, hint in RATINGS:
            btns = "".join(f'<label><input type="radio" name="{esc(cid)}:{key}" value="{esc(o)}"> {esc(o)}</label>'
                           for o in opts)
            rows.append(f'<div class="row"><span class="q">{esc(label)}'
                        f'{f" <small>{esc(hint)}</small>" if hint else ""}</span>{btns}</div>')
        blocks.append(f'''<section data-id="{esc(cid)}"><h2>{esc(cid)}</h2>
<audio controls preload="none" src="{esc(audio)}"></audio>
{''.join(rows)}
<textarea name="{esc(cid)}:comment" placeholder="Anything else? Times help: 'click at 0:03'."></textarea></section>''')
    html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Listening sheet · {esc(title)}</title>
<style>
body{{font:16px/1.45 system-ui,sans-serif;background:#141210;color:#eee3cc;max-width:760px;margin:2em auto;padding:0 1em}}
h1{{font-size:1.4em}} h2{{font-size:1.05em;margin:0 0 .4em;color:#f0a046}}
section{{border:1px solid #3a342c;border-radius:10px;padding:1em;margin:1em 0}}
audio{{width:100%;margin-bottom:.6em}} .row{{display:flex;flex-wrap:wrap;gap:.3em .9em;align-items:center;margin:.35em 0}}
.q{{min-width:13em;font-weight:600}} small{{color:#9b917f;font-weight:400}} label{{white-space:nowrap}}
textarea{{width:100%;min-height:3.5em;margin-top:.5em;background:#1e1b17;color:inherit;border:1px solid #3a342c;border-radius:6px}}
button{{font:inherit;padding:.5em 1em;border-radius:8px;border:0;background:#f0a046;color:#141210;font-weight:700;cursor:pointer}}
#out{{width:100%;min-height:8em;font:13px ui-monospace,monospace}}
</style></head><body>
<h1>Listening sheet · {esc(title)}</h1>
<p>Thaddeus cannot hear. Play each clip, pick what fits, skip what you can't judge. Answers stay in this browser.
Then press <b>Copy answers</b> and paste them back into the chat.</p>
<p><label>Listened on <input name="_:device" placeholder="headphones, studio monitors, laptop..."></label></p>
{''.join(blocks)}
<p><button id="copy">Copy answers</button></p><textarea id="out" readonly></textarea>
<script>
const KEY="nettle-sheet:"+location.pathname;
const saved=JSON.parse(localStorage.getItem(KEY)||"{{}}");
for(const el of document.querySelectorAll("input,textarea[name]")){{
  const v=saved[el.name]; if(v==null)continue;
  if(el.type==="radio")el.checked=el.value===v; else el.value=v;
}}
function collect(){{
  const a={{}};
  for(const el of document.querySelectorAll("input,textarea[name]")){{
    if(el.type==="radio"&&!el.checked)continue; if(!el.value)continue; a[el.name]=el.value;
  }}
  return a;
}}
document.addEventListener("input",()=>localStorage.setItem(KEY,JSON.stringify(collect())));
document.getElementById("copy").onclick=async()=>{{
  const a=collect(), res={{sheet:{json.dumps(title)},listener_device:a["_:device"]||null,clips:{{}}}};
  for(const [k,v] of Object.entries(a)){{const [c,q]=k.split(":");if(c==="_")continue;(res.clips[c]??={{}})[q]=v;}}
  const t=JSON.stringify(res,null,1); document.getElementById("out").value=t;
  try{{await navigator.clipboard.writeText(t)}}catch(e){{}}
}};
</script></body></html>'''
    out.write_text(html)


# ---------- report ----------

def fmt(v):
    return "–" if v is None else v


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wavs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="Recordings")
    ap.add_argument("--note", action="append", default=[], help="expected note per clip, in order, or '-'")
    ap.add_argument("--clip-seconds", type=float, default=8.0)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    clips, lines, checks = [], [], []
    for i, path in enumerate(a.wavs):
        x, sr = read_wav(path)
        note = a.note[i] if i < len(a.note) and a.note[i] != "-" else None
        m = analyse(x, sr, note)
        m["file"] = path.name
        (a.out / f"{path.stem}.json").write_text(json.dumps(m, indent=1))
        draw(x, sr, path.stem, a.out / f"{path.stem}.png")
        clips.append((path.stem, make_clip(path, a.out, a.clip_seconds), m))
        p = m.get("pitch") or {}
        lines.append(f"| {path.stem} | {m['seconds']} | {fmt(m['integrated_lufs'])} | {m['true_peak_dbtp']} | "
                     f"{m['crest_db']} | {m['spectral_centroid_hz']} | {fmt(p.get('note'))} "
                     f"{'' if p.get('cents_off') is None else f'({p['cents_off']:+} c)'} | "
                     f"{fmt(m.get('attack_ms'))} / {fmt(m.get('decay_to_minus40_ms'))} | "
                     f"{m['clipped_samples']} | {len(m['possible_clicks_s'])} | {fmt(m.get('stereo_correlation'))} |")
        mark = {"ok": "ok", "watch": "WATCH", "problem": "PROBLEM"}
        checks.append(f"| {path.stem} | " + " | ".join(
            f"{mark[c['level']]}: {c['finding']}" for c in m["check"].values()) + " |")
        print(f"{path.name}: {m['seconds']} s, {fmt(m['integrated_lufs'])} LUFS, peak {m['true_peak_dbtp']} dBTP")
    report = [f"# Sound report · {a.title}", "",
              "Measured and looked at, not heard. A person's ratings, if any, come from listen.html.", "",
              "| clip | s | LUFS | dBTP | crest dB | centroid Hz | pitch | attack / decay to −40 dB, ms | clipped | clicks? | L/R corr |",
              "|---|---|---|---|---|---|---|---|---|---|---|", *lines, "",
              "## Audio check", "",
              "ok: nothing found. watch: look at the spectrogram and ask a listener. problem: a fault, unless the "
              "sound was made to do it (a bitcrusher, a vinyl crackle, a bell's inharmonic partials). "
              "'interest' measures movement and density, not taste.", "",
              "| clip | clipping | distortion | noise | crackle | quality | interest |",
              "|---|---|---|---|---|---|---|", *checks, "",
              "Method: integrated loudness per ITU-R BS.1770-4 (K-weighted, gated; first 60 s); true peak by 4x "
              "oversampling; pitch by autocorrelation on the loudest 200 ms; clicks are sudden jumps in the "
              "second difference, a lead to check on the spectrogram, not a verdict. Band energy, noise floor, "
              "DC and the rest are in each clip's JSON. Spectrograms: <clip>.png."]
    (a.out / "report.md").write_text("\n".join(report) + "\n")
    sheet(a.title, [(c, f, m) for c, f, m in clips], a.out / "listen.html")
    print(f"wrote {a.out}/report.md, listen.html and {len(clips)} spectrogram(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
