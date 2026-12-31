import array
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_olcum as o  # noqa: E402


def s(dolu_dilim, dolu, tepe, dilim=100):
    return {"ornek": 240000, "dolu": dolu, "tepe": tepe, "dilim": dilim, "dolu_dilim": dolu_dilim}


class Olcum(unittest.TestCase):
    def test_eksi_sifir_sinyal_degil(self):
        self.assertEqual(o.say(array.array("f", [0.0, -0.0, 0.0]).tobytes()), (3, 0, 0.0))
        self.assertEqual(o.say(array.array("f", [0.0, -0.5]).tobytes() + b"x"), (2, 1, 0.5))

    def test_mikrofon_listesi(self):
        def k(ad, **oz): return {"name": ad, "description": ad.upper(), "properties": {a.replace("_", "."): d for a, d in oz.items()}}
        liste = o.mikrofonlar(json.dumps([
            k("hdmi.monitor", device_class="monitor"), k("webcam", device_vendor_id="0x046d", device_product_id="0x1"),
            k("h410", device_vendor_id="0x17ef", device_product_id="0xa093")]))
        self.assertEqual([m["ad"] for m in liste], ["h410", "webcam"])
        self.assertTrue(liste[0]["h410"])

    def test_hukum(self):
        acik, sifir, hisirti = s(100, 230000, .2), s(0, 0, 0.0), s(100, 200000, .0001)
        self.assertIn("çalışıyor", o.hukum([acik, sifir, acik, sifir])[0])
        self.assertIn("ayırt ediliyor", o.hukum([acik, hisirti, acik, hisirti])[0])
        self.assertIn("çıkmadı", o.hukum([acik, acik, acik, sifir])[0])
        self.assertIn("veri gelmedi", o.hukum([acik, sifir, acik, s(0, 0, 0.0, 0)])[0])
        self.assertIn("✗", o.rapor({"aciklama": "x", "usb": ("a", "b"), "bicim": ""}, [acik, acik, acik, sifir]))


if __name__ == "__main__":
    unittest.main()
