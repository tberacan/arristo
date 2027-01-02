"""Arristo pencerelerinin ortak görünümü."""
import os

# GTK kendi haline kalınca IBus'u seçebiliyor, o zaman KDE'nin ekran klavyesi (konsol modu) bu pencerelerde çıkmıyor
os.environ.setdefault("GTK_IM_MODULE", "wayland")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk  # noqa: E402

CSS = """
window, .background { background-color: #0d1218; color: #f1f2f3; }
headerbar { background-color: #080b0f; box-shadow: none; }
button.suggested-action { background-color: #1a77d9; color: #ffffff; }
button.suggested-action:hover { background-color: #2a86e6; }
progressbar > trough { background-color: #1c252e; }
progressbar > trough > progress { background-color: #1a77d9; }
.sidebar-pane, .sidebar-pane headerbar { background-color: #080b0f; }
.ikincil { color: #b9bfc6; }
.buyuk-baslik { font-size: 22px; font-weight: 600; }
"""


class Uygulama(Adw.Application):
    """Koyu temalı, Arristo renklerinde uygulama. pencere_ac() metodunu doldur."""

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        saglayici = Gtk.CssProvider()
        saglayici.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), saglayici, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def do_activate(self):
        pencere = self.get_active_window() or self.pencere_ac()
        pencere.present()

    def pencere_ac(self):
        raise NotImplementedError
