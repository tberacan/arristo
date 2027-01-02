#!/bin/bash
# Tek düğmeli güncelleyici: org.arristo.Guncelleme
set -euxo pipefail

UYGULAMALAR=/usr/share/applications
YARDIMCI=/usr/libexec/arristo-guncelleme-yardimci
KURAL=/usr/share/polkit-1/actions/org.arristo.guncelleme.policy

# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir
chmod 0755 /usr/bin/arristo-guncelleme "${YARDIMCI}"
chmod 0644 "${KURAL}" "${UYGULAMALAR}/org.arristo.Guncelleme.desktop" \
    /usr/share/arristo/python/arristo_guncelleme.py

# Bazzite'ın kendi güncelleyicisi menüde ikinci kez görünmesin (program silinmez)
for f in "${UYGULAMALAR}"/*.desktop; do
    [[ -f "$f" && "$(basename "$f")" != org.arristo.* ]] || continue
    if [[ "$(basename "$f")" == system-update.desktop ]] ||
        grep -Eq '^Exec=.*(bazzite-updater|uupd|ujust update|ublue-update)' "$f"; then
        sed -i '/^NoDisplay=/d' "$f"
        sed -i '0,/^\[Desktop Entry\]/s||[Desktop Entry]\nNoDisplay=true|' "$f"
        echo "Gizlendi: $f"
    fi
done

# Geri dönülen sürüm gece yeniden kurulmasın: uupd çalışmadan önce yardımcıya sorulur,
# gerekirse uupd'ye "sisteme dokunma" seçeneği verilir. Asıl komut uupd'nin kendi dosyasından alınır.
UUPD=/usr/lib/systemd/system/uupd.service
uupd_komutu="$(sed -n 's/^ExecStart=//p' "${UUPD}" || true)"
if [[ "${uupd_komutu}" == /usr/bin/uupd* && "${uupd_komutu}" != *$'\n'* ]] &&
    [[ "$(uupd --help 2>&1)" == *--disable-module-system* ]]; then
    mkdir -p "${UUPD}.d"
    # shellcheck disable=SC2016  # değişkeni systemd açacak
    printf '%s\n' '[Service]' \
        "ExecStartPre=-${YARDIMCI} otomatik" \
        'EnvironmentFile=-/run/arristo/uupd.env' \
        'ExecStart=' \
        "ExecStart=${uupd_komutu}"' $ARRISTO_UUPD' > "${UUPD}.d/10-arristo.conf"
    cat "${UUPD}.d/10-arristo.conf"
    systemd-analyze verify "${UUPD}" || echo "UYARI: uupd.service denetlenemedi"
else
    echo "UYARI: uupd beklenenden farklı, geri dönülen sürüm gece yeniden kurulabilir"
fi

# Ne zaman bakılacağına ve indirileceğine arristo-guncelleme-bak karar verir, uupd'yi de o çalıştırır
chmod 0755 /usr/libexec/arristo-guncelleme-haber
systemctl disable uupd.timer
systemctl enable arristo-guncelleme-bak.timer
systemctl --global enable arristo-guncelleme-haber.path arristo-guncelleme-haber.service
systemctl cat uupd.service >/dev/null
[[ "$(bootc upgrade --help)" == *--download-only* ]]

# Bunlar olmadan güncelleyici çalışmaz, derleme burada dursun
for f in /usr/bin/bootc /usr/bin/pkexec /usr/bin/arristo-guncelleme "${YARDIMCI}"; do
    [[ -x "$f" ]]
done
python3 - "${KURAL}" "${YARDIMCI}" /usr/bin/arristo-guncelleme \
    /usr/share/arristo/python/arristo_guncelleme.py <<'PY'
import sys
import xml.dom.minidom
xml.dom.minidom.parse(sys.argv[1])
for yol in sys.argv[2:]:
    with open(yol, encoding="utf-8") as f:
        compile(f.read(), yol, "exec")
PY
[[ "$(bootc upgrade --help)" == *--check* ]]
[[ -f /usr/share/icons/hicolor/scalable/apps/org.arristo.Guncelleme.svg ]]

# Bunlar eksikse güncelleyici yine çalışır, sadece uyar
[[ -x /usr/bin/flatpak ]] || echo "UYARI: flatpak yok, yalnızca sistem güncellenir"
[[ -x /usr/bin/systemd-inhibit ]] || echo "UYARI: systemd-inhibit yok, bilgisayar güncellerken uyuyabilir"
if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "${UYGULAMALAR}/org.arristo.Guncelleme.desktop" || echo "UYARI: menü kaydını kontrol et"
fi
