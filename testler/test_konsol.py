"""Konsol modu: eski ayarları saklıyor ve geri koyuyor mu? KDE araçlarının yerine sahteleri çalışır."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1] / "system_files"
ARAC = KOK / "usr/bin/arristo-konsol"
SAHTE = """#!/usr/bin/python3
import json, os, sys
ad, a = os.path.basename(sys.argv[0]), sys.argv[1:]
open(os.environ["GUNLUK"], "a").write(json.dumps([ad, *a]) + "\\n")
if ad == "kreadconfig6" and "InputMethod" in a: print("/eski/klavye.desktop")
if ad == "busctl" and "get-property" in a: print("i 0")
sys.exit(3 if ad == "systemctl" else 0)
"""


class Konsol(unittest.TestCase):
    def setUp(self):
        self.g = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.g / "bin").mkdir()
        for ad in ("busctl", "kreadconfig6", "kwriteconfig6", "notify-send", "systemctl", "systemd-run", "steam"):
            (self.g / "bin" / ad).write_text(SAHTE.replace("\\\\n", "\\n"))
            (self.g / "bin" / ad).chmod(0o755)
        (self.g / "aygit").write_text("N: Name=\"Xbox\"\nH: Handlers=event5 js0 \n")
        self.ortam = {"PATH": f"{self.g}/bin:/usr/bin", "HOME": str(self.g), "XDG_STATE_HOME": str(self.g / "durum"),
                      "GUNLUK": str(self.g / "gunluk"), "ARRISTO_AYGITLAR": str(self.g / "aygit")}

    def calis(self, *a):
        s = subprocess.run([sys.executable, str(ARAC), *a], capture_output=True, text=True, env=self.ortam)
        gunluk = self.g / "gunluk"
        komutlar = [json.loads(x) for x in gunluk.read_text().splitlines()] if gunluk.exists() else []
        gunluk.unlink(missing_ok=True)
        return s, komutlar

    def test_ac_kapat(self):
        s, k = self.calis("degistir")
        self.assertEqual((s.returncode, s.stdout.strip()), (0, "acik"), s.stderr)
        self.assertTrue(any("LoadPlugin" in x for x in k))
        self.assertTrue(any(x[-3:] == ["mode", "i", "2"] for x in k))
        self.assertTrue(any(x[0] == "systemd-run" for x in k))
        self.assertFalse(any(x[0] == "notify-send" for x in k))
        self.calis("ac")   # ikinci kez açmak saklanan eski ayarı ezmemeli
        s, k = self.calis("degistir")
        self.assertEqual(s.stdout.strip(), "kapali")
        self.assertTrue(any("UnloadPlugin" in x for x in k))
        self.assertTrue(any(x[-3:] == ["mode", "i", "0"] for x in k))
        self.assertTrue(any(x[0] == "kwriteconfig6" and x[-1] == "/eski/klavye.desktop" for x in k))
        self.assertTrue(any(x[0] == "kwriteconfig6" and x[-1] == "--delete" for x in k))

    def test_kol_yoksa_soyler(self):
        (self.g / "aygit").write_text("N: Name=\"Fare\"\nH: Handlers=event3 mouse0 \n")
        self.assertTrue(any(x[0] == "notify-send" for x in self.calis("ac")[1]))

    def test_toparla(self):
        self.assertEqual(self.calis("toparla")[1], [])
        self.calis("ac")
        self.assertEqual(self.calis("toparla")[0].returncode, 0)
        self.assertEqual(self.calis("durum")[0].stdout.strip(), "kapali")


if __name__ == "__main__":
    unittest.main()
