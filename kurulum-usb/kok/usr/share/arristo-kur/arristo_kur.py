"""Kurulum USB'sinin işleri: diskleri tanır, doğru sürümü seçer, kurar. Pencere arristo-kur dosyasındadır.

Kural: yalnız kullanıcının seçtiği tek diske yazılır. USB bellekler hiç gösterilmez. Windows'un diski ayrıca
açılmadıkça seçilemez. Yazmadan hemen önce disk aynı disk mi diye yeniden bakılır.
"""
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

DEPO = "ghcr.io/tberacan"
EN_AZ = 60 * 1000 ** 3
LSBLK = ["lsblk", "--json", "--bytes", "--tree", "-o", "NAME,PATH,TYPE,SIZE,MODEL,SERIAL,ROTA,TRAN,RM,RO,FSTYPE,LABEL,PARTTYPE,MOUNTPOINTS"]
AD = re.compile(r"(?:sd[a-z]{1,2}|nvme\d{1,2}n\d{1,2}|vd[a-z]|mmcblk\d{1,2})")
WINDOWS_BOLUM = {"e3c9e316-0b5c-4db8-817d-f92df00215ae", "de94bba4-06d1-4d40-a16a-bfd50179d6ac"}
# GTX 10 ve eskisi açık NVIDIA sürücüsüyle çalışmaz. Aygıt numarası 0x1e00'dan büyük olanlar Turing (GTX 16, RTX 20) ve yenisidir
NVIDIA_EN_ESKI = 0x1E00


@dataclass
class Disk:
    ad: str
    yol: str
    boyut: int
    model: str
    seri: str
    donen: bool
    icerik: str        # bos, windows, dolu
    engel: str = ""    # seçilemiyorsa neden

    @property
    def kimlik(self):
        return f"{self.boyut}:{self.seri or self.model or '-'}"


def boyut_yaz(bayt):
    for birim, kat in (("TB", 1000 ** 4), ("GB", 1000 ** 3), ("MB", 1000 ** 2)):
        if bayt >= kat * 0.95:
            deger = bayt / kat
            return (f"{deger:.1f}".rstrip("0").rstrip(".").replace(".", ",") if deger < 10 else f"{deger:.0f}") + f" {birim}"
    return f"{bayt} bayt"


def _gez(d):
    yield d
    for c in d.get("children") or []:
        yield from _gez(c)


def coz(metin):
    """lsblk çıktısından kurulabilecek diskler. USB bellekler ve kurulum USB'si listeye hiç girmez."""
    sonuc = []
    for d in json.loads(metin).get("blockdevices") or []:
        if d.get("type") != "disk" or not AD.fullmatch(d.get("name") or "") or d.get("rm") or d.get("tran") == "usb":
            continue
        hepsi = list(_gez(d))
        if any(b for x in hepsi for b in x.get("mountpoints") or []):
            continue   # canlı sistem bunu kullanıyor
        fs = {x.get("fstype") or "" for x in hepsi}
        turler = {(x.get("parttype") or "").lower() for x in hepsi}
        windows = bool(fs & {"ntfs", "BitLocker", "ReFS"} or turler & WINDOWS_BOLUM)
        disk = Disk(d["name"], d["path"], int(d.get("size") or 0), (d.get("model") or "").strip(), (d.get("serial") or "").strip(), bool(d.get("rota")),
                    "windows" if windows else "dolu" if d.get("children") or d.get("fstype") else "bos")
        if d.get("ro"):
            disk.engel = "Yazmaya karşı korumalı"
        elif disk.boyut < EN_AZ:
            disk.engel = f"Küçük, en az {boyut_yaz(EN_AZ)} gerekli"
        sonuc.append(disk)
    return sonuc


def diskler():
    return coz(subprocess.run(LSBLK, capture_output=True, text=True, check=True, timeout=30).stdout)


def surum_sec(lspci):
    """(imaj adı, ekran kartının adı, uyarı). lspci: `lspci -Dnn` çıktısı."""
    kartlar = re.findall(r"^\S+ (?:VGA compatible|3D|Display)[^:]*: (.*?) \[([0-9a-f]{4}):([0-9a-f]{4})\]", lspci, re.M)
    for ad, satici, aygit in kartlar:
        if satici == "10de":
            kisa = re.search(r"\[(.*?)\]", ad)
            kisa = kisa.group(1) if kisa else ad
            if int(aygit, 16) >= NVIDIA_EN_ESKI:
                return "arristo-nvidia", kisa, ""
            return "arristo", kisa, "Bu NVIDIA kart Arristo için eski. Masaüstü açılır ama oyunlar yavaş olur."
    return "arristo", next((re.sub(r".*\[(.*?)\].*", r"\1", ad) for ad, _s, _a in kartlar), "Ekran kartı"), ""


def ekran_karti():
    try:
        return surum_sec(subprocess.run(["lspci", "-Dnn"], capture_output=True, text=True, timeout=20).stdout)
    except (OSError, subprocess.SubprocessError):
        return surum_sec("")


def kullanici_adi(ad):
    """"Ayşe Öz" -> "ayse" """
    ilk = (ad.strip().split() or [""])[0].replace("I", "ı").replace("İ", "i").lower()
    return re.sub(r"[^a-z0-9]", "", ilk.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))).lstrip("0123456789")[:24]


def sifre_hatasi(sifre, tekrar):
    if len(sifre) < 4:
        return "Şifre en az 4 harf ya da rakam olsun."
    return "" if sifre == tekrar else "İki şifre aynı değil."


def onay_mi(metin):
    return metin.strip().replace("İ", "i").replace("I", "i").replace("ı", "i").lower() == "sil"


# --- Ağ
def internet_var():
    return subprocess.run(["curl", "-sf", "-m", "8", "-o", "/dev/null", f"https://{DEPO.split('/')[0]}/token?scope=repository:tberacan/arristo:pull"],
                          capture_output=True).returncode == 0


def kablosuzlar():
    """[(ad, güç, şifreli)], güçlüden zayıfa"""
    s = subprocess.run(["nmcli", "-t", "-e", "yes", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes"],
                       capture_output=True, text=True, timeout=40)
    aglar = {}
    for satir in s.stdout.splitlines():
        p = [x.replace("\\:", ":").replace("\\\\", "\\") for x in re.split(r"(?<!\\):", satir)]
        if len(p) == 3 and p[0]:
            aglar[p[0]] = max(aglar.get(p[0], (0, False)), (int(p[1] or 0), p[2] not in ("", "--")))
    return sorted(((a, g, s) for a, (g, s) in aglar.items()), key=lambda x: -x[1])


def baglan(ad, sifre):
    """Şifre komut satırına yazılmaz, sorulunca verilir."""
    s = subprocess.run(["nmcli", "--ask", "dev", "wifi", "connect", ad], input=sifre + "\n", capture_output=True, text=True, timeout=60)
    return s.returncode == 0


# --- Kurulum
class Hata(Exception):
    pass


def kos(*komut, girdi=None):
    s = subprocess.run(komut, capture_output=True, text=True, input=girdi)
    if s.returncode:
        raise Hata(f"{komut[0]}: {s.stderr.strip()[-600:]}")
    return s.stdout


def indirme_boyutu(imaj):
    """İndirilecek bayt: katmanların toplamı"""
    ham = json.loads(kos("skopeo", "inspect", "--raw", f"docker://{DEPO}/{imaj}:latest"))
    if "manifests" in ham:
        ozet = next(m["digest"] for m in ham["manifests"] if m["platform"]["architecture"] == "amd64")
        ham = json.loads(kos("skopeo", "inspect", "--raw", f"docker://{DEPO}/{imaj}@{ozet}"))
    return sum(k["size"] for k in ham["layers"])


def gelen_bayt(kok="/sys/class/net"):
    return sum(int((a / "statistics/rx_bytes").read_text()) for a in Path(kok).iterdir() if a.name != "lo" and (a / "statistics/rx_bytes").exists())


def komut(imaj, yol):
    return ["bootc", "install", "to-disk", "--wipe", "--filesystem", "btrfs", "--source-imgref", f"docker://{DEPO}/{imaj}:latest",
            "--target-imgref", f"{DEPO}/{imaj}:latest", yol]


def kisi_yaz(yol, ad, sifre):
    """İlk açılışta hesabı açacak dosyayı yeni sisteme bırakır (arristo-ilk-acilis okur ve siler). Şifre özet olarak yazılır."""
    bolum = [x for x in json.loads(kos("lsblk", "--json", "-o", "PATH,FSTYPE", yol))["blockdevices"] if x.get("fstype") == "btrfs"]
    if not bolum:
        raise Hata("Yeni sistemin bölümü bulunamadı")
    ozet = kos("openssl", "passwd", "-6", "-stdin", girdi=sifre + "\n").strip()
    with tempfile.TemporaryDirectory() as yer:
        kos("mount", bolum[-1]["path"], yer)
        try:
            klasor = Path(yer) / "ostree/deploy/default/var/lib/arristo"
            klasor.mkdir(parents=True, exist_ok=True)
            dosya = klasor / "ilk-kurulum.json"
            dosya.touch(mode=0o600)
            dosya.write_text(json.dumps({"ad": ad.strip(), "giris": kullanici_adi(ad) or "kullanici", "sifre": ozet}, ensure_ascii=False))
            os.sync()
        finally:
            kos("umount", yer)


def kur(disk, imaj, ad, sifre, ilerleme, gunluk="/run/arristo-kur.log"):
    """ilerleme(oran 0..1 ya da None, yazı). Hata olursa Hata yükseltir."""
    simdi = next((d for d in diskler() if d.ad == disk.ad and d.kimlik == disk.kimlik), None)
    if not simdi or simdi.icerik != disk.icerik:
        raise Hata("Disk bu arada değişti. Hiçbir şey silinmedi.")
    ilerleme(0, "Hazırlanıyor")
    toplam = indirme_boyutu(imaj)
    bas = gelen_bayt()
    with open(gunluk, "w") as f:
        surec = subprocess.Popen(komut(imaj, disk.yol), stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        son = (time.monotonic(), 0)
        while surec.poll() is None:
            time.sleep(1)
            gelen = gelen_bayt() - bas
            hiz = (gelen - son[1]) / max(.1, time.monotonic() - son[0])
            son = (time.monotonic(), gelen)
            if gelen < toplam * .99:
                ilerleme(.95 * gelen / toplam, f"{boyut_yaz(gelen)} / {boyut_yaz(toplam)}, saniyede {boyut_yaz(hiz)}")
            else:
                ilerleme(.95, "İndi, yerleştiriliyor. Birkaç dakika sürebilir")
    if surec.returncode:
        raise Hata(Path(gunluk).read_text(errors="replace")[-600:])
    ilerleme(.98, "Hesabın hazırlanıyor")
    kisi_yaz(disk.yol, ad, sifre)
    ilerleme(1, "Bitti")


def arkada(islev, bitince):
    threading.Thread(target=lambda: bitince(islev()), daemon=True).start()
