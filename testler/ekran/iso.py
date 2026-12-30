#!/usr/bin/env python3
"""ISO'yu sanal makinede kendiliğinden kurar, sonra kurulan sistemi diskten açar. Her adımın görüntüsünü alır.

Kurulum ekranında elle yapılan üç seçim (disk, kullanıcı, başlat) deneme kopyasına yazılır, geri kalanı asıl ISO'dur.
"""
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from makine import Makine  # noqa: E402

EK = """
zerombr
clearpart --all --initlabel
autopart --type=btrfs
user --name=deneme --password=deneme --plaintext --groups=wheel
poweroff
%post --erroronfail
echo 'deneme ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/deneme
mkdir -p /etc/ssh/sshd_config.d
printf 'PasswordAuthentication yes\\n' > /etc/ssh/sshd_config.d/01-deneme.conf
systemctl enable sshd.service
%end
"""


def hazirla(iso):
    liste = subprocess.run(["xorriso", "-indev", iso, "-find", "/", "-name", "*.ks"], capture_output=True, text=True).stdout
    yollar = [s.strip().strip("'") for s in liste.splitlines() if ".ks" in s]
    print("kickstart:", yollar, flush=True)
    yol = next((y for y in yollar if y.endswith("/osbuild.ks")), yollar[0])
    for y in yollar:
        subprocess.run(["xorriso", "-osirrox", "on", "-indev", iso, "-extract", y, "cikti/" + os.path.basename(y)], check=True)
    with open("cikti/" + os.path.basename(yol)) as f:
        asil = f.read()
    with open("yeni.ks", "w") as f:
        f.write(asil + EK)
    subprocess.run(["xorriso", "-dev", iso, "-boot_image", "any", "keep", "-update", "yeni.ks", yol], check=True)


def main():
    iso = sys.argv[1]
    os.makedirs("cikti", exist_ok=True)
    hazirla(iso)
    shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "vars.fd")
    subprocess.run(["truncate", "-s", "60G", "disk.raw"], check=True)
    m = Makine("disk.raw", iso=iso)
    basla = time.time()
    m.cek("10-menu", 9)
    m.tus("ret")
    i = 0
    while m.surec.poll() is None and time.time() - basla < 2700:
        time.sleep(30)
        try:
            m.cek(f"11-kurulum-{i:03d}")
        except (OSError, ValueError):
            break
        i += 1
    bitti = m.surec.poll() is not None
    print("Kurulum bitti:", bitti, f"{time.time() - basla:.0f} sn", flush=True)
    if not bitti:
        m.surec.kill()
        sys.exit(1)
    shutil.copy("cikti/seri.log", "cikti/seri-kurulum.log")
    m = Makine("disk.raw")
    try:
        for i in range(25):
            m.cek(f"20-acilis-{i:02d}", 3)
        m.tus("spc")
        time.sleep(2)
        for h in "deneme":
            m.tus(h)
        m.cek("21-giris", 1)
        m.tus("ret")
        print("Masaüstü:", m.masaustu_bekle("22-masaustu"), flush=True)
        m.cek("23-masaustu", 45)
        m.ssh("cat /proc/cmdline; sudo bootc status; sudo journalctl --list-boots --no-pager; lsblk; cat /etc/locale.conf /etc/vconsole.conf; "
              "sudo grep -h ^title /boot/loader/entries/*.conf; sudo efibootmgr; systemctl --failed --no-pager; systemd-analyze", 60, "durum.txt")
        m.ssh("sudo cat /var/log/anaconda/journal.log | tail -c 3000000 | gzip | base64 -w0", 90, "anaconda.b64")
    finally:
        m.surec.kill()


main()
