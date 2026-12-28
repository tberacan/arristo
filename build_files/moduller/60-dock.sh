#!/bin/bash
# Dock: izinler ve dock'un dayandığı sistem parçalarının kontrolü.
# Bizim dosyamız eksikse derleme durur. Sistem parçası eksikse dock yine çalışır, kayda uyarı düşer.
set -euo pipefail

KOK="${KOK:-}"
PARCA="${KOK}/usr/share/plasma/plasmoids/org.arristo.dock"

chmod 0755 "${KOK}/usr/bin/arristo-dock"

for f in metadata.json contents/config/main.xml contents/config/config.qml contents/ui/kod/dock.js \
    contents/ui/{main,Dock,Sira,DockSimge,UstKatman,Menu,CopKutusu,Baslatici,Satir,Ayarlar}.qml; do
    [[ -s "${PARCA}/$f" ]] || { echo "HATA: ${PARCA}/$f yok"; exit 1; }
done
[[ -s "${KOK}/usr/share/arristo/gorunum/dock-gecis.js" ]] || { echo "HATA: dock-gecis.js yok"; exit 1; }

# modül : yoksa ne olur
while IFS=: read -r modul sonuc; do
    [[ -d "${KOK}/usr/lib64/qt6/qml/${modul}" ]] || echo "UYARI: QML modülü ${modul} yok, ${sonuc}"
done <<'LISTE'
org/kde/layershell:dock simgeleri az büyüyecek
org/kde/plasma/private/kicker:başlatıcı açılmayacak
org/kde/taskmanager:dock açılmayacak
org/kde/plasma/plasma5support:çöp boşaltılamayacak
Qt/labs/folderlistmodel:çöpün dolu olduğu görünmeyecek
QtCore:çöpün dolu olduğu görünmeyecek
LISTE
for k in kdialog ktrash6 kioclient busctl; do
    [[ -x "${KOK}/usr/bin/$k" ]] || echo "UYARI: $k yok, çöp kutusu veya dock geçişi eksik çalışır"
done
