"""Fortnite hazırlığı: adımların sırası yanlış olursa bilgisayar açılmaz."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_eac as e  # noqa: E402

CIKTI = """\x1b[1mEasy Anti-Cheat Linux v2 readiness check\x1b[0m

\x1b[31m\x1b[1m[FAIL]\x1b[0m Secure Boot enabled
       Enable Secure Boot in your BIOS (mokutil says: SecureBoot disabled)
\x1b[32m[PASS]\x1b(B\x1b[m Only well-known Machine Owner Keys
[FAIL] TPM 2.0
       No TPM found. Enable it in your BIOS
[SKIP] Signed kernel modules
       Bazzite's drivers are only trusted with Secure Boot on.
[FAIL] IOMMU enabled, passthrough disabled
       EAC needs iommu.passthrough=0
[FAIL] Kernel lockdown integrity mode
[PASS] Yeni bilinmeyen madde
"""


def hepsi(**degisen):
    ad = {"sb": "Secure Boot enabled", "tpm": "TPM 2.0", "iommu": "IOMMU enabled, passthrough disabled", "kilit": "Kernel lockdown integrity mode",
          "cekirdek": "Signed kernel", "kexec": "Kexec disabled"}
    return [(uzun, *degisen.get(k, ("PASS", ""))) for k, uzun in ad.items()]


class Eac(unittest.TestCase):
    def test_cozme(self):
        m = e.coz(CIKTI)
        self.assertEqual([(k, d) for k, d, _ in m][:3], [("Secure Boot enabled", "FAIL"), ("Only well-known Machine Owner Keys", "PASS"), ("TPM 2.0", "FAIL")])
        self.assertEqual(len(m), 6)
        self.assertIn("mokutil says", m[0][2])
        self.assertEqual([g for _a, _n, g in e.satirlar(m)], [False, True, False, None, False, False])

    def test_sira(self):
        kapali = ("FAIL", "Enable Secure Boot in your BIOS")
        self.assertEqual(e.siradaki(hepsi(sb=kapali, kilit=("FAIL", "")), False), "anahtar")   # anahtarsız BIOS'a gönderilmez
        self.assertEqual(e.siradaki(hepsi(sb=kapali, kilit=("FAIL", "")), True), "bios")       # Secure Boot kapalıyken çekirdek kilitlenmez
        self.assertEqual(e.siradaki(hepsi(iommu=("FAIL", "Enable IOMMU (AMD-Vi) in your BIOS")), True), "bios")
        self.assertEqual(e.siradaki(hepsi(iommu=("FAIL", "EAC needs iommu.passthrough=0"), kexec=("FAIL", "")), True), "ayar")
        self.assertEqual(e.siradaki(hepsi(cekirdek=("FAIL", "")), True), "elle")
        self.assertEqual(e.siradaki(hepsi(), True), "hazir")
        self.assertEqual(e.siradaki([], True), "yok")


if __name__ == "__main__":
    unittest.main()
