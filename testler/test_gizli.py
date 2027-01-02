"""Sneak'in gizli bağlantısı: korunmuyorken korunuyor denmemeli."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1] / "system_files"
ARAC = KOK / "usr/libexec/arristo-gizli-baglan"
SAHTE = """#!/bin/bash
ad="$(basename "$0")"
echo "$ad $*" >> "$D/gunluk"
case "$ad" in
  notify-send) echo 7; [[ "$*" == *"-A"* ]] && cat "$D/dugme" 2>/dev/null ;;
  pkexec) [[ "$2" == ac ]] && exit "$(cat "$D/kod" 2>/dev/null || echo 0)" ;;
  curl) [[ -e "$D/kopuk" ]] && exit 7; [[ "$*" == *"-o /dev/null"* ]] || echo "{\\"IsTor\\": $(cat "$D/tor" 2>/dev/null || echo true)}" ;;
  flatpak) [[ "$1" == info ]] && exit "$(cat "$D/tarayici" 2>/dev/null || echo 1)" ;;
esac
exit 0
"""


class Gizli(unittest.TestCase):
    def setUp(self):
        self.d = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for ad in ("bin", "rt"):
            (self.d / ad).mkdir()
        for ad in ("notify-send", "pkexec", "curl", "flatpak", "systemd-run", "busctl"):
            (self.d / "bin" / ad).write_text(SAHTE)
            (self.d / "bin" / ad).chmod(0o755)
        self.ortam = {"PATH": f"{self.d}/bin:/usr/bin:/bin", "HOME": str(self.d), "XDG_CONFIG_HOME": str(self.d / "ayar"), "XDG_RUNTIME_DIR": str(self.d / "rt"),
                      "D": str(self.d), "ARRISTO_ARALIK": "0"}

    def ayar(self, **k):
        for ad, deger in k.items():
            (self.d / ad).write_text(deger)

    def gunluk(self):
        return (self.d / "gunluk").read_text() if (self.d / "gunluk").exists() else ""

    def calis(self, ne):
        return subprocess.run([sys.executable, str(ARAC), ne], env=self.ortam, capture_output=True, text=True, timeout=60)

    def bekle(self, metin):
        son = time.monotonic() + 20
        while metin not in self.gunluk() and time.monotonic() < son:
            time.sleep(.05)
        self.assertIn(metin, self.gunluk())

    def test_kopunca_soyler(self):
        s = subprocess.Popen([sys.executable, str(ARAC), "ac"], env=self.ortam, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(s.wait)
        self.addCleanup(s.kill)
        self.bekle("Gizli bağlantı açık")
        self.ayar(kopuk="")
        self.bekle("internet kesildi")
        (self.d / "kopuk").unlink()
        self.bekle("geri geldi")
        self.assertIn("-r 7", self.gunluk())      # aynı bildirimin yerine geçer
        self.assertNotIn("pkexec " + "/usr/libexec/arristo-gizli kapat", self.gunluk())   # kopunca duvar kalkmaz

    def test_tor_degilse_acik_denmez(self):
        self.ayar(tor="false")
        self.assertEqual(self.calis("ac").returncode, 1)
        self.assertNotIn("Gizli bağlantı açık", self.gunluk())
        self.assertIn("arristo-gizli kapat", self.gunluk())
        self.assertFalse((self.d / "rt/arristo-gizli").exists())

    def test_baglanamazsa_tarayici(self):
        self.ayar(kod="3")
        self.calis("ac")
        self.assertIn("izin gizlenmiyor", self.gunluk())
        self.assertNotIn("flatpak install", self.gunluk())     # sormadan kurmaz
        self.ayar(dugme="kur\n")
        self.calis("ac")
        self.assertIn("flatpak install", self.gunluk())
        self.assertIn("flatpak run org.torproject", self.gunluk())

    def test_kapaliysa_dokunmaz(self):
        (self.d / "ayar/arristo").mkdir(parents=True)
        (self.d / "ayar/arristo/gizli-kapali").touch()
        self.assertEqual(self.calis("ac").returncode, 0)
        self.assertEqual(self.gunluk(), "")


if __name__ == "__main__":
    unittest.main()
