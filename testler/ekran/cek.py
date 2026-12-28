#!/usr/bin/python3
"""KWin'den bütün ekranın görüntüsünü alıp PNG yazar. Kullanım: cek.py dosya.png"""
import os
import sys

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib  # noqa: E402

oku, yaz = os.pipe()
veriyolu = Gio.bus_get_sync(Gio.BusType.SESSION)
fdler = Gio.UnixFDList.new()
no = fdler.append(yaz)
cevap, _ = veriyolu.call_with_unix_fd_list_sync(
    "org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2", "CaptureWorkspace",
    GLib.Variant("(a{sv}h)", ({"include-cursor": GLib.Variant("b", True)}, no)),
    None, Gio.DBusCallFlags.NONE, 20000, fdler, None)
os.close(yaz)
bilgi = cevap.unpack()[0]
with os.fdopen(oku, "rb") as f:
    ham = f.read()
en, boy, adim = bilgi["width"], bilgi["height"], bilgi["stride"]
rgb = bytearray(en * boy * 3)
for y in range(boy):
    s = ham[y * adim:y * adim + en * 4]
    rgb[y * en * 3:(y + 1) * en * 3:3] = s[2::4]
    rgb[y * en * 3 + 1:(y + 1) * en * 3:3] = s[1::4]
    rgb[y * en * 3 + 2:(y + 1) * en * 3:3] = s[0::4]
GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(rgb)), GdkPixbuf.Colorspace.RGB, False, 8, en, boy, en * 3
                                ).savev(sys.argv[1], "png", [], [])
print(sys.argv[1], en, boy)
