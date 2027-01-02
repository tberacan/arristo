"""Oyunum çalışır mı: çalışmayan oyuna yeşil verilmemeli."""
import json
import time
import os
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo"
os.environ["ARRISTO_OYUN_LISTESI"] = str(KOK / "oyun/hile-korumasi.json")
os.environ["XDG_CACHE_HOME"] = "/nonexistent"
sys.path.insert(0, str(KOK / "python"))
import arristo_oyunum as o  # noqa: E402

LISTE = o.liste()


def bul(ad):
    return o.birlestir(ad, LISTE, [])[0]


class Liste(unittest.TestCase):
    def test_bilinenler_calismaz(self):
        self.assertGreater(len(LISTE), 900)
        for ad in ("valorant", "League of Legends", "Apex Legends", "roblox"):
            for uyum in (None, (0, 0), (2, 3)):   # Steam ne derse desin
                self.assertEqual(o.karar(bul(ad), uyum).renk, o.KIRMIZI, ad)

    def test_fortnite_yeni_geldi(self):
        """2 Aralık 2026: yeni Easy Anti-Cheat ile deneme aşamasında, Secure Boot ve TPM istiyor."""
        self.assertEqual(o.karar(bul("fortnite"), None).renk, o.SARI)

    def test_destekli(self):
        self.assertEqual(o.karar(bul("elden ring"), (0, 0)).renk, o.YESIL)


    def test_eac_suclu_gosterilmez(self):
        """Easy Anti-Cheat Linux'u destekler, engel yapımcının kararıdır."""
        self.assertIn("yapımcı bu oyunda", o.karar(bul("rust"), None).sebep)
        self.assertNotIn("yapımcı bu oyunda", o.karar(bul("valorant"), None).sebep)


class Yenileme(unittest.TestCase):
    def test_bozuk_veri_eldekini_ezmez(self):
        with tempfile.TemporaryDirectory() as t:
            iyi = {ad: json.loads((KOK / "oyun" / ad).read_text("utf-8")) for ad in ("hile-korumasi.json", "protondb.json", "donanim.json", "ayrinti.json", "denenenler.json")}
            self.addCleanup(lambda e=(o.indir, o.ONBELLEK): (setattr(o, "indir", e[0]), setattr(o, "ONBELLEK", e[1]), o._veri.cache_clear()))
            o.ONBELLEK = Path(t) / "oyun"
            for bozuk in ([], {}, {"oyunlar": [[1]]}, "x", {"a": 1}):
                o.indir = lambda adres, _s, b=bozuk: b if "denenen" not in adres or b else ["x"]
                self.assertFalse(o.yenile(), bozuk)
            o.indir = lambda adres, _s: iyi[adres.rsplit("/", 1)[1]] if "denenen" not in adres else {"10": "Denendi"}
            self.assertTrue(o.yenile())
            self.assertEqual(o.denendi(o.Oyun("X", "10")), "Denendi")
            self.assertFalse(o.yenile())   # aynı gün ikinci kez inmez


class Kararlar(unittest.TestCase):
    def renk(self, uyum, **ek):
        return o.karar(o.Oyun("X", "1", **ek), uyum).renk

    def test_steam(self):
        self.assertEqual([self.renk(u) for u in ((2, 3), (2, 1), (0, 3), (0, 2))], [o.YESIL] * 4)
        self.assertEqual([self.renk(u) for u in ((1, 0), (0, 1), (1, 3))], [o.KIRMIZI] * 3)
        self.assertEqual([self.renk(u) for u in ((0, 0), None)], [o.SARI] * 2)
        self.assertEqual(self.renk((0, 0), yerli=True), o.YESIL)
        self.assertEqual(self.renk((2, 3), durum="Running"), o.SARI)

    def test_oyuncular(self):
        for uyum, n, y, beklenen in (((0, 0), 20, 95, o.YESIL), ((0, 0), 20, 70, o.SARI), ((0, 0), 20, 30, o.KIRMIZI), ((0, 0), 3, 100, o.SARI),
                                     ((2, 3), 20, 30, o.SARI), ((1, 1), 20, 95, o.SARI), ((1, 1), 20, 60, o.KIRMIZI), (None, 20, 95, o.YESIL)):
            self.assertEqual(self.renk(uyum, bildirim=n, yuzde=y), beklenen, (uyum, n, y))
        # Yapımcının engellediği oyun yeşil olmaz. Çoğunlukla açılıyorsa (GTA V) sarı: yalnız online'ı kapalı
        self.assertEqual(self.renk((2, 3), durum="Denied", bildirim=500, yuzde=99), o.SARI)
        self.assertEqual(self.renk((2, 3), durum="Denied", bildirim=80, yuzde=51), o.KIRMIZI)

    def test_yapimci_notu(self):
        self.assertEqual("Arristo'nun yapımcısı da denedi, çalıştı.", o.denendi(o.Oyun("Subnautica", "264710")))
        self.assertEqual(o.denendi(o.Oyun("X", "")), "")

    def test_internetsiz(self):
        s = o.birlestir("hades", LISTE, [])
        self.assertIn("1145360", [x.steam for x in s[:3]])
        self.assertGreater(next(x for x in s if x.steam == "1145360").bildirim, 5)

    def test_dayanak_sorulmayani_soylemez(self):
        v = lambda x, u: o.dayanaklar(x, u)[1][1]  # noqa: E731
        self.assertEqual((v(bul("valorant"), None), v(o.Oyun("X", "1"), None), v(o.Oyun("X", "1"), (0, 0))), ("Bilgi yok", "Bakılamadı", "Denememiş"))

    def test_yanitlar(self):
        eski = o.indir
        self.addCleanup(setattr, o, "indir", eski)
        for yanit, beklenen in (({"success": 1, "results": {"resolved_category": 3, "steamos_resolved_category": 2}}, (2, 3)),
                                ({"success": 1, "results": []}, (0, 0)), ({}, (0, 0))):
            o.indir = lambda *_a, y=yanit: y
            self.assertEqual(o.uyumluluk("10"), beklenen)
        o.indir = lambda *_a: (_ for _ in ()).throw(OSError())
        self.assertIsNone(o.uyumluluk("10"))
        self.assertEqual(o.ara("valorant")[1], False)
        self.assertEqual(o.ara("valorant")[0][0].ad, "Valorant")


class Katalog(unittest.TestCase):
    YANIT = {"response": {"store_items": [
        {"appid": 292030, "success": 1, "visible": True, "type": 0, "name": "The Witcher 3", "content_descriptorids": [1, 5],
         "assets": {"asset_url_format": "steam/apps/292030/${FILENAME}?t=1", "library_capsule": "ab/library_capsule.jpg"},
         "platforms": {"windows": True, "steam_os_compat_category": 2, "steam_deck_compat_category": 3}},
        {"appid": 5, "success": 1, "visible": True, "type": 0, "name": "Yetişkin", "content_descriptorids": [3]},
        {"appid": 6, "success": 1, "visible": False, "type": 0, "name": "Kalkmış"}, {"appid": 7, "success": 2}]}}

    def test_steam_cozme(self):
        s = o.coz_steam(self.YANIT)
        self.assertEqual(list(s), ["292030"])
        self.assertEqual(s["292030"][1:], (o.STEAM_RESIM + "steam/apps/292030/ab/library_capsule.jpg?t=1", False, (2, 3)))
        self.assertEqual(o.coz_steam({}), {})

    def test_internetsiz_de_acilir(self):
        self.addCleanup(setattr, o, "indir", o.indir)
        o.indir = lambda *_a: (_ for _ in ()).throw(OSError())
        ilk = o.katalog(0)
        self.assertGreater(len(ilk), 30)
        self.assertEqual(sorted(x.ad for x, _u, _k in ilk if not x.steam), ["Fortnite", "League of Legends", "Roblox", "Valorant"])
        self.assertEqual(o.katalog(9999), [])

    def test_kapak_yalniz_steamden(self):
        self.assertIsNone(o.kapak_indir("10", "https://baska.site/x.jpg"))
        self.assertIsNone(o.kapak_indir("../x", o.STEAM_RESIM + "x.jpg"))

    def test_kapaklar_birikmez(self):
        with tempfile.TemporaryDirectory() as t:
            self.addCleanup(lambda e=(o.ONBELLEK, o.KAPAK_SINIRI): (setattr(o, "ONBELLEK", e[0]), setattr(o, "KAPAK_SINIRI", e[1])))
            o.ONBELLEK, o.KAPAK_SINIRI = Path(t), 25
            o.kapak_temizle()   # klasör yokken sorun çıkmaz
            (Path(t) / "kapak").mkdir()
            simdi = time.time()
            for ad, gun in (("1", 0), ("2", 1), ("3", 2), ("4", 40)):
                f = Path(t) / "kapak" / f"{ad}.jpg"
                f.write_bytes(b"x" * 10)
                os.utime(f, (simdi - gun * 86400,) * 2)
            o.kapak_temizle()
            self.assertEqual(sorted(f.stem for f in (Path(t) / "kapak").iterdir()), ["1", "2"])

    def test_steam_disi_kapak(self):
        self.addCleanup(setattr, o, "indir", o.indir)
        o.indir = lambda *_a: {"Products": [{"ProductId": "BT5P2X999VH2", "LocalizedProperties": [{"Images": [
            {"ImagePurpose": "BoxArt", "Uri": "//store-images.s-microsoft.com/image/a"}, {"ImagePurpose": "Poster", "Uri": "//store-images.s-microsoft.com/image/b"}]}]},
            {"ProductId": "X", "LocalizedProperties": [{"Images": [{"ImagePurpose": "Poster", "Uri": "//baska.site/c"}]}]}]}
        self.assertEqual(o.magaza_kapaklari(), {"BT5P2X999VH2": o.MAGAZA_RESIM + "b?w=300&h=450&q=90&format=jpg"})


class Arama(unittest.TestCase):
    def test_puan(self):
        self.assertEqual(o.puan("the witcher 3", "The Witcher® 3: Wild Hunt"), 80)
        self.assertEqual(o.puan("ASSASSİN", "Assassin's Creed"), 40)
        self.assertEqual(o.puan("gta", "Portal"), 0)

    def test_sira(self):
        s = o.birlestir("witcher", LISTE, [o.Oyun("The Witcher 4", "5660540"), o.Oyun("The Witcher 3: Wild Hunt — Remastered", "292030")])
        self.assertEqual(s[0].steam, "292030")
        s = o.birlestir("counter-strike 2", LISTE, [o.Oyun("Counter-Strike 2", "730", yerli=True)])
        self.assertEqual((s[0].steam, sum(x.ad == "Counter-Strike 2" for x in s)), ("730", 1))
        self.assertTrue(o.OYUN_DEGIL.search("Hades II Original Soundtrack"))
        self.assertFalse(o.OYUN_DEGIL.search("Ghost of Tsushima") or o.OYUN_DEGIL.search("Demon's Souls") or o.OYUN_DEGIL.search("Lost Ark"))

    def test_birlesme(self):
        s = o.birlestir("elden ring", LISTE, [o.Oyun("ELDEN RING NIGHTREIGN", "2622380"), o.Oyun("ELDEN RING", "1245620")])
        self.assertEqual((s[0].ad, s[0].durum), ("ELDEN RING", "Supported"))
        self.assertEqual(sum(x.steam == "1245620" for x in s), 1)


if __name__ == "__main__":
    unittest.main()
