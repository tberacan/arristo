#!/bin/bash
# Dosyalar (Dolphin): tek sıra üst çubuk, Mac gibi sol çubuk, dosya renkleri
set -euxo pipefail

MENU=/usr/share/kio/servicemenus/arristo-renk.desktop
UYGULAMALAR=/usr/share/applications

# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir
chmod 0755 /usr/bin/arristo-etiket "${MENU}"
chmod 0644 "${UYGULAMALAR}/org.arristo.Dosyalar.desktop" /etc/xdg/autostart/arristo-dosya.desktop \
    /usr/share/arristo/python/arristo_dosya.py
chown root:root "${MENU}"

# Simgelerdeki renk noktası: Containerfile'daki ayrı aşamada derlenir, burada sadece kurulur.
# Olmazsa sistem yine çıkar, renk adı simgenin altında yazıyla görünür.
NOKTA=/usr/lib64/qt6/plugins/kf6/overlayicon/arristo_renk_noktasi.so
DERLENEN="${RENK_NOKTASI:-/renk-noktasi}"
rm -f "${NOKTA}"
if [[ -f "${DERLENEN}/arristo_renk_noktasi.so" ]]; then
    install -Dm0755 "${DERLENEN}/arristo_renk_noktasi.so" "${NOKTA}"
    # Dolphin'in yapacağı gibi, bu imajdaki Qt ve KIO ile gerçekten yükleniyor mu?
    if ! "${DERLENEN}/arristo-renk-dene" "${NOKTA}" /usr; then
        rm -f "${NOKTA}"
    fi
fi
[[ -f "${NOKTA}" ]] ||
    echo "::warning::UYARI: renk noktası eklentisi yok, dosya renkleri simgede değil yazıyla görünecek"

# Tek sıra: düğmeler araç çubuğuna gelir, başlık çubuğu gizlenir. İşareti (U+2060) eklenti koyar,
# eklenti yoksa kural da yoktur ve pencere eski başlığıyla açılır.
if [[ -f "${NOKTA}" ]]; then
    printf '[Windeco Exception 0]\nEnabled=true\nExceptionType=1\nExceptionPattern=^\xe2\x81\xa0\nHideTitleBar=true\nMask=0\n' >> /etc/xdg/breezerc
    cat /etc/xdg/breezerc
fi

gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk-update-icon-cache -f /usr/share/icons/Arristo || true

# Bunlar olmadan pencere ya da renkler çalışmaz, derleme burada dursun
[[ -x /usr/bin/dolphin ]]
python3 - /usr/bin/arristo-etiket <<'PY'
import sys
sys.path.insert(0, "/usr/share/arristo/python")
import arristo_dosya
for yol in sys.argv[1:]:
    with open(yol, encoding="utf-8") as f:
        compile(f.read(), yol, "exec")
menu = open("/usr/share/kio/servicemenus/arristo-renk.desktop", encoding="utf-8").read()
for renk in arristo_dosya.RENKLER:
    assert f"arristo-etiket renk {renk.kimlik} %F" in menu, renk
    open(f"/usr/share/icons/hicolor/scalable/apps/{renk.nokta_simgesi}.svg").close()
    open(f"/usr/share/icons/hicolor/scalable/apps/{renk.nokta_simgesi}-nokta.svg").close()
    open(f"/usr/share/icons/Arristo/scalable/places/{renk.klasor_simgesi}.svg").close()
PY

# Dolphin kendi çubuğunu içinde taşır, sürüm numarası büyük olan dosya kazanır
python3 -c 'import xml.dom.minidom; xml.dom.minidom.parse("/usr/share/kxmlgui5/dolphin/dolphinui.rc")'
# Renklere göre filtre KDE'nin etiket arayüzünü kullanır
[[ -e /usr/lib64/qt6/plugins/kf6/kio/tags.so ]] || echo "::warning::UYARI: tags:/ yok, soldaki renkler çalışmaz"

# Bunlar eksikse pencere yine çalışır, sadece uyar
if [[ ! -f "${NOKTA}" ]] && grep -qsi '^Indexing-Enabled=false' /etc/xdg/baloofilerc /usr/share/kde-settings/kde-profile/default/xdg/baloofilerc; then
    echo "UYARI: Baloo kapalı, Dolphin simgelerin altında renk adını göstermez"
fi
# kio-extras paketindeki gerçek ad: kio_filenamesearch.so
[[ -e /usr/lib64/qt6/plugins/kf6/kio/kio_filenamesearch.so ]] ||
    echo "UYARI: filenamesearch bulunamadı, arama çalışmayabilir"
if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "${UYGULAMALAR}/org.arristo.Dosyalar.desktop" || echo "UYARI: menü kaydını kontrol et"
fi
