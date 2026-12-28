#!/bin/bash
# Açılış dosyasını (initramfs) Arristo'nun açılış ekranıyla yeniden kurar.
# Yöntem: bazzite/build_files/build-initramfs.sh
#
# Bozuk bir initramfs bilgisayarı açılmaz yapar. Bu yüzden yenisi yanına kurulur, içi denetlenir
# ve ancak sağlamsa yerine geçer. Sağlam değilse Bazzite'ınki kalır: sistem yine açılır,
# yalnızca açılış ekranında eski logo görünür. Kayıtta "UYARI: initramfs" diye aranabilir.
set -euo pipefail

KOK="${KOK:-}"
TEMA="${TEMA:-arristo}"
MODULLER="${KOK}/usr/lib/modules"
OS_RELEASE="${KOK}/usr/lib/os-release"
# Asıl dosyada varsa yenisinde de olması şart olanlar (dracut modülleri)
SART=(ostree systemd systemd-initrd plymouth drm kernel-modules rootfs-block fs-lib crypt dm btrfs lvm mdraid fido2 base)

vazgec() {
    echo "UYARI: initramfs yenilenmedi, eskisi kaldı: $*"
    echo "::warning::Açılış ekranında eski logo kalacak: $*"
    exit 0
}

mapfile -t cekirdek < <(find "${MODULLER}" -mindepth 2 -maxdepth 2 -name vmlinuz -printf '%h\n')
[[ ${#cekirdek[@]} -eq 1 ]] || vazgec "${#cekirdek[@]} çekirdek var"
KVER="$(basename "${cekirdek[0]}")"
ASIL="${MODULLER}/${KVER}/initramfs.img"
YENI="${MODULLER}/${KVER}/.initramfs-yeni.img"
IS="$(mktemp -d)"

# Sürüm numaraları initramfs'e girmesin: girerse her gün değişir ve her güncellemede
# yüzlerce MB boş yere yeniden iner.
cp -p "${OS_RELEASE}" "${IS}/os-release"
trap 'cat "${IS}/os-release" > "${OS_RELEASE}"; rm -rf "${IS}" "${YENI}"' EXIT
sed -Ei '/^((OSTREE_)?(IMAGE_)?VERSION|BUILD_ID|BOOTLOADER_NAME|IMAGE_ID)=/d' "${OS_RELEASE}"

DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "${KVER}" --reproducible --add fido2 --force "${YENI}" ||
    vazgec "dracut hata verdi"

### Denetim
icerik() { lsinitrd "$1" > "$2" 2>/dev/null; }
modul_listesi() { awk '/^dracut modules:/ { ic = 1; next } /^=+$/ { if (ic) exit } ic' "$1" | sort -u; }

[[ -s "${YENI}" ]] || vazgec "dosya boş"
icerik "${YENI}" "${IS}/yeni.txt" || vazgec "içi okunamıyor"
for iz in ostree-prepare-root lib/systemd/systemd "lib/modules/${KVER}/modules.dep" \
    plymouth/two-step.so usr/share/plymouth/plymouthd.defaults \
    "plymouth/themes/${TEMA}/${TEMA}.plymouth" "plymouth/themes/${TEMA}/watermark.png" \
    "plymouth/themes/${TEMA}/throbber-0001.png"; do
    grep -qF "${iz}" "${IS}/yeni.txt" || vazgec "${iz} yok"
done
modul_listesi "${IS}/yeni.txt" > "${IS}/yeni-modul.txt"
[[ -s "${IS}/yeni-modul.txt" ]] || vazgec "modül listesi okunamadı"

if [[ -s "${ASIL}" ]]; then
    icerik "${ASIL}" "${IS}/asil.txt" || vazgec "eskisinin içi okunamıyor"
    modul_listesi "${IS}/asil.txt" > "${IS}/asil-modul.txt"
    eksik="$(comm -23 "${IS}/asil-modul.txt" "${IS}/yeni-modul.txt")"
    for m in "${SART[@]}"; do
        ! grep -qxF "${m}" <<< "${eksik}" || vazgec "${m} modülü eksik"
    done
    [[ -z "${eksik}" ]] || echo "UYARI: initramfs içinde artık olmayan modüller: ${eksik//$'\n'/ }"
    eski_boy="$(stat -c %s "${ASIL}")"
    yeni_boy="$(stat -c %s "${YENI}")"
    echo "initramfs: ${eski_boy} bayttı, ${yeni_boy} bayt oldu"
    ((yeni_boy * 2 >= eski_boy && yeni_boy <= eski_boy * 2)) || vazgec "boyutu çok farklı"
fi

chmod 0600 "${YENI}"
mv -f "${YENI}" "${ASIL}"
echo "initramfs yenilendi: ${KVER}, tema ${TEMA}"
