#!/bin/bash
# Derlenmiş imajdan disk yapar ve QEMU'da dener.
set -euxo pipefail
IMAJ="$1"
mkdir -p cikti
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules
sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm || true
sudo apt-get update -qq && sudo apt-get install -y -qq qemu-system-x86 ovmf sshpass
sudo podman build -t localhost/arristo:ekran --build-arg IMAJ="${IMAJ}" -f testler/ekran/Containerfile testler/ekran
truncate -s 40G disk.raw
sudo podman run --rm --privileged --pid=host --security-opt label=type:unconfined_t \
    -v /dev:/dev -v /var/lib/containers:/var/lib/containers -v "$PWD:/calisma" localhost/arristo:ekran \
    bootc install to-disk --generic-image --via-loopback --filesystem btrfs --wipe /calisma/disk.raw
sudo chown "$(id -u)" disk.raw
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
df -h /
timeout 1500 python3 testler/ekran/makine.py disk.raw
ls cikti/*.png | wc -l
