"""Windows'a geçiş: doğru açılış kaydı seçiliyor mu?"""
import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

YOL = Path(__file__).resolve().parent.parent / "system_files/usr/libexec/arristo-windows"
yukleyici = importlib.machinery.SourceFileLoader("arristo_windows", str(YOL))
w = importlib.util.module_from_spec(importlib.util.spec_from_loader("arristo_windows", yukleyici))
yukleyici.exec_module(w)

ORNEK = r"""BootCurrent: 0003
Timeout: 1 seconds
BootOrder: 0003,0000,0005
Boot0000* Windows Boot Manager\tHD(1,GPT,aaaa,0x800,0x32000)/\EFI\MICROSOFT\BOOT\BOOTMGFW.EFI57494e444f5753
Boot0003* Fedora\tHD(1,GPT,bbbb,0x800,0x32000)/\EFI\fedora\shimx64.efi
Boot0005* UEFI OS\tHD(1,GPT,cccc,0x800,0x32000)/\EFI\BOOT\BOOTX64.EFI
""".replace("\\t", "\t")


class Kayit(unittest.TestCase):
    def test_bulur(self):
        self.assertEqual(w.windows_kaydi(ORNEK), "0000")
        self.assertEqual(w.windows_kaydi("Boot000A  Windows Boot Manager\n"), "000A")

    def test_yoksa_yok(self):
        self.assertIsNone(w.windows_kaydi("\n".join(s for s in ORNEK.splitlines() if "Windows" not in s)))
        self.assertIsNone(w.windows_kaydi(""))

    def test_yanlis_kullanim(self):
        self.assertEqual(w.main([]), 2)
        self.assertEqual(w.main(["sil"]), 2)


if __name__ == "__main__":
    unittest.main()
