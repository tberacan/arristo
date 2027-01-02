"""Oyunun ayrıntıları: hangi ayarla nasıl çalışıyor, nerede sorun çıkıyor.

Veri oyuncuların ProtonDB'ye bıraktığı işaretlerden sayılır (ayrinti.json, ODbL), yazdıkları yorumlar alınmaz.
Sayılar "bu ayarı kullananlarda böyle olmuş" der, ayarın sebep olduğunu söylemez. Cümleler de öyle yazılır.
"""
import re
from dataclasses import dataclass

EN_AZ = 5           # bundan az oyuncudan sonuç çıkarılmaz
YESIL, SARI, KIRMIZI = "yesil", "sari", "kirmizi"

# kimlik: (başlatma seçeneklerinde aranan, Steam'e yapıştırılacak, adı, ne işe yaradığı)
AYARLAR = {
    "dx11": (r"(?<!\S)(-{1,2}(use-)?(d3d11|dx11)|-force-d3d11)(?!\S)", "", "DirectX 11 ile açmak", "DirectX 12'de takılma ya da çökme varsa denenir."),
    "vulkan": (r"(?<!\S)-{1,2}(force-)?vulkan(?!\S)", "", "Vulkan ile açmak", "Kare hızı düşükse denenir."),
    "baslatici": (r"(?<!\S)-{1,2}(launcher-skip|skip-?launcher|nolauncher)(?!\S)", "", "Başlatıcı penceresini atlamak", "Oyun kendi başlatıcısında takılıyorsa işe yarar."),
    "wined3d": (r"PROTON_USE_WINED3D(11)?=1", "PROTON_USE_WINED3D=1 %command%", "Eski çizim yöntemi", "Eski oyunlarda siyah ekranı çözebilir. Yeni oyunları yavaşlatır."),
    "wayland": (r"PROTON_ENABLE_WAYLAND=1", "PROTON_ENABLE_WAYLAND=1 %command%", "Wayland ile açmak", "Görüntü daha düzgün akabilir. Steam'in oyun içi penceresi çalışmayabilir."),
    "dlss": (r"PROTON_(ENABLE_NVAPI|FORCE_NVAPI)=1", "PROTON_ENABLE_NVAPI=1 %command%", "DLSS'yi açmak", "NVIDIA kartta, oyunun ayarlarında DLSS görünmüyorsa."),
    "hdr": (r"(PROTON_ENABLE_HDR|DXVK_HDR|ENABLE_HDR_WSI)=1", "PROTON_ENABLE_WAYLAND=1 PROTON_ENABLE_HDR=1 %command%", "HDR'yi açmak", "Ekranın HDR destekliyorsa."),
    "esync": (r"PROTON_NO_[EF]SYNC=1", "PROTON_NO_ESYNC=1 PROTON_NO_FSYNC=1 %command%", "Hızlı eşitlemeyi kapatmak", "Donma ve çökmelerde denenir, biraz yavaşlatabilir."),
    "deck": (r"(?i)STEAMDECK=1", "SteamDeck=1 %command%", "Steam Deck gibi tanıtmak", "Bazı oyunlar Steam Deck görünce kendini Linux'a göre ayarlar."),
    "kaplama": (r'LD_PRELOAD=(""|\'\'|(?=\s))', 'LD_PRELOAD="" %command%', "Steam'in oyun içi penceresini ayırmak", "Yarım saat sonra takılmaya başlayan oyunlarda denenir."),
    "ses": (r"PULSE_LATENCY_MSEC=\d+", "PULSE_LATENCY_MSEC=60 %command%", "Ses gecikmesini artırmak", "Ses cızırdıyorsa."),
    "gamescope": (r"(?<!\S)gamescope(?!\S)", "gamescope -f -- %command%", "Oyunu kendi ekranında açmak", "Tam ekran ya da çözünürlük sorunlarında kullanılmış."),
}
EKLENEN = ("dx11", "vulkan", "baslatici")   # oyundan oyuna değişir, en çok yazılanı gösterilir
SURUMLER = {"official": "Steam'in kendi Proton'u", "experimental": "Proton Experimental", "ge": "GE-Proton", "native": "Oyunun Linux sürümü"}
SORUNLAR = {"performanceFaults": ("yavas", "Kare düşmesi ya da takılma"), "stabilityFaults": ("cokme", "Çökme ya da donma"),
            "graphicalFaults": ("goruntu", "Görüntü bozukluğu"), "windowingFaults": ("pencere", "Tam ekran ve pencere sorunu"),
            "inputFaults": ("kol", "Oyun kolu ya da fare sorunu"), "audioFaults": ("ses", "Ses sorunu"), "saveGameFaults": ("kayit", "Kayıt dosyası sorunu")}


def _oran(evet, hepsi):
    return [hepsi, round(100 * evet / hepsi)]


class Sayac:
    """Bir oyunun bildirimleri tek tek eklenir."""
    def __init__(self):
        self.n = self.oynanan = 0
        self.hazir, self.online = [0, 0], [0, 0]     # [evet, hepsi]
        self.surum, self.ayar, self.sorun, self.bayrak = {}, {}, {}, {}

    def ekle(self, r):
        iyi = r.get("verdict") == "yes"
        self.n += 1
        secenek = r.get("launchOptions") or ""
        # Hiç ayar yapmayanlar ile önce ayarsız deneyip sonra ayar yapanlar birlikte sayılır
        ellenmemis = r.get("variant") in ("official", "native") and not secenek.strip() and not any((r.get("customizationsUsed") or {}).values())
        if ellenmemis or (r.get("triedOob") == "yes" and r.get("verdictOob") in ("yes", "no")):
            self.hazir[1] += 1
            self.hazir[0] += iyi if ellenmemis else r["verdictOob"] == "yes"
        kullanilan = [(self.surum, r.get("variant"))] if r.get("variant") in SURUMLER else []
        kullanilan += [(self.ayar, k) for k, (desen, *_ek) in AYARLAR.items() if re.search(desen, secenek)]
        for nerede, ne in kullanilan:
            s = nerede.setdefault(ne, [0, 0])
            s[0], s[1] = s[0] + iyi, s[1] + 1
        for k in EKLENEN:
            if m := re.search(AYARLAR[k][0], secenek):
                b = self.bayrak.setdefault(k, {})
                b[m.group()] = b.get(m.group(), 0) + 1
        if r.get("startsPlay") == "yes":
            self.oynanan += 1
            for alan, (kisa, _ad) in SORUNLAR.items():
                self.sorun[kisa] = self.sorun.get(kisa, 0) + (r.get(alan) == "yes")
        if r.get("onlineMultiplayerAttempted") == "yes" and r.get("onlineMultiplayerPlayed") in ("yes", "no"):
            self.online[1] += 1
            self.online[0] += r["onlineMultiplayerPlayed"] == "yes" and r.get("onlineMultiplayerAppraisal") not in ("awful", "weak")

    def ozet(self):
        s = {"n": self.n}
        for ad, (evet, hepsi) in (("hazir", self.hazir), ("online", self.online)):
            if hepsi >= EN_AZ:
                s[ad] = _oran(evet, hepsi)
        for ad, kaynak in (("surum", self.surum), ("ayar", self.ayar)):
            if k := {x: _oran(*v) for x, v in kaynak.items() if v[1] >= EN_AZ}:
                s[ad] = k
        if b := {k: max(v, key=v.get) for k, v in self.bayrak.items() if k in s.get("ayar", {})}:
            s["bayrak"] = b
        if self.oynanan >= EN_AZ:
            s["sorun"] = {k: round(100 * v / self.oynanan) for k, v in self.sorun.items() if v}
        return s


def gecerli(veri):
    for no, k in veri.items():
        int(no), int(k["n"])
        for ad in ("hazir", "online"):
            if ad in k:
                n, y = k[ad]
                int(n) + int(y)
        for ad in ("surum", "ayar"):
            for n, y in (k.get(ad) or {}).values():
                int(n) + int(y)
        sum(int(y) for y in (k.get("sorun") or {}).values())
        if not all(re.fullmatch(r"[-a-zA-Z0-9]{2,24}", x) for x in (k.get("bayrak") or {}).values()):
            return False
    return len(veri) > 1000


# --- Cümleler

@dataclass
class Satir:
    baslik: str
    aciklama: str
    deger: str = ""
    renk: str = ""
    kopya: str = ""      # Steam'in başlatma seçeneklerine yapıştırılacak


def renk(yuzde):
    return YESIL if yuzde >= 85 else SARI if yuzde >= 60 else KIRMIZI


def _surum_satiri(kimlik, n, y):
    nasil = {"official": "Steam'de bir şey seçmezsen bu kullanılır.", "native": "Ayrıca bir şey gerekmez."}.get(
        kimlik, "Steam'de oyuna sağ tıkla: Özellikler › Uyumluluk.")
    return Satir(SURUMLER[kimlik], f"Bununla deneyen {n} oyuncunun kaçında çalıştığı. {nasil}", f"%{y}", renk(y))


def nasil_calisir(k):
    """(tek cümle, [Satir]). En iyi sonuç veren önce."""
    surum = k.get("surum") or {}
    normal = surum.get("official") or surum.get("experimental")
    en_iyi = max(surum.items(), key=lambda x: (x[1][1], x[1][0]), default=None)
    hazir = k.get("hazir")
    if hazir and hazir[1] >= 85:
        soz = f"Ayar yapmadan açılıyor: deneyen {hazir[0]} oyuncunun %{hazir[1]} kadarında kurup oynamak yetmiş."
    elif en_iyi and normal and en_iyi[0] == "ge" and en_iyi[1][1] >= normal[1] + 10 and en_iyi[1][0] >= 10:
        soz = "GE-Proton seçince daha çok kişide çalışmış. Steam'in kendi Proton'uyla açılmazsa önce onu dene."
    elif hazir and hazir[1] < 60:
        soz = f"Çoğu oyuncu bir ayar yapmış: ayarsız deneyen {hazir[0]} oyuncunun yalnız %{hazir[1]} kadarında sorunsuz açılmış."
    elif hazir:
        soz = f"Ayarsız deneyen {hazir[0]} oyuncunun %{hazir[1]} kadarında açılmış. Açılmazsa aşağıdakileri sırayla dene."
    elif en_iyi:
        soz = f"En çok kişide çalışan yol: {SURUMLER[en_iyi[0]]}."
    else:
        soz = "Hangi ayarla daha iyi çalıştığını söyleyecek kadar oyuncu yazmamış."
    return soz, [_surum_satiri(x, n, y) for x, (n, y) in sorted(surum.items(), key=lambda x: (-x[1][1], -x[1][0]))]


def ayarlar(k, en_cok=5):
    """Oyuncuların kullandığı ayarlar, çok kullanılan önce."""
    sira = sorted((k.get("ayar") or {}).items(), key=lambda x: -x[1][0])[:en_cok]
    return [Satir(AYARLAR[x][2], f"{AYARLAR[x][3]} {n} oyuncu kullanmış.", f"%{y}", renk(y),
                  AYARLAR[x][1] or (f"%command% {k['bayrak'][x]}" if x in k.get("bayrak", {}) else "")) for x, (n, y) in sira if x in AYARLAR]


def sorunlar(k, esik=8):
    """Oynayabilen her 100 oyuncudan en az 8'inin yaşadıkları."""
    if "sorun" not in k:
        return None
    adlar = dict(SORUNLAR.values())
    return [Satir(adlar[x], f"Oynayan her 100 kişiden {y} kadarı yaşamış.", f"%{y}", KIRMIZI if y >= 30 else SARI)
            for x, y in sorted(k["sorun"].items(), key=lambda s: -s[1]) if y >= esik and x in adlar]


def online(k):
    if "online" not in k:
        return None
    n, y = k["online"]
    return Satir("Online oynamak", f"Deneyen {n} oyuncudan.", f"%{y}", renk(y))
