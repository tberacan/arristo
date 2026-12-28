#!/bin/bash
# Renk noktası eklentisini derler: derle.sh KAYNAK CIKTI
# Bu isteğe bağlı bir parçadır. Derlenemezse çıktı klasörü boş kalır, sebep UYARI olarak
# yazılır ve 0 döner; işletim sisteminin kendisi yine çıkar.
set -uo pipefail
export LC_ALL=C.UTF-8

KAYNAK="$1"
CIKTI="$2"
YAPI=/tmp/renk-yapi
KITAPLIK="${KITAPLIK:-/usr/lib64}"

mkdir -p "${CIKTI}"

vazgec() {
    rm -rf "${CIKTI:?}"/*
    echo "::warning::UYARI: renk noktası eklentisi derlenmedi: $1"
    exit 0
}

# Eklentinin bağlandığı kitaplıkların paket sürümleri
surumler() {
    rpm -qf --qf '%{NAME} %{EVR}\n' \
        "${KITAPLIK}"/libQt6{Core,DBus}.so.6 "${KITAPLIK}/libKF6KIOCore.so.6" "${KITAPLIK}/libstdc++.so.6" | sort -u
}

kur() {
    dnf5 install -y --setopt=install_weak_deps=False "$@" \
        cmake extra-cmake-modules gcc-c++ make qt6-qtbase-devel kf6-kio-devel
}

onceki="$(surumler)" || vazgec "Qt ya da KIO kitaplığı bu temelde bulunamadı"
echo "Temeldeki sürümler:"
echo "${onceki}"

# Kurulu Qt ve KDE sürümleri değişmesin, -devel paketleri onlara uysun
dnf5 versionlock add 'qt6-*' 'kf6-*' libstdc++ || echo "NOT: sürüm kilidi eklenemedi, sonda yine de denetlenecek"

if ! kur; then
    # Fedora'nın güncel deposu sadece son sürümü tutar. Temel biraz eskiyse uyan paket arşivdedir.
    echo "NOT: uyan paketler güncel depoda yok, arşiv deposu deneniyor"
    dnf5 install -y fedora-repos-archive || vazgec "geliştirme paketleri kurulamadı (arşiv deposu da yok)"
    kur --enable-repo=updates-archive || vazgec "temeldeki Qt/KDE sürümüne uyan geliştirme paketi yok"
fi

sonraki="$(surumler)" || vazgec "paket kurulumundan sonra sürümler okunamadı"
[[ "${onceki}" == "${sonraki}" ]] ||
    vazgec "paket kurulumu Qt/KDE sürümünü değiştirdi, temelle uyuşmaz. Önce: ${onceki//$'\n'/, } Sonra: ${sonraki//$'\n'/, }"

qt="$(rpm -qf --qf '%{EVR}' "${KITAPLIK}/libQt6Core.so.6")"
qt_devel="$(rpm -q --qf '%{EVR}' qt6-qtbase-devel)"
kio="$(rpm -qf --qf '%{EVR}' "${KITAPLIK}/libKF6KIOCore.so.6")"
kio_devel="$(rpm -q --qf '%{EVR}' kf6-kio-devel)"
[[ "${qt}" == "${qt_devel}" && "${kio}" == "${kio_devel}" ]] ||
    vazgec "sürümler tutmuyor: Qt ${qt} / devel ${qt_devel}, KIO ${kio} / devel ${kio_devel}"

cmake -S "${KAYNAK}" -B "${YAPI}" -DCMAKE_BUILD_TYPE=Release || vazgec "CMake hazırlığı başarısız"
cmake --build "${YAPI}" --parallel || vazgec "derleme hatası"

"${YAPI}/arristo-renk-dene" "${YAPI}/arristo_renk_noktasi.so" /usr || vazgec "eklenti derlendi ama yüklenemedi"

install -m0755 "${YAPI}/arristo_renk_noktasi.so" "${YAPI}/arristo-renk-dene" "${CIKTI}/" || vazgec "çıktı kopyalanamadı"
strip --strip-unneeded "${CIKTI}/arristo_renk_noktasi.so" || true
echo "Renk noktası eklentisi hazır (Qt ${qt}, KIO ${kio})"
exit 0
