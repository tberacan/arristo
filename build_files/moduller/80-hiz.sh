#!/bin/bash
# Hız: ilk açılışta yeniden başlatmayı ve giriş ekranından önceki boş beklemeleri kaldırır.
# Bazzite dosyaları değişmişse o adım atlanır ve kayda UYARI düşer, derleme durmaz.
set -euo pipefail

KOK="${KOK:-}"
BIRIM="${KOK}/usr/lib/systemd/system"
KURULUM="${KOK}/usr/libexec/bazzite-hardware-setup"
IWD="${KOK}/usr/libexec/bazzite-iwd-migration"

### İlk açılış: gereken çekirdek ayarı imajla gelir (usr/lib/bootc/kargs.d/20-arristo-hiz.toml)
[[ -s "${KOK}/usr/lib/bootc/kargs.d/20-arristo-hiz.toml" ]] || { echo "HATA: 20-arristo-hiz.toml yok"; exit 1; }
# shellcheck disable=SC2016  # aranan yazı Bazzite'ın betiğinden, açılmayacak
grep -qF 'if [[ ! $KARGS =~ "disable_ertm" ]]' "${KURULUM}" 2>/dev/null ||
    echo "UYARI: bazzite-hardware-setup değişmiş, ilk açılış yeniden başlatabilir"

### Her açılış: iwd geçişi yalnızca yapacak işi varsa çalışsın
# Boş yere de çalışıp systemd'yi baştan yüklüyor, ağ ve giriş ekranı 0,8 sn onu bekliyordu.
# Betikte tanımadığımız bir satır varsa dokunmayız, yoksa Bazzite'ın yeni işini atlayabiliriz.
bilinen='systemctl unmask wpa_supplicant.service
if [ -f /etc/NetworkManager/conf.d/99-valve-wifi-backend.conf ]; then
rm -f /etc/NetworkManager/conf.d/99-valve-wifi-backend.conf
if [ -f /etc/NetworkManager/conf.d/iwd.conf ]; then
rm -f /etc/NetworkManager/conf.d/iwd.conf
fi'
yabanci=dosya-yok
if [[ -s "${IWD}" ]]; then
    yabanci="$(sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; /^(#|$)/d' "${IWD}" | grep -vxF -- "${bilinen}" || true)"
fi
if [[ -z "${yabanci}" && -f "${BIRIM}/bazzite-iwd-migration.service" ]]; then
    mkdir -p "${BIRIM}/bazzite-iwd-migration.service.d"
    # "|": üçünden biri varsa çalış
    printf '%s\n' '[Unit]' \
        'ConditionPathIsSymbolicLink=|/etc/systemd/system/wpa_supplicant.service' \
        'ConditionPathExists=|/etc/NetworkManager/conf.d/99-valve-wifi-backend.conf' \
        'ConditionPathExists=|/etc/NetworkManager/conf.d/iwd.conf' \
        > "${BIRIM}/bazzite-iwd-migration.service.d/10-arristo-hiz.conf"
else
    echo "UYARI: bazzite-iwd-migration değişmiş, her açılışta çalışmaya devam edecek"
fi

### Her açılış: giriş ekranı tuned'u beklemesin
# Giriş ekranı donanım kurulumunu, o da tuned'u bekliyor. Kurulumun işi yoksa bu bekleme boş.
# İşi varsa beklemek şart: ikisi aynı anda rpm-ostree kullanırsa kurulum yarıda kalabilir.
# Bu yüzden bekleme servisten betiğin içine, "yapacak iş yok" çıkışından sonrasına taşınır.
servis="${BIRIM}/bazzite-hardware-setup.service"
onsoz="$(sed '/^# GLOBAL$/,$d' "${KURULUM}" 2>/dev/null || true)"
if grep -q 'ARRISTO-HIZ' "${KURULUM}" 2>/dev/null; then
    echo "Donanım kurulumu zaten düzenlenmiş"
elif [[ "$(grep -cx '# GLOBAL' "${KURULUM}" 2>/dev/null)" == 1 ]] &&
    [[ "${onsoz}" == *'Hardware setup already ran'* && "${onsoz}" != *tuned* && "${onsoz}" != *rpm-ostree* ]] &&
    grep -qE '^After=(.* )?tuned\.service( |$)' "${servis}" 2>/dev/null; then
    sed -i '/^# GLOBAL$/i\
# ARRISTO-HIZ: yapacak iş var, tuned rpm-ostree ile işini bitirsin\
if systemctl is-enabled --quiet tuned.service; then timeout 60 systemctl start tuned.service || true; fi\
' "${KURULUM}"
    sed -Ei '/^After=/{s/(=| )tuned\.service( |$)/\1/; s/ +$//}' "${servis}"
    bash -n "${KURULUM}"
    cat "${servis}"
else
    echo "UYARI: bazzite-hardware-setup değişmiş, giriş ekranı tuned'u beklemeye devam edecek"
fi
