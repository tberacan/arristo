"""Karşılama penceresinin işi yapan bölümü. Pencere kodu burada yoktur.

- Programlar sistem geneline (Firefox ve Mağaza ile aynı yere) Flathub'dan kurulur. Böylece ortak
  parçalar iki kez inmez ve Güncelleme penceresi hepsini birlikte yeniler. Bilgisayarın sahibine
  (wheel grubu) şifre sorulmaz, diğer hesaplarda izin penceresi açılır.
- ArtCraft Flathub'da yok. GitHub'daki yayın dosyası, özeti doğrulandıktan sonra Program Kur ile
  aynı yoldan kurulur ve orada "Kurduklarım" listesinde görünür.
- "Kuruldu" yalnızca flatpak başardıktan ve program yerinde görüldükten sonra denir.
"""
import contextlib
import dataclasses
import hashlib
import os
import platform
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

import arristo_kurulum as ak

MOD_KOMUTU = "arristo-mod"
SURUM = "1"  # artırılırsa karşılama herkese bir kez daha gösterilir
FLATPAK_YERI = "/var/lib/flatpak"
MB, GB = 10 ** 6, 10 ** 9
PAY = 3 * GB          # ortak parçalar ve sistemin rahat çalışması için boş kalacak yer
BILINMEYEN = 1 * GB   # boyutu öğrenilemeyen program için ayrılan yer


# ---------------------------------------------------------------- bir kez gösterme

def ayar_dizini():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def isaret():
    return ayar_dizini() / "arristo/karsilama-goruldu"


def goruldu_mu():
    try:
        return isaret().read_text("utf-8").strip() == SURUM
    except (OSError, UnicodeDecodeError):
        return False


def goruldu():
    with contextlib.suppress(OSError):
        isaret().parent.mkdir(parents=True, exist_ok=True)
        isaret().write_text(SURUM + "\n", "utf-8")


def masaustu_hazir_mi(sakin=8, simdi=None):
    """arristo-gorunum masaüstünü kurup işini bitirdi mi?

    Betiğin kapanması beklenmez: Firefox'un inmesini saatlerce bekleyebilir. Onun yerine
    yazdığı iki dosyaya bakılır. Düzen kurulmuş ve birkaç saniyedir yeni parça eklenmemişse
    masaüstü hazırdır. Kilidine dokunulmaz, yoksa betik kendini "zaten çalışıyor" sanır.
    """
    dizin = ayar_dizini() / "arristo"
    try:
        zamanlar = [(dizin / "gorunum-surumu").stat().st_mtime]
    except OSError:
        return False
    with contextlib.suppress(OSError):
        zamanlar.append((dizin / "gorunum-parcalar").stat().st_mtime)
    return (simdi or time.time()) - max(zamanlar) >= sakin


def masaustunu_bekle(en_cok=180, adim=1.0):
    son = time.monotonic() + en_cok
    while time.monotonic() < son:
        if _basarili("busctl", "--user", "status", "org.kde.plasmashell") and masaustu_hazir_mi():
            return True
        time.sleep(adim)
    return False  # görünüm kurulamadıysa da karşılama açılsın


# ---------------------------------------------------------------- komutlar

def _calistir(*komut, sure=20):
    """Çıktıyı verir, olmazsa ak.Hata."""
    try:
        s = subprocess.run(komut, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=sure, check=False, text=True, errors="replace",
                           env={**os.environ, "LC_ALL": "C.UTF-8", "LANGUAGE": "C"})
    except (OSError, subprocess.TimeoutExpired) as h:
        raise ak.Hata("Ayar değiştirilemedi, biraz sonra tekrar dene.") from h
    if s.returncode:
        gunluge_yaz(f"{' '.join(komut)}: {s.stderr.strip() or s.stdout.strip()}")
        raise ak.Hata("Ayar değiştirilemedi, biraz sonra tekrar dene.")
    return s.stdout


def _basarili(*komut):
    try:
        _calistir(*komut)
        return True
    except ak.Hata:
        return False


def gunluge_yaz(metin):
    """Yardım isterken işe yarar, ekranda gösterilmez."""
    with contextlib.suppress(OSError):
        yol = ak.onbellek().parent / "karsilama.log"
        if yol.exists() and yol.stat().st_size > 512 * 1024:
            yol.unlink()
        with open(yol, "a", encoding="utf-8") as d:
            d.write(f"{time.strftime('%F %T')} {metin.strip()}\n")


# ---------------------------------------------------------------- dil ve klavye

DILLER = {"tr": ("tr", "tr_TR.UTF-8"), "en": ("en_US", "en_US.UTF-8")}
KLAVYELER = {"trq": ("tr", ""), "trf": ("tr", "f"), "us": ("us", "")}


def _oku(dosya, grup, anahtar):
    try:
        return _calistir("kreadconfig6", "--file", dosya, "--group", grup, "--key", anahtar).strip()
    except ak.Hata:
        return ""


def _yaz(dosya, grup, anahtar, deger):
    """--notify: Plasma 6.5'ten beri KWin yeni klavyeyi bununla hemen alır."""
    son = ["--delete"] if deger is None else ["--", deger]
    _calistir("kwriteconfig6", "--file", dosya, "--group", grup, "--key", anahtar, "--notify", *son)


def klavye():
    """Etkin düzenin adı; bizim listede yoksa ya da birden fazlaysa boş."""
    duzen, tur = _oku("kxkbrc", "Layout", "LayoutList"), _oku("kxkbrc", "Layout", "VariantList")
    return next((ad for ad, d in KLAVYELER.items() if d == (duzen, tur)), "")


def klavye_sec(ad):
    duzen, tur = KLAVYELER[ad]
    _yaz("kxkbrc", "Layout", "DisplayNames", None)
    _yaz("kxkbrc", "Layout", "VariantList", tur or None)
    _yaz("kxkbrc", "Layout", "LayoutList", duzen)
    _yaz("kxkbrc", "Layout", "Use", "true")  # en son: okuyan taraf hepsini birlikte görsün


def _dilden(metin):
    kod = re.split(r"[:_.]", metin)[0].lower()
    return kod if kod in DILLER else ""


def dil():
    """Oturumun dili (bir sonraki girişte geçerli olacak seçim)."""
    return _dilden(_oku("plasma-localerc", "Translations", "LANGUAGE")
                   or _oku("plasma-localerc", "Formats", "LANG") or os.environ.get("LANG", ""))


def acik_dil():
    """Şu an ekranda olan dil."""
    return _dilden(os.environ.get("LANGUAGE") or os.environ.get("LANG", ""))


def dil_sec(ad):
    ceviri, yerel = DILLER[ad]
    kurulu = {s.strip().lower().replace("utf8", "utf-8") for s in _calistir("locale", "-a").splitlines()}
    if yerel.lower() not in kurulu:
        raise ak.Hata("Bu dil bu bilgisayarda yok.")
    _yaz("plasma-localerc", "Formats", "LANG", yerel)
    _yaz("plasma-localerc", "Translations", "LANGUAGE", ceviri)
    # Ayarlar'ın yaptığı gibi hesap hizmetine de bildir. Olmazsa masaüstünün dili yine değişir.
    _basarili("busctl", "--system", "--timeout=8", "--allow-interactive-authorization=no", "call",
              "org.freedesktop.Accounts", f"/org/freedesktop/Accounts/User{os.getuid()}",
              "org.freedesktop.Accounts.User", "SetLanguages", "as", "1", yerel)


# ---------------------------------------------------------------- modlar

def _mod_oku(cikti):
    satirlar = cikti.strip().splitlines()
    if not satirlar or satirlar[0] not in ("standart", "eco", "sneak", "oyun"):
        raise ak.Hata("Mod değiştirilemedi, biraz sonra tekrar dene.")
    eksik = next((s[7:] for s in satirlar if s.startswith("eksik: ")), "")
    return satirlar[0], eksik


def mod():
    return _mod_oku(_calistir(MOD_KOMUTU, "durum"))


def mod_sec(ad):
    """(etkin mod, bu bilgisayarda yapılamayanlar)"""
    etkin, eksik = _mod_oku(_calistir(MOD_KOMUTU, ad, sure=180))
    if etkin != ad:
        raise ak.Hata("Mod değiştirilemedi, biraz sonra tekrar dene.")
    return etkin, eksik


def usb_kulaklik_var(asound="/proc/asound"):
    """Hem hoparlörü hem mikrofonu olan bir USB ses aygıtı takılı mı? (Kulaklık alıcısı böyledir.)"""
    for kart in Path(asound).glob("card[0-9]*"):
        if (kart / "usbid").is_file() and any(kart.glob("pcm*p")) and any(kart.glob("pcm*c")):
            return True
    return False


# ---------------------------------------------------------------- programlar

@dataclasses.dataclass(frozen=True)
class Program:
    ad: str
    kimlik: str  # Flatpak kimliği
    aciklama: str
    simge: str   # kendi çizdiğimiz, Mağaza'nın simgesi inene kadar
    secili: bool = False
    kaynak: str = "flathub"


ARTCRAFT = "ai.storyteller.artcraft-launcher"
# Kimlikler flathub.org sayfalarından doğrulandı (Aralık 2026)
PROGRAMLAR = (
    Program("Heroic Games Launcher", "com.heroicgameslauncher.hgl", "Epic ve GOG oyunların tek yerde",
            "heroic", True),
    Program("Discord", "com.discordapp.Discord", "Arkadaşlarınla sesli ve yazılı sohbet", "discord", True),
    Program("Spotify", "com.spotify.Client", "Müzik ve podcast dinle", "spotify", True),
    Program("OBS Studio", "com.obsproject.Studio", "Ekranını kaydet, canlı yayın yap", "obs", True),
    Program("LibreOffice", "org.libreoffice.LibreOffice", "Yazı, tablo ve sunum; Word ve Excel dosyalarını açar",
            "libreoffice", True),
    Program("Bottles (Şişeler)", "com.usebottles.bottles", "Windows programlarını Arristo'da açar. Çoğu çalışır, hepsi değil",
            "bottles"),
    Program("Boxes (Kutular)", "org.gnome.Boxes", "Pencere içinde ikinci bilgisayar. Windows 10 ya da başka bir sistemin ISO dosyasını sen indirirsin",
            "boxes"),
    Program("GIMP", "org.gimp.GIMP", "Fotoğraf düzenle", "gimp"),
    Program("Inkscape", "org.inkscape.Inkscape", "Logo ve çizim hazırla", "inkscape"),
    Program("Kdenlive", "org.kde.kdenlive", "Video kes, birleştir, düzenle", "kdenlive"),
    Program("Alpaca", "com.jeffser.Alpaca", "Bilgisayarında çalışan yapay zeka; modelleri sonra kendin seçersin",
            "alpaca"),
    Program("ArtCraft Launcher", ARTCRAFT,
            "Adobe benzeri açık kaynak tasarım programları. Erken aşamada, arayüzü İngilizce. Mağaza dışından gelir; "
            "bütün dosyalarına erişebilir ve bilgisayarında program çalıştırabilir",
            "artcraft", kaynak="artcraft"),
)


def boyut_coz(metin):
    """flatpak'ın yazdığı '309.0 MB' -> bayt. Anlaşılmazsa None."""
    m = re.fullmatch(r"([\d.,]+)\s*(bytes?|[kMG]B)", metin.replace("\u00a0", " ").strip())
    if not m:
        return None
    try:
        return int(float(m[1].replace(",", ".")) * {"k": 10 ** 3, "M": MB, "G": GB}.get(m[2][0], 1))
    except ValueError:
        return None


def boyut_yaz(bayt):
    if bayt >= GB:
        return f"{bayt / GB:.1f} GB".replace(".", ",").replace(",0 ", " ")
    return f"{max(1, round(bayt / MB))} MB"


def _flatpak_oku(*arg, sure=20):
    return subprocess.run(["flatpak", *arg], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=sure, check=False, text=True, errors="replace",
                          env={**os.environ, "LC_ALL": "C.UTF-8"})


def boyutlar():
    """Flathub'dan {kimlik: (inecek, diskte)}. Öğrenilemezse boş."""
    try:
        s = _flatpak_oku("remote-ls", "--system", "--app", "flathub",
                         "--columns=application,download-size,installed-size", sure=90)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    aranan, sonuc = {p.kimlik for p in PROGRAMLAR}, {}
    for satir in s.stdout.splitlines() if s.returncode == 0 else ():
        parca = [p.strip() for p in satir.split("\t")]
        if len(parca) == 3 and parca[0] in aranan and parca[0] not in sonuc:
            inen, yer = boyut_coz(parca[1]), boyut_coz(parca[2])
            if inen and yer:
                sonuc[parca[0]] = (inen, yer)
    return sonuc


def kurulu_olanlar():
    """Sistemde ya da bu hesapta kurulu olanların kimlikleri."""
    try:
        s = _flatpak_oku("list", "--app", "--columns=application")
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return {x.strip() for x in s.stdout.splitlines()} & {p.kimlik for p in PROGRAMLAR}


def kurulu_mu(kimlik, kapsam="--system"):
    try:
        return _flatpak_oku("info", kapsam, kimlik).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def magaza_simgesi(kimlik):
    """Mağaza'nın indirdiği gerçek simge varsa yolu. Program simgelerini biz dağıtmıyoruz."""
    yol = Path(FLATPAK_YERI, "appstream/flathub", platform.machine(), "active/icons/128x128", f"{kimlik}.png")
    return str(yol) if yol.is_file() else ""


def yer_hesabi(secilen, boyut):
    """(inecek bayt, gereken bayt, boyutu bilinmeyen var mı)"""
    inecek = sum(boyut[k][0] for k in secilen if k in boyut)
    diskte = sum(boyut[k][1] if k in boyut else BILINMEYEN for k in secilen)
    return inecek, diskte + PAY if secilen else 0, any(k not in boyut for k in secilen)


def bos_yer():
    yol = Path(FLATPAK_YERI)
    while not yol.exists():
        yol = yol.parent
    return shutil.disk_usage(yol).free


GENEL_HATA = "Kurulamadı. Biraz sonra tekrar dene."


def hata_metni(cikti):
    c = cikti.lower()
    if re.search(r"no space left|not enough disk|needs? .* more space", c):
        return "Diskte yeterli yer yok. Biraz yer açıp tekrar dene."
    if re.search(r"not allowed|not authorized|notauthorized|dismissed|authentication", c):
        return "İzin verilmedi. Program kurmak için yönetici hesabının şifresi gerekiyor."
    if re.search(r"gpg|signature", c):
        return "İnen dosya doğrulanamadı, güvenlik için kurulmadı. Biraz sonra tekrar dene."
    if re.search(r"resolve|could not connect|unreachable|connection|timed? ?out|\[(6|7|28|35|56)\]|"
                 r"unable to load summary|network", c):
        return "İnternete ulaşılamadı. Bağlanınca tekrar dene."
    if re.search(r"nothing matches|no remote refs|not found in remote", c):
        return "Bu program şu an mağazada bulunamadı."
    return GENEL_HATA


def _magazayi_hazirla(iptal):
    """İlk açılışta mağaza adresini ekleyen hizmet henüz bitmemiş olabilir."""
    try:
        s = _flatpak_oku("remotes", "--system", "--columns=name")
    except (OSError, subprocess.TimeoutExpired):
        return
    if "flathub" not in s.stdout.split() and os.path.exists(ak.FLATHUB):
        ak._flatpak(["remote-add", "--system", "--if-not-exists", "flathub", ak.FLATHUB], iptal)


def flathub_kur(program, iptal=None, ilerle=None):
    _magazayi_hazirla(iptal)
    # --noninteractive yok: yönetici olmayan hesapta izin penceresi açılabilsin
    kod, cikti = ak._flatpak(["install", "--system", "-y", "--or-update", "--app", "flathub", program.kimlik],
                             iptal, ilerle)
    if kod == 0 and kurulu_mu(program.kimlik):
        return
    gunluge_yaz(f"{program.kimlik} (kod {kod}): {cikti[-3000:]}")
    raise ak.Hata(hata_metni(cikti) if kod else GENEL_HATA)


# --- ArtCraft: Flathub'da yok, projenin GitHub yayınından

ARTCRAFT_SAYFASI = "https://github.com/storytold/craft-launcher/releases/latest"
ARTCRAFT_KOKU = "https://github.com/storytold/craft-launcher/releases"
ARTCRAFT_SINIRI = 400 * MB
ARTCRAFT_ELLE = "Otomatik indirilemedi. İndirme sayfasını açıp inen dosyayı Program Kur ile kurabilirsin."


def _guvenli_adres(adres):
    u = urlsplit(adres)
    sunucu = u.hostname or ""
    return u.scheme == "https" and (sunucu == "github.com" or sunucu.endswith(".githubusercontent.com"))


class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    """Başka siteye ya da şifresiz adrese yönlendirmeyi izlemez."""

    def redirect_request(self, istek, dosya, kod, mesaj, basliklar, yeni):
        if not _guvenli_adres(yeni):
            raise ak.Hata(ARTCRAFT_ELLE)
        return super().redirect_request(istek, dosya, kod, mesaj, basliklar, yeni)


def _ac(adres):
    if not _guvenli_adres(adres):
        raise ak.Hata(ARTCRAFT_ELLE)
    istek = urllib.request.Request(adres, headers={"User-Agent": "Arristo"})
    return urllib.request.build_opener(_Yonlendirme).open(istek, timeout=30)


def ozet_bul(metin, dosya):
    """SHA256SUMS.txt içinden dosyanın özeti."""
    for satir in metin.splitlines():
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(\S+)", satir.strip())
        if m and m[2] == dosya:
            return m[1].lower()
    return ""


def artcraft_indir(dizin, iptal=None, ilerle=None, ac=_ac):
    """Son sürümü indirir, özetini doğrular. (yol, sürüm)"""
    with ac(ARTCRAFT_SAYFASI) as y:  # yönlendirildiği adres son sürümü söyler
        m = re.fullmatch(re.escape(ARTCRAFT_KOKU) + r"/tag/v(\d+(?:\.\d+){1,3})", y.geturl())
    if not m:
        raise ak.Hata(ARTCRAFT_ELLE)
    surum = m[1]
    ad = f"artcraft-launcher-{surum}-linux-{platform.machine()}.flatpak"
    with ac(f"{ARTCRAFT_KOKU}/download/v{surum}/SHA256SUMS.txt") as y:
        beklenen = ozet_bul(y.read(256 * 1024).decode("utf-8", "replace"), ad)
    if not beklenen:
        raise ak.Hata(ARTCRAFT_ELLE)
    hedef, ozet, inen = Path(dizin) / ad, hashlib.sha256(), 0
    with ac(f"{ARTCRAFT_KOKU}/download/v{surum}/{ad}") as y, open(hedef, "xb") as c:
        uzunluk = str(y.headers.get("Content-Length") or "")
        boy = int(uzunluk) if uzunluk.isdecimal() else 0
        while parca := y.read(256 * 1024):
            if iptal and iptal.is_set():
                raise ak.Iptal
            inen += len(parca)
            if inen > ARTCRAFT_SINIRI:
                raise ak.Hata(ARTCRAFT_ELLE)
            ozet.update(parca)
            c.write(parca)
            if ilerle and boy:
                ilerle(min(inen / boy, 1))
    if ozet.hexdigest() != beklenen:
        raise ak.Hata("İnen dosya bozuk çıktı, kurulmadı. Biraz sonra tekrar dene.")
    return hedef, surum


def artcraft_kur(program, iptal=None, ilerle=None):
    gecici = Path(tempfile.mkdtemp(dir=ak.onbellek(), prefix="arsiv-"))
    ilerle = ilerle or (lambda _oran: None)
    try:
        yol, surum = artcraft_indir(gecici, iptal, lambda o: ilerle(o * 0.4))
        d = ak.incele(yol)
        if d.tur != "flatpak" or d.flatpak_kimlik != program.kimlik or not d.kurulabilir:
            raise ak.Hata(ARTCRAFT_ELLE)
        d.ad, d.surum = program.ad, surum
        try:
            ak.flatpak_kur(d, iptal, lambda o: ilerle(0.4 + o * 0.6))
        except ak.Hata as h:  # Program Kur'un cümleleri "mağazadan kur" diyor, bu mağazada yok
            metin = str(h)
            raise ak.Hata(ARTCRAFT_ELLE if "mağaza" in metin or "dosyayı" in metin else metin) from h
        if not kurulu_mu(program.kimlik, "--user"):
            raise ak.Hata(ARTCRAFT_ELLE)
    except (urllib.error.HTTPError, ValueError) as h:
        gunluge_yaz(f"artcraft: {h}")
        raise ak.Hata(ARTCRAFT_ELLE) from h
    except OSError as h:  # URLError ve zaman aşımı da bunun içinde
        gunluge_yaz(f"artcraft: {h}")
        if h.errno == 28:
            raise ak.Hata("Diskte yeterli yer yok. Biraz yer açıp tekrar dene.") from h
        raise ak.Hata("İnternete ulaşılamadı. Bağlanınca tekrar dene.") from h
    finally:
        shutil.rmtree(gecici, ignore_errors=True)


KURUCULAR = {"flathub": flathub_kur, "artcraft": artcraft_kur}


# ---------------------------------------------------------------- kurulum sırası

@dataclasses.dataclass
class Durum:
    ad: str = "yok"  # yok, bekliyor, kuruluyor, kuruldu, hata
    oran: float = 0.0
    mesaj: str = ""


class Sira:
    """Seçilen programları arka planda tek tek kurar.

    haber(kimlik) her değişiklikte, bitti() sıra boşalınca iş kolundan çağrılır; pencere
    bunları GLib.idle_add ile kendi koluna alır.
    """

    def __init__(self, haber=lambda _k: None, bitti=lambda: None, kurucular=None):
        self.durum = {p.kimlik: Durum() for p in PROGRAMLAR}
        self.haber, self.bitti = haber, bitti
        self.kurucular = kurucular or KURUCULAR
        self.kilit = threading.Lock()
        self.bekleyen, self.tur = [], []
        self.iptal = threading.Event()
        self.kol = None

    @property
    def calisiyor(self):
        return self.kol is not None

    def kurulu_isaretle(self, kimlikler):
        for k in kimlikler:
            if self.durum[k].ad in ("yok", "hata"):
                self.durum[k] = Durum("kuruldu", 1)

    def ekle(self, kimlikler):
        with self.kilit:
            yeni = [p for p in PROGRAMLAR if p.kimlik in kimlikler and self.durum[p.kimlik].ad in ("yok", "hata")]
            if not yeni:
                return
            if self.kol is None:
                self.tur = []
                self.iptal.clear()
            for p in yeni:
                self.durum[p.kimlik] = Durum("bekliyor")
            self.bekleyen += yeni
            self.tur += [p.kimlik for p in yeni if p.kimlik not in self.tur]
            if self.kol is None:
                self.kol = threading.Thread(target=self._calis, daemon=True)
                self.kol.start()
        for p in yeni:
            self.haber(p.kimlik)

    def durdur(self):
        self.iptal.set()

    def ozet(self):
        """Bu turdaki (biten, başarısız, toplam, genel oran)"""
        d = [self.durum[k] for k in self.tur]
        biten = sum(x.ad == "kuruldu" for x in d)
        olmayan = sum(x.ad == "hata" for x in d)
        oran = sum(1 if x.ad in ("kuruldu", "hata", "yok") else x.oran for x in d) / max(len(d), 1)
        return biten, olmayan, len(d), oran

    def simdiki(self):
        return next((p for p in PROGRAMLAR if self.durum[p.kimlik].ad == "kuruluyor"), None)

    def _calis(self):
        while True:
            with self.kilit:
                if self.iptal.is_set():
                    birakilan, self.bekleyen = self.bekleyen, []
                    for p in birakilan:
                        self.durum[p.kimlik] = Durum()
                else:
                    birakilan = []
                if not self.bekleyen:
                    self.kol = None
                    break
                p = self.bekleyen.pop(0)
                self.durum[p.kimlik] = Durum("kuruluyor")
            self.haber(p.kimlik)
            self.durum[p.kimlik] = self._kur(p)
            self.haber(p.kimlik)
        for p in birakilan:
            self.haber(p.kimlik)
        self.bitti()

    def _kur(self, p):
        def ilerle(oran):
            d = self.durum[p.kimlik]
            if oran - d.oran >= 0.01:  # geri gitmesin, pencereyi de boğmasın
                d.oran = min(oran, 1)
                self.haber(p.kimlik)
        try:
            self.kurucular[p.kaynak](p, self.iptal, ilerle)
            return Durum("kuruldu", 1)
        except ak.Iptal:
            return Durum()
        except ak.Hata as h:
            return Durum("hata", mesaj=str(h))
        except Exception as h:  # noqa: BLE001 - sıra bir program yüzünden takılmasın
            gunluge_yaz(f"{p.kimlik}: {type(h).__name__}: {h}")
            return Durum("hata", mesaj=GENEL_HATA)


# ---------------------------------------------------------------- Steam

def steam_girisi_var():
    """Steam'e daha önce giriş yapılmış mı? Hesap bilgisi okunup saklanmaz."""
    with contextlib.suppress(OSError):
        ham = (ak.veri() / "Steam/config/loginusers.vdf").read_bytes()[:65536]
        return bool(re.search(rb'"\d{17}"', ham))
    return False
