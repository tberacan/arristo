"""Karşılama ekibinin testleri. İnternet kullanmaz; flatpak ve KDE komutları sahtedir."""
import configparser
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
sys.path.insert(0, str(SISTEM / "usr/share/arristo/python"))
import arristo_karsilama as k  # noqa: E402
import arristo_kurulum as ak  # noqa: E402

# Hangi adla çağrıldıysa onu taklit eder, çağrıları günlüğe yazar
SAHTE = r'''#!%s -IS
import json, os, sys, time
from pathlib import Path
D = Path(os.environ["SAHTE"]); ad, a = Path(sys.argv[0]).name, sys.argv[1:]
with open(D / "gunluk", "a") as g: g.write(json.dumps([ad, *a]) + "\n")
ayar = json.loads((D / "ayar.json").read_text())
def sec(s): return a[a.index(s) + 1]
if ad == "flatpak":
    kurulu = D / "kurulu"; liste = kurulu.read_text().split() if kurulu.exists() else []
    if a[0] == "list": print("\n".join(liste))
    if a[0] == "remotes": print(ayar.get("depolar", "flathub"))
    if a[0] == "remote-ls":
        if ayar.get("cevrimdisi"): sys.exit(1)
        print("com.spotify.Client\t160.4\u00a0MB\t1.2\u00a0GB\norg.baska.Program\t1.0 MB\t2.0 MB\norg.gimp.GIMP\tbozuk\t1 MB")
    if a[0] == "info": sys.exit(0 if a[-1] in liste else 1)
    if a[0] == "install":
        for p in (10, 55, 100): print("\rInstalling 1/1… %%d%%%%" %% p, end="", flush=True); time.sleep(0.02)
        if ayar.get("yavas"): time.sleep(20)
        hata = ayar.get("hatalar", {}).get(a[-1])
        if hata: print("\nerror: " + hata); sys.exit(1)
        if not ayar.get("yalanci"): kurulu.write_text("\n".join([*liste, a[-1]]))
if ad == "locale": print("C.utf8\ntr_TR.utf8" + ("" if ayar.get("ingilizce_yok") else "\nen_US.utf8"))
if ad in ("kreadconfig6", "kwriteconfig6"):
    kf = D / "kde.json"; kde = json.loads(kf.read_text()) if kf.exists() else {}
    yer = "/".join((sec("--file"), sec("--group"), sec("--key")))
    if ad == "kreadconfig6": print(kde.get(yer, ""))
    else:
        if ayar.get("kde_bozuk"): sys.exit(1)
        kde.pop(yer, None)
        if "--delete" not in a: kde[yer] = a[a.index("--") + 1]
        kf.write_text(json.dumps(kde))
if ad == "arristo-mod":
    print(ayar.get("mod", "standart") if a[0] == "durum" else ayar.get("takili", a[0]))
    if ayar.get("eksik"): print("eksik: " + ayar["eksik"])
''' % sys.executable
KOMUTLAR = ("flatpak", "locale", "kreadconfig6", "kwriteconfig6", "arristo-mod", "busctl")


class Temel(unittest.TestCase):
    def setUp(self):
        g = tempfile.TemporaryDirectory()
        self.addCleanup(g.cleanup)
        self.d = Path(g.name)
        (self.d / "bin").mkdir()
        (self.d / "sahte").write_text(SAHTE)
        (self.d / "sahte").chmod(0o755)
        for ad in KOMUTLAR:
            (self.d / "bin" / ad).symlink_to(self.d / "sahte")
        self.ayar()
        ortam = {"PATH": f"{self.d / 'bin'}:{os.environ['PATH']}", "SAHTE": str(self.d), "HOME": str(self.d),
                 "LANG": "tr_TR.UTF-8", **{f"XDG_{x}_HOME": str(self.d / x.lower()) for x in
                                          ("CONFIG", "DATA", "CACHE")}}
        yama = mock.patch.dict(os.environ, ortam)
        yama.start()
        self.addCleanup(yama.stop)
        os.environ.pop("LANGUAGE", None)

    def ayar(self, **a):
        (self.d / "ayar.json").write_text(json.dumps(a))

    def gunluk(self, ad=None):
        yol = self.d / "gunluk"
        hepsi = [json.loads(s) for s in yol.read_text().splitlines()] if yol.exists() else []
        return [g for g in hepsi if ad in (None, g[0])]

    def kde(self):
        return json.loads((self.d / "kde.json").read_text())


class BirKez(Temel):
    def test_isaret(self):
        self.assertFalse(k.goruldu_mu())
        k.goruldu()
        self.assertTrue(k.goruldu_mu())
        with mock.patch.object(k, "SURUM", "2"):
            self.assertFalse(k.goruldu_mu())

    def test_gorulduyse_pencere_acilmaz(self):
        k.goruldu()
        betik = (SISTEM / "usr/bin/arristo-karsilama").read_text("utf-8")
        self.assertIn("k.goruldu()  # kullanıcı kapattı", betik)
        s = subprocess.run([sys.executable, str(SISTEM / "usr/bin/arristo-karsilama"), "--ilk"], timeout=30,
                           env={**os.environ, "ARRISTO_PYTHON": str(SISTEM / "usr/share/arristo/python"),
                                "PYTHONDONTWRITEBYTECODE": "1", "DISPLAY": "", "WAYLAND_DISPLAY": ""}, check=False)
        self.assertEqual(s.returncode, 0)

    def test_masaustu_hazir(self):
        dizin = self.d / "config/arristo"
        dizin.mkdir(parents=True)
        (dizin / "gorunum-parcalar").write_text("konsole\n")
        self.assertFalse(k.masaustu_hazir_mi(), "düzen kurulmadan açılmamalı")
        (dizin / "gorunum-surumu").write_text("1\n")
        simdi = time.time()
        self.assertFalse(k.masaustu_hazir_mi(simdi=simdi + 3), "parçalar hâlâ ekleniyor olabilir")
        self.assertTrue(k.masaustu_hazir_mi(simdi=simdi + 20))

    def test_gorunum_kurulamazsa_yine_acilir(self):
        self.assertFalse(k.masaustunu_bekle(en_cok=0.2, adim=0.05))

    def test_gorunum_betigi_ayni_dosyalari_yaziyor(self):
        """arristo-gorunum dosya adlarını değiştirirse karşılama hep geç açılır."""
        betik = (SISTEM / "usr/libexec/arristo-gorunum").read_text("utf-8")
        self.assertIn('"$AYAR/arristo/gorunum-surumu"', betik)
        self.assertIn('"$AYAR/arristo/gorunum-parcalar"', betik)


class DilKlavye(Temel):
    def test_klavye(self):
        k.klavye_sec("trf")
        self.assertEqual(self.kde(), {"kxkbrc/Layout/VariantList": "f", "kxkbrc/Layout/LayoutList": "tr",
                                      "kxkbrc/Layout/Use": "true"})
        self.assertEqual(k.klavye(), "trf")
        self.assertTrue(all("--notify" in g for g in self.gunluk("kwriteconfig6")))
        k.klavye_sec("trq")
        self.assertNotIn("kxkbrc/Layout/VariantList", self.kde())
        self.assertEqual(k.klavye(), "trq")

    def test_taninmayan_klavye(self):
        (self.d / "kde.json").write_text(json.dumps({"kxkbrc/Layout/LayoutList": "tr,us"}))
        self.assertEqual(k.klavye(), "")

    def test_dil(self):
        self.assertEqual(k.dil(), "tr")
        k.dil_sec("en")
        self.assertEqual(self.kde(), {"plasma-localerc/Formats/LANG": "en_US.UTF-8",
                                      "plasma-localerc/Translations/LANGUAGE": "en_US"})
        self.assertEqual((k.dil(), k.acik_dil()), ("en", "tr"))

    def test_olmayan_dil_yazilmaz(self):
        self.ayar(ingilizce_yok=True)
        with self.assertRaises(ak.Hata):
            k.dil_sec("en")
        self.assertFalse((self.d / "kde.json").exists())

    def test_yazilamazsa_hata(self):
        self.ayar(kde_bozuk=True)
        with self.assertRaises(ak.Hata):
            k.klavye_sec("trf")


class Modlar(Temel):
    def test_mod(self):
        self.assertEqual(k.mod(), ("standart", ""))
        self.ayar(eksik="ekranı kısma")
        self.assertEqual(k.mod_sec("eco"), ("eco", "ekranı kısma"))

    def test_gecmediyse_gecti_denmez(self):
        self.ayar(takili="standart")
        with self.assertRaises(ak.Hata):
            k.mod_sec("oyun")


class Programlar(Temel):
    spotify = next(p for p in k.PROGRAMLAR if p.kimlik == "com.spotify.Client")

    def test_liste(self):
        self.assertTrue(all(ak.FLATPAK_KIMLIK.fullmatch(p.kimlik) for p in k.PROGRAMLAR))
        secili = {p.ad for p in k.PROGRAMLAR if p.secili}
        self.assertEqual(secili, {"Heroic Games Launcher", "Discord", "OBS Studio", "LibreOffice", "Spotify", "Bottles (Şişeler)", "Boxes (Kutular)"})
        self.assertIn("Erken aşamada", next(p for p in k.PROGRAMLAR if p.kaynak == "artcraft").aciklama)
        for s in (*(p.simge for p in k.PROGRAMLAR), "steam"):
            self.assertTrue((SISTEM / f"usr/share/arristo/karsilama/{s}.svg").is_file(), s)

    def test_boyut(self):
        self.assertEqual(k.boyut_coz("160.4\u00a0MB"), 160_400_000)
        self.assertEqual(k.boyut_coz("1.2 GB"), 1_200_000_000)
        self.assertIsNone(k.boyut_coz("?"))
        self.assertEqual([k.boyut_yaz(x) for x in (324_000_000, 1_294_000_000, 2 * 10 ** 9, 10)],
                         ["324 MB", "1,3 GB", "2 GB", "1 MB"])
        self.assertEqual(k.boyutlar(), {"com.spotify.Client": (160_400_000, 1_200_000_000)})
        self.ayar(cevrimdisi=True)
        self.assertEqual(k.boyutlar(), {})

    def test_yer(self):
        boyut = {"a": (100, 300)}
        self.assertEqual(k.yer_hesabi([], boyut), (0, 0, False))
        self.assertEqual(k.yer_hesabi(["a", "b"], boyut), (100, 300 + k.BILINMEYEN + k.PAY, True))

    def test_kurulum(self):
        oranlar = []
        k.flathub_kur(self.spotify, ilerle=oranlar.append)
        self.assertEqual(oranlar[-1], 1)
        komut = next(g for g in self.gunluk("flatpak") if g[1] == "install")
        self.assertEqual(komut[1:], ["install", "--system", "-y", "--or-update", "--app", "flathub",
                                     "com.spotify.Client"])
        self.assertEqual(k.kurulu_olanlar(), {"com.spotify.Client"})

    def test_basari_dogrulanir(self):
        self.ayar(yalanci=True)  # flatpak 0 döndü ama program yok
        with self.assertRaises(ak.Hata):
            k.flathub_kur(self.spotify)

    def test_magaza_adresi_eksikse_eklenir(self):
        self.ayar(depolar="fedora")
        with mock.patch.object(ak, "FLATHUB", str(self.d / "ayar.json")):
            k.flathub_kur(self.spotify)
        self.assertIn(["flatpak", "remote-add", "--system", "--if-not-exists", "flathub",
                       str(self.d / "ayar.json")], self.gunluk("flatpak"))

    def test_hata_metinleri(self):
        for cikti, beklenen in (("error: Unable to load summary: [6] Could not resolve hostname", "İnternete"),
                                ("error: Flatpak system operation Deploy not allowed for user", "yönetici"),
                                ("error: No space left on device", "yer yok"),
                                ("error: GPG verification failed", "doğrulanamadı"),
                                ("error: Nothing matches x in remote flathub", "bulunamadı"),
                                ("tuhaf bir şey", "Kurulamadı")):
            self.assertIn(beklenen, k.hata_metni(cikti), cikti)


class SiraTesti(Temel):
    def sira(self, **ek):
        bitti = threading.Event()
        return k.Sira(bitti=bitti.set, **ek), bitti

    def test_biri_olmazsa_digerleri_kurulur(self):
        self.ayar(hatalar={"com.discordapp.Discord": "[6] Could not resolve hostname"})
        sira, bitti = self.sira()
        sira.ekle(["com.discordapp.Discord", "com.spotify.Client"])
        self.assertTrue(bitti.wait(20))
        self.assertEqual(sira.durum["com.spotify.Client"].ad, "kuruldu")
        d = sira.durum["com.discordapp.Discord"]
        self.assertEqual((d.ad, "İnternete" in d.mesaj), ("hata", True))
        self.assertEqual(sira.ozet(), (1, 1, 2, 1.0))
        self.assertFalse(sira.calisiyor)
        # Tekrar dene
        self.ayar()
        bitti.clear()
        sira.ekle(["com.discordapp.Discord"])
        self.assertTrue(bitti.wait(20))
        self.assertEqual(sira.durum["com.discordapp.Discord"].ad, "kuruldu")

    def test_durdur(self):
        self.ayar(yavas=True)
        sira, bitti = self.sira()
        sira.ekle(["com.discordapp.Discord", "com.spotify.Client"])
        time.sleep(0.5)
        sira.durdur()
        self.assertTrue(bitti.wait(15))
        self.assertEqual({d.ad for d in sira.durum.values()}, {"yok"})

    def test_beklenmeyen_hata_sirayi_kilitlemez(self):
        def bozuk(*_):
            raise RuntimeError("x")
        sira, bitti = self.sira(kurucular={"flathub": bozuk})
        sira.ekle(["com.discordapp.Discord", "com.spotify.Client"])
        self.assertTrue(bitti.wait(10))
        self.assertEqual(sira.ozet()[:3], (0, 2, 2))

    def test_kurulu_olan_yeniden_kurulmaz(self):
        sira, _ = self.sira()
        sira.kurulu_isaretle({"com.spotify.Client"})
        sira.ekle(["com.spotify.Client"])
        self.assertFalse(sira.calisiyor)


class Yanit(io.BytesIO):
    def __init__(self, veri=b"", adres=""):
        super().__init__(veri)
        self.adres, self.headers = adres, {"Content-Length": str(len(veri))}

    def geturl(self):
        return self.adres


class ArtCraft(Temel):
    program = next(p for p in k.PROGRAMLAR if p.kaynak == "artcraft")

    def setUp(self):
        super().setUp()
        self.ad = f"artcraft-launcher-1.2.3-linux-{platform.machine()}.flatpak"
        self.icerik = b"flatpak\0" + bytes(5000)
        self.ozet = hashlib.sha256(self.icerik).hexdigest()

    def ag(self, adres):
        if adres == k.ARTCRAFT_SAYFASI:
            return Yanit(adres=f"{k.ARTCRAFT_KOKU}/tag/v1.2.3")
        self.assertTrue(adres.startswith(f"{k.ARTCRAFT_KOKU}/download/v1.2.3/"), adres)
        if adres.endswith("/SHA256SUMS.txt"):
            return Yanit(f"{'0' * 64}  baska.deb\n{self.ozet}  {self.ad}\n".encode())
        return Yanit(self.icerik)

    def test_indir(self):
        yol, surum = k.artcraft_indir(self.d, ac=self.ag)
        self.assertEqual((yol.read_bytes(), surum), (self.icerik, "1.2.3"))

    def test_ozet_tutmazsa_kurulmaz(self):
        self.ozet = "1" * 64
        with self.assertRaisesRegex(ak.Hata, "bozuk çıktı"):
            k.artcraft_indir(self.d, ac=self.ag)

    def test_ozet_yoksa_sayfaya_yonlendirir(self):
        self.ad = "baska.flatpak"
        with self.assertRaisesRegex(ak.Hata, "İndirme sayfası"):
            k.artcraft_indir(self.d, ac=self.ag)

    def test_yabanci_adres_izlenmez(self):
        for adres in ("http://github.com/x", "https://github.com.kotu.org/x", "https://kotu.org"):
            with self.assertRaises(ak.Hata):
                k._ac(adres)
            with self.assertRaises(ak.Hata):
                k._Yonlendirme().redirect_request(None, None, 302, "", {}, adres)
        self.assertTrue(k._guvenli_adres("https://release-assets.githubusercontent.com/x"))

    def test_baska_program_cikarsa_kurulmaz(self):
        sahte = ak.Dosya(Path("x"), tur="flatpak", flatpak_kimlik="org.baska.Program")
        with mock.patch.object(k, "artcraft_indir", return_value=(Path("x"), "1.2.3")), \
                mock.patch.object(ak, "incele", return_value=sahte), \
                mock.patch.object(ak, "flatpak_kur") as kur:
            with self.assertRaises(ak.Hata):
                k.artcraft_kur(self.program)
            kur.assert_not_called()

    def test_kurulum_ve_temizlik(self):
        d = ak.Dosya(self.d / "x.flatpak", tur="flatpak", flatpak_kimlik=k.ARTCRAFT, kaynak_kimlik=k.ARTCRAFT)
        with mock.patch.object(k, "_ac", self.ag), mock.patch.object(ak, "incele", return_value=d), \
                mock.patch.object(k, "kurulu_mu", return_value=True), \
                mock.patch.object(k.artcraft_indir, "__defaults__", (None, None, self.ag)):
            k.artcraft_kur(self.program)
        kayit = ak._kayit_oku()["artcraft-launcher"]
        self.assertEqual((kayit["tur"], kayit["flatpak"], kayit["surum"]), ("flatpak", k.ARTCRAFT, "1.2.3"))
        self.assertEqual(list(ak.onbellek().iterdir()), [])

    def test_internet_yok(self):
        with mock.patch.object(k, "artcraft_indir", side_effect=urllib.error.URLError("yok")):
            with self.assertRaisesRegex(ak.Hata, "İnternete"):
                k.artcraft_kur(self.program)


class Dosyalar(Temel):
    def test_masaustu_dosyalari(self):
        def oku(yol):
            c = configparser.ConfigParser(interpolation=None)
            c.optionxform = str
            c.read(SISTEM / yol, "utf-8")
            return c["Desktop Entry"]
        menu = oku("usr/share/applications/org.arristo.Karsilama.desktop")
        self.assertEqual((menu["Name"], menu["Exec"]), ("Karşılama", "/usr/bin/arristo-karsilama"))
        acilis = oku("etc/xdg/autostart/arristo-karsilama.desktop")
        self.assertEqual((acilis["Exec"], acilis["OnlyShowIn"]), ("/usr/bin/arristo-karsilama --ilk", "KDE;"))
        self.assertTrue((SISTEM / f"usr/share/icons/hicolor/scalable/apps/{menu['Icon']}.svg").is_file())

    def test_steam_girisi(self):
        self.assertFalse(k.steam_girisi_var())
        yol = self.d / "data/Steam/config"
        yol.mkdir(parents=True)
        (yol / "loginusers.vdf").write_text('"users"\n{\n\t"76561190000000000"\n\t{\n\t}\n}\n')
        self.assertTrue(k.steam_girisi_var())


if __name__ == "__main__":
    unittest.main()
