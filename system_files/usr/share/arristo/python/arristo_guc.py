"""Oyun bu bilgisayarda nasıl çalışır? Ekran kartı ve bellek, oyunun Steam'deki gereksinimiyle karşılaştırılır.

Sayılar yaklaşık göreli güçtür (RTX 3060 = 100), ölçüm değildir. Bu yüzden FPS yazılmaz, yalnız ayar düzeyi söylenir.
"""
import functools
import html
import re
from dataclasses import dataclass

GUC = {
    "gtx650": 10, "gtx660": 17, "gtx670": 22, "gtx680": 25, "gtx750": 14, "gtx750ti": 17, "gtx760": 25, "gtx770": 30, "gtx780": 37, "gtx780ti": 45,
    "gtx950": 25, "gtx960": 30, "gtx970": 47, "gtx980": 56, "gtx980ti": 70, "gtx1050": 27, "gtx1050ti": 33, "gtx1060": 56, "gtx1070": 76,
    "gtx1070ti": 85, "gtx1080": 92, "gtx1080ti": 118, "gtx1630": 20, "gtx1650": 43, "gtx1650super": 57, "gtx1660": 67, "gtx1660super": 75,
    "gtx1660ti": 76, "rtx2060": 90, "rtx2060super": 102, "rtx2070": 106, "rtx2070super": 120, "rtx2080": 127, "rtx2080super": 135, "rtx2080ti": 156,
    "rtx3050": 68, "rtx3060": 100, "rtx3060ti": 130, "rtx3070": 150, "rtx3070ti": 160, "rtx3080": 200, "rtx3080ti": 222, "rtx3090": 227,
    "rtx3090ti": 245, "rtx4050": 85, "rtx4060": 118, "rtx4060ti": 140, "rtx4070": 190, "rtx4070super": 220, "rtx4070ti": 235, "rtx4070tisuper": 255,
    "rtx4080": 300, "rtx4080super": 305, "rtx4090": 385, "rtx5050": 110, "rtx5060": 145, "rtx5060ti": 168, "rtx5070": 235, "rtx5070ti": 295,
    "rtx5080": 340, "rtx5090": 500,
    "r7260x": 18, "r7370": 25, "r9270": 25, "r9270x": 27, "r9280": 32, "r9280x": 36, "r9285": 35, "r9290": 50, "r9290x": 54, "r9380": 38,
    "r9380x": 41, "r9390": 54, "r9390x": 58, "r9fury": 62, "rx460": 21, "rx470": 45, "rx480": 53, "rx550": 13, "rx560": 23, "rx570": 48, "rx580": 56,
    "rx590": 62, "rxvega56": 80, "rxvega64": 90, "rx5500xt": 60, "rx5600xt": 92, "rx5700": 104, "rx5700xt": 118, "rx6400": 42, "rx6500xt": 52,
    "rx6600": 101, "rx6600xt": 118, "rx6650xt": 121, "rx6700": 130, "rx6700xt": 148, "rx6750xt": 157, "rx6800": 185, "rx6800xt": 215, "rx6900xt": 230,
    "rx6950xt": 245, "rx7600": 125, "rx7600xt": 132, "rx7700xt": 180, "rx7800xt": 215, "rx7900gre": 235, "rx7900xt": 285, "rx7900xtx": 330,
    "rx9060xt": 165, "rx9070": 255, "rx9070xt": 295,
    "arca380": 40, "arca580": 90, "arca750": 100, "arca770": 110, "arcb570": 115, "arcb580": 135,
}
KART = re.compile(r"\b(?:(gtx|rtx)\s*-?(\d{3,4})\s*(ti(?:\s*super)?|super)?|(?:radeon\s*)?\b(rx|r9|r7)\s*-?(vega\s*\d\d|fury|\d{3,4})\s*(xtx|xt|gre|x)?"
                  r"|(arc)\s*(?:\(tm\)\s*)?([ab]\d{3}))(?=\b|[^a-z])", re.I)


@dataclass
class Bilgisayar:
    kart: str = ""          # GUC anahtarı
    kart_adi: str = ""
    marka: str = ""         # nvidia, amd, intel
    tasinabilir: bool = False
    bellek: int = 0         # GB
    en: int = 1920          # ekranın genişliği

    @property
    def guc(self):
        """Ekranın çözünürlüğüne göre düzeltilmiş güç: gereksinimler 1080p içindir."""
        g = GUC.get(self.kart, 0) * (.75 if self.tasinabilir else 1)
        return g / (2.2 if self.en >= 3400 else 1.45 if self.en >= 2400 else 1)


def kartlar(metin):
    """Yazıda geçen, tanıdığımız ekran kartlarının anahtarları."""
    sonuc = []
    for m in KART.finditer(metin or ""):
        anahtar = re.sub(r"\s+", "", "".join(x for x in m.groups() if x)).lower()
        if anahtar not in GUC and m.group(6):   # "RX 580 X" gibi bilinmeyen ek
            anahtar = re.sub(r"(xtx|xt|gre|x)$", "", anahtar)
        if anahtar in GUC:
            sonuc.append(anahtar)
    return sonuc


def gereksinim(metin):
    """Steam'in gereksinim yazısından (güç, kart anahtarı, bellek GB). Bulunamayan 0 ya da boş."""
    duz = html.unescape(re.sub(r"<br\s*/?>|</li>", "\n", metin or "", flags=re.I))
    duz = re.sub(r"<[^>]+>", "", duz)
    satir = next((s for s in duz.split("\n") if re.match(r"\s*(graphics|video card|video|gpu)\b", s, re.I)), "")
    bulunan = kartlar(satir)
    kart = min(bulunan, key=GUC.get) if bulunan else ""   # "X ya da Y": kolay olanı yeter
    bellek = re.search(r"memory[^\n]*?(\d+)\s*(gb|mb)", duz, re.I)
    return GUC.get(kart, 0), kart, (int(bellek[1]) if bellek[2].lower() == "gb" else 1) if bellek else 0


def guzel(anahtar):
    """rtx3060ti -> RTX 3060 Ti"""
    m = re.fullmatch(r"(gtx|rtx|rxvega|rx|r9|r7|arc)([ab]?\d+|fury)(.*)", anahtar)
    if not m:
        return anahtar.upper()
    on, ek = m[1].upper().replace("RXVEGA", "RX Vega").replace("ARC", "Arc"), m[3]
    ek = ek.replace("tisuper", "Ti Super").replace("super", "Super") if "super" in ek else {"ti": "Ti"}.get(ek, ek.upper())
    return " ".join(x for x in (on, m[2].capitalize() if m[2] == "fury" else m[2].upper(), ek) if x)


def degerlendir(pc, en_az, onerilen):
    """(başlık, açıklama, renk) ya da None: karşılaştıracak bilgi yok. en_az ve onerilen: gereksinim() sonucu"""
    guc, (eg, ek, eb), (og, ok, ob) = pc.guc, en_az, onerilen
    if not guc or not (eg or og):
        return None
    cozunurluk = "4K ekranında " if pc.en >= 3400 else "2K ekranında " if pc.en >= 2400 else ""
    if og and guc >= og * 1.3:
        baslik, renk = "en yüksek ayarları dene", "yesil"
    elif og and guc >= og * .93:
        baslik, renk = "yüksek ayarda rahat", "yesil"
    elif guc >= max(eg, og * .6 if not eg else 0) * 1.0 and (eg or og):
        baslik, renk = ("orta ayar iyi olur" if og else "çalıştıracak güçte"), "sari" if og else "yesil"
    else:
        baslik, renk = "düşük ayar, yine de zorlanabilir", "kirmizi"
    if renk != "kirmizi" and eb and pc.bellek and pc.bellek < eb:
        baslik, renk = f"belleğin az: oyun en az {eb} GB istiyor", "kirmizi"
    parcalar = [pc.kart_adi or guzel(pc.kart), f"oyunun önerdiği {guzel(ok)}" if ok else f"oyunun en az istediği {guzel(ek)}"]
    istenen = ob or eb
    if istenen and pc.bellek:
        parcalar.append(f"{pc.bellek} GB bellek " + ("yeterli" if pc.bellek >= istenen else f"az, önerilen {istenen} GB" if ob else "az"))
    metin = cozunurluk + baslik
    return metin[0].upper().replace("i", "İ") + metin[1:], "  ·  ".join(parcalar), renk


@functools.cache
def bu_bilgisayar():
    import arristo_donanim as d
    nv = (d.kos("nvidia-smi", "--query-gpu=name", "--format=csv,noheader") or "").split("\n")[0].strip()
    adaylar = [("nvidia", nv)] if nv else []
    for a in d.pci(d.kos("lspci", "-Dvmmnnk")):
        if a["sinif"].startswith("03"):
            adaylar.append(({"10de": "nvidia", "1002": "amd", "8086": "intel"}.get(a["uretici"], ""), d.kisa_ad(a["ad"])))
    marka, ad = max(adaylar, key=lambda x: max((GUC[k] for k in kartlar(x[1])[:1]), default=0), default=("", ""))
    anahtar = (kartlar(ad) or [""])[0]
    en = max((int(m[1]) for s in d.ekranlar(d.kos("kscreen-doctor", "-j")) if (m := re.match(r"(\d+)x", s.ozet))), default=1920)
    return Bilgisayar(anahtar, guzel(anahtar) if anahtar else ad, marka, bool(re.search(r"laptop|mobile|max-q|\bM\b", ad, re.I)),
                      int((re.match(r"\d+", d.bellek(d.oku("/proc/meminfo")).ozet) or [0])[0]), en)
