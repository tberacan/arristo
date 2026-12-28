#!/usr/bin/python3
"""Bir sistem klasöründe Türkçesi olmayan yazıları listeler. Hiçbir şeyi değiştirmez.

    turkce_tarama.py [kök klasör] [--hepsi]

Çıktı: tür | dosya | yazı. Menüde görünmeyen kayıtlar atlanır, --hepsi onları da gösterir.
Her satır hata değildir: marka adları (Steam, Lutris...) çevrilmez.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Klasör -> tür. Burada .desktop biçimindeki dosyalar aranır.
KLASORLER = {
    "usr/share/applications": "menü",
    "usr/local/share/applications": "menü",
    "var/lib/flatpak/exports/share/applications": "menü",
    "etc/xdg/autostart": "açılış",
    "etc/skel/.config/autostart": "açılış",
    "usr/share/kio/servicemenus": "sağ tık",
    "usr/share/templates": "yeni oluştur",
    "usr/share/wayland-sessions": "giriş ekranı",
}
# Çevrilmemişse bilerek öyle kalan adlar
MARKALAR = {
    "steam", "steam (runtime)", "lutris", "waydroid", "winetricks", "protontricks", "firefox", "discord", "spotify",
    "obs studio", "heroic games launcher", "libreoffice", "gearlever", "gear lever", "flatseal", "warehouse",
    "protonplus", "mangohud", "gamescope", "kde connect", "konsole", "vim", "fish", "htop", "btop", "nvtop", "plasma",
    "plasma (wayland)", "plasma (x11)", "coolercontrol", "openrgb", "sunshine", "alpaca", "krita", "gimp",
}
# Bilinen İngilizce yazılar: (dosya, aranan, ne olduğu)
BILINEN = (
    ("usr/bin/bazzite-steam-firstrun", r'^\s*"tr"\)', "Steam ilk açılış penceresi", False),
    ("usr/libexec/ntfs-exfat-monitor-script", r'^\s*"tr"\)', "Windows diski uyarısı", False),
    ("usr/bin/bazzite-steam-bpm", r"Timed out stopping Steam", "Steam Büyük Ekran hatası", True),
    ("usr/libexec/ublue-nvidia-flatpak-runtime-notify", r"Runtime Mismatch", "NVIDIA bildirimi", True),
    ("usr/share/ublue-os/just/88-bazzite-webapps.just", r"Steam shortcut added", "Steam'e ekleme bildirimi", True),
    ("usr/share/ublue-os/just/83-bazzite-audio.just", r'node\.description = "(Game|Voice|Virtual Headphone)', "ses çıkışı adları", True),
    ("usr/share/ublue-os/motd/env.sh", r"^\s*tr\*\)", "terminal karşılaması", False),
    ("usr/share/ublue-os/bazaar/main.yaml", r"^hooks:", "mağazadaki uyarı pencereleri", True),
    ("etc/xdg/autostart/bazzite-announcement.desktop", r".", "Bazzite duyuruları açılışta çalışıyor", True),
    ("etc/skel/.config/autostart/bazzite-portal.desktop", r".", "Bazzite Portal açılışta çalışıyor", True),
    ("usr/share/kde-settings/kde-profile/default/xdg/kicker-extra-favoritesrc", r"yafti_gtk", "Portal sık kullanılanlarda", True),
)


def desktop_oku(yol):
    """{bölüm: {anahtar: değer}}"""
    bolumler, simdiki = {}, None
    for satir in yol.read_text(encoding="utf-8", errors="replace").splitlines():
        if satir.startswith("[") and satir.rstrip().endswith("]"):
            simdiki = bolumler.setdefault(satir.strip()[1:-1], {})
        elif simdiki is not None and "=" in satir and not satir.startswith("#"):
            k, d = satir.split("=", 1)
            simdiki.setdefault(k.strip(), d.strip())
    return bolumler


def cevrili(d, anahtar):
    return any(d.get(f"{anahtar}[{dil}]") for dil in ("tr", "tr_TR"))


def ceviri_gerekir(metin):
    return bool(re.search(r"[A-Za-z]{2}", metin)) and metin.casefold() not in MARKALAR


def desktop_tara(kok, hepsi=False):
    for klasor, tur in KLASORLER.items():
        for yol in sorted((kok / klasor).rglob("*.desktop")) if (kok / klasor).is_dir() else ():
            # Bizim dosyalarımız doğrudan Türkçe yazılır
            if "arristo" in yol.name or not yol.is_file():
                continue
            ad = str(yol.relative_to(kok))
            bolumler = desktop_oku(yol)
            ana = bolumler.get("Desktop Entry", {})
            gizli = any(ana.get(k, "").lower() == "true" for k in ("NoDisplay", "Hidden"))
            if (gizli or tur == "açılış") and not hepsi:
                continue  # açılışta çalışanların adı ekranda görünmez
            for bolum, d in bolumler.items():
                if bolum != "Desktop Entry" and not bolum.startswith("Desktop Action"):
                    continue
                for anahtar in ("Name", "GenericName", "Comment"):
                    if d.get(anahtar) and not cevrili(d, anahtar) and ceviri_gerekir(d[anahtar]):
                        yield tur, ad, f"{'eylem ' if bolum != 'Desktop Entry' else ''}{anahtar}: {d[anahtar]}"


def parca_tara(kok):
    """Plasma parçaları, KWin efektleri ve KRunner eklentileri."""
    for yol in sorted((kok / "usr/share").glob("*/*/*/metadata.json")) if (kok / "usr/share").is_dir() else ():
        if "arristo" in str(yol):
            continue
        try:
            k = json.loads(yol.read_text(encoding="utf-8")).get("KPlugin", {})
        except (OSError, ValueError, AttributeError):
            continue
        if k.get("Name") and not cevrili(k, "Name") and ceviri_gerekir(k["Name"]):
            yield "parça", str(yol.relative_to(kok)), f"Name: {k['Name']}"


def izin_tara(kok):
    """Şifre penceresinde çıkan açıklamalar. gettext-domain varsa çevirisi başka dosyadadır."""
    dizin = kok / "usr/share/polkit-1/actions"
    for yol in sorted(dizin.glob("*.policy")) if dizin.is_dir() else ():
        if "arristo" in yol.name:
            continue
        try:
            agac = ET.parse(yol)
        except (ET.ParseError, OSError):
            continue
        dil = "{http://www.w3.org/XML/1998/namespace}lang"
        for eylem in agac.iter("action"):
            for m in eylem.findall("message"):
                if m.get(dil) is None and m.get("gettext-domain") is None and m.text and \
                        not any((x.get(dil) or "").startswith("tr") for x in eylem.findall("message")):
                    yield "şifre penceresi", str(yol.relative_to(kok)), " ".join(m.text.split())


def bilinen_tara(kok):
    for ad, desen, ne, kotu in BILINEN:
        yol = kok / ad
        if yol.is_file() and bool(re.search(desen, yol.read_text(encoding="utf-8", errors="replace"), re.M)) == kotu:
            yield "Bazzite", ad, ne


def tara(kok, hepsi=False):
    yield from bilinen_tara(kok)
    yield from desktop_tara(kok, hepsi)
    yield from parca_tara(kok)
    yield from izin_tara(kok)


def main(arg):
    hepsi = "--hepsi" in arg
    arg = [a for a in arg if a != "--hepsi"]
    kok = Path(arg[0] if arg else "/")
    if len(arg) > 1 or not kok.is_dir():
        print(__doc__, file=sys.stderr)
        return 2
    sayi = 0
    for tur, ad, metin in tara(kok, hepsi):
        print(f"{tur} | {ad} | {metin}")
        sayi += 1
    print(f"Toplam: {sayi}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
