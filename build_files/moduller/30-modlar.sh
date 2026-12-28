#!/bin/bash
# Modlar: Standart, Eco, Sneak, Oyun
set -euxo pipefail

chmod 0755 /usr/bin/arristo-mod
[[ "$(HOME=/tmp/mod-deneme XDG_CONFIG_HOME=/tmp/mod-deneme /usr/bin/arristo-mod durum)" == "standart" ]]

for tema in hicolor ArristoEco ArristoSneak ArristoOyun; do
    gtk-update-icon-cache -f "/usr/share/icons/${tema}" || true
done

### Kontrol: görseller ve üst çubuk parçası eksikse derleme dursun
for mod in Eco Sneak Oyun; do
    test -s "/usr/share/color-schemes/Arristo${mod}.colors"
    test -s "/usr/share/wallpapers/Arristo${mod}/contents/images/3840x2160.jpg"
    test -s "/usr/share/icons/Arristo${mod}/index.theme"
    test -s "/usr/share/icons/hicolor/512x512/apps/arristo-${mod,,}.png"
done
PARCA=/usr/share/plasma/plasmoids/org.arristo.modlar
python3 -m json.tool "${PARCA}/metadata.json" > /dev/null
test -s "${PARCA}/contents/ui/main.qml"
grep -q 'org.arristo.modlar' /usr/share/plasma/look-and-feel/org.arristo.desktop/contents/layouts/org.kde.plasma.desktop-layout.js

# Üst çubuktaki parça arristo-mod'u bununla çalıştırır, olmadan hiç açılmaz
[[ -d /usr/lib64/qt6/qml/org/kde/plasma/plasma5support ]] || dnf5 install -y plasma5support
test -d /usr/lib64/qt6/qml/org/kde/plasma/plasma5support
[[ -n "$(find /usr/lib64/qt6/plugins -name '*engine_executable.so' -print -quit)" ]] \
    || echo "UYARI: executable veri motoru bulunamadı, üst çubuktan mod değişmeyebilir"

# Bunların eksikliği modu bozmaz, yalnızca o ayar değişmez
for komut in busctl kreadconfig6 kwriteconfig6 plasma-apply-colorscheme plasma-apply-wallpaperimage wpctl pw-dump balooctl6; do
    command -v "${komut}" > /dev/null || echo "UYARI: ${komut} yok, modlar bunu kullanamayacak"
done
[[ -x /usr/libexec/plasma-changeicons ]] || echo "UYARI: plasma-changeicons yok, simgeler yedek yolla değişecek"
[[ -f /usr/share/dbus-1/system-services/org.freedesktop.UPower.PowerProfiles.service || -f /usr/share/dbus-1/system-services/net.hadess.PowerProfiles.service ]] \
    || echo "UYARI: güç profili hizmeti bulunamadı"
