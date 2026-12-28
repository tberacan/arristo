#!/usr/bin/python3
"""Açılış ekranı, açılış menüsü ve kurulum ekranı resimlerini çizer (Pillow gerekir).

Sonuçlar repoya konur, sistem derlenirken çalışmaz. Logo ya da renk değişince elle çalıştırılır:
    python3 araclar/acilis_varliklari.py
Hepsi, oturum açılırken görünen ekranla (org.arristo.desktop splash) aynı görünür:
siyah zemin, ortada logo, altında ince mavi çubuk.
"""
from pathlib import Path

from PIL import Image, ImageDraw

KOK = Path(__file__).resolve().parent.parent
LOGO = KOK / "system_files/usr/share/plasma/look-and-feel/org.arristo.desktop/contents/splash/images/arristo.png"
PLYMOUTH = KOK / "system_files/usr/share/plymouth/themes/arristo"
GRUB = KOK / "system_files/usr/share/arristo/grub"
ISO = KOK / "disk_config/marka"

OLUK, MAVI, CELIK, KOYU = "#1C252E", "#1A77D9", "#8FA3B5", "#0D1319"
KARE = 48  # 30 kare/sn, bir tur 1,6 saniye
B = 8      # kenarlar yumuşak olsun diye büyük çizilip küçültülür


def tuval(en, boy, zemin=(0, 0, 0, 0)):
    resim = Image.new("RGBA", (en * B, boy * B), zemin)
    return resim, ImageDraw.Draw(resim)


def kaydet(resim, yol, en, boy):
    yol.parent.mkdir(parents=True, exist_ok=True)
    resim.resize((en, boy), Image.LANCZOS).save(yol)


def hap(c, x0, y0, x1, y1, renk):
    c.rounded_rectangle((x0 * B, y0 * B, x1 * B - 1, y1 * B - 1), radius=(y1 - y0) * B / 2, fill=renk)


def logo(boy):
    return Image.open(LOGO).convert("RGBA").resize((boy, boy), Image.LANCZOS)


def cubuk_kareleri(en=180, boy=4, parca=60):
    """Oluğun içinde soldan sağa kayan mavi parça. Uçlarda kırpılır, dönüşü belli olmaz."""
    maske, m = tuval(en, boy)
    hap(m, 0, 0, en, boy, "white")
    for i in range(KARE):
        t = i / KARE
        t = t * t * (3 - 2 * t)  # başta ve sonda yavaş
        x = -parca + t * (en + parca)
        resim, c = tuval(en, boy)
        hap(c, 0, 0, en, boy, OLUK)
        ust, u = tuval(en, boy)
        hap(u, x, 0, x + parca, boy, MAVI)
        resim.alpha_composite(ust)
        resim.putalpha(maske.getchannel("A"))
        kaydet(resim, PLYMOUTH / f"throbber-{i + 1:04d}.png", en, boy)


def parola_parcalari():
    r, c = tuval(300, 38)
    c.rounded_rectangle((0, 0, 300 * B - 1, 38 * B - 1), radius=10 * B, fill=KOYU, outline="#2E3C49", width=B)
    kaydet(r, PLYMOUTH / "entry.png", 300, 38)

    r, c = tuval(8, 8)
    c.ellipse((0, 0, 8 * B - 1, 8 * B - 1), fill="#E6EDF3")
    kaydet(r, PLYMOUTH / "bullet.png", 8, 8)

    r, c = tuval(38, 38)  # kilit
    c.arc((12 * B, 7 * B, 26 * B, 23 * B), 180, 360, fill=CELIK, width=int(2.5 * B))
    for x in (12, 23.5):
        c.rectangle((x * B, 15 * B, (x + 2.5) * B - 1, 19 * B), fill=CELIK)
    c.rounded_rectangle((9 * B, 18 * B, 29 * B, 32 * B), radius=3 * B, fill=CELIK)
    kaydet(r, PLYMOUTH / "lock.png", 38, 38)

    r, c = tuval(24, 24)  # büyük harf kilidi
    c.polygon([(12 * B, 2 * B), (21 * B, 12 * B), (16 * B, 12 * B), (16 * B, 17 * B),
               (8 * B, 17 * B), (8 * B, 12 * B), (3 * B, 12 * B)], fill=CELIK)
    c.rounded_rectangle((8 * B, 19 * B, 16 * B, 22 * B), radius=B, fill=CELIK)
    kaydet(r, PLYMOUTH / "capslock.png", 24, 24)

    r, c = tuval(30, 24)  # klavye
    c.rounded_rectangle((B, 4 * B, 29 * B, 20 * B), radius=3 * B, outline=CELIK, width=2 * B)
    for y in (8, 11.5):
        for x in range(5, 24, 4):
            c.rectangle((x * B, y * B, (x + 2) * B, (y + 2) * B), fill=CELIK)
    c.rectangle((9 * B, 15 * B, 21 * B, 17 * B), fill=CELIK)
    kaydet(r, PLYMOUTH / "keyboard.png", 30, 24)


def grub_parcalari():
    GRUB.mkdir(parents=True, exist_ok=True)
    logo(140).save(GRUB / "logo.png")
    # Seçili satır: grub üç parçayı yan yana dizer, ortadakini uzatır
    r, c = tuval(40, 40)
    c.rounded_rectangle((0, 0, 40 * B - 1, 40 * B - 1), radius=10 * B, fill="#123A66")
    r = r.resize((40, 40), Image.LANCZOS)
    r.crop((0, 0, 12, 40)).save(GRUB / "secili_w.png")
    r.crop((12, 0, 28, 40)).save(GRUB / "secili_c.png")
    r.crop((28, 0, 40, 40)).save(GRUB / "secili_e.png")


def iso_parcalari():
    """Kurulum penceresinin sol şeridi. ISO ayarına gömüldüğü için küçük tutulur."""
    ISO.mkdir(parents=True, exist_ok=True)
    r = Image.new("RGBA", (150, 180), (0, 0, 0, 0))
    r.alpha_composite(logo(120), (15, 40))
    r.quantize(128, method=Image.Quantize.FASTOCTREE).save(ISO / "sidebar-logo.png", optimize=True)


if __name__ == "__main__":
    PLYMOUTH.mkdir(parents=True, exist_ok=True)
    for eski in PLYMOUTH.glob("*.png"):
        eski.unlink()
    logo(180).save(PLYMOUTH / "watermark.png")
    cubuk_kareleri()
    parola_parcalari()
    grub_parcalari()
    iso_parcalari()
