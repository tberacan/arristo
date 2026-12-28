"""Türkçe ekibinin testleri: Araçlar penceresinin mantığı, Bazzite yamaları, tarama ve kurulum dili."""
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
sys.path.insert(0, str(SISTEM / "usr/share/arristo/python"))
sys.path.insert(0, str(KOK / "araclar"))
import arristo_araclar as a  # noqa: E402
import turkce_tarama as tarama  # noqa: E402

BAZZITE = Path(os.environ.get("BAZZITE_KAYNAK", "/tmp/src/bazzite")) / "system_files"
YAFTI = BAZZITE / "desktop/shared/usr/share/yafti/yafti.yml"
TR = SISTEM / "usr/share/yafti/locale/tr.yml"

try:
    import yaml  # noqa: F401
except ImportError:
    yaml = None


def her_sey(_kosul):
    return True


@unittest.skipUnless(yaml and YAFTI.is_file(), "PyYAML veya Bazzite kaynağı yok")
class AracListesi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.katalog, cls.tr = a._yaml(YAFTI), a._yaml(TR)
        cls.liste = a.araclar(cls.katalog, cls.tr, her_sey)

    def test_izinli_her_arac_ve_secenek_bulunur(self):
        self.assertEqual({x.kimlik for x in self.liste}, set(a.IZINLI))
        for x in self.liste:
            self.assertEqual({s.kimlik for s in x.secenekler}, set(x.izin.secenekler) or {""}, x.kimlik)

    def test_tehlikeli_ya_da_terminal_isteyen_komut_yok(self):
        for x in self.liste:
            for s in x.secenekler:
                self.assertNotRegex(s.komut, r"rebase|brh |rpm-ostree install|yad|read -r|verify-image|brew")
        self.assertFalse({"rebase-bazzite-stable", "rebase-bazzite-testing", "verify-image", "rollback-bazzite"}
                         & {x.kimlik for x in self.liste})

    def test_bazzite_komutu_degistirirse_arac_gizlenir(self):
        for kotu in ("ujust wol enable; brh rebase stable", "curl x | bash", 'ujust get-media-app "$(id)"', "",
                     "ujust a\nreboot"):
            k = {"screens": [{"actions": [{"id": "restart-pipewire", "script": kotu},
                                          {"id": "wake-on-lan", "options": [{"id": "enable", "script": kotu}]}]}]}
            gorunen = {x.kimlik for x in a.araclar(k, self.tr, her_sey)}
            self.assertFalse({"restart-pipewire", "wake-on-lan"} & gorunen, kotu)

    def test_ceviri_yoksa_ingilizce_gosterilmez(self):
        self.assertEqual(a.araclar(self.katalog, {}, her_sey), [])

    def test_kosullar(self):
        gorunen = {x.kimlik for x in a.araclar(self.katalog, self.tr, lambda k: k != "nvidia")}
        self.assertFalse({"global-dlss", "update-nvidia-runtime"} & gorunen)
        self.assertIn("global-fsr4", gorunen)

    def test_geri_alinamayan_isler_sorar(self):
        for kimlik in ("reset-bazzite", "fix-reset-steam", "fix-proton-hang", "get-logs", "Reboot to UEFI",
                       "cancel-pending-deployment", "regenerate-grub"):
            self.assertTrue(a.IZINLI[kimlik].onay, kimlik)
        self.assertTrue(a.IZINLI["waydroid"].secenekler["reset"])
        self.assertTrue(a.IZINLI["sunshine"].secenekler["uninstall"])

    def test_bolumler(self):
        b = list(a.bolumler(self.liste, self.tr))
        self.assertEqual(sum(len(x[4]) for x in b), len(self.liste))
        self.assertEqual(b[0][1], "Arristo'yu yönet")

    def test_turkce_arama(self):
        self.assertIn("restart-pipewire", [x.kimlik for x in a.ara(self.liste, "SES yeniden")])
        self.assertIn("hide-grub", [x.kimlik for x in a.ara(self.liste, "acilis")])
        self.assertIn("hide-grub", [x.kimlik for x in a.ara(self.liste, "AÇILIŞ")])
        self.assertEqual(a.ara(self.liste, "zzz"), [])


class Calistirma(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def arac(self, kimlik, *secenekler, durum=""):
        s = [a.Secenek(k, k, "true") for k in (secenekler or ("",))]
        return a.Arac(kimlik, "x", "X", "", a.IZINLI[kimlik], s, durum), s[0]

    def test_cikti_temizlenir_ve_satir_satir_gelir(self):
        gelen = []
        kod, cikti = a.calistir(r"printf '\033[1mbir\033[0m\n10%%\r20%%\r\n\n'; exit 3", gelen.append)
        self.assertEqual((kod, gelen), (3, ["bir", "20%"]))

    def test_arkada_kalan_program_bekletmez(self):
        kod, cikti = a.calistir("sleep 20 & echo bitti")
        self.assertEqual((kod, cikti), (0, "bitti"))

    def test_klavye_bekleyen_komut_takilmaz(self):
        self.assertNotEqual(a.calistir("read -r x")[0], 0)

    def test_sudo_sifreyi_pencereden_sorar(self):
        with mock.patch.object(a, "SIFRE_PENCERESI", "/bin/true"):
            _, cikti = a.calistir('echo "$SUDO_ASKPASS|$SUDO_PROMPT|$TERM"; (: </dev/tty) 2>/dev/null || echo terminalsiz')
        self.assertEqual(cikti, "/bin/true|Bu değişiklik için şifreni yaz:|dumb\nterminalsiz")

    def test_degerlendirme(self):
        wol, ac = self.arac("wake-on-lan", "enable", "disable", durum="x")
        self.assertEqual(a.degerlendir(wol, ac, 0, "Wake-on-LAN has been enabled.", "enable"), (True, ""))
        self.assertIn("Kablolu ağ", a.degerlendir(wol, ac, 0, "No active Ethernet interface found.", "disable")[1])
        self.assertFalse(a.degerlendir(wol, ac, 0, "", "disable")[0])
        self.assertFalse(a.degerlendir(wol, ac, 1, "a password is required", "enable")[0])
        self.assertFalse(a.degerlendir(wol, ac, 0, "", a.YARIM)[0])
        self.assertEqual(a.degerlendir(wol, ac, 1, "sudo: a password is required", "disable"),
                         (False, "Yönetici izni verilmedi."))
        ses, s = self.arac("restart-pipewire")
        self.assertEqual(a.degerlendir(ses, s, 0, ""), (True, ""))
        self.assertEqual(a.degerlendir(ses, s, 1, "?"), (False, a.GENEL_HATA))
        self.assertIn("İnternete", a.degerlendir(ses, s, 6, "curl: (6) Could not resolve host")[1])
        grub, s = self.arac("hide-grub", "show")
        self.assertFalse(a.degerlendir(grub, s, 0, "Invalid option selected. No changes were made.")[0])
        self.assertTrue(a.degerlendir(grub, s, 0, "GRUB menu is now set to Always Show.")[0])
        takilan, s = self.arac("fix-proton-hang")
        self.assertTrue(a.degerlendir(takilan, s, 1, "wineserver: no process found")[0])
        kargs, s = self.arac("configure-amd-hdmi21", "enable", "disable", durum="x")
        tamam, soz = a.degerlendir(kargs, s, 0, "", "disable")  # yeniden başlatana kadar eski durum görünür
        self.assertTrue(tamam)
        self.assertIn("yeniden başlat", soz)

    def test_kayit_yukleme(self):
        x, s = self.arac("get-logs")
        cikti = ("System Information: https://paste.centos.org/view/a1\nLogs This Boot: https://paste.centos.org/view/b2")
        # İlk açılışta önceki açılışın kaydı yoktur, betik hata verir ama iki bağlantı hazırdır
        self.assertTrue(a.degerlendir(x, s, 1, cikti)[0])
        self.assertEqual(a.baglantilar(cikti), ["https://paste.centos.org/view/a1", "https://paste.centos.org/view/b2"])
        self.assertFalse(a.degerlendir(x, s, 7, "URL https://centos.org/ is not reachable.")[0])

    def test_steam_simgeleri(self):
        for ad, exec_ in (("oyun", "steam steam://rungameid/570"), ("benim", "firefox"), ("steam", "steam %U")):
            (self.d / f"{ad}.desktop").write_text(f"[Desktop Entry]\nExec={exec_}\n")
        (self.d / "not.txt").write_text("Exec=steam steam://rungameid/1")
        self.assertEqual(a.steam_simgelerini_sil(str(self.d)), 1)
        self.assertEqual({y.name for y in self.d.iterdir()}, {"benim.desktop", "steam.desktop", "not.txt"})


@unittest.skipUnless(BAZZITE.is_dir(), "Bazzite kaynağı yok")
class Yama(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.kok = Path(t.name)
        for d in ("desktop/shared", "desktop/kinoite", "nvidia/shared"):
            shutil.copytree(BAZZITE / d, self.kok, symlinks=True, dirs_exist_ok=True)
        shutil.copytree(SISTEM, self.kok, dirs_exist_ok=True)

    def yama(self):
        s = subprocess.run([sys.executable, str(KOK / "build_files/turkce/yama.py"), str(self.kok)],
                           capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stderr)
        return s.stdout

    def test_yama_ve_tarama(self):
        self.assertGreater(len(list(tarama.bilinen_tara(self.kok))), 8)
        self.assertEqual(self.yama().strip().splitlines()[-1], "Türkçeleştirme bitti, 0 uyarı")
        s = subprocess.run(["bash", str(KOK / "build_files/moduller/40-masaustu.sh")],
                           env={**os.environ, "KOK": str(self.kok)}, capture_output=True, text=True)
        self.assertEqual(s.returncode, 0, s.stderr)
        self.assertEqual(list(tarama.tara(self.kok)), [])
        self.assertEqual(self.yama().strip(), "Türkçeleştirme bitti, 0 uyarı")  # ikinci kez bir şey değiştirmez

    def test_calistirma_izni_kalir(self):
        yol = self.kok / "usr/libexec/ntfs-exfat-monitor-script"
        once = yol.stat().st_mode
        self.yama()
        self.assertEqual(yol.stat().st_mode, once)

    def test_turkce_dal_gercekten_secilir(self):
        self.yama()
        betik = (self.kok / "usr/bin/bazzite-steam-firstrun").read_text(encoding="utf-8")
        parca = betik[betik.index("info_text="):betik.index("# Skip if")] + 'echo "$info_text"'
        s = subprocess.run(["bash", "-c", "lang=tr\n" + parca], capture_output=True, text=True)
        self.assertIn("Steam ilk kez açılıyor", s.stdout)
        s = subprocess.run(["bash", "-c", "lang=xx\n" + parca], capture_output=True, text=True)
        self.assertIn("opening for the first time", s.stdout)

    def test_bazzite_degisirse_uyarir_durmaz(self):
        (self.kok / "usr/bin/bazzite-steam-firstrun").write_text("#!/bin/bash\n")
        (self.kok / "usr/share/ublue-os/bazaar/main.yaml").unlink()
        self.assertEqual(self.yama().count("UYARI:"), 2)

    @unittest.skipUnless(yaml, "PyYAML yok")
    def test_magaza_ayari_gecerli(self):
        self.yama()
        ust = self.kok / "usr/share/ublue-os/bazaar"
        self.assertNotIn("hooks", a._yaml(ust / "main.yaml"))
        self.assertIn("yaml-blocklist-paths", a._yaml(ust / "main.yaml"))
        basliklar = [r["section"]["title"]["tr"] for r in a._yaml(ust / "content.yaml")["rows"] if "section" in r]
        self.assertEqual(len(basliklar), 5)


class Dosyalar(unittest.TestCase):
    def test_kurulum_dili(self):
        with open(KOK / "disk_config/iso.toml", "rb") as f:
            k = tomllib.load(f)["customizations"]["installer"]
        self.assertIn("org.fedoraproject.Anaconda.Modules.Localization", k["modules"]["enable"])
        ks = k["kickstart"]["contents"]
        for satir in ("lang tr_TR.UTF-8", "keyboard --vckeymap=trq --xlayouts=tr", "timezone Europe/Istanbul --utc"):
            self.assertIn(satir, ks.splitlines())
        # Disk ve kullanıcı kullanıcıya sorulmalı: bunlar yazılırsa kurulum sormadan disk silebilir
        self.assertNotRegex(ks, r"(?m)^\s*(clearpart|autopart|zerombr|ignoredisk|user|rootpw|part)\b")

    def test_dosyalar(self):
        for ad in ("arristo-araclar", "arristo-kaldir"):
            self.assertTrue(os.access(SISTEM / "usr/bin" / ad, os.X_OK))
        self.assertTrue((SISTEM / "usr/share/icons/hicolor/scalable/apps/org.arristo.Araclar.svg").is_file())
        if shutil.which("desktop-file-validate"):
            s = subprocess.run(["desktop-file-validate", str(SISTEM / "usr/share/applications/org.arristo.Araclar.desktop")],
                               capture_output=True, text=True)
            self.assertNotIn("error", s.stdout)
        self.assertIn("COPY araclar/turkce_tarama.py /turkce/tarama.py", (KOK / "Containerfile").read_text())

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck yok")
    def test_shellcheck(self):
        for ad in ("10-guncelleme.sh", "40-masaustu.sh", "60-turkce.sh"):
            s = subprocess.run(["shellcheck", str(KOK / "build_files/moduller" / ad)], capture_output=True, text=True)
            self.assertEqual(s.returncode, 0, s.stdout)


if __name__ == "__main__":
    unittest.main()
