"""Ek diskleri tanır ve oyun diski yapılabilir mi karar verir. Burada hiçbir şey silinmez.

Kural: emin olunamayan disk silinemez. Sistem diski, Windows'un diski, kullanımda olan disk ve USB bellek reddedilir.
"""
import json
import re
import subprocess
from dataclasses import dataclass, field

YARDIMCI = "/usr/libexec/arristo-disk-yardimci"
LSBLK = ["lsblk", "--json", "--bytes", "--tree", "-o",
         "NAME,PATH,TYPE,SIZE,MODEL,SERIAL,ROTA,TRAN,RM,RO,FSTYPE,LABEL,PARTTYPE,PARTLABEL,MOUNTPOINTS,UUID"]
AD = re.compile(r"(?:sd[a-z]{1,2}|nvme\d{1,2}n\d{1,2}|vd[a-z]|mmcblk\d{1,2})")
EFI = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
WINDOWS_KURTARMA = "de94bba4-06d1-4d40-a16a-bfd50179d6ac"


@dataclass
class Disk:
    ad: str
    yol: str
    boyut: int
    model: str
    seri: str
    donen: bool                     # HDD
    bolumler: list = field(default_factory=list)   # (yol, tür, etiket, boyut)
    neden: str = ""                 # silinemiyorsa kullanıcıya söylenecek cümle
    bos: bool = False
    baglamalar: list = field(default_factory=list)

    @property
    def silinebilir(self):
        return not self.neden

    @property
    def kimlik(self):
        """Yardımcı, silmeden hemen önce aynı disk mi diye buna bakar: takılan disklerin adı değişebilir."""
        return f"{self.boyut}:{self.seri or self.model or '-'}"

    @property
    def tur(self):
        return "HDD" if self.donen else "SSD"


def boyut_yaz(bayt):
    for birim, kat in (("TB", 1000 ** 4), ("GB", 1000 ** 3), ("MB", 1000 ** 2)):
        if bayt >= kat * 0.95:
            deger = bayt / kat
            return f"{deger:.1f}".rstrip("0").rstrip(".").replace(".", ",") + f" {birim}" if deger < 10 else f"{deger:.0f} {birim}"
    return f"{bayt} bayt"


def _gez(dugum):
    yield dugum
    for c in dugum.get("children") or []:
        yield from _gez(c)


def _baglamalar(dugum):
    return [b for d in _gez(dugum) for b in d.get("mountpoints") or [] if b]


def coz(metin):
    """lsblk çıktısından diskler, sistem diski de listede (silinemez işaretli)."""
    diskler = []
    for d in json.loads(metin).get("blockdevices") or []:
        if d.get("type") != "disk" or not AD.fullmatch(d.get("name") or ""):
            continue
        cocuk = d.get("children") or []
        baglar = _baglamalar(d)
        disk = Disk(d["name"], d["path"], int(d.get("size") or 0), (d.get("model") or "").strip(), (d.get("serial") or "").strip(),
                    bool(d.get("rota")), baglamalar=baglar)
        disk.bolumler = [(c["path"], c.get("fstype") or "", c.get("label") or c.get("partlabel") or "", int(c.get("size") or 0))
                         for c in cocuk]
        disk.bos = not cocuk and not d.get("fstype")
        turler = {(c.get("parttype") or "").lower() for c in _gez(d)}
        fs = {(c.get("fstype") or "") for c in _gez(d)}
        if any(not b.startswith("/run/media/") for b in baglar):
            disk.neden = ("Oyun diski olarak zaten kurulu." if all(b.startswith(("/var/mnt/", "/mnt/", "/run/media/")) for b in baglar)
                          else "Arristo bu diskte çalışıyor.")
        elif d.get("ro"):
            disk.neden = "Bu disk yazmaya karşı korumalı."
        elif d.get("rm") or d.get("tran") == "usb":
            disk.neden = "USB ile bağlı. Oyun diski bilgisayarın içinde olmalı."
        elif "BitLocker" in fs:
            disk.neden = "Windows'un şifrelediği bir disk. Arristo ona dokunmaz."
        elif EFI in turler or WINDOWS_KURTARMA in turler:
            disk.neden = "Bu diskte bir işletim sistemi var. Arristo onu silmez."
        elif fs & {"crypto_LUKS", "LVM2_member", "linux_raid_member", "zfs_member"}:
            disk.neden = "Şifreli ya da başka disklerle ortak kullanılan bir disk."
        elif disk.boyut < 32 * 1000 ** 3:
            disk.neden = "Oyun için çok küçük."
        diskler.append(disk)
    return diskler


def oku():
    return coz(subprocess.run(LSBLK, capture_output=True, text=True, check=True, timeout=20).stdout)


def onay_mi(metin):
    """Kullanıcı SİL yazdı mı? Büyük küçük ve noktalı noktasız fark etmez."""
    return metin.strip().replace("İ", "i").replace("I", "i").replace("ı", "i").lower() == "sil"


def fstab_satiri(uuid, nokta):
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", uuid) or not re.fullmatch(r"/var/mnt/oyunlar\d?", nokta):
        raise ValueError("beklenmeyen değer")
    # nofail: disk sökülürse ya da bozulursa bilgisayar yine açılır
    return f"UUID={uuid} {nokta} ext4 defaults,noatime,nofail,x-systemd.device-timeout=15s 0 2"


HATALAR = {
    3: "Disk bu arada değişti ya da bulunamadı. Hiçbir şey silinmedi, pencereyi kapatıp yeniden dene.",
    4: "Diskte Windows bulundu ya da içine bakılamadı. Hiçbir şey silinmedi.",
    5: "Disk şu an kullanılıyor. Hiçbir şey silinmedi. Açık dosyaları kapatıp yeniden dene.",
    6: "Disk hazırlanırken hata oldu. Disk arızalı olabilir.",
    126: "Yönetici izni verilmedi, hiçbir şey silinmedi.",
    127: "Yönetici izni verilmedi, hiçbir şey silinmedi.",
}
