#!/usr/bin/python3
"""Sanal oyun kolu: /run/kol borusuna yazılan komutları yapar. "BTN_SOUTH", "ABS_HAT0Y 1", "ABS_X 30000 0.8" """
import os
import time

from evdev import AbsInfo, UInput, ecodes as e

cubuk, tetik, yon = AbsInfo(0, -32768, 32767, 16, 128, 0), AbsInfo(0, 0, 255, 0, 0, 0), AbsInfo(0, -1, 1, 0, 0, 0)
kol = UInput({e.EV_KEY: [e.BTN_SOUTH, e.BTN_EAST, e.BTN_NORTH, e.BTN_WEST, e.BTN_TL, e.BTN_TR, e.BTN_SELECT, e.BTN_START, e.BTN_MODE, e.BTN_THUMBL, e.BTN_THUMBR],
              e.EV_ABS: [(e.ABS_X, cubuk), (e.ABS_Y, cubuk), (e.ABS_RX, cubuk), (e.ABS_RY, cubuk), (e.ABS_Z, tetik), (e.ABS_RZ, tetik),
                         (e.ABS_HAT0X, yon), (e.ABS_HAT0Y, yon)]},
             name="Microsoft X-Box 360 pad", vendor=0x045E, product=0x028E, version=0x110)
os.path.exists("/run/kol") or os.mkfifo("/run/kol")
os.chmod("/run/kol", 0o666)
while True:
    with open("/run/kol") as f:
        for satir in f:
            ad, *ek = satir.split()
            kod, deger, sure = e.ecodes[ad], int(ek[0]) if ek else 1, float(ek[1]) if len(ek) > 1 else .08
            tur = e.EV_ABS if ad.startswith("ABS") else e.EV_KEY
            for d in (deger, 0):
                kol.write(tur, kod, d)
                kol.syn()
                time.sleep(sure if d else .15)
