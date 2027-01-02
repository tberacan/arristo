"""Oyunum çalışır mı? Kararı iki kaynaktan verir:

1. Are We Anti-Cheat Yet (MIT): hile koruması kullanan oyunlar. Kopyası sistemle gelir, günde bir yenilenir.
2. Steam'in kendi sayfası: oyunun Linux sürümü var mı, Valve SteamOS ve Steam Deck'te denemiş mi.
   Yalnız kullanıcı arama yapınca sorulur, yazdığı ad Steam'e gider.

Bilinmeyen oyuna "çalışır" denmez.
"""
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HAZIR = Path(os.environ.get("ARRISTO_OYUN_LISTESI", "/usr/share/arristo/oyun/hile-korumasi.json"))
ONBELLEK = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "arristo/hile-korumasi.json"
LISTE_ADRESI = "https://raw.githubusercontent.com/AreWeAntiCheatYet/AreWeAntiCheatYet/HEAD/games.json"
STEAM = "https://store.steampowered.com"
GUN = 24 * 3600
# Bunlar Linux'u destekler ama her oyunda yapımcının ayrıca açması gerekir
IZNE_BAGLI = ("Easy Anti-Cheat", "BattlEye")
YESIL, SARI, KIRMIZI = "yesil", "sari", "kirmizi"


@dataclass
class Oyun:
    ad: str
    steam: str = ""          # Steam numarası
    durum: str = ""          # hile koruması listesindeki durum
    koruma: tuple = ()
    yerli: bool = False      # Linux sürümü var
    sart: bool = False       # özel donanım ya da ayar istiyor


@dataclass
class Karar:
    renk: str
    baslik: str
    sebep: str


def sade(metin):
    """Arama anahtarı: küçük harf, aksansız, işaretsiz."""
    metin = unicodedata.normalize("NFKD", metin.replace("ı", "i").replace("İ", "i").replace("™", "").replace("®", "")).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in metin if not unicodedata.combining(c)).replace("'", "")).split())


def kucult(ham):
    """games.json'dan yalnız kullandıklarımız."""
    return [{"ad": g["name"], "durum": g["status"], "koruma": g.get("anticheats") or [], "yerli": bool(g.get("native")),
             "steam": str((g.get("storeIds") or {}).get("steam") or ""),
             "sart": any(str(n[0]).lower().startswith("requires") for n in g.get("notes") or [] if n)}
            for g in ham if g.get("name") and g.get("status")]


def indir(adres, sure=12):
    istek = urllib.request.Request(adres, headers={"User-Agent": "Arristo/1.0 (+https://github.com/tberacan/arristo)", "Accept-Language": "tr"})
    with urllib.request.urlopen(istek, timeout=sure) as y:
        return json.loads(y.read(20_000_000))


def listeyi_yenile():
    """Günde bir. Olmazsa eldeki kalır."""
    try:
        if time.time() - ONBELLEK.stat().st_mtime < GUN:
            return
    except OSError:
        pass
    try:
        yeni = kucult(indir(LISTE_ADRESI))
        if len(yeni) < 500:
            return
        ONBELLEK.parent.mkdir(parents=True, exist_ok=True)
        gecici = ONBELLEK.with_suffix(".yeni")
        gecici.write_text(json.dumps(yeni, ensure_ascii=False), "utf-8")
        gecici.replace(ONBELLEK)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def liste():
    for yol in (ONBELLEK, HAZIR):
        try:
            return [Oyun(x["ad"], x["steam"], x["durum"], tuple(x["koruma"]), x["yerli"], x["sart"]) for x in json.loads(yol.read_text("utf-8"))]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return []


def puan(aranan, ad):
    """Büyük olan daha yakın, 0: ilgisiz."""
    a, b = sade(aranan), sade(ad)
    if not a or not b:
        return 0
    if a == b:
        return 100
    if b.startswith(a + " "):
        return 80
    if f" {a} " in f" {b} ":
        return 60
    kelimeler = b.split()
    return 40 if len(a) >= 3 and all(any(k.startswith(s) for k in kelimeler) for s in a.split()) else 0


def steam_ara(ad):
    veri = indir(f"{STEAM}/api/storesearch/?" + urllib.parse.urlencode({"term": ad, "l": "turkish", "cc": "TR"}))
    return [Oyun(x["name"], str(x["id"]), yerli=bool((x.get("platforms") or {}).get("linux")))
            for x in veri.get("items") or [] if x.get("name") and x.get("id") and x.get("type", "app") == "app"]


def birlestir(aranan, korumalilar, steam, en_cok=12):
    """Aynı oyun iki kaynakta da varsa tek satır. Steam'in sırası korunur, tam uyan en üste çıkar."""
    numara = {o.steam: o for o in korumalilar if o.steam}
    adla = {sade(o.ad): o for o in korumalilar}
    sonuc, gorulen = [], set()
    for i, s in enumerate(steam):
        k = numara.get(s.steam) or adla.get(sade(s.ad))
        if k:
            gorulen.add(k.ad)
            s = Oyun(s.ad, s.steam, k.durum, k.koruma, s.yerli or k.yerli, k.sart)
        sonuc.append((puan(aranan, s.ad) or 30, -i, s))
    for k in korumalilar:
        if k.ad not in gorulen and (p := puan(aranan, k.ad)):
            sonuc.append((p, 1, k))
    sonuc.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [s for _, _, s in sonuc[:en_cok]]


def uyumluluk(steam_no):
    """(SteamOS, Steam Deck) sonucu. 0: denenmemiş. Yanıt yoksa None."""
    if not steam_no.isdigit():
        return None
    try:
        r = indir(f"{STEAM}/saleaction/ajaxgetdeckappcompatibilityreport?nAppID={steam_no}").get("results")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(r, dict):
        return 0, 0
    return int(r.get("steamos_resolved_category") or 0), int(r.get("resolved_category") or 0)


def karar(oyun, uyum):
    """uyum: uyumluluk() sonucu"""
    koruma = ", ".join(oyun.koruma) or "hile koruması"
    acilabilir = next((k for k in IZNE_BAGLI if k in oyun.koruma), "")
    if acilabilir and oyun.durum in ("Denied", "Broken"):
        return Karar(KIRMIZI, "Çalışmaz" if oyun.durum == "Denied" else "Büyük ihtimalle çalışmaz",
                     f"{acilabilir} Linux'u destekliyor ama yapımcı bu oyunda "
                     + ("açmak istemiyor." if oyun.durum == "Denied" else "açmamış. Tek kişilik bölümü varsa o kısım açılabilir."))
    if oyun.durum == "Denied":
        return Karar(KIRMIZI, "Çalışmaz", f"Yapımcı Linux'a izin vermiyor ({koruma}). Bunu aşmanın yolu yok, denersen hesabın kapanabilir.")
    if oyun.durum == "Broken":
        return Karar(KIRMIZI, "Büyük ihtimalle çalışmaz", f"Hile koruması ({koruma}) Linux'ta çalışmıyor. Tek kişilik bölümü varsa o kısım açılabilir.")
    if oyun.durum == "Planned":
        return Karar(KIRMIZI, "Şimdilik çalışmaz", "Linux desteği duyurulmuş ama daha gelmemiş.")
    if oyun.durum == "Running" and oyun.sart:
        return Karar(SARI, "Özel ayarla çalışabilir", "Linux desteği yeni geldi, deneme aşamasında. BIOS'ta Secure Boot ve TPM 2.0 gibi "
                     "güvenlik ayarları istiyor. Arristo'da daha denenmedi.")
    os_, deck = uyum or (0, 0)
    if os_ == 1 or (os_ == 0 and deck == 1):
        return Karar(KIRMIZI, "Büyük ihtimalle çalışmaz", "Valve denemiş ve Linux'ta desteklenmediğini yazmış.")
    if oyun.durum == "Running":
        return Karar(SARI, "Çalışıyor ama garantisi yok", f"Oyuncular çalıştığını bildirmiş. Yapımcı resmen desteklemiyor, bir güncelleme ({koruma}) bozabilir.")
    if oyun.yerli:
        return Karar(YESIL, "Çalışır", "Oyunun kendi Linux sürümü var.")
    if os_ == 2 or deck in (2, 3):
        return Karar(YESIL, "Çalışır", "Valve bu oyunu Linux'ta denemiş ve çalıştığını onaylamış." if os_ == 2 or deck == 3 else
                     "Valve denemiş, çalışıyor. Küçük bir ayar ya da klavye gerekebilir.")
    if oyun.durum == "Supported":
        return Karar(YESIL, "Çalışır", f"Hile koruması ({koruma}) Linux'u destekliyor.")
    if uyum is None and oyun.steam:
        return Karar(SARI, "Şu an bakılamadı", "Steam yanıt vermedi. İnternetini kontrol edip yeniden dene.")
    return Karar(SARI, "Bilinmiyor", "Valve daha denememiş. Hikâyeli oyunların çoğu Proton ile açılır ama bu oyun için söz veremem.")


def dayanaklar(oyun, uyum):
    """Kararın dayandığı üç bilgi: (başlık, sonuç, renk). Renk "" ise nötr."""
    bagli = any(k in oyun.koruma for k in IZNE_BAGLI)
    koruma = {"Denied": ("Yapımcı açmıyor" if bagli else "İzin vermiyor", KIRMIZI),
              "Broken": ("Yapımcı açmamış" if bagli else "Linux'ta çalışmıyor", KIRMIZI), "Planned": ("Destek gelmemiş", KIRMIZI),
              "Running": ("Özel ayar istiyor", SARI) if oyun.sart else ("Garantisi yok", SARI), "Supported": ("Destekliyor", YESIL)
              }.get(oyun.durum, ("Bilinen engel yok", ""))
    os_, deck = uyum or (0, 0)
    if uyum is None:
        valve = ("Bakılamadı" if oyun.steam else "Bilgi yok", "")
    elif os_ == 2 or deck in (2, 3):
        valve = ("Denedi, çalışıyor", YESIL) if os_ != 1 else ("Desteklenmiyor", KIRMIZI)
    else:
        valve = ("Desteklenmiyor", KIRMIZI) if 1 in (os_, deck) else ("Denememiş", "")
    return (("Hile koruması", *koruma), ("Valve", *valve), ("Linux sürümü", *(("Var", YESIL) if oyun.yerli else ("Yok", ""))))


def ara(aranan):
    """(oyunlar, Steam'e ulaşıldı mı)"""
    try:
        steam, oldu = steam_ara(aranan), True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        steam, oldu = [], False
    return birlestir(aranan, liste(), steam), oldu
