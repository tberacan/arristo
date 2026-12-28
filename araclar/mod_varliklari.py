#!/usr/bin/env python3
"""Mod görsellerini üretir: duvar kağıdı, renk şeması, simge teması, logo.

Hepsi Standart (mavi) görünümden türetilir. Arristo simge temasına yeni simge
eklenince tekrar çalıştırılır:

    python3 araclar/mod_varliklari.py simge          # yalnızca simgeler, ek paket istemez
    python3 araclar/mod_varliklari.py                # hepsi (duvar kağıdı için numpy, Pillow, rsvg-convert)
    python3 araclar/mod_varliklari.py simge --kontrol # dosya yazmaz, eksik/eski varsa 1 döner
"""
import argparse
import colorsys
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PAYLASIM = KOK / "system_files/usr/share"
TASARIM = Path(__file__).resolve().parent / "mod-kaynak"

MODLAR = {
    "eco": {
        "ad": "ArristoEco", "gorunen": "Arristo Eco", "ton": 138, "doygunluk": 1.05,
        "vurgu": (0x15, 0x80, 0x3F), "vurgu_koyu": (0x10, 0x65, 0x32), "isik": (0x6F, 0xE0, 0x9A),
        "simge": ["#0B4A24", "#15803F", "#22A757", "#7BE6A3", "#CDF7DC"],
        "zemin": ["#11703A", "#0B3A22", "#060D09", "#030503"], "cizgi": ("#35D07F", "#9AF0BF"), "cizgi_guc": 1.0,
    },
    "sneak": {
        "ad": "ArristoSneak", "gorunen": "Arristo Sneak", "ton": 210, "doygunluk": 0.25,
        "vurgu": (0x55, 0x61, 0x6D), "vurgu_koyu": (0x44, 0x4E, 0x58), "isik": (0xC3, 0xCC, 0xD5),
        "simge": ["#2B2F34", "#4B525A", "#6E7780", "#AEB6BE", "#E2E6EA"],
        "zemin": ["#2A2E33", "#16181B", "#08090A", "#030304"], "cizgi": ("#8A939C", "#D5DBE1"), "cizgi_guc": 0.7,
    },
    "oyun": {
        "ad": "ArristoOyun", "gorunen": "Arristo Oyun", "ton": 1, "doygunluk": 1.2,
        "vurgu": (0xC7, 0x30, 0x2B), "vurgu_koyu": (0x9C, 0x24, 0x20), "isik": (0xFF, 0x8A, 0x7A),
        "simge": ["#6E1210", "#B42420", "#E4413A", "#FF9385", "#FFD9D3"],
        "zemin": ["#9A2320", "#4A1212", "#0F0707", "#060303"], "cizgi": ("#FF5A4A", "#FFB3A6"), "cizgi_guc": 1.0,
    },
}


def coz(renk):
    renk = renk.lstrip("#")
    if len(renk) == 3:
        renk = "".join(c * 2 for c in renk)
    return tuple(int(renk[i:i + 2], 16) for i in (0, 2, 4))


def parlaklik(rgb):
    k = [(c / 255) / 12.92 if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]


def karsitlik(a, b):
    a, b = sorted((parlaklik(a), parlaklik(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


# --- Simgeler ---------------------------------------------------------------

def simge_rengi(rgb, mod):
    """Simgedeki tek bir rengi moda çevirir."""
    h, l, _ = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    canli = (max(rgb) - min(rgb)) / 255
    if mod == "sneak":
        g = round(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])
        if canli > 0.14:
            g = round(g * 0.9)  # renkliler griye dönünce çelik parçalardan koyu kalsın
        return (g, min(255, g + 2), min(255, g + 4)) if g < 250 else rgb
    if canli <= 0.14:
        return rgb  # çelik ve siyah parçalar her modda aynı
    derece = h * 360
    if 185 <= derece <= 260:
        r = [coz(x) for x in MODLAR[mod]["simge"]]
        # Mavinin açıklığını (0.2-0.9) modun beş renklik rampasına yerleştir
        k = max(0.0, min(1.0, (l - 0.2) / 0.68)) * (len(r) - 1)
        i = min(int(k), len(r) - 2)
        return tuple(round(a + (b - a) * (k - i)) for a, b in zip(r[i], r[i + 1]))
    if mod == "oyun" and 90 <= derece <= 170:
        # Kırmızının yanında yeşil göz yorar, sıcak turuncuya al
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(28 / 360, l, 0.85))
    return rgb


def simge_boya(svg, mod):
    return re.sub(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?=[\"';\s)])",
                  lambda m: "#%02X%02X%02X" % simge_rengi(coz(m.group()), mod), svg)


def simge_index(metin, m):
    metin = re.sub(r"^Name=.*$", f"Name={m['ad']}", metin, flags=re.M)
    metin = re.sub(r"^Comment=.*$", f"Comment={m['gorunen']} simgeleri", metin, flags=re.M)
    return re.sub(r"^Inherits=(.*)$", r"Inherits=Arristo,\1", metin, flags=re.M)


def simge_yaz(mod, hedef):
    kaynak = PAYLASIM / "icons/Arristo"
    for yol in sorted(kaynak.rglob("*")):
        cikti = hedef / yol.relative_to(kaynak)
        cikti.parent.mkdir(parents=True, exist_ok=True)
        if yol.is_symlink():
            cikti.symlink_to(os.readlink(yol))
        elif yol.suffix == ".svg":
            cikti.write_text(simge_boya(yol.read_text(encoding="utf-8"), mod), encoding="utf-8")
        elif yol.name == "index.theme":
            cikti.write_text(simge_index(yol.read_text(encoding="utf-8"), MODLAR[mod]), encoding="utf-8")
        elif yol.is_file() and yol.name != "icon-theme.cache":
            print(f"atlandı (SVG değil, Arristo temasından gelir): {yol.relative_to(kaynak)}")


def icerik(kok):
    return {str(y.relative_to(kok)): (os.readlink(y) if y.is_symlink() else y.read_bytes())
            for y in kok.rglob("*") if y.is_symlink() or y.is_file()}


def simgeler(kontrol=False):
    eski = []
    for mod, m in MODLAR.items():
        hedef = PAYLASIM / "icons" / m["ad"]
        with tempfile.TemporaryDirectory() as gecici:
            yeni = Path(gecici) / "tema"
            yeni.mkdir()
            simge_yaz(mod, yeni)
            if hedef.is_dir() and icerik(hedef) == icerik(yeni):
                continue
            eski.append(m["ad"])
            if not kontrol:
                shutil.rmtree(hedef, ignore_errors=True)
                shutil.copytree(yeni, hedef, symlinks=True)
    return eski


# --- Renk şeması ------------------------------------------------------------

def zemin_boya(rgb, m):
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    return tuple(round(c * 255) for c in colorsys.hls_to_rgb(m["ton"] / 360, l, min(1, s * m["doygunluk"])))


def okunur_yap(renk, zeminler, sinir=4.6):
    """Rengi, bütün zeminlerde okunana kadar beyaza yaklaştırır."""
    for adim in range(101):
        aday = tuple(round(c + (255 - c) * adim / 100) for c in renk)
        if all(karsitlik(aday, z) >= sinir for z in zeminler):
            return aday
    raise SystemExit(f"okunur renk bulunamadı: {renk} / {zeminler}")


def sema(metin, m):
    bolumler, ad = [], None
    for satir in metin.splitlines():
        if satir.startswith("["):
            ad = satir
            bolumler.append((ad, []))
        elif "=" in satir:
            bolumler[-1][1].append(satir.split("=", 1))
    vurgular = {"26,119,217": m["vurgu"], "20,92,170": m["vurgu_koyu"], "91,190,255": m["isik"]}
    cikti = []
    for ad, satirlar in bolumler:
        yeni = {}
        for k, v in satirlar:
            if re.fullmatch(r"\d+,\d+,\d+", v) and not ad.startswith("[ColorEffects"):
                rgb = tuple(map(int, v.split(",")))
                if v in vurgular:
                    rgb = vurgular[v]
                elif "ackground" in k or k == "inactiveBackground":
                    rgb = zemin_boya(rgb, m)
                elif v == "214,230,247":
                    rgb = tuple(round(c + (255 - c) * 0.85) for c in m["vurgu"])
                yeni[k] = rgb
            else:
                yeni[k] = v
        if ad.startswith("[Colors:"):
            zeminler = [yeni["BackgroundNormal"], yeni["BackgroundAlternate"]]
            for k in yeni:
                if k.startswith("Foreground"):
                    yeni[k] = okunur_yap(yeni[k], zeminler)
        if ad == "[General]":
            yeni["ColorScheme"], yeni["Name"] = m["ad"], m["gorunen"]
        cikti.append(ad)
        cikti += [f"{k}={','.join(map(str, v)) if isinstance(v, tuple) else v}" for k, v in yeni.items()]
        cikti.append("")
    return "\n".join(cikti)


def semalar():
    kaynak = (PAYLASIM / "color-schemes/Arristo.colors").read_text(encoding="utf-8")
    for m in MODLAR.values():
        (PAYLASIM / "color-schemes" / f"{m['ad']}.colors").write_text(sema(kaynak, m), encoding="utf-8")


# --- Duvar kağıdı ve logo ---------------------------------------------------

def duvarlar():
    import io

    import numpy as np
    from PIL import Image

    en, boy = 3840, 2160
    svg = (TASARIM / "duvar.svg").read_text(encoding="utf-8")
    # Geçişi biz hesaplıyoruz (bantlaşmasın diye), SVG'den yalnızca çizgileri alıyoruz
    svg = re.sub(r"<rect[^>]*/>", "", svg)
    svg = svg.replace('width="1440" height="900">', f'width="{en}" height="{boy}" preserveAspectRatio="xMidYMid slice">', 1)
    olcek = en / 1440
    x = (np.arange(en, dtype=np.float32) + 0.5) / olcek / 1440
    y = ((np.arange(boy, dtype=np.float32) + 0.5) / olcek + (900 - boy / olcek) / 2) / 900
    uzaklik = np.sqrt((x[None, :] - 0.5) ** 2 + (y[:, None] - 1.05) ** 2) / 0.75
    rastgele = np.random.default_rng(1925)
    # Her renk kanalına ayrı, çok hafif kumlanma: koyu geçişte bant görünmesini önler
    gurultu = [(rastgele.random((boy, en), np.float32) - rastgele.random((boy, en), np.float32)) * 1.4 for _ in range(3)]
    for m in MODLAR.values():
        renkli = svg.replace("#2AA3FF", m["cizgi"][0]).replace("#7CD0FF", m["cizgi"][1])
        png = subprocess.run(["rsvg-convert", "-f", "png"], input=renkli.encode(), stdout=subprocess.PIPE, check=True).stdout
        cizgi = Image.open(io.BytesIO(png)).convert("RGBA")
        assert cizgi.size == (en, boy), cizgi.size
        cizgi = np.asarray(cizgi)
        alfa = cizgi[..., 3].astype(np.float32) / 255 * m["cizgi_guc"]
        duraklar = [coz(z) for z in m["zemin"]]
        resim = np.empty((boy, en, 3), np.uint8)
        for k in range(3):
            kanal = np.interp(uzaklik, [0, 0.35, 0.75, 1], [d[k] for d in duraklar]).astype(np.float32)
            kanal = kanal * (1 - alfa) + cizgi[..., k] * alfa + gurultu[k]
            resim[..., k] = np.clip(np.rint(kanal), 0, 255)
        hedef = PAYLASIM / "wallpapers" / m["ad"]
        (hedef / "contents/images").mkdir(parents=True, exist_ok=True)
        resim = Image.fromarray(resim)
        resim.save(hedef / "contents/images/3840x2160.jpg", quality=97, subsampling=0)
        resim.resize((480, 270), Image.LANCZOS).save(hedef / "contents/screenshot.jpg", quality=90)
        (hedef / "metadata.json").write_text(
            '{ "KPlugin": { "Id": "%s", "Name": "%s", "License": "CC-BY-SA-4.0", "Authors": [ { "Name": "Arristo" } ] } }\n'
            % (m["ad"], m["gorunen"]), encoding="utf-8")


def logolar():
    from PIL import Image

    for mod in MODLAR:
        kaynak = Image.open(TASARIM / f"arristo-{mod}.png").convert("RGBA")
        for boy in (128, 512):
            hedef = PAYLASIM / f"icons/hicolor/{boy}x{boy}/apps/arristo-{mod}.png"
            (kaynak if kaynak.size == (boy, boy) else kaynak.resize((boy, boy), Image.LANCZOS)).save(hedef, optimize=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("ne", nargs="*", metavar="simge|renk|duvar|logo", help="boşsa hepsi")
    a.add_argument("--kontrol", action="store_true", help="simge temalarının güncel olduğunu denetle")
    s = a.parse_args()
    isler = {"simge": simgeler, "renk": semalar, "duvar": duvarlar, "logo": logolar}
    if bilinmeyen := set(s.ne) - set(isler):
        a.error(f"bilinmeyen: {', '.join(bilinmeyen)}")
    if s.kontrol:
        eski = simgeler(kontrol=True)
        if eski:
            print("Güncel değil:", ", ".join(eski), "- çalıştır: python3 araclar/mod_varliklari.py simge")
        return bool(eski)
    for ne in s.ne or isler:
        isler[ne]()
        print("tamam:", ne)
    return 0


if __name__ == "__main__":
    sys.exit(main())
