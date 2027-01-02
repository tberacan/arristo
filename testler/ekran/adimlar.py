"""Ekran testinin gezdiği yerler."""
import os
import time

BOY = 900


def gecis(m):
    """Eski dock'tan güncelleyen kullanıcı: eskisini kur, işaretleri sil, bilgisayarı yeniden başlat."""
    m.ssh("arristo-dock eski; echo kod=$?; rm -f ~/.config/arristo/dock-*; sed -i /^dock$/d ~/.config/arristo/gorunum-parcalar; "
          "cat ~/.config/arristo/gorunum-parcalar", cikti="gecis-1.txt")
    m.cek("03-gecis-once", 5)
    m.ssh("sync; sudo systemctl reboot")
    time.sleep(15)
    print("Yeniden açıldı:", m.masaustu_bekle("03-yeniden"), flush=True)
    m.cek("03-gecis-hemen", 3)
    m.cek("03-gecis-sonra", 40)
    m.ssh(OLCUM, 60, "olcum-ikinci.txt")
    m.ssh("cat ~/.config/arristo/gorunum-parcalar; ls ~/.config/arristo; grep plugin=org.arristo.dock ~/.config/plasma-org.kde.plasma.desktop-appletsrc",
          cikti="gecis-2.txt")


OLCUM = ("cat /proc/cmdline; sudo journalctl --list-boots --no-pager; systemd-analyze; "
         "systemd-analyze critical-chain plasmalogin.service --no-pager; systemctl show -P ConditionResult bazzite-iwd-migration; "
         "sudo journalctl -b -u bazzite-hardware-setup --no-pager | tail -30; systemctl --failed --no-pager; systemd-inhibit --list --no-pager; "
         "journalctl --user -b --no-pager | grep -i 'arristo-.*ses\\|acilis:\\|kapanis:'; echo ONCEKI; "
         "sudo ls -la /boot/grub2 /boot/grub2/arristo /boot/loader/entries/; sudo grep -h ^title /boot/loader/entries/*.conf; sudo journalctl -b -u arristo-onyukleyici --no-pager; "
         "sudo journalctl -b -1 --no-pager | grep -i 'arristo-.*ses\\|acilis:\\|kapanis:'; wpctl status | head -40")


def giris_ekrani(m):
    """Kurulumda İngilizce seçip sonra Türkçeye geçen kullanıcının giriş ekranı."""
    m.ssh("kwriteconfig6 --file plasma-localerc --group Translations --key LANGUAGE tr; echo LANG=en_US.UTF-8 | sudo tee /etc/locale.conf; "
          "sudo rm -f /etc/plasmalogin.conf /etc/sddm.conf /etc/*.conf.d/90-deneme.conf; sync; sudo systemctl reboot")
    time.sleep(20)
    for i in range(20):
        time.sleep(4)
        if m.ssh("systemctl is-active display-manager", 12)[0] == 0:
            break
    m.cek("30-giris", 12)
    m.tus("spc")
    m.cek("30-giris-sifre", 3)
    m.ssh("cat /etc/locale.conf; sudo journalctl -b --no-pager -o short-precise -u arristo-dil -u plasmalogin | head -20; systemctl show-environment",
          cikti="giris.txt")


def kisayollar(m):
    """Windows kısayolları: her birine basılır, ne açıldığına görüntüden bakılır."""
    m.ssh("for i in 'Window Maximize' 'Window Minimize' Overview 'Show Desktop' 'Walk Through Windows' 'Window Quick Tile Top'; do "
          "echo \"$i\"; busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel shortcut as 4 kwin \"$i\" '' ''; done; "
          "cat ~/.config/arristo/gorunum-parcalar; cat ~/.config/kglobalshortcutsrc; "
          "journalctl --user -b --no-pager | grep -i 'arristo-gorunum\\|onbellek'", cikti="kisayollar.txt")
    kapat = "pkill -x systemsettings; pkill -x krunner; pkill -f [p]lasma-systemmonitor; pkill -f [a]rristo-dosyalar; pkill -x spectacle; pkill -x plasma-emojier; true"
    for ad, tuslar in (("e", ("meta_l", "e")), ("i", ("meta_l", "i")), ("r", ("meta_l", "r")),
                       ("ctrl-shift-esc", ("ctrl", "shift", "esc")), ("v", ("meta_l", "v")),
                       ("nokta", ("meta_l", "slash")), ("shift-s", ("meta_l", "shift", "s"))):
        m.tus(*tuslar)
        m.cek(f"40-win-{ad}", 6)
        m.tus("esc")
        m.ssh(kapat)
        time.sleep(1)
    m.ssh("systemd-run --user --collect --unit=t-kis kwrite")
    m.cek("41-pencere", 6)
    for ad, tuslar in (("yukari", ("meta_l", "up")), ("sol", ("meta_l", "left")), ("asagi", ("meta_l", "down")),
                       ("d", ("meta_l", "d")), ("d2", ("meta_l", "d")), ("tab", ("meta_l", "tab"))):
        m.tus(*tuslar)
        m.cek(f"41-win-{ad}", 2.5)
    m.tus("esc")
    m.ssh("systemctl --user stop t-kis")


def yenile(m):
    m.tus("meta_l", "d")
    time.sleep(2)
    m.tikla(300, 450, "right")
    m.cek("42-masaustu-sagtik", 2)
    m.tus("esc")
    m.ssh("systemd-run --user --collect --unit=t-yen dolphin /var/home/deneme/Belgeler")
    m.cek("42-dolphin", 7)
    m.tikla(1000, 620, "right")
    m.cek("42-dolphin-sagtik", 2)
    m.tus("esc")
    m.ssh("bash -x /usr/libexec/arristo-yenile; busctl --user list | grep -i dolphin", cikti="yenile.txt")
    m.ssh("systemctl --user stop t-yen")


def tarayici_ve_ag(m):
    m.ssh("rpm -q firefox firefox-langpacks; ls /usr/lib64/firefox/langpacks | grep -i tr; xdg-mime query default x-scheme-handler/http; "
          "resolvectl status; kreadconfig6 --file powerdevilrc --group AC --group Display --key TurnOffDisplayWhenIdle; kreadconfig6 --file powerdevilrc --group AC --group SuspendAndShutdown --key AutoSuspendAction; resolvectl query flathub.org; systemctl --failed", 60, "firefox-dns.txt")
    m.ac("firefox", "43-firefox", 20)
    m.ssh("pactl -f json list sources", cikti="mikrofonlar.txt")


def onyukleyici(m):
    """Menü görünmemeli. Yarım kalan açılıştan sonra ve F4'e basınca görünmeli."""
    durum = "sudo grub2-editenv /boot/grub2/grubenv list; findmnt -no FSTYPE -T /boot/grub2; systemctl status arristo-acilis-tamam --no-pager; systemd-analyze"

    def yeniden(ad, once="true", f4=False):
        m.ssh(f"{once}; sync; sudo systemctl reboot", cikti=f"{ad}-once.txt")
        for i in range(44):
            if f4 and 4 < i < 30:
                m.tus("f4")
            if f4 and i == 40:
                m.tus("ret")
            m.cek(f"{ad}-{i:02d}", .7)
        m.masaustu_bekle(ad + "-son")
        m.ssh(durum, cikti=f"{ad}.txt")

    m.ssh(durum, cikti="50-once.txt")
    yeniden("51-gizli")
    yeniden("52-yarim", "sudo systemctl stop arristo-acilis-tamam; sudo mount -o remount,rw /boot; sudo grub2-editenv /boot/grub2/grubenv set arristo_tamam=0; sudo grub2-editenv /boot/grub2/grubenv list")
    yeniden("53-f4", "sleep 12", f4=True)


def guncelle(m):
    """Gerçek güncelleme: eski yayındaki kullanıcı yeni yayına geçer, yenilikler ona ulaşıyor mu?"""
    bak = ("grep -n sharedActions: /usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui/FolderViewLayer.qml; "
           "stat -c '%y %n' /usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui/FolderViewLayer.qml; "
           "ls /usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui | head -40; "
           "find ~/.cache -name '*.qmlc' -printf '%h\\n' | sort | uniq -c; "
           "grep -l FolderViewLayer -r ~/.cache --include=*.qmlc | head; cat ~/.cache/arristo-surum; "
           "systemctl --user cat plasma-plasmashell.service; systemctl --user status plasma-plasmashell --no-pager | head -20; "
           "tr '\\0' '\\n' < /proc/$(pgrep -x plasmashell)/environ | grep -i 'qml\\|cache'; cat ~/.config/arristo/gorunum-parcalar; "
           "journalctl --user -b --no-pager | grep -i 'onbellek\\|arristo-gorunum\\|contextual'")

    def menuler(ad):
        m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity")
        m.ssh(bak, cikti=f"{ad}.txt")
        m.tikla(300, 450, "right")
        m.cek(f"{ad}-sagtik", 2)
        m.tus("esc")
    m.cek("60-eski", 45)
    menuler("60-eski")
    # Deneme kullanıcısı imajın kendi /etc'sinde: dokunulmamış dosya güncellemede silinir, o yüzden yeniden yazılır
    print(m.ssh("sudo useradd -M yedek; for f in /etc/sudoers.d/deneme /etc/ssh/sshd_config.d/01-deneme.conf /etc/plasmalogin.conf /etc/sddm.conf "
                "/etc/plasmalogin.conf.d/90-deneme.conf /etc/sddm.conf.d/90-deneme.conf; do echo '# kalsin' | sudo tee -a $f >/dev/null; done; "
                "sudo systemctl disable sshd; sudo ln -sf ../sshd.service /etc/systemd/system/multi-user.target.wants/sshd.service; "
                "sudo cp /usr/lib/systemd/system/sshd.service /etc/systemd/system/sshd.service; sudo systemctl daemon-reload; "
                "sudo bootc switch ghcr.io/tberacan/arristo-nvidia:latest 2>&1 | tail -3; sudo bootc status", 1200, "61-gecis.txt")[1][-1500:], flush=True)
    # Yazma adımı normalde kapanışta olur. Burada elle yaptırılır ki hatası görülebilsin
    print(m.ssh("df -h / /boot; systemctl status ostree-finalize-staged --no-pager; sudo systemctl stop ostree-finalize-staged; "
                "sudo journalctl -b --no-pager -o cat -u ostree-finalize-staged -u ostree-finalize-staged-hold -u arristo-onyukleyici; "
                "sudo ostree admin status; ls -la /boot/loader/entries/; sudo cat /boot/loader/entries/*; "
                "sudo ausearch -m avc -ts recent | tail -20", 200, "61-yazma.txt")[1][-3500:], flush=True)
    m.ssh("sync; sudo systemctl reboot")
    time.sleep(25)
    print("Güncel sürüm açıldı:", m.masaustu_bekle("62-acilis"), flush=True)
    m.cek("62-yeni", 45)
    menuler("62-yeni")
    m.ssh("sudo journalctl -b -1 --no-pager | tail -400", 60, "onceki-acilis.txt")
    m.ssh("rm -rf ~/.cache/plasmashell ~/.cache/qmlcache; systemctl --user restart plasma-plasmashell")
    time.sleep(20)
    menuler("63-onbelleksiz")


def ses_gecisi(m):
    """Sahte kulaklık (ses kartı gibi görünen boş cihazlar) ile Ses Geçişi baştan sona."""
    durum = ("busctl --user call org.arristo.SesGecisi /org/arristo/SesGecisi org.arristo.SesGecisi Durum; "
             "pactl get-default-sink; pactl get-default-source; ")
    kulaklik = "device.vendor.id=0x17ef device.product.id=0xa093 device.bus=usb"
    m.ssh("systemctl --user status arristo-ses-gecisi --no-pager; systemctl --user is-enabled arristo-ses-gecisi; "
          "pactl info; pactl list short sinks; pactl list short sources", cikti="70-once.txt")
    m.ssh("pactl load-module module-null-sink sink_name=alsa_output.usb-Legion-00.stereo "
          f"sink_properties='{kulaklik} device.description=Legion'; "
          "pactl load-module module-null-sink sink_name=mikkay; "
          "systemd-run --user --collect --unit=t-sahte pw-loopback --capture-props='{ target.object=mikkay stream.capture.sink=true }' "
          f"--playback-props='{{ media.class=Audio/Source node.name=alsa_input.usb-Legion-00.mono {kulaklik} node.description=Legion }}'; sleep 2; "
          "python3 -c 'import wave,random,struct; w=wave.open(\"/tmp/ses.wav\",\"wb\"); w.setparams((1,2,48000,0,\"NONE\",\"\")); "
          "w.writeframes(b\"\".join(struct.pack(\"<h\",random.randint(-900,900)) for _ in range(48000*120)))'; "
          "pactl -f json list sources", 60, "70-cihazlar.txt")
    m.ssh("systemd-run --user --collect --unit=t-ayar /usr/libexec/arristo-ses-ayarlari")
    m.cek("70-ayar-kapali", 6)
    m.ssh("python3 -c 'import sys; sys.path.insert(0,\"/usr/share/arristo/python\"); import arristo_sesayar as a; a.ac(True)'; sleep 3; "
          "busctl --user call org.arristo.SesGecisi /org/arristo/SesGecisi org.arristo.SesGecisi Ayarla ss kulaklik '\"usb:17ef:a093\"'; " + durum,
          cikti="71-acik.txt")
    m.cek("71-ayar-acik", 4)
    m.ssh("systemd-run --user --collect --unit=t-mik paplay -d mikkay /tmp/ses.wav")
    m.cek("72-kulakliga-gecti", 1)
    m.cek("72-kulakliga-gecti-2", 3)
    m.ssh(durum, cikti="72-gecti.txt")
    m.ssh("(timeout 25 dbus-monitor --session \"interface='org.freedesktop.Notifications'\" > /tmp/bildirim.txt 2>&1 &) ; systemctl --user stop t-mik")
    m.cek("73-soru", 8)
    m.tus("ctrl", "shift", "f10")
    m.cek("74-cevap", 3)
    m.ssh(durum + "systemctl --user status arristo-ses-gecisi --no-pager; journalctl --user -b -u arristo-ses-gecisi -u t-ayar --no-pager", cikti="74-cevap.txt")
    m.ssh("grep -c member=Notify /tmp/bildirim.txt; cat /tmp/bildirim.txt", cikti="74-bildirim.txt")
    m.ssh("systemctl --user stop t-ayar; systemd-run --user --collect --unit=t-ay systemsettings")
    m.cek("75-ayarlar", 8)
    m.ssh("systemctl --user stop t-ay; systemd-run --user --collect --unit=t-ay2 systemsettings arristo-ses-gecisi")
    m.cek("75-ayarlar-ses", 8)
    m.ssh("journalctl --user -b -u t-ay -u t-ay2 --no-pager; systemctl --user stop t-ay2", cikti="75-ayarlar.txt")


def windows_araclari(m):
    """Bottles ve Boxes kuruluyor ve açılıyor mu? .exe dosyaları yine bizim kurucuda mı açılıyor?"""
    m.ssh("flatpak remotes; sudo flatpak install --system -y --noninteractive flathub com.usebottles.bottles org.gnome.Boxes 2>&1 | tail -5; flatpak list --app; "
          "ls -l /dev/kvm; for t in vnd.microsoft.portable-executable x-ms-dos-executable x-msdownload x-msi; do xdg-mime query default application/$t; done; "
          "flatpak run --command=sh org.gnome.Boxes -c 'command -v swtpm qemu-system-x86_64; find /app -iname \"*OVMF*\" -o -iname \"*edk2*code*\" | head; ls /app/share/osinfo /app/share/locale | grep -i \"^tr\"'",
          900, "80-windows.txt")
    for ad, kimlik in (("bottles", "com.usebottles.bottles"), ("boxes", "org.gnome.Boxes")):
        m.ssh(f"systemd-run --user --collect --unit=t-{ad} flatpak run {kimlik}")
        m.cek(f"80-{ad}", 25)
        m.ssh(f"flatpak kill {kimlik}")


def oyun_modu(m):
    """Steam'in oyunu başlattığı gibi adlandırılmış sahte oyun: mod, öncelik, güncelleme engeli, gösterge."""
    durum = ("arristo-mod durum; cat ~/.config/arristo/mod; ls -l $XDG_RUNTIME_DIR/arristo-oyunda; "
             "systemctl --user show app-steam@deneme.service -p CPUWeight -p IOWeight; powerprofilesctl get; "
             "kreadconfig6 --file plasmanotifyrc --group DoNotDisturb --key Until; "
             "sudo systemctl start uupd.service; systemctl show uupd.service -p ConditionResult -p Result -p ActiveState -p ExecCondition; "
             "head -3 ~/.config/arristo/gosterge.conf; busctl --user call org.kde.Solid.PowerManagement.PolicyAgent "
             "/org/kde/Solid/PowerManagement/PolicyAgent org.kde.Solid.PowerManagement.PolicyAgent ListInhibitions; ")
    m.ssh("systemctl --user status arristo-oyun --no-pager; sed -n 1,10p /usr/bin/bazzite-steam; cat /usr/lib/systemd/system/uupd.service.d/*; "
          "systemctl cat uupd.service | head -40; cp /usr/bin/bash /tmp/reaper; cp /usr/bin/sleep /tmp/wineserver; /usr/libexec/arristo-gosterge hazirla; "
          "busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel action ai 1 $((0x10000047))", cikti="81-once.txt")
    m.ssh("systemd-run --user --collect --unit=app-steam@deneme.service -E MANGOHUD=1 "
          "-E MANGOHUD_CONFIGFILE=$HOME/.config/arristo/gosterge.conf /tmp/reaper -c 'vkcube --c 100000; /tmp/wineserver 120; :' x SteamLaunch AppId=620")
    m.cek("81-oyun", 12)
    m.ssh(durum, 90, "81-oyunda.txt")
    m.tus("meta_l", "g")
    m.cek("82-gosterge", 2)
    m.cek("82-gosterge-2", 3)
    m.tus("meta_l", "g")
    m.cek("82-gosterge-kapali", 3)
    # Oyunun kendisi kapanır, Steam'in yardımcıları yaşamaya devam eder: yine de hemen dönmeli
    m.ssh("pkill -x vkcube; for i in 1 2 3 4 5 6 7 8; do date +%T; cat ~/.config/arristo/mod; sleep 1; done; pgrep -a reaper; pgrep -a wineserver", cikti="83-donus.txt")
    m.cek("83-oyun-bitti", 1)
    m.ssh("systemctl --user stop app-steam@deneme.service")
    m.ssh(durum + "journalctl --user -b -u arristo-oyun -u app-steam@deneme --no-pager | tail -40", 90, "83-bitti.txt")


def ayarlar(m):
    for b in ("internet", "ekran", "ses", "gorunum", "oyun", "klavye", "programlar", "cihazlar", "guncelleme"):
        m.ssh(f"systemd-run --user --collect --unit=t-a arristo-ayarlar {b}")
        m.cek(f"84-ayarlar-{b}", 4)
        m.ssh("systemctl --user stop t-a")
    m.tus("meta_l", "i")
    m.cek("84-win-i", 5)
    m.ssh("pkill -f [a]rristo-ayarlar; for s in quad9 google adguard otomatik yok cloudflare; do systemd-run --user --pipe --wait -q pkexec /usr/libexec/arristo-dns-yardimci $s; echo $s kod=$?; "
          "cat /etc/systemd/resolved.conf.d/50-arristo-dns.conf; resolvectl dns; resolvectl query flathub.org | head -3; done", 180, "84-dns.txt")
    m.ssh("python3 - <<'P'\nimport importlib.machinery as i,importlib.util as u\ny=i.SourceFileLoader('a','/usr/bin/arristo-ayarlar')\nm=u.module_from_spec(u.spec_from_loader('a',y))\ny.exec_module(m)\n"
          "print(m.ekran_suresi_oku()); print(m.ekran_suresi_yaz(None), m.ekran_suresi_oku()); print(m.ekran_suresi_yaz(1200), m.ekran_suresi_oku())\nP\n"
          "cat ~/.config/powerdevilrc", cikti="84-ekran.txt")


def dosyalar(m):
    m.ssh("systemd-run --user --collect --unit=t-d0 dolphin tags:/")
    m.cek("85-hic-renk-yok", 7)
    m.ssh("pkill -x dolphin; mkdir -p ~/Belgeler/Renkli/{Kirmizi,Mavi,Duz}; cd ~/Belgeler/Renkli; touch mor.txt sari.txt duz.txt; "
          "arristo-etiket renk kirmizi Kirmizi; arristo-etiket renk mavi Mavi; arristo-etiket renk mor $PWD/mor.txt; "
          "arristo-etiket renk sari $PWD/sari.txt; cp ~/.local/share/user-places.xbel /tmp/p; balooctl6 status", cikti="85-etiket.txt")
    m.tus("meta_l", "e")
    m.cek("85-win-e", 7)
    m.ssh("pkill -x dolphin; systemd-run --user --collect --unit=t-d dolphin $HOME/Belgeler/Renkli")
    m.cek("85-dosyalar", 7)
    m.tus("ctrl", "a")
    m.tus("alt", "ret")
    m.cek("85-ozellikler", 4)
    m.ssh("pkill -x dolphin; sudo firewall-cmd --list-all; sudo ss -tulpnH; systemctl is-enabled sshd firewalld; getenforce; sudo grep -rh PermitRoot /etc/ssh/sshd_config.d; cat /etc/xdg/breezerc", cikti="91-guvenlik.txt")
    m.ssh("systemd-run --user --collect --unit=t-d4 dolphin --split $HOME/Belgeler /usr/share")
    m.cek("85-iki-bolme", 6)
    m.ssh("pkill -x dolphin; systemd-run --user --collect --unit=t-d2 dolphin 'tags:/Mor'")
    m.cek("85-renk-mor", 7)
    m.ssh("pkill -x dolphin; systemd-run --user --collect --unit=t-d3 dolphin 'tags:/'")
    m.cek("85-renk-bos", 7)
    m.ssh("pkill -x dolphin; cat /tmp/p; echo; echo =====; cat ~/.local/share/user-places.xbel; cat ~/.config/arristo/gorunum-parcalar; "
          "cat ~/.local/share/dolphin/view_properties/global/.directory; journalctl --user -b --no-pager | grep -i 'dolphin\\|kxmlgui' | tail -20", cikti="85-yerler.txt")
    m.ssh("cd /tmp; for a in SteamSetup.exe EpicInstaller-17.exe; do printf 'MZ%0200d' 0 > $a; done; systemd-run --user --collect --unit=t-k arristo-kurucu /tmp/SteamSetup.exe")
    m.cek("86-steam-exe", 6)
    m.ssh("systemctl --user stop t-k; systemd-run --user --collect --unit=t-k2 arristo-kurucu /tmp/EpicInstaller-17.exe")
    m.cek("86-epic-exe", 6)
    m.ssh("systemctl --user stop t-k2")


def masaustu_araclari(m):
    """Ctrl+Alt+Del, dock'un yanı, ekran alıntısı, imleç, donma önlemleri, sürüm numarası."""
    m.ssh("cat /usr/share/arristo/surum; sudo bootc status --json | grep -o '\"version\":\"[^\"]*\"'; sysctl vm.dirty_bytes vm.dirty_background_bytes; "
          "grep . /sys/block/*/queue/scheduler; cd /sys/fs/cgroup/user.slice; grep . memory.low user-*.slice/memory.low user-*.slice/user@*/memory.low "
          "user-*.slice/user@*/cgroup.controllers user-*.slice/user@*/session.slice/{memory.low,cpu.weight,io.weight,io.bfq.weight}; "
          "systemctl show -p MemoryLow -p DropInPaths -p EffectiveMemoryHigh user.slice user-1000.slice user@1000.service; systemctl --user show -p MemoryLow -p DropInPaths session.slice; mount | grep cgroup; free -m; cat /etc/xdg/kwinrc /etc/xdg/ksmserverrc", cikti="87-sistem.txt")
    kga = "busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel "
    m.ssh(kga + "shortcut as 4 ksmserver 'Log Out' '' ''; " + kga + "shortcut as 4 org.arristo.Guvenlik.desktop _launch '' ''; "
          "cat ~/.config/arristo/gorunum-parcalar; cat ~/.config/kglobalshortcutsrc | grep -i 'guvenlik\\|Log Out\\|spectacle'", cikti="88-kisayol.txt")
    m.tus("ctrl", "alt", "delete")
    m.cek("88-guvenlik", 4)
    m.tus("ret")
    m.cek("88-gorev-yoneticisi", 8)
    m.ssh("pkill -f [p]lasma-systemmonitor")
    m.tus("ctrl", "alt", "delete")
    time.sleep(3)
    m.tus("esc")
    m.cek("88-esc", 2)
    m.ssh("systemd-run --user --collect --unit=t-p dolphin", cikti="89-pencere.txt")
    time.sleep(6)
    m.tus("meta_l", "up")
    m.cek("89-tam-pencere", 3)
    for i, ad in enumerate(("89-yana-tik", "89-yana-tik-geri")):
        m.tikla(200, BOY - 20)
        m.cek(ad, 2)
    m.tikla(200, BOY - 20, "right")
    m.cek("89-sag-tik", 2)
    m.tus("esc")
    m.ssh("pkill -x dolphin")
    time.sleep(2)
    m.tikla(200, BOY - 20)
    m.cek("89-penceresiz", 2)
    # İmleç: salla, hemen bak, yarım saniye sonra bir daha bak
    m.ssh("busctl --user get-property org.kde.KWin /Effects org.kde.kwin.Effects loadedEffects; busctl --user call org.kde.KWin /Effects org.kde.kwin.Effects "
          "isEffectSupported s arristo_imlec; ls -l /usr/lib64/qt6/plugins/kwin/effects/plugins; journalctl --user -b --no-pager | grep -i 'imlec\\|DockYani' | tail", cikti="89-imlec.txt")
    for i in range(9):
        m.sur(600, 400, 900, 420, 6)
        m.sur(900, 420, 600, 400, 6)
        if i % 3 == 2:
            m.cek(f"89-imlec-buyuk-{i // 3}")
    m.cek("89-imlec-kucuk", .7)
    m.tus("print")
    m.tus("print")
    m.cek("90-alinti", 5)
    m.tus("esc")
    m.cek("90-alinti-kapali", 3)
    m.ssh("journalctl -b -t arristo-ekran-alintisi --no-pager; pgrep -a spectacle; coredumpctl list --no-pager", cikti="90-alinti.txt")


def ust_cubuk(m):
    """Çöpe tıklama, mikrofon ışığı, Ses Geçişi simgesini gizleme, program dökümü."""
    m.ssh("kioclient stat trash:/; echo kod=$?; xdg-mime query default inode/directory; gio info trash:/// | head", 40, "92-cop.txt")
    # Dock ortada: çöp en sağdaki simge
    m.tikla(932, BOY - 20)
    m.cek("92-cop-tik", 7)
    m.ssh("pgrep -a dolphin; pkill -x dolphin", cikti="92-cop-acilan.txt")
    m.ssh("grep -n -B12 hiddenItems ~/.config/plasma-org.kde.plasma.desktop-appletsrc; cat ~/.config/arristo/gorunum-parcalar", cikti="93-tepsi.txt")
    m.cek("93-mikrofon-once", 1)
    m.ssh("pactl load-module module-null-sink sink_name=mikkay; systemd-run --user --collect --unit=t-mikk pw-loopback --capture-props='{ target.object=mikkay stream.capture.sink=true }' "
          "--playback-props='{ media.class=Audio/Source node.name=deneme_mik node.description=Mikrofon }'; sleep 3; "
          "systemd-run --user --collect --unit=t-rec parecord -d deneme_mik --client-name=Deneme /tmp/kayit.wav; sleep 1; pactl list short source-outputs; pactl list short sources", cikti="93-kayit.txt")
    m.cek("93-mikrofon-isik", 3)
    m.git(1235, 12)
    m.cek("93-mikrofon-ipucu", 3)
    m.ssh("systemctl --user stop t-rec")
    m.cek("93-mikrofon-sonra", 3)
    sec = "python3 -c 'import sys; sys.path.insert(0,\"/usr/share/arristo/python\"); import arristo_sesayar as a; a.ac(True)'; sleep 3; "
    ayarla = "busctl --user call org.arristo.SesGecisi /org/arristo/SesGecisi org.arristo.SesGecisi Ayarla ss simge "
    kayitli = "busctl --user get-property org.kde.StatusNotifierWatcher /StatusNotifierWatcher org.kde.StatusNotifierWatcher RegisteredStatusNotifierItems; "
    m.ssh(sec + kayitli, cikti="94-simge-acik.txt")
    m.cek("94-simge-acik", 2)
    m.ssh(ayarla + "false; sleep 1; " + kayitli, cikti="94-simge-gizli.txt")
    m.cek("94-simge-gizli", 2)
    m.ssh(ayarla + "true; sleep 1; " + kayitli + "systemctl --user restart plasma-plasmashell; sleep 12; " + kayitli, cikti="94-simge-yine.txt")
    m.cek("94-simge-yine", 3)
    # Büyük mikrofon simgesi yeni oturumda kalkar, yerinde yalnız ışık kalmalı
    m.ssh("systemd-run --user --collect --unit=t-rec2 parecord -d deneme_mik --client-name=Deneme /tmp/kayit2.wav")
    m.cek("94-mikrofon-oturum", 4)
    m.ssh("systemctl --user stop t-rec2")
    m.ssh("journalctl --user -b --no-pager -u arristo-ses-gecisi -u plasma-plasmashell | grep -i 'arristo\\|mikrofon\\|qml' | tail -30", cikti="94-gunluk.txt")
    m.ssh("for f in /usr/share/applications/*.desktop; do p=$(rpm -qf --qf '%{NAME}\\n' $f 2>/dev/null | head -1); "
          "echo \"$(basename $f)|$(grep -m1 ^Name= $f)|$(grep -m1 ^Name.tr. $f)|$(grep -m1 ^NoDisplay= $f)|$p\"; done | sort; echo =====; "
          "for p in $(rpm -qf --qf '%{NAME}\\n' /usr/share/applications/*.desktop 2>/dev/null | grep -v ' ' | sort -u); do "
          "s=$(rpm -q --qf '%{SIZE}' $p | head -c 12); rpm -e --test $p >/tmp/e 2>&1 && echo \"$p|$s|silinebilir\" || echo \"$p|$s|$(grep -c needed /tmp/e) bağlı\"; done", 180, "95-programlar.txt")
    m.ssh("sudo coredumpctl info COREDUMP_COMM=kioworker --no-pager 2>&1 | grep -v Module | head -120", 60, "95-cokme.txt")


def katalog(m):
    """2 Ocak öğle: görselli katalog, "senin bilgisayarında", Fortnite hazırlığı."""
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity")
    ac = "systemd-run --user --collect --unit=t-y "
    kapat = "systemctl --user stop t-y; "
    m.ssh("ujust --show enroll-secure-boot-key; ls -la /etc/pki/akmods/certs /usr/share/ublue-os/*.der; mokutil --sb-state; sudo ujust check-anticheat; echo kod=$?; "
          "python3 -c \"import sys; sys.path.insert(0,'/usr/share/arristo/python'); import arristo_guc as g, arristo_eac as e; print(g.bu_bilgisayar(), e.anahtar_tanitildi())\"", 90, "110-eac.txt")
    m.ssh("python3 -c \"import sys; sys.path.insert(0,'/usr/share/arristo/python'); import arristo_guc as g, arristo_oyunum as o\n"
          "pc=g.Bilgisayar('rtx3060','RTX 3060','nvidia',bellek=16)\n"
          "for n in ('292030','264710','1145360','1091500','1086940','1245620','2622380','271590','730','1174180'):\n"
          "    a,b=o.gereksinimler(n); print(n, g.gereksinim(a), g.gereksinim(b), g.degerlendir(pc,g.gereksinim(a),g.gereksinim(b)), o.ayni_kart(o.Oyun('',n),'rtx3060','nvidia'))\"", 90, "110-guc.txt")
    m.ssh(ac + "arristo-oyunum")
    m.cek("110-ana", 5)
    m.ssh(kapat + ac + "arristo-oyunum 'witcher 3'")
    m.cek("110-witcher", 10)
    # Sol üstteki Katalog düğmesi
    m.tikla(464, 54)
    m.cek("110-katalog-2", 2)
    m.cek("110-katalog-10", 8)
    m.sur(800, 500, 800, 500, 1)
    for _ in range(2):
        m.tus("pgdn")
    m.cek("110-katalog-asagi", 5)
    m.tikla(1104, 600)
    m.cek("110-ayrinti-1", 7)
    m.git(800, 600)
    for _ in range(3):
        m.tus("pgdn")
    m.cek("110-ayrinti-2", 3)
    m.ssh("ls ~/.cache/arristo/oyun/kapak | wc -l; du -sh ~/.cache/arristo/oyun; journalctl --user -b -u t-y --no-pager | tail -20", cikti="110-kapak.txt")
    m.ssh(kapat + ac + "arristo-oyunum fortnite")
    m.cek("111-fortnite-cevap", 9)
    m.ssh(kapat + ac + "arristo-fortnite")
    m.cek("111-fortnite", 5)
    m.tikla(626, 255)
    time.sleep(6)
    for h in "deneme":
        m.tus(h)
    m.tus("ret")
    m.cek("111-fortnite-denetim", 15)
    m.ssh(kapat)
    # --- Windows'tan taşın: sahte Windows diski (vda)
    m.ssh("echo ',,' | sudo sfdisk --label gpt /dev/vda; sudo udevadm settle; sudo mkfs.ntfs -Q -L Windows /dev/vda1; sudo mkdir -p /tmp/n; sudo mount -t ntfs3 /dev/vda1 /tmp/n; cd /tmp/n; "
          "sudo mkdir -p Windows/System32 Users/Public/Desktop 'Users/Ayşe Öz/Desktop' 'Users/Ayşe Öz/Documents/My Games/Witcher' 'Users/Ayşe Öz/Pictures/Tatil 2024' 'Users/Ayşe Öz/Saved Games/Oyun' "
          "'Program Files (x86)/Steam/steamapps'; echo ödev | sudo tee 'Users/Ayşe Öz/Desktop/ödev.txt'; sudo dd if=/dev/urandom of='Users/Ayşe Öz/Pictures/Tatil 2024/deniz.jpg' bs=1M count=300; "
          "echo k | sudo tee 'Users/Ayşe Öz/Documents/My Games/Witcher/kayıt.sav' 'Users/Ayşe Öz/Saved Games/Oyun/1.sav'; "
          "printf '\"AppState\" { \"appid\" \"292030\" \"name\" \"The Witcher 3\" \"SizeOnDisk\" \"50000000000\" }' | sudo tee 'Program Files (x86)/Steam/steamapps/appmanifest_292030.acf'; "
          "cd /; sudo umount /tmp/n; sudo md5sum /dev/vda1 > /tmp/once.md5; lsblk -o NAME,SIZE,FSTYPE,LABEL", 600, "112-hazirlik.txt")
    m.ssh(ac + "arristo-tasin")
    m.cek("112-tasin-1", 5)
    m.tus("ret")
    time.sleep(6)
    for h in "deneme":
        m.tus(h)
    m.tus("ret")
    m.cek("112-tasin-2", 10)
    m.ssh("findmnt -t ntfs3", cikti="112-bagli.txt")
    m.tus("ret")
    m.cek("112-tasin-3", 1)
    m.cek("112-tasin-4", 15)
    m.tus("alt", "f4")
    time.sleep(4)
    m.ssh("journalctl --user -b -u t-y --no-pager | tail -20; findmnt -t ntfs3; ls -la /run/arristo-tasin; cd $(xdg-user-dir DESKTOP) && ls -la; cd $(xdg-user-dir PICTURES) && find . -name '*.jpg' -ls; "
          "cd $(xdg-user-dir DOCUMENTS) && find . -ls; sudo md5sum /dev/vda1; cat /tmp/once.md5", 600, "112-sonuc.txt")
    konsol(m)


def konsol(m):
    """Konsol modu, sanal oyun koluyla. Steam'in tam ekranı burada denenemez: hesap ve ekran kartı ister."""
    ac = "systemd-run --user --collect --unit=t-y "
    kapat = "systemctl --user stop t-y; "
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity; sleep 2; env | grep -i 'IM_MOD\\|ibus'")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kol.py")) as f:
        m.ssh("cat > /tmp/kol.py <<'KOLSONU'\n" + f.read() + "\nKOLSONU\npython3 -c 'import evdev' && echo evdev var; "
              "sudo systemd-run --collect --unit=t-kol python3 /tmp/kol.py; sleep 2; grep -A4 'X-Box' /proc/bus/input/devices; journalctl -b -u t-kol --no-pager | tail -5; "
              "ls /usr/lib64/qt6/plugins/kwin/plugins | grep -i game; rpm -q plasma-keyboard kwin", 60, "113-kol.txt")
    m.tikla(1405, 15)
    m.cek("113-menu", 3)
    m.tus("esc")
    m.ssh("arristo-konsol ac --steamsiz; echo kod=$?; arristo-konsol durum; busctl --user get-property org.kde.KWin /VirtualKeyboard org.kde.kwin.VirtualKeyboard mode available; "
          "busctl --user get-property org.kde.KWin /Plugins org.kde.KWin.Plugins LoadedPlugins; cat ~/.local/state/arristo/konsol.json", 60, "113-ac.txt")
    m.ssh(ac + "arristo-oyunum")
    m.cek("113-klavye-1", 6)
    m.ssh("grep -h im-module ~/.config/gtk-*/settings.ini /etc/gtk-*/settings.ini; ls /usr/lib64/gtk-4.0/4.0.0/immodules; rpm -q gtk4; "
          "env GTK_IM_MODULE= timeout 3 env GTK_DEBUG=modules gtk4-query-settings 2>&1 | grep -i im-mod", cikti="113-gtk.txt")
    bas = lambda *k: m.ssh("printf '%s\\n' " + " ".join(f"'{x}'" for x in k) + " > /run/kol")  # noqa: E731
    m.tikla(800, 380)
    m.cek("113-klavye-2-tik", 2)
    bas("ABS_HAT0Y 1", "ABS_HAT0X 1", "ABS_HAT0X 1", "BTN_SOUTH", "ABS_HAT0X 1", "BTN_SOUTH")
    m.cek("113-klavye-3-harf", 2)
    for ad, komut in (("oyunum", "arristo-oyunum"), ("firefox", "firefox about:blank")):
        m.ssh(kapat + ac + komut)
        m.cek(f"113-{ad}-1", 14)
        bas("ABS_HAT0Y 1", "ABS_HAT0X 1", "ABS_HAT0X 1", "BTN_SOUTH", "ABS_HAT0X 1", "BTN_SOUTH")
        m.cek(f"113-{ad}-2", 2)
    m.ssh("pkill firefox", cikti="113-env.txt")
    bas("ABS_X -32000 0.5", "ABS_Y -32000 0.3", "ABS_RZ 255")
    m.cek("113-fare", 2)
    m.ssh(kapat)
    bas("BTN_START")
    m.cek("113-start", 4)
    bas("BTN_EAST")
    m.cek("113-start-b", 2)
    m.tikla(1395, 15)
    m.cek("113-menu-acik", 3)
    m.tus("esc")
    m.ssh("arristo-konsol kapat; echo kod=$?; busctl --user get-property org.kde.KWin /VirtualKeyboard org.kde.kwin.VirtualKeyboard mode; "
          "busctl --user get-property org.kde.KWin /Plugins org.kde.KWin.Plugins LoadedPlugins; cat ~/.config/plasmakeyboardrc; grep -A4 Wayland ~/.config/kwinrc; "
          "journalctl --user -b --no-pager | grep -i 'konsol\\|plasma-keyboard\\|gamecontroller' | tail -20", 60, "113-kapat.txt")
    m.ssh(ac + "arristo-oyunum")
    m.cek("113-klavyesiz", 6)
    m.ssh(kapat + "sudo systemctl stop t-kol")


def yeni(m):
    """2 Ocak gündüz fazı: disk ekleme, oyun sorgusu, donanım, dock, çöpe sürükleme, Windows, duvar, Mağaza."""
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity")
    ac = "systemd-run --user --collect --unit=t-y "
    kapat = "systemctl --user stop t-y; "
    # --- Güvenlik duvarı
    m.ssh("sudo firewall-cmd --get-default-zone; sudo firewall-cmd --get-active-zones; sudo firewall-cmd --list-all; sudo firewall-cmd --check-config; "
          "systemctl status firewalld --no-pager | tail -5; ping -c1 -W3 1.1.1.1; curl -sI https://flathub.org | head -1", 60, "100-duvar.txt")
    # --- Oyunum çalışır mı
    m.ssh("for o in 'witcher 3' 'valorant' 'elden ring' 'hades' 'subnautica' 'counter-strike 2' 'cyberpunk 2077' 'fortnite' 'call of duty' 'gta v' 'baldur'; do echo \"== $o\"; arristo-oyunum --yaz \"$o\"; done", 180, "102-oyun.txt")
    m.ssh("curl -s 'https://store.steampowered.com/saleaction/ajaxgetdeckappcompatibilityreport?nAppID=292030' | head -c 1500; echo; "
          "curl -s 'https://store.steampowered.com/api/storesearch/?term=witcher&l=turkish&cc=TR' | head -c 900", cikti="102-steam.txt")
    m.ssh(ac + "arristo-oyunum witcher")
    m.cek("102-oyun-witcher", 9)
    m.ssh(kapat + ac + "arristo-oyunum valorant")
    m.cek("102-oyun-valorant", 9)
    m.ssh(kapat)
    # --- Donanım
    m.ssh("arristo-donanim --yaz; lspci -Dvmmnnk | head -40; vulkaninfo --summary | tail -25", 60, "103-donanim.txt")
    m.ssh(ac + "arristo-donanim")
    m.cek("103-donanim", 9)
    m.ssh(kapat)
    # --- Disk: vda boş, vdb dosyalı NTFS, vdc Windows, vdd sistem (ek diskler önce sıralanıyor)
    m.ssh("for x in vdb vdc; do echo ',,' | sudo sfdisk --label gpt /dev/$x; sudo udevadm settle; sudo mkfs.ntfs -Q -L Yedek /dev/${x}1; done; "
          "sudo mkdir -p /tmp/n; sudo mount -t ntfs3 /dev/vdb1 /tmp/n && sudo mkdir -p /tmp/n/aislopping /tmp/n/Filmler '/tmp/n/$RECYCLE.BIN' && sudo touch '/tmp/n/ödev.docx' && sudo umount /tmp/n; "
          "sudo mount -t ntfs3 /dev/vdc1 /tmp/n && sudo mkdir -p /tmp/n/Windows/System32 && sudo umount /tmp/n; lsblk -o NAME,SIZE,FSTYPE,LABEL,SERIAL,PARTTYPENAME", 120, "104-disk-hazirlik.txt")
    m.ssh("for x in vda vdb vdc vdd; do systemd-run --user --pipe --wait -q pkexec /usr/libexec/arristo-disk-yardimci incele $x; echo $x kod=$?; done", cikti="104-disk-incele.txt")
    m.ssh(ac + "arristo-disk")
    m.cek("104-disk-liste", 5)
    m.tikla(800, 346)
    m.cek("104-disk-dosyali", 6)
    for h in "sil":
        m.tus("tab" if h == "-" else h)
    m.cek("104-disk-dosyali-yazi", 1)
    m.ssh(kapat + ac + "arristo-disk")
    time.sleep(4)
    m.tikla(800, 408)
    m.cek("104-disk-windows", 6)
    m.ssh(kapat)
    Y = "sudo PKEXEC_UID=$(id -u) /usr/libexec/arristo-disk-yardimci hazirla "
    m.ssh("K() { python3 -c \"import sys; sys.path.insert(0,'/usr/share/arristo/python'); import arristo_disk as d; print(next(x.kimlik for x in d.oku() if x.ad==sys.argv[1]))\" $1; }; "
          + "".join(f"echo '-- {ne}'; {Y}{arg}; echo kod=$?; " for ne, arg in (
              ("sistem diski (3)", "vdd $(K vdd)"), ("yanlış kimlik (3)", "vda 5:x"), ("windows (4)", "vdc $(K vdc)"), ("yol kaçırma (3)", "../vda x"),
              ("boş disk (0)", "vda $(K vda)"), ("aynı disk yeniden (3)", "vda $(K vda)"), ("dosyalı disk (0)", "vdb $(K vdb)")))
          + "cat /etc/fstab; ls -laZ /etc/fstab /var/mnt /var/mnt/oyunlar; touch /var/mnt/oyunlar/deneme && echo yazilabiliyor; df -h /var/mnt/oyunlar*; "
          "lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS; sudo ls /etc/fstab.arristo; arristo-donanim --yaz | grep Disk", 400, "104-disk-sonuc.txt")
    m.ssh(ac + "arristo-disk")
    m.cek("104-disk-sonra", 5)
    m.ssh(kapat)
    # --- Dock: sağ tık, gizle, göster
    m.tikla(668, BOY - 20, "right")
    m.cek("105-dock-menu", 2)
    m.tus("esc")
    # --- Başlat menüsünden çöpe ve dock'a sürükleme
    m.ssh("efibootmgr; sudo efibootmgr -q -c -d /dev/vdd -p 2 -L 'Windows Boot Manager' -l '\\EFI\\Microsoft\\Boot\\bootmgfw.efi'; efibootmgr; /usr/libexec/arristo-windows var; echo var=$?; "
          "systemd-run --user --pipe --wait -q pkexec /usr/libexec/arristo-windows ayarla; echo ayarla=$?; efibootmgr | head -4; sudo efibootmgr -q -N; systemctl --user restart plasma-plasmashell; sleep 12", 90, "106-windows.txt")
    m.tus("meta_l")
    m.cek("106-baslat-windows", 4)
    m.surukle(540, 500, 932, BOY - 20, "107-cope-suruklerken")
    m.cek("107-cope-birakinca", 4)
    m.ssh("pgrep -af arristo-kaldir; pkill -f [a]rristo-kaldir", cikti="107-kaldir.txt")
    m.tus("esc")
    m.tus("meta_l")
    time.sleep(3)
    for _ in range(4):
        m.tus("pgdn")
    m.sur(540, 600, 540, 600, 1)
    m.cek("106-baslat-alt", 2)
    m.tus("esc")
    m.ssh("journalctl --user -b --no-pager | grep -i 'arristo\\|qml' | tail -40", cikti="107-gunluk.txt")
    for b in ("oyun", "cihazlar", "guncelleme"):
        m.ssh(ac + f"arristo-ayarlar {b}")
        m.cek(f"108-ayarlar-{b}", 4)
        m.ssh(kapat)
    m.ssh(ac + "arristo-oyunum subnautica")
    m.cek("102-oyun-subnautica", 9)
    m.ssh(kapat)
    # --- Diskler yeniden açılışta kendiliğinden geliyor mu?
    m.ssh("sync; sudo systemctl reboot")
    time.sleep(20)
    m.masaustu_bekle("109-yeniden")
    m.ssh("findmnt -t ext4; ls -la /var/mnt/oyunlar; efibootmgr | head -3; systemctl --failed --no-pager", cikti="109-disk.txt")
    m.cek("109-acilis", 10)


def kisa(m):
    """Dal adında "kisa" geçiyorsa yalnız son değişen yerlere bakılır (35 yerine 5 dakika)."""
    m.cek("01-ilk-acilis", 45)
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -x steam; pkill zenity")
    for i in range(1, 5):
        m.tikla(1155, 750)
        m.cek(f"10-karsilama-{i}", 3)
    m.ssh("pkill -f [a]rristo-karsilama")
    ust_cubuk(m)
    dosyalar(m)
    for b in ("internet", "ekran", "klavye"):
        m.ssh(f"systemd-run --user --collect --unit=t-a arristo-ayarlar {b}")
        m.cek(f"96-ayarlar-{b}", 4)
        m.ssh("systemctl --user stop t-a")
    m.ssh("mkdir -p ~/Simge; cd ~/Simge; touch a.txt b.odt c.pdf d.ods e.odp f.flac g.mp4 h.zip i.py j.iso; python3 -c \"open('k.png','wb').write(b'x')\"; "
          "systemd-run --user --collect --unit=t-s dolphin $HOME/Simge")
    m.cek("96-dosya-simgeleri", 7)
    m.ssh("pkill -x dolphin; systemd-run --user --collect --unit=t-s2 dolphin $HOME")
    m.cek("96-klasorler", 6)
    m.ssh("pkill -x dolphin")
    m.tus("meta_l")
    m.cek("96-baslat", 4)
    m.tus("esc")
    m.ssh("systemd-run --user --collect --unit=t-ss systemsettings")
    m.cek("96-gelismis", 7)
    m.ssh("systemctl --user stop t-ss; rpm -q btrfs-assistant cardwire-gui kdebugsettings khelpcenter; ls /usr/share/applications | grep -i waydroid; command -v waydroid; ls /usr/share/applications | wc -l", cikti="96-paket.txt")


def firefox_dili(m):
    m.ssh("systemctl --user show-environment | grep -i lang; cat /etc/locale.conf; locale -a | grep -i tr; cat ~/.config/plasma-localerc; "
          "head -60 /usr/lib64/firefox/browser/defaults/preferences/*.js /usr/lib64/firefox/defaults/pref*/*.js; "
          "ls /usr/lib64/firefox /usr/lib64/firefox/distribution; cat /usr/lib64/firefox/distribution/*.ini; cat /usr/bin/firefox | grep -in 'lang\\|locale'", cikti="ff-dil.txt")
    kapat = "pkill -f [l]ib64/firefox; sleep 2"
    m.ssh(kapat)

    temiz = "rm -rf ~/.config/mozilla ~/.mozilla ~/.cache/mozilla;"
    for ad, once, ne in (("ilk", temiz, ""), ("ayar", "", "about:preferences"), ("ingilizce", temiz, "about:preferences")):
        dil = "--setenv=LANG=en_US.UTF-8" if ad == "ingilizce" else ""
        m.ssh(once + f" systemd-run --user --collect --unit=ff-{ad} {dil} firefox {ne}")
        m.cek(f"46-ff-{ad}", 14)
        m.ssh(kapat)


def gez(m):
    m.cek("01-ilk-acilis", 6)
    m.cek("02-yerlesince", 40)
    m.ssh(OLCUM, 60, "olcum-ilk.txt")
    gecis(m)
    m.ssh("arristo-dock denetle; echo kod=$?", cikti="dock-denetle.txt")
    # Dock: soldan sağa gez
    for i, x in enumerate((690, 740, 800, 860, 910)):
        m.git(x, 700)
        time.sleep(.4)
        m.sur(x, 700, x, 868, 12)
        m.cek(f"03-dock-{i}", .8)
    m.sur(910, 868, 800, 450)
    m.cek("04-dock-ayrildi", 1.5)
    # Başlatıcı
    m.tus("meta_l")
    m.cek("05-baslatici", 4)
    m.tikla(430, 420, "right")
    m.cek("05-baslatici-sagtik", 1.5)
    m.tus("esc")
    for h in "dosya":
        m.tus(h)
    m.cek("06-baslatici-arama", 3)
    m.tus("esc")
    m.tus("esc")
    m.cek("07-baslatici-kapandi", 2)
    # Karşılama kendiliğinden açık: ilk sayfaları gez, program kurmadan kapat
    for i in range(1, 5):
        m.tikla(1155, 750)
        m.cek(f"10-karsilama-{i}", 3)
    m.ssh("pkill -f [a]rristo-karsilama")
    m.tikla(740, 865, "right")
    m.cek("08-dock-sagtik", 1.5)
    m.tus("esc")
    for ad, komut in (("11-dosyalar", "dolphin"), ("12-guncelleme", "arristo-guncelleme"),
                      ("13-kurucu", "arristo-kurucu"), ("14-araclar", "arristo-araclar")):
        m.ac(komut, ad)
    m.ssh("mkdir -p ~/Belgeler/Renkli/{Kirmizi,Mavi,Duz}; cd ~/Belgeler/Renkli; touch mor.txt sari.txt duz.txt; "
          "arristo-etiket renk kirmizi Kirmizi; arristo-etiket renk mavi Mavi; arristo-etiket renk mor $PWD/mor.txt; "
          "arristo-etiket renk sari $PWD/sari.txt; getfattr -d -R . 2>&1 | head -40", cikti="etiket.txt")
    m.ac("dolphin /var/home/deneme/Belgeler/Renkli", "15-dolphin")
    m.ac("konsole", "16-konsole")
    m.ac("systemsettings kcm_about-distro", "17-hakkinda")
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; sleep 1; pkill -x steam; pkill zenity")
    # Dock'taki mağaza simgesi, kullanıcının yaptığı gibi
    m.tikla(741, 865)
    m.git(800, 400)
    m.cek("18-magaza-0", 12)
    m.cek("18-magaza-1", 30)
    m.sur(800, 600, 800, 600, 1)
    for _ in range(3):
        m.tus("pgdn")
    m.cek("18-magaza-2", 4)
    m.ssh("flatpak kill io.github.kolunmi.Bazaar")
    for mod in ("eco", "sneak", "oyun", "standart"):
        m.ssh(f"arristo-mod {mod}", cikti=f"mod-{mod}.txt")
        m.cek(f"20-mod-{mod}", 5)
    m.ssh("pkill -f [b]azzite-steam; pkill -x steam; pkill zenity")
    kisayollar(m)
    yenile(m)
    tarayici_ve_ag(m)
    onyukleyici(m)
    giris_ekrani(m)


def otomatik(m):
    """Kendiliğinden güncelleme: ayarlar, bildirim, modda inmeme."""
    ac = "systemd-run --user --collect --unit=t-y "
    kapat = "systemctl --user stop t-y; "
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity; "
          "systemctl list-timers --all --no-pager | grep -i 'uupd\\|arristo'; systemctl --user status arristo-guncelleme-haber.path --no-pager | head -4; cat $XDG_RUNTIME_DIR/arristo-mod; "
          "sudo systemctl start arristo-guncelleme-bak.service; echo kod=$?; journalctl -b -u arristo-guncelleme-bak --no-pager | tail -12 | cut -c1-500; ls -laZ /run/arristo", 300, "120-bak.txt")
    m.ssh(ac + "arristo-ayarlar guncelleme")
    m.cek("120-ayarlar", 5)
    m.ssh("for x in kur-kapat indir-kapat; do systemd-run --user --pipe --wait -q pkexec /usr/libexec/arristo-guncelleme-yardimci $x; done; cat /var/lib/arristo/guncelleme-ayar.json", cikti="120-ayar.txt")
    m.ssh(kapat + ac + "arristo-ayarlar guncelleme")
    m.cek("120-ayarlar-kapali", 5)
    m.ssh(kapat)
    m.ssh("echo '{\"durum\": \"var\", \"surum\": \"0.99\"}' | sudo tee /run/arristo/guncelleme.json")
    m.cek("121-bildirim", 4)
    m.ssh("echo '{\"durum\": \"hazir\", \"surum\": \"0.99\"}' | sudo tee /run/arristo/guncelleme.json")
    m.cek("121-bildirim-2", 4)
    m.ssh("arristo-mod sneak; cat $XDG_RUNTIME_DIR/arristo-mod; sudo systemctl start arristo-guncelleme-bak.service; journalctl -b -u arristo-guncelleme-bak --no-pager | tail -3 | cut -c1-300; "
          "sudo systemctl start uupd.service; systemctl status uupd.service --no-pager | head -12; arristo-mod standart; systemctl --failed --no-pager", 120, "121-sneak.txt")
    if os.environ.get("GITHUB_REF_NAME", "").endswith("hizli-nvidia"):
        return
    # Gerçek yayından gerçek indirme: indir açık, kur kapalı
    m.ssh("for x in indir-ac kur-kapat; do systemd-run --user --pipe --wait -q pkexec /usr/libexec/arristo-guncelleme-yardimci $x; done; rm -f ~/.local/state/arristo/guncelleme-haber; "
          "sudo unshare -m bash -c 'mount -o remount,rw /sysroot && bootc switch --mutate-in-place --transport registry ghcr.io/tberacan/arristo-nvidia:latest'; sudo systemctl start arristo-guncelleme-bak.service; "
          "journalctl -b -u arristo-guncelleme-bak --no-pager | tail -8 | cut -c1-600; cat /run/arristo/guncelleme.json; sudo bootc status --verbose | tail -40", 1500, "122-indir.txt")
    m.cek("122-bildirim-indi", 4)
    m.ssh(ac + "arristo-guncelleme")
    m.cek("122-pencere", 25)


def gizli(m):
    """Sneak modunun Tor bağlantısı: bağlanıyor mu, sızıyor mu, Tor çökünce ya da engellenince ne oluyor?"""
    IP = "curl -s -m 25 https://check.torproject.org/api/ip; echo \" kod=$?\"; "
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity; " + IP + "systemctl is-enabled tor arristo-gizli; arristo-mod sneak", 60, "130-once.txt")
    m.cek("130-baglaniyor", 3)
    m.ssh("for i in $(seq 50); do [ -e $XDG_RUNTIME_DIR/arristo-gizli ] && break; sleep 2; done; ls $XDG_RUNTIME_DIR | grep arristo; echo '-- kişi'; " + IP + "echo '-- root'; sudo " + IP
          + "echo '-- ad çözme'; getent hosts example.com; echo '-- udp (gelmemeli)'; timeout 8 python3 -c \"import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(5); "
          "s.sendto(b'\\x1b'+47*b'\\0', ('162.159.200.1', 123)); print('SIZDI', len(s.recv(99)))\"; echo '-- ping (gelmemeli)'; ping -c1 -W3 1.1.1.1; echo '-- ipv6 (gelmemeli)'; curl -6 -s -m 8 https://ipv6.google.com | head -c 50; "
          "echo \"kod=$?\"; echo '-- doğrudan dns (tor yanıtlar)'; timeout 9 resolvectl query torproject.org | head -3; sudo cat /run/arristo-tor/kayit | tail -4; systemctl status arristo-gizli --no-pager | head -14; "
          "journalctl --user -b -u arristo-gizli-baglan --no-pager | tail; sudo ausearch -m avc -ts boot 2>/dev/null | grep -i tor | tail -5", 300, "131-bagli.txt")
    m.cek("131-bagli", 2)
    m.ssh("sudo systemctl stop arristo-gizli.service; echo '-- Tor durdu, duvar duruyor: internet gelmemeli'; " + IP + "sudo nft list tables; sleep 75", 200, "132-cokme.txt")
    m.cek("132-koptu", 2)
    m.ssh("sudo systemctl start arristo-gizli.service; sleep 60; " + IP, 120, "132-geri.txt")
    m.cek("132-geri-geldi", 2)
    m.tikla(1405, 15)
    m.cek("133-menu", 3)
    m.tus("esc")
    m.ssh("arristo-mod standart; for i in $(seq 20); do [ -e $XDG_RUNTIME_DIR/arristo-gizli ] || break; sleep 1; done; echo '-- normale dönüş'; " + IP + "sudo nft list tables; systemctl is-active arristo-gizli arristo-gizli-duvar", 90, "134-normal.txt")
    # Ağ Tor'u engelliyorsa: eski hale dönmeli ve Tor Browser önermeli
    m.ssh("sudo nft add table inet engel; sudo nft 'add chain inet engel c { type filter hook output priority -5; }'; sudo nft add rule inet engel c meta skuid toranon ip daddr != 127.0.0.0/8 drop; "
          "arristo-mod sneak; sleep 88; " + IP + "sudo nft list tables; journalctl --user -b -u arristo-gizli-baglan --no-pager | tail -4", 200, "135-engelli.txt")
    m.cek("135-engelli", 2)
    m.ssh("arristo-mod standart; systemctl --failed --no-pager")
