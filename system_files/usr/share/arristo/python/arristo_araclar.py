"""Araçlar penceresinin arka tarafı: hangi araç görünür, nasıl çalışır, sonuç ne demek.

Araçların kendisi Bazzite'ın yafti.yml dosyasından, yazıları tr.yml dosyasından gelir.
Yalnızca IZINLI tablosundakiler görünür: Bazzite'a geçirenler, terminalde soru soranlar,
sisteme paket ekleyenler ve Türkçesi olmayanlar bilerek dışarıda kalır. Bazzite bir aracın
komutunu beklenmedik biçimde değiştirirse o araç da görünmez.
"""
import contextlib
import glob
import os
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, field

KATALOGLAR = ("/usr/share/yafti/yafti.yml", "/usr/share/bazzite-portal/tools.yml")
CEVIRI = "/usr/share/yafti/locale/tr.yml"
SIFRE_PENCERESI = "/usr/bin/ksshaskpass"
DURUM_SURESI = 15

BOLUMLER = (  # kimlik, tr.yml'deki ekran, simge
    ("yonet", "Manage Bazzite", "computer-symbolic"),
    ("sorun", "Troubleshoot", "applications-engineering-symbolic"),
    ("ince", "Tweak Systems", "preferences-other-symbolic"),
    ("program", "Install Applications", "folder-download-symbolic"),
    ("medya", "Get Media Apps", "video-x-generic-symbolic"),
)

# Durum sözcüğü -> ekranda yazan
DURUM_ADLARI = {"enable": "Açık", "disable": "Kapalı", "install": "Kurulu", "uninstall": "Kurulu değil",
                "create": "Açık", "remove": "Kapalı", "virt-on": "Açık", "virt-off": "Kapalı",
                "init": "Kurulu", "reset": "Kurulu değil", "enable-manifest": "Açık",
                "force-enable": "Açık (zorla)"}

# "ujust ad", "ujust ad seçenek", "ujust ad "Bir Ad"" ya da hizmet açıp kapama. Başka hiçbir şey çalışmaz.
GUVENLI_KOMUT = re.compile(r'ujust [\w-]+(?: (?:[\w-]+|"[\w +.-]+"))?|sudo systemctl (?:enable|disable) --now [\w.@-]+')


@dataclass
class Izin:
    bolum: str
    secenekler: dict = field(default_factory=dict)  # upstream seçenek adı -> onay metni ("" sormaz)
    onay: str = ""             # seçeneksiz araç için
    sonra: str = ""            # bitince yapılması gereken: bilgisayar, oturum, steam ya da cümlenin kendisi
    kosul: str = ""            # yalnız bu donanımda ya da program varken görünür
    durum: str = ""            # Bazzite'ın durum komutu yoksa veya yanlışsa bizimki
    durum_hemen: bool = True   # iş bitince durum komutu yeni hali gösteriyor mu?
    durum_adlari: dict = field(default_factory=dict)
    basari: str = ""           # çıkış kodu güvenilmezse çıktıda aranan iz
    kod_onemsiz: bool = False
    komut: str = ""            # Bazzite'ınki yerine bizim komutumuz (seçeneksiz araç)
    komutlar: dict = field(default_factory=dict)  # Bazzite'ta olmayan kendi aracımız: seçenek adı -> komut
    dugme: str = "Çalıştır"


def _iki_kosul(program, cekirdek, var, yok):
    """Hem program hem çekirdek ayarı aranır. Yalnız biri varsa kurulum yarım kalmıştır: iki düğme de açık kalır."""
    return (f"n=0; {program} >/dev/null 2>&1 && n=1; rpm-ostree kargs 2>/dev/null | tr ' ' '\\n' | grep -qxF '{cekirdek}' "
            f"&& n=$((n+2)); case $n in 3) echo {var};; 0) echo {yok};; *) echo {YARIM};; esac")


YARIM = "yarim"
# Sırada bir güncelleme değil de dönülecek eski sürüm varsa silme: geri dönüş kaybolur
IPTAL = ("if rpm-ostree status --json | jq -e '.deployments[0] | .booted or .staged' >/dev/null; "
         "then rpm-ostree cleanup -p; else echo GERI-SIRADA; exit 1; fi")
SES = "/usr/libexec/arristo-ses"
ACKAPA = {"enable": "", "disable": ""}
MEDYA = Izin("medya", kosul="steam-kurulu", dugme="Steam'e ekle", sonra="steam",
             basari=r"Added .* to Steam successfully")

IZINLI = {
    # Arristo'yu yönet
    "update-bazzite": Izin("yonet", komut="arristo-guncelleme", dugme="Güncelleme penceresini aç"),
    "hide-grub": Izin("yonet", {"hide": "", "unhide": "", "show": ""}, basari=r"GRUB menu is now set"),
    "regenerate-grub": Izin("yonet", onay="Açılış menüsü yeniden hazırlanır. Bu bir iki dakika sürebilir, "
                            "bitmeden bilgisayarı kapatma.", sonra="bilgisayar"),
    "Reboot to UEFI": Izin("yonet", onay="Bilgisayar hemen yeniden başlar ve BIOS/UEFI ayarları açılır. "
                           "Açık işlerini kaydet.", komut="systemctl reboot --firmware-setup",
                           dugme="Yeniden başlat ve aç"),
    "cancel-pending-deployment": Izin("yonet", onay="Yeniden başlatınca kurulacak olan güncelleme silinir. "
                                      "Şu an kullandığın sürüm değişmez.", komut=IPTAL,
                                      dugme="İptal et"),
    "reset-bazzite": Izin("yonet", onay="Sisteme sonradan eklenen paketler kaldırılır. Dosyaların, oyunların ve "
                          "Mağaza'dan kurduğun programlar kalır.", komut="rpm-ostree reset", dugme="Paketleri kaldır",
                          sonra="bilgisayar"),
    "wake-on-lan": Izin("yonet", ACKAPA),
    "cec-sleep-standby": Izin("yonet", ACKAPA),
    # Sorun gider
    "restart-pipewire": Izin("sorun", dugme="Yeniden başlat"),
    "fix-proton-hang": Izin("sorun", onay="Açık olan bütün Windows oyunları ve programları hemen kapanır. "
                            "Kaydedilmemiş ilerleme kaybolur.", kod_onemsiz=True, dugme="Hepsini kapat"),
    "fix-reset-steam": Izin("sorun", onay="Steam kapanır, kendi dosyaları silinip yeniden indirilir ve hesabından "
                            "çıkış yapılır. Oyunların, kayıtların ve müziklerin silinmez.", kosul="steam-kurulu",
                            dugme="Steam'i sıfırla"),
    "bluetooth-headset-mic": Izin("sorun", ACKAPA, durum_adlari={"enable": "Mikrofon profili kapalı",
                                                                 "disable": "Mikrofon profili açık"}),
    "inputplumber": Izin("sorun", ACKAPA, kosul="inputplumber",
                         durum="systemctl is-enabled --quiet inputplumber.service && echo enable || echo disable"),
    "update-nvidia-runtime": Izin("sorun", kosul="nvidia", dugme="Güncelle"),
    "get-logs": Izin("sorun", onay="Sistem kayıtların herkese açık bir internet sayfasına yüklenir. İçinde bilgisayarının "
                     "adı, kullanıcı adın ve kullandığın programlar yazabilir. Bağlantıyı yalnızca yardım aldığın "
                     "kişiye ver.", dugme="Topla ve yükle", basari=r"(?m)^System Information:\s*https?://"),
    # İnce ayarlar
    "arristo-ses": Izin("ince", ACKAPA, komutlar={"enable": f"{SES} ac", "disable": f"{SES} kapat"},
                        durum=f"{SES} durum"),
    "steam-icons": Izin("ince", onay="Steam'in masaüstüne koyduğu oyun kısayolları silinir. Oyunlar silinmez.",
                        komut="arristo-araclar --steam-simgeleri", dugme="Temizle"),
    "automounting": Izin("ince", ACKAPA),
    "virtual-audio-channels": Izin("ince", {"create": "", "remove": ""}, sonra="oturum"),
    "virtual-headphone-surround": Izin("ince", ACKAPA, sonra=
                                       "Önce «Ses hizmetini yeniden başlat» aracını çalıştır. Açtıysan sonra ses "
                                       "çıkışı olarak «Sanal çevresel ses» seçeneğini seç."),
    "global-dlss": Izin("ince", ACKAPA, kosul="nvidia", sonra="oturum",
                        durum='[[ -f "$HOME/.config/environment.d/99-proton-dlss.conf" ]] '
                              "&& echo enable || echo disable"),
    "global-fsr4": Izin("ince", {"enable-manifest": "", "disable": ""}, kosul="amd", sonra="oturum"),
    "configure-amd-hdmi21": Izin("ince", {
        "enable": "Bazı ekranlarda titreme ya da görüntü kopması olabilir. Olursa açılış menüsünden önceki sürümü "
                  "seçip bu ayarı kapatabilirsin.", "disable": ""}, kosul="amd", sonra="bilgisayar", durum_hemen=False),
    "virtualization": Izin("ince", {
        "virt-on": "Sanal makine programı (virt-manager) indirilir ve çekirdek ayarı değişir.",
        "virt-off": "Sanal makine programı kaldırılır. Oluşturduğun sanal makinelerin diskleri silinmez."},
        sonra="bilgisayar",
        durum=_iki_kosul("flatpak info --system org.virt_manager.virt-manager", "kvm.ignore_msrs=1", "virt-on", "virt-off")),
    # Program kur
    "sunshine": Izin("program", {
        "enable": "", "portal": "", "uninstall": "Sunshine ve bütün ayarları silinir."},
        durum_adlari={"disable": "Kurulu, kapalı"}),
    "lsfg-vk v2": Izin("program", {"install": "Kare üretme için Steam'de satılan Lossless Scaling programına sahip olman "
                                   "gerekir.", "uninstall": ""}),
    "opentabletdriver": Izin("program", {"install": "Sürücü indirilir ve çekirdek ayarı değişir.", "uninstall": ""},
                             sonra="bilgisayar",
                             durum=_iki_kosul("flatpak info net.opentabletdriver.OpenTabletDriver",
                                              "modprobe.blacklist=hid_uclogic", "install", "uninstall")),
    "waydroid": Izin("program", {
        "init": "Android sistemi indirilir. Yaklaşık 1 GB'tır, internet hızına göre uzun sürebilir.",
        "reset": "Waydroid'deki bütün Android uygulamaları ve içlerindeki veriler silinir. Geri alınamaz."},
        kosul="waydroid", durum="[[ -f /var/lib/waydroid/waydroid.cfg ]] && echo init || echo reset"),
    # Film, dizi ve müzik (Türkiye'de açık olmayan servisler bilerek yok)
    **{ad: MEDYA for ad in ("netflix", "disney-plus", "amazon-prime-video", "hbo-max", "apple-tv", "youtube",
                            "youtube-music", "curiosity-stream", "vimeo", "plex-htpc", "jellyfin")},
}

SONRA = {
    "bilgisayar": "Değişikliğin geçerli olması için bilgisayarını yeniden başlat.",
    "oturum": "Değişikliğin geçerli olması için oturumu kapatıp aç.",
    "steam": "Steam kütüphanende görünür. Görünmezse Steam'i kapatıp aç.",
}

HATALAR = (  # çıktıdaki iz -> kullanıcıya söylenecek
    (r"GERI-SIRADA", "Bekleyen bir güncelleme yok. Yeniden başlatınca önceki sürüme dönülecek, o sürüm silinmedi."),
    (r"No active Ethernet interface", "Kablolu ağ bağlantısı bulunamadı. Ağ kablosunu takıp tekrar dene."),
    (r"a (?:password|terminal) is required|parola gerek|incorrect password|yanlış parola|askpass|not authorized"
     r"|authentication (?:failed|is required)|request dismissed", "Yönetici izni verilmedi."),
    (r"no space left|not enough (?:disk )?space", "Diskte yeterli yer yok. Biraz yer açıp tekrar dene."),
    (r"could not resolve|not reachable|network is unreachable|connection (?:refused|timed out|reset)|check your internet"
     r"|download failed|unable to load summary", "İnternete ulaşılamadı. Bağlantını kontrol edip tekrar dene."),
    (r"transaction in progress", "Arka planda bir güncelleme sürüyor. Bitince tekrar dene."),
    (r"does not contain recipe|command not found|komut bulunamadı", "Bu araç, kullandığın sürümde çalışmıyor."),
    (r"no changes (?:were )?made", "Bir değişiklik yapılmadı."),
)
GENEL_HATA = "İşlem tamamlanamadı. Ayrıntılar bölümündeki yazı, yardım isterken işe yarar."


@dataclass
class Secenek:
    kimlik: str
    ad: str
    komut: str
    onay: str = ""


@dataclass
class Arac:
    kimlik: str
    bolum: str
    ad: str
    aciklama: str
    izin: Izin
    secenekler: list
    durum_komutu: str = ""


def _yaml(yol):
    import yaml
    try:
        with open(yol, encoding="utf-8") as f:
            veri = yaml.load(f, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    except (OSError, yaml.YAMLError):
        return {}
    return veri if isinstance(veri, dict) else {}


def komut_sadelestir(betik):
    """Terminal için eklenmiş "Press Enter" kuyruğunu ve İngilizce yad penceresini çıkarır."""
    betik = re.sub(r";\s*status=\$\?;.*?exit \$status\s*$", "", betik.strip(), flags=re.S)
    if betik.startswith("yad --info"):
        betik = betik.rpartition(" && ")[2]
    return re.sub(r"\s*>&\s*/dev/null$", "", betik).strip()


def kosul_var(ad):
    if not ad:
        return True
    if ad == "nvidia":
        return os.path.exists("/proc/driver/nvidia/version")
    if ad == "amd":
        for yol in glob.glob("/sys/class/drm/card[0-9]*/device/vendor"):
            with contextlib.suppress(OSError), open(yol, encoding="ascii") as f:
                if f.read().strip() == "0x1002":
                    return True
        return False
    if ad == "steam-kurulu":
        return os.path.isdir(os.path.expanduser("~/.local/share/Steam"))
    if ad == "inputplumber":
        return os.path.exists("/usr/lib/systemd/system/inputplumber.service")
    return bool(shutil.which(ad))


def araclar(katalog=None, ceviri=None, kosul=kosul_var):
    """Gösterilecek araçlar, IZINLI tablosundaki sırayla."""
    if katalog is None:
        katalog = _yaml(next((y for y in KATALOGLAR if os.path.exists(y)), KATALOGLAR[0]))
    ceviri = (_yaml(CEVIRI) if ceviri is None else ceviri).get("actions") or {}
    kaynak = {a.get("id"): a for e in katalog.get("screens") or [] for a in e.get("actions") or []}
    sonuc = []
    for kimlik, izin in IZINLI.items():
        tr, a = ceviri.get(kimlik), kaynak.get(kimlik)
        if not tr or not tr.get("title") or not kosul(izin.kosul):
            continue
        secenekler = []
        if izin.komut:
            secenekler = [Secenek("", izin.dugme, izin.komut, izin.onay)]
        elif not a and not izin.komutlar:
            continue
        elif izin.secenekler:
            betikler = izin.komutlar or {o.get("id"): o.get("script") or "" for o in a.get("options") or []}
            for o, onay in izin.secenekler.items():
                komut = komut_sadelestir(betikler.get(o, ""))
                ad = ((tr.get("options") or {}).get(o) or {}).get("label")
                if ad and (izin.komutlar or GUVENLI_KOMUT.fullmatch(komut)):
                    secenekler.append(Secenek(o, ad, komut, onay))
        else:
            komut = komut_sadelestir(a.get("script") or "")
            if GUVENLI_KOMUT.fullmatch(komut):
                secenekler = [Secenek("", izin.dugme, komut, izin.onay)]
        if not secenekler:
            continue
        durum = izin.durum
        if not durum and izin.secenekler and a:
            aday = (a.get("status_script") or "").strip()
            durum = aday if re.fullmatch(r"ujust [\w-]+ status(?: portal)?", aday) else ""
        sonuc.append(Arac(kimlik, izin.bolum, tr["title"], tr.get("description") or "", izin, secenekler, durum))
    return sonuc


def bolumler(liste, ceviri=None):
    ekranlar = (_yaml(CEVIRI) if ceviri is None else ceviri).get("screens") or {}
    for kimlik, ekran, simge in BOLUMLER:
        icindekiler = [a for a in liste if a.bolum == kimlik]
        e = ekranlar.get(ekran) or {}
        if icindekiler and e.get("title"):
            yield kimlik, e["title"], e.get("description") or "", simge, icindekiler


def sadelestir(metin):
    """Arama için: büyük küçük harf ve Türkçe harf farkını kaldırır."""
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    return metin.translate(str.maketrans("ıçğöşüâîû", "icgosuaiu"))


def ara(liste, metin):
    sozler = sadelestir(metin).split()
    return [a for a in liste if all(s in sadelestir(f"{a.ad} {a.aciklama}") for s in sozler)]


# ---------------------------------------------------------------- çalıştırma

def _ortam():
    ortam = {**os.environ, "TERM": "dumb", "SUDO_PROMPT": "Bu değişiklik için şifreni yaz:"}
    if os.path.exists(SIFRE_PENCERESI):
        # Terminal olmadığı için sudo şifreyi bu pencereyle sorar
        ortam["SUDO_ASKPASS"] = SIFRE_PENCERESI
    return ortam


def durum_oku(arac):
    """Seçenek adı olarak şu anki durum, bilinmiyorsa boş."""
    if not arac.durum_komutu:
        return ""
    try:
        s = subprocess.run(["bash", "-c", arac.durum_komutu], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors="replace", timeout=DURUM_SURESI, env=_ortam(), start_new_session=True,
                           cwd=os.path.expanduser("~"), check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    satirlar = s.stdout.split()
    return satirlar[-1] if satirlar else ""


def durum_adi(arac, durum):
    return arac.izin.durum_adlari.get(durum) or DURUM_ADLARI.get(durum, "")


def temizle(satir):
    """Renk kodlarını ve satır başına dönen ilerleme yazılarını sadeleştirir."""
    satir = re.sub(r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-_])", "", satir)
    return "".join(h for h in satir.rstrip().rpartition("\r")[2] if h.isprintable() or h == "\t")


def calistir(komut, satir_geldi=lambda s: None):
    """Komutu terminalsiz çalıştırır. (çıkış kodu, çıktı) döndürür.

    Komutun arkada bıraktığı programlar (ör. yeniden açılan Steam) çıktı borusunu açık
    tutabilir, bu yüzden borunun kapanması değil komutun bitmesi beklenir.
    """
    surec = subprocess.Popen(["bash", "-c", komut], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=_ortam(), start_new_session=True,
                             cwd=os.path.expanduser("~"))
    satirlar = []

    def oku():
        for ham in iter(surec.stdout.readline, b""):
            satir = temizle(ham.decode("utf-8", "replace"))
            if satir:
                satirlar.append(satir)
                satir_geldi(satir)
    okuyan = threading.Thread(target=oku, daemon=True)
    okuyan.start()
    kod = surec.wait()
    okuyan.join(timeout=2)
    if not okuyan.is_alive():
        surec.stdout.close()
    return kod, "\n".join(satirlar)


def degerlendir(arac, secenek, kod, cikti, durum=""):
    """(tamam mı, kullanıcıya söylenecek cümle)"""
    izin = arac.izin
    bilinen = {s.kimlik for s in arac.secenekler}
    if secenek.kimlik and durum and izin.durum_hemen and secenek.kimlik in DURUM_ADLARI:
        # Bazzite'ın bazı araçları hata olsa da 0 döndürüyor, bu yüzden gerçek durum da tutmalı
        tamam = kod == 0 and (durum == secenek.kimlik or durum not in (*bilinen, YARIM))
    elif izin.basari:
        tamam = bool(re.search(izin.basari, cikti))
    else:
        tamam = izin.kod_onemsiz or kod == 0
    if tamam and not izin.kod_onemsiz and kod == 0:
        # Durumu okunamayan araçta "değişiklik yapılmadı" yazısını başarı sayma
        if not durum and re.search(r"no changes (?:were )?made|No active Ethernet", cikti, re.I):
            tamam = False
    if tamam:
        return True, SONRA.get(izin.sonra, izin.sonra)
    for iz, soz in HATALAR:
        if re.search(iz, cikti, re.I):
            return False, soz
    if kod in (126, 127):  # pkexec: pencere kapatıldı ya da izin çıkmadı
        return False, "Yönetici izni verilmedi."
    return False, GENEL_HATA


def baglantilar(cikti):
    """Kayıt toplama aracının verdiği internet adresleri."""
    return list(dict.fromkeys(re.findall(r"https?://\S+[\w/]", cikti)))


def steam_simgelerini_sil(masaustu):
    """Masaüstündeki Steam oyun kısayollarını siler, silinen sayısını döndürür."""
    sayi = 0
    for yol in glob.glob(os.path.join(glob.escape(masaustu), "*.desktop")):
        with contextlib.suppress(OSError):
            if os.path.islink(yol):
                continue
            with open(yol, encoding="utf-8", errors="replace") as f:
                if re.search(r"^Exec=\S*steam\S* steam://rungameid/\d+", f.read(), re.M):
                    os.unlink(yol)
                    sayi += 1
    return sayi
