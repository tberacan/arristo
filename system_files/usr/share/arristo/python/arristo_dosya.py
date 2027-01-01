"""Dosya renkleri ve disk listesi: pencere, sağ tık menüsü ve testler burayı kullanır.

Renk, dosyanın user.xdg.tags özniteliğinde durur; Dolphin ve Baloo da bunu okur.
Bu modülde pencere kodu yoktur, testler ekransız çalışabilir.
"""
import errno
import os
import re
import sqlite3
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import namedtuple
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, urlencode

ETIKET = "user.xdg.tags"
KLASOR_DOSYASI = ".directory"

Renk = namedtuple("Renk", "kimlik ad klasor_simgesi nokta_simgesi")
RENKLER = [
    Renk("kirmizi", "Kırmızı", "folder-red", "arristo-renk-kirmizi"),
    Renk("turuncu", "Turuncu", "folder-orange", "arristo-renk-turuncu"),
    Renk("sari", "Sarı", "folder-yellow", "arristo-renk-sari"),
    Renk("yesil", "Yeşil", "folder-green", "arristo-renk-yesil"),
    Renk("mavi", "Mavi", "folder-blue", "arristo-renk-mavi"),
    Renk("mor", "Mor", "folder-violet", "arristo-renk-mor"),
    Renk("gri", "Gri", "folder-grey", "arristo-renk-gri"),
]
RENK = {r.kimlik: r for r in RENKLER}
RENK_ADI = {r.ad: r for r in RENKLER}


class RenkHatasi(Exception):
    """Mesajı olduğu gibi kullanıcıya gösterilir."""


def _hata_cevir(hata):
    if hata.errno in (errno.ENOTSUP, errno.EOPNOTSUPP):
        return RenkHatasi(
            "Bu disk renkleri saklayamıyor. USB belleklerin çoğu böyledir, "
            "dosyayı bilgisayara kopyalarsan renk verebilirsin."
        )
    if hata.errno in (errno.EACCES, errno.EPERM):
        return RenkHatasi("Bu öğeyi değiştirme iznin yok, rengi değişmedi.")
    if hata.errno == errno.EROFS:
        return RenkHatasi("Bu disk salt okunur, renk verilemiyor.")
    if hata.errno in (errno.ENOENT, errno.ENOTDIR):
        return RenkHatasi("Bu öğe artık yerinde yok.")
    if hata.errno in (errno.ENOSPC, errno.E2BIG, errno.EDQUOT):
        return RenkHatasi("Diskte yer kalmadığı için renk kaydedilemedi.")
    return RenkHatasi("Renk kaydedilemedi, birazdan tekrar dene.")


# --- Etiketler ---------------------------------------------------------------


def etiketleri_oku(yol):
    try:
        ham = os.getxattr(yol, ETIKET)
    except OSError:
        return []
    return [e.strip() for e in os.fsdecode(ham).split(",") if e.strip()]


def rengi_oku(yol):
    """Öğenin rengi (Renk) ya da None."""
    for etiket in etiketleri_oku(yol):
        if etiket in RENK_ADI:
            return RENK_ADI[etiket]
    return None


def _etiketleri_yaz(yol, etiketler):
    try:
        if etiketler:
            os.setxattr(yol, ETIKET, os.fsencode(",".join(etiketler)))
            return
        try:
            os.removexattr(yol, ETIKET)
        except OSError as h:
            if h.errno != errno.ENODATA:
                raise
    except OSError as h:
        raise _hata_cevir(h) from h


def renk_ver(yol, kimlik):
    """kimlik None ise rengi kaldırır. Kullanıcının başka etiketleri korunur.

    Dönen değer: klasör simgesi boyanamadıysa False.
    """
    digerleri = [e for e in etiketleri_oku(yol) if e not in RENK_ADI]
    yeni = RENK[kimlik] if kimlik else None
    _etiketleri_yaz(yol, digerleri + ([yeni.ad] if yeni else []))
    if not os.path.isdir(yol):
        return True
    try:
        klasoru_boya(yol, yeni)
    except OSError:
        return False
    return True


# --- .directory: klasör simgesi ----------------------------------------------


class Ayar:
    """KDE ayar dosyasını, dokunmadığı satırları bozmadan değiştirir."""

    def __init__(self, metin=""):
        self.satirlar = metin.splitlines()

    def _bolum(self, ad):
        """Bölümün (ilk satır, son satır + 1) aralığı ya da None."""
        bas = None
        for i, satir in enumerate(self.satirlar):
            s = satir.strip()
            if s.startswith("[") and s.endswith("]"):
                if bas is not None:
                    return bas, i
                if s == f"[{ad}]":
                    bas = i + 1
        return None if bas is None else (bas, len(self.satirlar))

    def bolum_var(self, ad):
        return self._bolum(ad) is not None

    def _satir(self, bolum, anahtar):
        aralik = self._bolum(bolum)
        for i in range(*aralik) if aralik else ():
            if self.satirlar[i].partition("=")[0].strip() == anahtar and "=" in self.satirlar[i]:
                return i
        return None

    def al(self, bolum, anahtar):
        i = self._satir(bolum, anahtar)
        return None if i is None else self.satirlar[i].partition("=")[2].strip()

    def yaz(self, bolum, anahtar, deger):
        yeni = f"{anahtar}={deger}"
        i = self._satir(bolum, anahtar)
        if i is not None:
            self.satirlar[i] = yeni
            return
        aralik = self._bolum(bolum)
        if aralik is None:
            if self.satirlar and self.satirlar[-1].strip():
                self.satirlar.append("")
            self.satirlar += [f"[{bolum}]", yeni]
            return
        son = aralik[1]
        while son > aralik[0] and not self.satirlar[son - 1].strip():
            son -= 1
        self.satirlar.insert(son, yeni)

    def sil(self, bolum, anahtar):
        i = self._satir(bolum, anahtar)
        if i is not None:
            del self.satirlar[i]

    def bos(self):
        return not any(s.strip() and not s.strip().startswith("[") for s in self.satirlar)

    def metin(self):
        return "\n".join(self.satirlar) + "\n"


def _metin_oku(yol):
    try:
        return Path(yol).read_text(encoding="utf-8", errors="surrogateescape")
    except FileNotFoundError:
        return ""


def _yerine_koy(yol, metin):
    """Yarım dosya kalmasın diye yanına yazıp üstüne taşır."""
    izin = os.stat(yol).st_mode & 0o777 if os.path.exists(yol) else 0o644
    fd, gecici = tempfile.mkstemp(prefix=".arristo-", dir=os.path.dirname(yol))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(metin)
        os.chmod(gecici, izin)
        os.replace(gecici, yol)
    except BaseException:
        os.unlink(gecici)
        raise


def klasoru_boya(klasor, renk):
    """Klasör simgesini renge boyar; renk None ise eski simgeyi geri koyar."""
    yol = os.path.join(klasor, KLASOR_DOSYASI)
    if os.path.islink(yol):
        raise OSError(errno.EPERM, "bağlantıya dokunulmuyor", yol)
    ayar = Ayar(_metin_oku(yol))
    bolum = "Desktop Entry"
    simge = ayar.al(bolum, "Icon")
    onceki_renk = RENK.get(ayar.al(bolum, "X-Arristo-Renk") or "")
    # Kullanıcı arada kendi simgesini seçtiyse o artık bizim değil
    bizim = bool(onceki_renk and simge == onceki_renk.klasor_simgesi)
    if renk is None:
        if onceki_renk is None:
            return
        if bizim:
            eski = ayar.al(bolum, "X-Arristo-OncekiSimge")
            if eski:
                ayar.yaz(bolum, "Icon", eski)
            else:
                ayar.sil(bolum, "Icon")
        ayar.sil(bolum, "X-Arristo-OncekiSimge")
        ayar.sil(bolum, "X-Arristo-Renk")
        if ayar.bos():
            os.unlink(yol)
            return
    else:
        if not bizim:
            if simge:
                ayar.yaz(bolum, "X-Arristo-OncekiSimge", simge)
            else:
                ayar.sil(bolum, "X-Arristo-OncekiSimge")
        ayar.yaz(bolum, "Icon", renk.klasor_simgesi)
        ayar.yaz(bolum, "X-Arristo-Renk", renk.kimlik)
    _yerine_koy(yol, ayar.metin())


# --- Renkli öğelerin listesi ---------------------------------------------------


def veri_klasoru():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def ayar_klasoru():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def _disk_takili_degil(yol):
    """Yol, şu an takılı olmayan bir diskin üstündeyse True."""
    m = re.match(r"(/run/media/[^/]+/[^/]+|/media/[^/]+/[^/]+|(?:/var)?/mnt/[^/]+)(/|$)", yol)
    return bool(m) and not os.path.ismount(m.group(1))


class Dizin:
    """Renk verilmiş öğelerin küçük listesi. Doğrusu her zaman dosyadaki etikettir."""

    def __init__(self, yol=None):
        self.yol = Path(yol) if yol else veri_klasoru() / "arristo/etiketler.sqlite3"

    def _ac(self):
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            db = sqlite3.connect(self.yol, timeout=5)
            try:
                db.execute("CREATE TABLE IF NOT EXISTS ogeler (yol BLOB PRIMARY KEY, renk TEXT NOT NULL)")
                return db
            except sqlite3.OperationalError:
                db.close()
                raise
            except sqlite3.DatabaseError:
                # Bozulmuş liste: dosyalardaki etiketlerden yeniden kurulabilir
                db.close()
                self.yol.unlink()
        raise sqlite3.DatabaseError("liste açılamadı")

    def guncelle(self, yollar):
        """Verilen yolların şu anki rengini listeye işler."""
        with closing(self._ac()) as db, db:
            for yol in yollar:
                gercek = os.path.realpath(yol)
                renk = rengi_oku(gercek)
                if renk:
                    db.execute("INSERT OR REPLACE INTO ogeler VALUES (?, ?)", (os.fsencode(gercek), renk.kimlik))
                else:
                    db.execute("DELETE FROM ogeler WHERE yol = ?", (os.fsencode(gercek),))

    def listele(self, kimlik=None):
        """[(yol, kimlik)]; kaybolan ve rengi değişen öğeleri düzelterek döner."""
        with closing(self._ac()) as db:
            kayitlar = [(os.fsdecode(y), r) for y, r in db.execute("SELECT yol, renk FROM ogeler")]
        sonuc, duzelt = [], []
        for yol, kayitli in kayitlar:
            renk = rengi_oku(yol)
            if renk is None and _disk_takili_degil(yol):
                continue
            if renk is None or renk.kimlik != kayitli:
                duzelt.append(yol)
            if renk and kimlik in (None, renk.kimlik):
                sonuc.append((yol, renk.kimlik))
        if duzelt:
            self.guncelle(duzelt)
        return sorted(sonuc, key=lambda o: os.path.basename(o[0]).casefold())

    def tara(self, kok, en_fazla=200_000):
        """Taşınan ya da Dolphin'den etiketlenen öğeleri bulur. Gizli klasörlere girmez."""
        bulunan, sayac, siradaki = [], 0, [os.path.realpath(kok)]
        while siradaki and sayac < en_fazla:
            try:
                with os.scandir(siradaki.pop()) as girdiler:
                    for g in girdiler:
                        if g.name.startswith(".") or g.is_symlink():
                            continue
                        sayac += 1
                        if rengi_oku(g.path):
                            bulunan.append(g.path)
                        if g.is_dir(follow_symlinks=False):
                            siradaki.append(g.path)
            except OSError:
                continue
        if bulunan:
            self.guncelle(bulunan)
        return len(bulunan)


# --- Dolphin -------------------------------------------------------------------


def adres(yol):
    return "file://" + quote(os.fsencode(os.path.abspath(yol)))


def arama_adresi(aranan, kok):
    """Dolphin'in dosya adına göre arama sayfası (Baloo dizini gerekmez)."""
    return "filenamesearch:/?" + urlencode(
        {"search": aranan, "url": adres(kok), "title": f"Arama: {aranan}"}, quote_via=quote
    )


GORUNUM_OZNITELIGI = "user.kde.fm.viewproperties#1"


NOKTA_EKLENTISI = "/usr/lib64/qt6/plugins/kf6/overlayicon/arristo_renk_noktasi.so"


def _gorunum_oku(klasor):
    """Dolphin'in genel görünüm ayarı ve öznitelikte mi durduğu."""
    ayar = Ayar(_metin_oku(klasor / KLASOR_DOSYASI))
    if not ayar.bolum_var("Dolphin") and not ayar.bolum_var("Settings"):
        try:
            return Ayar(os.fsdecode(os.getxattr(klasor, GORUNUM_OZNITELIGI))), True
        except OSError:
            pass
    return ayar, False


def dolphin_etiketlerini_ayarla(nokta=None):
    """Simgelerin altındaki renk adını, simgede nokta yoksa açar, varsa kapatır.

    Sadece bizim açtığımızı kapatırız; kullanıcı ayarı kendi değiştirdiyse bir daha dokunmayız.
    Durum dosyası: 1 (ilk sürüm, renk adını açmıştı), yazi, nokta, kullanici.
    Dolphin bu ayarı sistem genelinden okumadığı için kullanıcı klasörüne yazılır.
    Ayarı değiştirdiyse True döner.
    """
    if nokta is None:
        nokta = os.path.exists(NOKTA_EKLENTISI)
    isaret = ayar_klasoru() / "arristo/dosya-surumu"
    durum = _metin_oku(isaret).strip()
    if durum == "kullanici" or (durum == "nokta" and nokta) or (durum in ("1", "yazi") and not nokta):
        return False
    klasor = veri_klasoru() / "dolphin/view_properties/global"
    ayar, oznitelikte = _gorunum_oku(klasor)
    roller = [r for r in (ayar.al("Dolphin", "VisibleRoles") or "").split(",") if r]
    acik = "Icons_tags" in roller
    degisti = False
    if durum in ("1", "yazi"):  # biz açmıştık, artık nokta var
        yeni = "nokta" if acik else "kullanici"
        # Biz hep sona ekledik; başka yerdeyse kullanıcı kendisi seçmiştir
        if acik and [r for r in roller if r.startswith("Icons_")][-1] != "Icons_tags":
            yeni = "kullanici"
        elif acik:
            roller.remove("Icons_tags")
            degisti = True
    elif acik:
        yeni = "kullanici"
    elif nokta:
        yeni = "nokta"
    else:
        if not any(r.startswith("Icons_") for r in roller):
            roller.append("Icons_text")
        roller.append("Icons_tags")
        yeni, degisti = "yazi", True
    if degisti:
        klasor.mkdir(parents=True, exist_ok=True)
        if ayar.al("Dolphin", "Version") is None:
            ayar.yaz("Dolphin", "Version", "4")
        ayar.yaz("Dolphin", "VisibleRoles", ",".join(roller))
        if oznitelikte:
            os.setxattr(klasor, GORUNUM_OZNITELIGI, os.fsencode(ayar.metin()))
        else:
            _yerine_koy(str(klasor / KLASOR_DOSYASI), ayar.metin())
    isaret.parent.mkdir(parents=True, exist_ok=True)
    isaret.write_text(yeni + "\n", encoding="utf-8")
    return degisti


# --- Sol çubuk (Mac'teki gibi: sık kullanılanlar, diskler, en altta renkler) --------

XB = {"bookmark": "http://www.freedesktop.org/standards/desktop-bookmarks",
      "mime": "http://www.freedesktop.org/standards/shared-mime-info", "kdepriv": "http://www.kde.org/kdepriv"}
KOK_UDI = "/org/kde/fstab/overlay/"
KDE, FDO = "http://www.kde.org", "http://freedesktop.org"
# KIO bu adları kendisi Türkçeye çevirir
YERLER = (("Desktop", "DESKTOP", "arristo-yer-masaustu"), ("Downloads", "DOWNLOAD", "arristo-yer-indirilenler"),
          ("Documents", "DOCUMENTS", "arristo-yer-belgeler"), ("Pictures", "PICTURES", "arristo-yer-resimler"),
          ("Music", "MUSIC", "arristo-yer-muzik"), ("Videos", "VIDEOS", "arristo-yer-videolar"))
# Hazır gelen simgeler. Bunlardan biri duruyorsa kullanıcı seçmemiştir, bizim çizgi simgemizle değişir
HAZIR_SIMGELER = {"user-home", "user-desktop", "folder-download", "folder-downloads", "folder-documents", "folder-pictures",
                  "folder-music", "folder-videos", "user-trash", "user-trash-full"}


def _meta(oge, sahip):
    bilgi = oge.find("info")
    if bilgi is None:
        bilgi = ET.SubElement(oge, "info")
    for m in bilgi.findall("metadata"):
        if m.get("owner") == sahip:
            return m
    return ET.SubElement(bilgi, "metadata", owner=sahip)


def _meta_yaz(oge, **degerler):
    m = _meta(oge, KDE)
    for ad, deger in degerler.items():
        ad = ad.replace("_", "-") if ad.startswith("GroupState") else ad
        e = m.find(ad)
        if e is None:
            e = ET.SubElement(m, ad)
        e.text = deger


def _yer_imi(ad, adres_, simge_, sira, **ek):
    b = ET.Element("bookmark", href=adres_)
    ET.SubElement(b, "title").text = ad
    ET.SubElement(_meta(b, FDO), f"{{{XB['bookmark']}}}icon", name=simge_)
    _meta_yaz(b, ID=f"{int(time.time())}/{100 + sira}", **ek)
    return b


def _simgesini_yenile(b, yeni):
    s = b.find(f".//{{{XB['bookmark']}}}icon")
    if s is not None and s.get("name") in HAZIR_SIMGELER:
        s.set("name", yeni)


def renk_adresi(renk, kullaniliyor):
    """Hiç kullanılmamış renk KDE'de hata verir. O zaman bütün etiketlerin listesi açılır."""
    return "tags:/" + (quote(renk.ad) if kullaniliyor else "")


def _xbel(kok):
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xbel>\n' + ET.tostring(kok, encoding="unicode") + "\n"


def renk_baglarini_yenile(kullanilan):
    """Renk ilk kez kullanılınca ya da bırakılınca sol çubuktaki bağını düzeltir."""
    yol = veri_klasoru() / "user-places.xbel"
    for onek, ad in XB.items():
        ET.register_namespace(onek, ad)
    try:
        kok = ET.fromstring(_metin_oku(yol))
    except ET.ParseError:
        return False
    degisti = False
    for b in kok.findall("bookmark"):
        simge_ = b.find(f".//{{{XB['bookmark']}}}icon")
        r = next((r for r in RENKLER if simge_ is not None and simge_.get("name") == r.nokta_simgesi), None)
        if r and b.get("href", "").startswith("tags:/") and b.get("href") != (yeni := renk_adresi(r, r.kimlik in kullanilan)):
            b.set("href", yeni)
            degisti = True
    if degisti:
        _yerine_koy(str(yol), _xbel(kok))
    return degisti


def sol_cubuk(metin, ev, klasorler, kullanilan=()):
    """user-places.xbel içeriğini düzenler. klasorler: {"DOWNLOAD": yol, ...}. Kullanıcının eklediği yerler kalır."""
    for onek, ad in XB.items():
        ET.register_namespace(onek, ad)
    kok = ET.fromstring(metin) if metin.strip() else ET.Element("xbel")
    var = {b.get("href", "").rstrip("/"): b for b in kok.findall("bookmark")}
    _meta_yaz(kok, kde_places_version="4", withRecentlyUsed="true", withBaloo="true",
              GroupState_RecentlySaved_IsHidden="true", GroupState_SearchFor_IsHidden="true", GroupState_Remote_IsHidden="true")
    bas = []
    for i, (ad, adres_, simge_) in enumerate(
            [("Home", adres(ev), "arristo-yer-ev"),
             *((ad, adres(klasorler[t]), s) for ad, t, s in YERLER if klasorler.get(t))]):
        b = var.pop(adres_.rstrip("/"), None)
        if b is not None:
            _simgesini_yenile(b, simge_)
        bas.append(b if b is not None else _yer_imi(ad, adres_, simge_, i, isSystemItem="true"))
    for b in bas:
        if b in list(kok):
            kok.remove(b)
    yer = 1 if len(kok) and kok[0].tag == "info" else 0
    for i, b in enumerate(bas):
        kok.insert(yer + i, b)
    for i, (ad, adres_, simge_) in enumerate((("Network", "remote:/", "folder-network"), ("Trash", "trash:/", "arristo-yer-cop"))):
        if (b := var.get(adres_.rstrip("/"))) is not None:
            _simgesini_yenile(b, simge_)
        else:
            kok.append(_yer_imi(ad, adres_, simge_, 20 + i, isSystemItem="true"))
    for b in kok.findall("bookmark"):  # KIO'nun kendi eklediği etiket satırları renksiz, yerlerine bizimkiler
        if b.get("href", "").startswith("tags:"):
            kok.remove(b)
    for i, r in enumerate(RENKLER):
        kok.append(_yer_imi(r.ad, renk_adresi(r, r.kimlik in kullanilan), r.nokta_simgesi, 30 + i))
        # KIO renk kullanılınca aynı adla ikinci bir satır açar: gizlisini biz önceden koyuyoruz
        kok.append(_yer_imi(r.ad, "tags:/" + quote(r.ad), "tag", 50 + i, tag=r.ad, isSystemItem="true", IsHidden="true"))
    # Sistemin salt okunur kökü "Aygıtlar"da adsız ve hep dolu bir disk gibi görünüyor, işe yaramıyor
    if not any((u := s.find(".//UDI")) is not None and u.text == KOK_UDI for s in kok.findall("separator")):
        gizli = ET.SubElement(kok, "separator")
        _meta_yaz(gizli, UDI=KOK_UDI, isSystemItem="true", IsHidden="true")
    kok.append(_yer_imi("All tags", "tags:/", "tag", 70, isSystemItem="true", IsHidden="true"))
    return _xbel(kok)


def dosyalar_duzeni(klasorler):
    """Sol çubuğu ve ayrıntılı görünümü kullanıcıya bir kez kurar."""
    eski, isaret = (ayar_klasoru() / "arristo" / ad for ad in ("dosyalar-duzeni", "dosyalar-duzeni-2"))
    if isaret.exists():
        return False
    yol = veri_klasoru() / "user-places.xbel"
    try:
        yeni = sol_cubuk(_metin_oku(yol), str(Path.home()), klasorler)
    except ET.ParseError:
        yeni = sol_cubuk("", str(Path.home()), klasorler)
    yol.parent.mkdir(parents=True, exist_ok=True)
    _yerine_koy(str(yol), yeni)
    klasor = veri_klasoru() / "dolphin/view_properties/global"
    ayar, oznitelikte = _gorunum_oku(klasor)
    # Simgeler. Liste düğmesi ad, tarih, tür ve boyutu gösterir. Eski düzende listeyi biz seçmiştik (1)
    if ayar.al("Dolphin", "ViewMode") in ((None, "1") if eski.exists() else (None,)):
        roller = [r for r in (ayar.al("Dolphin", "VisibleRoles") or "").split(",") if r and not r.startswith("Details_")]
        ayar.yaz("Dolphin", "ViewMode", "0")
        ayar.yaz("Dolphin", "Version", ayar.al("Dolphin", "Version") or "4")
        ayar.yaz("Dolphin", "VisibleRoles", ",".join(
            [*roller, "CustomizedDetails", "Details_text", "Details_modificationtime", "Details_type", "Details_size"]))
        klasor.mkdir(parents=True, exist_ok=True)
        if oznitelikte:
            os.setxattr(klasor, GORUNUM_OZNITELIGI, os.fsencode(ayar.metin()))
        else:
            _yerine_koy(str(klasor / KLASOR_DOSYASI), ayar.metin())
    # Pencere düzeni: sol çubuk adların sığacağı genişlikte
    duzen = Path(os.environ.get("ARRISTO_DUZEN", "/usr/share/arristo/gorunum/dolphinstaterc"))
    durum = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "dolphinstaterc"
    if duzen.is_file():
        durum.parent.mkdir(parents=True, exist_ok=True)
        _yerine_koy(str(durum), duzen.read_text(encoding="utf-8"))
    isaret.parent.mkdir(parents=True, exist_ok=True)
    isaret.touch()
    return True


# --- Diskler ---------------------------------------------------------------------

Baglama = namedtuple("Baglama", "kaynak yer")
DISK_YERLERI = ("/run/media/", "/media/", "/mnt/", "/var/mnt/")
GIZLI_ADLAR = re.compile(
    r"(EFI|ESP|EFI System Partition|SYSTEM|SYSTEM_DRV|Recovery|WINRE.*|Windows RE tools|"
    r"System Reserved|Sistem Ayrıldı|Microsoft reserved partition|PBR Image|boot)", re.I
)


def baglamalar(metin=None):
    """/proc/self/mountinfo içindeki gerçek diskler."""
    if metin is None:
        metin = Path("/proc/self/mountinfo").read_text(encoding="utf-8", errors="surrogateescape")
    sonuc = []
    for satir in metin.splitlines():
        sol, _, sag = satir.partition(" - ")
        sol, sag = sol.split(), sag.split()
        if len(sol) < 5 or len(sag) < 2 or not sag[1].startswith("/dev/"):
            continue
        if re.match(r"/dev/(loop|zram|sr|fuse)", sag[1]):
            continue
        yer = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), sol[4])
        sonuc.append(Baglama(sag[1], yer))
    return sonuc


def kaynak_bul(liste, yol):
    """Yolun üstünde durduğu diskin aygıtı (en uzun eşleşen bağlama)."""
    en_iyi = None
    for b in liste:
        kok = b.yer.rstrip("/") + "/"
        if (yol.rstrip("/") + "/").startswith(kok) and (en_iyi is None or len(b.yer) >= len(en_iyi.yer)):
            en_iyi = b
    return en_iyi.kaynak if en_iyi else None


class Disk:
    def __init__(self, ad, yol=None, kaynak=None, cikar=False, nesne=None, sistem=False):
        self.ad, self.yol, self.kaynak = ad, yol, kaynak
        self.cikar, self.nesne, self.sistem = cikar, nesne, sistem
        self.bos = self.toplam = None

    def olc(self):
        """Boş yeri ölçer. Sistem diskinde / değil gerçek disk ölçülür (ostree'de / hep dolu görünür)."""
        yer = self.yol
        if self.sistem:
            yer = next((y for y in ("/sysroot", "/var") if os.path.isdir(y)), "/")
        try:
            d = os.statvfs(yer)
        except (OSError, TypeError):
            return self
        self.bos, self.toplam = d.f_bavail * d.f_frsize, d.f_blocks * d.f_frsize
        return self

    @property
    def dolu_oran(self):
        return 1 - self.bos / self.toplam if self.toplam else 0.0

    @property
    def dolmak_uzere(self):
        return self.dolu_oran >= 0.9

    @property
    def yazi(self):
        if self.yol is None:
            return "Açmak için tıkla"
        if not self.toplam:
            return "Boş yer bilinmiyor"
        return f"{boyut(self.bos)} boş, toplam {boyut(self.toplam)}"


def boyut(bayt):
    for birim, bolen in (("TB", 10**12), ("GB", 10**9), ("MB", 10**6)):
        if bayt >= bolen:
            sayi = bayt / bolen
            yazi = f"{sayi:.1f}" if sayi < 10 else f"{sayi:.0f}"
            return f"{yazi.removesuffix('.0').replace('.', ',')} {birim}"
    return "0 MB"


def disk_adi(ad, cikar):
    """Etiketsiz disklere anlaşılır ad verir (ör. '64 GB Birim', 'a1b2-c3d4')."""
    ad = (ad or "").strip()
    adsiz = (
        not ad
        or re.fullmatch(r"[\d.,]+\s*[kKMGT]i?B\s*\S*", ad)
        or re.fullmatch(r"[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}|[0-9A-Fa-f]{16}|[0-9A-Fa-f-]{36}", ad)
    )
    if adsiz:
        return "USB bellek" if cikar else "Disk"
    return ad


def diskleri_sec(liste, adaylar, ev):
    """Sistem diski + adaylar; aynı diski bir kez gösterir.

    liste: baglamalar(); adaylar: VolumeMonitor'dan gelen Disk'ler.
    """
    ev = os.path.realpath(ev)
    sistem = kaynak_bul(liste, "/sysroot") or kaynak_bul(liste, "/var") or kaynak_bul(liste, "/")
    ev_diski = kaynak_bul(liste, ev)
    sonuc = [Disk("Sistem diski", "/", sistem, sistem=True)]
    if ev_diski and ev_diski != sistem:
        sonuc.append(Disk("Kişisel dosyalar", ev, ev_diski))
    # EFI gibi sistem parçaları açılışta bağlanır, onları da gizle
    gorulen = {b.kaynak for b in liste if not b.yer.startswith(DISK_YERLERI)}
    gorulen |= {sistem, ev_diski}
    for d in adaylar:
        d.kaynak = (kaynak_bul(liste, os.path.realpath(d.yol)) if d.yol else None) or d.kaynak
        if d.kaynak in gorulen and d.kaynak is not None:
            continue
        if GIZLI_ADLAR.fullmatch((d.ad or "").strip()) or re.match(r"/dev/(loop|zram)", d.kaynak or ""):
            continue
        gorulen.add(d.kaynak)
        d.ad = disk_adi(d.ad, d.cikar)
        sonuc.append(d)
    # Açılışta /mnt altına bağlanan diskleri VolumeMonitor göstermeyebilir
    for b in liste:
        if b.kaynak not in gorulen and b.yer.startswith(DISK_YERLERI):
            gorulen.add(b.kaynak)
            sonuc.append(Disk(disk_adi(os.path.basename(b.yer), False), b.yer, b.kaynak))
    return sonuc
