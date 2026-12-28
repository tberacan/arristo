#!/usr/bin/python3
"""Kullanıcının görebildiği yerlerde Bazzite, Fedora ve KDE adını Arristo yapar (derleme sırasında).

    kimlik.py [kök klasör]

Aranan dosya ya da yazı yoksa derleme durmaz, "UYARI" yazılır.
Bilerek dokunulmayanlar: lisans metinleri, os-release içindeki ID, image-info.json, paket ve
dosya adları. Başka programlar bunlara bakıyor. "Bazzite tabanlıdır" yazısı Hakkında ekranında kalır.
"""
import base64
import gzip
import json
import re
import shutil
import sys
from pathlib import Path

KOK = Path(sys.argv[1] if len(sys.argv) > 1 else "/")
SITE = "https://github.com/tberacan/arristo"
DUVAR = "/usr/share/wallpapers/Arristo/contents/images/3840x2160.jpg"
uyari = 0


def uyar(metin):
    global uyari
    uyari += 1
    print("UYARI:", metin)


def bul(*kaliplar):
    return sorted({y for k in kaliplar for y in KOK.glob(k)})


def degistir(ad, *ciftler):
    """(aranan düzenli ifade, yeni yazı) çiftlerini uygular."""
    yol = KOK / ad
    if not yol.is_file():
        uyar(f"{ad} yok")
        return
    eski = yeni = yol.read_text(encoding="utf-8")
    for aranan, sonra in ciftler:
        yeni, sayi = re.subn(aranan, lambda _m, s=sonra: s, yeni, flags=re.M)
        if not sayi:
            uyar(f"{ad} içinde bulunamadı: {aranan[:60]}")
    if yeni != eski:
        yol.write_text(yeni, encoding="utf-8")
        print("Kimlik:", yol)


# --- Sistem bilgisi

degistir(
    "usr/lib/os-release",
    (r"^HOME_URL=.*", f'HOME_URL="{SITE}"'),
    (r"^DOCUMENTATION_URL=.*", f'DOCUMENTATION_URL="{SITE}"'),
    (r"^SUPPORT_URL=.*", f'SUPPORT_URL="{SITE}/issues"'),
    (r"^BUG_REPORT_URL=.*", f'BUG_REPORT_URL="{SITE}/issues"'),
    (r"^ANSI_COLOR=.*", 'ANSI_COLOR="0;38;2;26;119;217"'),
)
# Önyükleyici kurulurken BIOS'un açılış listesine yazılan ad buradan gelir (bootupd)
yayin = KOK / "etc/system-release"
if yayin.is_file():
    metin = re.sub(r"^.*?(?= release )", "Arristo", yayin.read_text(encoding="utf-8"), count=1)
    if metin.startswith("Arristo release"):
        # Fedora'da bağlantı olabilir: asıl fedora-release dosyası değişmesin
        if yayin.is_symlink():
            yayin.unlink()
        yayin.write_text(metin, encoding="utf-8")
    else:
        uyar("etc/system-release beklenen biçimde değil")
else:
    uyar("etc/system-release yok")

# --- Açılış

# BIOS listedeki kaydı kaybederse shim onu bu dosyadaki adla yeniden yazar
kayitlar = [y for k in ("usr/lib/bootupd/updates", "usr/lib/efi", "usr/lib/ostree-boot/efi")
            for y in (KOK / k).rglob("*.[cC][sS][vV]") if y.name.upper().startswith("BOOT")]
for yol in kayitlar:
    ham = yol.read_bytes()
    yeni = ham.replace("Fedora".encode("utf-16-le"), "Arristo".encode("utf-16-le"))
    if yeni != ham:
        yol.write_bytes(yeni)
        print("Kimlik:", yol)
if not kayitlar:
    uyar("BIOS kaydı dosyası (BOOTX64.CSV) bulunamadı")

menuler = bul("usr/lib/bootupd/grub2-static/**/*.cfg", "etc/grub.d/30_uefi-firmware")
bulundu = False
for yol in menuler:
    metin = yol.read_text(encoding="utf-8")
    if "UEFI Firmware Settings" in metin:
        yol.write_text(metin.replace("UEFI Firmware Settings", "BIOS menüsü (UEFI)"), encoding="utf-8")
        bulundu = True
if not bulundu:
    uyar("GRUB'un BIOS satırı bulunamadı")
if not any("custom.cfg" in y.read_text(encoding="utf-8") for y in menuler):
    uyar("GRUB custom.cfg okumuyor, açılış menüsü görünümü çalışmayabilir")

# Açılışta Esc'ye basınca görünen satırlar
BIRIMLER = {
    "system/bazzite-hardware-setup.service": "Donanım ayarları",
    "system/bazzite-flatpak-manager.service": "Program mağazası ayarları",
    "system/bazzite-iwd-migration.service": "Kablosuz ağ ayarları",
    "system/bazzite-libvirtd-setup.service": "Sanal makine ayarları",
    "system/flatpak-add-fedora-repos.service": "Program deposu ayarları",
    "system/uupd.service": "Arristo güncellemesi",
    "system/uupd.timer": "Arristo güncelleme zamanlayıcısı",
    "user/bazzite-user-setup.service": "Kullanıcı ayarları",
    "user/bazzite-dynamic-fixes.service": "Oturum düzeltmeleri",
}
for ad, aciklama in BIRIMLER.items():
    if (KOK / "usr/lib/systemd" / ad).is_file():
        klasor = KOK / "usr/lib/systemd" / f"{ad}.d"
        klasor.mkdir(exist_ok=True)
        (klasor / "50-arristo-ad.conf").write_text(f"[Unit]\nDescription={aciklama}\n", encoding="utf-8")

# --- Giriş ve masaüstü

# İlk girişte, bizim görünümümüz uygulanmadan önce de Arristo görünsün
degistir("etc/xdg/kdeglobals", (r"^LookAndFeelPackage=.*", "LookAndFeelPackage=org.arristo.desktop"))
(KOK / "etc/xdg").mkdir(parents=True, exist_ok=True)
(KOK / "etc/xdg/ksplashrc").write_text("[KSplash]\nEngine=KSplashQML\nTheme=org.arristo.desktop\n", encoding="utf-8")

# Giriş ekranındaki oturum adı. Dosya adı aynı kalır, seçili oturum bozulmaz.
oturumlar = bul("usr/share/wayland-sessions/plasma*.desktop", "usr/share/xsessions/plasma*.desktop")
for yol in oturumlar:
    satirlar = yol.read_text(encoding="utf-8").splitlines()
    satirlar = [s for s in satirlar if not re.match(r"(Name|Comment)\[", s)]
    satirlar = ["Name=Arristo (X11)" if s.startswith("Name=") and "xsessions" in str(yol)
                else "Name=Arristo" if s.startswith("Name=")
                else "Comment=Arristo masaüstü" if s.startswith("Comment=") else s for s in satirlar]
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
if not oturumlar:
    uyar("oturum dosyası bulunamadı")

# Görünüm listesindeki adlar
for yol in bul("usr/share/plasma/look-and-feel/*/metadata.json", "usr/share/plasma/desktoptheme/*/metadata.json"):
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except ValueError:
        uyar(f"{yol} okunamadı")
        continue
    bilgi, degisti = veri.get("KPlugin", {}), False
    for anahtar, deger in bilgi.items():
        if re.match(r"(Name|Description)\b", anahtar) and re.search(r"Fedora|Bazzite", str(deger)):
            bilgi[anahtar] = re.sub(r"Fedora|Bazzite", "Klasik", deger)
            degisti = True
    if degisti:
        yol.write_text(json.dumps(veri, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")

# Bazzite ve Fedora duvar kağıtları, seçim listesinde adlarıyla görünüyorlar
arka = KOK / "usr/share/backgrounds"
for yol in bul("usr/share/wallpapers/bazzite*", "usr/share/wallpapers/convergence*", "usr/share/wallpapers/ublue*",
               "usr/share/wallpapers/Fedora*", "usr/share/wallpapers/F[0-9][0-9]*"):
    if yol.is_dir() and not yol.is_symlink():
        shutil.rmtree(yol)
    else:
        yol.unlink()
for ad in ("default.jxl", "default-dark.jxl"):
    yol = arka / ad
    if yol.is_symlink() and "convergence" in str(yol.readlink()):
        yol.unlink()
        yol.symlink_to(DUVAR)

# --- Logolar: dosya adı aynı kalır, içindeki resim bizimki olur

logo = KOK / "usr/share/pixmaps/arristo.png"


def svg(png):
    veri = base64.b64encode(png).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'width="256" height="256" viewBox="0 0 256 256">'
            f'<image width="256" height="256" xlink:href="data:image/png;base64,{veri}"/></svg>\n').encode()


def logolar():
    ham = logo.read_bytes()
    pngler = []
    for yol in bul("usr/share/pixmaps/fedora*logo*", "usr/share/pixmaps/system-logo*",
                   "usr/share/icons/hicolor/**/bazzite-logo*", "usr/share/icons/hicolor/**/fedora-logo*",
                   "usr/share/icons/hicolor/**/distributor-logo.*",
                   "usr/share/icons/hicolor/**/distributor-logo-white.*", "usr/share/icons/hicolor/**/start-here.*",
                   "usr/share/plasma/look-and-feel/com.valve.*/contents/splash/images/bazzite_logo.svgz"):
        if yol.is_symlink() or not yol.is_file():
            continue
        if yol.suffix == ".svg":
            yol.write_bytes(svg(ham))
        elif yol.suffix == ".svgz":
            yol.write_bytes(gzip.compress(svg(ham), mtime=0))
        elif yol.suffix == ".png":
            pngler.append(yol)
    if not pngler:
        return
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
    except (ImportError, ValueError) as hata:
        uyar(f"PNG logolar çizilemedi: {hata}")
        return
    for yol in pngler:
        eski = GdkPixbuf.Pixbuf.new_from_file(str(yol))
        en, boy = eski.get_width(), eski.get_height()
        kenar = min(en, boy)
        tuval = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, en, boy)
        tuval.fill(0)
        kucuk = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(logo), kenar, kenar, True)
        kucuk.copy_area(0, 0, kucuk.get_width(), kucuk.get_height(), tuval,
                        (en - kucuk.get_width()) // 2, (boy - kucuk.get_height()) // 2)
        tuval.savev(str(yol), "png", [], [])


if logo.is_file():
    try:
        logolar()
    except Exception as hata:  # GLib hataları dahil: logo yüzünden derleme durmasın
        uyar(f"logolar değiştirilemedi: {hata}")
else:
    uyar("arristo.png yok, logolar değişmedi")

# --- Yönetici izni penceresi ve terminal

for yol in bul("usr/share/polkit-1/actions/org.bazzite.*.policy"):
    metin = yol.read_text(encoding="utf-8")
    metin = re.sub(r"<vendor>.*?</vendor>", "<vendor>Arristo</vendor>", metin)
    metin = re.sub(r"<vendor_url>.*?</vendor_url>", f"<vendor_url>{SITE}</vendor_url>", metin)
    yol.write_text(metin, encoding="utf-8")

degistir(
    "usr/share/ublue-os/bazzite/fastfetch.jsonc",
    # Yalnız "bazzite:stable" yazan satır
    (r'^ *\{\s*"type": "command",\s*"key": "[^"]*",\s*"text": "/usr/libexec/bazzite-fetch-image"\s*\},\n', ""),
    (r'"host": "magenta"', '"host": "light_blue"'),
    ("\U000f08db", "\U000f033d"),  # Fedora simgesi yerine Linux simgesi
)
degistir("usr/libexec/bazzite-bling-fastfetch", (r"139;62;165", "26;119;217"))
degistir(
    "usr/bin/dnf",
    (r'echo -e "ERROR: Fedora Atomic images.*" >&2$',
     'echo "Arristo\'ya dnf ile program kurulmaz. Programları Mağaza\'dan kurabilirsin." >&2'),
    (r'^ *\$\{SUDO_USER:\+sudo -u \$SUDO_USER dbus-launch\} bash -lc .*docs\.bazzite\.gg.*\n', ""),
)

print(f"Kimlik bitti, {uyari} uyarı")
