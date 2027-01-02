#!/bin/bash
# Güvenlik duvarı, Windows'a geçiş, disk ekleme, donanım denetimi, oyun sorgulama
set -euo pipefail
chmod 0755 /usr/libexec/arristo-{windows,disk-yardimci,tasin-yardimci} /usr/bin/arristo-{disk,donanim,oyunum,fortnite,tasin,konsol}
command -v lsblk sfdisk wipefs mkfs.ext4 blkid findmnt lspci vulkaninfo
command -v efibootmgr >/dev/null || echo "::warning::UYARI: efibootmgr yok, Windows'a geç düğmesi çıkmaz"

ujust --summary | tr ' ' '\n' | grep -qx check-anticheat || echo "::warning::UYARI: Bazzite'ın hile koruması denetimi yok, Fortnite hazırlığı çalışmaz"

### Fedora'nın varsayılanı 1025-65535 arasını dışarıya açık bırakıyor. Kullanıcının kendi seçtiği bölge değişmez.
for s in dhcpv6-client mdns samba-client kdeconnect steam-streaming steam-lan-transfer; do
    [[ -s "/usr/lib/firewalld/services/$s.xml" ]] || { echo "HATA: güvenlik duvarında $s tanımı yok"; exit 1; }
done
sed -i 's/^DefaultZone=.*/DefaultZone=Arristo/' /etc/firewalld/firewalld.conf
grep -qx 'DefaultZone=Arristo' /etc/firewalld/firewalld.conf
firewall-offline-cmd --check-config
[[ "$(firewall-offline-cmd --get-default-zone)" == Arristo ]]

### Konsol modu: KWin'in oyun kolu eklentisi ve KDE'nin ekran klavyesi
rpm -q plasma-keyboard || dnf5 install -y plasma-keyboard
[[ -s /usr/share/applications/org.kde.plasma.keyboard.desktop ]]
ls /usr/lib64/qt6/plugins/kwin/plugins/ | grep -i gamecontroller || echo "::warning::UYARI: KWin oyun kolu eklentisi yok, Konsol modunda masaüstü kolla çalışmaz"
[[ -x /usr/bin/bazzite-steam-bpm ]]

### Sneak'in gizli bağlantısı. Tor kendiliğinden başlamaz, yalnız Sneak açılınca çalışır
rpm -q tor || dnf5 install -y --setopt=install_weak_deps=0 tor
chmod 0755 /usr/libexec/arristo-gizli /usr/libexec/arristo-gizli-baglan
systemctl disable tor.service 2>/dev/null || true
getent passwd toranon || systemd-sysusers tor.conf
command -v nft tor
/usr/bin/tor --defaults-torrc /dev/null -f /usr/share/arristo/tor/torrc --verify-config || echo "::warning::UYARI: Tor ayarı derlerken denetlenemedi"

### Kurulum USB'sinin bıraktığı bilgiyle ilk hesabı açar
chmod 0755 /usr/libexec/arristo-ilk-acilis
systemctl enable arristo-ilk-acilis.service
