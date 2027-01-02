#!/bin/bash
set -euxo pipefail
mkdir -p "$(realpath -m /root)"
dnf install -y --setopt=install_weak_deps=0 \
    cage seatd dbus-daemon gtk4 libadwaita python3-gobject python3-cairo /usr/lib64/girepository-1.0/cairo-1.0.typelib adwaita-icon-theme google-noto-sans-vf-fonts glibc-langpack-tr \
    mesa-dri-drivers NetworkManager-wifi wpa_supplicant wireless-regdb linux-firmware \
    atheros-firmware brcmfmac-firmware iwlwifi-mvm-firmware iwlwifi-dvm-firmware mt7xxx-firmware realtek-firmware \
    skopeo bootc btrfs-progs dosfstools e2fsprogs efibootmgr pciutils openssl curl \
    dracut-live xorriso isomd5sum grub2-efi-x64-cdboot squashfs-tools
# Uçan parçalar varsa (ad değişmiş olabilir) derleme burada anlaşılsın
for p in cage seatd dbus-run-session skopeo bootc mkfs.btrfs mkfs.fat lspci nmcli openssl efibootmgr; do command -v "$p"; done
PYTHONPATH=/usr/share/arristo-kur python3 -c 'import arristo_kur'

# Pencere burada, görünmeyen bir ekranda açılabiliyor mu? USB'de değil, derlerken anlaşılsın
mkdir -p /tmp/rt && chmod 700 /tmp/rt
kod=0
XDG_RUNTIME_DIR=/tmp/rt WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman GSK_RENDERER=cairo GTK_A11Y=none HOME=/tmp/rt \
    timeout 12 dbus-run-session cage -- /usr/bin/arristo-kur > /tmp/rt/kayit 2>&1 || kod=$?
cat /tmp/rt/kayit
# 124: süre dolana kadar açık kaldı, yani pencere düşmedi
if [[ $kod != 124 ]] || grep -q Traceback /tmp/rt/kayit; then echo "HATA: kurulum ekranı açılmıyor (kod $kod)"; exit 1; fi
rm -rf /tmp/rt

# Ekranı ve klavyeyi bu küçük hizmet verir. logind gerçek bir oturum istiyor, kurulum ekranının oturumu yok
cat > /etc/systemd/system/arristo-seat.service <<'S'
[Unit]
Description=Arristo kurulum ekranının ekran ve klavye izni
[Service]
ExecStart=/usr/bin/seatd -u root -l info
Restart=always
S
cat > /etc/systemd/system/arristo-kur.service <<'S'
[Unit]
Description=Arristo kurulum ekranı
Requires=arristo-seat.service
After=arristo-seat.service
After=systemd-user-sessions.service NetworkManager.service systemd-udev-settle.service
Wants=NetworkManager.service
Conflicts=getty@tty1.service
After=getty@tty1.service

[Service]
# wlroots'un kendi çizimi: her ekran kartında aynı çalışsın diye ekran kartı hızlandırması kullanılmaz
Environment=WLR_RENDERER=pixman GSK_RENDERER=cairo XKB_DEFAULT_LAYOUT=tr LANG=tr_TR.UTF-8 GTK_A11Y=none LIBSEAT_BACKEND=seatd XDG_RUNTIME_DIR=/run/kur HOME=/run/kur
RuntimeDirectory=kur
RuntimeDirectoryMode=0700
ExecStart=/usr/bin/dbus-run-session /usr/bin/cage -D -s -- /usr/bin/arristo-kur
# Ekran açılamazsa nedeni kayda ve seri bağlantıya düşsün
ExecStopPost=/usr/bin/arristo-kur-ariza
StandardInput=tty
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
StandardOutput=journal
StandardError=journal
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
S
cat > /etc/systemd/system/arristo-kur-deneme.service <<'S'
[Unit]
Description=Arristo kurulum denemesi
ConditionVirtualization=vm
After=arristo-kur.service
[Service]
Type=exec
ExecStart=/usr/bin/arristo-kur-deneme
[Install]
WantedBy=multi-user.target
S
systemctl enable arristo-kur.service arristo-kur-deneme.service NetworkManager.service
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
