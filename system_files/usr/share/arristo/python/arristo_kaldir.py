"""Menüdeki bir programın nasıl kaldırılacağını bulur ve kaldırır. Pencere kodu yok."""
import configparser
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

import arristo_kurulum as ak

SISTEM_FLATPAK = "/var/lib/flatpak"
STEAM_OYUNU = re.compile(r"steam://rungameid/(\d+)")

# Program silinince dosyaların başına ne geldiği, onay penceresinde yazar
ACIKLAMA = {
    "appimage": "Program menüden kalkar ve Çöp Kutusu'na taşınır.",
    "windows": "Program ve içindeki kayıtlar (örneğin oyun kayıtları) Çöp Kutusu'na taşınır.",
    "flatpak": "Program bilgisayardan kaldırılır. Ayarların durur, tekrar kurarsan geri gelir.",
}


@dataclass
class Program:
    tur: str           # flatpak-system, flatpak-user, arristo, steam, kisayol, sistem, yok
    ad: str = ""
    simge: str = ""
    kimlik: str = ""   # flatpak adı, Program Kur kimliği veya Steam oyun numarası
    neden: str = ""    # kaldırılamıyorsa kullanıcıya söylenecek tek cümle
    aciklama: str = ""

    @property
    def kaldirilabilir(self):
        return self.tur in ("flatpak-system", "flatpak-user", "arristo")


def uygulama_dizinleri():
    yollar = [ak.veri() / "applications",
              Path(os.environ.get("FLATPAK_USER_DIR") or ak.veri() / "flatpak") / "exports/share/applications"]
    for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"):
        if d:
            yollar.append(Path(d) / "applications")
    return [*yollar, Path(SISTEM_FLATPAK) / "exports/share/applications", Path("/usr/share/applications")]


def dosya_bul(girdi):
    """Dock'un verebileceği her biçimi kabul eder: x.desktop, x, applications:x.desktop, dosya yolu, file://."""
    girdi = girdi.strip()
    if girdi.startswith("file://"):
        girdi = unquote(urlsplit(girdi).path)
    if girdi.startswith("/"):
        yol = Path(girdi)
        return yol if yol.suffix == ".desktop" and yol.is_file() else None
    ad = girdi.removeprefix("applications:")
    ad = ad if ad.endswith(".desktop") else ad + ".desktop"
    if "/" in ad or ad.startswith("."):
        return None
    for dizin in uygulama_dizinleri():
        for aday in (dizin / ad, dizin / ad.replace("-", "/", 1)):  # alt klasördeki dosyalar "-" ile adlanır
            if aday.is_file():
                return aday
    return None


def _oku(yol):
    p = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",),
                                  comment_prefixes=("#",), allow_no_value=True)
    p.optionxform = str
    try:
        p.read_string(yol.read_text(encoding="utf-8", errors="replace"))
        return dict(p["Desktop Entry"])
    except (OSError, configparser.Error, KeyError):
        return None


def _flatpak_yeri(kimlik):
    """Kurulu olduğu yer: kullanıcınınki varsa o, yoksa sistem geneli."""
    kullanici = Path(os.environ.get("FLATPAK_USER_DIR") or ak.veri() / "flatpak")
    for tur, dizin in (("flatpak-user", kullanici), ("flatpak-system", Path(SISTEM_FLATPAK))):
        if os.path.lexists(dizin / "app" / kimlik):
            return tur
    return None


def bul(girdi):
    yol = dosya_bul(girdi)
    d = _oku(yol) if yol else None
    if not d:
        return Program("yok", neden="Bu program bulunamadı, daha önce kaldırılmış olabilir.")
    ad = ak.temiz(d.get("Name[tr]") or d.get("Name")) or yol.stem
    simge = d.get("Icon") or ""
    ortak = {"ad": ad, "simge": simge}
    kayitli = {k["kimlik"]: k for k in ak.kurulanlar()}

    kimlik = d.get("X-Arristo-Kimlik") or ""
    if kimlik in kayitli and yol == ak.masaustu_yolu(kimlik):
        return Program("arristo", kimlik=kimlik, aciklama=ACIKLAMA[kayitli[kimlik]["tur"]], **ortak)

    flatpak = d.get("X-Flatpak") or ""
    if ak.FLATPAK_KIMLIK.fullmatch(flatpak) and (tur := _flatpak_yeri(flatpak)):
        if tur == "flatpak-user":
            for k in kayitli.values():
                if k.get("flatpak") == flatpak:  # Program Kur'un listesinden de düşsün
                    return Program("arristo", kimlik=k["kimlik"], aciklama=ACIKLAMA["flatpak"], **ortak)
        return Program(tur, kimlik=flatpak, aciklama=ACIKLAMA["flatpak"], **ortak)

    if oyun := STEAM_OYUNU.search(d.get("Exec") or ""):
        return Program("steam", kimlik=oyun.group(1), neden=f"{ad} bir Steam oyunu, Steam'den kaldırılır.", **ortak)
    if ak.veri() in yol.parents:
        return Program("kisayol", neden=f"{ad} bir kısayol, onu ekleyen programdan kaldırılır.", **ortak)
    return Program("sistem", neden=f"{ad} Arristo'nun bir parçası, kaldırılamaz.", **ortak)


def kaldir(program):
    """Başarısızsa kullanıcıya gösterilebilecek ak.Hata verir."""
    if program.tur == "arristo":
        ak.kaldir(program.kimlik)
        return
    if program.tur not in ("flatpak-system", "flatpak-user"):
        raise ak.Hata(program.neden)
    if not ak.FLATPAK_KIMLIK.fullmatch(program.kimlik):
        raise ak.Hata("Bu program bulunamadı.")
    kapsam = "--system" if program.tur == "flatpak-system" else "--user"
    kod, cikti = ak._flatpak(["uninstall", kapsam, "-y", "--noninteractive", "--app", program.kimlik])
    if kod != 0 and "not installed" not in cikti:
        if re.search(r"not allowed|not authorized|permission|dismissed", cikti, re.I):
            raise ak.Hata("Kaldırmak için yönetici izni gerekiyor, izin verilmedi.")
        raise ak.Hata(f"{program.ad} kaldırılamadı; açıksa kapatıp tekrar dene.")
