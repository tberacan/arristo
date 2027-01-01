#!/bin/bash
# Ctrl+Alt+Del ekranı, dock'un yanına tıklayınca masaüstü, ekran alıntısı, hızlı imleç, donma önlemleri
set -euxo pipefail
KOK="${KOK:-}"
chmod 0755 "${KOK}"/usr/libexec/arristo-{guvenlik-ekrani,ekran-alintisi}

### Dock'un yanı: masaüstünün kendi dosyasına bizim parçamız eklenir
MASA="${KOK}/usr/share/plasma/plasmoids/org.kde.desktopcontainment/contents/ui/main.qml"
if [[ -f "${MASA}" ]]; then
    python3 - "${MASA}" <<'PY'
import sys
yol = sys.argv[1]
s = open(yol, encoding="utf-8").read()
yer = "    KSvg.Svg {\n        id: toolBoxSvg\n"
parca = '''    Loader {
        anchors.fill: parent
        active: root.isContainment && !root.inPanel
        source: "file:///usr/share/arristo/masaustu/DockYani.qml"
        onLoaded: item.masaustu = root
    }

'''
if "DockYani.qml" not in s and s.count(yer) == 1:
    open(yol, "w", encoding="utf-8").write(s.replace(yer, parca + yer))
PY
fi
grep -q DockYani.qml "${MASA}" || echo "::warning::UYARI: dock'un yanına tıklama eklenemedi, Plasma masaüstünü değiştirmiş"

### Ekran alıntısı bizim betikten açılsın
# DBusActivatable iken komut hiç okunmuyor, takılma sırasındaki istekler sıraya girip sonradan açılıyor
ALINTI="${KOK}/usr/share/applications/org.kde.spectacle.desktop"
if [[ -f "${ALINTI}" ]]; then
    sed -Ei '/^DBusActivatable=/d; s#^Exec=(/usr/bin/)?spectacle#Exec=/usr/libexec/arristo-ekran-alintisi#' "${ALINTI}"
    grep '^Exec=' "${ALINTI}"
fi
# Oturum açılınca önceki oturumun ekran alıntısı geri gelmesin
python3 - "${KOK}/etc/xdg/ksmserverrc" <<'PY'
import configparser, pathlib, sys  # noqa: E401
yol = pathlib.Path(sys.argv[1])
c = configparser.RawConfigParser(strict=False)
c.optionxform = str
c.read(yol, encoding="utf-8")
if not c.has_section("General"):
    c.add_section("General")
c.set("General", "excludeApps", "spectacle,org.kde.spectacle")
yol.parent.mkdir(parents=True, exist_ok=True)
with open(yol, "w", encoding="utf-8") as f:
    c.write(f, space_around_delimiters=False)
PY

### İmleç: sallayınca büyüyen imlecin hızlı hali. Ayrı aşamada derlenir, olmazsa KDE'ninki kalır.
DERLENEN="${IMLEC:-/imlec}/arristo_imlec.so"
if [[ -f "${DERLENEN}" ]]; then
    install -Dm0755 "${DERLENEN}" "${KOK}/usr/lib64/qt6/plugins/kwin/effects/plugins/arristo_imlec.so"
    kwriteconfig6 --file "${KOK}/etc/xdg/kwinrc" --group Plugins --key shakecursorEnabled false
    kwriteconfig6 --file "${KOK}/etc/xdg/kwinrc" --group Plugins --key arristo_imlecEnabled true
    kwriteconfig6 --file "${KOK}/etc/xdg/kwinrc" --group Effect-shakecursor --key Sensitivity 3
    cat "${KOK}/etc/xdg/kwinrc"
else
    echo "::warning::UYARI: hızlı imleç eklentisi yok, KDE'nin kendi imleci kalıyor"
fi
