"""Ekran testinin gezdiği yerler."""
import time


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
    m.ac("arristo-kulaklik-olcum", "44-olcum", 8)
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


def kisa(m):
    """Dal adında "kisa" geçiyorsa yalnız son değişen yerlere bakılır (35 yerine 5 dakika)."""
    m.cek("01-ilk-acilis", 45)
    m.ssh("pkill -f [b]azzite-steam; pkill -f [k]dialog; pkill -f [a]rristo-karsilama; pkill -x steam; pkill zenity; systemctl --user cat io.github.kolunmi.Bazaar.service; "
          "grep Exec /usr/share/applications/io.github.kolunmi.Bazaar.desktop; tail -5 /usr/share/ublue-os/bazaar/main.yaml; "
          "grep -l content.yaml /usr/bin/bazaar* /usr/libexec/bazaar*", cikti="magaza.txt")
    m.ssh("gtk-launch io.github.kolunmi.Bazaar || kioclient exec /usr/share/applications/io.github.kolunmi.Bazaar.desktop")
    m.cek("18-magaza-0", 6)
    m.cek("18-magaza-1", 25)
    m.git(800, 500)
    m.tikla(800, 520, "right")
    for i in range(2, 6):
        for _ in range(4):
            m.qmp("input-send-event", events=[{"type": "btn", "data": {"down": True, "button": "wheel-down"}}])
            m.qmp("input-send-event", events=[{"type": "btn", "data": {"down": False, "button": "wheel-down"}}])
            time.sleep(.1)
        m.cek(f"18-magaza-{i}", 2)
    m.ssh("flatpak kill io.github.kolunmi.Bazaar; pkill -f [b]azaar")
    tarayici_ve_ag(m)
    firefox_dili(m)


def firefox_dili(m):
    m.ssh("systemctl --user show-environment | grep -i lang; cat /etc/locale.conf; locale -a | grep -i tr; cat ~/.config/plasma-localerc; "
          "head -60 /usr/lib64/firefox/browser/defaults/preferences/*.js /usr/lib64/firefox/defaults/pref*/*.js; "
          "ls /usr/lib64/firefox /usr/lib64/firefox/distribution; cat /usr/lib64/firefox/distribution/*.ini; cat /usr/bin/firefox | grep -in 'lang\\|locale'", cikti="ff-dil.txt")
    kapat = "pkill -f [l]ib64/firefox; sleep 2"
    m.ssh(kapat)

    def ac(ad, once="", ortam=""):
        m.ssh(once + f" systemd-run --user --collect --unit=ff-{ad} {ortam} firefox")
        m.cek(f"46-ff-{ad}", 14)
        m.ssh(kapat)
        m.ssh("grep -h 'locale\\|langpack' ~/.config/mozilla/firefox/*/prefs.js ~/.mozilla/firefox/*/prefs.js; "
              "python3 -c \"import json,glob; [print(a['id'],a['active'],a['location'],a.get('userDisabled')) for f in glob.glob('/home/deneme/.config/mozilla/firefox/*/extensions.json') "
              "for a in json.load(open(f))['addons'] if a['type']=='locale' and 'tr@' in a['id'] or a['type']=='locale' and a['active']]\"", cikti=f"ff-{ad}.txt")
    temiz = "rm -rf ~/.config/mozilla ~/.mozilla ~/.cache/mozilla;"
    ac("ikinci")
    ac("temiz", temiz)
    ac("lang", temiz, "--setenv=LANG=tr_TR.UTF-8 --setenv=LC_ALL=tr_TR.UTF-8 --setenv=LANGUAGE=tr")
    ac("politika", temiz + """ sudo sed -i 's/"RequestedLocales": ""/"RequestedLocales": ["tr"]/' /etc/firefox/policies/policies.json;""")
    ac("politika-ikinci")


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
    for i in range(1, 4):
        m.tikla(1155, 777)
        m.cek(f"10-karsilama-{i}", 3)
    m.ssh("pkill -f [a]rristo-karsilama")
    m.tikla(740, 865, "right")
    m.cek("08-dock-sagtik", 1.5)
    m.tus("esc")
    for ad, komut in (("11-dosyalar", "arristo-dosyalar"), ("12-guncelleme", "arristo-guncelleme"),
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
