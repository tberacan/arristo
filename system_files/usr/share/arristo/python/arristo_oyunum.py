"""Oyunum çalışır mı? Kararı iki kaynaktan verir:

1. Are We Anti-Cheat Yet (MIT): hile koruması kullanan oyunlar. Kopyası sistemle gelir, günde bir yenilenir.
2. Steam'in kendi sayfası: oyunun Linux sürümü var mı, Valve SteamOS ve Steam Deck'te denemiş mi.
   Yalnız kullanıcı arama yapınca sorulur, yazdığı ad Steam'e gider.

3. ProtonDB'nin açık verisi (ODbL): son 18 ayda oyuncuların yüzde kaçında çalışmış. Özeti sistemle gelir.

Yapımcının kendi denedikleri denenenler.json'dadır, karara karışmaz, altta küçük yazıyla durur.
Bilinmeyen oyuna "çalışır" denmez.
"""
import functools
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import arristo_ayrinti

HAZIR = Path(os.environ.get("ARRISTO_OYUN_LISTESI", "/usr/share/arristo/oyun/hile-korumasi.json"))
ONBELLEK = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "arristo/oyun"
# Her gece GitHub'da yenilenir (.github/workflows/oyun-verisi.yml), bilgisayar günde bir bakar
GUNCEL = "https://raw.githubusercontent.com/tberacan/arristo/oyun-verisi/"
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
    bildirim: int = 0        # oyuncu bildirimi sayısı
    yuzde: int = 0           # kaçında çalışmış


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


def gecerli(ad, veri):
    """İnen dosya beklediğimiz biçimde mi? Bozuk ya da boş veri eldekinin yerine geçmesin."""
    try:
        if ad == "hile-korumasi.json":
            return len([Oyun(x["ad"], x["steam"], x["durum"], tuple(x["koruma"]), x["yerli"], x["sart"]) for x in veri]) > 500
        if ad == "donanim.json":
            return len([int(no) + sum(int(n) + int(y) for n, y in k.values()) for no, k in veri.items()]) > 1000
        if ad == "ayrinti.json":
            return arristo_ayrinti.gecerli(veri)
        if ad == "protondb.json":
            return len([int(no) + int(n) + int(y) + len(a) for no, a, n, y in veri["oyunlar"]]) > 2000
        return all(str(k).isdigit() and isinstance(v, str) and len(v) < 200 for k, v in veri.items())
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def yenile():
    """Günde bir. Olmazsa eldeki kalır. Yenilik geldiyse True."""
    isaret, geldi = ONBELLEK / "bakildi", False
    try:
        if time.time() - isaret.stat().st_mtime < GUN:
            return False
    except OSError:
        pass
    for ad in ("hile-korumasi.json", "protondb.json", "donanim.json", "ayrinti.json", "denenenler.json"):
        try:
            veri = indir(GUNCEL + ad, 30)
            if not gecerli(ad, veri):
                continue
            ONBELLEK.mkdir(parents=True, exist_ok=True)
            gecici = ONBELLEK / (ad + ".yeni")
            gecici.write_text(json.dumps(veri, ensure_ascii=False), "utf-8")
            gecici.replace(ONBELLEK / ad)
            geldi = True
        except (OSError, ValueError):
            continue
    if geldi:
        isaret.touch()
        _veri.cache_clear()
        oyuncular.cache_clear()
        katalog_sirasi.cache_clear()
    return geldi


def liste():
    return [Oyun(x["ad"], x["steam"], x["durum"], tuple(x["koruma"]), x["yerli"], x["sart"]) for x in _veri("hile-korumasi.json") or []]


@functools.cache
def _veri(ad):
    """İnternetten gelen varsa o, yoksa sistemle gelen."""
    for klasor in (ONBELLEK, HAZIR.parent):
        try:
            veri = json.loads((klasor / ad).read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if gecerli(ad, veri):
            return veri
    return {}


@functools.cache
def oyuncular():
    """Steam numarası -> (ad, bildirim, yüzde)"""
    return {str(no): (ad, n, y) for no, ad, n, y in _veri("protondb.json").get("oyunlar") or []}


def ayni_kart(oyun, kart, marka):
    """Aynı ekran kartıyla, az bildirim varsa aynı markayla: (ne, bildirim, yüzde) ya da None."""
    k = _veri("donanim.json").get(oyun.steam) or {}
    for anahtar, ne in ((kart, "Aynı ekran kartını kullanan"), (marka, {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}.get(marka, "") + " kart kullanan")):
        n, y = k.get(anahtar, (0, 0)) if anahtar else (0, 0)
        if n >= 5:
            return ne, n, y
    return None


def ayrinti(oyun):
    return _veri("ayrinti.json").get(oyun.steam) or {}


def gereksinimler(steam_no):
    """Steam'deki (en az, önerilen) yazıları. Yanıt yoksa boş."""
    try:
        v = indir(f"{STEAM}/api/appdetails?appids={steam_no}&l=english")[steam_no]["data"].get("pc_requirements") or {}
        return v.get("minimum") or "", v.get("recommended") or ""
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "", ""


def denendi(oyun):
    """Yapımcı denediyse kısa notu."""
    return _veri("denenenler.json").get(oyun.steam, "")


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


# Steam bunları da oyun gibi listeler
OYUN_DEGIL = re.compile(r"\b(soundtrack|ost|art ?book|bonus content|wallpapers?|season pass|dlc|redmod|demo|trailer)\b", re.I)


def steam_ara(ad):
    veri = indir(f"{STEAM}/api/storesearch/?" + urllib.parse.urlencode({"term": ad, "l": "turkish", "cc": "TR"}))
    return [Oyun(x["name"], str(x["id"]), yerli=bool((x.get("platforms") or {}).get("linux")))
            for x in veri.get("items") or [] if x.get("name") and x.get("id") and x.get("type", "app") == "app" and not OYUN_DEGIL.search(x["name"])]


def birlestir(aranan, korumalilar, steam, en_cok=12):
    """Aynı oyun iki kaynakta da varsa tek satır. Tam uyan en üstte, eşitlikte oynanmış oyun çıkmamış olandan önce gelir."""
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
    if not steam:   # Steam'e ulaşılamadı: adı oyuncu bildirimlerinde de ara, çok bildirilen önce
        var = {x.steam for _, _, x in sonuc if x.steam}
        sonuc += [(p, n / 1e6, Oyun(ad, no)) for no, (ad, n, _y) in oyuncular().items() if no not in var and (p := puan(aranan, ad))]
    for _, _, s in sonuc:
        _ad, s.bildirim, s.yuzde = oyuncular().get(s.steam, ("", 0, 0))
    sonuc.sort(key=lambda x: (x[0], x[2].bildirim >= 5, x[1]), reverse=True)
    tek = {}
    for _, _, s in sonuc:
        ad = sade(s.ad)
        if ad not in tek or (s.steam and not tek[ad].steam):
            tek[ad] = s   # yerini korur, Steam numarası olan kalır
    return list(tek.values())[:en_cok]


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
    if oyun.durum in ("Denied", "Broken") and oyun.bildirim >= 20 and oyun.yuzde >= 60:
        # Örnek GTA V: online'ı kapalı, hikâyesi oynanıyor
        return Karar(SARI, "Online'ı çalışmaz", f"Hile koruması ({koruma}) online oyunu engelliyor. Tek kişilik bölümü açılabilir: "
                     f"bildirim yapan {oyun.bildirim} oyuncunun %{oyun.yuzde} kadarında oyun çalışmış.")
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
    oyuncu = f"Bildirim yapan {oyun.bildirim} oyuncunun %{oyun.yuzde}"
    if os_ == 1 or (os_ == 0 and deck == 1):
        if oyun.bildirim >= 10 and oyun.yuzde >= 85 and not oyun.durum:
            return Karar(SARI, "Çalışabilir", f"Valve desteklemiyor ama {oyuncu[0].lower() + oyuncu[1:]} kadarında çalışmış.")
        return Karar(KIRMIZI, "Büyük ihtimalle çalışmaz", "Valve denemiş ve Linux'ta desteklenmediğini yazmış.")
    if oyun.durum == "Running":
        return Karar(SARI, "Çalışıyor ama garantisi yok", f"Oyuncular çalıştığını bildirmiş. Yapımcı resmen desteklemiyor, bir güncelleme ({koruma}) bozabilir.")
    valve = os_ == 2 or deck in (2, 3)
    if oyun.bildirim >= 10 and oyun.yuzde < 55:
        return Karar(SARI if valve or oyun.yerli else KIRMIZI, "Sorun çıkabilir" if valve or oyun.yerli else "Büyük ihtimalle çalışmaz",
                     f"{oyuncu} kadarında çalışmış, kalanında sorun çıkmış.")
    if oyun.yerli:
        return Karar(YESIL, "Çalışır", "Oyunun kendi Linux sürümü var.")
    if valve:
        return Karar(YESIL, "Çalışır", "Valve bu oyunu Linux'ta denemiş ve çalıştığını onaylamış." if os_ == 2 or deck == 3 else
                     "Valve denemiş, çalışıyor. Küçük bir ayar ya da klavye gerekebilir.")
    if oyun.durum == "Supported":
        return Karar(YESIL, "Çalışır", f"Hile koruması ({koruma}) Linux'u destekliyor.")
    if oyun.bildirim >= 5 and oyun.yuzde >= 55:
        return Karar(YESIL if oyun.yuzde >= 85 else SARI, "Çalışır" if oyun.yuzde >= 85 else "Çoğunlukla çalışır", f"{oyuncu} kadarında çalışmış.")
    if uyum is None and oyun.steam:
        return Karar(SARI, "Şu an bakılamadı", "Steam yanıt vermedi. İnternetini kontrol edip yeniden dene.")
    return Karar(SARI, "Bilinmiyor", "Ne Valve ne de yeterince oyuncu denemiş. Hikâyeli oyunların çoğu Proton ile açılır ama bu oyun için söz veremem.")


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
    oyuncu = (f"%{oyun.yuzde} çalışıyor", YESIL if oyun.yuzde >= 85 else SARI if oyun.yuzde >= 55 else KIRMIZI) if oyun.bildirim >= 5 else ("Bilgi az", "")
    return (("Hile koruması", *koruma), ("Valve", *valve), ("Oyuncular", *oyuncu))


# --- Katalog: kapaklar Steam'den kullanıcının bilgisayarına iner, Arristo'yla dağıtılmaz

STEAM_BILGI = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json="
STEAM_RESIM = "https://shared.akamai.steamstatic.com/store_item_assets/"
SAYFA = 36
YETISKIN = {3, 4}   # Steam'in "yalnız yetişkin" ve "çıplaklık" işaretleri
# Steam'de olmayan ama herkesin sorduğu oyunlar: kapakları Microsoft Store'daki sayfalarından gelir, gelmezse adı yazar
STEAM_DISI = {"Valorant": "9NKCCHCFTHV2", "League of Legends": "9PB301R051CQ", "Fortnite": "BT5P2X999VH2", "Roblox": "BQ1TN1T79V9K"}
MAGAZA = "https://displaycatalog.mp.microsoft.com/v7.0/products?market=US&languages=en-us&bigIds="
MAGAZA_RESIM = "https://store-images.s-microsoft.com/image/"
KAPAK_SINIRI = 100 * 1000 ** 2   # bayt, aşılınca en uzun süredir bakılmayan silinir
KAPAK_OMRU = 30 * GUN


@functools.cache
def katalog_sirasi():
    """Steam numaraları, en çok bildirim yapılan önce."""
    return [no for no, (ad, _n, _y) in sorted(oyuncular().items(), key=lambda x: -x[1][1]) if not OYUN_DEGIL.search(ad)]


def coz_steam(yanit):
    """{numara: (ad, kapak adresi, yerli, (SteamOS, Deck))}. Satılmayan ve yetişkin içerik atlanır."""
    sonuc = {}
    for x in (yanit.get("response") or {}).get("store_items") or []:
        varlik, platform = x.get("assets") or {}, x.get("platforms") or {}
        if x.get("success") != 1 or not x.get("visible") or x.get("type") != 0 or YETISKIN & set(x.get("content_descriptorids") or []):
            continue
        bicim, kapak = varlik.get("asset_url_format") or "", varlik.get("library_capsule") or ""
        adres = STEAM_RESIM + bicim.replace("${FILENAME}", kapak) if bicim and kapak else ""
        sonuc[str(x["appid"])] = (x["name"], adres, bool(platform.get("steamos_linux")),
                                  (int(platform.get("steam_os_compat_category") or 0), int(platform.get("steam_deck_compat_category") or 0)))
    return sonuc


def magaza_kapaklari():
    """{mağaza numarası: kapak adresi}"""
    sonuc = {}
    try:
        for u in indir(MAGAZA + ",".join(STEAM_DISI.values())).get("Products") or []:
            resimler = [r for x in u.get("LocalizedProperties") or [] for r in x.get("Images") or [] if r.get("ImagePurpose") == "Poster"]
            adres = "https:" + resimler[0]["Uri"] if resimler else ""
            if adres.startswith(MAGAZA_RESIM):
                sonuc[u["ProductId"]] = adres + "?w=300&h=450&q=90&format=jpg"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return sonuc


def katalog(sayfa):
    """[(oyun, uyum, kapak adresi)]. İnternet yoksa eldeki bilgiyle, kapaksız."""
    numaralar = katalog_sirasi()[sayfa * SAYFA:(sayfa + 1) * SAYFA]
    if not numaralar:
        return []
    soru = {"ids": [{"appid": int(n)} for n in numaralar], "context": {"language": "turkish", "country_code": "TR"},
            "data_request": {"include_assets": True, "include_platforms": True}}
    try:
        steam = coz_steam(indir(STEAM_BILGI + urllib.parse.quote(json.dumps(soru))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        steam = {n: (oyuncular()[n][0], "", False, None) for n in numaralar}
    koruma = {x.steam: x for x in liste() if x.steam}
    sonuc = []
    for n in numaralar:
        if n in steam:
            ad, kapak, yerli, uyum = steam[n]
            k, (_ad, bildirim, yuzde) = koruma.get(n, Oyun(ad)), oyuncular()[n]
            sonuc.append((Oyun(ad, n, k.durum, k.koruma, yerli or k.yerli, k.sart, bildirim, yuzde), uyum, kapak))
    if sayfa == 0:
        kapaklar = magaza_kapaklari()
        sonuc[4:4] = [(x, None, kapaklar.get(STEAM_DISI[x.ad], "")) for x in liste() if x.ad in STEAM_DISI]
    return sonuc


def kapak_indir(numara, adres):
    """Kapağın yerel yolu, yoksa None. Ayda bir yenilenir."""
    if not re.fullmatch(r"[0-9A-Z]{1,14}", numara) or not adres.startswith((STEAM_RESIM, MAGAZA_RESIM)):
        return None
    yol = ONBELLEK / "kapak" / f"{numara}.jpg"
    try:
        if time.time() - yol.stat().st_mtime < KAPAK_OMRU:
            os.utime(yol, (time.time(), yol.stat().st_mtime))   # son bakılan an, silme sırası buna göre
            return yol
    except OSError:
        pass
    try:
        istek = urllib.request.Request(adres, headers={"User-Agent": "Arristo/1.0"})
        with urllib.request.urlopen(istek, timeout=15) as y:
            veri = y.read(3_000_000)
        if veri.startswith((b"\xff\xd8", b"\x89PNG")):
            yol.parent.mkdir(parents=True, exist_ok=True)
            gecici = yol.with_suffix(".yeni")
            gecici.write_bytes(veri)
            gecici.replace(yol)
    except OSError:
        pass
    return yol if yol.is_file() else None   # yenisi inmediyse eskisi dursun


def kapak_temizle():
    """Görseller sınırsız birikmesin: bir aydır bakılmayan ve sınırı aşanlar silinir."""
    toplam, dosyalar = 0, []
    try:
        for f in (ONBELLEK / "kapak").iterdir():
            dosyalar.append((f.stat().st_atime, f.stat().st_size, f))
    except OSError:
        return
    for son, boyut, f in sorted(dosyalar, key=lambda x: -x[0]):
        toplam += boyut
        if toplam > KAPAK_SINIRI or time.time() - son > KAPAK_OMRU:
            f.unlink(missing_ok=True)


KISA_ADLAR = {"gta": "grand theft auto", "gta 5": "grand theft auto v", "gta v": "grand theft auto v", "gta 4": "grand theft auto iv", "lol": "league of legends",
              "cs2": "counter-strike 2", "cs 2": "counter-strike 2", "csgo": "counter-strike 2", "cod": "call of duty", "rdr2": "red dead redemption 2",
              "rdr 2": "red dead redemption 2", "pubg": "pubg battlegrounds", "r6": "rainbow six siege", "bg3": "baldur's gate 3", "tf2": "team fortress 2"}


def ara(aranan):
    """(oyunlar, Steam'e ulaşıldı mı)"""
    aranan = KISA_ADLAR.get(sade(aranan), aranan)
    try:
        steam, oldu = steam_ara(aranan), True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        steam, oldu = [], False
    return birlestir(aranan, liste(), steam), oldu
