"""Hız modülünün testleri: sahte bir sistem klasöründe 80-hiz.sh çalıştırılır."""
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
MODUL = KOK / "build_files/moduller/80-hiz.sh"
KARG = "bluetooth.disable_ertm=1"
KARGS = "usr/lib/bootc/kargs.d/20-arristo-hiz.toml"

KURULUM = '''#!/usr/bin/bash
if [[ -f "$SAHTE/yapildi" ]]; then
  echo "Hardware setup already ran for version 93, skipping"
  exit 0
fi

# GLOBAL
if [[ ! $KARGS =~ "disable_ertm" ]]; then
  echo "rpm-ostree kargs"
fi
'''
KURULUM_SERVIS = """[Unit]
After=rpm-ostreed.service tuned.service
Before=systemd-user-sessions.service jupiter-biosupdate.service

[Service]
Type=oneshot
ExecStart=/usr/libexec/bazzite-hardware-setup
"""
IWD = """#!/usr/bin/bash

systemctl unmask wpa_supplicant.service

if [ -f /etc/NetworkManager/conf.d/99-valve-wifi-backend.conf ]; then
  # eski dosya
  rm -f /etc/NetworkManager/conf.d/99-valve-wifi-backend.conf
fi

if [ -f /etc/NetworkManager/conf.d/iwd.conf ]; then
  rm -f /etc/NetworkManager/conf.d/iwd.conf
fi"""


class Hiz(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        self.yaz(KARGS, (KOK / "system_files" / KARGS).read_text())
        self.yaz("usr/libexec/bazzite-hardware-setup", KURULUM)
        self.yaz("usr/libexec/bazzite-iwd-migration", IWD)
        self.yaz("usr/lib/systemd/system/bazzite-hardware-setup.service", KURULUM_SERVIS)
        self.yaz("usr/lib/systemd/system/bazzite-iwd-migration.service", "[Service]\nExecStart=/bin/true\n")

    def yaz(self, yol, metin):
        (self.kok / yol).parent.mkdir(parents=True, exist_ok=True)
        (self.kok / yol).write_text(metin)

    def oku(self, yol):
        return (self.kok / yol).read_text()

    def kos(self, kod=0):
        s = subprocess.run(["bash", MODUL], env={**os.environ, "KOK": str(self.kok)}, capture_output=True, text=True)
        self.assertEqual(s.returncode, kod, s.stdout + s.stderr)
        return s.stdout

    def ek(self):
        return self.kok / "usr/lib/systemd/system/bazzite-iwd-migration.service.d/10-arristo-hiz.conf"

    def servis(self):
        return self.oku("usr/lib/systemd/system/bazzite-hardware-setup.service")

    def test_hepsi_uygulanir_ve_tekrar_calisir(self):
        self.assertNotIn("UYARI", self.kos())
        ilk = self.oku("usr/libexec/bazzite-hardware-setup"), self.servis(), self.ek().read_text()
        self.assertIn("After=rpm-ostreed.service\n", ilk[1])
        self.assertIn("Before=systemd-user-sessions.service", ilk[1])
        self.assertEqual(ilk[2].count("=|/etc/"), 3)
        self.assertNotIn("UYARI", self.kos())
        self.assertEqual(ilk, (self.oku("usr/libexec/bazzite-hardware-setup"), self.servis(), self.ek().read_text()))

    def test_tuned_yalniz_is_varsa_beklenir(self):
        self.kos()
        komutlar = self.kok / "komut"
        self.yaz("komut/systemctl", '#!/bin/bash\necho "systemctl $*"\n')
        (komutlar / "systemctl").chmod(0o755)
        ortam = {**os.environ, "PATH": f"{komutlar}:{os.environ['PATH']}", "SAHTE": str(self.kok), "KARGS": ""}
        betik = ["bash", self.kok / "usr/libexec/bazzite-hardware-setup"]
        cikti = subprocess.run(betik, env=ortam, capture_output=True, text=True, check=True).stdout
        self.assertLess(cikti.index("systemctl start tuned.service"), cikti.index("rpm-ostree kargs"))
        cikti = subprocess.run(betik, env={**ortam, "KARGS": f"rw {KARG}"}, capture_output=True, text=True).stdout
        self.assertNotIn("rpm-ostree", cikti)
        self.yaz("yapildi", "")
        cikti = subprocess.run(betik, env=ortam, capture_output=True, text=True, check=True).stdout
        self.assertNotIn("systemctl", cikti)

    def test_bazzite_degisirse_dokunulmaz(self):
        self.yaz("usr/libexec/bazzite-iwd-migration", IWD + "\nyeni-bir-is\n")
        self.yaz("usr/libexec/bazzite-hardware-setup", KURULUM.replace("# GLOBAL", "# GENEL").replace("ertm", "x"))
        self.assertEqual(self.kos().count("UYARI"), 3)
        self.assertFalse(self.ek().exists())
        self.assertEqual(self.servis(), KURULUM_SERVIS)
        self.assertNotIn("ARRISTO", self.oku("usr/libexec/bazzite-hardware-setup"))

    def test_bazzite_dosyalari_yoksa_derleme_durmaz(self):
        shutil.rmtree(self.kok / "usr/libexec")
        shutil.rmtree(self.kok / "usr/lib/systemd")
        self.assertEqual(self.kos().count("UYARI"), 3)
        (self.kok / KARGS).unlink()  # bizim dosyamız eksikse durmalı
        self.kos(kod=1)

    def test_ayar_imajda_ve_isoda_ayni(self):
        self.assertEqual(tomllib.loads((KOK / "system_files" / KARGS).read_text()), {"kargs": [KARG]})
        iso = tomllib.loads((KOK / "disk_config/iso.toml").read_text())
        betik = iso["customizations"]["installer"]["kickstart"]["contents"].splitlines()
        self.assertLess(betik.index(f'bootloader --append="{KARG}"'), betik.index("%post"))

    def test_karsilama_gorulduyse_pencere_yuklenmez(self):
        self.yaz("py/arristo_karsilama.py", "def goruldu_mu(): return True\n")
        self.yaz("py/arristo_kurulum.py", "raise SystemExit(7)\n")
        self.yaz("py/arristo_dns.py", "")
        ortam = {**os.environ, "ARRISTO_PYTHON": str(self.kok / "py"), "PYTHONDONTWRITEBYTECODE": "1"}
        betik = [sys.executable, KOK / "system_files/usr/bin/arristo-karsilama"]
        self.assertEqual(subprocess.run([*betik, "--ilk"], env=ortam).returncode, 0)
        self.assertEqual(subprocess.run(betik, env=ortam).returncode, 7)


if __name__ == "__main__":
    unittest.main()
