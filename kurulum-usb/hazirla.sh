#!/bin/bash
set -euxo pipefail
mkdir -p "$(realpath -m /root)"
dnf install -y --setopt=install_weak_deps=0 \
    cage gtk4 libadwaita python3-gobject adwaita-icon-theme google-noto-sans-vf-fonts glibc-langpack-tr \
    mesa-dri-drivers NetworkManager-wifi wpa_supplicant wireless-regdb linux-firmware \
    atheros-firmware brcmfmac-firmware iwlwifi-mvm-firmware iwlwifi-dvm-firmware mt7xxx-firmware realtek-firmware \
    skopeo bootc btrfs-progs dosfstools e2fsprogs efibootmgr pciutils openssl curl \
    dracut-live xorriso isomd5sum grub2-efi-x64-cdboot squashfs-tools
# Uçan parçalar varsa (ad değişmiş olabilir) derleme burada anlaşılsın
for p in cage skopeo bootc mkfs.btrfs mkfs.fat lspci nmcli openssl efibootmgr; do command -v "$p"; done
PYTHONPATH=/usr/share/arristo-kur python3 -c 'import arristo_kur'

cat > /etc/systemd/system/arristo-kur.service <<'S'
[Unit]
Description=Arristo kurulum ekranı
After=systemd-user-sessions.service NetworkManager.service systemd-udev-settle.service
Wants=NetworkManager.service
Conflicts=getty@tty1.service
After=getty@tty1.service

[Service]
# wlroots'un kendi çizimi: her ekran kartında aynı çalışsın diye ekran kartı hızlandırması kullanılmaz
Environment=WLR_RENDERER=pixman GSK_RENDERER=cairo XKB_DEFAULT_LAYOUT=tr LANG=tr_TR.UTF-8 XDG_RUNTIME_DIR=/run/kur HOME=/run/kur LIBSEAT_BACKEND=builtin GTK_A11Y=none
RuntimeDirectory=kur
RuntimeDirectoryMode=0700
ExecStart=/usr/bin/dbus-run-session /usr/bin/cage -s -- /usr/bin/arristo-kur
StandardInput=tty
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
StandardOutput=journal+console
StandardError=journal+console
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
S
systemctl enable arristo-kur.service NetworkManager.service
systemctl mask getty@tty1.service systemd-firstboot.service bootc-fetch-apply-updates.timer bootloader-update.service || true
systemctl set-default multi-user.target
echo "LANG=tr_TR.UTF-8" > /etc/locale.conf
echo "KEYMAP=trq" > /etc/vconsole.conf

# Kurulan sistemde bootc katmanları burada açar: canlı sistemin varsayılan yeri çok küçük
rm -rf /var/tmp && mkdir -p /var/tmp
cat > /etc/systemd/system/var-tmp.mount <<'S'
[Mount]
What=tmpfs
Where=/var/tmp
Type=tmpfs
Options=size=60%%
[Install]
WantedBy=local-fs.target
S
systemctl enable var-tmp.mount

kernel="$(ls /usr/lib/modules | head -1)"
DRACUT_NO_XATTR=1 dracut --force --zstd --reproducible --no-hostonly --add "dmsquash-live dmsquash-live-autooverlay" \
    "/usr/lib/modules/${kernel}/initramfs.img" "${kernel}"
mkdir -p /boot/efi /usr/lib/bootc-image-builder
cp -av /usr/lib/efi/*/*/EFI /boot/efi/
cp /tmp/kur/iso.yaml /usr/lib/bootc-image-builder/iso.yaml
grep -q '^VERSION_ID=' /etc/os-release
dnf clean all
rm -rf /usr/share/doc /usr/share/man
