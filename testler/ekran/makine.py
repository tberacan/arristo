#!/usr/bin/env python3
"""Arristo'yu QEMU'da açar, fare ve klavyeyle gezer, ekran görüntüsü alır. Sonuçlar cikti/ klasörüne."""
import json
import os
import socket
import subprocess
import sys
import time

CIKTI, EN, BOY = "cikti", 1600, 900
os.makedirs(CIKTI, exist_ok=True)


class Makine:
    def __init__(self, disk, iso=None, ekler=()):
        kvm = ["-enable-kvm", "-cpu", "host"] if os.access("/dev/kvm", os.W_OK) else ["-cpu", "max"]
        self.basla = time.time()
        self.surec = subprocess.Popen(
            ["qemu-system-x86_64", "-machine", "q35", *kvm, "-smp", "4", "-m", "8G", "-display", "none",
             "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
             "-drive", "if=pflash,format=raw,file=vars.fd",
             "-drive", f"file={disk},format=raw,if=virtio,cache=unsafe",
             "-device", f"virtio-vga,xres={EN},yres={BOY}", "-device", "qemu-xhci", "-device", "usb-tablet",
             "-device", "usb-kbd", "-device", "ich9-intel-hda", "-audiodev", "wav,id=ses,path=ses.wav", "-device", "hda-output,audiodev=ses",
             "-nic", "user,model=virtio,hostfwd=tcp:127.0.0.1:2222-:22",
             *(["-cdrom", iso] if iso else []),
             # Disk ekleme denemesi: diskler seyrek dosya, yer kaplamaz
             *(x for i, d in enumerate(ekler) for x in ("-drive", f"file={d},format=raw,if=none,id=ek{i},cache=unsafe",
                                                        "-device", f"virtio-blk-pci,drive=ek{i},serial=DENEME{i}")),
             "-serial", f"file:{CIKTI}/seri.log", "-qmp", "unix:qmp.sock,server,nowait"])
        for _ in range(50):
            try:
                self.s = socket.socket(socket.AF_UNIX)
                self.s.connect("qmp.sock")
                break
            except OSError:
                time.sleep(.2)
        self.f = self.s.makefile("rw")
        self.f.readline()
        self.qmp("qmp_capabilities")

    def qmp(self, ad, **arg):
        self.f.write(json.dumps({"execute": ad, "arguments": arg}) + "\n")
        self.f.flush()
        while True:
            c = json.loads(self.f.readline())
            if "return" in c or "error" in c:
                return c

    def cek(self, ad, bekle=0):
        time.sleep(bekle)
        c = self.qmp("screendump", filename=os.path.abspath(f"{CIKTI}/{ad}.png"), format="png")
        print(f"[{time.time() - self.basla:6.1f} sn] {ad}", c.get("error", ""), flush=True)

    def git(self, x, y):
        self.qmp("input-send-event", events=[
            {"type": "abs", "data": {"axis": "x", "value": int(x * 32767 / EN)}},
            {"type": "abs", "data": {"axis": "y", "value": int(y * 32767 / BOY)}}])

    def sur(self, x0, y0, x1, y1, adim=20):
        for i in range(adim + 1):
            self.git(x0 + (x1 - x0) * i / adim, y0 + (y1 - y0) * i / adim)
            time.sleep(.02)

    def tikla(self, x, y, dugme="left"):
        self.git(x, y)
        time.sleep(.3)
        for basili in (True, False):
            self.qmp("input-send-event", events=[{"type": "btn", "data": {"down": basili, "button": dugme}}])
            time.sleep(.08)

    def surukle(self, x0, y0, x1, y1, ad=None):
        """Sol tuş basılı sürükler. ad verilirse bırakmadan hemen önce görüntü alır."""
        self.git(x0, y0)
        time.sleep(.3)
        self.qmp("input-send-event", events=[{"type": "btn", "data": {"down": True, "button": "left"}}])
        time.sleep(.2)
        self.sur(x0, y0, x1, y1, 40)
        time.sleep(.8)
        if ad:
            self.cek(ad)
        self.qmp("input-send-event", events=[{"type": "btn", "data": {"down": False, "button": "left"}}])

    def tus(self, *tuslar):
        self.qmp("send-key", keys=[{"type": "qcode", "data": t} for t in tuslar])
        time.sleep(.12)

    def ssh(self, komut, sure=90, cikti=None):
        """Komutu oturumun ortamında çalıştırır."""
        on = ("export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus; "
              "while IFS= read -r s; do case $s in WAYLAND_DISPLAY=*|DISPLAY=*|XAUTHORITY=*|LANG=*|XDG_*=*) export \"$s\";; esac; "
              "done < <(systemctl --user show-environment); ")
        try:
            r = subprocess.run(["sshpass", "-p", "deneme", "ssh", "-p", "2222", "-o", "StrictHostKeyChecking=no",
                                "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=5",
                                "deneme@127.0.0.1", on + komut], capture_output=True, text=True, timeout=sure)
            metin, kod = r.stdout + r.stderr, r.returncode
        except subprocess.TimeoutExpired as h:
            metin, kod = f"SÜRE DOLDU {h.stdout!r}", 124
        if cikti:
            with open(f"{CIKTI}/{cikti}", "w") as f:
                f.write(metin)
        return kod, metin

    def masaustu_bekle(self, ad):
        for i in range(60):
            self.cek(f"{ad}-{i:02d}", 2)
            if i > 5 and self.ssh("busctl --user status org.kde.plasmashell >/dev/null", 12)[0] == 0:
                return True
        return False

    def ac(self, komut, ad, bekle=8):
        """Pencereyi açar, görüntüsünü alır, kapatır."""
        self.ssh(f"systemd-run --user --collect --unit=t-{ad} {komut}", cikti=f"{ad}.txt")
        self.cek(ad, bekle)
        self.ssh(f"journalctl --user -u t-{ad} --no-pager -o cat | tail -40", cikti=f"{ad}.txt")
        self.ssh(f"systemctl --user stop t-{ad}")
        time.sleep(1.5)


def kapi(m, hazir):
    """Yayın kapısı: bunlardan biri bile tutmazsa sürüm kullanıcılara gitmez. Kalanların adını döndürür."""
    nvidia = "nvidia-cdi-refresh|nvidia-powerd|nvidia-persistenced"  # sanal makinede NVIDIA kartı yok
    kontroller = {
        "Masaüstü çalışıyor": "busctl --user status org.kde.plasmashell >/dev/null",
        "Pencere yöneticisi çalışıyor": "busctl --user status org.kde.KWin >/dev/null",
        "Dock yerinde": "grep -q org.arristo.dock ~/.config/plasma-org.kde.plasma.desktop-appletsrc",
        "Masaüstü ya da pencere yöneticisi çökmedi": "! coredumpctl list --no-pager 2>/dev/null | grep -E 'plasmashell|kwin_wayland'",
        "Sistem hizmetleri ayakta": f"! systemctl --failed --plain --no-legend --no-pager | grep -vE '{nvidia}' | grep .",
        "Ağ ve DNS": "for i in 1 2 3 4 5; do resolvectl query flathub.org >/dev/null && exit 0; sleep 4; done; exit 1",
        "Ses": "pactl info >/dev/null",
        "Güncelleme altyapısı": "sudo bootc status --json | grep -q booted",
        "Adı Arristo": "grep -q Arristo /etc/os-release",
        "Steam, Firefox ve Mağaza kurulu": "command -v steam firefox bazaar >/dev/null && firefox --version >/dev/null",
        "Sağ tıkta Yenile": "grep -rqs 'refresh.*newMenu' /usr/share/plasma/plasmoids/org.kde.desktopcontainment",
        "Diske yazma sınırı": "[ $(sysctl -n vm.dirty_bytes) = 268435456 ]",
        "Ctrl+Alt+Del ekranı": "test -x /usr/libexec/arristo-guvenlik-ekrani && grep -q 'Ctrl.Alt.Del' /usr/share/kglobalaccel/org.arristo.Guvenlik.desktop",
    }
    kalan = [] if hazir else ["Masaüstü süresinde açıldı"]
    for ad, komut in kontroller.items():
        kod, metin = m.ssh(komut, 60)
        print("GEÇTİ " if kod == 0 else "KALDI ", ad, "" if kod == 0 else metin.strip()[-600:], flush=True)
        if kod:
            kalan.append(ad)
    m.qmp("screendump", filename=os.path.abspath("kapi.ppm"))
    with open("kapi.ppm", "rb") as f:
        renk = len(set(f.read()[64:]))
    print("Ekrandaki ton sayısı:", renk, flush=True)
    if renk < 40:
        kalan.append("Ekran boş değil")
    return kalan


def ses_ozeti():
    """Hoparlöre giden sesin yarım saniyelik düzeyleri: açılış ve kapanış sesi gerçekten çıktı mı?"""
    try:
        import array
        with open("ses.wav", "rb") as f, open(f"{CIKTI}/ses.txt", "w") as c:
            f.seek(44)
            i = 0
            while v := f.read(88200):
                v = array.array("h", v[:len(v) // 2 * 2])
                tepe = max(map(abs, v), default=0)
                if tepe > 60:
                    c.write(f"{i / 2:.1f} sn {tepe}\n")
                i += 1
            c.write(f"toplam {i / 2:.1f} sn\n")
    except OSError as h:
        print("ses okunamadı:", h)


def main():
    dal = os.environ.get("GITHUB_REF_NAME", "")
    ekler = [f"ek{i}.raw" for i in range(3)] if "yeni" in dal or "katalog" in dal else []
    for e in ekler:
        with open(e, "wb") as f:
            f.truncate(64 * 1000 ** 3)
    m = Makine(sys.argv[1], ekler=ekler)
    kalan = []
    try:
        hazir = m.masaustu_bekle("00-acilis")
        print("Masaüstü hazır:", hazir, f"{time.time() - m.basla:.0f} sn", flush=True)
        if os.environ.get("ARRISTO_KAPI") or "kapi" in dal:
            kalan = ["Deneme yarıda kesildi"]
            time.sleep(20)
            sonuc = kapi(m, hazir)
            m.cek("kapi")
            if "bozuk" in dal and not sonuc:  # kapının kendisi deneniyor: masaüstünü bilerek kapat
                m.ssh("systemctl --user stop plasma-plasmashell; sleep 3")
                yakalanan = kapi(m, hazir)
                sonuc = [] if "Masaüstü çalışıyor" in yakalanan else ["Kapı bozuk masaüstünü yakalamadı"]
            kalan = sonuc
            return kalan
        import adimlar
        (adimlar.guncelle if "guncelleme" in dal else adimlar.gizli if "gizli" in dal else adimlar.otomatik if "otomatik" in dal else adimlar.konsol if "konsol" in dal else adimlar.katalog if "katalog" in dal else adimlar.yeni if "yeni" in dal else adimlar.kisa if "kisa" in dal else adimlar.gez)(m)
    finally:
        for komut, ad in (("journalctl --user --no-pager -b", "oturum.log"), ("sudo journalctl --no-pager -b", "sistem.log"),
                          ("systemd-analyze; systemd-analyze blame | head -40; systemd-analyze critical-chain --no-pager", "acilis-suresi.txt"),
                          ("systemctl --failed --no-pager; systemctl --user --failed --no-pager; coredumpctl list --no-pager", "basarisiz.txt"),
                          ("cat ~/.config/plasma-org.kde.plasma.desktop-appletsrc; grep -r . ~/.config/arristo | head -60", "ayarlar.txt")):
            m.ssh(komut, 60, ad)
        m.qmp("system_powerdown")
        for i in range(8):
            try:
                m.cek(f"99-kapanis-{i}", 1.2)
            except (OSError, ValueError):
                break  # kapandı
        m.surec.kill()
        ses_ozeti()
    return kalan


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if sorun := main():
        print("::error::Bu sürüm yayınlanmaz. Kalan kontroller: " + ", ".join(sorun))
        sys.exit(1)
