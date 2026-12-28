#!/bin/bash
# Arristo pencerelerinin ortak ihtiyaçları
set -euxo pipefail
dnf5 install -y python3-gobject gtk4 libadwaita
python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Adw"
