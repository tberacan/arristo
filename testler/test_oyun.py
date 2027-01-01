"""Oyun algılama, gösterge düğmesi, DNS seçenekleri, sol çubuk ve zaten kurulu uyarısı."""
import ipaddress
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import unittest.mock
import xml.etree.ElementTree as ET
from pathlib import Path

SISTEM = Path(__file__).resolve().parent.parent / "system_files"
sys.path.insert(0, str(SISTEM / "usr/share/arristo/python"))
import arristo_dns as dns  # noqa: E402
import arristo_dosya as dosya  # noqa: E402
import arristo_kurulum as ak  # noqa: E402
import arristo_oyun as o  # noqa: E402


class Gecici(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.k = Path(t.name)


class Algilama(Gecici):
    def surec(self, pid, ad, komut=b"", ortam=b"", basla=5):
        p = self.k / str(pid)
        p.mkdir(exist_ok=True)
        (p / "stat").write_text(f"{pid} ({ad}) S " + " ".join(["0"] * 18) + f" {basla} 0")
        (p / "cmdline").write_bytes(komut)
        (p / "environ").write_bytes(ortam)

    def test_tanima(self):
        t = o.Tarayici(self.k)
        self.surec(10, "steam", b"steam\0-silent")
        self.surec(11, "bash", b"bash\0")
        self.assertEqual(t.tara(), [])
        self.surec(12, "reaper", b"/x/reaper\0SteamLaunch\0AppId=620\0--\0oyun.exe")
        self.assertEqual(t.tara(), [12])
        # aynı pid başka programa dönüşürse yeniden bakılır
        self.surec(11, "oyun) x", ortam=b"A=1\0HEROIC_APP_NAME=Fortuna\0")
        self.assertEqual(sorted(t.tara()), [11, 12])
        for p in (11, 12):
            for f in (self.k / str(p)).iterdir():
                f.unlink()
            (self.k / str(p)).rmdir()
        self.assertEqual(t.tara(), [])

    def test_oyunun_kendisi(self):
        """Steam'in yardımcıları kaldıysa oyun kapanmış sayılır."""
        kur = {1: (0, "systemd"), 12: (1, "reaper"), 13: (12, "pv-adverb"), 14: (13, "wineserver"), 15: (13, "explorer.exe"),
               30: (1, "firefox")}
        self.assertFalse(o.oyun_penceresi_var([12], kur))
        self.assertTrue(o.oyun_penceresi_var([12], {**kur, 16: (13, "witcher3.exe")}))
        self.assertTrue(o.oyun_penceresi_var([12], {**kur, 16: (12, "hades2")}))
        self.assertFalse(o.oyun_penceresi_var([], {**kur, 16: (13, "witcher3.exe")}))
        # Heroic ve Lutris'te oyun süreci doğrudan bulunur
        self.assertTrue(o.oyun_penceresi_var([40], {40: (1, "Fortuna.exe")}))

    def test_surecler(self):
        self.surec(20, "a) b")
        (self.k / "21").mkdir()
        (self.k / "21/stat").write_text("21 (olu) Z 20 " + " ".join(["0"] * 30))
        self.assertEqual(o.surecler(self.k), {20: (0, "a) b")})


class Izleyici(Gecici):
    def setUp(self):
        super().setUp()
        import importlib.machinery
        import importlib.util
        try:
            os.environ["XDG_RUNTIME_DIR"] = os.environ.get("XDG_RUNTIME_DIR") or str(self.k)
            y = importlib.machinery.SourceFileLoader("izleyici", str(SISTEM / "usr/libexec/arristo-oyun-izleyici"))
            os.environ["ARRISTO_PYTHON"] = str(SISTEM / "usr/share/arristo/python")
            self.m = importlib.util.module_from_spec(importlib.util.spec_from_loader("izleyici", y))
            y.exec_module(self.m)
        except (ImportError, ValueError) as h:
            self.skipTest(f"gi yok: {h}")
        self.i = self.m.Izleyici.__new__(self.m.Izleyici)
        self.i.oyunda = self.i.basladi = False
        self.i.bos, self.i.biten, self.olay = 0, set(), []
        self.m.ISARET = self.k / "isaret"

        def basla():
            self.i.oyunda = True
            self.m.ISARET.touch()
            self.olay.append("basla")

        def bitir():
            self.i.oyunda, self.i.bos = False, 0
            self.olay.append("bitir")
        self.i.basla, self.i.bitir = basla, bitir
        self.i.tarayici = self

    def tara(self):
        return self.pidler

    def adim(self, pidler, oyun, kac=1):
        self.pidler = pidler
        with mock.patch.object(self.m.o, "surecler", lambda: {}), \
                mock.patch.object(self.m.o, "oyun_penceresi_var", lambda p, s: oyun):
            for _ in range(kac):
                self.i.tara()

    def test_akis(self):
        self.adim([], False, 3)
        self.adim([12], False, 30)       # Proton hazırlanıyor, oyun daha yok
        self.assertEqual(self.olay, ["basla"])
        self.adim([12], True, 5)
        self.adim([12], False, 2)        # başlatıcıdan oyuna geçiş
        self.adim([12], True, 5)
        self.assertEqual(self.olay, ["basla"])
        self.adim([12], False, 3)        # oyun kapandı, yardımcıları duruyor
        self.assertEqual(self.olay, ["basla", "bitir"])
        self.adim([12], False, 20)
        self.assertEqual(self.olay, ["basla", "bitir"])
        self.adim([12], True)            # geç açılan oyun
        self.assertEqual(self.olay[-1], "basla")
        self.adim([], False, 3)
        self.adim([50], False)           # yeni oyun
        self.assertEqual(self.olay[-2:], ["bitir", "basla"])


class Gosterge(Gecici):
    def calistir(self, is_):
        subprocess.run(["bash", str(SISTEM / "usr/libexec/arristo-gosterge"), is_], check=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(self.k),
                            "ARRISTO_GOSTERGE": str(SISTEM / "usr/share/arristo/oyun/gosterge.conf")})

    def test_ac_kapat(self):
        d = self.k / ".config/arristo/gosterge.conf"
        self.calistir("hazirla")
        ilk, no = d.read_text(), d.stat().st_ino
        self.assertIn("\nno_display\n", ilk, "gizli başlar")
        self.calistir("degistir")
        self.assertNotIn("no_display", d.read_text())
        self.calistir("degistir")
        self.assertIn("no_display\n", d.read_text())
        self.assertEqual(set(d.read_text().split("\n")), set(ilk.split("\n")))
        self.assertEqual(d.stat().st_ino, no, "MangoHud izlemeyi kaybetmesin diye dosya yerinde yazılır")


class Dns(Gecici):
    def test_secenekler(self):
        for s in dns.SECENEKLER:
            for a in s.sunucular.split():
                ip, _, ad = a.partition("#")
                ipaddress.ip_address(ip)
                self.assertTrue(ad)
            f = self.k / s.kimlik
            f.write_text(dns.icerik(s.kimlik))
            self.assertEqual(dns.simdiki(f), s.kimlik)
        self.assertEqual(dns.simdiki(self.k / "yok"), "cloudflare")
        (self.k / "elle").write_text("[Resolve]\nDNS=10.0.0.1\n")
        self.assertEqual(dns.simdiki(self.k / "elle"), "")

    def test_varsayilan_sistem_dosyasiyla_ayni(self):
        sistem = (SISTEM / "usr/lib/systemd/resolved.conf.d/50-arristo-dns.conf").read_text()
        self.assertIn(dns.SECENEK["cloudflare"].sunucular, sistem)

    def test_yardimci_baska_sey_kabul_etmez(self):
        for arg in ([], ["8.8.8.8"], ["google", "x"], ["../etc"]):
            s = subprocess.run([sys.executable, "-c",
                                f"import sys,runpy; sys.path.insert(0,{str(SISTEM / 'usr/share/arristo/python')!r}); "
                                f"m=runpy.run_path({str(SISTEM / 'usr/libexec/arristo-dns-yardimci')!r}); sys.exit(m['main']({arg!r}))"])
            self.assertEqual(s.returncode, 2, arg)


class SolCubuk(unittest.TestCase):
    KLASOR = {"DOWNLOAD": "/home/b/İndirilenler", "DOCUMENTS": "/home/b/Belgeler"}

    def adresler(self, xml):
        return [b.get("href") for b in ET.fromstring(xml).findall("bookmark")]

    def test_bastan(self):
        a = self.adresler(dosya.sol_cubuk("", "/home/b", self.KLASOR))
        self.assertEqual(a[0], "file:///home/b")
        self.assertEqual([x for x in a if x.startswith("tags")][0], "tags:/")
        self.assertEqual(a[-1], "tags:/")

    def test_kullanicininki_kalir_tekrar_etmez(self):
        bir = dosya.sol_cubuk("", "/home/b", self.KLASOR)
        kendi = bir.replace("</xbel>", '<bookmark href="file:///oyunlar"><title>Oyunlar</title></bookmark></xbel>')
        iki = dosya.sol_cubuk(kendi, "/home/b", self.KLASOR)
        a = self.adresler(iki)
        self.assertIn("file:///oyunlar", a)
        self.assertEqual(len(a), len(self.adresler(bir)) + 1)
        gizli = [b for b in ET.fromstring(iki).findall("bookmark") if "IsHidden>true" in ET.tostring(b, "unicode")]
        self.assertEqual(len(gizli), len(dosya.RENKLER) + 1)


class RenkBaglari(Gecici):
    def test_kullanilan_renk(self):
        with unittest.mock.patch.dict(os.environ, XDG_DATA_HOME=str(self.k)):
            self.assertFalse(dosya.renk_baglarini_yenile({"mor"}), "dosya yokken sessizce geçer")
            f = self.k / "user-places.xbel"
            f.write_text(dosya.sol_cubuk("", "/home/b", {}))
            self.assertTrue(dosya.renk_baglarini_yenile({"mor"}))
            self.assertFalse(dosya.renk_baglarini_yenile({"mor"}))
            a = [b.get("href") for b in ET.parse(f).getroot().findall("bookmark")]
            self.assertEqual(a.count("tags:/Mor"), 2)
            self.assertEqual(a.count("tags:/"), len(dosya.RENKLER), "6 kullanılmayan renk ve gizli liste")


class ZatenKurulu(Gecici):
    def test_tanima(self):
        for ad, beklenen in (("SteamSetup.exe", "Steam"), ("EpicInstaller-15.17.1.msi", "Heroic Games Launcher"),
                             ("GOG_Galaxy_2.0.exe", "Heroic Games Launcher"), ("Firefox Setup 130.0.exe", "Firefox"),
                             ("Notepad.exe", None)):
            f = self.k / ad
            f.write_bytes(b"MZ" + b"\0" * 300)
            d = ak.incele(f)
            self.assertEqual(d.hazir[0] if d.hazir else None, beklenen, (ad, d.ad))
            self.assertEqual(d.kurulabilir, beklenen is None, ad)


if __name__ == "__main__":
    unittest.main()
