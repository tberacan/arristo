#!/bin/bash
# Arristo'yu Bazzite'tan ayıran değişiklikler burada yapılır.
set -ouex pipefail

OS_RELEASE="${OS_RELEASE:-/usr/lib/os-release}"
KAYNAK="${KAYNAK:-/ctx/system_files}"
HEDEF="${HEDEF:-/}"

# system_files içindeki dosyaları sisteme kopyala
cp -avf "${KAYNAK}/." "${HEDEF}"

# os-release içindeki bir değeri değiştir, yoksa ekle
ayarla() {
    if grep -q "^$1=" "${OS_RELEASE}"; then
        sed -i "s|^$1=.*|$1=\"$2\"|" "${OS_RELEASE}"
    else
        echo "$1=\"$2\"" >> "${OS_RELEASE}"
    fi
}

# Sistemin adı. ID satırına bilerek dokunmuyoruz: ISO ve güncelleme araçları ona bakıyor.
ayarla NAME "Arristo"
ayarla PRETTY_NAME "Arristo"
ayarla DEFAULT_HOSTNAME "arristo"

# Ad gerçekten değişti mi? Değişmediyse derleme burada dursun.
grep -q '^PRETTY_NAME="Arristo"$' "${OS_RELEASE}"
