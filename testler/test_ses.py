"""Ses ekibinin testleri: ses dosyaları, bir kez çalma, Sneak, süre sınırı, kapatma düğmesi, kapanma kilidi."""
import array
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
SES = SISTEM / "usr/libexec/arristo-ses"
SESLER = SISTEM / "usr/share/sounds/arristo/stereo"
HIZMETLER = SISTEM / "usr/lib/systemd/user"
SURELER = {"acilis": (3.0, 9.0), "kapanis": (1.4, 2.2)}
HIZ = 48000

try:
    from gi.repository import Gio, GLib  # noqa: F401
    GI = True
except ImportError:
    GI = False


def db(x):
    return 20 * math.log10(max(x, 1e-9))


class SesDosyalari(unittest.TestCase):
    def test_baslik(self):
        for ad in SURELER:
            ham = (SESLER / f"{ad}.oga").read_bytes()
            self.assertEqual(ham[:4], b"OggS")
            i = ham.index(b"\x01vorbis")
            self.assertEqual(ham[i + 11], 2, "stereo olmalı")
            self.assertEqual(int.from_bytes(ham[i + 12:i + 16], "little"), HIZ)
            self.assertLess(len(ham), 250_000)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg yok")
    def test_duzey_ve_uclar(self):
        for ad, (en_az, en_cok) in SURELER.items():
            ham = subprocess.run(["ffmpeg", "-v", "error", "-i", SESLER / f"{ad}.oga", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout
            y = array.array("f", ham)
            sure = len(y) / 2 / HIZ
            self.assertTrue(en_az <= sure <= en_cok, f"{ad} {sure}")
            tepe = db(max(max(y), -min(y)))
            self.assertTrue(-7.5 < tepe <= -5.8, f"{ad} tepe {tepe}")
            rms = db(math.sqrt(sum(v * v for v in y) / len(y)))
            self.assertTrue(-26 < rms < -14, f"{ad} rms {rms}")  # kapanış kalın bir ses, kulağa daha kısık gelir
            self.assertLess(db(max(abs(v) for v in y[:96])), -60, "başta tık olmasın")
            self.assertLess(db(max(abs(v) for v in y[-960:])), -60, "sonda tık olmasın")
            # Ani sıçrama tık diye duyulur
            self.assertLess(max(abs(y[i] - y[i - 2]) for i in range(2, len(y))), 0.08)
            self.assertLess(abs(sum(y) / len(y)), 0.001)
            # Tek hoparlörde kaybolmasın
            orta = [(y[i] + y[i + 1]) / 2 for i in range(0, len(y), 2)]
            self.assertLess(rms - db(math.sqrt(sum(v * v for v in orta) / len(orta))), 3)

    def test_lisans(self):
        self.assertIn("juanjo_sound", (SESLER.parent / "LISANS.txt").read_text(encoding="utf-8"))


class Sahte(unittest.TestCase):
    """Sahte wpctl ve pw-play ile gerçek betik çalıştırılır."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        for alt in ("bin", "run", "ayar/arristo", "rt"):
            (self.d / alt).mkdir(parents=True)
        self.calinan = self.d / "calinan"
        self.ortam = {**os.environ, "PATH": f"{self.d}/bin:/usr/bin:/bin", "XDG_CONFIG_HOME": f"{self.d}/ayar",
                      "XDG_RUNTIME_DIR": f"{self.d}/rt", "ARRISTO_SES_ISARET": f"{self.d}/run/caldi",
                      "ARRISTO_SESLER": str(SESLER), "HOME": str(self.d)}
        self.wpctl()
        self.oynatici()
        self.komut("systemctl", f'echo "$*" >> {self.d}/systemctl')

    def komut(self, ad, govde):
        yol = self.d / "bin" / ad
        yol.write_text("#!/bin/sh\n" + govde + "\n")
        yol.chmod(0o755)

    def wpctl(self, duzey="0.40", aygit="alsa_output.pci"):
        self.komut("wpctl", f"""[ "$1" = inspect ] && echo '  * node.name = "{aygit}"' || echo 'Volume: {duzey}'""")

    def oynatici(self, ek=""):
        self.komut("pw-play", f'echo "$*" >> {self.calinan}\n{ek}')

    def calistir(self, *istek):
        basla = time.monotonic()
        s = subprocess.run([sys.executable, SES, *istek], env=self.ortam, capture_output=True, text=True, timeout=30)
        self.sure = time.monotonic() - basla
        self.assertEqual(s.returncode, 0, s.stderr)
        return s.stdout

    def calinanlar(self):
        return self.calinan.read_text().splitlines() if self.calinan.exists() else []


class Acilis(Sahte):
    def test_acilista_bir_kez(self):
        self.assertIn("çaldı", self.calistir("acilis"))
        self.assertIn("zaten", self.calistir("acilis"))
        # Oturum kapanınca /run/user silinir, işaret yine durmalı
        shutil.rmtree(self.d / "rt")
        self.calistir("acilis")
        self.assertEqual(len(self.calinanlar()), 1)
        self.assertIn(f"--media-role Notification {SESLER}/acilis.oga", self.calinanlar()[0])
        (self.d / "run/caldi").unlink()  # yeniden başlatma
        self.calistir("acilis")
        self.assertEqual(len(self.calinanlar()), 2)

    def test_sneak_sessiz_oteki_modlar_sesli(self):
        mod = self.d / "ayar/arristo/mod"
        mod.write_text("sneak\n")
        self.assertIn("Sneak", self.calistir("acilis"))
        self.assertEqual(self.calinanlar(), [])
        for i, ad in enumerate(("oyun", "eco", "standart"), 1):
            mod.write_text(ad + "\n")
            (self.d / "run/caldi").unlink()
            self.calistir("acilis")
            self.assertEqual(len(self.calinanlar()), i, ad)

    def test_sistem_sesi_kapaliysa_calmaz(self):
        for duzey in ("0.40 [MUTED]", "0.00"):
            (self.d / "run/caldi").unlink(missing_ok=True)
            self.wpctl(duzey)
            self.assertIn("sessiz", self.calistir("acilis"))
        self.assertEqual(self.calinanlar(), [])

    def test_ses_karti_gec_gelirse_bekler(self):
        self.komut("wpctl", f"""echo x >> {self.d}/sayac
[ "$(wc -l < {self.d}/sayac)" -gt 3 ] || exit 1
[ "$1" = inspect ] && echo 'node.name = "alsa"' || echo 'Volume: 0.40'""")
        self.assertIn("çaldı", self.calistir("acilis"))

    def test_kapali_dugmesi(self):
        self.assertEqual(self.calistir("durum").strip(), "enable")
        self.calistir("kapat")
        self.assertEqual(self.calistir("durum").strip(), "disable")
        self.calistir("acilis")
        self.assertEqual(self.calinanlar(), [])
        self.calistir("ac")
        self.assertEqual(self.calistir("durum").strip(), "enable")
        self.assertEqual((self.d / "systemctl").read_text().split("\n")[:2],
                         [f"--user {x} arristo-kapanis-sesi.service" for x in ("stop", "start")])


SAHTE_LOGIND = """
import os, sys
from gi.repository import Gio, GLib
XML = '''<node><interface name="org.freedesktop.login1.Manager">
<method name="Inhibit"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="h" direction="out"/></method>
<method name="GetUser"><arg type="u" direction="in"/><arg type="o" direction="out"/></method>
<signal name="PrepareForShutdown"><arg type="b"/></signal></interface>
<interface name="org.freedesktop.login1.User"><property name="State" type="s" access="read"/></interface></node>'''
bilgi = Gio.DBusNodeInfo.new_for_xml(XML)
yol = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
def cagri(y, kim, nesne, arayuz, ad, veri, yanit):
    if ad == "Inhibit":
        oku, yaz = os.pipe()
        liste = Gio.UnixFDList.new()
        sira = liste.append(yaz)
        os.close(yaz)
        print("KILIT", *veri.unpack(), flush=True)
        yanit.return_value_with_unix_fd_list(GLib.Variant("(h)", (sira,)), liste)
        # Yazan uç kapanınca kilit bırakılmıştır
        GLib.io_add_watch(oku, GLib.IO_HUP, lambda *_: print("BIRAKILDI", flush=True) and False)
    else:
        yanit.return_value(GLib.Variant("(o)", ("/kullanici",)))
yol.register_object("/org/freedesktop/login1", bilgi.interfaces[0], cagri, None, None)
yol.register_object("/kullanici", bilgi.interfaces[1], None, lambda *_: GLib.Variant("s", sys.argv[1]), None)
def emir(*_):
    satir = sys.stdin.readline()
    if not satir:
        return False
    yol.emit_signal(None, "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "PrepareForShutdown",
                    GLib.Variant("(b)", (satir.strip() == "kapan",)))
    return True
GLib.io_add_watch(0, GLib.IO_IN, emir)
Gio.bus_own_name_on_connection(yol, "org.freedesktop.login1", Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
"""


@unittest.skipUnless(GI and shutil.which("dbus-daemon"), "PyGObject ya da dbus-daemon yok")
class Kapanis(Sahte):
    """Gerçek bekçi, sahte bir logind ile ayrı bir veri yolunda konuşur."""

    def baslat(self, durum="active"):
        conf = self.d / "bus.conf"
        conf.write_text(f"""<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd"><busconfig><listen>unix:path={self.d}/bus</listen>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/>
</policy></busconfig>""")
        self.ortam["DBUS_SYSTEM_BUS_ADDRESS"] = f"unix:path={self.d}/bus"
        self.surec("dbus-daemon", f"--config-file={conf}", "--nofork")
        while not (self.d / "bus").exists():
            time.sleep(0.02)
        self.logind = self.surec(sys.executable, "-c", SAHTE_LOGIND, durum, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, text=True)
        self.bekci = self.surec(sys.executable, SES, "kapanis-bekle", stdout=subprocess.DEVNULL)
        self.assertEqual(self.satir(), "KILIT shutdown Arristo Kapanış sesi delay")
        time.sleep(0.2)

    def surec(self, *komut, **ek):
        s = subprocess.Popen(komut, env=self.ortam, **ek)

        def bitir():
            s.kill()
            s.wait()
            for uc in (s.stdin, s.stdout):
                if uc:
                    uc.close()
        self.addCleanup(bitir)
        return s

    def satir(self):
        signal.alarm(15)  # test askıda kalmasın
        try:
            return self.logind.stdout.readline().strip()
        finally:
            signal.alarm(0)

    def kapan(self, emir="kapan"):
        basla = time.monotonic()
        self.logind.stdin.write(emir + "\n")
        self.logind.stdin.flush()
        cevap = self.satir()
        return cevap, time.monotonic() - basla

    def test_ses_bitince_kilit_birakilir(self):
        self.oynatici("sleep 0.5")
        self.baslat()
        cevap, sure = self.kapan()
        self.assertEqual(cevap, "BIRAKILDI")
        self.assertTrue(0.5 <= sure < 1.5, sure)
        self.assertIn("kapanis.oga", self.calinanlar()[0])

    def test_takilan_ses_kapanmayi_en_cok_iki_saniye_bekletir(self):
        self.oynatici("exec sleep 20")
        self.baslat()
        cevap, sure = self.kapan()
        self.assertEqual(cevap, "BIRAKILDI")
        self.assertTrue(2.0 < sure < 3.0, sure)

    def test_takilan_wpctl(self):
        self.komut("wpctl", "exec sleep 20")
        self.baslat()
        self.assertLess(self.kapan()[1], 1.0)
        self.assertEqual(self.calinanlar(), [])

    def test_ses_yoksa_beklemez(self):
        self.wpctl(aygit="auto_null")
        self.baslat()
        self.assertLess(self.kapan()[1], 0.8)
        self.assertEqual(self.calinanlar(), [])

    def test_sneak_ve_sonradan_kapatma(self):
        (self.d / "ayar/arristo/mod").write_text("sneak\n")
        self.baslat()
        self.assertLess(self.kapan()[1], 0.8)
        self.assertEqual(self.calinanlar(), [])

    def test_oturum_ekranda_degilse_calmaz(self):
        self.baslat("closing")
        self.assertEqual(self.kapan()[0], "BIRAKILDI")
        self.assertEqual(self.calinanlar(), [])

    def test_vazgecilen_kapanmadan_sonra_kilit_yenilenir(self):
        self.baslat()
        self.assertEqual(self.kapan()[0], "BIRAKILDI")
        self.assertTrue(self.kapan("vazgec")[0].startswith("KILIT"))
        self.assertEqual(self.kapan()[0], "BIRAKILDI")
        self.assertEqual(len(self.calinanlar()), 2)


class Hizmetler(unittest.TestCase):
    def test_acilisi_bekletmez(self):
        for ad in ("acilis", "kapanis"):
            metin = (HIZMETLER / f"arristo-{ad}-sesi.service").read_text(encoding="utf-8")
            self.assertIn("Type=exec", metin)  # oneshot olsaydı hedef sesin bitmesini beklerdi
            self.assertNotRegex(metin, r"(?m)^(Before|RequiredBy|Requires|BindsTo)=")
            self.assertIn("After=plasma-workspace.target", metin)
            self.assertIn("ConditionPathExists=!%E/arristo/ses-kapali", metin)
        self.assertNotRegex(metin, r"(?m)^PartOf=")

    def test_tmpfiles(self):
        self.assertIn("d /run/arristo-ses 1777 root root -",
                      (SISTEM / "usr/lib/tmpfiles.d/arristo-ses.conf").read_text(encoding="utf-8"))

    def test_plasma_sesleri_modulde_kapanir(self):
        betik = (KOK / "build_files/moduller/85-ses.sh").read_text(encoding="utf-8")
        kod = betik.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        with tempfile.NamedTemporaryFile("w+", suffix=".notifyrc", encoding="utf-8") as f:
            f.write("[Event/startkde]\nName=Login\nSound=desktop-login\nAction=Sound\n\n"
                    "[Event/exitkde]\nAction=Popup|Sound\n\n[Event/warning]\nAction=Popup|Sound\n")
            f.flush()
            subprocess.run([sys.executable, "-c", kod, f.name], check=True, capture_output=True)
            sonuc = Path(f.name).read_text(encoding="utf-8")
        self.assertEqual([s for s in sonuc.splitlines() if s.startswith("Action")],
                         ["Action=", "Action=Popup", "Action=Popup|Sound"])

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck yok")
    def test_shellcheck(self):
        s = subprocess.run(["shellcheck", KOK / "build_files/moduller/85-ses.sh"], capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stdout)


class AraclarPenceresi(unittest.TestCase):
    def test_dugme(self):
        sys.path.insert(0, str(SISTEM / "usr/share/arristo/python"))
        import arristo_araclar as a
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML yok")
        tr = a._yaml(SISTEM / "usr/share/yafti/locale/tr.yml")
        arac = next(x for x in a.araclar({}, tr, lambda _: True) if x.kimlik == "arristo-ses")
        self.assertEqual(arac.ad, "Açılış ve kapanış sesi")
        self.assertEqual([(s.ad, s.komut) for s in arac.secenekler],
                         [("Aç", "/usr/libexec/arristo-ses ac"), ("Kapat", "/usr/libexec/arristo-ses kapat")])
        self.assertEqual(a.durum_adi(arac, "disable"), "Kapalı")
        self.assertTrue(a.degerlendir(arac, arac.secenekler[1], 0, "", "disable")[0])


if __name__ == "__main__":
    unittest.main()
