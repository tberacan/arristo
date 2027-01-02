#!/bin/bash
# Güvenlik duvarı, Mağaza'nın önceden hazırlanması, Windows'a geçiş, disk ekleme, donanım denetimi, oyun sorgulama
set -euo pipefail
chmod 0755 /usr/libexec/arristo-{windows,disk-yardimci} /usr/bin/arristo-{disk,donanim,oyunum}
command -v lsblk sfdisk wipefs mkfs.ext4 blkid findmnt lspci vulkaninfo
command -v efibootmgr >/dev/null || echo "::warning::UYARI: efibootmgr yok, Windows'a geç düğmesi çıkmaz"

### Fedora'nın varsayılanı 1025-65535 arasını dışarıya açık bırakıyor. Kullanıcının kendi seçtiği bölge değişmez.
for s in dhcpv6-client mdns samba-client kdeconnect steam-streaming steam-lan-transfer; do
    [[ -s "/usr/lib/firewalld/services/$s.xml" ]] || { echo "HATA: güvenlik duvarında $s tanımı yok"; exit 1; }
done
sed -i 's/^DefaultZone=.*/DefaultZone=Arristo/' /etc/firewalld/firewalld.conf
grep -qx 'DefaultZone=Arristo' /etc/firewalld/firewalld.conf
firewall-offline-cmd --check-config
[[ "$(firewall-offline-cmd --get-default-zone)" == Arristo ]]

[[ -s /usr/lib/systemd/user/io.github.kolunmi.Bazaar.service ]] || echo "::warning::UYARI: Mağaza hizmeti yok, önceden hazırlanamaz"
systemctl --global enable arristo-magaza.timer
