"""Donanım denetimi: her parça için sonuç. Yalnız okur, hiçbir şeyi değiştirmez.

Denenmeyen şeye "çalışıyor" denmez: ekran kartında sürücünün gerçekten yanıt verdiğine, seste çıkış olduğuna,
ağda bağlantıya bakılır. Kulağın duyduğunu ya da oyunun açıldığını bu pencere bilemez.
"""
import glob
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

TAMAM, UYARI, HATA, BILGI = "tamam", "uyari", "hata", "bilgi"
# PCI sınıfı -> hangi başlıkta eksik sürücü sayılır
SINIF = {"03": "ekran", "02": "ag", "04": "ses"}


@dataclass
class Sonuc:
    parca: str
    simge: str
    durum: str
    ozet: str
    oneri: str = ""
    komut: tuple = ()      # önerinin düğmesi
    dugme: str = ""


def kos(*komut, sure=20):
    """Çıktı; program yoksa ya da hata verdiyse None."""
    try:
        s = subprocess.run(komut, capture_output=True, text=True, timeout=sure, env={**os.environ, "LC_ALL": "C.UTF-8"})
        return s.stdout if s.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def oku(yol):
    try:
        return Path(yol).read_text("utf-8", "replace").strip()
    except OSError:
        return ""


def pci(metin):
    """lspci -Dvmmnnk çıktısı -> [{sinif, ad, surucu, uretici}]"""
    liste = []
    for blok in (metin or "").strip().split("\n\n"):
        a = dict(s.split(":\t", 1) for s in blok.split("\n") if ":\t" in s)
        kod = re.search(r"\[([0-9a-f]{4})\]$", a.get("Class", ""))
        uretici = re.search(r"\[([0-9a-f]{4})\]$", a.get("Vendor", ""))
        if kod:
            liste.append({"sinif": kod.group(1), "ad": re.sub(r"\s*\[[0-9a-f]{4}\]$", "", a.get("Device", "")),
                          "surucu": a.get("Driver", ""), "uretici": uretici.group(1) if uretici else ""})
    return liste


def kisa_ad(ad):
    """Köşeli parantez içindeki satış adı: GA106 [GeForce RTX 3060] -> GeForce RTX 3060"""
    k = re.search(r"\[(.+)\]", ad)
    return k.group(1) if k else ad or "Bilinmeyen parça"


# --- Parçalar

def ekran_karti(aygitlar, nvidia, vulkan, guvenli_onyukleme):
    """nvidia: "ad, sürücü" ya da None. vulkan: vulkaninfo --summary çıktısı ya da None."""
    kartlar = [a for a in aygitlar if a["sinif"].startswith("03")]
    vk = [m for m in re.findall(r"deviceName\s*=\s*(.+)", vulkan or "") if "llvmpipe" not in m]
    sonuc = []
    for k in kartlar:
        ad = kisa_ad(k["ad"])
        if k["uretici"] == "10de":
            if nvidia and k["surucu"] == "nvidia":
                isim, _, surum = nvidia.strip().split("\n")[0].partition(",")
                s = Sonuc("Ekran kartı", "arristo-ayar-ekran", TAMAM, f"{isim.strip()}, sürücü {surum.strip()}")
            elif guvenli_onyukleme:
                s = Sonuc("Ekran kartı", "arristo-ayar-ekran", HATA, f"{ad}: NVIDIA sürücüsü yüklenemedi",
                          "BIOS'ta Secure Boot açık ve sürücünün anahtarı tanıtılmamış olabilir. Oyunlar açılmaz ya da çok yavaş olur.")
            else:
                s = Sonuc("Ekran kartı", "arristo-ayar-ekran", HATA, f"{ad}: NVIDIA sürücüsü çalışmıyor",
                          "Arristo'nun NVIDIA sürümü kurulu olmayabilir. GTX 10 ve daha eski kartlar desteklenmiyor.")
        elif k["surucu"] in ("", "simple-framebuffer"):
            s = Sonuc("Ekran kartı", "arristo-ayar-ekran", HATA, f"{ad}: sürücüsü yok", "Görüntü gelir ama oyunlar çok yavaş olur.")
        else:
            s = Sonuc("Ekran kartı", "arristo-ayar-ekran", TAMAM, f"{ad}, sürücü {k['surucu']}")
        if s.durum == TAMAM and vulkan is not None and not vk:
            s = Sonuc(s.parca, s.simge, HATA, s.ozet, "Sürücü var ama oyunların kullandığı Vulkan yanıt vermiyor. Yeniden başlatıp tekrar dene.")
        sonuc.append(s)
    return sonuc or [Sonuc("Ekran kartı", "arristo-ayar-ekran", HATA, "Bulunamadı")]


def islemci(cpuinfo):
    ad = re.search(r"^model name\s*:\s*(.+)$", cpuinfo, re.M)
    n = len(re.findall(r"^processor\s*:", cpuinfo, re.M))
    return Sonuc("İşlemci", "hwinfo", TAMAM, (re.sub(r"\s+", " ", ad.group(1)) if ad else "Bilinmeyen işlemci") + f", {n} iş parçacığı")


def bellek(meminfo):
    kb = int((re.search(r"^MemTotal:\s*(\d+)", meminfo, re.M) or [0, 0])[1])
    gb = kb / 1024 ** 2
    # Çekirdek biraz ayırır, 16 GB 15,5 görünür: takılı olan boya yuvarlanır
    takili = min((x for x in (2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64, 96, 128, 192, 256) if x >= gb), default=round(gb))
    if gb < 7:
        return Sonuc("Bellek", "arristo-ayar-programlar", UYARI, f"{takili} GB", "Yeni oyunlar için 16 GB öneriliyor.")
    return Sonuc("Bellek", "arristo-ayar-programlar", TAMAM, f"{takili} GB")


def diskler(surucular):
    """surucular: [{ad, kotu, saat}], udisks'in okuduğu sağlık bilgisi. kotu=None: okunamadı."""
    sonuc = []
    for s in surucular:
        yil = f", {s['saat'] / 8760:.1f} yıl çalışmış".replace(".", ",") if s.get("saat") and s["saat"] > 4380 else ""
        if s["kotu"]:
            sonuc.append(Sonuc("Disk", "arristo-ayar-disk", HATA, s["ad"] + yil, "Disk bozulmak üzere olduğunu bildiriyor. Dosyalarını hemen yedekle."))
        elif s["kotu"] is None:
            sonuc.append(Sonuc("Disk", "arristo-ayar-disk", BILGI, s["ad"], "Sağlık bilgisi okunamadı."))
        else:
            sonuc.append(Sonuc("Disk", "arristo-ayar-disk", TAMAM, f"{s['ad']}, sağlıklı{yil}"))
    return sonuc


def bos_yer(bos, toplam):
    gb = bos / 1000 ** 3
    if gb < 20 or bos < toplam * 0.05:
        return Sonuc("Boş yer", "arristo-ayar-disk", UYARI, f"{gb:.0f} GB kaldı", "Yer bitmek üzere. Güncelleme ve oyun inemeyebilir.",
                     ("filelight",), "Ne yer kaplıyor?")
    return Sonuc("Boş yer", "arristo-ayar-disk", TAMAM, f"{gb:.0f} GB boş")


def ag(nmcli, baglanti, eksik):
    if eksik:
        return Sonuc("İnternet", "arristo-ayar-ag", HATA, f"{kisa_ad(eksik[0]['ad'])}: sürücüsü yok",
                     "Bu ağ kartı Linux'ta tanınmıyor olabilir. Kablo ya da USB ağ kartı kullanabilirsin.")
    acik = [s.split(":") for s in (nmcli or "").split("\n") if re.match(r"(ethernet|wifi):connected", s)]
    if (baglanti or "").strip() == "full" and acik:
        return Sonuc("İnternet", "arristo-ayar-ag", TAMAM, "Kabloyla bağlı" if acik[0][0] == "ethernet" else "Wi-Fi ile bağlı")
    return Sonuc("İnternet", "arristo-ayar-ag", UYARI, "Bağlı değil", "", ("systemsettings", "kcm_networkmanagement"), "Ağ ayarları")


def bluetooth(var):
    return Sonuc("Bluetooth", "arristo-ayar-bluetooth", TAMAM if var else BILGI, "Hazır" if var else "Bu bilgisayarda yok")


def ses(varsayilan, eksik):
    ad = (varsayilan or "").strip()
    if ad and ad != "auto_null":
        return Sonuc("Ses", "arristo-ayar-ses", TAMAM, "Çıkış hazır")
    return Sonuc("Ses", "arristo-ayar-ses", HATA if eksik else UYARI, "Ses çıkışı bulunamadı",
                 "Hoparlörü ya da kulaklığı takıp yeniden denetle.")


def ekranlar(metin):
    """kscreen-doctor -j çıktısı: aynı çözünürlükte daha yüksek yenileme hızı varsa önerir."""
    try:
        cikislar = json.loads(metin or "{}").get("outputs") or []
    except ValueError:
        cikislar = []
    sonuc = []
    for c in cikislar:
        kipler = {str(k.get("id")): k for k in c.get("modes") or []}
        simdi = kipler.get(str(c.get("currentModeId")))
        if not c.get("connected") or not c.get("enabled") or not simdi:
            continue
        boy = simdi["size"]
        ayni = [k for k in kipler.values() if k["size"] == boy]
        en = max(ayni, key=lambda k: k["refreshRate"])
        ozet = f"{boy['width']}x{boy['height']}, {round(simdi['refreshRate'])} Hz"
        if en["refreshRate"] - simdi["refreshRate"] > 5:
            sonuc.append(Sonuc("Ekran", "arristo-ayar-ekran", UYARI, ozet, f"Ekranın {round(en['refreshRate'])} Hz destekliyor.",
                               ("kscreen-doctor", f"output.{c['name']}.mode.{en['id']}"), f"{round(en['refreshRate'])} Hz yap"))
        else:
            sonuc.append(Sonuc("Ekran", "arristo-ayar-ekran", TAMAM, ozet))
    return sonuc


def oyun_kolu(aygit_metni):
    adlar = [m.group(1) for b in aygit_metni.split("\n\n") if re.search(r"^H: Handlers=.*\bjs\d", b, re.M)
             if (m := re.search(r'^N: Name="(.+)"', b, re.M))]
    if adlar:
        return Sonuc("Oyun kolu", "arristo-ayar-oyun", TAMAM, ", ".join(dict.fromkeys(adlar)), "", ("systemsettings", "kcm_gamecontroller"), "Düğmeleri dene")
    return Sonuc("Oyun kolu", "arristo-ayar-oyun", BILGI, "Takılı değil")


# --- Toplama

def udisks():
    """Disklerin adı ve sağlık bilgisi, yönetici izni gerekmez."""
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio, GLib
        veri = Gio.bus_get_sync(Gio.BusType.SYSTEM).call_sync(
            "org.freedesktop.UDisks2", "/org/freedesktop/UDisks2", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects",
            None, GLib.VariantType("(a{oa{sa{sv}}})"), Gio.DBusCallFlags.NONE, 15000, None).unpack()[0]
    except Exception:  # udisks yoksa disk satırı çıkmaz, pencere yine açılır
        return []
    liste = []
    for arayuzler in veri.values():
        s = arayuzler.get("org.freedesktop.UDisks2.Drive")
        if not s or s.get("Removable") or s.get("ConnectionBus") == "usb" or not s.get("Size"):
            continue
        ata = arayuzler.get("org.freedesktop.UDisks2.Drive.Ata") or {}
        nvme = arayuzler.get("org.freedesktop.UDisks2.NVMe.Controller") or {}
        kotu, saat = None, 0
        if ata.get("SmartUpdated"):
            kotu, saat = bool(ata.get("SmartFailing")), ata.get("SmartPowerOnSeconds", 0) / 3600
        elif nvme.get("SmartUpdated"):
            kotu, saat = bool(nvme.get("SmartCriticalWarning")), nvme.get("SmartPowerOnHours", 0)
        gb = s["Size"] / 1000 ** 3
        boy = f"{gb / 1000:.1f} TB".replace(".0", "").replace(".", ",") if gb > 950 else f"{gb:.0f} GB"
        liste.append({"ad": f"{s.get('Model') or 'Disk'}, {boy}", "kotu": kotu, "saat": saat})
    return sorted(liste, key=lambda x: x["ad"])


def topla():
    aygitlar = pci(kos("lspci", "-Dvmmnnk"))
    eksik = {ad: [a for a in aygitlar if a["sinif"].startswith(k) and not a["surucu"]] for k, ad in SINIF.items()}
    yer = os.statvfs("/var")
    return [
        *ekran_karti(aygitlar, kos("nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"), kos("vulkaninfo", "--summary"),
                     "enabled" in (kos("mokutil", "--sb-state") or "")),
        *ekranlar(kos("kscreen-doctor", "-j")),
        islemci(oku("/proc/cpuinfo")), bellek(oku("/proc/meminfo")), *diskler(udisks()), bos_yer(yer.f_bavail * yer.f_frsize, yer.f_blocks * yer.f_frsize),
        ag(kos("nmcli", "-t", "-f", "TYPE,STATE", "device"), kos("nmcli", "networking", "connectivity"), eksik["ag"]),
        ses(kos("pactl", "get-default-sink"), eksik["ses"]), bluetooth(bool(glob.glob("/sys/class/bluetooth/hci*"))),
        oyun_kolu(oku("/proc/bus/input/devices")),
    ]


def ozet(sonuclar):
    hata = sum(s.durum == HATA for s in sonuclar)
    uyari = sum(s.durum == UYARI for s in sonuclar)
    if hata:
        return "Sorunlu parça var" if hata == 1 else f"{hata} parçada sorun var"
    return f"Çalışıyor, {uyari} öneri var" if uyari else "Her şey yolunda görünüyor"
