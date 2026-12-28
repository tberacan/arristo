#!/usr/bin/env python3
"""Arristo'nun açılış ve kapanış seslerini sıfırdan üretir. Hazır ses ya da örnek kullanılmaz.

    python3 araclar/ses/ses_uret.py [önizleme klasörü]

numpy ve ffmpeg (libvorbis) ister. Rastgelelik sabit tohumludur, her çalıştırmada aynı ses çıkar.
Fikir: üst üste beşliler (Si, Fa#, Do#, Sol#). Açılışta alttan yavaşça kabaran bir zemin,
üstüne seyrek üç cam tını. Kapanışta aynı tınıların ikisi aşağı iner ve zemine oturur.
"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HIZ = 48000
TEPE = 10 ** (-6.3 / 20)  # Vorbis tepeyi biraz oynatır, -6 dBFS'in altında kalsın
CIKTI = Path(__file__).resolve().parents[2] / "system_files/usr/share/sounds/arristo/stereo"

SI1, FA2, DO3, FA3, SOL3 = 61.74, 92.50, 138.59, 185.00, 207.65
FA4, DO5, SOL5 = 369.99, 554.37, 830.61


def zaman(sure):
    return np.arange(int(round(sure * HIZ))) / HIZ


def yumusak(x):
    """0'dan 1'e köşesiz geçiş."""
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def zemin(t, frekans, giris, cikis_basi, cikis, parlaklik, faz):
    """Alçak, sıcak ses: hafif akortsuz iki kanal, açıldıkça üst sesler belirir."""
    zarf = yumusak(t / giris) * (1 - yumusak((t - cikis_basi) / cikis))
    kanallar = []
    for yon in (-1, 1):
        y = np.zeros_like(t)
        for n in range(1, 6):
            for kayma in (-0.9, 0.7):
                # Genişlik üst seslerde: alçaklar iki kanalda aynı kalmazsa tek hoparlörde birbirini yok eder
                ayrim = yon * min(1, frekans * n / 700)
                f = frekans * n * 2 ** ((kayma + ayrim) * 2.0 / 1200)
                y += np.sin(2 * np.pi * f * t + faz * n + 0.5 * ayrim) * zarf ** (1 + (n - 1) * 0.5) \
                    * parlaklik ** (n - 1) / n ** 0.7
        kanallar.append(y)
    return np.array(kanallar)


def cam(t, basla, frekans, giris, sonme, yer):
    """Cam tını: tam katı olmayan üst sesler çabuk söner, ana ses kalır. Vuruş yok, yumuşak girer."""
    s = np.clip(t - basla, 0, None)
    y = np.zeros_like(t)
    for oran, guc, hiz in ((1, 1, 1), (2.003, 0.22, 1.7), (2.76, 0.11, 2.8), (4.07, 0.045, 4.2)):
        y += guc * np.sin(2 * np.pi * frekans * oran * s) * np.exp(-s * hiz / sonme)
    y *= yumusak(s / giris) * (t >= basla) * (1 + 0.06 * np.sin(2 * np.pi * 4.3 * s))
    aci = (yer + 1) * np.pi / 4
    return np.array([np.cos(aci) * y, np.sin(aci) * y])


def parilti(t, basla, sonme):
    """Cam tınıların üstünde, iki kanalda ayrı ayrı göz kırpan çok hafif ince sesler."""
    s = np.clip(t - basla, 0, None)
    y = np.zeros((2, t.size))
    for i, f in enumerate((1108.73, 1479.98, 1661.22, 2217.46)):
        for k in (0, 1):
            kirpma = 0.5 + 0.5 * np.sin(2 * np.pi * (1.3 + 0.37 * i) * s + 2.1 * i + 1.9 * k)
            y[k] += np.sin(2 * np.pi * f * (1 + 0.0006 * (k - 0.5)) * s) * kirpma ** 2 / (i + 1)
    return y * yumusak(s / 0.5) * np.exp(-s / sonme)


def suzgec(y, alt, ust):
    """Köşeleri yumuşak bant geçiren süzgeç."""
    f = np.fft.rfftfreq(y.shape[-1] * 2, 1 / HIZ)
    k = 1 / np.sqrt(1 + (f / ust) ** 6)
    if alt:
        k = k / np.sqrt(1 + (alt / np.maximum(f, 1e-3)) ** 4)
    return np.fft.irfft(np.fft.rfft(y, y.shape[-1] * 2) * k)[..., :y.shape[-1]]


def hava(t, zarf, rng):
    """Çok hafif nefes: süzülmüş gürültü."""
    return suzgec(rng.standard_normal((2, t.size)), 900, 3200) * zarf


def salon(y, sonme, karisim, rng):
    """Geniş oda: iki kanalda birbirinden farklı, sönen gürültüyle katlama."""
    t = zaman(sonme * 2)
    darbe = suzgec(rng.standard_normal((2, t.size)), 180, 4200) * np.exp(-t * 3.2 / sonme) * yumusak(t / 0.03)
    darbe /= np.sqrt((darbe ** 2).sum(axis=1, keepdims=True))
    n = y.shape[1] + t.size
    islak = np.fft.irfft(np.fft.rfft(y, n) * np.fft.rfft(darbe, n), n)[:, :y.shape[1]]
    return y + karisim * islak


def bitir(y, kapanma):
    """Ortak son iş: çok alçağı ve tizi kıs, uçları sıfıra indir, tepeyi ayarla."""
    y = suzgec(y, 38, 6500)
    n = int(kapanma * HIZ)
    y[:, :480] *= yumusak(np.arange(480) / 480)
    y[:, -n:] *= yumusak(1 - np.arange(n) / n) ** 1.5
    y[:, -960:] = 0
    return y * TEPE / np.abs(y).max()


def acilis():
    t, rng = zaman(3.7), np.random.default_rng(1071)
    y = 0.17 * zemin(t, SI1, 1.5, 1.9, 1.8, 0.80, 0.0)
    y += 0.20 * zemin(t, FA2, 1.6, 1.9, 1.8, 0.75, 1.1)
    y += 0.18 * zemin(t, DO3, 1.8, 2.0, 1.7, 0.65, 2.3)
    y += 0.12 * zemin(t, SOL3, 2.0, 2.1, 1.6, 0.55, 0.7)
    y += 0.42 * cam(t, 0.62, FA4, 0.09, 1.00, -0.35)
    y += 0.36 * cam(t, 1.13, SOL5, 0.07, 0.85, 0.45)
    y += 0.44 * cam(t, 1.52, DO5, 0.08, 1.15, 0.0)
    y += 0.075 * parilti(t, 0.9, 1.1)
    y += 0.045 * hava(t, yumusak(t / 1.7) * np.exp(-np.clip(t - 1.6, 0, None) * 2.2), rng)
    return bitir(salon(y, 1.5, 0.42, rng), 1.1)


def kapanis():
    t, rng = zaman(1.55), np.random.default_rng(1453)
    y = 0.15 * zemin(t, SI1, 0.45, 0.55, 0.95, 0.75, 0.0)
    y += 0.20 * zemin(t, FA2, 0.38, 0.45, 0.95, 0.65, 1.1)
    y += 0.13 * zemin(t, FA3, 0.28, 0.30, 0.90, 0.50, 2.3)
    y += 0.40 * cam(t, 0.03, DO5, 0.06, 0.55, 0.3)
    y += 0.46 * cam(t, 0.36, FA4, 0.08, 0.65, -0.2)
    y += 0.04 * parilti(t, 0.0, 0.5)
    y += 0.03 * hava(t, np.exp(-t * 3.5) * yumusak(t / 0.12), rng)
    return bitir(salon(y, 0.9, 0.34, rng), 0.75)


def yaz(ad, y, onizleme):
    with tempfile.TemporaryDirectory() as d:
        wav = (onizleme or Path(d)) / f"{ad}.wav"
        rng = np.random.default_rng(7)
        titreme = rng.random(y.shape) - rng.random(y.shape)  # 16 bite inerken cızırtı olmasın
        ornek = np.round(y * 32767 + titreme * (y != 0)).astype("<i2")
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(HIZ)
            w.writeframes(ornek.T.tobytes())
        ogg = CIKTI / f"{ad}.oga"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", "6",
                        "-map_metadata", "-1", "-metadata", "ARTIST=Arristo", "-metadata", "LICENSE=CC0-1.0",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", "-serial_offset", "1", ogg], check=True)
        if onizleme:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-b:a", "256k", onizleme / f"{ad}.mp3"], check=True)
    print(ogg)


if __name__ == "__main__":
    yer = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if yer:
        yer.mkdir(parents=True, exist_ok=True)
    CIKTI.mkdir(parents=True, exist_ok=True)
    yaz("acilis", acilis(), yer)
    yaz("kapanis", kapanis(), yer)
