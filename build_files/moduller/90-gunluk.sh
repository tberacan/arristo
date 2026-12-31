#!/bin/bash
# Günlük kullanım: Firefox, Windows kısayolları, masaüstünde Yenile, sabit DNS, gizli açılış menüsü
set -euxo pipefail
KOK="${KOK:-}"

chmod 0755 "${KOK}"/usr/libexec/arristo-{yenile,onbellek,kisayollar,onyukleyici,zorla-kapat,magaza} \
    "${KOK}/usr/share/kio/servicemenus/arristo-yenile.desktop"

### Program açan kısayollar
# Varsayılanlar .desktop dosyasından okunur: kullanıcının kendi değiştirdiği kısayol korunur.
# kisayol <kglobalaccel adı> <eski tuş ya da -> <yeni tuş ya da ->
kisayol() {
    python3 - "${KOK}" "$@" <<'PY'
import sys
from pathlib import Path

kok, ad, eski, yeni = sys.argv[1:]
bulunan = [p for p in (Path(kok + "/usr/share/applications") / ad, Path(kok + "/usr/share/kglobalaccel") / ad)
           if p.is_file()]
if not bulunan:
    print("UYARI: kısayol için dosya yok:", ad)
for yol in {p.resolve() for p in bulunan}:
    satirlar, bolum, var = yol.read_text(encoding="utf-8").split("\n"), "", False
    for i, s in enumerate(satirlar):
        if s.startswith("["):
            bolum = s
        if s.startswith("X-KDE-Shortcuts="):
            tuslar = [t for t in s.split("=", 1)[1].split(",") if t]
            if eski in tuslar:
                tuslar.remove(eski)
            if bolum == "[Desktop Entry]":
                var = True
                if yeni != "-" and yeni not in tuslar:
                    tuslar.append(yeni)
            satirlar[i] = "X-KDE-Shortcuts=" + ",".join(tuslar)
    if yeni != "-" and not var:
        satirlar.insert(satirlar.index("[Desktop Entry]") + 1, "X-KDE-Shortcuts=" + yeni)
    yol.write_text("\n".join(satirlar), encoding="utf-8")
    print("Kısayol:", yol, eski, "->", yeni)
PY
}
kisayol org.kde.spectacle.desktop Meta+R -              # Win+R çalıştır penceresine kalsın
kisayol org.kde.krunner.desktop - Meta+R
kisayol org.kde.dolphin.desktop Meta+E -                # Win+E, Windows'taki gibi "Bilgisayar"ı açsın
kisayol org.arristo.Dosyalar.desktop - Meta+E
kisayol systemsettings.desktop - Meta+I
kisayol org.kde.plasma-systemmonitor.desktop - Ctrl+Shift+Esc

### Masaüstünde sağ tık > Yenile
# Plasma'da bu iş zaten var, sadece menüye konmamış
KATMAN="${KOK}/usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui/FolderViewLayer.qml"
if [[ -f "${KATMAN}" ]]; then
    sed -i 's/property var sharedActions: \["newMenu", "paste"/property var sharedActions: ["refresh", "newMenu", "paste"/' "${KATMAN}"
fi
grep -q 'sharedActions: \["refresh"' "${KATMAN}" || echo "UYARI: masaüstüne Yenile eklenemedi, Plasma menüyü değiştirmiş"

### Mağaza kendi Türkçe vitrinimizle açılsın
# "Keşfet" sayfası Flathub'un haftalık listesidir: çoğu İngilizce ve tanınmayan program
MAGAZA="${KOK}/usr/share/ublue-os/bazaar"
if [[ -f "${MAGAZA}/main.yaml" && -f "${MAGAZA}/content.yaml" ]]; then
    cp "${KOK}/usr/share/arristo/magaza/vitrin.yaml" "${MAGAZA}/content.yaml"
    sed -i '/^start-on-curated:/d' "${MAGAZA}/main.yaml"
    # Son satırı yeni satırla bitmeyen dosyaya da düzgün eklensin
    printf '\nstart-on-curated: true\n' >> "${MAGAZA}/main.yaml"
    # Bazzite bu dosyayı paketin başlatma komutundan da verebiliyor. İki kez eklenirse her bölüm iki kez çıkar.
    if grep -rs 'content.yaml' "${KOK}"/usr/lib/systemd/user "${KOK}"/usr/share/{applications,dbus-1} "${KOK}"/etc/bazaar \
        "${KOK}"/usr/bin/bazaar* "${KOK}"/usr/libexec/bazaar* "${MAGAZA}/main.yaml"; then
        echo "Vitrin zaten okunuyor"
    else
        printf 'curated-config-paths:\n  - /usr/share/ublue-os/bazaar/content.yaml\n' >> "${MAGAZA}/main.yaml"
        echo "Vitrin main.yaml içine eklendi"
    fi
else
    echo "UYARI: mağaza ayarı bulunamadı, vitrin konmadı"
fi
# Mağaza soğuk açılınca pencereyi vitrini okumadan kuruyor ve yine "Keşfet"te kalıyor.
# Betiğimiz önce hizmetini, sonra pencereyi açar.
UYG_MAGAZA="${KOK}/usr/share/applications/io.github.kolunmi.Bazaar.desktop"
if [[ -f "${UYG_MAGAZA}" ]]; then
    sed -Ei 's#^Exec=(/usr/bin/)?bazaar(-daemon)?( |$)#Exec=/usr/libexec/arristo-magaza\3#' "${UYG_MAGAZA}"
    grep '^Exec=' "${UYG_MAGAZA}"
fi

### Buradan aşağısı yalnız gerçek derlemede
[[ -z "${KOK}" ]] || exit 0

systemctl enable arristo-acilis-tamam.service
command -v grub2-editenv

### Firefox
# Flathub yerine Fedora paketi: internetsiz ilk açılışta da hazır olur, sistemle birlikte güncellenir.
# Dosya adı Flathub'dakiyle aynıdır, onu kurmuş olan kullanıcıda iki simge çıkmaz.
# Paket "openh264 varsa mozilla-openh264 de olsun" diyor. Bazzite'ın openh264'ü başka depodan geldiği için
# eşi kurulamıyor. Firefox videoyu sistemdeki ffmpeg ile de çözer, yalnız bu eksik göz ardı edilir.
firefox_kur() {
    local d=/tmp/firefox eksik
    mkdir -p "$d"
    dnf5 download --destdir "$d" --arch x86_64 firefox firefox-langpacks || return 1
    for _ in 1 2; do
        # "error: Failed dependencies:" altındaki satırlar: "<istenen> is needed by <paket>"
        eksik="$(rpm -i --test "$d"/*.rpm 2>&1 | sed -n 's/^[[:space:]]*\(.*\) is needed by .*/\1/p' | grep -v openh264 || true)"
        [[ -n "${eksik}" ]] || break
        echo "Firefox için eksikler: ${eksik}"
        mapfile -t liste <<< "${eksik}"
        dnf5 install -y "${liste[@]}" || return 1
    done
    [[ -z "${eksik}" ]] || return 1
    rpm -i --nodeps "$d"/*.rpm || return 1
    # Gerçekten açılabiliyor mu?
    if LD_LIBRARY_PATH=/usr/lib64/firefox ldd /usr/lib64/firefox/libxul.so 2>&1 | grep -E 'not found'; then
        rpm -e --nodeps firefox firefox-langpacks
        return 1
    fi
    HOME=/tmp /usr/lib64/firefox/firefox --version
}
firefox_kur || echo "::warning::UYARI: Firefox kurulamadı, ilk açılışta mağazadan inecek"
rm -rf /tmp/firefox
if rpm -q firefox; then
    test -f /usr/share/applications/org.mozilla.firefox.desktop
    # Fedora'nın betiği dil paketini ~/.mozilla altına bağlıyor, yeni Firefox ise ~/.config/mozilla
    # kullanıyor ve İngilizce açılıyor. Flathub sürümü gibi hazır eklenti klasörüne konur:
    # ilk açılışta yüklenir, yalnız sistemin dili Türkçeyse kullanılır.
    DIL=/usr/lib64/firefox/langpacks/langpack-tr@firefox.mozilla.org.xpi
    if [[ -f "${DIL}" ]]; then
        install -Dm0644 "$(readlink -f "${DIL}")" "/usr/lib64/firefox/distribution/extensions/${DIL##*/}"
    else
        echo "::warning::UYARI: Firefox'un Türkçesi yok"
    fi
    # Fedora'nın İngilizce açılış sayfası ve sabit kısayolu
    AYAR=/usr/lib64/firefox/browser/defaults/preferences/firefox-redhat-default-prefs.js
    sed -i '/browser\.startup\.homepage"/d; /browser\.newtabpage\.pinned"/d' "${AYAR}"
    ! grep -n fedoraproject "${AYAR}" || echo "UYARI: Firefox'ta Fedora sayfası kaldı"
fi
