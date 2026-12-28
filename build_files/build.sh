#!/bin/bash
# Arristo'yu Bazzite'tan ayıran değişiklikler burada yapılır.
set -ouex pipefail

OS_RELEASE="${OS_RELEASE:-/usr/lib/os-release}"
KAYNAK="${KAYNAK:-/ctx/system_files}"
HEDEF="${HEDEF:-/}"
CTX="${CTX:-/ctx}"

# system_files içindeki dosyaları sisteme kopyala
cp -Rvf "${KAYNAK}/." "${HEDEF}"
# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir, garantiye al
chmod 0755 /usr/libexec/arristo-gorunum /usr/libexec/arristo-programlar

# os-release içindeki bir değeri değiştir, yoksa ekle
ayarla() {
    if grep -q "^$1=" "${OS_RELEASE}"; then
        sed -i "s|^$1=.*|$1=\"$2\"|" "${OS_RELEASE}"
    else
        echo "$1=\"$2\"" >> "${OS_RELEASE}"
    fi
}

### Ad
# ID satırına bilerek dokunmuyoruz: ISO ve güncelleme araçları ona bakıyor.
SURUM_NO="$(sed -n 's/^VERSION_ID=//p' "${OS_RELEASE}" | tr -d '"')"
ayarla NAME "Arristo"
ayarla PRETTY_NAME "Arristo"
ayarla DEFAULT_HOSTNAME "arristo"
ayarla BOOTLOADER_NAME "Arristo ${SURUM_NO}"
ayarla LOGO "arristo"
cat > /etc/xdg/kcm-about-distrorc <<'EOF'
[General]
LogoPath=/usr/share/pixmaps/arristo.png
Name=Arristo
Website=https://github.com/tberacan/arristo
Variant=Bazzite tabanlıdır
EOF

### Türkçe varsayılanlar (kullanıcı Ayarlar'dan değiştirebilir)
echo 'LANG=tr_TR.UTF-8' > /etc/locale.conf
echo 'KEYMAP=trq' > /etc/vconsole.conf
ln -sfn ../usr/share/zoneinfo/Europe/Istanbul /etc/localtime
mkdir -p /etc/xdg
cat > /etc/xdg/kxkbrc <<'EOF'
[Layout]
LayoutList=tr
Use=true
EOF
locale -a > /tmp/diller.txt
grep -qi '^tr_TR.utf' /tmp/diller.txt

### Bazzite'ın İngilizce pencereleri
rm -f /etc/skel/.config/autostart/bazzite-portal.desktop /etc/xdg/autostart/bazzite-announcement.desktop
# Programların Türkçe adları
turkce_ad() {
    local f="/usr/share/applications/$1"
    [[ -f "$f" ]] || { echo "yok: $1"; return 0; }
    sed -i '/^Name\[tr\]=/d;/^GenericName\[tr\]=/d' "$f"
    sed -i "0,/^Name=/s||Name[tr]=$2\nName=|" "$f"
}
gizle() {
    local f="/usr/share/applications/$1"
    [[ -f "$f" ]] || { echo "yok: $1"; return 0; }
    sed -i '/^NoDisplay=/d' "$f"
    sed -i '0,/^\[Desktop Entry\]/s||[Desktop Entry]\nNoDisplay=true|' "$f"
}
turkce_ad io.github.kolunmi.Bazaar.desktop "Mağaza"
gizle io.github.ublue_os.yafti_gtk.desktop
gizle bazzite-documentation.desktop
gizle discourse.desktop
gizle bbrew.desktop

### Giriş ekranı
if [[ -f /usr/lib/plasmalogin/defaults.conf ]]; then
    sed -i 's|^\(Image\|PreviewImage\)=.*|\1=file:///usr/share/wallpapers/Arristo/contents/images/3840x2160.jpg|' /usr/lib/plasmalogin/defaults.conf
    cat /usr/lib/plasmalogin/defaults.conf
fi

### Simgeler
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk-update-icon-cache -f /usr/share/icons/Arristo || true

### İlk açılışta tarayıcı
systemctl enable arristo-programlar.service

### Ekiplerin modülleri: build_files/moduller içindeki her dosya sırayla çalışır
for modul in "${CTX}"/moduller/*.sh; do
    [[ -f "${modul}" ]] || continue
    echo "== Modül: $(basename "${modul}")"
    CTX="${CTX}" bash "${modul}"
done

### Açılış ekranı: logo initramfs'in içinde olduğu için onu yeniden kurmak gerekiyor
install -Dm0644 "${CTX}/acilis/watermark.png" /usr/share/plymouth/themes/spinner/watermark.png
mapfile -t CEKIRDEK < <(find /usr/lib/modules -mindepth 2 -maxdepth 2 -name vmlinuz -printf '%h\n')
[[ ${#CEKIRDEK[@]} -eq 1 ]]
KVER="$(basename "${CEKIRDEK[0]}")"
DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "${KVER}" --reproducible --add fido2 --force "/usr/lib/modules/${KVER}/initramfs.img"
chmod 0600 "/usr/lib/modules/${KVER}/initramfs.img"

### Kontrol: bir şey eksikse derleme burada dursun
grep -q '^PRETTY_NAME="Arristo"$' "${OS_RELEASE}"
lsinitrd "/usr/lib/modules/${KVER}/initramfs.img" > /tmp/initramfs.txt
grep -q 'ostree-prepare-root' /tmp/initramfs.txt
grep -q 'plymouth/themes/spinner/watermark.png' /tmp/initramfs.txt
for f in /usr/bin/plasma-apply-lookandfeel /usr/share/plasma/plasmoids/org.kde.plasma.kickoff; do
    [[ -e "$f" ]] || echo "UYARI: $f bulunamadı"
done
for w in appmenu panelspacer digitalclock systemtray kickoff icontasks trash; do
    bulunan="$(find /usr/share/plasma/plasmoids /usr/lib64/qt6/plugins/plasma/applets -maxdepth 1 -name "*plasma*.${w}*" 2>/dev/null || true)"
    [[ -n "${bulunan}" ]] || echo "UYARI: ${w} parçası bulunamadı"
done
