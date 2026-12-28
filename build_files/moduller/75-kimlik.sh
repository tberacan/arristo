#!/bin/bash
# Kimlik: kurulumda, açılışta, girişte ve kapanışta yalnızca Arristo adı ve logosu görünsün.
# Hazır dosyalar değişmişse o adım atlanır ve kayda UYARI düşer, derleme durmaz.
set -euo pipefail

CTX="${CTX:-/ctx}"
KOK="${KOK:-}"
TEMALAR="${KOK}/usr/share/plymouth/themes"
VARSAYILAN="${KOK}/usr/share/plymouth/plymouthd.defaults"

python3 "${CTX}/kimlik/kimlik.py" "${KOK:-/}" || echo "UYARI: kimlik.py yarıda kaldı, bazı adlar değişmedi"

### Açılış ekranı (Plymouth)
# Resmi biz çizdik. Klavye düzeni adları gibi eksik parçalar sistemin kendi temasından gelir.
if [[ -s "${TEMALAR}/arristo/arristo.plymouth" && -f "${VARSAYILAN}" ]] &&
    compgen -G "${KOK}/usr/lib*/plymouth/two-step.so" > /dev/null; then
    if [[ -f "${TEMALAR}/spinner/keymap-render.png" ]]; then
        cp "${TEMALAR}/spinner/keymap-render.png" "${TEMALAR}/arristo/"
    else
        echo "UYARI: keymap-render.png yok, disk parolası ekranında klavye düzeni yazmaz"
    fi
    if grep -q '^Theme=' "${VARSAYILAN}"; then
        sed -i 's/^Theme=.*/Theme=arristo/' "${VARSAYILAN}"
    else
        printf '[Daemon]\nTheme=arristo\n' >> "${VARSAYILAN}"
    fi
    # /etc içindeki ayar öncelikli, orada başka tema seçiliyse kaldır
    if [[ -f "${KOK}/etc/plymouth/plymouthd.conf" ]]; then
        sed -i '/^[[:space:]]*Theme[[:space:]]*=/d' "${KOK}/etc/plymouth/plymouthd.conf"
    fi
    if [[ -z "${KOK}" && "$(plymouth-set-default-theme)" != arristo ]]; then
        echo "UYARI: açılış teması seçilemedi: $(plymouth-set-default-theme)"
    fi
else
    echo "UYARI: Arristo açılış teması kurulamadı, hazır tema kullanılacak"
fi
# Yedek: bir gün hazır temaya dönülürse onda da bizim logomuz olsun
[[ ! -d "${TEMALAR}/spinner" ]] || install -m0644 "${CTX}/acilis/watermark.png" "${TEMALAR}/spinner/watermark.png"

### Açılış menüsü (GRUB)
chmod 0755 "${KOK}/usr/libexec/arristo-onyukleyici"
for f in custom.cfg theme.txt logo.png yazi16.pf2 yazi22.pf2 secili_{w,c,e}.png; do
    [[ -s "${KOK}/usr/share/arristo/grub/$f" ]] || { echo "HATA: grub/$f yok"; exit 1; }
done
[[ -f "${KOK}/usr/share/locale/tr/LC_MESSAGES/grub.mo" ]] || echo "UYARI: GRUB'un Türkçe çevirisi yok"
if [[ -z "${KOK}" ]]; then
    systemctl enable arristo-onyukleyici.service
    gtk-update-icon-cache -f /usr/share/icons/hicolor || true
fi
[[ -f "${KOK}/usr/lib/systemd/system/ostree-finalize-staged.service" ]] ||
    echo "UYARI: ostree-finalize-staged.service yok, menüdeki adlar bir açılış geç düzelir"
