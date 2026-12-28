# Arristo'nun tarifi

# Yardımcı dosyalar (son sisteme kopyalanmaz)
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY araclar/turkce_tarama.py /turkce/tarama.py

# Temel sistem: AMD ve Intel ekran kartları için Bazzite (KDE)
# NVIDIA sürümü ileride: ghcr.io/ublue-os/bazzite-nvidia-open:stable
FROM ghcr.io/ublue-os/bazzite:stable

# Bizim değişikliklerimiz
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /ctx/build.sh

# Son kontrol
RUN bootc container lint
