#!/usr/bin/env python3
"""Kurulum USB'sini sanal makinede klavyeyle baştan sona gezer, kurar, sonra kurulan sistemi diskten açar.

Yanına sahte bir Windows diski takılır: kurulumdan sonra tek baytı bile değişmemiş olmalı.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from makine import Makine  # noqa: E402


def ozet(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        while p := f.read(1 << 24):
            h.update(p)
    return h.hexdigest()


def yaz(m, metin):
    for h in metin:
        m.tus(h)


def main():
    os.makedirs("cikti", exist_ok=True)
    shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "vars.fd")
    subprocess.run(["truncate", "-s", "70G", "disk.raw"], check=True)
    subprocess.run(["truncate", "-s", "64G", "windows.raw"], check=True)
    subprocess.run(["sfdisk", "-q", "windows.raw"], input="label: gpt\nsize=100M,type=U\nsize=16M,type=E3C9E316-0B5C-4DB8-817D-F92DF00215AE\n"
                   "size=1G,type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7\n", text=True, check=True)
    once = ozet("windows.raw")
    m = Makine("disk.raw", iso=sys.argv[1], ekler=["windows.raw"])
    basla = time.time()
    for i in range(8):
        m.cek(f"10-acilis-{i}", 8)
    m.cek("10-acilis-son", 15)
    # Ekran kapkaraysa ya da çekirdek yazısı varsa 40 dakika beklemenin anlamı yok
    renk = subprocess.run(["python3", "-c", "from PIL import Image; i=Image.open('cikti/10-acilis-son.png').convert('RGB'); print(max(c[0] for c in i.getcolors(1<<24) if c[1] == (13, 18, 24)) if any(c[1] == (13, 18, 24) for c in i.getcolors(1<<24)) else 0)"],
                          capture_output=True, text=True).stdout.strip()
    print("Kurulum ekranının zemini:", renk, flush=True)
    if int(renk or 0) < 500000:
        m.surec.kill()
        shutil.copy("cikti/seri.log", "cikti/seri-kurulum.log")
        sys.exit("Kurulum ekranı açılamadı, neden seri kayıtta")
    m.tus("ret")                       # Başla
    m.cek("11-disk", 12)
    m.tikla(800, 478)                  # boş olan 70 GB'lık disk
    m.cek("12-disk-secili", 2)
    m.tikla(1090, 842)
    m.cek("13-kisi", 2)
    yaz(m, "bera")
    m.tus("ret")
    yaz(m, "deneme")
    m.tus("ret")
    yaz(m, "deneme")
    m.cek("14-kisi-dolu", 1)
    m.tus("ret")
    m.cek("15-ozet", 2)
    m.tikla(1090, 842)
    m.cek("16-basladi", 90)
    with open("cikti/seri.log", errors="replace") as f:
        if "ARRISTO-KUR-BASLADI" not in f.read():
            m.surec.kill()
            shutil.copy("cikti/seri.log", "cikti/seri-kurulum.log")
            sys.exit("Kurulum başlamadı, ekranlara bak")
    i = 0
    while time.time() - basla < 2400:
        m.cek(f"16-kurulum-{i:02d}", 30)
        i += 1
        with open("cikti/seri.log", errors="replace") as f:
            s = f.read()
        if any(x in s for x in ("ARRISTO-KUR-BITTI", "ARRISTO-KUR-HATA")):
            break
    m.cek("17-son", 2)
    print("Süre:", int(time.time() - basla), "sn", flush=True)
    m.surec.kill()
    shutil.copy("cikti/seri.log", "cikti/seri-kurulum.log")
    temiz = ozet("windows.raw") == once
    print("Windows diski aynı:", temiz, flush=True)
    with open("cikti/windows.txt", "w") as f:
        f.write(f"Windows diski değişmedi: {temiz}\n")
    if "ARRISTO-KUR-BITTI" not in s:
        sys.exit(1)
    m = Makine("disk.raw", ekler=["windows.raw"])
    for i in range(12):
        m.cek(f"20-acilis-{i:02d}", 10)
    m.tus("spc")
    time.sleep(2)
    yaz(m, "deneme")
    m.cek("21-giris", 1)
    m.tus("ret")
    m.cek("22-masaustu", 30)
    m.cek("23-masaustu", 40)
    m.surec.kill()
    sys.exit(0 if temiz else 1)


main()
