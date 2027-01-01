"""Günlük kullanım değişiklikleri: kısayollar, açılış işareti, arayüz önbelleği."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
LIBEXEC = KOK / "system_files/usr/libexec"


class Gunluk(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.k = Path(t.name)
        (self.k / "bin").mkdir()

    def komut(self, ad, govde):
        yol = self.k / "bin" / ad
        yol.write_text("#!/bin/bash\n" + govde + "\n")
        yol.chmod(0o755)

    def calistir(self, ad, *a, **ek):
        return subprocess.run(["bash", str(LIBEXEC / ad), *a], capture_output=True, text=True, timeout=30,
                              env={"PATH": f"{self.k}/bin:/usr/bin:/bin", "HOME": str(self.k), "KAYIT": str(self.k / "kayit"), **ek})

    def test_kisayollar_atanir_kullanicininki_kalir(self):
        self.komut("busctl", '''is="${10}"
case "$6" in
  shortcut) [[ "$is" == Overview ]] && echo "ai 1 5" || echo "ai 2 11 7" ;;
  defaultShortcut) echo "ai 2 7 11" ;;
  setForeignShortcut) shift 9; echo "$*" >> "$KAYIT" ;;
esac''')
        s = self.calistir("arristo-kisayollar")
        self.assertEqual(s.returncode, 0, s.stderr)
        kayit = (self.k / "kayit").read_text()
        self.assertNotIn("Overview", kayit)
        self.assertIn(f"Window Maximize   2 {0x11000013} {0x11000016}", kayit)
        self.assertLess(kayit.index("Quick Tile Top"), kayit.index("Window Maximize"))

    def test_ctrl_alt_del(self):
        govde = """case "$6" in
  shortcut) echo "ai 1 %s" ;;
  defaultShortcut) echo "ai 1 201326599" ;;
  setForeignShortcut) shift 7; echo "$*" >> "$KAYIT" ;;
esac"""
        for simdiki, alinir in (("201326599", True), ("5", False)):
            (self.k / "kayit").unlink(missing_ok=True)
            self.komut("busctl", govde % simdiki)
            self.assertEqual(self.calistir("arristo-kisayollar", "guvenlik").returncode, 0)
            kayit = (self.k / "kayit").read_text()
            self.assertEqual("ksmserver Log Out" in kayit, alinir)
            self.assertIn(f"org.arristo.Guvenlik.desktop _launch   1 {0x0D000007}", kayit)
        # Plasma'nın kısayolu hiç kaydolmadıysa bu açılışta vazgeçilir, sonrakinde yine denenir
        self.komut("busctl", 'echo "ai 0"')
        self.assertEqual(self.calistir("arristo-kisayollar", "guvenlik", ARRISTO_BEKLEME="0").returncode, 1)

    def test_ekran_alintisi_ust_uste_acilmaz(self):
        self.komut("logger", "true")
        self.komut("spectacle", 'echo "ac $*" >> "$KAYIT"')
        ek = {"XDG_RUNTIME_DIR": str(self.k), "ARRISTO_SPECTACLE": f"{self.k}/bin/spectacle"}
        for _ in range(3):
            self.calistir("arristo-ekran-alintisi", "-r", **ek)
        self.assertEqual((self.k / "kayit").read_text(), "ac -r\n")
        (self.k / "arristo-ekran-alintisi").write_text("1000")
        self.calistir("arristo-ekran-alintisi", **ek)
        self.assertEqual((self.k / "kayit").read_text(), "ac -r\nac \n")

    def test_acilis_isareti(self):
        (self.k / "boot/grub2").mkdir(parents=True)
        (self.k / "boot/grub2/grubenv").touch()
        self.komut("grub2-editenv", 'echo "$*" > "$KAYIT"')
        self.komut("findmnt", 'echo autofs; echo "$TUR"')
        self.komut("systemctl", '[[ "$1" == show ]] && echo "$COKME"; exit "$KOD"')
        for tur, cokme, kod, beklenen in (("ext4", "0", "0", "arristo_yaz=1"), ("btrfs", "0", "0", "arristo_yaz=0"),
                                          ("ext4", "3", "0", None), ("ext4", "0", "3", None)):
            with self.subTest((tur, cokme, kod)):
                (self.k / "kayit").unlink(missing_ok=True)
                s = self.calistir("arristo-onyukleyici", "tamam", ARRISTO_BOOT=str(self.k / "boot"), ARRISTO_BEKLE="0",
                                  TUR=tur, COKME=cokme, KOD=kod)
                self.assertEqual(s.returncode, 0)
                if beklenen:
                    self.assertIn("set arristo_tamam=1 " + beklenen, (self.k / "kayit").read_text())
                else:
                    self.assertFalse((self.k / "kayit").exists())

    def test_onbellek_yalniz_surum_degisince_silinir(self):
        cmd = self.k / "cmdline"
        onbellek = self.k / ".cache/plasmashell/qmlcache"
        bag = self.k / "ostree/boot.1/a/0"
        bag.parent.mkdir(parents=True)
        cmd.write_text("quiet ostree=/ostree/boot.1/a/0 rhgb\n")
        # Açılış satırı hep aynı, gösterdiği sürüm değişiyor (çekirdek değişmeyen güncelleme)
        for surum, silinir in (("bir.0", True), ("bir.0", False), ("iki.0", True)):
            onbellek.mkdir(parents=True, exist_ok=True)
            bag.unlink(missing_ok=True)
            bag.symlink_to(f"../../deploy/{surum}")
            (self.k / "ostree/deploy" / surum).mkdir(parents=True, exist_ok=True)
            self.calistir("arristo-onbellek", ARRISTO_CMDLINE=str(cmd), ARRISTO_KOK=str(self.k))
            self.assertEqual(onbellek.exists(), not silinir)


if __name__ == "__main__":
    unittest.main()
