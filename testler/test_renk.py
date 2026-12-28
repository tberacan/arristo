"""Simgelerdeki renk noktası: C++ eklentisi, derleme aşaması ve görünüm ayarı."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

DEPO = Path(__file__).resolve().parent.parent
KOK = DEPO / "system_files"
KAYNAK = DEPO / "kaynak/renk-noktasi"
SAHTE = DEPO / "testler/renk_sahte"
SIMGELER = KOK / "usr/share/icons/hicolor/scalable/apps"
sys.path.insert(0, str(KOK / "usr/share/arristo/python"))
import arristo_dosya as ad  # noqa: E402


def _qt_bayraklari():
    if not (shutil.which("cmake") and shutil.which("g++") and shutil.which("pkg-config")):
        return None
    s = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core", "Qt6DBus"], capture_output=True, text=True)
    return s.stdout.split() if s.returncode == 0 else None


QT = _qt_bayraklari()


@unittest.skipUnless(QT, "Qt 6 geliştirme paketleri yok")
class Eklenti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g = tempfile.TemporaryDirectory()
        cls.addClassCleanup(g.cleanup)
        cls.yapi = Path(g.name) / "yapi"
        for komut in (
            ["cmake", "-S", KAYNAK, "-B", cls.yapi, f"-DKF6KIO_DIR={SAHTE}", "-DCMAKE_CXX_FLAGS=-Werror"],
            ["cmake", "--build", cls.yapi, "--parallel"],
            ["g++", "-std=c++20", "-O2", "-fPIC", f"-I{KAYNAK}", SAHTE / "okuyucu_dene.cpp",
             KAYNAK / "renk_okuyucu.cpp", "-o", Path(g.name) / "okuyucu", *QT],
        ):
            s = subprocess.run(komut, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if s.returncode:
                raise AssertionError(s.stdout)
        cls.okuyucu = Path(g.name) / "okuyucu"
        cls.komut = [str(cls.yapi / "arristo-renk-dene"), str(cls.yapi / "arristo_renk_noktasi.so")]

    def setUp(self):
        g = tempfile.TemporaryDirectory()
        self.addCleanup(g.cleanup)
        self.k = Path(os.path.realpath(g.name))
        try:
            os.setxattr(self.k, "user.deneme", b"1")
        except OSError:
            self.skipTest("bu disk etiket saklayamıyor")

    def dosya(self, isim, etiket=None):
        (self.k / isim).write_text("x")
        if etiket:
            os.setxattr(self.k / isim, ad.ETIKET, etiket.encode())
        return str(self.k / isim)

    def simge(self, *yollar):
        s = subprocess.run([*self.komut, *yollar], capture_output=True, check=True)
        return [satir.split(b"\t")[1].decode() for satir in s.stdout.splitlines()]

    def test_her_renk(self):
        yollar = [self.dosya(r.kimlik, r.ad) for r in ad.RENKLER]
        self.assertEqual(self.simge(*yollar), [f"{r.nokta_simgesi}-nokta" for r in ad.RENKLER])

    def test_python_ile_ayni_okur(self):
        etiketler = [None, "iş", "iş, Mavi ,Gri", "Mavişehir,mavi", ",,Sarı", "x" * 3000 + ",Mor"]
        yollar = [self.dosya(f"ş {i}'\"", e) for i, e in enumerate(etiketler)]
        beklenen = [f"{r.nokta_simgesi}-nokta" if r else "" for r in map(ad.rengi_oku, yollar)]
        self.assertEqual(self.simge(*yollar), beklenen)
        self.assertEqual([bool(b) for b in beklenen], [False, False, True, False, True, True])

    def test_baglantilar(self):
        self.dosya("asil", "Mor")
        (self.k / "alt").mkdir()
        (self.k / "alt/goreli").symlink_to("../asil")
        (self.k / "tam").symlink_to(self.k / "asil")
        (self.k / "klasor").symlink_to("alt")
        (self.k / "dongu").symlink_to("dongu")
        (self.k / "kopuk").symlink_to("/yok/boyle")
        mor = "arristo-renk-mor-nokta"
        self.assertEqual(self.simge(*(str(self.k / y) for y in ("alt/goreli", "tam", "klasor/goreli", "dongu", "kopuk"))),
                         [mor, mor, mor, "", ""])

    def test_boyali_klasore_ikinci_nokta_konmaz(self):
        k = self.k / "klasor"
        k.mkdir()
        os.setxattr(k, ad.ETIKET, "Mavi".encode())  # Dolphin'den etiketlenmiş, simgesi boyanmamış
        self.assertEqual(self.simge(str(k)), ["arristo-renk-mavi-nokta"])
        ad.renk_ver(str(k), "mavi")
        self.assertEqual(self.simge(str(k)), [""])
        d = k / ".directory"
        d.write_text(d.read_text().replace("folder-blue", "steam"))  # kullanıcı kendi simgesini seçti
        self.assertEqual(self.simge(str(k)), ["arristo-renk-mavi-nokta"])

    def test_ag_disklerine_dokunmaz(self):
        for y in ("nas/ic", "yerel disk/ic", "ev"):
            (self.k / y).mkdir(parents=True)
        self.dosya("ev/a")
        self.dosya("nas/a")
        self.dosya("yerel disk/a")
        (self.k / "ev/kisayol").symlink_to(self.k / "nas/a")
        (self.k / "ev/nas").symlink_to("../nas")
        kok = str(self.k)
        tablo = self.k / "mountinfo"
        tablo.write_text(
            "60 1 0:40 / / rw shared:1 - composefs composefs ro\n"
            f"61 60 0:50 / {kok}/nas rw - autofs systemd-1 rw\n"
            f"62 60 0:51 / {kok}/nas rw shared:9 - nfs4 sunucu:/x rw\n"
            f"63 60 0:52 / {kok}/yerel\\040disk rw - fuse.sshfs x rw\n"
            f"64 60 0:53 / {kok}/yerel\\040disk rw - fuseblk /dev/sdb1 rw\n")
        yollar = ["ev/a", "nas", "nas/a", "ev/kisayol", "ev/nas/a", "yerel disk/a", "ev/../ev/a", "nas2"]
        s = subprocess.run([self.okuyucu, "yol", tablo, *(f"{kok}/{y}" for y in yollar), "goreli", "/"],
                           capture_output=True, text=True, check=True)
        self.assertEqual(s.stdout.splitlines(),
                         [f"{kok}/ev/a", "-", "-", "-", "-", f"{kok}/yerel disk/a", f"{kok}/ev/a", "-", "-", "/"])

    def test_hizli(self):
        s = subprocess.run([self.okuyucu, "hiz", self.dosya("a", "Gri")], capture_output=True, text=True, check=True)
        self.assertLess(int(s.stdout), 1000, "10000 dosya 1 saniyeden kısa sürmeli")

    @unittest.skipUnless(shutil.which("dbus-run-session"), "dbus yok")
    def test_etiket_degisince_haber_verir(self):
        try:
            subprocess.run([sys.executable, "-c", "from gi.repository import Gio"], check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("python3-gobject yok")
        a = self.dosya("a")
        etiket = f"{sys.executable} '{KOK}/usr/bin/arristo-etiket'"
        betik = (f"'{self.komut[0]}' '{self.komut[1]}' --dinle 4000 \"$1\" > \"$2\" & "
                 'for i in $(seq 100); do grep -q hazir "$2" && break; sleep 0.05; done; '
                 f'{etiket} renk mavi "$1"; {etiket} renk sari "$1"; {etiket} kaldir "$1"; wait')
        cikti = self.k / "cikti"
        s = subprocess.run(["dbus-run-session", "--", "bash", "-c", betik, "x", a, str(cikti)],
                           env={**os.environ, "HOME": str(self.k), "XDG_DATA_HOME": str(self.k / "veri"),
                                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(KOK / "usr/share/arristo/python")},
                           capture_output=True, text=True, timeout=60)
        satirlar = [x.split("\t")[:2] for x in cikti.read_text().splitlines()]
        self.assertEqual(satirlar, [["simge", ""], ["hazir"], ["degisti", "arristo-renk-mavi-nokta"],
                                    ["degisti", "arristo-renk-sari-nokta"], ["degisti", ""]], s.stderr)


class Kaynaklar(unittest.TestCase):
    def test_adlar_ve_simgeler_ayni(self):
        kod = (KAYNAK / "renk_okuyucu.cpp").read_text()
        ciftler = dict(re.findall(r'\{"([^"]+)", QStringLiteral\("([^"]+)"\)\}', kod))
        self.assertEqual(ciftler, {r.ad: f"{r.nokta_simgesi}-nokta" for r in ad.RENKLER})
        for simge in [*ciftler.values(), "arristo-renk"]:
            xml.dom.minidom.parse(str(SIMGELER / f"{simge}.svg"))

    def test_menu_simgesi_kirmizi_degil(self):
        menu = (KOK / "usr/share/kio/servicemenus/arristo-renk.desktop").read_text()
        self.assertIn("\nActions=_SEPARATOR_;arristoRenk1Kirmizi;", menu)
        self.assertIn("\n[Desktop Action _SEPARATOR_]\nIcon=arristo-renk\n", menu)

    def test_yollar_tutuyor(self):
        self.assertIn(f"NOKTA={ad.NOKTA_EKLENTISI}\n", (DEPO / "build_files/moduller/50-dosya.sh").read_text())
        self.assertIn("add_library(arristo_renk_noktasi MODULE", (KAYNAK / "CMakeLists.txt").read_text())

    def _derle(self, rpm, dnf="exit 0"):
        with tempfile.TemporaryDirectory() as g:
            for isim, govde in (("rpm", rpm), ("dnf5", dnf)):
                (Path(g) / isim).write_text(f"#!/bin/bash\n{govde}\n")
                (Path(g) / isim).chmod(0o755)
            cikti = Path(g) / "cikti"
            s = subprocess.run(["bash", KAYNAK / "derle.sh", KAYNAK, cikti], capture_output=True, text=True,
                               env={**os.environ, "PATH": f"{g}:{os.environ['PATH']}"})
            return s.returncode, s.stdout, os.listdir(cikti)

    def test_derlenemezse_sistem_yine_cikar(self):
        kod, yazi, cikti = self._derle("exit 1")
        self.assertEqual((kod, cikti), (0, []))
        self.assertIn("::warning::UYARI", yazi)
        kod, yazi, cikti = self._derle("echo x 1", "[[ $1 != install ]]")
        self.assertEqual((kod, cikti), (0, []))
        self.assertIn("geliştirme paket", yazi)

    def test_surum_tutmazsa_derlemez(self):
        kod, yazi, cikti = self._derle(
            'case "$*" in *-devel*) printf 6.9;; "-qf --qf %{EVR} "*) printf 6.8;; *) echo x 6.8;; esac')
        self.assertEqual((kod, cikti), (0, []))
        self.assertIn("sürümler tutmuyor: Qt 6.8 / devel 6.9", yazi)


if __name__ == "__main__":
    unittest.main()
