#!/bin/bash
# Karşılama: ilk oturumda açılan pencere
set -euxo pipefail

chmod 0755 /usr/bin/arristo-karsilama
chmod 0644 /usr/share/applications/org.arristo.Karsilama.desktop \
    /etc/xdg/autostart/arristo-karsilama.desktop \
    /usr/share/arristo/python/arristo_karsilama.py
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
update-desktop-database /usr/share/applications || true

### Kontrol: bir şey eksikse derleme burada dursun
desktop-file-validate /usr/share/applications/org.arristo.Karsilama.desktop
desktop-file-validate /etc/xdg/autostart/arristo-karsilama.desktop
test -s /usr/share/icons/hicolor/scalable/apps/org.arristo.Karsilama.svg
command -v flatpak
test -s /etc/flatpak/remotes.d/flathub.flatpakrepo
test -x /usr/bin/arristo-mod
# Pencere kodu ve arka tarafı okunabiliyor mu, kartların simgeleri yerinde mi?
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/share/arristo/python python3 - <<'PY'
import ast
import os

import arristo_karsilama as k

ast.parse(open("/usr/bin/arristo-karsilama", encoding="utf-8").read())
eksik = [s for s in (*(p.simge for p in k.PROGRAMLAR), "steam")
         if not os.path.getsize(f"/usr/share/arristo/karsilama/{s}.svg")]
assert not eksik, eksik
PY

# Bunların eksikliği pencereyi bozmaz, yalnızca o seçenek çalışmaz
for komut in kreadconfig6 kwriteconfig6 busctl systemsettings; do
    command -v "${komut}" > /dev/null || echo "UYARI: ${komut} yok, karşılama bunu kullanamayacak"
done
test -f /usr/share/applications/steam.desktop || echo "UYARI: steam.desktop yok, karşılama Steam'i açamaz"
locale -a > /tmp/karsilama-diller.txt
grep -qi '^en_US.utf' /tmp/karsilama-diller.txt || echo "UYARI: en_US yok, karşılamada English seçilemez"
