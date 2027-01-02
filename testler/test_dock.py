"""Dock ekibinin testleri: hesaplar node ile, geçiş sahte Plasma ile, arayüz (varsa) Xvfb ile denenir."""
import json
import os
import re
import shutil
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
PAYLAS = SISTEM / "usr/share"
PARCA = PAYLAS / "plasma/plasmoids/org.arristo.dock"
HESAP = PARCA / "contents/ui/kod/dock.js"
GECIS = PAYLAS / "arristo/gorunum/dock-gecis.js"
KOMUT = SISTEM / "usr/bin/arristo-dock"
MODUL = KOK / "build_files/moduller/60-dock.sh"
QMLLINT = "/usr/lib/qt6/bin/qmllint"

sys.path.insert(0, str(KOK / "testler/ekran"))
import dock_taklit  # noqa: E402

MAGAZA, STEAM, X = "applications:magaza.desktop", "applications:steam.desktop", "applications:x.desktop"
P = "org.kde.plasma."
ESKI = [P + "kickoff", P + "icontasks", P + "trash"]


def node(kod, *arg):
    s = subprocess.run(["node", "-", *arg], input=kod, capture_output=True, text=True, timeout=60)
    if s.returncode:
        raise AssertionError(s.stderr)
    return s.stdout


@unittest.skipUnless(shutil.which("node"), "node yok")
class Hesaplar(unittest.TestCase):
    def kos(self, govde):
        kod = HESAP.read_text("utf-8").replace(".pragma library", "")
        return json.loads(node(kod + "\nconsole.log(JSON.stringify((() => {" + govde + "})()));"))

    def test_taslaktaki_olculer(self):
        o = self.kos("return olcu(56, 6, 0)")
        self.assertEqual((o["boy"], o["bosluk"]), (42, 8))
        boylar = self.kos("const o = olcu(56, 6, 0); return yerlesim(o, orta(o, 2), 34, 1).boy")
        self.assertAlmostEqual(boylar[2], 76)
        self.assertAlmostEqual(boylar[1], boylar[3])
        self.assertTrue(42 < boylar[0] < boylar[1] < 76)

    def test_farenin_altindaki_simge_tiklanan_simgedir(self):
        """Her konumda ve büyümenin her anında: gösterilen simge = tıklanacak simge."""
        hata = self.kos("""const h = [];
            for (const adet of [2, 3, 6, 14]) for (const oran of [0, 0.3, 1]) {
                const o = olcu(56, adet, 0);
                for (let x = 0; x <= o.uzunluk; x += 0.5) {
                    const y = yerlesim(o, x, 34, oran), i = hucre(o, x);
                    const ustunde = y.konum.findIndex((k, n) => x >= k && x <= k + y.boy[n]);
                    if (ustunde >= 0 && ustunde !== i) h.push([adet, oran, x, i, ustunde]);
                    // Üst katman duran dock'u her zaman tamamen örter
                    if (y.bas > 1e-6 || y.son < o.uzunluk - 1e-6) h.push(["ortmuyor", adet, x, y.bas, y.son]);
                    if (-y.bas > tasma(34) || y.son - o.uzunluk > tasma(34)) h.push(["tasti", adet, x]);
                }
            } return h;""")
        self.assertEqual(hata, [])

    def test_hareket_surekli(self):
        self.assertLess(self.kos("""const o = olcu(56, 8, 0); let en = 0, once = null;
            for (let x = 0; x <= o.uzunluk; x += 0.25) { const y = yerlesim(o, x, 34, 1);
                if (once) y.konum.forEach((k, i) => en = Math.max(en, Math.abs(k - once.konum[i]), Math.abs(y.boy[i] - once.boy[i])));
                once = y; } return en;"""), 0.6)

    def test_dururken_yerinde(self):
        o, y = self.kos("const o = olcu(56, 6, 0); return [o, yerlesim(o, 77, 34, 0)]")
        self.assertEqual((round(y["bas"], 6), round(y["son"], 6)), (0, o["uzunluk"]))

    def test_cok_program_ekrana_sigar(self):
        o = self.kos("return olcu(56, 45, 1300)")
        self.assertLessEqual(o["uzunluk"], 1300)
        self.assertGreaterEqual(o["boy"], 16)

    def test_surukleme_hedefi_logo_ve_copu_oynatmaz(self):
        self.assertEqual(self.kos("const o = olcu(56, 6, 0); return [-50, 0, orta(o, 3), o.uzunluk, 9999].map(x => hedefSira(o, x))"),
                         [0, 0, 2, 3, 3])

    MODEL = """const R = {IsGroupParent: 1, IsWindow: 2, IsActive: 3, IsMinimized: 4, LastActivated: 5, StackingOrder: 6, IsLauncher: 7,
            CanLaunchNewInstance: 8, LauncherUrlWithoutIcon: 9, IsClosable: 10};
        const is = [];
        function model(p, cocuk, sabit) { return { makeModelIndex: (i, j) => j === undefined ? p : cocuk[j], data: (o, r) => r === 0 ? o.ad : o[r],
            rowCount: () => cocuk.length, launcherPosition: u => sabit ? 0 : -1,
            requestActivate: o => is.push("getir " + (o.ad || "")), requestToggleMinimized: o => is.push("kucult"),
            requestNewInstance: () => is.push("yeni"), requestClose: () => is.push("kapat"),
            requestAddLauncher: () => is.push("tut"), requestRemoveLauncher: () => is.push("birak") }; }
        """

    def test_tiklama(self):
        def tikla(p, cocuk="[]"):
            return self.kos(self.MODEL + f"tikla(model({p}, {cocuk}), R, 0); return is")
        self.assertEqual(tikla("{7: true, ad: 'k'}"), ["getir k"])
        self.assertEqual(tikla("{2: true, ad: 'a'}"), ["getir a"])
        self.assertEqual(tikla("{2: true, 3: true, ad: 'a'}"), ["kucult"])
        self.assertEqual(tikla("{2: true, 4: true, ad: 'a'}"), ["kucult", "getir a"])
        self.assertEqual(tikla("{1: true}", "[{ad: 'a'}, {ad: 'b', 3: true}, {ad: 'c'}]"), ["getir c"])
        self.assertEqual(tikla("{1: true}", "[{ad: 'a'}, {ad: 'b'}, {ad: 'c', 3: true}]"), ["getir a"])
        self.assertEqual(tikla("{1: true}", "[{ad: 'a', 5: 10}, {ad: 'b', 5: 20}]"), ["getir b"])
        self.assertEqual(tikla("{1: true}", "[{ad: 'a', 6: 0}, {ad: 'b', 6: 4}]"), ["getir b"])

    def test_menu(self):
        def menu(p, cocuk="[]", sabit="true"):
            return self.kos(self.MODEL + f"return gorevMenusu(model({p}, {cocuk}, {sabit}), R, 0).map(o => o.ayrac ? '-' : o.yazi)")
        self.assertEqual(menu("{7: true, 9: 'applications:a.desktop'}"), ["Aç", "Dock'tan kaldır"])
        self.assertEqual(menu("{2: true, 8: true, 9: 'applications:a.desktop', 10: true, ad: 'A & B'}", sabit="false"),
                         ["A && B", "-", "Yeni pencere", "Dock'ta tut", "-", "Kapat"])
        self.assertEqual(menu("{1: true, 10: true}", "[{ad: 'x'.repeat(80)}, {ad: ''}]")[1:], ["Adsız pencere", "-", "-", "Hepsini kapat"])

    def test_zorla_kapat(self):
        def menu(p, cocuk="[]"):
            return self.kos(self.MODEL + f"R.AppPid = 11; const o = gorevMenusu(model({p}, {cocuk}, false), R, 0, null, (a, p) => is.push([a, p]))"
                            ".find(o => o.yazi === 'Zorla kapat'); if (o) o.is(); return is")
        self.assertEqual(menu("{2: true, 9: 'applications:steam.desktop', 11: 42}"), [["applications:steam.desktop", [42]]])
        self.assertEqual(menu("{1: true, 9: 'applications:a.desktop'}", "[{11: 5}, {11: 0}, {11: 6}]"), [["applications:a.desktop", [5, 6]]])
        self.assertEqual(menu("{7: true, 9: 'applications:a.desktop'}"), [])
        self.assertEqual(shlex.split(self.kos("""return zorlaKapatKomutu("applications:a'; touch kotu; '.desktop", [7, "8; ls", 1])"""))[1:],
                         ["applications:a'; touch kotu; '.desktop", "7"])

    def test_zorla_kapat_betigi(self):
        def calis(ad, cgroup):
            with tempfile.TemporaryDirectory() as t:
                t = Path(t)
                kurban = subprocess.Popen(["sleep", "60"])
                (t / str(kurban.pid)).mkdir()
                (t / str(kurban.pid) / "cgroup").write_text(f"0::/user.slice/app.slice/{cgroup}\n")
                (t / "systemctl").write_text(f"#!/bin/sh\necho \"$*\" > {t}/kayit\n")
                (t / "systemctl").chmod(0o755)
                subprocess.run(["bash", str(KOK / "system_files/usr/libexec/arristo-zorla-kapat"), ad, str(kurban.pid), "1", "x"],
                               env={"PATH": f"{t}:/usr/bin:/bin", "ARRISTO_PROC": str(t)}, check=True)
                time.sleep(.1)
                oldu = kurban.poll() is not None
                kurban.kill()
                kurban.wait()
                return (t / "kayit").read_text().split()[-1] if (t / "kayit").exists() else "surec" if oldu else "yok"
        self.assertEqual(calis("applications:steam.desktop", "app-steam@autostart.service"), "app-steam@autostart.service")
        self.assertEqual(calis("applications:org.x.Y.desktop", "app-flatpak-org.x.Y-12.scope"), "app-flatpak-org.x.Y-12.scope")
        self.assertEqual(calis("applications:google-chrome.desktop", r"app-google\x2dchrome@a1.service"), r"app-google\x2dchrome@a1.service")
        # Terminalden açılan program terminali öldürmesin
        self.assertEqual(calis("applications:steam.desktop", "app-org.kde.konsole-9.scope"), "surec")
        self.assertEqual(calis("", "app-org.kde.konsole-9.scope"), "surec")
        self.assertEqual(calis("applications:kate.desktop", "app-kateplus-9.scope"), "surec")

    def test_kaldir_komutu(self):
        self.assertEqual(self.kos('return kaldirKomutu("applications:a.desktop")'), "/usr/bin/arristo-kaldir 'applications:a.desktop'")
        self.assertEqual(self.kos('return kaldirKomutu("file:///x/a.txt")'), "")
        komut = self.kos("""return kaldirKomutu("applications:a'; touch kotu; '.desktop")""")
        self.assertEqual(shlex.split(komut)[1:], ["applications:a'; touch kotu; '.desktop"])

    def test_cope_birakilan_program_mi(self):
        """Menüden gelen program kaldırılır, masaüstündeki kısayol dosya gibi çöpe gider."""
        self.assertEqual(self.kos("""return ["applications:x.desktop", "file:///usr/share/applications/x.desktop",
            "file:///var/lib/flatpak/exports/share/applications/a.desktop", "file:///home/b/Masaüstü/x.desktop",
            "file:///home/b/applications/not.txt"].map(kuruluProgramMi)"""), [True, True, True, False, False])

    def test_cop_komutu_kabuga_sizmaz(self):
        komut = self.kos("""return copeAt(["file:///a'; touch kotu; '.txt", "https://x", "file:///$(id)"])""")
        s = subprocess.run(["bash", "-c", "kioclient() { printf '%s\\n' \"$@\"; }; " + komut], capture_output=True, text=True)
        self.assertEqual(s.stdout.split("\n")[:-1], ["move", "file:///a'; touch kotu; '.txt", "file:///$(id)", "trash:/"])
        self.assertEqual(self.kos('return copeAt(["https://x"])'), "")


# Plasma betik ortamının taklidi. Durum dosyada durur: arristo-dock birkaç kez çağırır.
PLASMA = r"""
const fs = require("fs"), yol = process.env.DURUM, d = JSON.parse(fs.readFileSync(yol)), cikti = [];
var gridUnit = 18;
function sar(p, w) {
    return { get type() { return w.tur; }, currentConfigGroup: [],
        get configKeys() { return Object.keys(w.ayar); },
        readConfig(k, v) { return k in w.ayar ? w.ayar[k] : v; },
        writeConfig(k, v) { w.ayar[k] = v;
            if (k === "yokla" && w.tur === "org.arristo.dock" && !process.env.KIRIK) w.ayar.yanit = v; },
        reloadConfig() {}, remove() { p.parcalar.splice(p.parcalar.indexOf(w), 1); },
        get index() { return p.parcalar.indexOf(w); },
        set index(n) { p.parcalar.splice(p.parcalar.indexOf(w), 1); p.parcalar.splice(n, 0, w); } };
}
function panelSar(p) {
    return new Proxy(p, { get(h, k) {
        if (k === "widgets") return t => h.parcalar.filter(w => !t || w.tur === t).map(w => sar(h, w));
        if (k === "addWidget") return t => { const w = { tur: t, ayar: {} }; h.parcalar.push(w); return sar(h, w); };
        return h[k]; } });
}
function Panel() { const p = { parcalar: [] }; d.push(p); return panelSar(p); }
function panels() { return d.map(panelSar); }
function print(x) { cikti.push(String(x)); }
eval(process.argv[process.argv.length - 1]);
fs.writeFileSync(yol, JSON.stringify(d));
console.log(JSON.stringify({ type: "s", data: [cikti.join("\n") + "\n"] }));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Gecis(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.ev = Path(gecici.name)
        (self.ev / "bin").mkdir()
        (self.ev / "plasma.js").write_text(PLASMA)
        for ad, govde in {"busctl": f'exec node "{self.ev}/plasma.js" "${{@: -1}}"', "notify-send": f'echo "$@" >> "{self.ev}/haber"'}.items():
            (self.ev / "bin" / ad).write_text("#!/bin/bash\n" + govde + "\n")
            (self.ev / "bin" / ad).chmod(0o755)
        self.os_release = self.ev / "os-release"
        self.os_release.write_text("surum=1\n")
        self.kur()

    def kur(self, parcalar=None, baslatici=(MAGAZA, X, STEAM), **ek):
        ayar = {P + "icontasks": {"launchers": list(baslatici)}, P + "kickoff": {"icon": "arristo-eco"}}
        self.yaz([
            {"location": "top", "lengthMode": "fill", "height": 30, "parcalar": [{"tur": P + "systemtray", "ayar": {}}]},
            {"location": "bottom", "lengthMode": "fit", "height": 54, **ek,
             "parcalar": [{"tur": t, "ayar": ayar.get(t, {})} for t in parcalar or ESKI]},
        ])

    def yaz(self, d):
        (self.ev / "durum").write_text(json.dumps(d))

    def dock(self):
        return json.loads((self.ev / "durum").read_text())[1]

    def turler(self):
        return [w["tur"] for w in self.dock()["parcalar"]]

    def ayar(self, tur):
        return next(w["ayar"] for w in self.dock()["parcalar"] if w["tur"] == tur)

    def komut(self, ad, **ek):
        ortam = {**os.environ, "PATH": f"{self.ev}/bin:{os.environ['PATH']}", "HOME": str(self.ev), "XDG_CONFIG_HOME": str(self.ev / ".config"),
                 "DURUM": str(self.ev / "durum"), "ARRISTO_SISTEM": str(PAYLAS), "ARRISTO_OS_RELEASE": str(self.os_release),
                 "ARRISTO_DOCK_SURE": "0.2", "ARRISTO_DOCK_BEKLEME": "0.3", **ek}
        s = subprocess.run([sys.executable, str(KOMUT), ad], env=ortam, capture_output=True, text=True, timeout=60)
        self.assertNotIn("Traceback", s.stderr)
        return s.returncode

    def test_gecis_sabitleri_ve_logoyu_tasir(self):
        self.assertEqual(self.komut("ilk"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])
        self.assertEqual(self.ayar("org.arristo.dock")["launchers"], [MAGAZA, X, STEAM])
        self.assertEqual(self.ayar("org.arristo.dock")["icon"], "arristo-eco")
        self.assertEqual(self.dock()["height"], 56)
        self.assertEqual(self.komut("ilk"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])

    def test_kullanicinin_baska_parcasi_ve_yuksekligi_kalir(self):
        self.kur(["org.kde.plasma.weather", *ESKI, "org.kde.plasma.notes"], height=70)
        self.assertEqual(self.komut("ilk"), 0)
        self.assertEqual(self.turler(), ["org.kde.plasma.weather", "org.arristo.dock", "org.kde.plasma.notes"])
        self.assertEqual(self.dock()["height"], 70)

    def test_kendi_duzeni_olana_dokunulmaz(self):
        for degisiklik in ({"location": "left"}, {"lengthMode": "fill"}, {"parcalar": [P + "icontasks"]}):
            with self.subTest(degisiklik):
                self.kur(**degisiklik)
                once = self.dock()
                self.assertEqual(self.komut("ilk"), 0)
                self.assertEqual(self.dock(), once)

    def test_paneller_yuklenmeden_sonuc_cikarilmaz(self):
        dolu = (self.ev / "durum").read_text()
        for komut in ("ilk", "denetle"):
            self.yaz([])
            self.assertEqual(self.komut(komut), 1)
            self.assertFalse((self.ev / ".config/arristo/dock-denetim").exists())
        (self.ev / "durum").write_text(dolu)
        self.assertEqual(self.komut("ilk"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])

    def test_acilmayan_dock_eskiyi_bozmaz(self):
        once = self.dock()
        self.assertEqual(self.komut("ilk", KIRIK="1"), 1)
        self.assertEqual(self.dock(), once)
        self.assertIn("eskisine dönüldü", (self.ev / "haber").read_text())
        # Aynı sürümde bir daha denenmez, güncelleme gelince denenir
        self.assertEqual(self.komut("ilk"), 1)
        self.assertEqual(self.dock(), once)
        self.os_release.write_text("surum=2\n")
        self.assertEqual(self.komut("ilk"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])

    def test_guncelleme_docku_bozarsa_eskisi_kurulur(self):
        self.komut("ilk")
        self.assertEqual(self.komut("denetle", KIRIK="1"), 0)  # sürüm aynı, bakılmaz
        self.os_release.write_text("surum=2\n")
        self.assertEqual(self.komut("denetle", KIRIK="1"), 1)
        self.assertEqual(self.turler(), ESKI)
        self.assertEqual(self.ayar(P + "icontasks")["launchers"], [MAGAZA, X, STEAM])
        self.os_release.write_text("surum=3\n")
        self.assertEqual(self.komut("denetle"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])

    def test_eski_ve_yeni(self):
        self.komut("ilk")
        self.assertEqual(self.komut("eski"), 0)
        self.assertEqual(self.turler(), ESKI)
        self.assertEqual(self.ayar(P + "kickoff")["icon"], "arristo-eco")
        self.assertEqual(self.dock()["height"], 54)
        # Kullanıcı istemedikçe geri gelmez
        self.os_release.write_text("surum=2\n")
        self.komut("ilk")
        self.komut("denetle")
        self.assertEqual(self.turler(), ESKI)
        self.assertEqual(self.komut("yeni"), 0)
        self.assertEqual(self.turler(), ["org.arristo.dock"])

    def test_panel_yokken_yeni(self):
        self.yaz([])
        self.assertEqual(self.komut("yeni"), 0)
        panel, = json.loads((self.ev / "durum").read_text())
        self.assertEqual((panel["location"], panel["height"], len(panel["parcalar"])), ("bottom", 56, 1))

    def test_firefox_yeni_docka_eklenir(self):
        self.komut("ilk")
        kod = ('function applicationExists() { return true; }\nvar PARCA = "tarayici";\n'
               + (PAYLAS / "arristo/gorunum/parcalar.js").read_text("utf-8"))
        node(PLASMA.replace("eval(process.argv[process.argv.length - 1]);", kod.replace("var PARCA", "globalThis.PARCA").replace("(PARCA)", "")
                            .replace('globalThis.PARCA = "tarayici";', 'var PARCA = "tarayici";'))
             .replace("process.env.DURUM", json.dumps(str(self.ev / "durum"))))
        self.assertIn("applications:org.mozilla.firefox.desktop", self.ayar("org.arristo.dock")["launchers"])


@unittest.skipUnless(shutil.which("node"), "node yok")
class YeniKullanici(unittest.TestCase):
    def test_duzen_dogrudan_yeni_docku_kurar(self):
        duzen = next((PAYLAS / "plasma/look-and-feel/org.arristo.desktop/contents/layouts").glob("*.js")).read_text("utf-8")
        with tempfile.TemporaryDirectory() as t:
            durum = Path(t) / "durum"
            durum.write_text("[]")
            ek = """var knownWidgetTypes = ["org.arristo.dock"];
                function applicationExists(a) { return a !== "org.mozilla.firefox.desktop"; }
                function currentActivity() { return "a"; } function desktopsForActivity() { return []; }\n"""
            node(PLASMA.replace("eval(process.argv[process.argv.length - 1]);", ek + duzen).replace("process.env.DURUM", json.dumps(str(durum))))
            _, dock = json.loads(durum.read_text())
        self.assertEqual((dock["location"], dock["height"], dock["hiding"]), ("bottom", 56, "none"))
        self.assertEqual([w["tur"] for w in dock["parcalar"]], ["org.arristo.dock"])
        self.assertEqual(dock["parcalar"][0]["ayar"]["launchers"],
                         ["applications:io.github.kolunmi.Bazaar.desktop", "applications:org.kde.dolphin.desktop", STEAM])


class Gorunum(unittest.TestCase):
    """arristo-gorunum dock'u bir kez ister, başarılıysa bir daha istemez."""

    def test_sira(self):
        with tempfile.TemporaryDirectory() as t:
            ev = Path(t)
            (ev / "bin").mkdir()
            for ad, govde in {"busctl": 'echo "s \\"SONUC:tamam\\""', "sleep": ":", "xdg-mime": ":",
                              "arristo-dock": 'echo "$1" >> "$KAYIT"; [ "$1" != ilk ] || exit ${KIRIK:-0}'}.items():
                (ev / "bin" / ad).write_text(f"#!/bin/sh\n{govde}\n")
                (ev / "bin" / ad).chmod(0o755)
            (ev / ".config/arristo").mkdir(parents=True)
            (ev / ".config/arristo/gorunum-surumu").write_text("1\n")
            (ev / "org.mozilla.firefox.desktop").touch()

            def calistir(**ek):
                (ev / "kayit").write_text("")
                subprocess.run(["bash", str(SISTEM / "usr/libexec/arristo-gorunum")], check=True, capture_output=True, timeout=60,
                               env={"PATH": f"{ev}/bin:/usr/bin:/bin", "HOME": t, "KAYIT": f"{ev}/kayit", "XDG_CURRENT_DESKTOP": "KDE", "XDG_RUNTIME_DIR": t,
                                    "ARRISTO_SISTEM": str(PAYLAS), "ARRISTO_FLATPAK": t, "ARRISTO_DOCK": f"{ev}/bin/arristo-dock", **ek})
                return (ev / "kayit").read_text().split()

            self.assertEqual(calistir(KIRIK="1"), ["ilk", "denetle"])
            self.assertEqual(calistir(), ["ilk", "denetle"])
            self.assertEqual(calistir(), ["denetle"])


class Paket(unittest.TestCase):
    def test_metadata(self):
        m = json.loads((PARCA / "metadata.json").read_text("utf-8"))
        self.assertEqual(m["KPlugin"]["Id"], PARCA.name)
        self.assertIn("org.kde.plasma.launchermenu", m["X-Plasma-Provides"])  # Meta tuşu buna bakar

    def test_kullanilan_ayarlar_tanimli(self):
        ad = {"k": "http://www.kde.org/standards/kcfg/1.0"}
        tanimli = {e.get("name") for e in ET.parse(PARCA / "contents/config/main.xml").getroot().iterfind(".//k:entry", ad)}
        qml = "".join(f.read_text("utf-8") for f in (PARCA / "contents/ui").glob("*.qml"))
        self.assertEqual(set(re.findall(r"Plasmoid\.configuration\.(\w+)", qml)) - {"writeConfig"} - tanimli, set())
        self.assertEqual(set(re.findall(r"\bcfg_(\w+)", qml)) - tanimli, set())

    @unittest.skipUnless(Path(QMLLINT).exists(), "qmllint yok")
    def test_qml_sozdizimi(self):
        for f in PARCA.rglob("*.qml"):
            s = subprocess.run([QMLLINT, str(f)], capture_output=True, text=True)
            self.assertNotRegex(s.stdout + s.stderr, r"(?i)syntax error|expected token|unexpected token", f.name)

    def test_modul(self):
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(SISTEM, t, dirs_exist_ok=True)
            s = subprocess.run(["bash", str(MODUL)], env={**os.environ, "KOK": t}, capture_output=True, text=True)
            self.assertEqual(s.returncode, 0, s.stderr)
            self.assertIn("org/kde/layershell yok", s.stdout)
            (Path(t) / "usr/share/plasma/plasmoids/org.arristo.dock/contents/ui/Sira.qml").unlink()
            self.assertEqual(subprocess.run(["bash", str(MODUL)], env={**os.environ, "KOK": t}, capture_output=True).returncode, 1)

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck yok")
    def test_shellcheck(self):
        s = subprocess.run(["shellcheck", str(MODUL)], capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stdout)


@unittest.skipUnless(dock_taklit.QML and shutil.which("Xvfb") and shutil.which("ldconfig"), "qml veya Xvfb yok")
class Arayuz(unittest.TestCase):
    """Taklit Plasma'da gerçek fare ve klavye olayları."""
    Y = dock_taklit.YUKSEKLIK - 36
    # Simgelerin ekrandaki ortası: logo, mağaza, dosyalar, firefox, steam, müzik, çöp
    X = [564, 614, 664, 714, 764, 814, 877]

    def ac(self, **ek):
        o = dock_taklit.Oturum(**ek)
        self.addCleanup(o.__exit__)
        self.assertIn("HAZIR", o.oku())
        return o

    def temiz(self, o):
        hatalar = [s for s in o.oku().split("\n") if re.search(r"Error|Unable to assign|is not|Binding loop|unavailable", s)]
        self.assertEqual(hatalar, [])

    def son(self, o):
        return [s[5:] for s in o.oku().split("\n") if s.startswith("qml: ")][-1]

    def test_fare(self):
        o = self.ac()
        for x, bekle in ((self.X[1], "GETIR 0"), (self.X[2], "KUCULT 1"), (self.X[3], "GETIR 2.0"), (self.X[4], "GETIR 3")):
            o.git(x, self.Y)
            o.dugme(1)
            self.assertEqual(self.son(o), bekle)
        o.dugme(2)
        self.assertEqual(self.son(o), "YENI 3")
        o.git(self.X[2], self.Y)
        o.dugme(3)
        self.assertEqual(self.son(o), "MENU Dosyalar|-|Yeni pencere|Dock'tan kaldır|Programı kaldır…|-|Kapat")
        self.temiz(o)

    def test_cop_menusu(self):
        o = self.ac()
        o.git(self.X[6], self.Y)
        o.dugme(3)
        self.assertEqual(self.son(o), "MENU Aç|Çöp kutusunu boşalt…")
        self.temiz(o)

    def test_surukleyip_sirala(self):
        o = self.ac()
        o.git(self.X[1], self.Y)
        o.dugme(1, basili=True)
        for x in range(self.X[1], self.X[3] + 1, 10):
            o.git(x, self.Y, 0.03)
        o.dugme(1, basili=False)
        self.assertEqual(self.son(o), "ESITLE Dosyalar,Firefox,Mağaza,Steam,Müzik")
        self.temiz(o)

    def test_baslatici(self):
        o = self.ac()
        o.git(self.X[0], self.Y)
        o.dugme(1)
        o.git(100, 100)
        for t in ("d", "Down", "Return"):
            o.tus(t, 0.3)
        self.assertEqual(self.son(o), "CALISTIR sonuc Discord")
        o.git(self.X[0], self.Y)
        o.dugme(1)
        o.git(100, 100)
        for t in ("Down", "Down", "Right", "Return"):
            o.tus(t, 0.3)
        self.assertRegex(self.son(o), "CALISTIR program ")
        self.temiz(o)

    def test_eksik_moduller_docku_dusurmez(self):
        o = self.ac(bozuk=("org.kde.plasma.private.kicker", "Qt.labs.folderlistmodel"))
        self.assertIn("çöp kutusu yüklenemedi", o.oku())
        o.git(self.X[1], self.Y)
        o.dugme(1)
        self.assertEqual(self.son(o), "GETIR 0")
        o.git(self.X[0], self.Y)
        o.dugme(1)
        self.assertIn("başlatıcı yüklenemedi", o.oku())


if __name__ == "__main__":
    unittest.main()
