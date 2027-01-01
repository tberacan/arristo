#!/bin/bash
# İmleç eklentisini derler: derle.sh KAYNAK CIKTI
# İsteğe bağlıdır. Derlenemezse çıktı boş kalır, sebep UYARI olarak yazılır ve 0 döner; KDE'nin imleci kalır.
# KWin'in içine yüklendiği için sürümü birebir tutmalı: tutmazsa hiç konmaz.
set -uo pipefail
export LC_ALL=C.UTF-8
KAYNAK="$1" CIKTI="$2" YAPI=/tmp/imlec-yapi
mkdir -p "${CIKTI}"

vazgec() {
    rm -rf "${CIKTI:?}"/*
    echo "::warning::UYARI: imleç eklentisi derlenmedi: $1"
    exit 0
}
surumler() { rpm -q --qf '%{NAME} %{EVR}\n' kwin-libs qt6-qtbase kf6-kconfig kf6-kcoreaddons libstdc++ | sort -u; }
kur() {
    dnf5 install -y --setopt=install_weak_deps=False "$@" cmake extra-cmake-modules gcc-c++ make \
        kwin-devel qt6-qtbase-devel qt6-qtbase-private-devel qt6-qtdeclarative-devel kf6-kconfig-devel kf6-kcoreaddons-devel \
        kf6-kwindowsystem-devel wayland-devel libepoxy-devel libdrm-devel vulkan-headers vulkan-loader-devel
}

onceki="$(surumler)" || vazgec "KWin paketi bulunamadı: ${onceki}"
echo "${onceki}"
dnf5 versionlock add 'qt6-*' 'kf6-*' 'kwin*' libstdc++ || echo "NOT: sürüm kilidi eklenemedi"
if ! kur; then
    dnf5 install -y fedora-repos-archive || vazgec "geliştirme paketleri kurulamadı"
    kur --enable-repo=updates-archive || vazgec "temeldeki KWin sürümüne uyan geliştirme paketi yok"
fi
[[ "${onceki}" == "$(surumler)" ]] || vazgec "paket kurulumu KDE sürümünü değiştirdi"
[[ "$(rpm -q --qf '%{EVR}' kwin-libs)" == "$(rpm -q --qf '%{EVR}' kwin-devel)" ]] || vazgec "KWin ve geliştirme paketi farklı sürümde"

cmake -S "${KAYNAK}" -B "${YAPI}" -DCMAKE_BUILD_TYPE=Release || vazgec "CMake hazırlığı başarısız"
cmake --build "${YAPI}" --parallel || vazgec "derleme hatası"
ldd -r "${YAPI}/arristo_imlec.so" 2>&1 | grep -E 'undefined symbol|not found' && vazgec "eksik bağlantı var"
install -m0755 "${YAPI}/arristo_imlec.so" "${CIKTI}/" || vazgec "çıktı kopyalanamadı"
strip --strip-unneeded "${CIKTI}/arristo_imlec.so" || true
echo "İmleç eklentisi hazır"
exit 0
