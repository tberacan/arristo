"""arristo-kaldir: program türünü bulma ve kaldırma. flatpak ve çöp kutusu sahtedir."""
import importlib.util
import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kurulum import KOK, Temel, ak, appimage_yap  # noqa: E402

import arristo_kaldir as akl  # noqa: E402

BETIK = KOK / "system_files/usr/bin/arristo-kaldir"


def betik():
    y = SourceFileLoader("arristo_kaldir_komutu", str(BETIK))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("arristo_kaldir_komutu", y))
    y.exec_module(m)
    return m


class Kaldir(Temel):
    def setUp(self):
        super().setUp()
        self.sis = self.ev / "sis"
        self.fp = self.ev / "sistemfp"
        for y in (mock.patch.object(akl, "SISTEM_FLATPAK", str(self.fp)),
                  mock.patch.dict(os.environ, {"XDG_DATA_DIRS": str(self.sis)})):
            y.start()
            self.addCleanup(y.stop)

    def girdi(self, yol, ek="", ad="Deneme"):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(f"[Desktop Entry]\nType=Application\nName={ad}\nName[tr]=Türkçe {ad}\nExec=x %U\n{ek}\n"
                       "[Desktop Action a]\nName=Başka\n", encoding="utf-8")

    def flatpak_kur(self, kimlik, kok):
        (kok / "app" / kimlik).mkdir(parents=True)
        self.girdi(kok / f"exports/share/applications/{kimlik}.desktop", f"X-Flatpak={kimlik}")

    def cagir(self, program, kod=0, cikti=""):
        with mock.patch.object(ak, "_flatpak", return_value=(kod, cikti)) as f:
            akl.kaldir(program)
        return f.call_args_list

    def test_sistem_flatpak(self):
        self.flatpak_kur("com.discordapp.Discord", self.fp)
        for bicim in ("com.discordapp.Discord.desktop", "com.discordapp.Discord",
                      "applications:com.discordapp.Discord.desktop",
                      f"file://{self.fp}/exports/share/applications/com.discordapp.Discord.desktop".replace(" ", "%20")):
            p = akl.bul(bicim)
            self.assertEqual((p.tur, p.ad, p.kimlik), ("flatpak-system", "Türkçe Deneme", "com.discordapp.Discord"), bicim)
        self.assertEqual(self.cagir(p)[0].args[0],
                         ["uninstall", "--system", "-y", "--noninteractive", "--app", "com.discordapp.Discord"])

    def test_kullanici_flatpak(self):
        self.flatpak_kur("a.b.C", Path(os.environ["FLATPAK_USER_DIR"]))
        p = akl.bul("a.b.C.desktop")
        self.assertEqual(p.tur, "flatpak-user")
        self.assertIn("--user", self.cagir(p)[0].args[0])

    def test_hatalar_turkce(self):
        self.flatpak_kur("a.b.C", self.fp)
        p = akl.bul("a.b.C")
        for cikti, beklenen in (("error: Flatpak system operation Uninstall not allowed for user", "yönetici izni"),
                                ("error: something", "açıksa kapatıp")):
            with self.assertRaises(ak.Hata) as h:
                self.cagir(p, 1, cikti)
            self.assertIn(beklenen, str(h.exception))
        self.cagir(p, 1, "error: a.b.C/*unspecified*/*unspecified* not installed")

    def test_program_kur_ile_kurulan(self):
        kimlik = ak.appimage_kur(ak.incele(appimage_yap(self.inen / "a.AppImage")))
        menu = ak.masaustu_yolu(kimlik)
        self.assertIn(f"Exec=/usr/bin/arristo-kaldir {menu.name}", menu.read_text(encoding="utf-8"))
        p = akl.bul(menu.name)
        self.assertEqual((p.tur, p.kaldirilabilir), ("arristo", True))
        akl.kaldir(p)
        self.assertFalse(menu.exists())
        self.assertEqual(akl.bul(menu.name).tur, "yok")

    def test_kaldirilamayanlar(self):
        self.girdi(self.sis / "applications/steam.desktop", ad="Steam")
        self.girdi(ak.veri() / "applications/Oyun.desktop", "Exec=steam steam://rungameid/570")
        self.girdi(ak.veri() / "applications/webapp-X.desktop")
        self.girdi(ak.veri() / "applications/sahte.desktop", "X-Flatpak=a.b.C")  # kurulu değil
        self.girdi(ak.veri() / "applications/sahte2.desktop", "X-Arristo-Kimlik=yok")
        for ad, tur in (("steam.desktop", "sistem"), ("Oyun.desktop", "steam"), ("webapp-X.desktop", "kisayol"),
                        ("sahte.desktop", "kisayol"), ("sahte2.desktop", "kisayol"), ("hicyok", "yok")):
            p = akl.bul(ad)
            self.assertEqual(p.tur, tur, ad)
            self.assertFalse(p.kaldirilabilir)
            self.assertEqual(p.neden.count(". "), 0, p.neden)  # tek cümle
            with self.assertRaises(ak.Hata):
                akl.kaldir(p)
        self.assertEqual(akl.bul("Oyun").kimlik, "570")

    def test_tuhaf_girdi(self):
        for g in ("", "../../etc/passwd", "/etc/passwd", ".gizli", "file:///yok.desktop", "a/b"):
            self.assertEqual(akl.bul(g).tur, "yok", g)

    def test_sorgu_komutu(self):
        self.girdi(self.sis / "applications/steam.desktop")
        self.flatpak_kur("a.b.C", self.fp)
        m = betik()
        for ad, kod, yazi in (("steam.desktop", 3, "sistem"), ("a.b.C", 0, "flatpak-system")):
            with redirect_stdout(io.StringIO()) as c:
                self.assertEqual(m.main(["--sorgula", ad]), kod)
            self.assertEqual(c.getvalue().strip(), yazi)
        with redirect_stderr(io.StringIO()):
            for arg in ([], ["--sil", "x"], ["a", "b"], ["--sorgula"]):
                self.assertEqual(m.main(arg), 2)


if __name__ == "__main__":
    unittest.main()
