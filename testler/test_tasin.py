"""Windows'tan taşın: kaynağa yazılmamalı, hedefteki dosya ezilmemeli."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_tasin as t  # noqa: E402


class Tasinma(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        k = Path(self.gecici.name)
        self.win, self.ev = k / "win", k / "ev"
        bera = self.win / "Users/Bera"
        for yol, icerik in {"Documents/ödev.txt": "a", "Documents/alt/b.txt": "bb", "Documents/desktop.ini": "x", "Pictures/r.jpg": "resim",
                            "Saved Games/Oyun/kayit.sav": "kayıt", "Documents/My Games/Skyrim/s.ess": "ess", "OneDrive/Desktop/c.txt": "c",
                            "AppData/Local/x": "y"}.items():
            f = bera / yol
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(icerik, "utf-8")
        (self.win / "Users/Public/Documents").mkdir(parents=True)
        (bera / "Videos").symlink_to(bera / "Pictures")      # junction gibi
        (bera / "Documents/döngü").symlink_to(bera)
        apps = self.win / "Program Files (x86)/Steam/steamapps"
        apps.mkdir(parents=True)
        (apps / "appmanifest_1145360.acf").write_text('"AppState"\n{\n"appid"\t\t"1145360"\n"name"\t\t"Hades"\n"SizeOnDisk"\t\t"100"\n}')
        self.yer = {x: self.ev / a for _w, a, x in t.KLASORLER}
        self.ev.mkdir()
        self.bera = bera

    def iz(self):
        return sorted((str(p), p.lstat().st_mtime_ns, p.lstat().st_size) for p in self.win.rglob("*"))

    def test_bulma(self):
        self.assertEqual([a for a, _k in t.kullanicilar(self.win)], ["Bera"])
        self.assertEqual(t.steam_oyunlari(self.win), [("Hades", "1145360", 100)])
        isler = {i.ad: i for i in t.kisi_isleri(self.bera, self.yer)}
        self.assertEqual(sorted(isler), ["Belgeler", "Masaüstü", "Resimler"])
        self.assertEqual(isler["Belgeler"].sayi, 3)

    def test_kopyalama(self):
        once = self.iz()
        (self.ev / "Belgeler").mkdir()
        (self.ev / "Belgeler/ödev.txt").write_text("benim farklı dosyam", "utf-8")
        isler = [*t.kisi_isleri(self.bera, self.yer), t.kayit_isi(self.bera, self.yer["DOCUMENTS"])]
        yeni, vardi, hatali = t.kopyala(isler)
        self.assertEqual(hatali, [])
        self.assertEqual((self.ev / "Belgeler/ödev.txt").read_text("utf-8"), "benim farklı dosyam")
        self.assertEqual((self.ev / "Belgeler/ödev (Windows).txt").read_text("utf-8"), "a")
        self.assertEqual((self.ev / "Belgeler/Windows oyun kayıtları/Saved Games/Oyun/kayit.sav").read_text("utf-8"), "kayıt")
        self.assertEqual((self.ev / "Masaüstü/c.txt").read_text("utf-8"), "c")
        self.assertFalse(list(self.ev.rglob("*.arristo-yarim")) + list(self.ev.rglob("desktop.ini")))
        self.assertEqual(self.iz(), once)   # Windows tarafında hiçbir şey değişmedi
        self.assertEqual(t.kopyala(isler)[0], 0)   # ikinci kez çalıştırınca çoğaltmaz

    def test_durdurma(self):
        isler = t.kisi_isleri(self.bera, self.yer)
        self.assertEqual(t.kopyala(isler, dur=lambda: True), (0, 0, []))
        self.assertEqual(os.listdir(self.ev), [])

    def test_yer(self):
        self.assertFalse(t.yeter_mi([t.Is("x", "x", self.win, self.ev, boyut=10 ** 18)], self.ev)[0])


if __name__ == "__main__":
    unittest.main()
