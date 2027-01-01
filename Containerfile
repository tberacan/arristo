# Arristo'nun tarifi

ARG TEMEL=ghcr.io/ublue-os/bazzite:stable

# Yardımcı dosyalar (son sisteme kopyalanmaz)
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files
COPY araclar/turkce_tarama.py /turkce/tarama.py

# Temel sistem: Bazzite (KDE). İki sürüm çıkar, build.yml ikisini de derler:
#   arristo         AMD ve Intel      ghcr.io/ublue-os/bazzite:stable
#   arristo-nvidia  GTX 16 ve RTX     ghcr.io/ublue-os/bazzite-nvidia-open:stable
FROM ${TEMEL} AS temel

# Ayrı aşama: Dolphin'in renk noktası eklentisi burada derlenir, derleme araçları sisteme girmez.
# Aynı temelden başladığı için Qt ve KDE sürümleri tutar. Derlenemezse uyarır ve boş çıkar.
FROM temel AS renk-noktasi
COPY kaynak/renk-noktasi /kaynak
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /kaynak/derle.sh /kaynak /cikti

# Sallayınca büyüyen imlecin hızlı hali, aynı yöntemle
FROM temel AS imlec
COPY kaynak/imlec /kaynak
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    bash /kaynak/derle.sh /kaynak /cikti

# Asıl sistem
FROM temel
ARG SURUM=0.0

# Bizim değişikliklerimiz
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=bind,from=renk-noktasi,source=/cikti,target=/renk-noktasi \
    --mount=type=bind,from=imlec,source=/cikti,target=/imlec \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    SURUM="${SURUM}" bash /ctx/build.sh

# Son kontrol
RUN bootc container lint
