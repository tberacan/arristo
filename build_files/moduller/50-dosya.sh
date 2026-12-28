#!/bin/bash
# Bilgisayar penceresi (org.arristo.Dosyalar) ve dosya renkleri
set -euxo pipefail

MENU=/usr/share/kio/servicemenus/arristo-renk.desktop
UYGULAMALAR=/usr/share/applications

# USB bellek ve bağlı olmayan diskleri görmek için gvfs gerekiyor
dnf5 install -y gvfs

# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir
chmod 0755 /usr/bin/arristo-dosyalar /usr/bin/arristo-etiket "${MENU}"
chmod 0644 "${UYGULAMALAR}/org.arristo.Dosyalar.desktop" /etc/xdg/autostart/arristo-dosya.desktop \
    /usr/share/arristo/python/arristo_dosya.py
chown root:root "${MENU}"

# Menüde "Dolphin" yerine Türkçe ad. Program silinmez, klasörleri hâlâ o açar.
DOLPHIN="${UYGULAMALAR}/org.kde.dolphin.desktop"
sed -i '/^Name\[tr\]=/d' "${DOLPHIN}"
sed -i '0,/^Name=/s||Name[tr]=Klasörler\nName=|' "${DOLPHIN}"

gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk-update-icon-cache -f /usr/share/icons/Arristo || true

# Bunlar olmadan pencere ya da renkler çalışmaz, derleme burada dursun
[[ -x /usr/bin/dolphin ]]
[[ -x /usr/libexec/gvfs-udisks2-volume-monitor ]]
python3 - /usr/bin/arristo-dosyalar /usr/bin/arristo-etiket <<'PY'
import sys
sys.path.insert(0, "/usr/share/arristo/python")
import arristo_dosya
for yol in sys.argv[1:]:
    with open(yol, encoding="utf-8") as f:
        compile(f.read(), yol, "exec")
menu = open("/usr/share/kio/servicemenus/arristo-renk.desktop", encoding="utf-8").read()
for renk in arristo_dosya.RENKLER:
    assert f"arristo-etiket renk {renk.kimlik} %F" in menu, renk
    open(f"/usr/share/icons/hicolor/scalable/apps/{renk.nokta_simgesi}.svg").close()
    open(f"/usr/share/icons/Arristo/scalable/places/{renk.klasor_simgesi}.svg").close()
PY

# Bunlar eksikse pencere yine çalışır, sadece uyar
if grep -qsi '^Indexing-Enabled=false' /etc/xdg/baloofilerc /usr/share/kde-settings/kde-profile/default/xdg/baloofilerc; then
    echo "UYARI: Baloo kapalı, Dolphin simgelerin altında renk adını göstermez"
fi
[[ -n "$(find /usr/lib64/qt6/plugins/kf6/kio -name 'filenamesearch*' 2>/dev/null)" ]] ||
    echo "UYARI: filenamesearch bulunamadı, arama çalışmayabilir"
if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "${UYGULAMALAR}/org.arristo.Dosyalar.desktop" || echo "UYARI: menü kaydını kontrol et"
fi
