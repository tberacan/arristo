#!/usr/bin/python3
"""Paketteki çeviri dosyasında eksik kalan Türkçe yazıları ekler (derleme sırasında).

Yazının çevirisi pakette zaten varsa ona dokunulmaz, bu liste kendiliğinden gereksizleşir.
    ceviri_ekle.py [kök klasör]
"""
import gettext
import struct
import sys
from pathlib import Path

KOK = Path(sys.argv[1] if len(sys.argv) > 1 else "/")
DUGME = "@action:button\x04"
EKLER = {
    # Giriş ve kilit ekranının sol altı
    "plasmashellprivateplugin": {
        DUGME + "Show On-Screen Keyboard": "Ekran klavyesini göster",
        DUGME + "Hide On-Screen Keyboard": "Ekran klavyesini gizle",
    },
}

# Çevirisi olan ama Arristo'da başka adla anılan yazılar
DEGISTIR = {
    "kio6": {"@item\x04Tags": "Renkler", "@item\x04Devices": "Diskler"},  # Dosyalar'ın sol çubuğu
}


def oku(yol):
    """.mo dosyasındaki ham (kaynak, çeviri) çiftleri. Çoğul biçimler bozulmasın diye ham okunur."""
    v = yol.read_bytes()
    uc = "<" if v[:4] == b"\xde\x12\x04\x95" else ">"
    _, adet, k, c = struct.unpack(uc + "4I", v[4:20])
    def dizge(yer):
        boy, bas = struct.unpack(uc + "2I", v[yer:yer + 8])
        return v[bas:bas + boy]
    return {dizge(k + 8 * i): dizge(c + 8 * i) for i in range(adet)}


def yaz(yol, sozluk):
    anahtarlar = sorted(sozluk)
    n = len(anahtarlar)
    yer, govde, tablo = 28 + 16 * n, b"", [[], []]
    for t, dizi in enumerate((anahtarlar, [sozluk[a] for a in anahtarlar])):
        for d in dizi:
            tablo[t] += [len(d), yer + len(govde)]
            govde += d + b"\0"
    yol.write_bytes(struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 0)
                    + struct.pack(f"<{4 * n}I", *tablo[0], *tablo[1]) + govde)


def main():
    for alan in dict.fromkeys((*EKLER, *DEGISTIR)):
        ekler, degisen = EKLER.get(alan, {}), DEGISTIR.get(alan, {})
        yol = KOK / f"usr/share/locale/tr/LC_MESSAGES/{alan}.mo"
        if not yol.is_file():
            print(f"UYARI: {yol} yok")
            continue
        eski = yol.read_bytes()
        try:
            sozluk = oku(yol)
            yeni = {k.encode(): c.encode() for k, c in ekler.items() if k.encode() not in sozluk}
            yeni |= {k.encode(): c.encode() for k, c in degisen.items()}
            if not yeni:
                print("Çeviri pakette var:", alan)
                continue
            yaz(yol, {**sozluk, **yeni})
            with yol.open("rb") as f:
                ilk = next(iter({**ekler, **degisen}))
                assert gettext.GNUTranslations(f).gettext(ilk) != ilk
            print("Türkçe eklendi:", alan, len(yeni))
        except (OSError, ValueError, struct.error, AssertionError) as h:
            yol.write_bytes(eski)
            print(f"UYARI: {alan} çevirisi eklenemedi: {h}")


if __name__ == "__main__":
    main()
