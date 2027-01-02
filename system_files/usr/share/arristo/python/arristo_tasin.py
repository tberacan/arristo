"""Windows'tan taşın: eski Windows diskindeki kişisel dosyaları ve oyun kayıtlarını kopyalar.

Eski diske hiçbir zaman yazılmaz: disk salt okunur bağlanır (arristo-tasin-yardimci), burada yalnız okunur.
Arristo'daki dosyanın üstüne de yazılmaz: aynı adda farklı dosya varsa yenisi " (Windows)" ekiyle gelir.
"""
import filecmp
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

YARDIMCI = "/usr/libexec/arristo-tasin-yardimci"
ATLANAN_KISI = {"public", "default", "default user", "all users", "defaultapppool", "wdagutilityaccount"}
# Windows klasörü -> Arristo'daki yeri (xdg adı)
KLASORLER = (("Desktop", "Masaüstü", "DESKTOP"), ("Documents", "Belgeler", "DOCUMENTS"), ("Downloads", "İndirilenler", "DOWNLOAD"),
             ("Pictures", "Resimler", "PICTURES"), ("Music", "Müzik", "MUSIC"), ("Videos", "Videolar", "VIDEOS"))
GEREKSIZ = {"desktop.ini", "thumbs.db", "ntuser.dat"}
# Oyunların kayıtlarını koyduğu yerler, Windows kullanıcı klasörüne göre
KAYIT_YERLERI = ("Saved Games", "Documents/My Games", "AppData/LocalLow", "AppData/Roaming", "AppData/Local")
STEAM_KOKLERI = ("Program Files (x86)/Steam", "Program Files/Steam", "Steam", "SteamLibrary", "Games/Steam", "Games/SteamLibrary")
PAY = 2 * 1000 ** 3   # diskte her zaman boş kalacak yer


@dataclass
class Is:
    kimlik: str
    ad: str
    kaynak: Path
    hedef: Path
    aciklama: str = ""
    boyut: int = 0
    sayi: int = 0
    secili: bool = True
    sakli: list = field(default_factory=list)


def bul(ust, goreli):
    """Büyük küçük harfe bakmadan yol bulur: NTFS'te ad değişebilir."""
    yer = Path(ust)
    for parca in Path(goreli).parts:
        try:
            yer = next(yer / x for x in os.listdir(yer) if x.lower() == parca.lower())
        except (OSError, StopIteration):
            return None
    return yer


def _gercek(girdi):
    """Windows'un yönlendirme bağları (junction) takip edilmez: aynı dosyalar iki kez gelir ya da döngüye girer."""
    return not girdi.is_symlink()


def dosyalar(kok):
    """Kopyalanacak dosyalar, köke göre. Okunamayan klasör atlanır."""
    yigin = [Path(kok)]
    while yigin:
        try:
            girdiler = list(os.scandir(yigin.pop()))
        except OSError:
            continue
        for g in girdiler:
            try:
                if not _gercek(g) or g.name.lower() in GEREKSIZ:
                    continue
                if g.is_dir():
                    yigin.append(Path(g.path))
                elif g.is_file():
                    yield Path(g.path), g.stat().st_size
            except OSError:
                continue


def olc(kok):
    """(bayt, dosya sayısı)"""
    boyut = sayi = 0
    for _yol, b in dosyalar(kok):
        boyut, sayi = boyut + b, sayi + 1
    return boyut, sayi


def kullanicilar(kok):
    """Windows'taki kişiler: [(ad, klasör)]"""
    users = bul(kok, "Users")
    if not users:
        return []
    return sorted((x.name, x) for x in users.iterdir() if x.is_dir() and not x.is_symlink() and x.name.lower() not in ATLANAN_KISI
                  and (bul(x, "Desktop") or bul(x, "Documents") or bul(x, "AppData")))


def kisi_isleri(klasor, yerler):
    """yerler: {"DOCUMENTS": Path, ...}. Boş klasörler listeye girmez."""
    isler = []
    for win, ad, xdg in KLASORLER:
        # OneDrive açıksa asıl klasör onun içindedir
        for kaynak in (bul(klasor, win), bul(klasor, f"OneDrive/{win}"), bul(klasor, f"OneDrive/{ad}")):
            if kaynak and not kaynak.is_symlink() and not any(i.kaynak == kaynak for i in isler):
                boyut, sayi = olc(kaynak)
                if sayi:
                    isler.append(Is(f"{xdg}:{len(isler)}", ad, kaynak, yerler[xdg], boyut=boyut, sayi=sayi))
    return isler


def kayit_isi(klasor, belgeler):
    """Steam dışı oyunların kayıtları tek klasöre yedeklenir. Proton'un içine kendiliğinden koyulmaz, oyundan oyuna değişir."""
    hedef = Path(belgeler) / "Windows oyun kayıtları"
    kaynaklar = [(y, bul(klasor, y)) for y in KAYIT_YERLERI[:2]]
    kaynaklar = [(y, k) for y, k in kaynaklar if k]
    boyut = sayi = 0
    for _y, k in kaynaklar:
        b, s = olc(k)
        boyut, sayi = boyut + b, sayi + s
    if not sayi:
        return None
    return Is("kayit", "Oyun kayıtları", Path(klasor), hedef, "«Saved Games» ve «My Games» klasörlerin. Belgeler'de yedeklenir", boyut, sayi,
              sakli=[(k, hedef / Path(y).name) for y, k in kaynaklar])


def steam_oyunlari(kok):
    """Diskteki Steam oyunları: [(ad, numara, bayt)]. Bilgi içindir, Steam yeniden indirir ya da bulutla gelir."""
    import re
    oyunlar = []
    for k in STEAM_KOKLERI:
        apps = bul(kok, f"{k}/steamapps")
        for f in apps.glob("appmanifest_*.acf") if apps else ():
            try:
                metin = f.read_text("utf-8", "replace")
            except OSError:
                continue
            d = dict(re.findall(r'"(appid|name|SizeOnDisk)"\s+"([^"]*)"', metin))
            if d.get("name") and d.get("appid", "").isdigit():
                oyunlar.append((d["name"], d["appid"], int(d.get("SizeOnDisk") or 0)))
    return sorted(set(oyunlar), key=lambda x: x[0].lower())


def hedef_adi(kaynak, hedef):
    """None: aynısı zaten var. Farklısı varsa üstüne yazılmaz, yanına konur."""
    if not os.path.lexists(hedef):
        return hedef
    for i in range(100):
        aday = hedef if i == 0 else hedef.with_name(f"{hedef.stem} (Windows{'' if i == 1 else f' {i}'}){hedef.suffix}")
        if not os.path.lexists(aday):
            return aday
        if aday.is_file() and not aday.is_symlink() and filecmp.cmp(kaynak, aday, shallow=False):
            return None
    return None


def yeter_mi(isler, hedef):
    """(yetiyor mu, gereken, boş)"""
    gereken = sum(i.boyut for i in isler)
    return shutil.disk_usage(hedef).free - PAY >= gereken, gereken, shutil.disk_usage(hedef).free


def kopyala(isler, ilerleme=lambda bayt, ad: None, dur=lambda: False):
    """(kopyalanan, zaten olan, [okunamayan])"""
    yeni = vardi = 0
    hatali, bayt = [], 0
    for i in isler:
        for kaynak_kok, hedef_kok in i.sakli or [(i.kaynak, i.hedef)]:
            for yol, boyut in dosyalar(kaynak_kok):
                if dur():
                    return yeni, vardi, hatali
                ilerleme(bayt, yol.name)
                bayt += boyut
                gecici = None
                try:
                    hedef = hedef_adi(yol, hedef_kok / yol.relative_to(kaynak_kok))
                    if hedef is None:
                        vardi += 1
                        continue
                    hedef.parent.mkdir(parents=True, exist_ok=True)
                    gecici = hedef.with_name(hedef.name[:200] + ".arristo-yarim")
                    shutil.copyfile(yol, gecici)
                    zaman = yol.stat()
                    os.utime(gecici, ns=(zaman.st_atime_ns, zaman.st_mtime_ns))
                    gecici.replace(hedef)
                    yeni += 1
                except OSError as h:
                    if gecici:
                        gecici.unlink(missing_ok=True)
                    hatali.append(str(yol.name))
                    if h.errno == 28:   # yer bitti, devam etmenin anlamı yok
                        return yeni, vardi, hatali
    ilerleme(bayt, "")
    return yeni, vardi, hatali
