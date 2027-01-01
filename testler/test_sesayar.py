"""Ses Geçişi: cihaz seçimi ve ayar dosyası."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_ses as s  # noqa: E402
import arristo_sesayar as a  # noqa: E402
from arristo_sesgecis import CIKIS, GIRIS  # noqa: E402

HDMI = "alsa_output.pci-0000_26_00.1.hdmi-stereo"


def cihazlar(**hdmi):
    return [s.Cihaz("kart", "Kulaklık girişi", CIKIS), s.Cihaz(hdmi.get("ad", HDMI), "LG TV", CIKIS, hdmi=True, bagli=hdmi.get("bagli", True)),
            s.Cihaz("h-out", "Legion", CIKIS, "17ef:a093"), s.Cihaz("h-in", "Legion", GIRIS, "17ef:a093"),
            s.Cihaz("web", "Webcam", GIRIS, "046d:0001")]


class Cihazlar(unittest.TestCase):
    def test_listeler(self):
        self.assertEqual(s.kulakliklar(cihazlar()), [("usb:17ef:a093", "Legion")])
        self.assertEqual([x for _, x in s.ekranlar(cihazlar())], ["LG TV", "Kulaklık girişi"])
        self.assertEqual([x for _, x in s.ekranlar(cihazlar(bagli=False))], ["Kulaklık girişi"])

    def test_secim(self):
        c = cihazlar()
        self.assertEqual(s.sec(c, GIRIS, "usb:17ef:a093").ad, "h-in")
        self.assertIsNone(s.sec(c, GIRIS, ""))
        self.assertIsNone(s.sec(cihazlar(bagli=False), CIKIS, "ad:" + HDMI), "kapalı ekran yok sayılır")
        baska = cihazlar(ad=HDMI + "-extra1")
        self.assertEqual(s.sec(baska, CIKIS, "ad:" + HDMI).ad, HDMI + "-extra1", "ekran başka girişe takılmış")
        self.assertIsNone(s.sec(cihazlar(ad="alsa_output.pci-0000_30_00.1.hdmi-stereo"), CIKIS, "ad:" + HDMI))


class AyarDosyasi(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        k = Path(t.name) / "arristo"
        for ad, yol in (("KLASOR", k), ("DOSYA", k / "s.json"), ("ACIK", k / "acik")):
            p = mock.patch.object(a, ad, yol)
            p.start()
            self.addCleanup(p.stop)

    def test_yaz_oku_bozuk(self):
        self.assertEqual(a.oku(), a.VARSAYILAN)
        a.yaz(a.VARSAYILAN | {"kulaklik": "usb:1:2", "geri_sayim": 30})
        self.assertEqual((a.oku()["kulaklik"], a.oku()["geri_sayim"]), ("usb:1:2", 30))
        self.assertEqual(os.listdir(a.KLASOR), ["s.json"], "geçici dosya kalmaz")
        a.DOSYA.write_text('{"geri_sayim": 7, "otomatik": "evet", "gosterge": false')
        self.assertEqual(a.oku(), a.VARSAYILAN)
        a.DOSYA.write_text('{"geri_sayim": 7, "otomatik": "evet", "gosterge": false}')
        self.assertEqual(a.oku(), a.VARSAYILAN | {"gosterge": False})

    def test_varsayilan_kapali(self):
        self.assertFalse(a.acik_mi())
        with mock.patch.object(a.subprocess, "run") as kos:
            a.ac(True)
            self.assertTrue(a.acik_mi())
            a.ac(False)
        self.assertFalse(a.acik_mi())
        self.assertEqual([c.args[0][2] for c in kos.call_args_list], ["restart", "stop"])


if __name__ == "__main__":
    unittest.main()
