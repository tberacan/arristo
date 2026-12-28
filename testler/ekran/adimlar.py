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
    m.ssh("flatpak kill io.github.kolunmi.Bazaar")
    for mod in ("eco", "sneak", "oyun", "standart"):
        m.ssh(f"arristo-mod {mod}", cikti=f"mod-{mod}.txt")
        m.cek(f"20-mod-{mod}", 5)
    giris_ekrani(m)
