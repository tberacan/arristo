"""Kurulum ekibinin testleri. İnternet kullanmaz, her şey geçici klasörde olur."""
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest import mock

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "system_files/usr/share/arristo/python"))
import arristo_kurulum as ak  # noqa: E402
from gi.repository import Gio, GLib  # noqa: E402


def png(en=64, boy=64, renk=(26, 119, 217)):
    def parca(ad, veri):
        return struct.pack(">I", len(veri)) + ad + veri + struct.pack(">I", zlib.crc32(ad + veri))
    ham = b"".join(b"\0" + bytes(renk) * en for _ in range(boy))
    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", en, boy, 8, 2, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(ham)) + parca(b"IEND", b""))


def elf(tur=2, islemci=62):
    bas = bytearray(64)
    bas[:11] = b"\x7fELF\x02\x01\x01\x00AI" + bytes([tur])
    struct.pack_into("<HH", bas, 16, 2, islemci)
    struct.pack_into("<Q", bas, 40, 64)       # bölüm tablosu başlığın hemen ardında
    struct.pack_into("<HHH", bas, 58, 64, 2, 0)
    return bytes(bas) + bytes(128)


GIRDI = """[Desktop Entry]
Type=Application
Name=Sample
Name[tr]=Örnek Çizim
Exec=AppRun --no-sandbox %U
Icon=ornek
Categories=Graphics;
MimeType=image/png;
X-AppImage-Version=1.2.3
"""


def appimage_yap(hedef, girdi=GIRDI, kur=None, **k):
    """Küçük bir ELF başlığı + gerçek squashfs içeriği."""
    with tempfile.TemporaryDirectory() as g:
        kok = Path(g) / "AppDir"
        (kok / "usr/share/icons/hicolor/256x256/apps").mkdir(parents=True)
        if girdi:
            (kok / "ornek.desktop").write_text(girdi)
        (kok / "usr/share/icons/hicolor/256x256/apps/ornek.png").write_bytes(png(256, 256))
        (kok / "ornek.png").symlink_to("usr/share/icons/hicolor/256x256/apps/ornek.png")
        (kok / ".DirIcon").symlink_to("ornek.png")
        if kur:
            kur(kok)
        kare = Path(g) / "a.squashfs"
        subprocess.run(["mksquashfs", str(kok), str(kare), "-quiet", "-no-progress", "-all-root"],
                       check=True, stdout=subprocess.DEVNULL)
        Path(hedef).write_bytes(elf(**k) + kare.read_bytes())
    return Path(hedef)


def lnk(hedef, arg="", unicode_=False):
    bayrak = 2 | (0x20 if arg else 0) | 0x80
    if unicode_:
        yol = hedef.encode("utf-16-le") + b"\0\0"
        bilgi = struct.pack("<IIIIIIIII", 0x24 + 1 + len(yol), 0x24, 1, 0, 0x24, 0, 0x24, 0x25, 0) + b"\0" + yol
    else:
        yol = hedef.encode("cp1254") + b"\0"
        bilgi = struct.pack("<IIIIIII", 0x1C + len(yol), 0x1C, 1, 0, 0x1C, 0, 0x1C) + yol
    ham = struct.pack("<I16sI", 0x4C, b"\0" * 16, bayrak).ljust(0x4C, b"\0") + bilgi
    if arg:
        ham += struct.pack("<H", len(arg)) + arg.encode("utf-16-le")
    return ham


class Temel(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory(prefix="arristo test $ev ")
        self.addCleanup(self.gecici.cleanup)
        self.ev = Path(self.gecici.name)
        self.inen = self.ev / "İndirilenler"
        self.inen.mkdir()
        ortam = {"HOME": str(self.ev), "XDG_DATA_HOME": str(self.ev / "veri"),
                 "XDG_CACHE_HOME": str(self.ev / "onbellek"), "FLATPAK_USER_DIR": str(self.ev / "fp"),
                 "XDG_RUNTIME_DIR": ""}
        yama = mock.patch.dict(os.environ, ortam)
        yama.start()
        self.addCleanup(yama.stop)
        # gerçek çöp kutusu yerine geçici klasör
        self.cop = self.ev / "cop"
        self.cop.mkdir()
        yama = mock.patch.object(ak, "_cope", lambda y: shutil.move(str(y), str(self.cop / y.name)))
        yama.start()
        self.addCleanup(yama.stop)

    def dosya(self, ad, veri=b"x"):
        yol = self.inen / ad
        yol.write_bytes(veri)
        return yol


class AdTuret(unittest.TestCase):
    def test_adlar(self):
        for dosya, ad in {
            "discord-0.0.54.deb": "Discord",
            "google-chrome-stable_current_amd64.deb": "Google Chrome",
            "Obsidian-1.5.3.AppImage": "Obsidian",
            "DiscordSetup.exe": "Discord",
            "code_1.85.1-1702462158_amd64.deb": "Code",
            "vlc-3.0.20-win64.exe": "Vlc",
            "krita-5.2.2-x86_64.appimage": "Krita",
            "zoom_x86_64.rpm": "Zoom",
            "Minecraft.tar.gz": "Minecraft",
            "balenaEtcher-1.18.11-x64.AppImage": "Balena Etcher",
            "spotify-client_1.2.31_amd64 (1).deb": "Spotify Client",
            "7z2301-x64.exe": "7z2301",
            "setup.exe": "setup",
        }.items():
            with self.subTest(dosya):
                self.assertEqual(ak.ad_turet(dosya), ad)

    def test_magaza(self):
        self.assertEqual(ak.magaza_kimligi("Discord"), "com.discordapp.Discord")
        self.assertEqual(ak.magaza_kimligi("Spotify client"), "com.spotify.Client")
        self.assertIsNone(ak.magaza_kimligi("Codeblocks"))
        self.assertEqual(ak.magaza_komutlari("Discord")[0], ["bazaar", "appstream:com.discordapp.Discord"])
        self.assertEqual(ak.magaza_komutlari("Bir Şey; rm")[0], ["bazaar", "--search-for", "Bir Şey; rm"])

    def test_temiz(self):
        self.assertEqual(ak.temiz("a\n\u202eb\0  c"), "a b c")
        self.assertEqual(len(ak.temiz("x" * 500)), 60)

    def test_slug(self):
        self.assertEqual(ak.slug("Örnek Çizim İĞ!"), "ornek-cizim-ig")
        self.assertEqual(ak.slug("../../日本"), "program")


class AppImage(Temel):
    def test_oku_ve_kur(self):
        d = ak.incele(appimage_yap(self.inen / "Ornek-1.2.3.AppImage"))
        self.assertTrue(d.kurulabilir, d.aciklama)
        self.assertEqual((d.ad, d.surum, d.simge_uzanti), ("Örnek Çizim", "1.2.3", "png"))
        self.assertEqual(d.simge, png(256, 256))
        oranlar = []
        kimlik = ak.appimage_kur(d, ilerle=oranlar.append)
        self.assertEqual(oranlar[-1], 1)
        hedef = ak.program_yolu(kimlik)
        self.assertEqual(hedef.read_bytes(), d.yol.read_bytes())
        self.assertTrue(os.access(hedef, os.X_OK))
        menu = ak.masaustu_yolu(kimlik)
        if shutil.which("desktop-file-validate"):
            s = subprocess.run(["desktop-file-validate", str(menu)], capture_output=True, text=True)
            self.assertEqual(s.returncode, 0, s.stdout)
        self.assertIn("%U", menu.read_text())
        # kaydedilen açma komutunda dosya kodu olmaz
        self.assertEqual(ak.calistirma(kimlik, ak._kayit_oku()[kimlik])[-2:], [str(hedef), "--no-sandbox"])
        self.assertEqual([k["ad"] for k in ak.kurulanlar()], ["Örnek Çizim"])

    def test_menu_gercekten_calisir(self):
        """Boşluk ve $ içeren ev klasöründe menü girdisi doğru programı açar."""
        d = ak.incele(appimage_yap(self.inen / "a.AppImage"))
        with mock.patch.object(ak, "_fuse_var", return_value=True):
            kimlik = ak.appimage_kur(d)
        cikti = self.ev / "calisti"
        ak.program_yolu(kimlik).write_text(f"#!/bin/sh\nprintf '%s\\n' \"$0\" \"$@\" > '{cikti}'\n")
        uyg = Gio.DesktopAppInfo.new_from_filename(str(ak.masaustu_yolu(kimlik)))
        uyg.launch([Gio.File.new_for_path("/tmp/x")], None)
        for _ in range(50):
            if cikti.exists() and cikti.read_text().count("\n") >= 3:
                break
            GLib.usleep(50000)
        self.assertEqual(cikti.read_text().split("\n")[:3],
                         [str(ak.program_yolu(kimlik)), "--no-sandbox", "/tmp/x"])

    def test_yenileme_ve_ad_catismasi(self):
        ilk = ak.appimage_kur(ak.incele(appimage_yap(self.inen / "a.AppImage")))
        yeni = ak.incele(appimage_yap(self.inen / "b.AppImage", GIRDI.replace("1.2.3", "2.0")))
        self.assertEqual(ak.eski_surum(yeni)["kimlik"], ilk)
        self.assertEqual(ak.appimage_kur(yeni), ilk)
        self.assertEqual(ak.kurulanlar()[0]["surum"], "2.0")

        def baska(kok):
            (kok / "ornek.desktop").rename(kok / "bambaska.desktop")
        ucuncu = ak.incele(appimage_yap(self.inen / "c.AppImage", kur=baska))
        self.assertEqual(ak.appimage_kur(ucuncu), f"{ilk}-2")
        self.assertEqual(len(ak.kurulanlar()), 2)

    def test_kullanicinin_dosyasini_ezmez(self):
        ak.masaustu_yolu("ornek-cizim").parent.mkdir(parents=True)
        ak.masaustu_yolu("ornek-cizim").write_text("bana dokunma")
        kimlik = ak.appimage_kur(ak.incele(appimage_yap(self.inen / "a.AppImage")))
        self.assertEqual(kimlik, "ornek-cizim-2")
        self.assertEqual(ak.masaustu_yolu("ornek-cizim").read_text(), "bana dokunma")

    def test_kotu_niyetli_icerik(self):
        gizli = self.ev / "gizli.png"
        gizli.write_bytes(png(10, 10))

        def kotu(kok):
            (kok / ".DirIcon").unlink()
            (kok / ".DirIcon").symlink_to(gizli)
            (kok / "ornek.png").unlink()
            (kok / "ornek.png").symlink_to("../../../../../../.." + str(gizli))
            shutil.rmtree(kok / "usr")
            (kok / "usr").symlink_to("/")
        kotu_girdi = GIRDI.replace("Name[tr]=Örnek Çizim", "Name[tr]=<b>x</b>\\nExec=rm") \
            .replace("--no-sandbox", '"a;b" "`x` $HOME" %i')
        d = ak.incele(appimage_yap(self.inen / "a.AppImage", kotu_girdi, kotu))
        self.assertTrue(d.kurulabilir)
        self.assertEqual(d.simge, b"")
        kimlik = ak.appimage_kur(d)
        metin = ak.masaustu_yolu(kimlik).read_text()
        # biri programın kendisi, biri bizim "Kaldır" eylemimiz
        exec_ = [s for s in metin.splitlines() if s.startswith("Exec=")]
        self.assertEqual([s.startswith("Exec=/usr/bin/arristo-kaldir arristo-") for s in exec_], [False, True])
        komut = Gio.DesktopAppInfo.new_from_filename(str(ak.masaustu_yolu(kimlik))).get_commandline()
        _, argv = GLib.shell_parse_argv(komut)
        self.assertEqual(argv[-3:], ["a;b", "`x` $HOME", "%U"])

    def test_simge_yolu_disari_cikamaz(self):
        g = ak._girdi_oku(b"[Desktop Entry]\nName=a\nIcon=../../etc/passwd\nExec=x\n")
        self.assertEqual(g["simge"], "passwd")
        self.assertEqual(ak._girdi_oku(b"[Desktop Entry]\nName=a\nIcon=*\nExec='x\n")["simge"], "")
        self.assertIsNone(ak._girdi_oku(b"\xff\xfe bozuk"))

    def test_eski_tur_ve_bilinmeyen_icerik(self):
        d = ak.incele(self.dosya("Eski_Program-1.0-x86_64.AppImage", elf(tur=1) + b"iso" * 100))
        self.assertTrue(d.kurulabilir)
        self.assertEqual(d.ad, "Eski Program")
        ak.appimage_kur(d)
        d = ak.incele(self.dosya("Dwarf-1.0.AppImage", elf() + b"DWARFS" + bytes(200)))
        self.assertTrue(d.kurulabilir)
        ak.appimage_kur(d)
        self.assertEqual(len(ak.kurulanlar()), 2)

    def test_bozuk_ve_yanlis_islemci(self):
        tam = appimage_yap(self.inen / "tam.AppImage").read_bytes()
        for ad, veri in {"yarim": tam[:-4096], "html": b"<html>404</html>", "kisa": tam[:40],
                         "govdesiz": elf()}.items():
            with self.subTest(ad):
                d = ak.incele(self.dosya(f"{ad}.AppImage", veri))
                self.assertFalse(d.kurulabilir)
                self.assertIn("yarım", d.aciklama)
        with mock.patch.object(ak.platform, "machine", return_value="x86_64"):
            d = ak.incele(self.dosya("arm.AppImage", elf(islemci=183) + b"x" * 99))
        self.assertIn("işlemci", d.aciklama)
        self.assertIn("boş", ak.incele(self.dosya("bos.AppImage", b"")).aciklama)
        self.assertIn("yerinde yok", ak.incele(self.inen / "yok.AppImage").aciklama)

    def test_vazgecince_iz_kalmaz(self):
        d = ak.incele(appimage_yap(self.inen / "a.AppImage"))
        iptal = threading.Event()
        iptal.set()
        with self.assertRaises(ak.Iptal):
            ak.appimage_kur(d, iptal)
        self.assertEqual(list((ak.kok() / "programlar").iterdir()), [])
        self.assertEqual(ak.kurulanlar(), [])


class Kaldirma(Temel):
    def setUp(self):
        super().setUp()
        self.kimlik = ak.appimage_kur(ak.incele(appimage_yap(self.inen / "a.AppImage")))

    def test_kaldir(self):
        ak.kaldir(self.kimlik)
        self.assertFalse(ak.program_yolu(self.kimlik).exists())
        self.assertFalse(ak.masaustu_yolu(self.kimlik).exists())
        self.assertEqual(ak.simge_bul(self.kimlik), "")
        self.assertEqual(ak.kurulanlar(), [])
        self.assertEqual(len(list(self.cop.iterdir())), 1)
        self.assertTrue((self.inen / "a.AppImage").exists())

    def test_sahte_kayit_disari_cikamaz(self):
        kurban = self.ev / "kurban"
        kurban.mkdir()
        defter = ak.kok() / "kurulanlar.json"
        kayitlar = json.loads(defter.read_text())
        kayitlar["../../../kurban"] = {"tur": "windows", "ad": "x"}
        defter.write_text(json.dumps(kayitlar))
        with self.assertRaises(ak.Hata):
            ak.kaldir("../../../kurban")
        self.assertTrue(kurban.exists())

    def test_bag_uzerinden_silmez(self):
        kurban = self.ev / "kurban"
        kurban.mkdir()
        (kurban / f"{self.kimlik}.AppImage").write_text("önemli")
        shutil.rmtree(ak.kok() / "programlar")
        (ak.kok() / "programlar").symlink_to(kurban)
        with self.assertRaises(ak.Hata):
            ak.kaldir(self.kimlik)
        self.assertTrue((kurban / f"{self.kimlik}.AppImage").exists())

    def test_bozuk_defter(self):
        (ak.kok() / "kurulanlar.json").write_text("{bozuk")
        self.assertEqual(ak.kurulanlar(), [])


class Flatpak(Temel):
    def test_ref(self):
        yol = self.dosya("x.flatpakref", b"[Flatpak Ref]\nTitle=Firefox from flathub\nName=org.mozilla.firefox\n"
                                          b"Url=https://dl.flathub.org/repo/\nIsRuntime=false\n")
        d = ak.incele(yol)
        self.assertTrue(d.kurulabilir, d.aciklama)
        self.assertEqual((d.ad, d.flatpak_kimlik), ("Firefox", "org.mozilla.firefox"))
        cagri = []

        def sahte(arg, iptal=None, ilerle=None):
            cagri.append(arg)
            return 0, ""
        with mock.patch.object(ak, "_flatpak", sahte):
            ak.flatpak_kur(d)
        self.assertEqual(cagri[-1], ["install", "--user", "-y", "--or-update", "--from", str(yol)])

    def test_kotu_ref(self):
        for govde in (b"Name=--help\nUrl=https://x/", b"Name=a.b.c\nUrl=http://x/", b"Url=https://x/", b""):
            self.assertFalse(ak.incele(self.dosya("x.flatpakref", b"[Flatpak Ref]\n" + govde)).kurulabilir)

    def test_bozuk_paket(self):
        self.assertFalse(ak.incele(self.dosya("x.flatpak", b"flatpak\0\1\0\x89\xe5" + bytes(50))).kurulabilir)
        self.assertFalse(ak.incele(self.dosya("y.flatpak", os.urandom(4096))).kurulabilir)

    def test_ilerleme(self):
        self.assertAlmostEqual(ak.ilerleme_coz("Installing 2/4… ████ 50%  1.2 MB/s"), 0.375)
        self.assertAlmostEqual(ak.ilerleme_coz("Installing… 20%"), 0.2)
        self.assertIsNone(ak.ilerleme_coz("Looking for matches…"))

    def test_sahte_flatpak_ciktisi(self):
        araclar = self.ev / "arac"
        araclar.mkdir()
        (araclar / "flatpak").write_text("#!/bin/sh\n[ -t 1 ] || exit 9\nprintf 'Installing 1/2… 50%%\\r'\n"
                                         "sleep 0.2\nprintf 'Installing 2/2… 100%%\\n'\nexit 3\n")
        (araclar / "flatpak").chmod(0o755)
        oranlar = []
        with mock.patch.dict(os.environ, {"PATH": f"{araclar}:{os.environ['PATH']}"}):
            kod, _ = ak._flatpak(["x"], ilerle=oranlar.append)
        self.assertEqual(kod, 3)
        self.assertEqual((oranlar[0], oranlar[-1]), (0.25, 1.0))


class Windows(Temel):
    def setUp(self):
        super().setUp()
        araclar = self.ev / "arac"
        araclar.mkdir()
        self.umu = araclar / "umu-run"
        self.gunluk = self.ev / "umu.txt"
        c = '"$WINEPREFIX/drive_c'
        self.menu = "ProgramData/Microsoft/Windows/Start Menu/Programs"
        (self.ev / "o.lnk").write_bytes(lnk("C:\\Program Files\\Örnek\\ORNEK.EXE", '--baslat "a b"'))
        (self.ev / "u.lnk").write_bytes(lnk("C:\\Program Files\\Örnek\\unins000.exe"))
        self.umu.write_text(f"""#!/bin/sh
printf '%s\\n' "$@" > '{self.gunluk}'
mkdir -p {c}/Program Files/Örnek" {c}/{self.menu}" {c}/windows"
echo > {c}/windows/notepad.exe"
echo > {c}/Program Files/Örnek/ornek.exe"
echo > {c}/Program Files/Örnek/unins000.exe"
cp '{self.ev}/o.lnk' {c}/{self.menu}/Örnek Program.lnk"
cp '{self.ev}/u.lnk' {c}/{self.menu}/Uninstall Örnek.lnk"
ln -sfn / "$WINEPREFIX/kok"
""")
        self.umu.chmod(0o755)
        yama = mock.patch.dict(os.environ, {"PATH": f"{araclar}:{os.environ['PATH']}"})
        yama.start()
        self.addCleanup(yama.stop)

    def test_kur_ve_kaldir(self):
        d = ak.incele(self.dosya("OrnekSetup-1.0.exe", b"MZ" + bytes(100)))
        self.assertEqual((d.tur, d.kurulabilir), ("windows", True))
        k = ak.windows_calistir(d, threading.Event(), threading.Event())
        self.assertEqual([(a.ad, a.hedef, a.argumanlar) for a in k.adaylar],
                         [("Örnek Program", "Program Files/Örnek/ornek.exe", ["--baslat", "a b"])])
        kimlik = ak.windows_bitir(k, k.adaylar[0])
        komut = Gio.DesktopAppInfo.new_from_filename(str(ak.masaustu_yolu(kimlik))).get_commandline()
        _, argv = GLib.shell_parse_argv(komut)
        self.assertEqual(argv, ["env", f"WINEPREFIX={ak.onek_yolu(kimlik)}", "GAMEID=umu-default", "umu-run",
                                str(ak.onek_yolu(kimlik) / "drive_c/Program Files/Örnek/ornek.exe"),
                                "--baslat", "a b"])
        ak.kaldir(kimlik)
        self.assertFalse(ak.onek_yolu(kimlik).exists())
        self.assertTrue(Path("/usr").exists())

    def test_msi(self):
        yol = self.dosya("Ornek.msi", b"\xd0\xcf\x11\xe0" + bytes(100))
        ak.windows_calistir(ak.incele(yol), threading.Event(), threading.Event())
        self.assertEqual(self.gunluk.read_text().split("\n")[:3],
                         ["msiexec", "/i", "Z:" + str(yol).replace("/", "\\")])

    def test_kurulumsuz_program_ve_vazgecme(self):
        self.umu.write_text("#!/bin/sh\nmkdir -p \"$WINEPREFIX/drive_c\"\n")
        d = ak.incele(self.dosya("tasinabilir.exe", b"MZ" + bytes(100)))
        k = ak.windows_calistir(d, threading.Event(), threading.Event())
        self.assertEqual(k.adaylar, [])
        ak.onek_temizle(k.kimlik)
        self.assertFalse(ak.onek_yolu(k.kimlik).exists())
        k = ak.windows_calistir(d, threading.Event(), threading.Event())
        kimlik = ak.windows_bitir(k, ak.Aday("Taşınabilir", ""))
        self.assertTrue((ak.onek_yolu(kimlik) / "drive_c/Arristo/tasinabilir.exe").is_file())
        ak.onek_temizle(kimlik)  # kayıtlı programa dokunmaz
        self.assertTrue(ak.onek_yolu(kimlik).exists())

    def test_iptal(self):
        self.umu.write_text("#!/bin/sh\nsleep 60\n")
        d = ak.incele(self.dosya("a.exe", b"MZ" + bytes(100)))
        iptal = threading.Event()
        threading.Timer(0.5, iptal.set).start()
        with self.assertRaises(ak.Iptal):
            ak.windows_calistir(d, iptal, threading.Event())
        self.assertFalse(ak.onek_yolu("a").exists())

    def test_kisayol(self):
        for u in (True, False):
            self.assertEqual(ak.kisayol_oku(lnk("C:\\Ş\\a.exe", "x", u)), ("C:\\Ş\\a.exe", ["x"]))
        self.assertEqual(ak.kisayol_oku(b""), ("", []))
        self.assertEqual(ak.kisayol_oku(lnk("C:\\a.exe")[:0x50]), ("", []))
        c = self.ev / "c"
        c.mkdir()
        for kotu in ("C:\\..\\gizli", "D:\\a", "C:\\", "\\\\sunucu\\a", ""):
            self.assertEqual(ak._windows_yolu(c, kotu), "")

    def test_calismayan_oyun(self):
        d = ak.incele(self.dosya("VALORANT Installer.exe", b"MZ" + bytes(100)))
        self.assertFalse(d.kurulabilir)
        self.assertIn("çalışmaz", d.aciklama)


class Digerleri(Temel):
    def test_tek_cumle(self):
        for ad in ("a.deb", "a.rpm", "a.run", "a.sh", "a.tar.gz", "a.tar.xz", "a.zip"):
            with self.subTest(ad):
                d = ak.incele(self.dosya(ad))
                self.assertFalse(d.kurulabilir)
                self.assertIn("mağazada", d.aciklama)
                self.assertEqual(d.aciklama.count("."), 1)

    def test_arsivdeki_appimage(self):
        ic = appimage_yap(self.ev / "ic").read_bytes()
        kotu_ad = "../../../kacak/Ornek-1.0.AppImage"
        z = self.inen / "a.zip"
        with zipfile.ZipFile(z, "w") as a:
            a.writestr("oku.txt", "x")
            a.writestr(kotu_ad, ic)
        t = self.inen / "a.tar.gz"
        with tarfile.open(t, "w:gz") as a:
            bilgi = tarfile.TarInfo(kotu_ad)
            bilgi.size = len(ic)
            a.addfile(bilgi, io.BytesIO(ic))
        for yol in (z, t):
            with self.subTest(yol.name):
                d = ak.incele(yol)
                self.assertEqual(d.arsiv_uyesi, kotu_ad)
                cikan = ak.arsivden_al(d)
                self.assertTrue(cikan.is_relative_to(ak.onbellek()))
                self.assertEqual(cikan.name, "Ornek-1.0.AppImage")
                self.assertTrue(ak.incele(cikan).kurulabilir)
                ak.gecici_sil(cikan)
                self.assertFalse(cikan.parent.exists())
                ak.gecici_sil(yol)
                self.assertTrue(yol.exists())

    def test_arsivdeki_bag_yok_sayilir(self):
        t = self.inen / "a.tar"
        with tarfile.open(t, "w") as a:
            bilgi = tarfile.TarInfo("x.AppImage")
            bilgi.type, bilgi.linkname = tarfile.SYMTYPE, "/etc/passwd"
            a.addfile(bilgi)
        self.assertEqual(ak.incele(t).arsiv_uyesi, "")

    def test_guven(self):
        yol = self.dosya("a.exe")
        self.assertFalse(ak.guveniliyor_mu(yol))
        ak.guven(yol)
        self.assertTrue(ak.guveniliyor_mu(yol))
        yol.write_bytes(b"degisti")
        self.assertFalse(ak.guveniliyor_mu(yol))

    def test_kaynak_site(self):
        yol = self.dosya("a.exe")
        self.assertEqual(ak.kaynak_site(yol), "")
        for adres, site in {b"https://k:s@discord.com/x?y=1": "discord.com", b"http://[bozuk": "",
                            b"https://<b>x</b>/": ""}.items():
            with mock.patch.object(ak.os, "getxattr", return_value=adres):
                self.assertEqual(ak.kaynak_site(yol), site)

    def test_bildirim(self):
        self.assertTrue(ak.ilgilenilir("/x/Discord.AppImage"))
        for ad in ("a.AppImage.part", "a.exe.crdownload", ".gizli.exe", "resim.png", "a.zip"):
            self.assertFalse(ak.ilgilenilir(ad))
        self.assertEqual(ak.bildirim("/x/DiscordSetup.exe"), ("Discord indi", "Kurmak ister misin?", "Kur"))


class Modul(unittest.TestCase):
    def test_mimeapps_ezilmez(self):
        """Derleme modülündeki parça var olan satırları korur, bizimkileri bir kez yazar."""
        modul = (KOK / "build_files/moduller/20-kurulum.sh").read_text()
        kod = modul.split("<<'PY'\n")[1].split("\nPY\n")[0]
        with tempfile.TemporaryDirectory() as g:
            liste = Path(g) / "mimeapps.list"
            liste.write_text("[Default Applications]\ntext/plain=a.desktop\n"
                             "application/vnd.flatpak.ref=io.github.kolunmi.Bazaar.desktop\n"
                             "[Added Associations]\napplication/x-rpm=b.desktop\n")
            for _ in range(2):
                subprocess.run([sys.executable, "-c", kod, str(liste), "org.arristo.Kurucu.desktop"], check=True)
            metin = liste.read_text()
        self.assertEqual(metin.count("application/vnd.flatpak.ref="), 1)
        self.assertIn("application/vnd.flatpak.ref=org.arristo.Kurucu.desktop", metin)
        self.assertIn("text/plain=a.desktop", metin)
        self.assertIn("application/x-rpm=b.desktop", metin)


if __name__ == "__main__":
    unittest.main()
