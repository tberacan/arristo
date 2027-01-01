"""Masaüstü ekibinin testleri. Plasma gerekmez: düzen betikleri node ve taklitlerle çalışır."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
PAYLAS = SISTEM / "usr/share"
MODUL = KOK / "build_files/moduller/40-masaustu.sh"
GORUNUM = SISTEM / "usr/libexec/arristo-gorunum"
DUZEN = PAYLAS / "plasma/look-and-feel/org.arristo.desktop/contents/layouts/org.kde.plasma.desktop-layout.js"
PARCALAR = PAYLAS / "arristo/gorunum/parcalar.js"
BAZZITE = Path(os.environ.get("BAZZITE_KAYNAK", "/tmp/src/bazzite"))
YAFTI = next(
    (
        y
        for y in (
            Path(os.environ.get("YAFTI_YML", "/yok")),
            BAZZITE / "system_files/desktop/shared/usr/share/yafti/yafti.yml",
            Path("/usr/share/yafti/yafti.yml"),
        )
        if y.is_file()
    ),
    None,
)

try:
    import yaml
except ImportError:
    yaml = None

FIREFOX = "applications:org.mozilla.firefox.desktop"
DOSYALAR = "applications:org.kde.dolphin.desktop"
MAGAZA = "applications:io.github.kolunmi.Bazaar.desktop"
STEAM = "applications:steam.desktop"

# Plasma betik ortamının küçük taklidi
TAKLIT = """
var _g = JSON.parse(process.argv[2]), _cikti = [], _paneller = [], _no = 1;
function _W(panel, tur) {
    this.id = _no++; this.type = tur; this._p = panel; this._a = {}; this.currentConfigGroup = [];
    this.yazma = 0;
}
_W.prototype = {
    writeConfig(k, v) { this._a[k] = v; this.yazma++; },
    readConfig(k, d) { return k in this._a ? this._a[k] : d; },
    reloadConfig() {},
    get index() { return this._p._w.indexOf(this); },
    set index(n) { var w = this._p._w; w.splice(w.indexOf(this), 1); w.splice(Math.max(0, n), 0, this); }
};
function Panel() { this._w = []; _paneller.push(this); }
Panel.prototype = {
    addWidget(t) { var w = new _W(this, t); this._w.push(w); return w; },
    widgets(t) { return this._w.filter(w => !t || w.type === t); }
};
var gridUnit = 18;
function panels() { return _paneller; }
function applicationExists(a) { return _g.kurulu.includes(a); }
function currentActivity() { return "a"; }
function desktopsForActivity() { return [{ writeConfig() {} }]; }
function print(x) { _cikti.push(String(x)); }
for (const p of _g.paneller || []) {
    const n = new Panel(); n.location = p.yer; if (p.gizleme) n.hiding = p.gizleme;
    for (const t of p.parcalar) { const w = n.addWidget(t); if (t.endsWith("icontasks")) w._a.launchers = p.baslatici; }
}
"""
SON = """
console.log(JSON.stringify({cikti: _cikti, paneller: _paneller.map(p => ({yer: p.location, gizleme: p.hiding,
    parcalar: p._w.map(w => w.type), baslatici: (p._w.find(w => w.type.endsWith("icontasks")) || {_a: {}})._a.launchers,
    yazma: (p._w.find(w => w.type.endsWith("icontasks")) || {}).yazma}))}));
"""


def node(kod, **girdi):
    girdi.setdefault("kurulu", [])
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as f:
        f.write(TAKLIT + kod + SON)
        f.flush()
        s = subprocess.run(["node", f.name, json.dumps(girdi)], capture_output=True, text=True)
    if s.returncode:
        raise AssertionError(s.stderr)
    return json.loads(s.stdout)


def parca(ad, paneller, kurulu=()):
    return node(f'var PARCA = "{ad}";\n' + PARCALAR.read_text("utf-8"), paneller=paneller, kurulu=list(kurulu))


def v1(baslatici):
    """İlk sürümü kullanan birinin masaüstü."""
    p = "org.kde.plasma."
    return [
        {"yer": "top", "parcalar": [p + "appmenu", p + "panelspacer", p + "digitalclock", p + "panelspacer", p + "systemtray"]},
        {"yer": "bottom", "parcalar": [p + "kickoff", p + "icontasks", p + "trash"], "baslatici": baslatici},
    ]


@unittest.skipUnless(shutil.which("node"), "node yok")
class Duzen(unittest.TestCase):
    def test_ust_cubuk_sirasi(self):
        s = node(DUZEN.read_text("utf-8"))
        ust = s["paneller"][0]["parcalar"]
        self.assertEqual(ust[:2], ["org.arristo.ustbar", "org.kde.plasma.appmenu"])
        self.assertEqual(ust[-1], "org.kde.plasma.systemtray")

    def test_dock_program_eksikken(self):
        s = node(DUZEN.read_text("utf-8"))
        self.assertEqual(s["paneller"][1]["baslatici"], [MAGAZA, "preferred://filemanager", STEAM])

    def test_dock_hepsi_kuruluyken(self):
        s = node(DUZEN.read_text("utf-8"), kurulu=["org.kde.dolphin.desktop", "org.mozilla.firefox.desktop"])
        self.assertEqual(s["paneller"][1]["baslatici"], [MAGAZA, DOSYALAR, FIREFOX, STEAM])


@unittest.skipUnless(shutil.which("node"), "node yok")
class Parcalar(unittest.TestCase):
    ESKI = [MAGAZA, "preferred://filemanager", STEAM]

    def test_ustbar_en_sola_bir_kez(self):
        s = parca("ustbar", v1(self.ESKI))
        self.assertEqual(s["cikti"], ["SONUC:tamam"])
        self.assertEqual(s["paneller"][0]["parcalar"][0], "org.arristo.ustbar")
        tekrar = parca("ustbar", [{**p} for p in s["paneller"]])
        self.assertEqual(tekrar["paneller"][0]["parcalar"].count("org.arristo.ustbar"), 1)

    def test_modlar_tepsinin_solunda(self):
        ust = parca("modlar", v1(self.ESKI))["paneller"][0]["parcalar"]
        self.assertEqual(ust[-2:], ["org.arristo.modlar", "org.kde.plasma.systemtray"])

    def test_ust_panel_silinmisse_karismaz(self):
        s = parca("ustbar", v1(self.ESKI)[1:])
        self.assertEqual(s["cikti"], ["SONUC:tamam"])
        self.assertEqual(len(s["paneller"]), 1)

    def test_dosyalar_yerinde_degisir(self):
        kurulu = ["org.kde.dolphin.desktop"]
        s = parca("dosyalar2", v1(self.ESKI + ["applications:x.desktop"]), kurulu)
        self.assertEqual(s["paneller"][1]["baslatici"], [MAGAZA, DOSYALAR, STEAM, "applications:x.desktop"])
        s = parca("dosyalar2", v1([STEAM, "applications:org.arristo.Dosyalar.desktop"]), kurulu)
        self.assertEqual(s["paneller"][1]["baslatici"], [STEAM, DOSYALAR])

    def test_dosyalar_kaldirilmissa_eklenmez(self):
        s = parca("dosyalar2", v1([STEAM]), ["org.kde.dolphin.desktop"])
        self.assertEqual((s["paneller"][1]["baslatici"], s["paneller"][1]["yazma"]), ([STEAM], 0))

    def test_dosyalar_program_yoksa_bekler(self):
        s = parca("dosyalar2", v1(self.ESKI))
        self.assertEqual(s["cikti"], ["SONUC:bekle"])
        self.assertEqual(s["paneller"][1]["baslatici"], self.ESKI)

    def test_dock_sabitlenir_kullanici_secimi_kalir(self):
        for eski, yeni in (("dodgewindows", "none"), ("autohide", "autohide"), ("none", "none")):
            masa = v1(self.ESKI)
            masa[1]["gizleme"] = eski
            s = parca("sabitdock", masa)
            self.assertEqual((s["cikti"], s["paneller"][1]["gizleme"]), (["SONUC:tamam"], yeni))

    def test_firefox_dosyalarin_yanina(self):
        s = parca("tarayici", v1(self.ESKI), ["org.mozilla.firefox.desktop"])
        self.assertEqual(s["paneller"][1]["baslatici"], [MAGAZA, "preferred://filemanager", FIREFOX, STEAM])

    def test_firefox_iki_kez_eklenmez(self):
        for var_olan in (FIREFOX, "preferred://browser"):
            s = parca("tarayici", v1([var_olan, STEAM]), ["org.mozilla.firefox.desktop"])
            self.assertEqual(s["paneller"][1]["baslatici"], [var_olan, STEAM])

    def test_metin_olarak_gelen_liste(self):
        s = parca("tarayici", v1(",".join(self.ESKI)), ["org.mozilla.firefox.desktop"])
        self.assertEqual(len(s["paneller"][1]["baslatici"]), 4)


class Gorunum(unittest.TestCase):
    """arristo-gorunum'u sahte komutlarla çalıştırır."""

    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.ev = Path(gecici.name)
        self.kayit = self.ev / "kayit"
        self.kayit.touch()
        (self.ev / "bin").mkdir()
        self.komut("busctl", 'case "$2" in call) p="${8#*\\"}"; echo "parca ${p%%\\"*}" >> "$KAYIT"; echo "${CEVAP:-s \\"SONUC:tamam\\"}";; esac')
        self.komut("plasma-apply-lookandfeel", 'echo "sifirla" >> "$KAYIT"')
        self.komut("xdg-mime", 'if [ "$1" = query ]; then echo "$TARAYICI"; else echo "varsayilan $2" >> "$KAYIT"; fi')
        self.komut("sleep", ":")
        self.sistem = self.ev / "share"
        shutil.copytree(PAYLAS / "arristo", self.sistem / "arristo")
        shutil.copytree(PAYLAS / "plasma/plasmoids", self.sistem / "plasma/plasmoids")
        # Modlar parçası sonradan kurulmuş gibi denenir
        shutil.rmtree(self.sistem / "plasma/plasmoids/org.arristo.modlar", ignore_errors=True)
        self.flatpak = self.ev / "flatpak"
        self.flatpak.mkdir()
        self.ayar = self.ev / ".config"
        self.konsole = self.ev / ".local/share/kxmlgui5/konsole/sessionui.rc"

    def komut(self, ad, govde):
        yol = self.ev / "bin" / ad
        yol.write_text("#!/bin/sh\n" + govde + "\n")
        yol.chmod(0o755)

    def calistir(self, **ek):
        self.kayit.write_text("")
        ortam = {
            "PATH": f"{self.ev}/bin:/usr/bin:/bin", "HOME": str(self.ev), "KAYIT": str(self.kayit),
            "XDG_CURRENT_DESKTOP": "KDE", "XDG_RUNTIME_DIR": str(self.ev), "ARRISTO_SISTEM": str(self.sistem),
            "ARRISTO_FLATPAK": str(self.flatpak), "ARRISTO_UYG": str(self.ev / "yok"), "ARRISTO_KISAYOL": str(self.ev / "yok"), "TARAYICI": "", **ek,
        }
        subprocess.run(["bash", str(GORUNUM)], env=ortam, check=True, capture_output=True, timeout=60)
        return self.kayit.read_text().split("\n")[:-1]

    def v1_yap(self):
        (self.ayar / "arristo").mkdir(parents=True)
        (self.ayar / "arristo/gorunum-surumu").write_text("1\n")

    def firefox_kur(self):
        (self.flatpak / "org.mozilla.firefox.desktop").touch()

    def test_yeni_kullanici(self):
        self.firefox_kur()
        self.assertEqual(self.calistir(), ["sifirla", "parca ustbar", "parca mikrofon", "parca sabitdock", "parca tarayici", "varsayilan org.mozilla.firefox.desktop"])
        self.assertEqual(self.calistir(), [])

    def test_v1_kullanicisi_sifirlanmaz(self):
        self.v1_yap()
        self.assertEqual(self.calistir(), ["parca ustbar", "parca mikrofon", "parca sabitdock"])
        self.assertEqual(self.calistir(), [])

    def test_firefox_sonraki_oturumda_gelirse(self):
        self.v1_yap()
        self.calistir()
        self.firefox_kur()
        self.assertEqual(self.calistir()[0], "parca tarayici")
        self.assertEqual(self.calistir(), [])

    def test_sonradan_kurulan_parcalar(self):
        self.v1_yap()
        self.calistir()
        (self.sistem / "plasma/plasmoids/org.arristo.modlar").mkdir()
        (self.sistem / "applications").mkdir()
        (self.sistem / "applications/org.kde.dolphin.desktop").touch()
        self.assertEqual(self.calistir(), ["parca modlar", "parca dosyalar2"])
        self.assertEqual(self.calistir(), [])

    def test_bekleyen_parca_yeniden_denenir(self):
        self.v1_yap()
        self.calistir(CEVAP='s "SONUC:bekle"')
        self.assertEqual(self.calistir(), ["parca ustbar", "parca mikrofon", "parca sabitdock"])

    def test_secilmis_tarayiciya_dokunulmaz(self):
        self.v1_yap()
        self.firefox_kur()
        self.assertNotIn("varsayilan org.mozilla.firefox.desktop", self.calistir(TARAYICI="com.google.Chrome.desktop"))

    def test_mimeapps_secimine_dokunulmaz(self):
        self.v1_yap()
        self.firefox_kur()
        (self.ayar / "mimeapps.list").write_text("[Default Applications]\nx-scheme-handler/http=brave.desktop\n")
        self.assertNotIn("varsayilan org.mozilla.firefox.desktop", self.calistir())

    def kisayollar(self):
        kok = ET.parse(self.konsole).getroot()
        return {a.get("name"): a.get("shortcut") for a in kok.iter("Action") if a.get("shortcut")}

    def test_konsole_yeni(self):
        self.calistir()
        k = self.kisayollar()
        self.assertEqual(k["edit_copy"].split("; ")[0], "Ctrl+C")
        self.assertEqual(k["edit_paste"].split("; ")[0], "Ctrl+V")

    def test_konsole_var_olan_dosyalar(self):
        self.konsole.parent.mkdir(parents=True)
        govdeler = {
            "yok": "",
            "baska": '<ActionProperties scheme="Default"><Action name="close-session" shortcut="Ctrl+W"/></ActionProperties>',
            "bos": '<ActionProperties scheme="Default"/>',
        }
        for ad, govde in govdeler.items():
            with self.subTest(ad):
                shutil.rmtree(self.ayar, ignore_errors=True)
                self.konsole.write_text(f'<gui name="session" version="36"><Menu name="edit"><Action name="edit_copy"/></Menu>{govde}</gui>')
                self.calistir()
                k = self.kisayollar()
                self.assertTrue(k["edit_copy"].startswith("Ctrl+C"))
                self.assertEqual("close-session" in k, ad == "baska")

    def test_konsole_kullanici_secimi_kalir(self):
        self.konsole.parent.mkdir(parents=True)
        self.konsole.write_text('<gui version="36"><ActionProperties><Action shortcut="F4" name="edit_copy"/></ActionProperties></gui>')
        self.calistir()
        self.assertEqual(self.kisayollar(), {"edit_copy": "F4"})


@unittest.skipUnless(yaml and YAFTI, "yafti.yml veya PyYAML yok")
class AraclarCevirisi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kaynak = yaml.safe_load(YAFTI.read_text("utf-8"))
        cls.tr = yaml.safe_load((PAYLAS / "yafti/locale/tr.yml").read_text("utf-8"))

    def test_her_sey_cevrilmis(self):
        eksik = []
        for ekran in self.kaynak["screens"]:
            e = self.tr["screens"].get(ekran["title"], {})
            eksik += [(ekran["title"], a) for a in ("title", "description") if ekran.get(a) and not e.get(a)]
            for is_ in ekran["actions"]:
                t = self.tr["actions"].get(is_["id"], {})
                eksik += [(is_["id"], a) for a in ("title", "description") if is_.get(a) and not t.get(a)]
                eksik += [
                    (is_["id"], s["id"]) for s in is_.get("options", [])
                    if not t.get("options", {}).get(s["id"], {}).get("label")
                ]
        self.assertEqual(eksik, [])

    def test_fazla_kimlik_yok(self):
        isler = {i["id"]: {s["id"] for s in i.get("options", [])} for e in self.kaynak["screens"] for i in e["actions"]}
        # "arristo-" ile başlayanlar kendi araçlarımız, Bazzite'ın listesinde olmaz
        cevrilen = {k: t for k, t in self.tr["actions"].items() if not k.startswith("arristo-")}
        self.assertEqual(set(cevrilen) - set(isler), set())
        for kimlik, t in cevrilen.items():
            self.assertEqual(set(t.get("options", {})) - isler[kimlik], set(), kimlik)


@unittest.skipUnless((BAZZITE / "system_files").is_dir(), "Bazzite kaynağı yok")
class Modul(unittest.TestCase):
    PORTAL = "usr/share/applications/io.github.ublue_os.yafti_gtk.desktop"

    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        for d in ("shared", "kinoite"):
            shutil.copytree(BAZZITE / "system_files/desktop" / d, self.kok, symlinks=True, dirs_exist_ok=True)
        shutil.copytree(SISTEM, self.kok, dirs_exist_ok=True)
        self.yaz("org.kde.dolphin.desktop", "[Desktop Entry]\nType=Application\nName=Dolphin\nName[tr]=Dolphin\nExec=dolphin\nActions=yeni;\n\n[Desktop Action yeni]\nName=New\nName[tr]=Yeni Pencere\nExec=dolphin --new-window\n")
        self.yaz("io.github.ublue_os.yafti_gtk.desktop", "[Desktop Entry]\nType=Application\nName=Bazzite Portal\nExec=yafti_gtk.py /usr/share/yafti/yafti.yml\n")

    def yaz(self, ad, icerik):
        (self.kok / "usr/share/applications" / ad).write_text(icerik)

    def calistir(self):
        s = subprocess.run(["bash", str(MODUL)], env={**os.environ, "KOK": str(self.kok)}, capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stderr)
        return s.stdout

    def oku(self, yol):
        return (self.kok / yol).read_text("utf-8")

    def test_adlar(self):
        self.calistir()
        d = self.oku("usr/share/applications/org.kde.dolphin.desktop")
        ana, eylem = d.split("[Desktop Action yeni]")
        self.assertEqual(re.findall(r"^Name\[tr\]=(.*)", ana, re.M), ["Dosyalar"])
        self.assertIn("Name[tr]=Yeni Pencere", eylem)
        self.assertIn("NoDisplay=true", self.oku("usr/share/applications/discourse.desktop"))
        self.assertFalse((self.kok / "etc/skel/.config/autostart/bazzite-portal.desktop").exists())

    def test_portal_gizli_araclar_menude(self):
        self.assertNotIn("çevrilmemiş", self.calistir())
        self.assertIn("NoDisplay=true", self.oku(self.PORTAL))
        self.assertNotIn("NoDisplay", self.oku("usr/share/applications/org.arristo.Araclar.desktop"))

    @unittest.skipUnless(yaml, "PyYAML yok")
    def test_bazzite_gecisi_cikar_gerisi_kalir(self):
        def kimlikler(metin):
            return [i["id"] for e in yaml.safe_load(metin)["screens"] for i in e["actions"]]

        once = kimlikler(self.oku("usr/share/yafti/yafti.yml"))
        self.calistir()
        sonra = kimlikler(self.oku("usr/share/yafti/yafti.yml"))
        self.assertEqual([k for k in once if not k.startswith("rebase-bazzite")], sonra)
        self.assertEqual(len(once) - len(sonra), 2)

    @unittest.skipUnless(shutil.which("desktop-file-validate"), "desktop-file-validate yok")
    def test_masaustu_dosyalari_gecerli(self):
        self.calistir()
        for ad in ("org.kde.dolphin.desktop", "bazzite-steam-bpm.desktop", "io.github.ublue_os.yafti_gtk.desktop"):
            s = subprocess.run(["desktop-file-validate", str(self.kok / "usr/share/applications" / ad)], capture_output=True, text=True)
            self.assertNotIn("error", s.stdout + s.stderr)


class Dosyalar(unittest.TestCase):
    def test_ustbar_paketi(self):
        p = PAYLAS / "plasma/plasmoids/org.arristo.ustbar"
        m = json.loads((p / "metadata.json").read_text("utf-8"))
        self.assertEqual(m["KPlugin"]["Id"], p.name)
        self.assertTrue((PAYLAS / "icons/hicolor/128x128/apps/arristo-mini.png").is_file())

    @unittest.skipUnless(Path("/usr/lib/qt6/bin/qmllint").exists(), "qmllint yok")
    def test_qml_sozdizimi(self):
        for f in (PAYLAS / "plasma/plasmoids").glob("org.arristo.ustbar/**/*.qml"):
            s = subprocess.run(["/usr/lib/qt6/bin/qmllint", str(f)], capture_output=True, text=True)
            self.assertNotRegex(s.stdout + s.stderr, r"(?i)syntax error|expected token|unexpected token")

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck yok")
    def test_shellcheck(self):
        s = subprocess.run(["shellcheck", str(MODUL), str(GORUNUM), str(KOK / "build_files/build.sh")], capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stdout)


if __name__ == "__main__":
    unittest.main()
