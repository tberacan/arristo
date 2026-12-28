#!/bin/bash
# Konteynerin içinde, deneme kullanıcısı olarak: gerçek Plasma oturumunu sanal ekranda açar ve gezer.
set -u
export XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
export HOME=/var/home/deneme LANG=tr_TR.UTF-8 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE XDG_SEAT=
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 LIBGL_ALWAYS_SOFTWARE=1
if ls /dev/dri/renderD* >/dev/null 2>&1; then export KWIN_COMPOSE=O2; else export KWIN_COMPOSE=Q; fi
echo "Çizim: $KWIN_COMPOSE"
CIKTI=/cikti
cek() { sleep "${2:-3}"; timeout 40 python3 /test/ekran/cek.py "$CIKTI/$1.png" || echo "EKRAN ALINAMADI: $1"; }

mkdir -p ~/.config/systemd/user/plasma-kwin_wayland.service.d
cat > ~/.config/systemd/user/plasma-kwin_wayland.service.d/sanal.conf <<'K'
[Service]
ExecStart=
ExecStart=/usr/bin/kwin_wayland_wrapper --virtual --width 1600 --height 900 --xwayland
K
printf '[Daemon]\nAutolock=false\nLockOnResume=false\n' > ~/.config/kscreenlockerrc
systemctl --user daemon-reload
systemctl --user import-environment KWIN_SCREENSHOT_NO_PERMISSION_CHECKS KWIN_WAYLAND_NO_PERMISSION_CHECKS LIBGL_ALWAYS_SOFTWARE KWIN_COMPOSE LANG
nohup startplasma-wayland > "$CIKTI/startplasma.log" 2>&1 &
for _ in {1..90}; do busctl --user status org.kde.plasmashell >/dev/null 2>&1 && break; sleep 1; done
sleep 3
while IFS= read -r satir; do export "${satir?}"; done < <(systemctl --user show-environment | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XAUTHORITY|QT_|GTK_|XCURSOR)' | grep -v '\$')
echo "Ekran: ${WAYLAND_DISPLAY:-yok} ${DISPLAY:-yok}"; ls /run/user/1000
cek 01-ilk-acilis 8
cek 02-gorunum-sonrasi 45
if [[ -x /test/ekran/adimlar.sh ]]; then . /test/ekran/adimlar.sh; fi
ls -R ~/.config/arristo ~/.local/state 2>/dev/null > "$CIKTI/ayarlar.txt"
cp ~/.config/plasma-org.kde.plasma.desktop-appletsrc "$CIKTI/" 2>/dev/null
journalctl --user --no-pager -b > "$CIKTI/oturum.log" 2>&1
