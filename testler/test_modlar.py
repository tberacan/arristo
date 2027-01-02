"""Modlar: gerçek arristo-mod betiği, sahte sistem komutlarıyla çalıştırılır."""
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
BETIK = SISTEM / "usr/bin/arristo-mod"
MODLAR = ("standart", "eco", "sneak", "oyun")

# Bütün sahte komutlar bu tek dosya. Hangi adla çağrıldıysa onu taklit eder, dünya.json'u değiştirir.
SAHTE = r'''#!%s -IS
import json, os, sys
from pathlib import Path
D = Path(os.environ["SAHTE_DUNYA"]); d = json.loads(D.read_text())
ad, a = Path(sys.argv[0]).name, sys.argv[1:]
with open(D.with_name("gunluk"), "a") as g: g.write(json.dumps([ad, *a]) + "\n")
def bitir(kod=0, cikti=None):
    if cikti is not None: print(cikti)
    D.write_text(json.dumps(d)); sys.exit(kod)
def js(tur, veri): bitir(0, json.dumps({"type": tur, "data": veri}))
def sec(s): return a[a.index(s) + 1]
if ad in ("kreadconfig6", "kwriteconfig6"):
    k = "/".join([sec("--file"), sec("--group"), sec("--key")])
    if ad == "kreadconfig6": bitir(0, d["ayar"].get(k, sec("--default")))
    if "--delete" in a: d["ayar"].pop(k, None)
    else: d["ayar"][k] = a[a.index("--") + 1]
    bitir()
if ad == "plasma-apply-colorscheme":
    if a[0] not in d["semalar"]: bitir(255, "Could not find theme")
    d["ayar"]["kdeglobals/General/ColorScheme"] = a[0]
    d["vurgulu"] = "kdeglobals/General/AccentColor" in d["ayar"]; bitir()
if ad == "plasma-changeicons": d["ayar"]["kdeglobals/Icons/Theme"] = a[0]; bitir()
if ad == "plasma-apply-wallpaperimage":
    if not d["plasma"]: bitir(1)
    for m in d["masalar"]: m.update(eklenti="org.kde.image", resim="file://" + a[0])
    bitir()
if ad == "pw-dump":
    bitir(0, json.dumps([{"id": 1, "type": "PipeWire:Interface:Core"}] + [
        {"id": s["id"], "info": {"props": {"media.class": s["sinif"], "node.name": n}}} for n, s in d["ses"].items()]))
if ad == "wpctl":
    s = [s for n, s in d["ses"].items() if str(s["id"]) == a[1] or (a[1].startswith("@") and s.get("vars") == a[1])]
    if not s: bitir(3)
    if a[0] == "get-volume": bitir(0, "Volume: 0.40" + (" [MUTED]" if s[0]["sessiz"] else ""))
    if not d.get("ses_bozuk"): s[0]["sessiz"] = a[2] == "1"
    bitir()
if ad == "balooctl6":
    if a[0] == "status":
        if d["baloo"] == "kapali": bitir(1, "Baloo is currently disabled. To enable, please run balooctl enable")
        bitir(0, "Baloo File Indexer is running\nIndexer state: " + ("Suspended" if d["baloo"] == "durmus" else "Idle"))
    d["baloo"] = {"suspend": "durmus", "resume": "calisiyor"}[a[0]]; bitir()
if ad == "pgrep": bitir(1)
if ad == "busctl":
    veri = [x for x in a if not x.startswith("--")]
    if veri[0] == "status": bitir(0 if d["plasma"] else 1)
    if veri[0] == "emit": d["yayin"] = d.get("yayin", 0) + 1; bitir()
    if "PowerProfiles" in veri[1]:
        if "--system" not in a or veri[1] not in d["guc_hizmetleri"]: bitir(1)
        if veri[0] == "set-property":
            if not d.get("guc_kilitli"): d["guc"] = veri[-1]
            bitir()
        if veri[-1] == "Profiles": js("aa{sv}", [{"Profile": {"type": "s", "data": p}} for p in d["profiller"]])
        js("s", d["guc"])
    if veri[1] == "org.kde.ScreenBrightness":
        if d["ekranlar"] is None: bitir(1)
        if veri[-1] == "DisplaysDBusNames": js("as", list(d["ekranlar"]))
        e = d["ekranlar"][veri[2].rsplit("/", 1)[1]]
        if veri[0] == "call":
            assert veri[4:6] == ["SetBrightness", "iu"], veri
            e["Brightness"] = int(veri[6]); bitir()
        js("s" if veri[-1] == "Label" else "i", e[veri[-1]])
    if veri[1] == "org.kde.plasmashell":
        if not d["plasma"]: bitir(1)
        b = veri[-1]
        if "JSON.stringify" in b: js("s", [json.dumps(d["masalar"])])
        if b.startswith("var k = "):
            k = json.JSONDecoder().raw_decode(b[8:])[0]
            for m in d["masalar"]:
                e = next((x for x in k if x["id"] == m["id"]), k[0]); m.update(eklenti=e["eklenti"], resim=e["resim"])
            js("s", [""])
        if b.startswith("var logo"):
            logo, mod = b.split('"')[1], b.split('"')[3]
            if d["logo"].startswith("arristo"): d["logo"] = logo
            d["parca"] = mod; js("s", [""])
sys.stderr.write("beklenmeyen: %%r" %% ([ad, *a],)); bitir(99)
''' % sys.executable
KOMUTLAR = ("kreadconfig6", "kwriteconfig6", "plasma-apply-colorscheme", "plasma-changeicons",
            "plasma-apply-wallpaperimage", "pw-dump", "wpctl", "balooctl6", "busctl", "pgrep")


def dunya(**degisen):
    return {
        "plasma": True, "logo": "arristo", "parca": "standart", "baloo": "calisiyor", "vurgulu": False,
        "semalar": ["Arristo", "ArristoEco", "ArristoSneak", "ArristoOyun", "Kendi Şemam"],
        "ayar": {"kdeglobals/General/ColorScheme": "Kendi Şemam", "kdeglobals/General/AccentColor": "200,100,50",
                 "kdeglobals/Icons/Theme": "Papirus", "kdeglobals/KDE/AnimationDurationFactor": "0.5",
                 "plasmanotifyrc/DoNotDisturb/Until": "2020,1,1,0,0,0"},
        "masalar": [{"id": 1, "eklenti": "org.kde.image", "resim": "file:///home/b/Resimler/kedi \"1\".jpg"},
                    {"id": 7, "eklenti": "org.kde.slideshow", "resim": "file:///x.png"}],
        "ses": {"hoparlor": {"id": 50, "sinif": "Audio/Sink", "sessiz": False, "vars": "@DEFAULT_AUDIO_SINK@"},
                "kulaklik": {"id": 51, "sinif": "Audio/Sink", "sessiz": True},
                "mikrofon": {"id": 60, "sinif": "Audio/Source", "sessiz": False, "vars": "@DEFAULT_AUDIO_SOURCE@"},
                "kayit": {"id": 70, "sinif": "Stream/Input/Audio", "sessiz": False}},
        "guc": "balanced", "profiller": ["power-saver", "balanced", "performance"],
        "guc_hizmetleri": ["org.freedesktop.UPower.PowerProfiles", "net.hadess.PowerProfiles"],
        "ekranlar": {"display0": {"Brightness": 9000, "MaxBrightness": 10000, "Label": "Dizüstü"},
                     "display1": {"Brightness": 30, "MaxBrightness": 100, "Label": "Monitör"}},
        **degisen}


class Ortam(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.k = Path(t.name)
        self.bin = self.k / "bin"
        self.bin.mkdir()
        sahte = self.k / "sahte.py"
        sahte.write_text(SAHTE, encoding="utf-8")
        sahte.chmod(0o755)
        for ad in KOMUTLAR:
            (self.bin / ad).symlink_to(sahte)
        self.kur()

    def kur(self, **d):
        self.koy(dunya(**d))
        shutil.rmtree(self.k / "ayar", ignore_errors=True)

    def koy(self, d):
        (self.k / "dunya.json").write_text(json.dumps(d))

    @property
    def d(self):
        return json.loads((self.k / "dunya.json").read_text())

    def mod(self, ad, kod=0):
        s = subprocess.run([sys.executable, str(BETIK), ad], capture_output=True, text=True, timeout=60,
                           env={"PATH": str(self.bin), "HOME": str(self.k), "XDG_CONFIG_HOME": str(self.k / "ayar"),
                                "SAHTE_DUNYA": str(self.k / "dunya.json"), "ARRISTO_GIRIS_BEKLE": "0", "LANG": "C.UTF-8"})
        self.assertEqual(s.returncode, kod, s.stderr)
        self.assertNotIn("Traceback", s.stderr)
        self.assertNotIn("beklenmeyen", s.stderr)
        return s.stdout.splitlines()

    def kayit(self):
        return json.loads((self.k / "ayar/arristo/mod-kayit.json").read_text())

    def moddaki(self, ad, d=None):
        d = d or self.d
        gorunum = "Arristo" + ad.capitalize()
        self.assertEqual(d["ayar"]["kdeglobals/General/ColorScheme"], gorunum)
        self.assertEqual(d["ayar"]["kdeglobals/Icons/Theme"], gorunum)
        self.assertFalse(d["vurgulu"])
        self.assertTrue(all(m["resim"] == f"file:///usr/share/wallpapers/{gorunum}" for m in d["masalar"]))
        self.assertEqual((d["logo"], d["parca"]), (f"arristo-{ad}", ad))
        self.assertEqual(d["guc"], {"eco": "power-saver", "sneak": "balanced", "oyun": "performance"}[ad])
        self.assertEqual(d["ayar"]["kdeglobals/KDE/AnimationDurationFactor"], "0" if ad == "eco" else "0.5")
        self.assertEqual([e["Brightness"] for e in d["ekranlar"].values()],
                         {"eco": [5000, 30], "sneak": [2000, 20], "oyun": [9000, 30]}[ad])
        self.assertEqual([s["sessiz"] for s in d["ses"].values()],
                         [True, True, True, False] if ad == "sneak" else [False, True, False, False])
        kadar = datetime(*map(int, d["ayar"]["plasmanotifyrc/DoNotDisturb/Until"].split(",")))
        self.assertEqual((kadar - datetime.now()).days > 300, ad in ("sneak", "oyun"))
        self.assertEqual(d["baloo"], "durmus" if ad == "oyun" else "calisiyor")


class Gecisler(Ortam):
    def test_butun_ikili_gecisler_ve_donus(self):
        for a, b in itertools.product(MODLAR[1:], repeat=2):
            with self.subTest(a=a, b=b):
                self.kur()
                ilk = self.d
                self.assertEqual(self.mod(a), [a])
                self.moddaki(a)
                self.assertEqual(self.mod(b), [b])
                self.moddaki(b)
                self.assertEqual(self.mod("durum"), [b])
                self.assertEqual(self.mod("standart"), ["standart"])
                self.assertEqual({**self.d, "vurgulu": False}, ilk)
                self.assertEqual(self.kayit(), {"kendi": {}, "eksik": []})

    def test_uzun_zincir_birikme_yapmaz(self):
        ilk = self.d
        for ad in ("eco", "oyun", "sneak", "eco", "sneak", "oyun", "giris", "eco", "standart", "standart"):
            self.mod(ad)
        self.assertEqual({**self.d, "vurgulu": False}, ilk)

    def test_ayni_mod_iki_kez(self):
        for ad in MODLAR[1:]:
            self.kur()
            self.mod(ad)
            kayit = self.kayit()
            self.mod(ad)
            self.moddaki(ad)
            self.assertEqual(self.kayit(), kayit)

    def test_hic_ayar_yokken(self):
        self.kur(ayar={}, masalar=[{"id": 1, "eklenti": "org.kde.image", "resim": ""}])
        self.mod("eco")
        self.mod("standart")
        self.assertEqual(self.d["ayar"], {"kdeglobals/General/ColorScheme": "Arristo", "kdeglobals/Icons/Theme": "Arristo"})
        self.assertEqual(self.d["masalar"][0]["resim"], "file:///usr/share/wallpapers/Arristo/")

    def test_standartta_kullanici_ayarina_dokunmaz(self):
        ilk = self.d
        self.mod("standart")
        self.assertEqual(self.d, ilk)

    def test_kayit_kaybolursa_mod_gorunumu_kendi_sanilmaz(self):
        self.mod("eco")
        shutil.rmtree(self.k / "ayar")
        self.mod("oyun")
        self.mod("standart")
        d = self.d
        self.assertEqual(d["ayar"]["kdeglobals/General/ColorScheme"], "Arristo")
        self.assertEqual(d["ayar"]["kdeglobals/Icons/Theme"], "Arristo")
        self.assertEqual(d["masalar"][0]["resim"], "file:///usr/share/wallpapers/Arristo/")
        self.mod("eco")
        shutil.rmtree(self.k / "ayar")
        self.mod("standart")
        self.assertEqual(self.d["ayar"]["kdeglobals/General/ColorScheme"], "Arristo")

    def test_kullanicinin_menu_simgesi_kalir(self):
        self.kur(logo="start-here")
        self.mod("eco")
        self.assertEqual(self.d["logo"], "start-here")


class KullanicininSecimi(Ortam):
    """Mod açıkken Ayarlar'dan yapılan değişiklik korunur."""
    GORUNUM = {"kdeglobals/General/ColorScheme": "Yeni Şema", "kdeglobals/Icons/Theme": "Breeze"}

    def kur(self, **d):
        super().kur(semalar=[*dunya()["semalar"], "Yeni Şema"], **d)

    def degistir(self, resim="file:///home/b/yeni.jpg", masa=0, eklenti="org.kde.image", **ayar):
        d = self.d
        d["ayar"].update(ayar)
        if resim:
            d["masalar"][masa].update(eklenti=eklenti, resim=resim)
        self.koy(d)

    def test_giriste_ustune_yazilmaz_cikinca_kalir(self):
        for ad in MODLAR[1:]:
            with self.subTest(mod=ad):
                self.kur()
                self.mod(ad)
                self.degistir(**self.GORUNUM)
                secilen = self.d
                for _ in range(2):
                    self.mod("giris")
                    d = self.d
                    self.assertEqual(d["masalar"], secilen["masalar"])
                    for k, v in self.GORUNUM.items():
                        self.assertEqual(d["ayar"][k], v)
                self.mod("standart")
                d = self.d
                self.assertEqual(d["masalar"][0]["resim"], "file:///home/b/yeni.jpg")
                self.assertEqual(d["masalar"][1], dunya()["masalar"][1])  # öteki ekran eski haline döner
                for k, v in self.GORUNUM.items():
                    self.assertEqual(d["ayar"][k], v)
                self.assertEqual(self.kayit(), {"kendi": {}, "eksik": []})

    def test_baska_moda_gecince_gorunum_gelir_cikinca_yeni_secim_doner(self):
        self.mod("eco")
        self.degistir(**self.GORUNUM)
        self.mod("oyun")
        self.moddaki("oyun")
        self.mod("standart")
        self.assertEqual(self.d["masalar"][0]["resim"], "file:///home/b/yeni.jpg")
        self.assertEqual(self.d["ayar"]["kdeglobals/General/ColorScheme"], "Yeni Şema")
        self.assertEqual(self.d["ayar"]["kdeglobals/General/AccentColor"], "200,100,50")

    def test_eski_duvar_kagidini_geri_secerse_de_kalir(self):
        self.mod("eco")
        self.degistir(resim=dunya()["masalar"][0]["resim"])
        self.mod("giris")
        self.assertEqual(self.d["masalar"][0]["resim"], dunya()["masalar"][0]["resim"])
        self.assertEqual(self.d["ayar"]["kdeglobals/Icons/Theme"], "ArristoEco")

    def test_slayt_gosterisi(self):
        self.mod("sneak")
        self.degistir(resim="file:///usr/share/wallpapers/ArristoSneak/", eklenti="org.kde.slideshow")
        self.mod("giris")
        self.assertEqual(self.d["masalar"][0]["eklenti"], "org.kde.slideshow")
        self.mod("standart")
        self.assertEqual(self.d["masalar"][0]["eklenti"], "org.kde.slideshow")
        self.assertNotIn("Sneak", self.d["masalar"][0]["resim"])

    def test_yalnizca_vurgu_rengi(self):
        self.mod("oyun")
        self.degistir(resim=None, **{"kdeglobals/General/AccentColor": "1,2,3"})
        self.mod("giris")
        self.assertEqual(self.d["ayar"]["kdeglobals/General/AccentColor"], "1,2,3")
        self.mod("standart")
        ayar = self.d["ayar"]
        self.assertEqual((ayar["kdeglobals/General/ColorScheme"], ayar["kdeglobals/General/AccentColor"]), ("Kendi Şemam", "1,2,3"))

    def test_uygulanamayan_gorunum_secim_sanilmaz(self):
        (self.bin / "plasma-apply-colorscheme").unlink()
        self.assertIn("renkleri değiştirme", self.mod("eco")[1])
        (self.bin / "plasma-apply-colorscheme").symlink_to(self.k / "sahte.py")
        self.mod("giris")
        self.moddaki("eco")

    def test_yeni_takilan_ekran_modun_duvar_kagidini_alir(self):
        self.mod("eco")
        d = self.d
        d["masalar"].append({"id": 12, "eklenti": "org.kde.image", "resim": "file:///usr/share/wallpapers/Arristo/"})
        self.koy(d)
        self.mod("giris")
        self.moddaki("eco")

    def test_masaustu_bastan_kurulursa_mod_yeniden_gelir(self):
        self.mod("eco")
        d = self.d
        d["ayar"].update({"kdeglobals/General/ColorScheme": "Arristo", "kdeglobals/Icons/Theme": "Arristo"})
        d["masalar"] = [{"id": 99, "eklenti": "org.kde.image", "resim": "file:///usr/share/wallpapers/Arristo/"}]
        self.koy(d)
        isaret = self.k / "ayar/arristo/gorunum-surumu"
        isaret.write_text("2")
        os.utime(isaret, (2**31, 2**31))
        self.mod("giris")
        self.moddaki("eco")
        self.mod("standart")
        self.assertEqual(self.d["ayar"]["kdeglobals/General/ColorScheme"], "Kendi Şemam")


class Dayaniklilik(Ortam):
    def test_her_eksik_arac(self):
        for ad in KOMUTLAR:
            with self.subTest(eksik=ad):
                self.kur()
                ilk = self.d
                sakla = os.readlink(self.bin / ad)
                (self.bin / ad).unlink()
                try:
                    for m in (*MODLAR[1:], "standart"):
                        self.assertEqual(self.mod(m)[0], m)
                finally:
                    (self.bin / ad).symlink_to(sakla)
                son = self.d
                son.pop("yayin", None)
                self.assertEqual({**son, "vurgulu": False}, ilk)

    def test_hicbir_arac_yok(self):
        for ad in KOMUTLAR:
            (self.bin / ad).unlink()
        cikti = self.mod("sneak")
        self.assertEqual(cikti[0], "sneak")
        self.assertIn("ses ve mikrofonu kapatma", cikti[1])
        self.assertEqual(self.mod("standart")[0], "standart")

    def test_plasma_kapali(self):
        self.kur(plasma=False)
        self.assertIn("duvar kağıdını değiştirme", self.mod("eco")[1])
        self.assertEqual(self.d["guc"], "power-saver")

    def test_performans_profili_yok(self):
        self.kur(profiller=["power-saver", "balanced"])
        self.mod("eco")
        self.assertEqual(self.mod("oyun"), ["oyun", "eksik: güç profili"])
        self.assertEqual(self.d["guc"], "balanced")
        self.assertEqual(self.mod("durum"), ["oyun", "eksik: güç profili"])

    def test_eski_guc_hizmeti(self):
        self.kur(guc_hizmetleri=["net.hadess.PowerProfiles"])
        self.assertEqual(self.mod("oyun"), ["oyun"])
        self.assertEqual(self.d["guc"], "performance")

    def test_guc_degismezse_soylenir(self):
        self.kur(guc_kilitli=True)
        self.assertEqual(self.mod("oyun"), ["oyun", "eksik: güç profili"])

    def test_susmayan_mikrofon_soylenir(self):
        self.kur(ses_bozuk=True)
        self.assertEqual(self.mod("sneak"), ["sneak", "eksik: ses ve mikrofonu kapatma"])

    def test_kisilamayan_ekran(self):
        self.kur(ekranlar=None)
        self.assertEqual(self.mod("eco"), ["eco", "eksik: ekranı kısma"])
        self.assertEqual(self.mod("standart"), ["standart"])

    def test_kapali_ya_da_durmus_dosya_tarama_oyle_kalir(self):
        for durum in ("kapali", "durmus"):
            self.kur(baloo=durum)
            self.assertEqual(self.mod("oyun"), ["oyun"])
            self.mod("standart")
            self.assertEqual(self.d["baloo"], durum)

    def test_bozuk_kayit(self):
        a = self.k / "ayar/arristo"
        for icerik in ("", "[]", "{bozuk", '{"kendi": {"guc": 3, "ses": null, "renk": []}, "eksik": []}'):
            self.kur()
            a.mkdir(parents=True)
            (a / "mod-kayit.json").write_text(icerik)
            (a / "mod").write_text("uydurma\n")
            self.assertEqual(self.mod("durum"), ["standart"])
            s = subprocess.run([sys.executable, str(BETIK), "standart"], capture_output=True, text=True,
                               env={"PATH": str(self.bin), "HOME": str(self.k), "XDG_CONFIG_HOME": str(self.k / "ayar"),
                                    "SAHTE_DUNYA": str(self.k / "dunya.json")})
            self.assertEqual(s.returncode, 0, s.stderr)
            self.assertEqual(self.mod("standart"), ["standart"])

    def test_oyun_otomatik_gorunume_dokunmaz(self):
        def gorunum():
            a = json.loads((self.k / "dunya.json").read_text())
            return a["ayar"].get("kdeglobals/General/ColorScheme"), a["ayar"].get("kdeglobals/Icons/Theme"), a.get("masalar")
        once, donus = gorunum(), self.k / "ayar/arristo/oyun-donus"
        self.assertEqual(self.mod("oyun-otomatik")[0], "oyun")
        self.assertEqual(gorunum(), once)
        donus.write_text("standart\n")
        self.assertEqual(self.mod("giris")[0], "standart", "oyun açıkken kapanan bilgisayar Standart'la açılır")
        self.assertFalse(donus.exists())
        self.mod("oyun-otomatik")
        donus.write_text("standart\n")
        self.assertEqual(self.mod("eco")[0], "eco")
        self.assertFalse(donus.exists(), "elle seçilen mod oyun bitince değişmesin")
        self.mod("standart")
        self.assertEqual(gorunum(), once)

    def test_gecersiz_komut(self):
        for ad in ("", "turbo", "eco; rm -rf /"):
            self.mod(ad, kod=2)
        self.assertFalse((self.k / "ayar").exists())


class Aygitlar(Ortam):
    def test_sonradan_takilan_aygit(self):
        self.mod("sneak")
        d = self.d
        d["ses"]["usb"] = {"id": 80, "sinif": "Audio/Source", "sessiz": False}
        self.koy(d)
        self.mod("giris")
        self.assertTrue(self.d["ses"]["usb"]["sessiz"])
        self.mod("standart")
        self.assertFalse(self.d["ses"]["usb"]["sessiz"])

    def test_cikarilan_kulaklik_geri_gelince_acilir_mikrofon_acilmaz(self):
        self.mod("sneak")
        d = self.d
        cikan = {ad: d["ses"].pop(ad) for ad in ("hoparlor", "mikrofon")}
        ekran = d["ekranlar"].pop("display0")
        self.koy(d)
        self.assertEqual(self.mod("standart"), ["standart"])
        d = self.d
        d["ses"].update(cikan)
        d["ekranlar"]["display0"] = ekran
        self.koy(d)
        self.mod("giris")
        d = self.d
        self.assertFalse(d["ses"]["hoparlor"]["sessiz"])
        self.assertTrue(d["ses"]["mikrofon"]["sessiz"])
        self.assertEqual(d["ekranlar"]["display0"]["Brightness"], 9000)
        self.assertEqual(self.kayit()["kendi"], {})

    def test_ayni_adla_baska_ekran(self):
        self.mod("eco")
        d = self.d
        d["ekranlar"]["display0"] = {"Brightness": 80, "MaxBrightness": 100, "Label": "Televizyon"}
        self.koy(d)
        self.mod("sneak")
        self.assertEqual(self.d["ekranlar"]["display0"]["Brightness"], 20)
        self.mod("standart")
        self.assertEqual(self.d["ekranlar"]["display0"]["Brightness"], 80)

    def test_giris(self):
        ilk = self.d
        self.mod("giris")
        self.assertEqual(self.d, ilk)
        self.mod("oyun")
        d = self.d  # yeniden açılış: güç ve tarama sıfırlanır, görünüm sürümü masaüstünü baştan kurar
        d.update(guc="balanced", baloo="calisiyor", logo="arristo")
        d["masalar"] = [{"id": 99, "eklenti": "org.kde.image", "resim": "file:///usr/share/wallpapers/Arristo/"}]
        self.koy(d)
        self.mod("giris")
        self.moddaki("oyun")


@unittest.skipUnless(shutil.which("node"), "node yok")
class PlasmaBetikleri(unittest.TestCase):
    """Plasma'ya gönderilen betikleri gerçek bir JavaScript motorunda dener."""

    TAKLIT = """
function Kap(id, tur, ayar) { this.id = id; this.type = tur; this.ayar = ayar; this.currentConfigGroup = []; this.yenilendi = 0; }
Kap.prototype.yer = function () { var k = this.currentConfigGroup.join("/"); return this.ayar[k] = this.ayar[k] || {}; };
Kap.prototype.readConfig = function (a, v) { var y = this.yer(); return a in y ? y[a] : v; };
Kap.prototype.writeConfig = function (a, d) { this.yer()[a] = d; if (a === "Image" && this.wallpaperPlugin !== "org.kde.image") throw "yanlis eklenti"; };
Kap.prototype.reloadConfig = function () { this.yenilendi++; };
Kap.prototype.widgets = function () { return this.parcalar || []; };
var W = "Wallpaper/org.kde.image/General";
var m1 = new Kap(1, "folder", {}); m1.wallpaperPlugin = "org.kde.image"; m1.ayar[W] = {Image: "file:///a'\\"b.jpg"};
var m2 = new Kap(2, "folder", {}); m2.wallpaperPlugin = "org.kde.slideshow"; m2.ayar[W] = {Image: "file:///c.jpg"};
var ust = new Kap(3, "panel", {}), dock = new Kap(4, "panel", {});
ust.parcalar = [new Kap(5, "org.arristo.modlar", {}), new Kap(6, "org.kde.plasma.systemtray", {})];
dock.parcalar = [new Kap(7, "org.kde.plasma.kickoff", {General: {icon: "arristo"}}), new Kap(8, "org.kde.plasma.icon", {General: {icon: "steam"}}),
    new Kap(9, "org.arristo.dock", {}), new Kap(10, "org.arristo.dock", {General: {icon: "benim-simgem"}})];
var cikti = [];
function desktops() { return [m1, m2]; } function panels() { return [ust, dock]; } function print(x) { cikti.push(x); }
"""

    def test_betikler(self):
        ad = {"__name__": "arristo_mod"}
        exec(compile(BETIK.read_text(encoding="utf-8"), str(BETIK), "exec"), ad)
        oku, geri = ad["DuvarKagidi"].OKU, ad["DuvarKagidi"].GERI
        mod = geri % json.dumps([{"id": -1, "eklenti": "org.kde.image", "resim": "file:///eco/"}])
        kod = (self.TAKLIT + f"eval({json.dumps(oku)}); var ilk = cikti[0];\n" + f"eval({json.dumps(mod)});\n"
               + "if (m1.ayar[W].Image !== 'file:///eco/' || m2.wallpaperPlugin !== 'org.kde.image') throw 'mod';\n"
               + f"eval({json.dumps(geri)}.replace('%s', function () {{ return ilk; }}));\n"
               + f"eval({json.dumps(ad['PANEL_BETIGI'] % ('arristo-eco', 'eco'))});\n"
               + "console.log(JSON.stringify([m1.ayar[W].Image, m1.wallpaperPlugin, m2.wallpaperPlugin, m2.ayar[W].Image,"
               + " ust.parcalar[0].ayar.General.mod, ust.parcalar[0].yenilendi, dock.parcalar[0].ayar.General.icon,"
               + " dock.parcalar[1].ayar.General.icon, dock.parcalar[2].ayar.General.icon, dock.parcalar[3].ayar.General.icon]));")
        s = subprocess.run(["node", "-e", kod], capture_output=True, text=True, timeout=30)
        self.assertEqual(s.returncode, 0, s.stderr)
        self.assertEqual(json.loads(s.stdout), ["file:///a'\"b.jpg", "org.kde.image", "org.kde.slideshow", "file:///c.jpg",
                                                "eco", 1, "arristo-eco", "steam", "arristo-eco", "benim-simgem"])


class Varliklar(unittest.TestCase):
    P = SISTEM / "usr/share"

    @staticmethod
    def parlaklik(rgb):
        k = [c / 255 / 12.92 if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]

    def test_renk_semalari_okunur(self):
        asil = self.coz("Arristo")
        for ad in ("ArristoEco", "ArristoSneak", "ArristoOyun"):
            s = self.coz(ad)
            self.assertEqual({k: set(v) for k, v in s.items()}, {k: set(v) for k, v in asil.items()})
            self.assertEqual(s["[General]"]["ColorScheme"], ad)
            for bolum, d in s.items():
                if not bolum.startswith("[Colors:"):
                    continue
                self.assertNotIn("26,119,217", d.values())
                for on, arka in itertools.product([k for k in d if k.startswith("Foreground")], ("BackgroundNormal", "BackgroundAlternate")):
                    a, b = sorted((self.parlaklik(tuple(map(int, d[x].split(",")))) for x in (on, arka)), reverse=True)
                    self.assertGreaterEqual((a + 0.05) / (b + 0.05), 4.5, f"{ad} {bolum} {on} / {arka}")

    def coz(self, ad):
        s, b = {}, None
        for satir in (self.P / f"color-schemes/{ad}.colors").read_text(encoding="utf-8").splitlines():
            if satir.startswith("["):
                b = s.setdefault(satir, {})
            elif "=" in satir:
                b.update([satir.split("=", 1)])
        return s

    def test_simge_temalari_guncel(self):
        s = subprocess.run([sys.executable, str(KOK / "araclar/mod_varliklari.py"), "simge", "--kontrol"],
                           capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stdout + s.stderr)

    def test_dosyalar(self):
        for mod in MODLAR[1:]:
            t = "Arristo" + mod.capitalize()
            self.assertIn("Inherits=Arristo,", (self.P / f"icons/{t}/index.theme").read_text())
            self.assertEqual(json.loads((self.P / f"wallpapers/{t}/metadata.json").read_text())["KPlugin"]["Id"], t)
            for yol in (f"wallpapers/{t}/contents/images/3840x2160.jpg", f"icons/hicolor/128x128/apps/arristo-{mod}.png",
                        f"icons/hicolor/512x512/apps/arristo-{mod}.png",
                        f"plasma/plasmoids/org.arristo.modlar/contents/images/{mod}.svg"):
                self.assertTrue((self.P / yol).is_file(), yol)

    def test_plasmoid_yalnizca_sabit_komut_calistirir(self):
        parca = self.P / "plasma/plasmoids/org.arristo.modlar"
        self.assertEqual(json.loads((parca / "metadata.json").read_text(encoding="utf-8"))["KPlugin"]["Id"], "org.arristo.modlar")
        qml = (parca / "contents/ui/main.qml").read_text(encoding="utf-8")
        komutlar = set(re.findall(r'"/usr/bin/arristo-mod (\w+)"', qml))
        self.assertEqual(komutlar, {*MODLAR, "durum"})
        self.assertEqual(set(re.findall(r'"/usr/bin/arristo-konsol (\w+)"', qml)), {"durum", "degistir"})
        self.assertIn('addWidget("org.arristo.modlar")',
                      next((self.P / "plasma/look-and-feel").rglob("*-layout.js")).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
