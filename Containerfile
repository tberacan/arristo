# Arristo'nun tarifi

# Yardımcı dosyalar (son sisteme kopyalanmaz)
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY araclar/turkce_tarama.py /turkce/tarama.py

# Temel sistem: AMD ve Intel ekran kartları için Bazzite (KDE)
# NVIDIA sürümü ileride: ghcr.io/ublue-os/bazzite-nvidia-open:stable
FROM ghcr.io/ublue-os/bazzite:stable AS temel

# Ayrı aşama: Dolphin'in renk noktası eklentisi burada derlenir, derleme araçları sisteme girmez.
# Aynı temelden başladığı için Qt ve KDE sürümleri tutar. Derlenemezse uyarır ve boş çıkar.
FROM temel AS renk-noktasi
COPY kaynak/renk-noktasi /kaynak
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /kaynak/derle.sh /kaynak /cikti

# Asıl sistem
FROM temel

# Bizim değişikliklerimiz
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=bind,from=renk-noktasi,source=/cikti,target=/renk-noktasi \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /ctx/build.sh

# Son kontrol
RUN bootc container lint
