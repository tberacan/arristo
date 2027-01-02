#!/usr/bin/env python3
"""Arristo simgelerini çizer: klasörler, dosyalar, programlar, Ayarlar.

Görünüşü Bera 2 Ocak 2027'de seçti: yumuşak pastel, parlama ve saydam cam yok. Her simgenin kendi rengi ve
kendi şekli vardır: aynı renk ya da aynı kare içinde duran simgeler ayırt edilmiyordu.
Renk ya da biçim değişince çalıştırılır, ardından mod renkleri türetilir:

    python3 araclar/simge_uret.py && python3 araclar/mod_varliklari.py simge

Yalnız geçiş, düz renk ve çizgi kullanılır: Qt'nin SVG çizicisi bulanıklık ve kırpma desteklemez.
"""
from pathlib import Path

SIMGE = Path(__file__).resolve().parent.parent / "system_files/usr/share/icons"
ARRISTO, HICOLOR = SIMGE / "Arristo", SIMGE / "hicolor/scalable/apps"

# (açık, orta, koyu)
RENK = {"mavi": ("#5FB2F4", "#2C7FD6", "#1B5FB0"), "kirmizi": ("#F28B82", "#D6483D", "#A9322A"), "turuncu": ("#F5B266", "#DE842B", "#AF621A"),
        "sari": ("#F5D878", "#DFB02F", "#AF871C"), "yesil": ("#84D6A0", "#3BA566", "#27804B"), "mor": ("#BE9DF3", "#8A5AD8", "#6A40AE"),
        "gri": ("#AEB8C2", "#77838F", "#58636E"), "celik": ("#F4F7FA", "#B9C5D1", "#8D99A6"), "turkuaz": ("#7DD3D0", "#2FA3A3", "#1F7777"),
        "lacivert": ("#93A8F3", "#4F69D3", "#3A50A8"), "pembe": ("#F5A3C7", "#DB5B93", "#A93F6E"), "koyu": ("#7C8997", "#4E5A67", "#3A444F")}
A, O, K = RENK["mavi"]
KOYU, CIZGI = "#5C6875", "#C3D0DD"

# 24'lük kutuda çizgi işaretler
ISARET = {
    "ev": "M4 11l8-7 8 7v9h-5.5v-5h-5v5H4z", "indir": "M12 4v11M7 10.5l5 5 5-5M5 20h14", "belge": "M6 3.5h8l4 4v13H6zM9 12h6M9 16h6",
    "resim": "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4",
    "muzik": "M9 18V6l10-2v12M6.5 20.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM16.5 18.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
    "video": "M4 6h16v12H4zM10.5 9.5v5l4-2.5z", "masaustu": "M3.5 5h17v11.5h-17zM9 20h6M12 16.5V20",
    "oyun": "M8 8h8a5 5 0 0 1 5 5.2c0 2.8-1 4.8-2.6 4.8-1.7 0-2.1-2.5-3.9-2.5h-5C7.7 15.5 7.3 18 5.6 18 4 18 3 16 3 13.2A5 5 0 0 1 8 8ZM8 10.5v3M6.5 12h3M15.5 12h.01",
    "metin": "M6 7h12M6 12h12M6 17h7", "pdf": "M7 4h10v16l-5-4-5 4z", "arsiv": "M12 4v3M12 9v2M10 13.5h4v5h-4z",
    "exe": "M5 5h6v6H5zM13 5h6v6h-6zM5 13h6v6H5zM13 13h6v6h-6z", "tablo": "M5 5h14v14H5zM5 10h14M5 14.5h14M10.5 5v14",
    "sunum": "M4 5h16v11H4zM12 16v4M8.5 20h7M8 12.5l3-3 2 2 3-3", "kod": "M9 8l-4 4 4 4M15 8l4 4-4 4", "disk": "M4 14h16v5H4zM4 14l2.5-9h11L20 14M16.5 16.5h.01",
    "paylas": "M12 12a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM5.5 19a6.5 6.5 0 0 1 13 0", "sablon": "M5 4h14v5H5zM5 12h6v8H5zM14 12h5v8h-5z",
    "ag": "M4 9.5a12 12 0 0 1 16 0M7 13a7.5 7.5 0 0 1 10 0M10 16.4a3.2 3.2 0 0 1 4 0M12 19.5h.01",
    "bluetooth": "M7 8l10 8-5 4V4l5 4-10 8", "ses": "M4 9.5h3.5L12 5.5v13l-4.5-4H4zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11",
    "kulaklik": "M4 15v-2a8 8 0 0 1 16 0v2M4 14.500h3v5H5.500A1.500 1.500 0 0 1 4 18zM20 14.500h-3v5h1.500A1.500 1.500 0 0 0 20 18z",
    "ay": "M19.500 14.500A8 8 0 0 1 9.500 4.500a8 8 0 1 0 10 10Z", "renk": "M12 3.500c3.500 4 6 7 6 10.200a6 6 0 0 1-12 0c0-3.200 2.500-6.200 6-10.200Z",
    "yazi": "M5 19l7-15 7 15M7.700 13.500h8.600", "zil": "M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 1.500h-15zM10.500 21h3",
    "klavye": "M3 6.500h18v11H3zM6.500 10h.01M10 10h.01M14 10h.01M17.500 10h.01M8 14h8", "dunya": "M12 20.500a8.500 8.500 0 1 0 0-17 8.500 8.500 0 0 0 0 17ZM3.500 12h17M12 3.500c5 5 5 12 0 17-5-5-5-12 0-17Z",
    "kisayol": "M7 4.5h10A2.5 2.5 0 0 1 19.5 7v10a2.5 2.5 0 0 1-2.5 2.5H7A2.5 2.5 0 0 1 4.5 17V7A2.5 2.5 0 0 1 7 4.5ZM9.5 8v8M14.5 8l-4.800 4.300M11.200 11.200l3.600 4.800",
    "fare": "M12 3.500a5.500 5.500 0 0 1 5.500 5.500v6a5.500 5.500 0 0 1-11 0V9A5.500 5.500 0 0 1 12 3.500ZM12 7.500v3", "dokunmatik": "M4 5h16v14H4zM4 14.500h16M12 14.500V19",
    "guc": "M12 3.500v8M7 6.500a8 8 0 1 0 10 0", "pil": "M3.500 8h15v8h-15zM21 10.500v3M7 11v2M10.500 11v2", "yildiz": "M12 3.500l2.600 5.300 5.900.9-4.200 4.100 1 5.800-5.300-2.700-5.300 2.700 1-5.800L3.500 9.700l5.900-.9Z",
    "kisi": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4.500 20.500a7.500 7.500 0 0 1 15 0", "kilit": "M6 11h12v9.500H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3M12 14.500v2.500",
    "yazici": "M7 9V4h10v5M4 9h16v8h-3M7 17H4V9M7 14h10v6.500H7z", "anahtar": "M14.700 6.300a4 4 0 0 0-5.400 5.200l-5.800 5.800a2 2 0 0 0 2.800 2.800l5.800-5.800a4 4 0 0 0 5.200-5.400l-2.600 2.600-2.400-.6-.6-2.400z",
    "yenile": "M19.500 12a7.500 7.500 0 1 1-2.300-5.400M19.500 4v4h-4", "parlak": "M12 3l2.200 6.800L21 12l-6.800 2.200L12 21l-2.200-6.800L3 12l6.800-2.200z",
    "kutu": "M12 3.500v10M7.500 9.500l4.500 4.500 4.500-4.500M4 15v4a1.500 1.500 0 0 0 1.500 1.500h13A1.500 1.500 0 0 0 20 19v-4", "canta": "M5.500 8h13l1 12h-15zM9 10.500V7a3 3 0 0 1 6 0v3.500",
    "bilgi": "M12 20.500a8.500 8.500 0 1 0 0-17 8.500 8.500 0 0 0 0 17ZM12 11v5.500M12 7.700h.01",
}


def kar(a, b, oran):
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - oran) + int(b[i:i + 2], 16) * oran):02X}" for i in (1, 3, 5))


def dik(kimlik, ust, alt):
    return (f'<linearGradient id="{kimlik}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ust}"/>'
            f'<stop offset="1" stop-color="{alt}"/></linearGradient>')


def svg(tanim, govde):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128"><defs>{tanim}</defs>{govde}</svg>\n'


def isaret(ad, x, y, boy, renk="#FFFFFF", kalin=2.2):
    return (f'<path transform="translate({x} {y}) scale({boy / 24:.4f})" d="{ISARET[ad]}" fill="none" stroke="{renk}" '
            f'stroke-width="{kalin}" stroke-linecap="round" stroke-linejoin="round"/>')


def cizgi(d, renk="#FFFFFF", kalin=6, **_):
    return f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="{kalin}" stroke-linecap="round" stroke-linejoin="round"/>'


def beyaz_ort():
    """Kapağın üstündeki hafif beyazlık: pastel görünüşü bu verir"""
    return dik("F", "#FFFFFF", "#D5E3F1")


def boyali(d, zemin="B", ort=.34):
    return f'<path d="{d}" fill="url(#{zemin})"/><path d="{d}" fill="url(#F)" fill-opacity="{ort}"/>'


# --- Klasörler ---------------------------------------------------------------------

ARKA = ("M12 34a10 10 0 0 1 10-10h24c3 0 5.5 1.1 7.5 3.2l4.3 4.6c1.4 1.5 3.3 2.2 5.3 2.2H106a10 10 0 0 1 10 10v50"
        "a10 10 0 0 1-10 10H22a10 10 0 0 1-10-10Z")
ON = "M12 60a10 10 0 0 1 10-10h84a10 10 0 0 1 10 10V94a10 10 0 0 1-10 10H22a10 10 0 0 1-10-10Z"


def kagit(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF"/>'


def satir(x, y, genislikler, renk=CIZGI):
    return "".join(f'<rect x="{x}" y="{y + i * 6}" width="{w}" height="2.6" rx="1.3" fill="{renk}"/>' for i, w in enumerate(genislikler))


def icindeki(ic):
    """Klasörün üstünden görünen eşya. Kapağın arkasında kalan kısmı görünmez."""
    if ic == "belge":
        return '<rect x="26" y="29" width="76" height="40" rx="6" fill="#E9E2CC"/>' + kagit(21, 34, 86, 40) + satir(30, 39.5, (26, 58))
    if ic == "resim":
        return (kagit(21, 31, 86, 40) + '<rect x="25" y="35" width="78" height="30" rx="3" fill="#BFE3F5"/><circle cx="88" cy="42" r="3.6" fill="#FFF0B8"/>'
                '<path d="M25 56l20-16 14 11 10-7 34 16H25Z" fill="#9CCFC0"/>')
    if ic == "muzik":
        return f'<circle cx="64" cy="52" r="32" fill="{KOYU}"/>' + "".join(
            f'<circle cx="64" cy="52" r="{r}" fill="none" stroke="#FFFFFF" stroke-opacity=".28" stroke-width="1.5"/>' for r in (26, 20, 14))
    if ic == "video":
        return f'<rect x="21" y="30" width="86" height="40" rx="5" fill="{KOYU}"/>' + "".join(
            f'<rect x="{27 + i * 13}" y="35" width="8" height="7" rx="1.5" fill="#FFFFFF" fill-opacity=".9"/>' for i in range(6))
    if ic == "indir":
        return kagit(21, 36, 86, 40) + '<path d="M54 18h20v14h13L64 54 41 32h13Z" fill="#3BA566" stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round"/>'
    if ic == "masaustu":
        return (f'<rect x="21" y="29" width="86" height="40" rx="6" fill="{KOYU}"/><rect x="25" y="33" width="78" height="32" rx="3" fill="#A9D4F6"/>'
                + cizgi("M25 48Q46 37 66 43T103 37", kalin=1.8))
    if ic == "oyun":
        return ('<path d="M38 27h52c12 0 20 16 20 34H18c0-18 8-34 20-34Z" fill="#FFFFFF"/>' + cizgi("M42 32v12M36 38h12", "#8D99A6", 4)
                + '<circle cx="88" cy="33" r="3.2" fill="#84D6A0"/><circle cx="95" cy="40" r="3.2" fill="#F28B82"/>'
                  '<circle cx="81" cy="40" r="3.2" fill="#5FB2F4"/>')
    return kagit(22, 36, 84, 40)


def klasor(ic=None, renk="mavi", kucuk=False):
    a, o, _ = RENK[renk]
    g = f'<path d="{ARKA}" fill="url(#B)"/>' + (kagit(22, 36, 84, 40) if kucuk else icindeki(ic))
    g += boyali(ON) + (f'<path d="M14 60.5a8.5 8.5 0 0 1 8.5-8.5h83a8.5 8.5 0 0 1 8.5 8.5" fill="none" stroke="#FFFFFF" '
                       f'stroke-opacity=".8" stroke-width="{3 if kucuk else 1.5}"/>')
    if ic:
        g += isaret(ic, 43, 56, 42, kalin=2.8) if kucuk else isaret(ic, 44, 57, 40)
    return svg(dik("B", a, o) + beyaz_ort(), g)


# dosya adı: (işaret, renk)
KLASORLER = {
    "folder": (None, "mavi"), "folder-open": (None, "mavi"), "inode-directory": (None, "mavi"), "user-home": ("ev", "mavi"),
    "user-desktop": ("masaustu", "lacivert"), "folder-documents": ("belge", "sari"), "folder-download": ("indir", "yesil"),
    "folder-downloads": ("indir", "yesil"), "folder-pictures": ("resim", "turkuaz"), "folder-images": ("resim", "turkuaz"),
    "folder-music": ("muzik", "pembe"), "folder-sound": ("muzik", "pembe"), "folder-videos": ("video", "mor"), "folder-video": ("video", "mor"),
    "folder-games": ("oyun", "kirmizi"), "folder-publicshare": ("paylas", "turuncu"), "folder-public": ("paylas", "turuncu"),
    "folder-templates": ("sablon", "gri"), "folder-html": ("dunya", "turkuaz"), "folder-script": ("kod", "gri"), "folder-development": ("kod", "gri"),
}
KLASOR_RENK = {"folder-blue": "mavi", "folder-red": "kirmizi", "folder-orange": "turuncu", "folder-yellow": "sari",
               "folder-green": "yesil", "folder-violet": "mor", "folder-grey": "gri"}


# --- Dosyalar ----------------------------------------------------------------------

KUTU = "M24 20a10 10 0 0 1 10-10h42l28 28v70a10 10 0 0 1-10 10H34a10 10 0 0 1-10-10Z"


def yaprak(renk, ic):
    """Yazılı belgeler kağıttır. Köşesi türün rengindedir, ortasında kendi içeriği vardır."""
    a, o, _ = RENK[renk]
    return svg(dik("K", "#FFFFFF", "#E6EEF6") + dik("B", a, o), f'<path d="{KUTU}" fill="url(#K)"/><path d="M76 10l28 28H84a8 8 0 0 1-8-8Z" fill="url(#B)"/>' + ic)


def metin_dosyasi():
    return yaprak("gri", cizgi("M40 52h48M40 68h48M40 84h48M40 100h26", "#AEB8C2", 6))


def belge_dosyasi():
    return yaprak("mavi", '<rect x="38" y="48" width="22" height="22" rx="4" fill="#5FB2F4"/>' + cizgi("M70 52h20M70 66h20M40 84h50M40 100h36", "#9CC8EE", 6))


def pdf_dosyasi():
    a, o, _ = RENK["kirmizi"]
    return yaprak("kirmizi", f'<path d="M42 46h44v60L64 90 42 106Z" fill="{kar(a, o, .3)}" stroke="{kar(a, o, .3)}" stroke-width="5" stroke-linejoin="round"/>')


def tablo_dosyasi():
    return yaprak("yesil", '<rect x="36" y="48" width="56" height="56" rx="6" fill="#CDEFD9"/><path d="M36 54a6 6 0 0 1 6-6h44a6 6 0 0 1 6 6v10H36Z" fill="#62BF87"/>'
                  + cizgi("M36 78h56M36 91h56M55 64v40M73 64v40", kalin=3))


def sunum_dosyasi():
    return yaprak("turuncu", "".join(f'<rect x="{38 + i * 18}" y="{104 - h}" width="13" height="{h}" rx="3" fill="{r}"/>' for i, (h, r) in enumerate(
        ((24, "#F5D878"), (40, "#F5B266"), (54, "#E8954A")))))


def kod_dosyasi():
    return yaprak("mor", cizgi("M52 62L38 76l14 14M76 62l14 14-14 14", "#8A5AD8", 7) + cizgi("M68 58l-8 36", "#BE9DF3", 6))


def resim_dosyasi():
    return svg(dik("B", "#FFFFFF", "#DDE6EF"), '<rect x="12" y="26" width="104" height="80" rx="10" fill="url(#B)"/><rect x="20" y="34" width="88" height="64" rx="5" fill="#BFE9E6"/>'
               '<circle cx="88" cy="50" r="8" fill="#FFF0B8"/><path d="M20 86l26-26 20 18 14-12 28 22v5a5 5 0 0 1-5 5H25a5 5 0 0 1-5-5Z" fill="#4DB3B0"/>')


def ses_dosyasi():
    a, o, _ = RENK["pembe"]
    return svg(dik("B", a, o) + beyaz_ort(), f'<circle cx="64" cy="64" r="50" fill="{KOYU}"/>' + "".join(
        f'<circle cx="64" cy="64" r="{r}" fill="none" stroke="#FFFFFF" stroke-opacity=".25" stroke-width="2"/>' for r in (42, 34))
        + boyali("M64 38a26 26 0 1 1 0 52 26 26 0 0 1 0-52Z") + isaret("muzik", 46, 45, 37, kalin=2.6))


def video_dosyasi():
    delik = "".join(f'<rect x="{x}" y="{30 + i * 15}" width="9" height="8" rx="2" fill="#FFFFFF" fill-opacity=".85"/>' for x in (17, 102) for i in range(5))
    return svg(dik("B", *RENK["mor"][:2]) + beyaz_ort(), f'<rect x="12" y="22" width="104" height="84" rx="10" fill="{KOYU}"/>{delik}'
               + boyali("M32 26h64v76H32Z") + '<path d="M54 46v36l30-18Z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round"/>')


def arsiv_dosyasi():
    a, o, _ = RENK["turuncu"]
    return svg(dik("B", a, o) + beyaz_ort(), boyali("M18 50h92v52a10 10 0 0 1-10 10H28a10 10 0 0 1-10-10Z") + f'<rect x="12" y="24" width="104" height="28" rx="8" fill="{kar(a, o, .55)}"/>'
               f'<rect x="56" y="24" width="16" height="40" fill="#FFF3E0"/><rect x="46" y="76" width="36" height="14" rx="5" fill="#FFF3E0"/>')


def exe_dosyasi():
    return svg(dik("K", "#FFFFFF", "#E0E8F0") + dik("B", A, O) + beyaz_ort(), '<rect x="12" y="22" width="104" height="84" rx="12" fill="url(#K)"/>'
               + boyali("M12 34a12 12 0 0 1 12-12h80a12 12 0 0 1 12 12v10H12Z") + '<circle cx="26" cy="33" r="3.5" fill="#FFFFFF"/><circle cx="38" cy="33" r="3.5" fill="#FFFFFF"/>'
               + cizgi("M64 54v32M50 74l14 14 14-14", O, 7))


def plaka_dosyasi():
    return svg(dik("B", "#E9EEF3", "#AEB8C2"), '<circle cx="64" cy="64" r="50" fill="url(#B)"/><path d="M64 64L34 24A50 50 0 0 1 72 14.600Z" fill="#FFFFFF" fill-opacity=".55"/>'
               '<circle cx="64" cy="64" r="18" fill="#FFFFFF"/><circle cx="64" cy="64" r="8" fill="#77838F"/>')


DOSYALAR = {
    "text-x-generic": metin_dosyasi, "x-office-document": belge_dosyasi, "application-pdf": pdf_dosyasi, "image-x-generic": resim_dosyasi,
    "audio-x-generic": ses_dosyasi, "video-x-generic": video_dosyasi, "x-office-spreadsheet": tablo_dosyasi, "x-office-presentation": sunum_dosyasi,
    "package-x-generic": arsiv_dosyasi, "application-x-ms-dos-executable": exe_dosyasi, "text-x-script": kod_dosyasi, "application-x-cd-image": plaka_dosyasi,
}


# --- Programlar --------------------------------------------------------------------

def rozetli(cizim, renk, d):
    a, o, _ = RENK[renk]
    return cizim.replace("</svg>", f'<circle cx="98" cy="98" r="24" fill="#0D1218"/><circle cx="98" cy="98" r="20" fill="{kar(a, o, .35)}"/>' + cizgi(d, kalin=5) + "</svg>")


def nesne(govde, *renkler):
    """renkler: B, C, D... adlı geçişler"""
    return svg("".join(dik(ad, RENK[r][0], RENK[r][1]) for ad, r in zip("BCDE", renkler)) + beyaz_ort(), govde)


def magaza():
    return nesne(cizgi("M46 46V34a18 18 0 0 1 36 0v12", "#DCE6F0", 7)
                 + boyali("M30 40h68a8 8 0 0 1 8 7.3l4.700 58a10 10 0 0 1-10 10.700H27.300a10 10 0 0 1-10-10.700l4.700-58A8 8 0 0 1 30 40Z")
                 + cizgi("M26 46.500c.300-2.500 2-4 4.500-4h67c2.500 0 4.200 1.500 4.500 4", kalin=1.500) + cizgi("M64 60v32M50 79l14 14 14-14", kalin=7), "mavi")


def dunya():
    daire = "M64 12a52 52 0 1 1 0 104 52 52 0 0 1 0-104Z"
    return nesne(boyali(daire) + '<path d="M12 64h104M21 38h86M21 90h86M64 12c-30 26-30 78 0 104M64 12c30 26 30 78 0 104M64 12v104" '
                 'fill="none" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="3.5"/>', "turkuaz")


def carklar():
    disler = "".join(f'<rect x="53" y="8" width="22" height="30" rx="8" fill="url(#B)" transform="rotate({i * 45} 64 64)"/>' for i in range(8))
    return svg(dik("B", "#F4F7FA", "#C3CEDA") + dik("C", A, O) + beyaz_ort(), disler + '<circle cx="64" cy="64" r="42" fill="url(#B)"/>'
               '<circle cx="64" cy="64" r="21" fill="#FFFFFF"/><circle cx="64" cy="64" r="16" fill="url(#C)"/><circle cx="64" cy="64" r="16" fill="url(#F)" fill-opacity=".3"/>')


def cop(dolu):
    ust = ('<rect x="40" y="18" width="30" height="40" rx="4" fill="#FFFFFF" transform="rotate(-9 55 38)"/>'
           '<rect x="60" y="14" width="30" height="40" rx="4" fill="#BFE3F5" transform="rotate(8 75 34)"/>' if dolu else
           cizgi("M50 24v-5a5 5 0 0 1 5-5h18a5 5 0 0 1 5 5v5", "#C3CEDA", 6))
    kapak = "" if dolu else '<rect x="22" y="24" width="84" height="13" rx="6.5" fill="url(#B)"/>'
    y = 40 if dolu else 43
    return svg(dik("B", "#F4F7FA", "#C3CEDA"), ust + kapak
               + f'<path d="M29 {y}h70l-6 {105 - y}a10 10 0 0 1-10 9H45a10 10 0 0 1-10-9Z" fill="url(#B)"/>'
               + cizgi("M50 56l2.500 42M64 56v42M78 56l-2.500 42", "#98A6B4", 4))


def oyun_kolu():
    return svg(dik("B", "#FFFFFF", "#CBD5DF"), '<path d="M38 32h52c20 0 30 24 30 44 0 14-6 23-15 23-12 0-15-19-29-19H52c-14 0-17 19-29 19-9 0-15-9-15-23 0-20 10-44 30-44Z" fill="url(#B)"/>'
               + cizgi("M42 46v18M33 55h18", "#8D99A6", 7) + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="{r}"/>' for x, y, r in (
                   (86, 45, "#F5D878"), (96, 55, "#F28B82"), (86, 65, "#84D6A0"), (76, 55, "#5FB2F4"))))


def plak():
    return nesne(f'<circle cx="64" cy="64" r="52" fill="{KOYU}"/>' + "".join(
        f'<circle cx="64" cy="64" r="{r}" fill="none" stroke="#FFFFFF" stroke-opacity=".25" stroke-width="2"/>' for r in (44, 36, 28))
        + boyali("M64 45a19 19 0 1 1 0 38 19 19 0 0 1 0-38Z") + '<circle cx="64" cy="64" r="5" fill="#FFFFFF"/>', "pembe")


def foto():
    return svg(dik("B", "#FFFFFF", "#DDE6EF"), '<rect x="10" y="22" width="108" height="84" rx="12" fill="url(#B)"/><rect x="19" y="31" width="90" height="66" rx="6" fill="#A9D4F6"/>'
               '<circle cx="88" cy="48" r="8" fill="#FFF0B8"/><path d="M19 84l26-26 20 19 14-13 30 25v2a6 6 0 0 1-6 6H25a6 6 0 0 1-6-6Z" fill="#5FB2F4"/>')


def posta():
    return nesne(boyali("M10 36a12 12 0 0 1 12-12h84a12 12 0 0 1 12 12v56a12 12 0 0 1-12 12H22a12 12 0 0 1-12-12Z") + cizgi("M16 34l41 35a11 11 0 0 0 14 0l41-35", kalin=6), "turuncu")


def yazi():
    return svg(dik("K", "#FFFFFF", "#E0E8F0") + dik("B", *RENK["sari"][:2]) + beyaz_ort(), '<path d="M18 20a10 10 0 0 1 10-10h58a10 10 0 0 1 10 10v88a10 10 0 0 1-10 10H28a10 10 0 0 1-10-10Z" fill="url(#K)"/>'
               + cizgi("M34 34h46M34 50h46M34 66h28", CIZGI, 6) + '<g transform="rotate(42 90 80)">' + boyali("M82 42a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v58l-8 14-8-14Z")
               + '<path d="M82 50h16" stroke="#FFFFFF" stroke-width="3"/><path d="M82 100h16l-8 14Z" fill="#FFE6C7"/></g>')


def takvim():
    noktalar = "".join(f'<rect x="{30 + x * 19}" y="{60 + y * 17}" width="11" height="10" rx="3" fill="{"#5FB2F4" if (x, y) == (2, 1) else CIZGI}"/>' for y in range(3) for x in range(4))
    return svg(dik("K", "#FFFFFF", "#E0E8F0") + dik("B", *RENK["kirmizi"][:2]) + beyaz_ort(), '<rect x="14" y="18" width="100" height="98" rx="14" fill="url(#K)"/>'
               + boyali("M14 32a14 14 0 0 1 14-14h72a14 14 0 0 1 14 14v16H14Z") + cizgi("M42 11v15M86 11v15", "#DCE6F0", 7) + noktalar)


def hesap():
    tus = "".join(f'<rect x="{35 + x * 21}" y="{58 + y * 18}" width="16" height="13" rx="4" fill="{"#F5B266" if x == 2 else "#F4F7FA"}"/>' for y in range(3) for x in range(3))
    return svg(dik("B", *RENK["koyu"][:2]), '<rect x="24" y="10" width="80" height="108" rx="14" fill="url(#B)"/><rect x="35" y="22" width="58" height="24" rx="6" fill="#BFE3F5"/>' + tus)


def disk():
    return svg(dik("B", "#F4F7FA", "#C3CEDA"), '<path d="M34 30h60a8 8 0 0 1 7.700 5.800L112 72H16l10.300-36.200A8 8 0 0 1 34 30Z" fill="#DCE6F0"/>'
               f'<rect x="12" y="66" width="104" height="34" rx="10" fill="url(#B)"/><circle cx="98" cy="83" r="5" fill="{A}"/>' + cizgi("M28 83h34", "#98A6B4", 5))


def usb():
    return nesne('<rect x="46" y="8" width="36" height="34" rx="4" fill="#DCE6F0"/><rect x="54" y="17" width="7" height="9" rx="1.5" fill="#98A6B4"/><rect x="67" y="17" width="7" height="9" rx="1.5" fill="#98A6B4"/>'
                 + boyali("M34 48a10 10 0 0 1 10-10h40a10 10 0 0 1 10 10v60a12 12 0 0 1-12 12H46a12 12 0 0 1-12-12Z") + isaret("indir", 44, 62, 40, kalin=2.4), "mavi")


def ag():
    return nesne("".join(f'<path d="{d}" fill="none" stroke="url(#B)" stroke-width="13" stroke-linecap="round"/>' for d in (
        "M16 52a68 68 0 0 1 96 0", "M36 73a40 40 0 0 1 56 0")) + '<circle cx="64" cy="98" r="11" fill="#5FB2F4"/>', "mavi")


def bluetooth():
    return nesne(boyali("M64 10c26 0 34 24 34 54s-8 54-34 54-34-24-34-54 8-54 34-54Z") + cizgi("M46 46l36 36-18 16V30l18 16-36 36", kalin=6), "lacivert")


def ekran():
    return nesne(f'<path d="M52 90h24l4 20H48Z" fill="#B9C5D1"/><rect x="36" y="106" width="56" height="9" rx="4.5" fill="#DCE6F0"/><rect x="10" y="16" width="108" height="78" rx="12" fill="{KOYU}"/>'
                 + boyali("M18 30a6 6 0 0 1 6-6h80a6 6 0 0 1 6 6v50a6 6 0 0 1-6 6H24a6 6 0 0 1-6-6Z"), "mor")


def ay():
    return nesne(boyali("M110 78A50 50 0 1 1 52 16a40 40 0 0 0 58 62Z") + '<circle cx="92" cy="30" r="5" fill="#FFF0B8"/><circle cx="108" cy="50" r="3.500" fill="#FFF0B8"/>', "sari")


def hoparlor():
    return nesne(boyali("M14 48a8 8 0 0 1 8-8h16l28-24a5 5 0 0 1 8 4v88a5 5 0 0 1-8 4L38 88H22a8 8 0 0 1-8-8Z")
                 + "".join(f'<path d="{d}" fill="none" stroke="#F5B266" stroke-width="9" stroke-linecap="round"/>' for d in ("M88 46a26 26 0 0 1 0 36", "M102 30a48 48 0 0 1 0 68")), "turuncu")


def kulaklik():
    return nesne(cizgi("M22 78V62a42 42 0 0 1 84 0v16", "#B9C5D1", 9) + boyali("M14 82a10 10 0 0 1 10-10h10a6 6 0 0 1 6 6v32a6 6 0 0 1-6 6H24a10 10 0 0 1-10-10Z")
                 + boyali("M88 78a6 6 0 0 1 6-6h10a10 10 0 0 1 10 10v24a10 10 0 0 1-10 10H94a6 6 0 0 1-6-6Z"), "pembe")


def damla():
    return svg("", "".join(f'<circle cx="{x}" cy="{y}" r="30" fill="{r}" fill-opacity=".88"/>' for x, y, r in ((64, 42, "#F28B82"), (42, 80, "#F5D878"), (86, 80, "#5FB2F4"))))


def harf():
    return nesne('<path d="M14 104L44 24h14l30 80H72l-6.500-19h-30L29 104ZM40 71h21L50.500 40Z" fill="url(#B)" fill-rule="evenodd"/>'
                 '<path d="M92 104a14 14 0 1 1 10-24v-4h11v28h-11v-3a14 14 0 0 1-10 3ZM95 95a6 6 0 1 0 0-11 6 6 0 0 0 0 11Z" fill="url(#C)" fill-rule="evenodd"/>', "lacivert", "turkuaz")


def zil():
    return nesne('<circle cx="64" cy="106" r="12" fill="#DFB02F"/><circle cx="64" cy="18" r="8" fill="#F5D878"/>'
                 + boyali("M64 18c24 0 34 18 34 40 0 22 6 28 12 34a6 6 0 0 1-4 10H22a6 6 0 0 1-4-10c6-6 12-12 12-34 0-22 10-40 34-40Z"), "sari")


def klavye():
    tus = "".join(f'<rect x="{18 + x * 16}" y="{46 + y * 16}" width="11" height="11" rx="3" fill="{"#F28B82" if (x, y) == (0, 0) else "#FFFFFF"}"/>' for y in range(2) for x in range(6))
    return nesne('<rect x="6" y="32" width="116" height="68" rx="12" fill="url(#B)"/>' + tus + '<rect x="34" y="79" width="60" height="11" rx="3" fill="#FFFFFF"/>', "koyu")


def dil():
    return nesne(boyali("M20 14h54a12 12 0 0 1 12 12v32a12 12 0 0 1-12 12H44L26 86V70h-6A12 12 0 0 1 8 58V26a12 12 0 0 1 12-12Z") + cizgi("M36 56l11-28 11 28M40 47h14", kalin=5)
                 + '<path d="M62 78h32a12 12 0 0 0 4-8V50h10a12 12 0 0 1 12 12v30a12 12 0 0 1-12 12h-4v14l-16-14H68a12 12 0 0 1-12-12v-8Z" fill="url(#C)"/>', "turkuaz", "turuncu")


def kisayol():
    return nesne('<rect x="10" y="26" width="52" height="52" rx="12" fill="url(#B)"/><rect x="16" y="29" width="40" height="38" rx="8" fill="#FFFFFF"/>'
                 '<rect x="66" y="50" width="52" height="52" rx="12" fill="url(#C)"/><rect x="72" y="53" width="40" height="38" rx="8" fill="#FFFFFF"/>'
                 + cizgi("M29 48h14M36 41v14", O, 5) + cizgi("M84 66l8 8 8-8", "#8A5AD8", 5), "mavi", "mor")


def fare():
    return svg(dik("B", "#FFFFFF", "#C3CEDA"), '<path d="M64 10c22 0 34 16 34 38v32c0 22-12 38-34 38S30 102 30 80V48c0-22 12-38 34-38Z" fill="url(#B)"/>'
               + cizgi("M64 12v40M31 54h66", "#98A6B4", 3.5) + f'<rect x="57" y="26" width="14" height="24" rx="7" fill="{A}"/>')


def dokunmatik():
    return svg(dik("B", "#F4F7FA", "#C3CEDA"), '<rect x="8" y="24" width="112" height="80" rx="12" fill="url(#B)"/>' + cizgi("M10 82h108M64 82v20", "#98A6B4", 3.5)
               + '<circle cx="58" cy="52" r="15" fill="#84D6A0" fill-opacity=".45"/><circle cx="58" cy="52" r="8" fill="#3BA566"/>')


def guc_dugmesi():
    return nesne(f'<path d="M42 30a44 44 0 1 0 44 0" fill="none" stroke="url(#B)" stroke-width="13" stroke-linecap="round"/><path d="M64 14v44" stroke="url(#B)" stroke-width="13" stroke-linecap="round"/>'
                 '<path d="M64 14v44" stroke="#62BF87" stroke-width="13" stroke-linecap="round"/>', "yesil")


def yildiz():
    return nesne(boyali("M64 10l16 34 37 5-27 26 7 37-33-18-33 18 7-37L11 49l37-5Z"), "sari")


def pil():
    return nesne('<rect x="112" y="50" width="10" height="28" rx="5" fill="#B9C5D1"/><rect x="6" y="32" width="104" height="64" rx="14" fill="#DCE6F0"/>'
                 + boyali("M14 48a8 8 0 0 1 8-8h50v48H22a8 8 0 0 1-8-8Z") + '<path d="M62 42L40 68h15l-5 20 24-28H58Z" fill="#FFFFFF"/>', "yesil")


def kisi():
    return nesne(boyali("M14 112c0-28 20-42 50-42s50 14 50 42a6 6 0 0 1-6 6H20a6 6 0 0 1-6-6Z") + '<circle cx="64" cy="38" r="28" fill="#FFE0C2"/><path d="M36 38a28 28 0 0 1 56 0c-10 0-22-4-28-12-6 8-18 12-28 12Z" fill="#5C6875"/>', "turuncu")


def kilit():
    return nesne(cizgi("M40 60V42a24 24 0 0 1 48 0v18", "#B9C5D1", 11) + boyali("M20 66a12 12 0 0 1 12-12h64a12 12 0 0 1 12 12v40a12 12 0 0 1-12 12H32a12 12 0 0 1-12-12Z")
                 + '<circle cx="64" cy="80" r="8" fill="#FFFFFF"/>' + cizgi("M64 82v16", kalin=7), "sari")


def yazici():
    return svg(dik("B", *RENK["koyu"][:2]), '<rect x="32" y="10" width="64" height="40" rx="5" fill="#FFFFFF"/><rect x="10" y="40" width="108" height="52" rx="12" fill="url(#B)"/>'
               '<circle cx="100" cy="56" r="5" fill="#84D6A0"/><rect x="28" y="72" width="72" height="46" rx="5" fill="#FFFFFF"/>' + cizgi("M42 88h44M42 102h28", CIZGI, 5))


def yenile():
    return nesne('<path d="M108 64a44 44 0 1 1-14-32" fill="none" stroke="url(#B)" stroke-width="14" stroke-linecap="round"/><path d="M100 8v34H66Z" fill="#5FB2F4" stroke="#5FB2F4" stroke-width="5" stroke-linejoin="round"/>', "mavi")


def ingiliz():
    return nesne('<g transform="rotate(45 64 64)">' + boyali("M52 60h24v52a12 12 0 0 1-24 0Z") + '<path d="M40 8v24l12 9h24l12-9V8a32 32 0 0 1 2 54l-14 8H52l-14-8A32 32 0 0 1 40 8Z" fill="#C3CEDA"/></g>', "turuncu")


def bilgi():
    return nesne(boyali("M64 12a52 52 0 1 1 0 104 52 52 0 0 1 0-104Z") + '<circle cx="64" cy="38" r="8" fill="#FFFFFF"/>' + cizgi("M64 60v32", kalin=13), "lacivert")


def program_kutusu():
    return svg("", "".join(f'<rect x="{x}" y="{y}" width="46" height="46" rx="12" fill="{r}"/>' for x, y, r in ((14, 14, "#5FB2F4"), (68, 14, "#F5B266"), (14, 68, "#84D6A0"), (68, 68, "#F28B82"))))


def terminal():
    return svg(dik("B", "#5C6875", "#343D47"), '<rect x="8" y="18" width="112" height="92" rx="14" fill="url(#B)"/>' + cizgi("M28 46l18 16-18 16", "#84D6A0", 8) + cizgi("M60 82h32", kalin=8))


def grafik():
    return svg(dik("B", "#5C6875", "#343D47"), '<rect x="8" y="18" width="112" height="92" rx="14" fill="url(#B)"/>' + cizgi("M18 70h20l10-28 18 48 14-34 8 14h22", "#84D6A0", 7))


def kirpma():
    return nesne('<rect x="26" y="30" width="76" height="68" rx="6" fill="#F8D6E6"/>' + cizgi("M14 40V26a10 10 0 0 1 10-10h14M90 16h14a10 10 0 0 1 10 10v14M114 88v14a10 10 0 0 1-10 10H90M38 112H24a10 10 0 0 1-10-10V88", "#DB5B93", 9)
                 + boyali("M64 46a18 18 0 1 1 0 36 18 18 0 0 1 0-36Z"), "pembe")


def parlak():
    return nesne(boyali("M56 20l12 32 32 12-32 12-12 32-12-32-32-12 32-12Z") + '<path d="M98 10l6 15 15 6-15 6-6 15-6-15-15-6 15-6Z" fill="#F5D878"/>', "mor")


def indirme_tepsisi():
    return nesne('<path d="M12 74h28l8 14h32l8-14h28v30a12 12 0 0 1-12 12H24a12 12 0 0 1-12-12Z" fill="#DCE6F0"/>' + boyali("M52 12h24v34h20L64 80 32 46h20Z"), "yesil")


def pasta():
    return svg("", '<path d="M64 64V12a52 52 0 1 1-50 66Z" fill="#84D6A0"/><path d="M56 56L8 68A50 50 0 0 1 56 8Z" fill="#F5B266"/>')


def renk_paleti():
    return svg(dik("B", "#FFFFFF", "#DCE6F0"), '<path d="M64 12c30 0 54 20 54 46 0 18-14 26-28 26H80c-8 0-10 8-6 14 5 8 0 18-10 18-30 0-54-22-54-52s24-52 54-52Z" fill="url(#B)"/>'
               + "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="{r}"/>' for x, y, r in ((36, 62, "#F28B82"), (48, 38, "#F5D878"), (76, 34, "#84D6A0"), (98, 54, "#5FB2F4"))))


def duvar():
    """Güvenlik duvarı: kalkan"""
    return nesne(boyali("M64 10l44 15v34c0 28-18 48-44 59C38 107 20 87 20 59V25Z") + cizgi("M44 63l14 14 27-29", kalin=10), "kirmizi")


def arama():
    return nesne('<path d="M84 84l26 26" stroke="#F5B266" stroke-width="17" stroke-linecap="round" fill="none"/><circle cx="54" cy="54" r="42" fill="#DCE6F0"/>'
                 '<circle cx="54" cy="54" r="31" fill="url(#B)"/>' + cizgi("M37 52a18 18 0 0 1 14-15", kalin=6), "turkuaz")


def tus_atama():
    return nesne('<rect x="10" y="34" width="50" height="50" rx="11" fill="#F4F7FA"/><rect x="68" y="44" width="50" height="50" rx="11" fill="url(#B)"/>'
                 + cizgi("M27 70l8-22 8 22M30 63h10", "#77838F", 5) + cizgi("M84 58h18l-18 22h18", kalin=5) + cizgi("M40 22h42a10 10 0 0 1 10 9M84 24l8 8 8-8", "#F5D878", 6), "mor")


def telefon():
    return nesne('<rect x="32" y="8" width="64" height="112" rx="14" fill="#4E5A67"/>' + boyali("M39 22h50v78H39Z") + '<circle cx="64" cy="110" r="5" fill="#AEB8C2"/>'
                 + cizgi("M52 66a17 17 0 0 1 24 0M58 74a8 8 0 0 1 12 0M46 57a26 26 0 0 1 36 0", kalin=5), "yesil")


def mesaj():
    return nesne(boyali("M24 18h80a14 14 0 0 1 14 14v44a14 14 0 0 1-14 14H62l-24 22V90H24a14 14 0 0 1-14-14V32a14 14 0 0 1 14-14Z")
                 + "".join(f'<circle cx="{x}" cy="54" r="7" fill="#FFFFFF"/>' for x in (40, 64, 88)), "yesil")


def gunluk():
    return nesne('<rect x="26" y="10" width="82" height="108" rx="10" fill="#FFFFFF"/>' + boyali("M30 10h16v108H30a10 10 0 0 1-10-10V20a10 10 0 0 1 10-10Z")
                 + cizgi("M58 36h36M58 54h36M58 72h24M58 90h30", CIZGI, 6), "turuncu")


def menu_duzen():
    return svg(dik("B", *RENK["lacivert"][:2]), '<rect x="12" y="14" width="104" height="100" rx="14" fill="#F4F7FA"/><rect x="12" y="14" width="104" height="26" rx="13" fill="url(#B)"/>'
               + "".join(f'<circle cx="32" cy="{y}" r="6" fill="{r}"/>' for y, r in ((56, "#F28B82"), (76, "#F5D878"), (96, "#84D6A0"))) + cizgi("M48 56h50M48 76h36M48 96h44", CIZGI, 7))


def uzak(ok):
    return nesne('<rect x="8" y="18" width="112" height="74" rx="10" fill="#4E5A67"/>' + boyali("M17 27h94v56H17Z") + '<path d="M50 92h28l5 20H45Z" fill="#AEB8C2"/>'
                 + cizgi(ok, kalin=8), "turkuaz" if "44 55" in ok else "pembe")


def cuzdan():
    return nesne('<path d="M26 30l62-16a8 8 0 0 1 10 8v14H26Z" fill="#84D6A0"/>' + boyali("M10 40a10 10 0 0 1 10-10h86a12 12 0 0 1 12 12v60a12 12 0 0 1-12 12H22a12 12 0 0 1-12-12Z")
                 + '<path d="M84 58h34v28H84a14 14 0 0 1 0-28Z" fill="#FFF0D6"/><circle cx="88" cy="72" r="6" fill="#AF621A"/>', "turuncu")


def web_programi():
    return svg(dik("B", *RENK["mavi"][:2]), '<rect x="8" y="16" width="112" height="96" rx="14" fill="#F4F7FA"/><path d="M8 30a14 14 0 0 1 14-14h84a14 14 0 0 1 14 14v10H8Z" fill="url(#B)"/>'
               + "".join(f'<circle cx="{x}" cy="28" r="4.5" fill="#FFFFFF"/>' for x in (24, 38, 52)) + '<path d="M64 52l9 17 18 3-13 13 3 18-17-9-17 9 3-18-13-13 18-3Z" fill="#F5D878"/>')


def cip():
    ayak = "".join(f'<path d="M{x} 10v108M10 {x}h108" stroke="#AEB8C2" stroke-width="7" stroke-linecap="round"/>' for x in (44, 64, 84))
    return nesne(ayak + boyali("M36 24h56a12 12 0 0 1 12 12v56a12 12 0 0 1-12 12H36a12 12 0 0 1-12-12V36a12 12 0 0 1 12-12Z") + cizgi("M46 66l13 13 25-29", kalin=9), "lacivert")


def tasinma():
    """Windows'tan taşın: koli ve ok"""
    return nesne('<path d="M64 46l46 14v46a8 8 0 0 1-5.500 7.600L64 122Z" fill="#DE9A4B"/><path d="M64 46L18 60v46a8 8 0 0 0 5.500 7.600L64 122Z" fill="#F5C388"/>'
                 '<path d="M18 60l46-14 46 14-46 15Z" fill="#FFF0D6"/>' + cizgi("M64 8v40M46 32l18 18 18-18", "#5FB2F4", 11), "turuncu")


def oyun_sorusu():
    """Oyunum çalışır mı: oyun kolu ve yeşil onay"""
    return rozetli(oyun_kolu().replace('<path d="M38 32', '<path transform="translate(0 -8)" d="M38 32'), "yesil", "M89 99l6.500 6.500 12-13")


PROGRAMLAR = {
    "firewall-config": duvar, "kfind": arama, "org.kde.kfind": arama, "input-remapper": tus_atama, "kdeconnect": telefon, "org.kde.kdeconnect.app": telefon,
    "kdeconnect-sms": mesaj, "org.kde.kdeconnect.sms": mesaj, "org.kde.kjournaldbrowser": gunluk, "kjournald": gunluk, "utilities-log-viewer": gunluk,
    "kmenuedit": menu_duzen, "org.kde.kmenuedit": menu_duzen, "krdc": lambda: uzak("M44 55h40M70 41l14 14-14 14"), "org.kde.krdc": lambda: uzak("M44 55h40M70 41l14 14-14 14"),
    "krfb": lambda: uzak("M64 72V40M50 53l14-14 14 14"), "org.kde.krfb": lambda: uzak("M64 72V40M50 53l14-14 14 14"),
    "kwalletmanager": cuzdan, "kwalletmanager5": cuzdan, "org.kde.kwalletmanager": cuzdan, "webapp-manager": web_programi,
    "io.github.kolunmi.Bazaar": magaza, "system-software-install": magaza, "internet-web-browser": dunya, "web-browser": dunya,
    "applications-internet": dunya, "preferences-system": carklar, "systemsettings": carklar, "applications-games": oyun_kolu,
    "applications-multimedia": plak, "multimedia-audio-player": plak, "gwenview": foto, "org.kde.gwenview": foto, "internet-mail": posta,
    "accessories-text-editor": yazi, "kate": yazi, "org.kde.kate": yazi, "office-calendar": takvim, "accessories-calculator": hesap,
    "org.kde.kcalc": hesap, "system-file-manager": klasor, "org.kde.dolphin": klasor,
    "org.kde.konsole": terminal, "utilities-terminal": terminal, "org.kde.kwrite": yazi, "kwrite": yazi, "org.kde.ark": arsiv_dosyasi, "ark": arsiv_dosyasi,
    "org.kde.spectacle": kirpma, "spectacle": kirpma, "org.kde.plasma-systemmonitor": grafik, "utilities-system-monitor": grafik,
    "org.gnome.DiskUtility": disk, "filelight": pasta, "org.kde.filelight": pasta, "applications-utilities": ingiliz, "applications-system": carklar,
    "applications-office": belge_dosyasi, "applications-graphics": renk_paleti, "applications-development": terminal, "applications-other": program_kutusu,
    "applications-all": program_kutusu, "help-browser": bilgi, "hwinfo": bilgi, "preferences-desktop-emoticons": yildiz,
}
# Ayarlar penceresi ve KDE Sistem Ayarları aynı görünüşü paylaşır
AYARLAR = {
    "arristo-ayar-ag": ag, "arristo-ayar-bluetooth": bluetooth, "arristo-ayar-ekran": ekran, "arristo-ayar-gece": ay,
    "arristo-ayar-ses": hoparlor, "arristo-ayar-kulaklik": kulaklik, "arristo-ayar-duvar": foto, "arristo-ayar-renk": renk_paleti,
    "arristo-ayar-yazi": harf, "arristo-ayar-bildirim": zil, "arristo-ayar-oyun": oyun_kolu, "arristo-ayar-klavye": klavye,
    "arristo-ayar-dil": dil, "arristo-ayar-kisayol": kisayol, "arristo-ayar-fare": fare, "arristo-ayar-dokunmatik": dokunmatik,
    "arristo-ayar-programlar": program_kutusu, "arristo-ayar-acilis": guc_dugmesi, "arristo-ayar-varsayilan": yildiz,
    "arristo-ayar-yazici": yazici, "arristo-ayar-guc": pil, "arristo-ayar-kisi": kisi, "arristo-ayar-kilit": kilit,
    "arristo-ayar-guncelleme": yenile, "arristo-ayar-araclar": ingiliz, "arristo-ayar-bilgisayar": bilgi, "arristo-ayar-disk": disk,
}
# KDE'nin bu adları yalnız ayar sayfalarında geçer. Üst çubukta da kullanılan adlar bilerek yok.
KDE_AYARLARI = {
    "preferences-desktop-wallpaper": "duvar", "preferences-desktop-color": "renk", "preferences-desktop-font": "yazi",
    "preferences-desktop-notification": "bildirim", "preferences-desktop-notification-bell": "bildirim", "preferences-desktop-locale": "dil",
    "preferences-desktop-keyboard": "klavye", "preferences-desktop-keyboard-shortcut": "kisayol", "preferences-desktop-mouse": "fare",
    "preferences-desktop-touchpad": "dokunmatik", "preferences-desktop-display": "ekran", "preferences-desktop-display-randr": "ekran",
    "preferences-desktop-sound": "ses", "preferences-desktop-user": "kisi", "preferences-desktop-user-password": "kilit",
    "preferences-desktop-default-applications": "varsayilan", "preferences-desktop-gaming": "oyun", "preferences-desktop-theme": "renk",
    "preferences-desktop-icons": "renk", "preferences-system-bluetooth": "bluetooth", "preferences-system-network": "ag",
    "preferences-system-power-management": "guc", "preferences-system-users": "kisi", "system-users": "kisi",
}
# Arristo'nun kendi programları hicolor'da da durur: başka simge teması seçen kullanıcıda da görünsün
KENDI = {
    "org.arristo.Araclar": ingiliz, "org.arristo.Guncelleme": yenile, "org.arristo.Karsilama": parlak, "org.arristo.Kurucu": indirme_tepsisi,
    "org.arristo.Guncelleme-tamam": lambda: rozetli(yenile(), "yesil", "M89 99l6.500 6.500 12-13"),
    "org.arristo.Guncelleme-hata": lambda: rozetli(yenile(), "kirmizi", "M98 88v11M98 107h.010"),
    "arristo-disk": disk, "arristo-usb": usb, "org.arristo.Donanim": cip, "org.arristo.Tasin": tasinma,
    "org.arristo.Disk": lambda: rozetli(disk(), "yesil", "M98 88v20M88 98h20"), "org.arristo.Oyunum": oyun_sorusu,
}


def nokta(renk, halkali=False):
    """Renk etiketi: sol çubukta küçük düz nokta, simgenin köşesinde beyaz halkalı"""
    a, o, _ = RENK[renk]
    c = kar(a, o, .45)
    return svg("", f'<circle cx="64" cy="64" r="56" fill="#FFFFFF"/><circle cx="64" cy="64" r="45" fill="{c}"/>' if halkali
               else f'<circle cx="64" cy="64" r="30" fill="{c}"/>')


def uc_nokta():
    return svg("", "".join(f'<circle cx="{x}" cy="{y}" r="28" fill="{kar(*RENK[r][:2], .45)}"/>' for x, y, r in (
        (64, 38, "kirmizi"), (38, 84, "sari"), (90, 84, "mavi"))))


def yaz(yol, icerik):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(icerik, encoding="utf-8")


def main():
    for buyuk, yer in ((True, "scalable"), (False, "kucuk")):
        for ad, (ic, renk) in KLASORLER.items():
            yaz(ARRISTO / yer / "places" / f"{ad}.svg", klasor(ic, renk, not buyuk))
        for ad, renk in KLASOR_RENK.items():
            yaz(ARRISTO / yer / "places" / f"{ad}.svg", klasor(None, renk, not buyuk))
        for ad, ciz in DOSYALAR.items():
            yaz(ARRISTO / yer / "mimetypes" / f"{ad}.svg", ciz())
        for ad, dolu in (("user-trash", False), ("user-trash-full", True)):
            yaz(ARRISTO / yer / "places" / f"{ad}.svg", cop(dolu))
    for ad, ciz in {**PROGRAMLAR, **KENDI}.items():
        yaz(ARRISTO / "scalable/apps" / f"{ad}.svg", ciz())
    for ad, ciz in AYARLAR.items():
        yaz(ARRISTO / "scalable/apps" / f"{ad}.svg", ciz())
    for ad, ayar in KDE_AYARLARI.items():
        yaz(ARRISTO / "scalable/apps" / f"{ad}.svg", AYARLAR[f"arristo-ayar-{ayar}"]())
    for renk in ("kirmizi", "turuncu", "sari", "yesil", "mavi", "mor", "gri"):
        yaz(HICOLOR / f"arristo-renk-{renk}.svg", nokta(renk))
        yaz(HICOLOR / f"arristo-renk-{renk}-nokta.svg", nokta(renk, True))
    yaz(HICOLOR / "arristo-renk.svg", uc_nokta())
    for ad, ciz in KENDI.items():
        yaz(HICOLOR / f"{ad}.svg", ciz())
    bolum = "\n[{0}/{1}]\nSize={2}\nMinSize={3}\nMaxSize={4}\nType=Scalable\nContext={5}\n"
    yaz(ARRISTO / "index.theme", "[Icon Theme]\nName=Arristo\nComment=Arristo simgeleri\nInherits=breeze-dark,breeze,hicolor\nExample=system-file-manager\n"
        "Directories=scalable/apps,scalable/places,scalable/mimetypes,kucuk/places,kucuk/mimetypes\n"
        + bolum.format("scalable", "apps", 64, 16, 512, "Applications") + bolum.format("scalable", "places", 64, 40, 512, "Places")
        + bolum.format("scalable", "mimetypes", 64, 40, 512, "MimeTypes") + bolum.format("kucuk", "places", 22, 8, 39, "Places")
        + bolum.format("kucuk", "mimetypes", 22, 8, 39, "MimeTypes"))


if __name__ == "__main__":
    main()
