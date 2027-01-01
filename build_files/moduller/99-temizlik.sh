#!/bin/bash
# Gereksiz programlar (Bera, 2 Ocak 2027). Waydroid bilerek kalıyor.
set -euo pipefail
KOK="${KOK:-}"
UYG="${KOK}/usr/share/applications"

# "Birlikte aç" penceresi menüden gizlenmiş programları da gösteriyor, o yüzden girişleri tümden silinir.
# Paketleri kalır: bir kısmını sistemin başka parçaları kullanıyor (Portal'ın listesini Araçlar okuyor).
for ad in bazzite-documentation discourse bbrew btop htop fish vim io.github.ublue_os.yafti_gtk io.github.rfrench3.bazzite-updater \
    io.github.Xarishark.bazzite_portal org.kde.akonadi.configdialog org.kde.akonadi signon-ui cartes-geo-handler wheelmap-geo-handler \
    geoclue-demo-agent gnome-disk-image-writer; do
    rm -f "${UYG}/${ad}.desktop"
done

[[ -z "${KOK}" ]] || exit 0
# Paketi de silinenler. Başka bir şey ihtiyaç duyuyorsa rpm silmez, yalnız menüden kalkar.
#   btrfs-assistant: btrfs bakımı   cardwire-gui: çift ekran kartı ayarı   kdebugsettings: geliştirici kaydı   khelpcenter: İngilizce yardım
declare -A GIRIS=([btrfs-assistant]=btrfs-assistant [cardwire-gui]=cardwire-gui [kdebugsettings]=org.kde.kdebugsettings [khelpcenter]=org.kde.khelpcenter)
for paket in "${!GIRIS[@]}"; do
    rpm -q "${paket}" >/dev/null || continue
    if rpm -e "${paket}"; then
        echo "Kaldırıldı: ${paket}"
    else
        rm -f "${UYG}/${GIRIS[$paket]}.desktop"
        echo "::warning::UYARI: ${paket} silinemedi, yalnız menüden kalktı"
    fi
done
