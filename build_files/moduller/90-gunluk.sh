#!/bin/bash
# Günlük kullanım: Firefox, Windows kısayolları, masaüstünde Yenile, sabit DNS, gizli açılış menüsü
set -euxo pipefail
KOK="${KOK:-}"

chmod 0755 "${KOK}"/usr/libexec/arristo-{yenile,onbellek,kisayollar,onyukleyici} \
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
        "${KOK}/usr/bin/bazaar" "${MAGAZA}/main.yaml"; then
        echo "Vitrin zaten okunuyor"
    else
        printf 'curated-config-paths:\n  - /usr/share/ublue-os/bazaar/content.yaml\n' >> "${MAGAZA}/main.yaml"
        echo "Vitrin main.yaml içine eklendi"
    fi
else
    echo "UYARI: mağaza ayarı bulunamadı, vitrin konmadı"
fi

### Buradan aşağısı yalnız gerçek derlemede
[[ -z "${KOK}" ]] || exit 0

systemctl enable arristo-acilis-tamam.service
command -v grub2-editenv

### Firefox
# Flathub yerine Fedora paketi: internetsiz ilk açılışta da hazır olur, sistemle birlikte güncellenir.
# Dosya adı Flathub'dakiyle aynıdır, onu kurmuş olan kullanıcıda iki simge çıkmaz.
# openh264 Bazzite'ta zaten var. Varsa Firefox eşini de ister, o Cisco'nun deposundan gelir.
dnf5 install -y --enable-repo=fedora-cisco-openh264 firefox firefox-langpacks || echo "UYARI: Firefox kurulamadı, ilk açılışta mağazadan inecek"
if rpm -q firefox; then
    test -f /usr/share/applications/org.mozilla.firefox.desktop
    ls /usr/lib64/firefox/langpacks | grep -i 'langpack-tr@' || echo "UYARI: Firefox'un Türkçesi yok"
fi
