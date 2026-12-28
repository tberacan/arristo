"""Ekran testinin gezdiği yerler."""
import time


def gez(m):
    m.cek("01-ilk-acilis", 6)
    m.cek("02-yerlesince", 40)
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
    m.ssh("pkill -f arristo-karsilama")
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
    m.ac("gtk-launch io.github.kolunmi.Bazaar", "18-magaza", 14)
    for mod in ("eco", "sneak", "oyun", "standart"):
        m.ssh(f"arristo-mod {mod}", cikti=f"mod-{mod}.txt")
        m.cek(f"20-mod-{mod}", 5)
