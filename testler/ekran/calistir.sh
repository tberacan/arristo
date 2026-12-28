#!/bin/bash
# İmajı systemd ile konteyner olarak açar, içinde masaüstünü çalıştırır, sonuçları cikti/ klasörüne koyar.
set -euxo pipefail
IMAJ="$1"
mkdir -p cikti && chmod 777 cikti
# GitHub makinesinde ekran kartı yok: sanal kart yükle, Mesa üstünde yazılımla çizer
sudo apt-get update -qq && sudo apt-get install -y -qq "linux-modules-extra-$(uname -r)" || true
sudo modprobe vgem || true
sudo modprobe vkms || true
sudo chmod 666 /dev/dri/* || true
ls -la /dev/dri || echo "UYARI: sanal ekran kartı yok"
sudo podman run -d --name arristo --systemd=always --privileged --shm-size=1g \
    -v "$PWD/cikti:/cikti" -v "$PWD/testler:/test:ro" "$IMAJ" /sbin/init
sleep 20
sudo podman exec arristo bash -c '
    useradd -m -u 1000 -G wheel deneme 2>/dev/null || true
    systemctl stop arristo-programlar.service --no-block || true
    loginctl enable-linger deneme; sleep 4; id deneme; ls -ld /run/user/1000 /var/home/deneme'
sudo podman exec -u deneme arristo timeout 900 bash /test/ekran/oturum.sh || true
sudo podman exec arristo journalctl --no-pager -b > cikti/sistem.log || true
sudo podman exec arristo systemctl --failed --no-pager > cikti/basarisiz-hizmetler.txt || true
sudo podman exec arristo bash -c 'coredumpctl list --no-pager' > cikti/cokmeler.txt 2>&1 || true
sudo chown -R "$(id -u)" cikti; ls -la cikti
ls cikti/*.png
