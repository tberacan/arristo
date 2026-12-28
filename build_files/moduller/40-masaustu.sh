#!/bin/bash
# Masaüstü: program adları, gizlenen girişler ve "Araçlar" (Bazzite Portal)
# Eksik dosya derlemeyi durdurmaz, kayda "yok" veya "UYARI" yazılır.
set -euo pipefail

KOK="${KOK:-}"
UYG="${KOK}/usr/share/applications"

# [Desktop Entry] bölümüne bir anahtar yazar, başka bölümlere (sağ tık işleri) dokunmaz
anahtar_yaz() {
    local f="$1" gecici
    gecici="$(mktemp)"
    ANAHTAR="$2" DEGER="$3" awk '
        BEGIN { a = ENVIRON["ANAHTAR"]; d = ENVIRON["DEGER"] }
        /^\[/ { ic = ($0 == "[Desktop Entry]"); print; if (ic && !yazildi) { print a "=" d; yazildi = 1 }; next }
        ic && index($0, a "=") == 1 { next }
        { print }
    ' "$f" > "$gecici"
    # İzinler ve sahip aynı kalsın
    cat "$gecici" > "$f"
    rm -f "$gecici"
}

# turkce_ad <dosya> <ad> [tür] [açıklama]
turkce_ad() {
    local f="${UYG}/$1"
    [[ -f "$f" ]] || { echo "yok: $1"; return 0; }
    anahtar_yaz "$f" 'Name[tr]' "$2"
    # Asıl satırı olmayan çeviri geçersiz sayılır
    if [[ -n "${3:-}" ]] && grep -q '^GenericName=' "$f"; then anahtar_yaz "$f" 'GenericName[tr]' "$3"; fi
    if [[ -n "${4:-}" ]] && grep -q '^Comment=' "$f"; then anahtar_yaz "$f" 'Comment[tr]' "$4"; fi
}

gizle() {
    local f="${UYG}/$1"
    [[ -f "$f" ]] || { echo "yok: $1"; return 0; }
    anahtar_yaz "$f" NoDisplay true
}

### Bazzite'ın kendiliğinden açılan İngilizce pencereleri
rm -f "${KOK}/etc/skel/.config/autostart/bazzite-portal.desktop" \
    "${KOK}/etc/xdg/autostart/bazzite-announcement.desktop"

### Türkçe adlar
turkce_ad io.github.kolunmi.Bazaar.desktop "Mağaza" "Program mağazası" "Program bul, kur ve kaldır"
# "Dosyalar" adı org.arristo.Dosyalar.desktop programının, karışmasın
turkce_ad org.kde.dolphin.desktop "Dosya Yöneticisi" "Klasörler" "Dosyalarını gez ve düzenle"
turkce_ad org.kde.konsole.desktop "Terminal" "Komut satırı" "Komutla çalışmak isteyenler için"
turkce_ad systemsettings.desktop "Ayarlar" "Sistem ayarları" "Bilgisayarını ayarla"
turkce_ad kdesystemsettings.desktop "Ayarlar" "Sistem ayarları" "Bilgisayarını ayarla"
turkce_ad org.kde.kate.desktop "Metin Düzenleyici" "Gelişmiş metin düzenleyici" "Metin ve kod dosyalarını düzenle"
turkce_ad org.kde.kwrite.desktop "Not Defteri" "Basit metin düzenleyici" "Kısa notlar ve düz metin yaz"
turkce_ad org.kde.spectacle.desktop "Ekran Görüntüsü" "Ekran görüntüsü alma" "Ekranın resmini veya videosunu çek"
turkce_ad org.kde.ark.desktop "Arşiv Yöneticisi" "Sıkıştırılmış dosyalar" "ZIP, RAR ve 7z dosyalarını aç"
turkce_ad org.kde.filelight.desktop "Disk Kullanımı" "Disk kullanımı" "Diskte en çok ne yer kaplıyor, gör"
turkce_ad org.kde.kfind.desktop "Dosya Bul" "Dosya arama" "Dosya ve klasör ara"
turkce_ad org.kde.plasma-systemmonitor.desktop "Sistem İzleyici" "Görev yöneticisi" "İşlemci, bellek ve çalışan programları gör"
turkce_ad org.kde.kinfocenter.desktop "Sistem Bilgisi" "Donanım bilgisi" "Bilgisayarının donanımını ve sürümünü gör"
turkce_ad org.kde.kjournaldbrowser.desktop "Sistem Günlüğü" "Günlük görüntüleyici" "Sistem kayıtlarını oku"
turkce_ad org.kde.kwalletmanager.desktop "Parola Cüzdanı" "Parola saklama" "Programların kayıtlı parolalarını yönet"
turkce_ad org.kde.krfb.desktop "Masaüstü Paylaşımı" "Ekranını paylaş" "Başka birinin bu masaüstüne bağlanmasına izin ver"
turkce_ad org.kde.krdc.desktop "Uzak Masaüstü" "Uzak bağlantı" "Başka bir bilgisayarın masaüstüne bağlan"
turkce_ad org.kde.kdeconnect.app.desktop "Telefon Bağlantısı" "Telefonla eşleştirme" "Telefonunla dosya, bildirim ve pano paylaş"
turkce_ad org.kde.kdeconnect.sms.desktop "Telefon Mesajları" "SMS" "Telefonundaki mesajları oku ve gönder"
turkce_ad org.kde.kmenuedit.desktop "Menü Düzenleyici" "Menü düzenleme" "Program menüsünü düzenle"
turkce_ad org.kde.khelpcenter.desktop "Yardım Merkezi" "Yardım" "Programların yardım sayfaları"
turkce_ad org.kde.plasma.emojier.desktop "Emoji Seçici" "Emoji" "Emoji bul ve kopyala"
turkce_ad org.gnome.DiskUtility.desktop "Diskler" "Disk yönetimi" "Diskleri gör, biçimlendir ve bağla"
turkce_ad btrfs-assistant.desktop "Btrfs Yardımcısı" "Disk bakımı" "Anlık görüntüleri ve btrfs disklerini yönet"
turkce_ad input-remapper-gtk.desktop "Tuş Atama" "Tuş atama" "Klavye, fare ve oyun kolu tuşlarını değiştir"
turkce_ad webapp-manager.desktop "Web Uygulamaları" "Site kısayolları" "Sevdiğin siteyi program gibi aç"
turkce_ad system-config-printer.desktop "Yazıcı Ayarları" "Yazıcılar" "Yazıcı ekle ve ayarla"
turkce_ad firewall-config.desktop "Güvenlik Duvarı" "Güvenlik duvarı" "Ağdan gelen bağlantı izinlerini ayarla"
turkce_ad nvidia-settings.desktop "NVIDIA Ayarları" "Ekran kartı ayarları" "NVIDIA ekran kartını ayarla"
turkce_ad tuned-gui.desktop "Performans Profilleri" "Güç ve performans" "Güç ve performans profillerini ayarla"
turkce_ad com.gerbilsoft.rom-properties.rp-config.desktop "ROM Bilgi Ayarları" "ROM dosyası bilgileri" "Eski konsol oyun dosyalarının ön izleme ayarları"
turkce_ad bazzite-steam-bpm.desktop "Steam Büyük Ekran" "Oyun kolu arayüzü" "Steam'i televizyon ve oyun kolu için tam ekran aç"
turkce_ad waydroid-container-restart.desktop "Waydroid'i Yeniden Başlat" "Android onarımı" "Takılan Android bölmesini yeniden başlat"
turkce_ad fcitx5-configtool.desktop "Klavye Giriş Ayarları" "Giriş yöntemi" "Farklı diller için yazma yöntemlerini ayarla"
turkce_ad org.fcitx.fcitx5-config-qt.desktop "Klavye Giriş Ayarları" "Giriş yöntemi" "Farklı diller için yazma yöntemlerini ayarla"
# Marka adları aynı kalır, sadece açıklamaları Türkçe olur
turkce_ad steam.desktop "Steam" "Oyun mağazası" "Oyunlarını kur ve oyna"
turkce_ad net.lutris.Lutris.desktop "Lutris" "Oyun yöneticisi" "Farklı mağazalardaki oyunlarını tek yerden aç"
turkce_ad Waydroid.desktop "Waydroid" "Android uygulamaları" "Android uygulamalarını çalıştır"
turkce_ad winetricks.desktop "Winetricks" "Windows bileşenleri" "Windows programları için ek bileşen kur"

### Menüde yeri olmayanlar: İngilizce belgeler ve terminal programları
gizle bazzite-documentation.desktop
gizle discourse.desktop
gizle bbrew.desktop
gizle vim.desktop
gizle fish.desktop
gizle htop.desktop
gizle btop.desktop
gizle yad-settings.desktop

### Sağ tık > Yeni oluştur
sablon_ad() {
    local f="${KOK}/usr/share/templates/$1"
    [[ -f "$f" ]] || { echo "yok: $1"; return 0; }
    anahtar_yaz "$f" 'Name[tr]' "$2"
    anahtar_yaz "$f" 'Comment[tr]' "$3"
}
sablon_ad MangoHud.desktop "MangoHud Ayarı..." "Hazır şablondan MangoHud ayar dosyası oluştur"
sablon_ad dxvk.desktop "DXVK Ayarı..." "Hazır şablondan DXVK ayar dosyası oluştur"
sablon_ad vkBasalt.desktop "vkBasalt Ayarı..." "Hazır şablondan vkBasalt ayar dosyası oluştur"

### Araçlar (Bazzite Portal)
YAFTI="${KOK}/usr/share/yafti/yafti.yml"
PORTAL=io.github.ublue_os.yafti_gtk.desktop

# Tek tıkla Arristo'yu silip yerine Bazzite kuran iki düğmeyi çıkarır
bazzite_gecisini_cikar() {
    local gecici
    [[ -f "$YAFTI" ]] || return 1
    gecici="$(mktemp)"
    awk '
        /^      - id: / { atla = ($0 ~ /"rebase-bazzite-(stable|testing)"/) }
        /^  - title: / { atla = 0 }
        !atla { print }
    ' "$YAFTI" > "$gecici"
    cat "$gecici" > "$YAFTI"
    rm -f "$gecici"
    ! grep -Eq 'brh rebase|rebase-bazzite' "$YAFTI"
}

# Portal çeviri dosyasını okuyabiliyor mu?
portal_ceviri_okur() {
    local f
    for f in "${KOK}/usr/bin/yafti_gtk.py" "${KOK}"/usr/lib/python3*/site-packages/yafti*/*.py "${KOK}"/usr/share/yafti*/*.py; do
        [[ -f "$f" ]] || continue
        # Dilin adı değil, çeviri klasörü aranıyor
        ! grep -Eq "yafti/locale|['\"]locale['\"]" "$f" || return 0
    done
    return 1
}

turkce_ad "$PORTAL" "Araçlar" "Sistem araçları" "Ek programlar, sistem ayarları ve sorun giderme"
# İçindeki ipucu pencereleri hâlâ İngilizce ve kendi güncelleme penceremizle çakışıyor.
# Onlar da Türkçe olana kadar menüde görünmez: ARACLAR_ACIK=1 açar.
if bazzite_gecisini_cikar && portal_ceviri_okur && [[ "${ARACLAR_ACIK:-0}" == 1 ]]; then
    echo "Araçlar menüde görünecek"
    portal_dosyasi="${UYG}/${PORTAL}"
    [[ ! -f "$portal_dosyasi" ]] || anahtar_yaz "$portal_dosyasi" NoDisplay false
else
    echo "UYARI: Portal Türkçe açılamıyor veya güvenli hale getirilemedi, menüde gizli kalıyor"
    gizle "$PORTAL"
fi

# Bazzite yeni madde eklerse derleme durmaz, kayıtta görünür
if [[ -f "$YAFTI" ]]; then
    python3 - "$YAFTI" "${KOK}/usr/share/yafti/locale/tr.yml" <<'PY' || echo "UYARI: Araçlar çevirisi kontrol edilemedi"
import sys
import yaml

kaynak, ceviri = (yaml.safe_load(open(yol, encoding="utf-8")) for yol in sys.argv[1:3])
for ekran in kaynak["screens"]:
    if ekran["title"] not in ceviri["screens"]:
        print("UYARI: çevrilmemiş ekran:", ekran["title"])
    for is_ in ekran["actions"]:
        karsilik = ceviri["actions"].get(is_["id"])
        if not karsilik:
            print("UYARI: çevrilmemiş araç:", is_["id"])
            continue
        for secenek in is_.get("options", []):
            if secenek["id"] not in karsilik.get("options", {}):
                print("UYARI: çevrilmemiş seçenek:", is_["id"], secenek["id"])
PY
fi

### Kontrol: bizim dosyalarımız yerinde mi?
for f in \
    "${KOK}/usr/share/plasma/plasmoids/org.arristo.ustbar/metadata.json" \
    "${KOK}/usr/share/plasma/plasmoids/org.arristo.ustbar/contents/ui/main.qml" \
    "${KOK}/usr/share/icons/hicolor/128x128/apps/arristo-mini.png" \
    "${KOK}/usr/share/arristo/gorunum/parcalar.js" \
    "${KOK}/usr/share/arristo/konsole/sessionui.rc" \
    "${KOK}/usr/share/yafti/locale/tr.yml"; do
    [[ -s "$f" ]] || { echo "HATA: $f yok"; exit 1; }
done
if [[ ! -e "${KOK}/usr/bin/konsole" ]]; then
    echo "UYARI: Konsole bulunamadı"
fi
