#!/bin/bash
# Açılış ve kapanış sesi
set -euxo pipefail

SES=/usr/libexec/arristo-ses
SESLER=/usr/share/sounds/arristo/stereo

# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir
chmod 0755 "${SES}"

### Plasma'nın kendi oturum açma ve kapatma sesleri kapansın, iki ses üst üste binmesin
# Yalnız ses çıkarılır. Kullanıcı Ayarlar'dan yine açabilir.
OLAYLAR=/usr/share/knotifications6/plasma_workspace.notifyrc
if [[ -f "${OLAYLAR}" ]]; then
    python3 - "${OLAYLAR}" <<'PY'
import sys
from pathlib import Path

dosya = Path(sys.argv[1])
bolum, satirlar = "", dosya.read_text(encoding="utf-8").split("\n")
for i, satir in enumerate(satirlar):
    if satir.startswith("["):
        bolum = satir.strip()
    elif bolum in ("[Event/startkde]", "[Event/exitkde]") and satir.partition("=")[0].strip() == "Action":
        isler = [x for x in satir.partition("=")[2].strip().split("|") if x and x != "Sound"]
        satirlar[i] = "Action=" + "|".join(isler)
        print(f"{bolum} {satir} -> {satirlar[i]}")
dosya.write_text("\n".join(satirlar), encoding="utf-8")
PY
else
    echo "UYARI: ${OLAYLAR} yok, Plasma'nın oturum sesleri denetlenemedi"
fi

### Hizmetler: masaüstü görününce açılış sesi, arkasından kapanma bekçisi
# Hiçbir hizmet bunları beklemez, açılışı yavaşlatmazlar
systemctl --global enable arristo-acilis-sesi.service arristo-kapanis-sesi.service

### Kontrol
for ses in acilis kapanis; do
    [[ "$(head -c 4 "${SESLER}/${ses}.oga")" == OggS ]]
done
[[ -s /usr/share/sounds/arristo/LISANS.txt && -s /usr/lib/tmpfiles.d/arristo-ses.conf ]]
[[ "$(HOME=/tmp/ses-deneme XDG_CONFIG_HOME=/tmp/ses-deneme "${SES}" durum)" == enable ]]
python3 -c 'from gi.repository import Gio, GLib'
# Bunlar yoksa ses çalmaz ama açılış ve kapanış bozulmaz
for komut in pw-play wpctl; do
    command -v "${komut}" > /dev/null || echo "UYARI: ${komut} yok, açılış ve kapanış sesi çalmayacak"
done
