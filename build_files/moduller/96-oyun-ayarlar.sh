#!/bin/bash
# Oyun modu, performans göstergesi, sade Ayarlar penceresi, DNS seçimi
set -euxo pipefail
chmod 0755 /usr/bin/arristo-ayarlar /usr/libexec/arristo-{oyun-izleyici,gosterge,dns-yardimci} \
    /usr/share/kio/servicemenus/arristo-kur.desktop
systemctl --global enable arristo-oyun.service

### Oyun açıkken güncelleme başlamasın, başlamışsa da geride dursun
mkdir -p /usr/lib/systemd/system/uupd.service.d
cat > /usr/lib/systemd/system/uupd.service.d/20-arristo-oyun.conf <<'EOF'
[Service]
ExecCondition=/usr/bin/bash -c '! compgen -G "/run/user/*/arristo-oyunda" >/dev/null'
ExecCondition=/usr/bin/bash -c '! grep -qxE "eco|sneak|oyun" /run/user/*/arristo-mod 2>/dev/null'
CPUWeight=20
IOWeight=20
Nice=15
EOF

### Steam oyunlarında gösterge: gizli başlar, Win+G ile görünür
STEAM=/usr/bin/bazzite-steam
if [[ -f "${STEAM}" ]] && head -n 1 "${STEAM}" | grep -q bash; then
    sed -i '1a\
# Arristo: performans göstergesi (Win+G). Ayarlar > Oyun içinden kapatılır.\
ARRISTO_AYAR="${XDG_CONFIG_HOME:-$HOME/.config}/arristo"\
if [[ ! -e "$ARRISTO_AYAR/gosterge-kapali" ]] \&\& /usr/libexec/arristo-gosterge hazirla; then\
  export MANGOHUD=1 MANGOHUD_CONFIGFILE="$ARRISTO_AYAR/gosterge.conf"\
fi' "${STEAM}"
    bash -n "${STEAM}"
fi
grep -q arristo-gosterge "${STEAM}" || echo "::warning::UYARI: performans göstergesi Steam'e bağlanamadı"

command -v mangohud pkexec
python3 - <<'PY'
import sys
import xml.dom.minidom
sys.path.insert(0, "/usr/share/arristo/python")
import arristo_dns, arristo_oyun  # noqa: E401,F401
xml.dom.minidom.parse("/usr/share/polkit-1/actions/org.arristo.dns.policy")
for yol in ("/usr/bin/arristo-ayarlar", "/usr/libexec/arristo-oyun-izleyici", "/usr/libexec/arristo-dns-yardimci"):
    compile(open(yol, encoding="utf-8").read(), yol, "exec")
# Ayarlar'da boşa giden satır kalmasın
import importlib.machinery, importlib.util, pathlib  # noqa: E401
y = importlib.machinery.SourceFileLoader("ayarlar", "/usr/bin/arristo-ayarlar")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("ayarlar", y))
y.exec_module(m)
kcm = {p.stem for p in pathlib.Path("/usr/lib64/qt6/plugins/plasma/kcms").rglob("*.so")}
for b in m.BOLUMLER:
    for s in b[3]:
        if not isinstance(s, str) and s[3][0] == "systemsettings" and s[3][1] not in kcm:
            print("::warning::UYARI: Ayarlar sayfası bulunamadı:", s[3][1])
PY
