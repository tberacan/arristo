"""Arristo Kurucu'nun işi yapan bölümü. Pencere kodu burada yoktur.

Güvenlik ilkeleri:
- Dosyadan okunan her ad, yol ve metin güvenilmez kabul edilir.
- Hiçbir komut kabuk üzerinden çalıştırılmaz, hepsi liste olarak verilir.
- Kaldırırken kayıttaki yollara değil, kimlikten yeniden hesaplanan yollara bakılır.
"""
import contextlib
import dataclasses
import datetime
import hashlib
import fcntl
import gzip
import json
import lzma
import os
import platform
import pty
import re
import select
import shlex
import shutil
import signal
import stat
import struct
import subprocess
import tempfile
import threading
import time
import unicodedata
import zlib
from pathlib import Path
from urllib.parse import urlsplit

from gi.repository import Gio, GLib

VARSAYILAN_SIMGE = "/usr/share/arristo/kurucu/program.svg"
FLATHUB = "/etc/flatpak/remotes.d/flathub.flatpakrepo"
KIMLIK = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
FLATPAK_KIMLIK = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}")
SIMGE_SINIRI = 4 * 1024 * 1024
SIMGE_UZANTILARI = ("png", "svg", "ico")


class Hata(Exception):
    """Kullanıcıya olduğu gibi gösterilebilecek, sade Türkçe hata."""


class Iptal(Exception):
    """Kullanıcı vazgeçti."""


# ---------------------------------------------------------------- yerler

def veri():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def kok():
    return veri() / "arristo"


def program_yolu(kimlik):
    return kok() / "programlar" / f"{kimlik}.AppImage"


def onek_yolu(kimlik):
    return kok() / "windows" / kimlik


def masaustu_yolu(kimlik):
    return veri() / "applications" / f"arristo-{kimlik}.desktop"


def simge_yolu(kimlik, uzanti):
    return kok() / "simgeler" / f"{kimlik}.{uzanti}"


def onbellek():
    yol = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "arristo/kurucu"
    yol.mkdir(parents=True, exist_ok=True)
    return yol


def gecici_sil(yol):
    """Arşivden çıkardığımız geçici kopyayı siler, kullanıcının dosyalarına dokunmaz."""
    ust = Path(yol).parent
    if ust.parent == onbellek() and ust.name.startswith("arsiv-") and not ust.is_symlink():
        shutil.rmtree(ust, ignore_errors=True)


def onbellek_temizle():
    """Yarıda bırakılmış işlerden kalan bir günden eski geçici klasörleri siler."""
    for ust in onbellek().iterdir():
        with contextlib.suppress(OSError):
            if ust.name.startswith(("arsiv-", "icerik-")) and not ust.is_symlink() \
                    and ust.lstat().st_mtime < time.time() - 86400:
                shutil.rmtree(ust, ignore_errors=True)


# ---------------------------------------------------------------- metin

def temiz(metin, sinir=60):
    """Dosyadan gelen adı ekranda güvenle gösterilecek hale getirir."""
    metin = "".join(" " if unicodedata.category(h)[0] in "CZ" else h for h in str(metin or ""))
    metin = " ".join(metin.split())
    return metin if len(metin) <= sinir else metin[: sinir - 1].rstrip() + "…"


def slug(metin):
    metin = str(metin).translate(str.maketrans("ığüşöçİĞÜŞÖÇ", "igusocIGUSOC"))
    metin = unicodedata.normalize("NFKD", metin).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", metin).strip("-")[:48].strip("-") or "program"


UZANTI = re.compile(
    r"\.(appimage|flatpakref|flatpak|exe|msi|deb|rpm|run|sh|zip|tgz|txz|tbz2?|7z|rar"
    r"|tar(\.[a-z0-9]+)?|gz|xz)$", re.I)
GEREKSIZ = {
    "stable", "current", "latest", "release", "linux", "linux64", "linux32", "gnu", "musl", "win",
    "win32", "win64", "windows", "macos", "x64", "x86", "64", "32", "64bit", "32bit", "bit", "amd64",
    "i386", "i686", "arm64", "aarch64", "noarch", "all", "any", "setup", "installer", "install",
    "kurulum", "portable", "full", "offline", "online", "final", "beta", "alpha", "nightly", "el8",
    "el9", "ubuntu", "debian", "fedora", "bin", "user", "desktop", "appimage",
}


def ad_turet(dosya_adi):
    """'google-chrome-stable_current_amd64.deb' -> 'Google Chrome'."""
    kok_ad = UZANTI.sub("", os.path.basename(str(dosya_adi)))
    kok_ad = re.sub(r"\s*\(\d+\)$", "", kok_ad)  # tarayıcının eklediği (1)
    kok_ad = re.sub(r"x86[_-]64", " ", kok_ad, flags=re.I)
    kok_ad = re.sub(r"([a-zçğıöşü])([A-ZÇĞİÖŞÜ])", r"\1 \2", kok_ad)
    kok_ad = re.sub(r"(?<=[A-Za-z])(?=(Setup|Installer)\b)", " ", kok_ad, flags=re.I)
    parcalar = []
    for parca in re.split(r"[\s_\-+()\[\]]+", kok_ad):
        kucuk = parca.lower().strip(".")
        if not kucuk:
            continue
        if parcalar and re.fullmatch(r"v?\d+(\.[\w~]+)+|v\d+|\d{3,}|(fc|el|rc|r)\d+", kucuk):
            break  # sürüm numarasından sonrası ad değildir
        if kucuk in GEREKSIZ:
            continue
        parcalar.append(parca.strip("."))
    if not parcalar:
        return temiz(kok_ad) or "Program"
    ad = " ".join(p if any(h.isupper() for h in p) else p[:1].upper() + p[1:] for p in parcalar)
    return temiz(ad)


# Dosya adından tanınan ve Flathub'daki kimliği bilinen programlar
MAGAZA = {
    "discord": "com.discordapp.Discord", "spotify": "com.spotify.Client",
    "google chrome": "com.google.Chrome", "chrome": "com.google.Chrome",
    "code": "com.visualstudio.code", "vs code": "com.visualstudio.code",
    "vscode": "com.visualstudio.code", "zoom": "us.zoom.Zoom", "slack": "com.slack.Slack",
    "vlc": "org.videolan.VLC", "obs": "com.obsproject.Studio", "gimp": "org.gimp.GIMP",
    "telegram": "org.telegram.desktop", "signal": "org.signal.Signal",
    "brave": "com.brave.Browser", "vivaldi": "com.vivaldi.Vivaldi", "opera": "com.opera.Opera",
    "heroic": "com.heroicgameslauncher.hgl", "blender": "org.blender.Blender",
    "krita": "org.kde.krita", "audacity": "org.audacityteam.Audacity",
    "firefox": "org.mozilla.firefox", "thunderbird": "org.mozilla.Thunderbird",
    "libre office": "org.libreoffice.LibreOffice", "libreoffice": "org.libreoffice.LibreOffice",
    "minecraft": "com.mojang.Minecraft", "prism launcher": "org.prismlauncher.PrismLauncher",
}
# Hile koruması Linux'a kapalı olduğu için denemenin anlamsız olduğu oyunlar
CALISMAZ = {
    "valorant": "Valorant", "league of legends": "League of Legends", "fortnite": "Fortnite",
    "riot": "Riot oyunları", "call of duty": "Call of Duty",
}

# Windows sürümü gereksiz olan programlar: (ad, .desktop, açıklama)
HEROIC = ("Heroic Games Launcher", "com.heroicgameslauncher.hgl.desktop")
HAZIR = {
    "steam": ("Steam", "steam.desktop", "Steam, Arristo'da hazır kurulu. Windows sürümüne gerek yok."),
    "firefox": ("Firefox", "org.mozilla.firefox.desktop", "Firefox, Arristo'da hazır kurulu. Bu dosyaya gerek yok."),
    "epic": (*HEROIC, "Epic oyunların için Heroic var. Epic hesabınla oradan giriş yaparsın."),
    "gog": (*HEROIC, "GOG oyunların için Heroic var. GOG hesabınla oradan giriş yaparsın."),
}


def _onekten_bul(tablo, ad):
    ad = ad.casefold()
    for anahtar in sorted(tablo, key=len, reverse=True):
        if ad == anahtar or ad.startswith(anahtar + " "):
            return tablo[anahtar]
    return None


def magaza_kimligi(ad):
    return _onekten_bul(MAGAZA, ad)


# ---------------------------------------------------------------- dosyayı tanıma

@dataclasses.dataclass
class Dosya:
    yol: Path
    tur: str = "bilinmeyen"  # appimage flatpak flatpakref windows baska
    ad: str = ""
    aciklama: str = ""  # kurulamıyorsa sebebi, tek cümle
    surum: str = ""
    simge: bytes = b""
    simge_uzanti: str = ""
    kaynak_kimlik: str = ""  # aynı programın yeni sürümünü tanımak için
    flatpak_kimlik: str = ""
    girdi: dict = dataclasses.field(default_factory=dict)
    hazir: tuple = ()  # zaten kurulu ya da yerini tutan program: (ad, .desktop)
    arsiv_uyesi: str = ""  # arşivin içindeki AppImage

    @property
    def kurulabilir(self):
        return not self.aciklama and self.tur != "baska"

    @property
    def magaza_kimligi(self):
        return magaza_kimligi(self.ad)


def _oku(yol, bas, boy):
    with open(yol, "rb") as d:
        d.seek(bas)
        return d.read(boy)


def simge_uygun(veri_, uzanti):
    """Bozuk ya da aşırı büyük resimleri baştan eler."""
    if not veri_ or len(veri_) > SIMGE_SINIRI:
        return False
    if uzanti == "png":
        if veri_[:8] != b"\x89PNG\r\n\x1a\n" or len(veri_) < 24:
            return False
        en, boy = struct.unpack(">II", veri_[16:24])
        return 0 < en <= 2048 and 0 < boy <= 2048
    if uzanti == "svg":
        return b"<svg" in veri_[:4096]
    return uzanti == "ico" and veri_[:4] == b"\0\0\1\0"


def _simge_turu(veri_):
    return next((u for u in SIMGE_UZANTILARI if simge_uygun(veri_, u)), "")


def incele(yol):
    """Dosyaya bakar ve ne yapılabileceğini söyler. Dosyayı çalıştırmaz."""
    yol = Path(os.path.abspath(yol))
    d = Dosya(yol, ad=ad_turet(yol.name))
    try:
        bilgi = yol.stat()
        if not stat.S_ISREG(bilgi.st_mode):
            raise Hata("Bu bir dosya değil, içinden program dosyasını seçmelisin.")
        if bilgi.st_size == 0:
            raise Hata("Bu dosyanın içi boş, indirme yarım kalmış olabilir; tekrar indirmeyi dene.")
        bas = _oku(yol, 0, 64)
        _tani(d, bas, bilgi.st_size)
    except Hata as h:
        d.aciklama = str(h)
    except FileNotFoundError:
        d.aciklama = "Bu dosya artık yerinde yok, silinmiş ya da taşınmış."
    except OSError:
        d.aciklama = "Bu dosya okunamadı, tekrar indirmeyi dene."
    return d


def _tani(d, bas, boyut):
    ad = d.yol.name.lower()
    if bas[:4] == b"\x7fELF" and (bas[8:10] == b"AI" or ad.endswith(".appimage")):
        d.tur = "appimage"
        _appimage_incele(d, bas, boyut)
    elif ad.endswith(".appimage"):
        d.tur = "appimage"
        raise Hata("Bu dosya bozuk ya da yarım inmiş, tekrar indirmeyi dene.")
    elif bas[:7] == b"flatpak" or bas[:7] == b"xdg-app" or ad.endswith(".flatpak"):
        d.tur = "flatpak"
        _flatpak_incele(d)
    elif ad.endswith(".flatpakref"):
        d.tur = "flatpakref"
        _flatpakref_incele(d, boyut)
    elif bas[:2] == b"MZ" or ad.endswith((".exe", ".msi")):
        d.tur = "windows"
        if bas[:2] != b"MZ" and bas[:4] != b"\xd0\xcf\x11\xe0":
            raise Hata("Bu dosya bozuk ya da yarım inmiş, tekrar indirmeyi dene.")
        if oyun := _onekten_bul(CALISMAZ, d.ad):
            d.tur = "baska"
            raise Hata(f"{oyun} burada çalışmaz, çünkü hile koruması Linux'ta açılmasına izin vermiyor.")
        if hazir := _onekten_bul(HAZIR, d.ad):
            d.tur, d.hazir = "baska", hazir[:2]
            raise Hata(hazir[2])
        # "setup.exe" gibi adlar her programda aynı. Yalnız adla eşleştirirsek ikinci oyun
        # birincinin klasörüne kurulur. O yüzden yalnız birebir aynı dosya "aynı program" sayılır.
        d.kaynak_kimlik = f"{slug(d.ad)}-{_icerik_ozeti(d.yol, boyut)}"
        _exe_simgesi(d)
    else:
        d.tur = "baska"
        _digerleri(d, bas, ad)


def _icerik_ozeti(yol, boyut):
    """Dosyanın başı, sonu ve boyutundan kısa bir özet. Büyük kurulumlarda da hızlıdır."""
    ozet = hashlib.sha256(str(boyut).encode())
    with open(yol, "rb") as f:
        ozet.update(f.read(1 << 20))
        if boyut > 1 << 20:
            f.seek(-(1 << 20), os.SEEK_END)
            ozet.update(f.read())
    return ozet.hexdigest()[:16]


def _digerleri(d, bas, ad):
    if ad.endswith(".deb"):
        raise Hata("Bu dosya Ubuntu ve Debian için hazırlanmış, burada kurulmaz; "
                   "ama aynı program mağazada olabilir.")
    if ad.endswith(".rpm"):
        raise Hata("Bu dosya başka bir Linux sistemi için hazırlanmış, burada kurulmaz; "
                   "ama aynı program mağazada olabilir.")
    if ad.endswith((".zip", ".tgz", ".txz", ".tbz", ".tbz2", ".tar")) or ".tar." in ad:
        d.arsiv_uyesi = arsivde_ara(d.yol)
        if d.arsiv_uyesi:
            d.ad = ad_turet(d.arsiv_uyesi.replace("\\", "/"))
            raise Hata("Bu sıkıştırılmış bir klasör ve içinde kurulabilen bir program var.")
        raise Hata("Bu sıkıştırılmış bir klasör, doğrudan kurulmaz; ama aynı program mağazada olabilir.")
    if ad.endswith((".run", ".sh")) or bas[:2] == b"#!":
        raise Hata("Bu dosya sistemde istediğini yapabilen bir komut listesi, güvenli olmadığı için "
                   "burada açılmaz; ama aynı program mağazada olabilir.")
    raise Hata("Bu dosya bir program kurulum dosyasına benzemiyor.")


# --- AppImage

ISLEMCI = {"x86_64": {62, 3}, "aarch64": {183}}


def elf_sonu(bas):
    """ELF başlığından dosyanın bittiği yeri hesaplar, AppImage'ın içeriği orada başlar."""
    if len(bas) < 52 or bas[:4] != b"\x7fELF" or bas[5] not in (1, 2) or bas[4] not in (1, 2):
        raise ValueError("ELF değil")
    sira = "<" if bas[5] == 1 else ">"
    if bas[4] == 2:
        shoff = struct.unpack_from(sira + "Q", bas, 40)[0]
        boy, adet = struct.unpack_from(sira + "HH", bas, 58)
    else:
        shoff = struct.unpack_from(sira + "I", bas, 32)[0]
        boy, adet = struct.unpack_from(sira + "HH", bas, 46)
    return shoff + boy * adet


def _appimage_incele(d, bas, boyut):
    bozuk = Hata("Bu dosya bozuk ya da yarım inmiş, tekrar indirmeyi dene.")
    try:
        bas_yer = elf_sonu(bas)
        islemci = struct.unpack_from("<H" if bas[5] == 1 else ">H", bas, 18)[0]
    except (ValueError, struct.error, IndexError):
        raise bozuk from None
    if islemci not in ISLEMCI.get(platform.machine(), {islemci}):
        raise Hata("Bu program başka tür bir işlemci için hazırlanmış; indirme sayfasında "
                   "x86_64 ya da amd64 yazanı seç.")
    d.kaynak_kimlik = slug(d.ad)
    if bas[8:11] == b"AI\x01":
        return  # eski tür: içi okunmaz, ad dosya adından gelir
    if bas_yer >= boyut:
        raise bozuk
    ust = _oku(d.yol, bas_yer, 96)
    if ust[:4] != b"hsqs":
        return  # farklı sıkıştırma (örneğin DwarFS): yine de kurulabilir, adı dosyadan gelir
    if len(ust) < 48 or bas_yer + struct.unpack_from("<Q", ust, 40)[0] > boyut:
        raise bozuk
    if shutil.which("unsquashfs"):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            _icerik_oku(d, bas_yer)


def _icerik_oku(d, bas_yer):
    with tempfile.TemporaryDirectory(dir=onbellek(), prefix="icerik-") as gecici:
        paket = _Icerik(d.yol, bas_yer, Path(gecici))
        paket.cikar("*.desktop", ".DirIcon")
        for aday in sorted(paket.hedef.glob("*.desktop")):
            girdi = _girdi_oku(paket.oku(aday.name, 256 * 1024))
            if girdi:
                d.girdi = girdi
                d.ad = girdi["ad"]
                d.surum = girdi["surum"]
                d.kaynak_kimlik = slug(aday.stem)
                break
        simge = d.girdi.get("simge", "")
        yollar = [".DirIcon"]
        if simge:
            paket.cikar(f"{simge}.png", f"{simge}.svg",
                        f"usr/share/icons/hicolor/*/apps/{simge}.png",
                        f"usr/share/icons/hicolor/scalable/apps/{simge}.svg")
            boylu = []
            for bulunan in paket.hedef.glob(f"usr/share/icons/hicolor/*/apps/{simge}.png"):
                olcu = bulunan.parts[-3].split("x")[0]
                boylu.append((int(olcu) if olcu.isdecimal() else 0, str(bulunan.relative_to(paket.hedef))))
            yollar = [f"usr/share/icons/hicolor/scalable/apps/{simge}.svg", f"{simge}.svg",
                      *(y for _, y in sorted(boylu, reverse=True)), f"{simge}.png", ".DirIcon"]
        for yol in yollar:
            veri_ = paket.oku(yol, SIMGE_SINIRI)
            if uzanti := _simge_turu(veri_):
                d.simge, d.simge_uzanti = veri_, uzanti
                break


class _Icerik:
    """AppImage'ın içinden, onu çalıştırmadan, sınırlı sayıda dosya okur."""

    def __init__(self, dosya, bas_yer, gecici):
        self.dosya, self.bas_yer, self.hedef = dosya, bas_yer, gecici / "k"
        self.sira = 0
        self.hedef.mkdir()

    def cikar(self, *desenler):
        self.sira += 1
        ara = self.hedef.parent / f"p{self.sira}"
        komut = ["unsquashfs", "-no-progress", "-quiet", "-no-xattrs", "-processors", "1",
                 "-offset", str(self.bas_yer), "-dest", str(ara), str(self.dosya), *desenler]
        if shutil.which("prlimit"):  # şişirilmiş dosya diski ve belleği doldurmasın
            komut = ["prlimit", f"--fsize={SIMGE_SINIRI * 2}", f"--as={2 << 30}", "--cpu=20", *komut]
        subprocess.run(komut, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=30, check=False)
        for kok_, dizinler, dosyalar in os.walk(ara):  # bağları izlemez
            goreli = Path(kok_).relative_to(ara)
            (self.hedef / goreli).mkdir(parents=True, exist_ok=True)
            for ad in dosyalar + [x for x in dizinler if os.path.islink(os.path.join(kok_, x))]:
                yeni = self.hedef / goreli / ad
                if not os.path.lexists(yeni):
                    os.rename(os.path.join(kok_, ad), yeni)

    def oku(self, yol, sinir):
        """Bağları paketin dışına çıkmadan elle izler."""
        for _ in range(5):
            yol = os.path.normpath(yol)
            if yol.startswith(("/", "..")) or re.search(r"[*?\[\]\\]", yol):
                return b""
            tam = self.hedef / yol
            if not os.path.lexists(tam):
                self.cikar(yol)
            # ara dizinlerden biri bağ ise paketin dışını gösterebilir
            ust = self.hedef
            for parca in Path(yol).parts[:-1]:
                ust = ust / parca
                if ust.is_symlink():
                    return b""
            try:
                kip = os.lstat(tam)
            except OSError:
                return b""
            if stat.S_ISLNK(kip.st_mode):
                yol = os.path.join(os.path.dirname(yol), os.readlink(tam))
                continue
            if not stat.S_ISREG(kip.st_mode) or kip.st_size > sinir:
                return b""
            return tam.read_bytes()
        return b""


def _girdi_oku(ham):
    """Paketin kendi .desktop dosyasından işe yarayan alanları süzer."""
    anahtar = GLib.KeyFile()
    grup = "Desktop Entry"
    try:
        anahtar.load_from_bytes(GLib.Bytes.new(ham), GLib.KeyFileFlags.KEEP_TRANSLATIONS)
    except GLib.Error:
        return None

    def al(ad, dil=None):
        try:
            return anahtar.get_locale_string(grup, ad, dil) if dil else anahtar.get_string(grup, ad)
        except (GLib.Error, UnicodeDecodeError):
            return ""

    ad = temiz(al("Name", "tr"))
    if not ad:
        return None
    simge = os.path.basename(al("Icon"))
    simge = re.sub(r"\.(png|svg|xpm)$", "", simge)
    if not re.fullmatch(r"[\w.+ -]{1,128}", simge) or simge.startswith("-"):
        simge = ""

    def liste(ad):
        return [p for p in al(ad).split(";") if re.fullmatch(r"[\w.+/-]{1,128}", p)]

    try:
        argumanlar = shlex.split(al("Exec"))[1:]
    except ValueError:
        argumanlar = []
    surum = temiz(al("X-AppImage-Version"), 24)
    return {
        "ad": ad, "simge": simge, "surum": surum, "aciklama": temiz(al("Comment", "tr"), 120),
        "argumanlar": argumanlar[:20], "kategoriler": liste("Categories"), "turler": liste("MimeType"),
        "pencere": temiz(al("StartupWMClass"), 100), "terminal": al("Terminal").strip() == "true",
    }


# --- Flatpak

def _isletim_turu():
    return {"arm64": "aarch64", "AMD64": "x86_64"}.get(platform.machine(), platform.machine())


def _flatpak_incele(d):
    bozuk = Hata("Bu dosya bozuk ya da yarım inmiş, tekrar indirmeyi dene.")
    try:
        ham = GLib.MappedFile.new(str(d.yol), False).get_bytes()
        tur = GLib.VariantType.new("(a{sv}tayay(a{sv}aya(say)sstayay)aya(uayttay)a(yaytt))")
        ust = GLib.Variant.new_from_bytes(tur, ham, False).get_child_value(0)

        def al(ad, tur_):
            v = ust.lookup_value(ad, GLib.VariantType.new(tur_))
            if v is None:
                return None
            return v.get_string() if tur_ == "s" else v.get_data_as_bytes().get_data()

        parca = (al("ref", "s") or "").split("/")
    except GLib.Error:
        raise bozuk from None
    if len(parca) != 4 or not FLATPAK_KIMLIK.fullmatch(parca[1]):
        raise bozuk
    if parca[0] != "app":
        raise Hata("Bu dosya tek başına açılan bir program değil, başka programların kullandığı bir parça.")
    if parca[2] != _isletim_turu():
        raise Hata("Bu program başka tür bir işlemci için hazırlanmış; indirme sayfasında "
                   "x86_64 ya da amd64 yazanı seç.")
    d.flatpak_kimlik = d.kaynak_kimlik = parca[1]
    d.ad = _appdata_adi(al("appdata", "ay")) or d.ad
    for boy in ("icon-128", "icon-64"):
        simge = al(boy, "ay") or b""
        if simge_uygun(simge, "png"):
            d.simge, d.simge_uzanti = simge, "png"
            break


def _appdata_adi(ham):
    if not ham:
        return ""
    import io
    import xml.etree.ElementTree as ET
    try:
        with gzip.open(io.BytesIO(ham)) as g:
            xml = g.read(2 * 1024 * 1024)
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
            return ""
        adlar = {}
        for dugum in ET.fromstring(xml).iterfind("./component/name"):
            adlar.setdefault(dugum.get("{http://www.w3.org/XML/1998/namespace}lang", ""), dugum.text)
        return temiz(adlar.get("tr") or adlar.get(""))
    except (OSError, EOFError, ET.ParseError, ValueError):
        return ""


def _flatpakref_incele(d, boyut):
    bozuk = Hata("Bu dosya bozuk ya da yarım inmiş, tekrar indirmeyi dene.")
    if boyut > 1024 * 1024:
        raise bozuk
    anahtar = GLib.KeyFile()

    def al(ad):
        try:
            return anahtar.get_string("Flatpak Ref", ad).strip()
        except (GLib.Error, UnicodeDecodeError):
            return ""

    try:
        anahtar.load_from_file(str(d.yol), GLib.KeyFileFlags.NONE)
    except GLib.Error:
        raise bozuk from None
    kimlik = al("Name")
    if not FLATPAK_KIMLIK.fullmatch(kimlik) or not al("Url"):
        raise bozuk
    if al("IsRuntime").lower() == "true":
        raise Hata("Bu dosya tek başına açılan bir program değil, başka programların kullandığı bir parça.")
    if not al("Url").startswith("https://"):
        raise Hata("Bu dosya programı güvenli olmayan bir adresten indiriyor, bu yüzden kurulmadı; "
                   "ama aynı program mağazada olabilir.")
    baslik = re.sub(r"\s+from\s+\S+$", "", al("Title"))
    d.flatpak_kimlik = d.kaynak_kimlik = kimlik
    d.ad = temiz(baslik) or ad_turet(kimlik.rsplit(".", 1)[-1])


# --- Windows

def _exe_simgesi(d):
    with contextlib.suppress(Exception):  # simge süstür; bozuk dosya kurulumu engellemesin
        from icoextract import IconExtractor
        veri_ = IconExtractor(filename=str(d.yol)).get_icon(num=0).getvalue()
        d.simge, d.simge_uzanti = ico_sadelestir(veri_)


def ico_sadelestir(veri_):
    """ICO içindeki en büyük resim PNG ise onu verir, değilse ICO'yu olduğu gibi bırakır."""
    if not simge_uygun(veri_, "ico"):
        return b"", ""
    en_iyi = (0, 0, 0)
    for i in range(min(struct.unpack_from("<H", veri_, 4)[0], 64)):
        en, _, _, _, _, _, boy, yer = struct.unpack_from("<BBBBHHII", veri_, 6 + 16 * i)
        en_iyi = max(en_iyi, (en or 256, boy, yer))
    png = veri_[en_iyi[2]: en_iyi[2] + en_iyi[1]]
    return (png, "png") if simge_uygun(png, "png") else (veri_, "ico")


# --- Arşiv

def arsivde_ara(yol):
    """Arşivde tek bir AppImage varsa adını verir. Hiçbir şey çıkarmaz."""
    import tarfile
    import zipfile
    bulunan, son = [], time.monotonic() + 20
    try:
        if zipfile.is_zipfile(yol):
            with zipfile.ZipFile(yol) as z:
                bulunan = [u.filename for u in z.infolist() if not u.is_dir()
                           and not stat.S_ISLNK(u.external_attr >> 16)
                           and u.filename.lower().endswith(".appimage")]
        else:
            with tarfile.open(yol) as t:
                for u in t:
                    if u.isreg() and u.name.lower().endswith(".appimage"):
                        bulunan.append(u.name)
                    if time.monotonic() > son:
                        break
    except (OSError, EOFError, ValueError, RuntimeError, NotImplementedError,
            tarfile.TarError, zipfile.BadZipFile, zlib.error, lzma.LZMAError):
        return ""
    return bulunan[0] if len(bulunan) == 1 else ""


def arsivden_al(d, iptal=None, ilerle=None):
    """Arşivdeki AppImage'ı kendi seçtiğimiz bir ada çıkarır, arşivdeki yolu kullanmaz."""
    import tarfile
    import zipfile
    hedef_dizin = Path(tempfile.mkdtemp(dir=onbellek(), prefix="arsiv-"))
    ad = re.sub(r"[^\w.+ -]", "_", re.split(r"[\\/]", d.arsiv_uyesi)[-1]).lstrip(".-")[-120:] or "p.AppImage"
    hedef = hedef_dizin / ad
    try:
        if zipfile.is_zipfile(d.yol):
            arsiv = zipfile.ZipFile(d.yol)
            boy = arsiv.getinfo(d.arsiv_uyesi).file_size
            kaynak = arsiv.open(d.arsiv_uyesi)
        else:
            arsiv = tarfile.open(d.yol)
            uye = arsiv.getmember(d.arsiv_uyesi)
            boy = uye.size
            kaynak = arsiv.extractfile(uye) if uye.isreg() else None
        with arsiv:
            if kaynak is None:
                raise Hata("Arşivin içindeki program okunamadı.")
            with kaynak:
                _yer_var_mi(hedef_dizin, boy)
                with open(hedef, "xb") as c:
                    _aktar(kaynak, c, boy, iptal, ilerle)
    except BaseException as h:
        shutil.rmtree(hedef_dizin, ignore_errors=True)
        if isinstance(h, (Hata, Iptal)) or not isinstance(h, Exception):
            raise
        raise Hata("Arşivin içindeki program okunamadı, dosyayı tekrar indirmeyi dene.") from h
    return hedef


# ---------------------------------------------------------------- kaynak ve güven

def kaynak_site(yol):
    """Tarayıcı yazdıysa dosyanın indiği site."""
    for ad in ("user.xdg.origin.url", "user.xdg.referrer.url"):
        try:
            adres = os.getxattr(yol, ad).decode("utf-8", "replace")
            site = urlsplit(adres).hostname
        except (OSError, ValueError):
            continue
        if site and re.fullmatch(r"[a-z0-9.-]{1,253}", site):
            return site
    return ""


def _guven_anahtari(yol):
    b = os.stat(yol)
    return f"{os.path.basename(yol)}|{b.st_size}|{b.st_mtime_ns}"


def _guvenilenler():
    try:
        liste = json.loads((kok() / "guvenilenler.json").read_text("utf-8"))
        return liste if isinstance(liste, list) else []
    except (OSError, ValueError):
        return []


def guveniliyor_mu(yol):
    return _guven_anahtari(yol) in _guvenilenler()


def guven(yol):
    kok().mkdir(parents=True, exist_ok=True)
    _atomik_yaz(kok() / "guvenilenler.json",
                json.dumps((_guvenilenler() + [_guven_anahtari(yol)])[-200:], ensure_ascii=False).encode())


# ---------------------------------------------------------------- kayıt defteri

def _atomik_yaz(hedef, veri_, kip=0o644):
    hedef.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=hedef.parent, prefix=".arristo-")
    try:
        with os.fdopen(fd, "wb") as d:
            d.write(veri_)
            os.fchmod(d.fileno(), kip)
        os.replace(gecici, hedef)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(gecici)
        raise


@contextlib.contextmanager
def _kilit():
    kok().mkdir(parents=True, exist_ok=True)
    with open(kok() / ".kilit", "w") as d:
        fcntl.flock(d, fcntl.LOCK_EX)
        yield


def _kayit_oku():
    try:
        ham = json.loads((kok() / "kurulanlar.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(ham, dict):
        return {}
    return {k: v for k, v in ham.items() if KIMLIK.fullmatch(k) and isinstance(v, dict)
            and v.get("tur") in ("appimage", "flatpak", "windows")}


def _kayit_yaz(kayitlar):
    _atomik_yaz(kok() / "kurulanlar.json", json.dumps(kayitlar, ensure_ascii=False, indent=1).encode())


def _yerinde(kimlik, kayit):
    if kayit["tur"] == "appimage":
        return program_yolu(kimlik).is_file()
    if kayit["tur"] == "windows":
        return onek_yolu(kimlik).is_dir()
    dizin = Path(os.environ.get("FLATPAK_USER_DIR") or veri() / "flatpak")
    return bool(FLATPAK_KIMLIK.fullmatch(str(kayit.get("flatpak", "")))) and \
        os.path.lexists(dizin / "app" / kayit["flatpak"])


def kurulanlar():
    """Bu araçla kurulan ve hâlâ yerinde duran programlar."""
    liste = []
    for kimlik, kayit in _kayit_oku().items():
        if _yerinde(kimlik, kayit):
            liste.append({**kayit, "kimlik": kimlik, "ad": temiz(kayit.get("ad")) or kimlik,
                          "simge": simge_bul(kimlik)})
    return sorted(liste, key=lambda k: k["ad"].casefold())


def simge_bul(kimlik):
    for uzanti in SIMGE_UZANTILARI:
        if simge_yolu(kimlik, uzanti).is_file():
            return str(simge_yolu(kimlik, uzanti))
    return ""


def _kaydet(kimlik, **alanlar):
    with _kilit():
        kayitlar = _kayit_oku()
        kayitlar[kimlik] = {**alanlar, "tarih": datetime.date.today().isoformat()}
        _kayit_yaz(kayitlar)


def eski_surum(d):
    """Aynı program daha önce kurulduysa kaydı."""
    tur = "flatpak" if d.tur == "flatpakref" else d.tur
    for kayit in kurulanlar():
        if kayit["tur"] == tur and kayit.get("kaynak") == d.kaynak_kimlik:
            return kayit
    return None


def kimlik_sec(d):
    if eski := eski_surum(d):
        return eski["kimlik"]
    temel = slug(d.ad)
    dolu = _kayit_oku()
    for i in range(1, 1000):
        aday = temel if i == 1 else f"{temel}-{i}"
        if aday not in dolu and not any(os.path.lexists(y) for y in (
                program_yolu(aday), onek_yolu(aday), masaustu_yolu(aday))):
            return aday
        # kaydı var ama dosyaları silinmiş: yerine geçilebilir
        if aday in dolu and not _yerinde(aday, dolu[aday]):
            return aday
    raise Hata("Bu adda çok fazla program var, önce eskilerini kaldır.")


# ---------------------------------------------------------------- menü girdisi

def exec_kacis(arg):
    """Tek bir argümanı .desktop Exec kurallarına göre yazar."""
    arg = arg.replace("%", "%%")
    if not re.fullmatch(r"[A-Za-z0-9_@%+=:,./-]+", arg):
        arg = '"' + re.sub(r'(["`$\\])', r"\\\1", arg) + '"'
    return arg


def _deger(metin):
    metin = re.sub(r"[\r\n\t\0]+", " ", str(metin))
    return metin.replace("\\", "\\\\")


def _fuse_var():
    return os.path.exists("/dev/fuse") and bool(shutil.which("fusermount") or shutil.which("fusermount3"))


def calistirma(kimlik, kayit):
    """Programı açan komut, liste olarak."""
    if kayit["tur"] == "flatpak":
        return ["flatpak", "run", kayit["flatpak"]]
    if kayit["tur"] == "windows":
        onek = onek_yolu(kimlik)
        hedef = onek / "drive_c" / kayit["hedef"]
        return ["env", f"WINEPREFIX={onek}", "GAMEID=umu-default", "umu-run", str(hedef),
                *kayit.get("argumanlar", [])]
    bas = [] if _fuse_var() else ["env", "APPIMAGE_EXTRACT_AND_RUN=1"]
    return bas + [str(program_yolu(kimlik)), *kayit.get("argumanlar", [])]


def _menu_yaz(kimlik, kayit, girdi=None):
    girdi = girdi or {}
    kodlar = ("%f", "%F", "%u", "%U")
    komut = " ".join(a if a in kodlar else exec_kacis(a) for a in calistirma(kimlik, kayit))
    satirlar = ["[Desktop Entry]", "Type=Application", f"Name={_deger(kayit['ad'])}",
                f"Exec={_deger(komut)}",
                f"Icon={_deger(simge_bul(kimlik) or 'application-x-executable')}",
                f"Terminal={'true' if girdi.get('terminal') else 'false'}",
                f"X-Arristo-Kimlik={kimlik}"]
    if girdi.get("aciklama"):
        satirlar.append(f"Comment={_deger(girdi['aciklama'])}")
    if girdi.get("pencere"):
        satirlar.append(f"StartupWMClass={_deger(girdi['pencere'])}")
    if girdi.get("turler"):
        satirlar.append("MimeType=" + ";".join(girdi["turler"]) + ";")
    kategoriler = girdi.get("kategoriler") or ["Utility"]
    satirlar.append("Categories=" + ";".join(kategoriler) + ";")
    # Menüde ve dock'ta sağ tıklayınca çıkar
    satirlar += ["Actions=kaldir;", "", "[Desktop Action kaldir]", "Name=Kaldır", "Icon=user-trash",
                 f"Exec=/usr/bin/arristo-kaldir {masaustu_yolu(kimlik).name}"]
    _atomik_yaz(masaustu_yolu(kimlik), ("\n".join(satirlar) + "\n").encode())
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", "-q", str(veri() / "applications")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def _simge_yaz(kimlik, d):
    for uzanti in SIMGE_UZANTILARI:
        simge_yolu(kimlik, uzanti).unlink(missing_ok=True)
    if d.simge and simge_uygun(d.simge, d.simge_uzanti):
        _atomik_yaz(simge_yolu(kimlik, d.simge_uzanti), d.simge)


# ---------------------------------------------------------------- kurma

def _yer_var_mi(dizin, boyut):
    if shutil.disk_usage(dizin).free < boyut + 200 * 1024 * 1024:
        raise Hata("Diskte yeterli yer yok, biraz yer açıp tekrar dene.")


def _aktar(kaynak, hedef, boyut, iptal, ilerle):
    yazilan = 0
    while parca := kaynak.read(4 * 1024 * 1024):
        if iptal and iptal.is_set():
            raise Iptal
        yazilan += len(parca)
        if yazilan > boyut:
            raise Hata("Dosya söylediğinden büyük çıktı, güvenli olmadığı için kurulmadı.")
        hedef.write(parca)
        if ilerle:
            ilerle(yazilan / max(boyut, 1))


def appimage_kur(d, iptal=None, ilerle=None):
    kimlik = kimlik_sec(d)
    hedef = program_yolu(kimlik)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    boyut = d.yol.stat().st_size
    _yer_var_mi(hedef.parent, boyut)
    fd, gecici = tempfile.mkstemp(dir=hedef.parent, prefix=".yeni-")
    try:
        with open(d.yol, "rb") as kaynak, os.fdopen(fd, "wb") as c:
            _aktar(kaynak, c, boyut, iptal, ilerle)
            os.fchmod(c.fileno(), 0o755)
        os.replace(gecici, hedef)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(gecici)
        raise
    kayit = {"tur": "appimage", "ad": d.ad, "surum": d.surum, "kaynak": d.kaynak_kimlik,
             "argumanlar": [a for a in d.girdi.get("argumanlar", []) if not a.startswith("%")]}
    try:
        _simge_yaz(kimlik, d)
        # dosya türü kodunu (%U gibi) yalnız menü girdisi kullanır
        menu = {**kayit, "argumanlar": [a for a in d.girdi.get("argumanlar", [])
                                        if not a.startswith("%") or a in ("%f", "%F", "%u", "%U")]}
        _menu_yaz(kimlik, menu, d.girdi)
        _kaydet(kimlik, **kayit)
    except OSError as h:
        raise Hata("Program kopyalandı ama menüye eklenemedi; diskte yer olduğundan emin olup "
                   "tekrar dene.") from h
    return kimlik


def scope(komut):
    """Kurucu kapansa da program açık kalsın diye onu ayrı bir gruba koyar."""
    calisma = os.environ.get("XDG_RUNTIME_DIR", "")
    if calisma and os.path.exists(f"{calisma}/systemd/private") and shutil.which("systemd-run"):
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--", *komut]
    return komut


def _durdur(surec):
    for isaret in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(surec.pid, isaret)
        try:
            surec.wait(5)
            return
        except subprocess.TimeoutExpired:
            continue


YUZDE = re.compile(r"(\d{1,3})\s?%")
SIRA = re.compile(r"\b(\d{1,3})/(\d{1,3})\b")


def ilerleme_coz(satir):
    """flatpak çıktısındaki 'Installing 2/3… 45%' satırını 0-1 arası sayıya çevirir."""
    yuzde = YUZDE.search(satir)
    if not yuzde:
        return None
    oran = min(int(yuzde[1]), 100) / 100
    sira = SIRA.search(satir)
    if sira and 0 < int(sira[1]) <= int(sira[2]):
        oran = (int(sira[1]) - 1 + oran) / int(sira[2])
    return oran


def _flatpak(argumanlar, iptal=None, ilerle=None):
    """flatpak'ı sahte bir uçbirimde çalıştırır, yoksa yüzde yazmıyor."""
    usta, kole = pty.openpty()
    try:
        surec = subprocess.Popen(["flatpak", *argumanlar], stdin=subprocess.DEVNULL, stdout=kole,
                                 stderr=kole, start_new_session=True,
                                 env={**os.environ, "LC_ALL": "C.UTF-8", "TERM": "xterm", "COLUMNS": "120"})
    except FileNotFoundError:
        os.close(usta)
        raise Hata("Program kurma hizmeti bulunamadı, sistemi güncelleyip tekrar dene.") from None
    finally:
        os.close(kole)
    cikti = ""
    try:
        while True:
            if iptal and iptal.is_set():
                _durdur(surec)
                raise Iptal
            hazir, _, _ = select.select([usta], [], [], 0.3)
            if hazir:
                try:
                    parca = os.read(usta, 4096)
                except OSError:  # uçbirim kapandı
                    parca = b""
                if not parca:
                    break
                cikti = (cikti + parca.decode("utf-8", "replace"))[-20000:]
                oranlar = [o for s in re.split(r"[\r\n]", cikti[-600:]) if (o := ilerleme_coz(s)) is not None]
                if ilerle and oranlar:
                    ilerle(oranlar[-1])
            elif surec.poll() is not None:
                break
    finally:
        os.close(usta)
    return surec.wait(), re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", cikti)


def flatpak_hatasi(cikti):
    c = cikti.lower()
    if re.search(r"resolve|could not connect|network is unreachable|connection|timed? ?out|\[6\]|\[7\]", c):
        return "İnternete ulaşılamadı, bağlantını kontrol edip tekrar dene."
    if "no space left" in c or "not enough disk" in c:
        return "Diskte yeterli yer yok, biraz yer açıp tekrar dene."
    if "runtime" in c and ("not found" in c or "not installed" in c or "required" in c):
        return "Programın ihtiyaç duyduğu bir parça bulunamadı; mağazadaki sürümünü dene."
    if "gpg" in c or "signature" in c:
        return "Dosyanın imzası doğrulanamadı, güvenli olmadığı için kurulmadı."
    return "Program kurulamadı; dosyayı tekrar indirmeyi ya da mağazadan kurmayı dene."


def flatpak_kur(d, iptal=None, ilerle=None):
    if os.path.exists(FLATHUB):
        # programın ihtiyaç duyduğu ortak parçalar buradan iner
        _flatpak(["remote-add", "--user", "--if-not-exists", "flathub", FLATHUB], iptal)
    tur = "--bundle" if d.tur == "flatpak" else "--from"
    kod, cikti = _flatpak(["install", "--user", "-y", "--or-update", tur, str(d.yol)], iptal, ilerle)
    if kod != 0 and "already installed" not in cikti:
        raise Hata(flatpak_hatasi(cikti))
    kimlik = kimlik_sec(d)
    _simge_yaz(kimlik, d)
    # menü girdisini flatpak kendisi ekler
    _kaydet(kimlik, tur="flatpak", ad=d.ad, surum=d.surum, kaynak=d.kaynak_kimlik,
            flatpak=d.flatpak_kimlik)
    return kimlik


# --- Windows programları

@dataclasses.dataclass
class Aday:
    ad: str
    hedef: str  # drive_c içindeki yol; boşsa indirilen dosyanın kendisi
    argumanlar: list = dataclasses.field(default_factory=list)


ISTENMEYEN = re.compile(
    r"unins|uninst|kald[ıi]r|readme|benioku|help|yard[ıi]m|website|crash|report|vc_?redist|"
    r"dotnet|dxsetup|update|setup|install|helper|elevat|service|notification", re.I)
SISTEM = {"internet explorer", "windows media player", "windows nt", "common files", "temp", "steam"}


def _adlar(kok_c):
    """Sanal C diskindeki .lnk ve .exe dosyaları (Windows'un kendi dosyaları hariç)."""
    bulunan = {}
    for dizin, altlar, dosyalar in os.walk(kok_c):  # bağları izlemez
        # "Windows" yalnız en üstte sistem klasörüdür; Başlat menüsünün yolunda da geçer
        atla = SISTEM | ({"windows"} if str(dizin) == str(kok_c) else set())
        altlar[:] = [a for a in altlar if a.lower() not in atla]
        for ad in dosyalar:
            if ad.lower().endswith((".lnk", ".exe")):
                yol = os.path.join(dizin, ad)
                with contextlib.suppress(OSError):
                    b = os.lstat(yol)
                    if stat.S_ISREG(b.st_mode):
                        bulunan[os.path.relpath(yol, kok_c)] = b.st_mtime_ns
    return bulunan


def kisayol_oku(ham):
    """Windows kısayolundan (.lnk) hedef yolu ve argümanları okur."""
    try:
        boy, _, bayrak = struct.unpack_from("<I16sI", ham, 0)
        if boy != 0x4C:
            return "", []
        yer, unicode_mu = 0x4C, bool(bayrak & 0x80)
        if bayrak & 1:
            yer += 2 + struct.unpack_from("<H", ham, yer)[0]
        hedef = ""
        if bayrak & 2:
            boy, bas_boy, bilgi, _, yerel, _, _ = struct.unpack_from("<7I", ham, yer)
            if bilgi & 1:
                if bas_boy >= 0x24:
                    u = yer + struct.unpack_from("<I", ham, yer + 0x1C)[0]
                    hedef = ham[u:yer + boy].decode("utf-16-le", "ignore").split("\0")[0]
                if not hedef:
                    hedef = ham[yer + yerel:yer + boy].split(b"\0")[0].decode("cp1254", "replace")
            yer += boy
        arg = ""
        for bit in (4, 8, 0x10, 0x20):
            if bayrak & bit:
                n = struct.unpack_from("<H", ham, yer)[0] * (2 if unicode_mu else 1)
                metin = ham[yer + 2:yer + 2 + n].decode("utf-16-le" if unicode_mu else "cp1254", "replace")
                yer += 2 + n
                if bit == 0x20:
                    arg = metin
        return hedef, [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', arg.replace("\0", ""))][:20]
    except (struct.error, IndexError):
        return "", []


def _windows_yolu(kok_c, yol):
    r"""'C:\Program Files\X\x.exe' yolunu drive_c içindeki gerçek yola çevirir."""
    if not re.match(r"[cC]:[\\/]", yol):
        return ""
    gercek = Path(kok_c)
    for parca in re.split(r"[\\/]+", yol[3:]):
        if parca in ("", ".", ".."):
            return ""
        try:
            eslesen = [a for a in os.listdir(gercek) if a.casefold() == parca.casefold()]
        except OSError:
            return ""
        if not eslesen:
            return ""
        gercek = gercek / (parca if parca in eslesen else eslesen[0])
    if not gercek.is_file() or not gercek.resolve().is_relative_to(Path(kok_c).resolve()):
        return ""
    return str(gercek.relative_to(kok_c))


def windows_adaylari(onek, once, beklenen=""):
    """Kurulumdan sonra ortaya çıkan programlar, en olası olan başta."""
    kok_c = onek / "drive_c"
    yeni = [y for y, zaman in _adlar(kok_c).items() if once.get(y) != zaman]
    adaylar, gorulen = [], set()
    for yol in sorted(y for y in yeni if y.lower().endswith(".lnk")):
        ad = os.path.basename(yol)[:-4]
        with contextlib.suppress(OSError):
            if os.path.getsize(kok_c / yol) > 1024 * 1024:
                continue
            hedef, arg = kisayol_oku((kok_c / yol).read_bytes())
            hedef = _windows_yolu(kok_c, hedef)
            anahtar = (hedef.casefold(), tuple(arg))
            if hedef.lower().endswith(".exe") and not ISTENMEYEN.search(ad) and anahtar not in gorulen:
                gorulen.add(anahtar)
                adaylar.append(Aday(temiz(ad), hedef, arg))
    if not adaylar:
        exeler = [y for y in yeni if y.lower().endswith(".exe") and not ISTENMEYEN.search(os.path.basename(y))]
        for yol in sorted(exeler, key=lambda y: (y.count("/"), y.casefold())):
            adaylar.append(Aday(temiz(os.path.basename(yol)[:-4]), yol))
    beklenen = slug(beklenen)
    adaylar.sort(key=lambda a: not slug(a.ad).startswith(beklenen))  # adı benzeyen başa
    return adaylar[:12]


@dataclasses.dataclass
class WindowsKurulum:
    dosya: Dosya
    kimlik: str
    yeni_onek: bool
    adaylar: list
    surec: object = None


def windows_calistir(d, iptal, yeter):
    """Kurulum dosyasını açar, kapanmasını (ya da 'yeter' işaretini) bekler."""
    if not shutil.which("umu-run"):
        raise Hata("Windows programlarını açan parça bulunamadı, sistemi güncelleyip tekrar dene.")
    kimlik = kimlik_sec(d)
    onek = onek_yolu(kimlik)
    yeni_onek = not onek.exists()
    onek.mkdir(parents=True, exist_ok=True)
    once = _adlar(onek / "drive_c")
    komut = ["umu-run", str(d.yol)]
    if d.yol.name.lower().endswith(".msi") or _oku(d.yol, 0, 4) == b"\xd0\xcf\x11\xe0":
        komut = ["umu-run", "msiexec", "/i", "Z:" + str(d.yol).replace("/", "\\")]
    surec = None
    try:
        with open(onbellek() / "windows-son.log", "wb") as gunluk:
            surec = subprocess.Popen(scope(komut), cwd=onek, stdin=subprocess.DEVNULL, stdout=gunluk,
                                     stderr=subprocess.STDOUT, start_new_session=True,
                                     env={**os.environ, "WINEPREFIX": str(onek), "GAMEID": "umu-default"})
        while surec.poll() is None and not yeter.is_set():
            if iptal.is_set():
                _durdur(surec)
                raise Iptal
            time.sleep(0.3)
    except (OSError, Iptal):
        if yeni_onek:
            onek_temizle(kimlik)
        raise
    if surec.poll() is None:  # program açık kaldı, arkada bitişini bekle
        threading.Thread(target=surec.wait, daemon=True).start()
    return WindowsKurulum(d, kimlik, yeni_onek, windows_adaylari(onek, once, d.ad), surec)


def windows_bitir(k, aday):
    """Seçilen programı menüye ekler. aday.hedef boşsa indirilen dosyayı program sayar."""
    onek = onek_yolu(k.kimlik)
    hedef = aday.hedef
    if not hedef:
        ad = re.sub(r"[^\w.+ -]", "_", k.dosya.yol.name).lstrip(".-") or "program.exe"
        yer = onek / "drive_c" / "Arristo"
        yer.mkdir(parents=True, exist_ok=True)
        _yer_var_mi(yer, k.dosya.yol.stat().st_size)
        shutil.copyfile(k.dosya.yol, yer / ad)
        hedef = f"Arristo/{ad}"
    elif not (onek / "drive_c" / hedef).is_file():
        raise Hata("Seçtiğin program yerinde bulunamadı, kurulumu tekrar dene.")
    kayit = {"tur": "windows", "ad": aday.ad, "surum": "", "kaynak": k.dosya.kaynak_kimlik,
             "hedef": hedef, "argumanlar": aday.argumanlar}
    _simge_yaz(k.kimlik, k.dosya)
    _menu_yaz(k.kimlik, kayit)
    _kaydet(k.kimlik, **kayit)
    return k.kimlik


def onek_temizle(kimlik):
    """Yarım kalan Windows kurulumunun klasörünü siler. Kayıtlı programlara dokunmaz."""
    if KIMLIK.fullmatch(kimlik) and kimlik not in _kayit_oku():
        yol = onek_yolu(kimlik)
        if _bizim_mi(yol):
            shutil.rmtree(yol, ignore_errors=True)


# ---------------------------------------------------------------- kaldırma

def _bizim_mi(yol):
    """Yol gerçekten kendi klasörümüzde mi, araya bağ konmuş mu?"""
    if not os.path.lexists(yol) or yol.is_symlink():
        return False
    beklenen = veri().resolve() / yol.parent.relative_to(veri())
    return yol.parent.resolve() == beklenen


def _cope(yol):
    try:
        Gio.File.new_for_path(str(yol)).trash(None)
    except GLib.Error as h:
        raise Hata("Program Çöp Kutusu'na taşınamadı, bilgisayarı yeniden başlatıp tekrar dene.") from h


def _calisiyor_mu(onek):
    aranan = b"WINEPREFIX=" + os.fsencode(str(onek))
    for pid in filter(str.isdecimal, os.listdir("/proc")):
        with contextlib.suppress(OSError):
            ortam = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            if int(pid) != os.getpid() and any(p.rstrip(b"/") in (aranan, aranan + b"/pfx") for p in ortam):
                return True
    return False


def kaldir(kimlik):
    """Yalnızca bu aracın oluşturduğu dosyaları kaldırır."""
    kayit = _kayit_oku().get(kimlik)
    if not KIMLIK.fullmatch(str(kimlik)) or not kayit:
        raise Hata("Bu program listede bulunamadı.")
    if kayit["tur"] == "flatpak":
        ad = str(kayit.get("flatpak", ""))
        if not FLATPAK_KIMLIK.fullmatch(ad):
            raise Hata("Bu program listede bulunamadı.")
        kod, cikti = _flatpak(["uninstall", "--user", "-y", "--app", ad])
        if kod != 0 and "not installed" not in cikti:
            raise Hata("Program kaldırılamadı; açıksa kapatıp tekrar dene.")
    else:
        yol = program_yolu(kimlik) if kayit["tur"] == "appimage" else onek_yolu(kimlik)
        if kayit["tur"] == "windows" and _calisiyor_mu(yol):
            raise Hata("Bu program şu an açık, kapatıp tekrar dene.")
        if os.path.lexists(yol):
            if not _bizim_mi(yol):
                raise Hata("Bu programın yeri değiştirilmiş, güvenlik için dokunulmadı.")
            _cope(yol)
        if _bizim_mi(masaustu_yolu(kimlik)):
            masaustu_yolu(kimlik).unlink()
    for uzanti in SIMGE_UZANTILARI:
        if _bizim_mi(simge_yolu(kimlik, uzanti)):
            simge_yolu(kimlik, uzanti).unlink()
    with _kilit():
        kayitlar = _kayit_oku()
        kayitlar.pop(kimlik, None)
        _kayit_yaz(kayitlar)


# ---------------------------------------------------------------- açma ve mağaza

def _baslat(komut):
    surec = subprocess.Popen(scope(komut), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
    threading.Thread(target=surec.wait, daemon=True).start()
    return surec


def ac(kimlik):
    kayit = _kayit_oku().get(kimlik)
    if not kayit:
        raise Hata("Bu program listede bulunamadı.")
    try:
        return _baslat(calistirma(kimlik, kayit))
    except OSError as h:
        raise Hata("Program açılamadı, bilgisayarı yeniden başlatıp tekrar dene.") from h


def magaza_komutlari(ad, komut="bazaar"):
    """Denenecek komutlar, en iyisi başta. Son sıradaki yalnızca mağazayı açar."""
    if kimlik := magaza_kimligi(ad):
        return [[komut, f"appstream:{kimlik}"], [komut]]
    return [[komut, "--search-for", ad], [komut]]  # eski mağaza sürümleri aramayı tanımıyor


def magazada_ara(ad):
    """Mağazayı açar. Aramayı mağaza kendisi yaptıysa True, elle yazmak gerekiyorsa False."""
    komut = "bazaar"
    with contextlib.suppress(TypeError):  # yüklü değilse
        komut = Gio.DesktopAppInfo.new("io.github.kolunmi.Bazaar.desktop").get_executable() or komut
    komutlar = magaza_komutlari(ad, komut)
    for sira, k in enumerate(komutlar):
        try:
            surec = _baslat(k)
        except OSError as h:
            raise Hata("Mağaza açılamadı, bilgisayarı yeniden başlatıp tekrar dene.") from h
        for _ in range(30):
            if surec.poll() is not None:
                break
            time.sleep(0.1)
        if not surec.poll():  # sürüyor ya da sorunsuz bitti
            return sira == 0
    raise Hata("Mağaza açılamadı, bilgisayarı yeniden başlatıp tekrar dene.")


# ---------------------------------------------------------------- indirme bildirimi

YARIM = (".part", ".crdownload", ".download", ".tmp", ".partial", ".opdownload")
KURULUR = (".appimage", ".flatpak", ".flatpakref", ".exe", ".msi")
SORULUR = (".deb", ".rpm")


def ilgilenilir(ad):
    ad = os.path.basename(ad).lower()
    return not ad.startswith(".") and ad.endswith(KURULUR + SORULUR)


def bildirim(yol):
    """(başlık, metin, düğme)"""
    ad = ad_turet(yol)
    if str(yol).lower().endswith(SORULUR):
        return f"{ad} indi", "Bu dosya burada kurulmaz. Mağazada arayalım mı?", "Bak"
    return f"{ad} indi", "Kurmak ister misin?", "Kur"
