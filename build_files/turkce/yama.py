#!/usr/bin/python3
"""Bazzite'ın kullanıcıya gösterdiği İngilizce yazıları Türkçeleştirir (derleme sırasında).

    yama.py [kök klasör]

Aranan yazı bulunamazsa derleme durmaz, "UYARI" yazılır: Bazzite metni değiştirmiş demektir.
Bir betiği bozarsa eski hali geri konur.
"""
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(sys.argv[1] if len(sys.argv) > 1 else "/")
UBLUE = "usr/share/ublue-os/"
uyari = 0


def uyar(metin):
    global uyari
    uyari += 1
    print("UYARI:", metin)


def yaz(yol, eski, yeni):
    """İzinleri koruyarak yazar. Kabuk betiğinin sözdizimi bozulduysa geri alır."""
    yol.write_text(yeni, encoding="utf-8")
    if re.match(r"#!.*\b(ba)?sh\b", yeni) and subprocess.run(["bash", "-n", str(yol)], check=False).returncode:
        yol.write_text(eski, encoding="utf-8")
        uyar(f"{yol} bozuldu, geri alındı")
        return
    print("Türkçe:", yol)


def degistir(ad, *ciftler, olmali=True):
    yol = KOK / ad
    if not yol.is_file():
        if olmali:
            uyar(f"{ad} yok")
        return
    eski = metin = yol.read_text(encoding="utf-8")
    for once, sonra in ciftler:
        if sonra and sonra in metin:
            continue  # zaten Türkçe
        if once in metin:
            metin = metin.replace(once, sonra)
        elif sonra:
            uyar(f"{ad} içinde bulunamadı: {once.strip().splitlines()[0][:70]}")
    if metin != eski:
        yaz(yol, eski, metin)


# --- Bildirimler ve açılan pencereler

degistir(
    "usr/libexec/ntfs-exfat-monitor-script",
    ('sender="Bazzite"', 'sender="Arristo"'),
    ('  *)\n    firstbutton=("I understand")', '''#turkish
    "tr")
    firstbutton=("Anladım")
    firstbutton_ignore=("Bir daha gösterme")
    secondbutton=("Ayrıntı (İngilizce sayfa)")
    header=("Windows diski bağlandı")
    warning=("Bu disk Windows biçiminde (NTFS/exFAT). Dosya saklamak için kullanabilirsin, ama oyunları bu diskten çalıştırınca sorun çıkabilir.")
    ;;
  *)
    firstbutton=("I understand")'''),
)
degistir(
    "usr/bin/bazzite-steam-firstrun",
    ('    *)\n    info_text=("Steam is opening', '''#turkish
    "tr")
    info_text=("Steam ilk kez açılıyor. Önce kendini indirecek, bu birkaç dakika sürebilir.")
    ;;
    *)
    info_text=("Steam is opening'''),
)
degistir(
    "usr/bin/bazzite-steam-bpm",
    ("--icon=bazzite-logo", "--icon=arristo"),
    ("ERROR: Timed out stopping Steam. Stopping script...", "Steam kapanmadı. Steam'i kendin kapatıp tekrar dene."),
    ("ERROR: code=${err}; This is strange...", "Steam yeniden başlatılamadı (kod ${err}). Biraz sonra tekrar dene."),
)
degistir(
    "usr/libexec/bazzite-hardware-setup",
    ("Preparing System - Please wait, this may take a while", "Bilgisayarın hazırlanıyor, bu biraz sürebilir"),
)
# Yalnız NVIDIA sürümünde var
degistir(
    "usr/libexec/ublue-nvidia-flatpak-runtime-notify",
    ('title="Nvidia Flatpak Runtime Mismatch"', 'title="NVIDIA dosyaları güncel değil"'),
    ('body="Bazzite noticed that there is an Nvidia flatpak runtime mismatch!\\n\\nHardware acceleration will not work '
     'in Flatpak Apps before you update it.\\n"',
     'body="Mağazadan kurduğun programlar ekran kartını kullanamıyor. Güncelleyince düzelir."'),
    ("Bazzite Nvidia Runtime Checker", "Arristo"),
    ('notify_cmd+=" --action=\\"see_more=See more\\""\n', ""),
    ("update_flatpak=Update all Flatpaks", "update_flatpak=Mağazayı aç"),
    ("update_runtime_only=Update Runtime Only", "update_runtime_only=Şimdi güncelle"),
    ("/usr/bin/yafti_gtk.py /usr/share/yafti/yafti.yml --action-id update-nvidia-runtime",
     "/usr/bin/arristo-araclar --arac update-nvidia-runtime"),
    olmali=False,
)
degistir(
    UBLUE + "just/88-bazzite-webapps.just",
    ("notify-send --app-name=Bazzite", "notify-send --app-name=Arristo"),
    # Eklenemese de "eklendi" yazıyordu
    ('steamos-add-to-steam "$script_path"\n            echo "Added VacuumTube',
     'steamos-add-to-steam "$script_path" && echo "Added VacuumTube'),
    ('"Steam shortcut added"', '"Steam\'e eklendi"'),
    ('"$service_name is now available in your Steam library."', '"$service_name artık Steam kütüphanende."'),
)
# Ses ayarlarında görünen adlar
degistir(
    UBLUE + "just/83-bazzite-audio.just",
    ('node.description = "Game"', 'node.description = "Oyun"'),
    ('node.description = "Voice"', 'node.description = "Sohbet"'),
    ('node.description = "Browser"', 'node.description = "Tarayıcı"'),
    ('node.description = "Music"', 'node.description = "Müzik"'),
    ('node.description = "Virtual Headphone Surround"', 'node.description = "Sanal çevresel ses"'),
)

# --- Mağaza (Bazaar)

MAGAZA = {
    "Gaming": "Oyun", "Protocol 3: Protect the Pilot": "Oyun mağazaları, araçlar ve öykünücüler",
    "Streaming & Chat": "Yayın ve sohbet", "Sprunk'd it.": "Yayın yap, arkadaşlarınla konuş",
    "Music & Media": "Müzik ve video", "Let me break it down for you.": "Dinle ve izle",
    "Office & Productivity": "Ofis ve üretkenlik", "May the paperclip fellow have mercy.": "Yaz, çiz, düzenle",
    "Utilities": "Yardımcı programlar", "Stuff you didn't need until now.": "Küçük ama işe yarayan programlar",
}
degistir(
    UBLUE + "bazaar/content.yaml",
    *((f'alt: "{en}"', f'alt: "{tr}"') for en, tr in MAGAZA.items() if en in
      ("Gaming", "Streaming & Chat", "Music & Media", "Office & Productivity", "Utilities")),
)
icerik = KOK / UBLUE / "bazaar/content.yaml"
if icerik.is_file():
    eski = icerik.read_text(encoding="utf-8")
    satirlar = []
    for satir in eski.splitlines(keepends=True):
        satirlar.append(satir)
        if (m := re.match(r'(\s+)en: "(.*)"\s*$', satir)) and "\n" + m[1] + "tr:" not in eski:
            if m[2] in MAGAZA:
                satirlar.append(f'{m[1]}tr: "{MAGAZA[m[2]]}"\n')
            else:
                uyar(f"mağazada çevrilmemiş yazı: {m[2]}")
    if (yeni := "".join(satirlar)) != eski:
        yaz(icerik, eski, yeni)

# Kod yazma programlarını kurdurmayıp İngilizce pencereyle terminale ya da Bazzite DX'e yollayan
# kancalar. Onlar olmayınca bu programlar mağazadan herkes gibi kurulur.
ana = KOK / UBLUE / "bazaar/main.yaml"
if ana.is_file():
    eski = ana.read_text(encoding="utf-8")
    yeni = re.sub(r"(?m)^hooks:[^\n]*\n(?:(?:[ \t#-][^\n]*)?\n)*", "", eski)
    if yeni != eski:
        yaz(ana, eski, yeni)
    if re.search(r"(?m)^hooks:|hooks\.py", yeni):
        uyar("mağazadaki İngilizce uyarı pencereleri çıkarılamadı")
else:
    uyar("mağaza ayarı bulunamadı")

# --- Menü ve terminal

degistir(
    "usr/share/kde-settings/kde-profile/default/xdg/kicker-extra-favoritesrc",
    ("io.github.ublue_os.yafti_gtk.desktop", "org.arristo.Araclar.desktop"),
)
# Terminal açılınca çıkan karşılama yazısı
degistir(
    UBLUE + "motd/env.sh",
    ("  sv*)\n", '''  tr*)
    export MOTD_TEMPLATE_FILE="${MOTD_TEMPLATE_FILE:-/usr/share/ublue-os/motd/template.tr.md}"
    ;;
  sv*)
'''),
)
print(f"Türkçeleştirme bitti, {uyari} uyarı")
