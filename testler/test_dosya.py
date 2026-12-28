"""Dosya renkleri ve disk listesi testleri."""
import errno
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

KOK = Path(__file__).resolve().parent.parent / "system_files"
sys.path.insert(0, str(KOK / "usr/share/arristo/python"))
import arristo_dosya as ad  # noqa: E402

_y = importlib.machinery.SourceFileLoader("arristo_etiket", str(KOK / "usr/bin/arristo-etiket"))
etiket = importlib.util.module_from_spec(importlib.util.spec_from_loader("arristo_etiket", _y))
sys.dont_write_bytecode = True
_y.exec_module(etiket)


class SahteOznitelik:
    """user.* özniteliği olmayan diskte (ör. tmpfs) testler yine çalışsın."""

    def __init__(self):
        self.veri = {}

    def _k(self, yol, ad_):
        s = os.stat(yol)
        return s.st_dev, s.st_ino, ad_

    def al(self, yol, ad_):
        try:
            return self.veri[self._k(yol, ad_)]
        except KeyError:
            raise OSError(errno.ENODATA, "yok") from None

    def koy(self, yol, ad_, deger):
        self.veri[self._k(yol, ad_)] = deger

    def sil(self, yol, ad_):
        self.al(yol, ad_)
        del self.veri[self._k(yol, ad_)]


class Temel(unittest.TestCase):
    def setUp(self):
        g = tempfile.TemporaryDirectory()
        self.addCleanup(g.cleanup)
        self.k = Path(os.path.realpath(g.name))
        ortam = mock.patch.dict(os.environ, HOME=str(self.k), XDG_DATA_HOME=str(self.k / ".veri"),
                                XDG_CONFIG_HOME=str(self.k / ".ayar"))
        ortam.start()
        self.addCleanup(ortam.stop)
        try:
            os.setxattr(self.k, "user.deneme", b"1")
        except OSError:
            s = SahteOznitelik()
            for isim, islev in (("getxattr", s.al), ("setxattr", s.koy), ("removexattr", s.sil)):
                m = mock.patch.object(os, isim, islev)
                m.start()
                self.addCleanup(m.stop)

    def dosya(self, isim):
        (self.k / isim).write_text("x")
        return str(self.k / isim)

    def klasor(self, isim, ayar=None):
        (self.k / isim).mkdir()
        if ayar is not None:
            (self.k / isim / ".directory").write_text(ayar)
        return str(self.k / isim)


class Etiket(Temel):
    def test_diger_etiketler_kalir(self):
        d = self.dosya("a")
        os.setxattr(d, ad.ETIKET, "iş,Mavi, okul".encode())
        ad.renk_ver(d, "kirmizi")
        self.assertEqual(ad.etiketleri_oku(d), ["iş", "okul", "Kırmızı"])
        self.assertEqual(ad.rengi_oku(d).kimlik, "kirmizi")
        ad.renk_ver(d, None)
        self.assertEqual(os.getxattr(d, ad.ETIKET), "iş,okul".encode())

    def test_son_etiket_kalkinca_oznitelik_de_gider(self):
        d = self.dosya("a")
        ad.renk_ver(d, "gri")
        ad.renk_ver(d, None)
        ad.renk_ver(d, None)
        with self.assertRaises(OSError):
            os.getxattr(d, ad.ETIKET)

    def test_hatalar_turkce(self):
        d = self.dosya("a")
        for no, parca in ((errno.ENOTSUP, "USB"), (errno.EACCES, "iznin yok"), (errno.EROFS, "salt okunur")):
            with mock.patch.object(os, "setxattr", side_effect=OSError(no, "x")):
                with self.assertRaisesRegex(ad.RenkHatasi, parca):
                    ad.renk_ver(d, "mor")
        with self.assertRaisesRegex(ad.RenkHatasi, "yerinde yok"):
            ad.renk_ver(d + "yok", "mor")


class KlasorSimgesi(Temel):
    def oku(self, k):
        return Path(k, ".directory").read_text()

    def test_bos_klasor_iz_birakmaz(self):
        k = self.klasor("a")
        self.assertTrue(ad.renk_ver(k, "kirmizi"))
        self.assertIn("Icon=folder-red\n", self.oku(k))
        ad.renk_ver(k, "yesil")
        self.assertIn("Icon=folder-green\n", self.oku(k))
        self.assertNotIn("OncekiSimge", self.oku(k))
        ad.renk_ver(k, None)
        self.assertEqual(os.listdir(k), [])

    def test_kullanicinin_simgesi_geri_gelir(self):
        ilk = "[Dolphin]\nVersion=4\n\n[Desktop Entry]\nComment[tr]=Not=1\nIcon=folder-games\n"
        k = self.klasor("a", ilk)
        for r in ("mavi", "mor", "mor"):
            ad.renk_ver(k, r)
        self.assertIn("Icon=folder-violet\n", self.oku(k))
        self.assertIn("Comment[tr]=Not=1\n", self.oku(k))
        ad.renk_ver(k, None)
        self.assertEqual(self.oku(k), ilk)

    def test_arada_secilen_simgeye_dokunulmaz(self):
        k = self.klasor("a")
        ad.renk_ver(k, "mavi")
        p = Path(k, ".directory")
        p.write_text(p.read_text().replace("folder-blue", "steam"))
        ad.renk_ver(k, None)
        self.assertEqual(self.oku(k), "[Desktop Entry]\nIcon=steam\n")

    def test_baglantiya_yazilmaz(self):
        k = self.klasor("a")
        hedef = self.dosya("onemli")
        os.symlink(hedef, os.path.join(k, ".directory"))
        self.assertFalse(ad.renk_ver(k, "mavi"))
        self.assertEqual(Path(hedef).read_text(), "x")
        self.assertEqual(ad.rengi_oku(k).kimlik, "mavi")


class Liste(Temel):
    def test_kaybolan_ve_degisen(self):
        a, b, c = map(self.dosya, "abc")
        for d in (a, b, c):
            ad.renk_ver(d, "sari")
        dizin = ad.Dizin()
        dizin.guncelle([a, b, c])
        os.unlink(a)
        ad.renk_ver(b, "mor")
        self.assertEqual(dizin.listele("sari"), [(c, "sari")])
        self.assertEqual(dizin.listele(), [(b, "mor"), (c, "sari")])

    def test_takili_olmayan_disk_unutulmaz(self):
        dizin = ad.Dizin()
        with mock.patch.object(ad, "rengi_oku", return_value=ad.RENK["mavi"]):
            dizin.guncelle(["/run/media/u/YOK/x"])
        self.assertEqual(dizin.listele(), [])
        with mock.patch.object(ad, "rengi_oku", return_value=ad.RENK["mavi"]):
            self.assertEqual(len(dizin.listele("mavi")), 1)

    def test_tara_tasinani_bulur(self):
        k = self.klasor("alt")
        d = self.dosya("a")
        ad.renk_ver(d, "gri")
        ad.Dizin().guncelle([d])
        os.rename(d, k + "/tasindi")
        self.assertEqual(ad.Dizin().listele("gri"), [])
        ad.Dizin().tara(self.k)
        self.assertEqual(ad.Dizin().listele("gri"), [(k + "/tasindi", "gri")])

    def test_bozuk_liste_yenilenir(self):
        dizin = ad.Dizin()
        dizin.yol.parent.mkdir(parents=True)
        dizin.yol.write_text("bozuk veri " * 100)
        self.assertEqual(dizin.listele(), [])


class Komut(Temel):
    def test_tuhaf_adlar(self):
        adlar = ["-rf", "a b;$(touch pwned)", "satır\nsonu", "%F 'tırnak\"", os.fsdecode(b"\xff\xfe"), "a,b"]
        yollar = [self.dosya(a) for a in adlar]
        with mock.patch.object(etiket, "yayinla"):
            self.assertEqual(etiket.main(["renk", "turuncu", *yollar]), 0)
            self.assertCountEqual([y for y, _ in ad.Dizin().listele("turuncu")], yollar)
            self.assertEqual(etiket.main(["kaldir", *yollar]), 0)
        self.assertEqual(ad.Dizin().listele(), [])

    def test_yanlis_komut(self):
        d = self.dosya("a")
        with mock.patch("sys.stderr"):
            for arg in ([], ["renk"], ["renk", "pembe", d], ["renk", "mavi"], ["kaldir"], ["sil", d]):
                self.assertEqual(etiket.main(arg), 2)

    def test_hata_bir_kez_soylenir(self):
        with mock.patch.object(etiket, "bildir") as b, mock.patch.object(etiket, "yayinla"):
            self.assertEqual(etiket.main(["renk", "mavi", "/yok/1", "/yok/2", self.dosya("a")]), 1)
        b.assert_called_once_with("Bu öğe artık yerinde yok.")

    def test_menu_renklerle_ayni(self):
        menu = (KOK / "usr/share/kio/servicemenus/arristo-renk.desktop").read_text()
        for r in ad.RENKLER:
            self.assertIn(f"Name={r.ad}\n", menu)
            self.assertIn(f"Exec=/usr/bin/arristo-etiket renk {r.kimlik} %F\n", menu)
            self.assertTrue((KOK / f"usr/share/icons/hicolor/scalable/apps/{r.nokta_simgesi}.svg").exists())
            self.assertTrue((KOK / f"usr/share/icons/Arristo/scalable/places/{r.klasor_simgesi}.svg").exists())


class Dolphin(Temel):
    def setUp(self):
        super().setUp()
        self.g = self.k / ".veri/dolphin/view_properties/global"

    def roller(self):
        return ad.Ayar((self.g / ".directory").read_text()).al("Dolphin", "VisibleRoles")

    def isaret(self, deger=None):
        d = self.k / ".ayar/arristo/dosya-surumu"
        if deger:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_text(deger + "\n")
        return d.read_text().strip()

    def test_noktasiz_yeni_kullanici_bir_kez(self):
        self.assertTrue(ad.dolphin_etiketlerini_ayarla(False))
        d = self.g / ".directory"
        self.assertEqual(d.read_text(), "[Dolphin]\nVersion=4\nVisibleRoles=Icons_text,Icons_tags\n")
        d.unlink()
        self.assertFalse(ad.dolphin_etiketlerini_ayarla(False))
        self.assertFalse(d.exists())

    def test_eski_ayar_korunur(self):
        self.g.mkdir(parents=True)
        os.setxattr(self.g, ad.GORUNUM_OZNITELIGI, b"[Dolphin]\nVersion=4\nViewMode=1\nVisibleRoles=Icons_text,Icons_size\n")
        self.assertTrue(ad.dolphin_etiketlerini_ayarla(False))
        self.assertEqual(os.getxattr(self.g, ad.GORUNUM_OZNITELIGI),
                         b"[Dolphin]\nVersion=4\nViewMode=1\nVisibleRoles=Icons_text,Icons_size,Icons_tags\n")
        self.assertFalse((self.g / ".directory").exists())
        self.assertTrue(ad.dolphin_etiketlerini_ayarla(True))
        self.assertEqual(os.getxattr(self.g, ad.GORUNUM_OZNITELIGI),
                         b"[Dolphin]\nVersion=4\nViewMode=1\nVisibleRoles=Icons_text,Icons_size\n")

    def test_nokta_varsa_yeni_kullanicida_yazi_acilmaz(self):
        self.assertFalse(ad.dolphin_etiketlerini_ayarla(True))
        self.assertFalse(self.g.exists())
        self.assertEqual(self.isaret(), "nokta")
        # Sonraki sürümde eklenti derlenemezse yazı geri gelir
        self.assertTrue(ad.dolphin_etiketlerini_ayarla(False))
        self.assertEqual(self.roller(), "Icons_text,Icons_tags")

    def test_ilk_surumde_actigimiz_kapanir(self):
        ad.dolphin_etiketlerini_ayarla(False)
        self.isaret("1")
        self.assertFalse(ad.dolphin_etiketlerini_ayarla(False))
        self.assertTrue(ad.dolphin_etiketlerini_ayarla(True))
        self.assertEqual(self.roller(), "Icons_text")
        self.assertFalse(ad.dolphin_etiketlerini_ayarla(True))

    def test_kullanicinin_secimine_dokunulmaz(self):
        for durum, roller in ((None, "Icons_text,Icons_tags"), ("1", "Icons_tags,Icons_size"), ("yazi", "Icons_text")):
            with self.subTest(durum=durum):
                self.isaret(durum or "x")
                if durum is None:
                    (self.k / ".ayar/arristo/dosya-surumu").unlink()
                self.g.mkdir(parents=True, exist_ok=True)
                (self.g / ".directory").write_text(f"[Dolphin]\nVisibleRoles={roller}\n")
                for nokta in (True, False, True):
                    self.assertFalse(ad.dolphin_etiketlerini_ayarla(nokta))
                self.assertEqual(self.roller(), roller)
                self.assertEqual(self.isaret(), "kullanici")


OSTREE = r"""
60 1 0:40 / / ro,relatime shared:1 - composefs composefs ro
61 60 0:38 / /sysroot ro,relatime - btrfs /dev/nvme0n1p3 rw,subvol=/root
62 60 0:38 /v /var rw,relatime shared:2 - btrfs /dev/nvme0n1p3 rw
63 62 0:38 /h /var/home rw,relatime shared:3 - btrfs /dev/nvme0n1p3 rw
64 60 259:2 / /boot rw - ext4 /dev/nvme0n1p2 rw
65 64 259:1 / /boot/efi rw - vfat /dev/nvme0n1p1 rw
66 62 8:1 / /var/mnt/Oyun\040Diski rw - ext4 /dev/sda1 rw
67 60 8:17 / /run/media/u/BERA rw - exfat /dev/sdb1 rw
68 60 7:0 / /run/media/u/kalip rw - squashfs /dev/loop0 ro
"""


class Diskler(unittest.TestCase):
    def test_ostree_diski_bir_kez(self):
        liste = ad.baglamalar(OSTREE)
        adaylar = [
            ad.Disk("BERA", "/run/media/u/BERA", None, True),
            ad.Disk("fedora", "/var/home", "/dev/nvme0n1p3"),
            ad.Disk("boot2", None, "/dev/nvme0n1p1"),
            ad.Disk("EFI System Partition", None, "/dev/sdc1"),
            ad.Disk("512 GB Birim", None, "/dev/sdc2"),
        ]
        with mock.patch("os.path.realpath", side_effect=lambda y: y):
            sonuc = ad.diskleri_sec(liste, adaylar, "/var/home/u")
        self.assertEqual([(d.ad, d.yol) for d in sonuc], [
            ("Sistem diski", "/"), ("BERA", "/run/media/u/BERA"), ("Disk", None),
            ("Oyun Diski", "/var/mnt/Oyun Diski")])

    def test_ayri_ev_diski(self):
        liste = ad.baglamalar(OSTREE.replace("btrfs /dev/nvme0n1p3 rw\n64", "btrfs /dev/sdz1 rw\n64"))
        with mock.patch("os.path.realpath", side_effect=lambda y: y):
            adlar = [d.ad for d in ad.diskleri_sec(liste, [], "/var/home/u")]
        self.assertEqual(adlar[:2], ["Sistem diski", "Kişisel dosyalar"])

    def test_yazilar(self):
        d = ad.Disk("x", "/x")
        d.bos, d.toplam = 3_400_000_000, 32_000_000_000
        self.assertEqual(d.yazi, "3,4 GB boş, toplam 32 GB")
        self.assertFalse(d.dolmak_uzere)
        d.bos = 1_000_000_000
        self.assertTrue(d.dolmak_uzere)
        self.assertEqual(ad.disk_adi("A1B2-C3D4", True), "USB bellek")

    def test_arama_adresi(self):
        self.assertEqual(ad.arama_adresi("ş&#", "/home/a b"),
                         "filenamesearch:/?search=%C5%9F%26%23&url=file%3A%2F%2F%2Fhome%2Fa%2520b&title=Arama%3A%20%C5%9F%26%23")


if __name__ == "__main__":
    unittest.main()
