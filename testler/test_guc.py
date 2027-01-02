"""Oyun bu bilgisayarda nasıl çalışır: kart tanıma ve karşılaştırma."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_guc as g  # noqa: E402

EN_AZ = ("<strong>Minimum:</strong><br><ul class=\"bb_ul\"><li><strong>OS:</strong> 64-bit Windows 10<br></li><li><strong>Memory:</strong> 12 GB RAM<br></li>"
         "<li><strong>Graphics:</strong> GeForce GTX 1060 6GB or Radeon RX 580 8GB or Arc A380<br></li><li><strong>DirectX:</strong> Version 12</li></ul>")
ONERILEN = EN_AZ.replace("12 GB RAM", "16 GB RAM").replace("GeForce GTX 1060 6GB or Radeon RX 580 8GB or Arc A380", "GeForce RTX 2060 SUPER or Radeon RX 5700 XT or Arc A770")


def pc(kart="rtx3060", bellek=16, en=1920, **ek):
    return g.Bilgisayar(kart, "", "nvidia", bellek=bellek, en=en, **ek)


class Tanima(unittest.TestCase):
    def test_kartlar(self):
        for yazi, beklenen in {"NVIDIA GeForce RTX 3060": ["rtx3060"], "GeForce RTX 3060 Lite Hash Rate": ["rtx3060"], "NVIDIA GTX1050Ti": ["gtx1050ti"],
                               "RTX 4070 Ti SUPER": ["rtx4070tisuper"], "AMD Radeon RX 6700 XT (radeonsi, navi22)": ["rx6700xt"], "Radeon RX Vega 56": ["rxvega56"],
                               "Intel(R) Arc(tm) A770 Graphics": ["arca770"], "AMD Radeon R9 290X": ["r9290x"], "Intel HD 4000": [], "RTX 3080 or RX 6800": ["rtx3080", "rx6800"]}.items():
            self.assertEqual(g.kartlar(yazi), beklenen, yazi)

    def test_gereksinim(self):
        self.assertEqual(g.gereksinim(EN_AZ), (40, "arca380", 12))
        self.assertEqual(g.gereksinim(ONERILEN), (102, "rtx2060super", 16))
        self.assertEqual(g.gereksinim(""), (0, "", 0))

    def test_adlar(self):
        self.assertEqual([g.guzel(x) for x in ("rtx3060ti", "rtx4070tisuper", "rx7900xtx", "rxvega64", "arcb580", "gtx1060", "r9fury")],
                         ["RTX 3060 Ti", "RTX 4070 Ti Super", "RX 7900 XTX", "RX Vega 64", "Arc B580", "GTX 1060", "R9 Fury"])


class Karar(unittest.TestCase):
    def karar(self, **ek):
        return g.degerlendir(pc(**ek), g.gereksinim(EN_AZ), g.gereksinim(ONERILEN))

    def test_duzeyler(self):
        self.assertEqual(self.karar()[2], "yesil")
        self.assertIn("En yüksek", self.karar(kart="rtx4080")[0])
        self.assertEqual(self.karar(kart="gtx1060")[2], "sari")
        self.assertEqual(self.karar(kart="gtx750ti")[2], "kirmizi")
        self.assertIn("4K", self.karar(en=3840)[0])
        self.assertEqual(self.karar(en=3840)[2], "sari")
        self.assertEqual(self.karar(bellek=8)[2], "kirmizi")

    def test_bilinmeyen_kartta_tahmin_yok(self):
        self.assertIsNone(self.karar(kart=""))
        self.assertIsNone(g.degerlendir(pc(), (0, "", 0), (0, "", 0)))


if __name__ == "__main__":
    unittest.main()
