#!/bin/bash
# Ses Geçişi: kablosuz kulaklık açılınca ses ona geçer. Hizmet herkeste kurulu, yalnız açan kullanıcıda çalışır.
set -euxo pipefail
chmod 0755 /usr/libexec/arristo-ses-gecisi /usr/libexec/arristo-ses-ayarlari
systemctl --global enable arristo-ses-gecisi.service
# Ses kitaplığı ve Python bağı gerçekten yükleniyor mu?
python3 -c 'import sys; sys.path.insert(0, "/usr/share/arristo/python"); import arristo_ses; arristo_ses._kitaplik()'
command -v pacat
