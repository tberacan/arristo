"""Oyun ayrıntıları: sayım doğru mu, cümleler veriyi aşmıyor mu?"""
import json
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1] / "system_files/usr/share/arristo"
sys.path.insert(0, str(KOK / "python"))
import arristo_ayrinti as a  # noqa: E402


class Ayrinti(unittest.TestCase):
    def test_sayim(self):
        c = a.Sayac()
        for _ in range(8):
            c.ekle({"verdict": "yes", "variant": "official", "startsPlay": "yes", "audioFaults": "yes"})
        c.ekle({"verdict": "no", "variant": "official"})
        for _ in range(6):
            c.ekle({"verdict": "yes", "variant": "ge", "launchOptions": "PROTON_ENABLE_NVAPI=1 gamemoderun %command% -dx11 --skip-launcher", "triedOob": "yes",
                    "verdictOob": "no", "startsPlay": "yes", "onlineMultiplayerAttempted": "yes", "onlineMultiplayerPlayed": "yes", "onlineMultiplayerAppraisal": "excellent"})
        s = c.ozet()
        self.assertEqual((s["n"], s["hazir"], s["online"]), (15, [15, 53], [6, 100]))
        self.assertEqual(s["surum"], {"official": [9, 89], "ge": [6, 100]})
        self.assertEqual(set(s["ayar"]), {"dlss", "dx11", "baslatici"})
        self.assertEqual(s["bayrak"], {"dx11": "-dx11", "baslatici": "--skip-launcher"})
        self.assertEqual(s["sorun"], {"ses": 57})
        self.assertIn("%command% -dx11", [x.kopya for x in a.ayarlar(s)])
        self.assertEqual(a.sorunlar(s)[0].baslik, "Ses sorunu")
        self.assertIn("%53", a.nasil_calisir(s)[0])

    def test_az_veri(self):
        c = a.Sayac()
        for _ in range(3):
            c.ekle({"verdict": "yes", "variant": "official", "startsPlay": "yes"})
        self.assertEqual(c.ozet(), {"n": 3})
        self.assertIn("yazmamış", a.nasil_calisir({"n": 3})[0])
        self.assertEqual((a.ayarlar({"n": 3}), a.sorunlar({"n": 3}), a.online({"n": 3})), ([], None, None))

    def test_gelen_veri(self):
        veri = json.loads((KOK / "oyun/ayrinti.json").read_text("utf-8"))
        self.assertTrue(a.gecerli(veri))
        for k in veri.values():
            a.nasil_calisir(k), a.ayarlar(k), a.sorunlar(k), a.online(k)
        kotu = {**veri, "1": {"n": 9, "bayrak": {"dx11": "; rm -rf ~"}}}
        self.assertFalse(a.gecerli(kotu))   # internetten gelen yazı panoya komut koyamaz


if __name__ == "__main__":
    unittest.main()
