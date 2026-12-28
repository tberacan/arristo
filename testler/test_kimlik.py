"""Kimlik ekibinin testleri: açılış teması, açılış menüsü, adlar ve kurulum USB'si."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
SISTEM = KOK / "system_files"
sys.path.insert(0, str(KOK / "tools"))
import iso_marka  # noqa: E402

BAZZITE = Path(os.environ.get("BAZZITE_KAYNAK", "/tmp/src/bazzite"))
TEMA = SISTEM / "usr/share/plymouth/themes/arristo"
GRUB = SISTEM / "usr/share/arristo/grub"
MENU = SISTEM / "usr/libexec/arristo-onyukleyici"
BASKA_AD = re.compile(r"bazzite|fedora|universal blue|\bkde\b", re.I)


def calistir(*komut, **ortam):
    return subprocess.run([str(k) for k in komut], capture_output=True, text=True, env={**os.environ, **ortam})


class Klasor(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.k = Path(gecici.name)

    def yaz(self, ad, metin=""):
        yol = self.k / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(metin if isinstance(metin, bytes) else metin.encode())
        return yol

    def oku(self, ad):
        return (self.k / ad).read_text(encoding="utf-8")


class AcilisEkrani(unittest.TestCase):
    def setUp(self):
        self.metin = (TEMA / "arristo.plymouth").read_text(encoding="utf-8")

    def test_uretici_logosu_hicbir_yerde_gorunmez(self):
        self.assertNotIn("UseFirmwareBackground=true", self.metin)
        self.assertEqual(self.metin.count("UseFirmwareBackground=false"), 7)

    def test_resimler_yerinde_ve_kareler_sirali(self):
        for ad in ("watermark", "entry", "bullet", "lock", "capslock", "keyboard"):
            self.assertTrue((TEMA / f"{ad}.png").read_bytes().startswith(b"\x89PNG"), ad)
        kareler = sorted(p.name for p in TEMA.glob("throbber-*.png"))
        self.assertEqual(kareler, [f"throbber-{i:04d}.png" for i in range(1, 49)])

    def test_baska_ad_ve_ingilizce_yuzde_yazisi_yok(self):
        self.assertNotRegex(self.metin, BASKA_AD)
        self.assertNotIn("ShowPercentComplete=true", self.metin)
        self.assertEqual(self.metin.count("\nTitle="), 4)


class AcilisMenusu(Klasor):
    def setUp(self):
        super().setUp()
        (self.k / "grub2").mkdir()
        self.yaz("tr.mo", "ceviri")

    def menu(self, *a):
        s = calistir("bash", MENU, *a, ARRISTO_BOOT=str(self.k), ARRISTO_GRUB=str(GRUB),
                     ARRISTO_CEVIRI=str(self.k / "tr.mo"))
        self.assertEqual(s.returncode, 0, s.stderr)
        return s

    def kayit(self, no, baslik):
        govde = f"version {no}\noptions root=UUID=x ostree=/ostree/boot.1/{no}\nlinux /v\ninitrd /i\n"
        self.yaz(f"loader/entries/ostree-{no}.conf", f"title {baslik}\n{govde}")
        return govde

    def test_adlar_turkce_olur_gerisi_aynen_kalir(self):
        govde = {n: self.kayit(n, b) for n, b in
                 ((1, "Arristo (ostree:2)"), (2, "Arristo 45 (ostree:1)"), (3, "Arristo (ostree:0)"))}
        for _ in range(2):
            self.menu("basliklar")
            for no, baslik in ((3, "Arristo"), (2, "Arristo (önceki sürüm)"), (1, "Arristo (önceki sürüm 2)")):
                self.assertEqual(self.oku(f"loader/entries/ostree-{no}.conf"), f"title {baslik}\n{govde[no]}")
        self.assertFalse((self.k / "grub2/custom.cfg").exists())
        self.assertEqual(len(os.listdir(self.k / "loader/entries")), 3)

    def test_baska_sistemin_adi_degismez(self):
        govde = self.kayit(1, "Bazzite 45 (ostree:1)")
        self.menu()
        self.assertEqual(self.oku("loader/entries/ostree-1.conf"), "title Bazzite 45 (ostree:1)\n" + govde)

    def test_gorunum_kurulur_ve_ikinci_kez_yazilmaz(self):
        self.menu()
        self.assertEqual(self.oku("grub2/custom.cfg"), (GRUB / "custom.cfg").read_text(encoding="utf-8"))
        self.assertEqual(self.oku("grub2/arristo/dil/tr.mo"), "ceviri")
        once = {p: p.stat().st_ino for p in self.k.rglob("*") if p.is_file()}
        self.menu()
        self.assertEqual(once, {p: p.stat().st_ino for p in self.k.rglob("*") if p.is_file()})

    def test_kullanicinin_kendi_ayarina_dokunulmaz(self):
        self.yaz("grub2/custom.cfg", "set timeout=30\n")
        self.menu()
        self.assertEqual(self.oku("grub2/custom.cfg"), "set timeout=30\n")

    def test_boot_yoksa_da_hata_vermez(self):
        shutil.rmtree(self.k / "grub2")
        self.menu()

    def test_tema_dosyalari_tam(self):
        tema = (GRUB / "theme.txt").read_text(encoding="utf-8")
        self.assertTrue((GRUB / re.search(r'file = "(.+)"', tema)[1]).is_file())
        # Yıldızsız kutu adı GRUB'u 10 saniye bekletiyor (denemede görüldü)
        self.assertNotIn("terminal-box", tema)
        self.assertIn("secili_*.png", tema)
        for boy in set(re.findall(r"Arristo Regular (\d+)", tema)):
            self.assertIn(f"Arristo Regular {boy}".encode(), (GRUB / f"yazi{boy}.pf2").read_bytes())
            self.assertIn(f"yazi{boy}.pf2", (GRUB / "custom.cfg").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("grub-script-check"), "grub-script-check yok")
    def test_ayar_sozdizimi(self):
        self.assertEqual(calistir("grub-script-check", GRUB / "custom.cfg").returncode, 0)


class Adlar(Klasor):
    def kimlik(self):
        s = calistir(sys.executable, KOK / "build_files/kimlik/kimlik.py", self.k)
        self.assertEqual(s.returncode, 0, s.stderr)
        return s.stdout

    def test_bos_sistemde_durmaz(self):
        self.assertIn("UYARI", self.kimlik())

    def test_sistem_adlari(self):
        self.yaz("usr/lib/os-release", 'ID=bazzite\nHOME_URL="https://bazzite.gg"\nVARIANT_ID=bazzite\n')
        self.yaz("usr/lib/fedora-release", "Fedora release 45 (Forty Five)\n")
        (self.k / "etc").mkdir()
        (self.k / "etc/system-release").symlink_to("../usr/lib/fedora-release")
        self.yaz("etc/xdg/kdeglobals", "[KDE]\nLookAndFeelPackage=com.valve.vapor.desktop\n\n[General]\nfont=x\n")
        self.yaz("usr/share/wayland-sessions/plasma.desktop",
                 "[Desktop Entry]\nName=Plasma (Wayland)\nName[tr]=Plasma\nExec=x\nDesktopNames=KDE\n")
        csv = self.yaz("usr/lib/efi/shim/1/EFI/fedora/BOOTX64.CSV",
                       "shimx64.efi,Fedora,,This is the boot entry for Fedora".encode("utf-16-le"))
        self.yaz("usr/lib/bootupd/grub2-static/configs.d/30.cfg", "menuentry 'UEFI Firmware Settings' { fwsetup }\n")
        self.yaz("usr/lib/bootupd/grub2-static/configs.d/41.cfg", "source $prefix/custom.cfg\n")
        self.yaz("usr/lib/systemd/system/uupd.timer", "[Unit]\nDescription=For Universal Blue\n")
        self.yaz("usr/share/wallpapers/bazzite/convergence/x", "x")
        self.yaz("usr/share/wallpapers/Arristo/metadata.json", "{}")
        self.yaz("usr/share/plasma/look-and-feel/f/metadata.json", '{"KPlugin": {"Id": "f", "Name": "Fedora Dark"}}')
        self.kimlik()
        self.assertEqual(self.oku("etc/system-release"), "Arristo release 45 (Forty Five)\n")
        self.assertEqual(self.oku("usr/lib/fedora-release"), "Fedora release 45 (Forty Five)\n")
        yayin = self.oku("usr/lib/os-release")
        self.assertIn("ID=bazzite\n", yayin)
        self.assertNotIn("bazzite.gg", yayin)
        self.assertEqual(self.oku("etc/xdg/kdeglobals"),
                         "[KDE]\nLookAndFeelPackage=org.arristo.desktop\n\n[General]\nfont=x\n")
        self.assertEqual(self.oku("usr/share/wayland-sessions/plasma.desktop"),
                         "[Desktop Entry]\nName=Arristo\nExec=x\nDesktopNames=KDE\n")
        self.assertEqual(csv.read_bytes().decode("utf-16-le"),
                         "shimx64.efi,Arristo,,This is the boot entry for Arristo")
        self.assertIn("BIOS menüsü (UEFI)", self.oku("usr/lib/bootupd/grub2-static/configs.d/30.cfg"))
        self.assertIn("Arristo", self.oku("usr/lib/systemd/system/uupd.timer.d/50-arristo-ad.conf"))
        self.assertEqual(os.listdir(self.k / "usr/share/wallpapers"), ["Arristo"])
        self.assertIn('"Id": "f"', self.oku("usr/share/plasma/look-and-feel/f/metadata.json"))
        self.assertIn("Klasik Dark", self.oku("usr/share/plasma/look-and-feel/f/metadata.json"))

    @unittest.skipUnless(BAZZITE.is_dir(), "Bazzite kaynağı yok")
    def test_bazzite_dosyalari_hala_taniniyor(self):
        dosyalar = {"overrides": ("usr/bin/dnf",),
                    "desktop/shared": ("usr/libexec/bazzite-bling-fastfetch",
                                       "usr/share/ublue-os/bazzite/fastfetch.jsonc",
                                       "usr/share/polkit-1/actions/org.bazzite.waydroid.policy")}
        for klasor, adlar in dosyalar.items():
            for ad in adlar:
                self.yaz(ad, (BAZZITE / "system_files" / klasor / ad).read_bytes())
        cikti = self.kimlik()
        self.assertNotIn("içinde bulunamadı", cikti)
        self.assertNotIn("bazzite-fetch-image", self.oku("usr/share/ublue-os/bazzite/fastfetch.jsonc"))
        self.assertNotIn("docs.bazzite.gg", self.oku("usr/bin/dnf"))
        self.assertEqual(calistir("bash", "-n", self.k / "usr/bin/dnf").returncode, 0)
        self.assertIn("<vendor>Arristo</vendor>", self.oku("usr/share/polkit-1/actions/org.bazzite.waydroid.policy"))

    def test_modul_temayi_secer(self):
        shutil.copytree(SISTEM / "usr/share/plymouth", self.k / "usr/share/plymouth")
        shutil.copytree(GRUB, self.k / "usr/share/arristo/grub")
        self.yaz("usr/libexec/arristo-onyukleyici")
        self.yaz("usr/lib64/plymouth/two-step.so")
        self.yaz("usr/share/plymouth/themes/spinner/keymap-render.png", "x")
        self.yaz("usr/share/plymouth/plymouthd.defaults", "[Daemon]\nTheme=bgrt\nDeviceTimeout=15\n")
        self.yaz("etc/plymouth/plymouthd.conf", "#[Daemon]\n#Theme=fade-in\nTheme=bgrt\n")
        s = calistir("bash", KOK / "build_files/moduller/75-kimlik.sh", KOK=str(self.k), CTX=str(KOK / "build_files"))
        self.assertEqual(s.returncode, 0, s.stderr)
        self.assertEqual(self.oku("usr/share/plymouth/plymouthd.defaults"),
                         "[Daemon]\nTheme=arristo\nDeviceTimeout=15\n")
        self.assertEqual(self.oku("etc/plymouth/plymouthd.conf"), "#[Daemon]\n#Theme=fade-in\n")
        self.assertTrue((self.k / "usr/share/plymouth/themes/arristo/keymap-render.png").is_file())


class Initramfs(Klasor):
    """Sahte dracut ve lsinitrd ile: sağlam olmayan dosya eskisinin yerine geçmemeli."""
    IYI = ("dracut modules:\nbase\nostree\nplymouth\nsystemd\n" + "=" * 20 +
           "\nusr/lib/ostree/ostree-prepare-root\nusr/lib/systemd/systemd\nusr/lib/modules/7/modules.dep\n"
           "usr/lib64/plymouth/two-step.so\nusr/share/plymouth/plymouthd.defaults\n" +
           "".join(f"usr/share/plymouth/themes/arristo/{a}\n"
                   for a in ("arristo.plymouth", "watermark.png", "throbber-0001.png")))

    def kur(self, yeni, hata=0):
        self.yaz("usr/lib/modules/7/vmlinuz")
        self.asil = self.yaz("usr/lib/modules/7/initramfs.img", self.IYI + "eski\n")
        self.yaz("usr/lib/os-release", 'PRETTY_NAME="Arristo"\nVERSION_ID=45\nBUILD_ID="1"\n')
        self.yaz("yeni", yeni)
        for ad, govde in (("dracut", f'for a; do son="$a"; done; cat "{self.k}/usr/lib/os-release" > "{self.k}/gorulen"; '
                                     f'cp "{self.k}/yeni" "$son"; exit {hata}'), ("lsinitrd", 'cat "$1"')):
            self.yaz(f"bin/{ad}", f"#!/bin/bash\n{govde}\n").chmod(0o755)
        s = calistir("bash", KOK / "build_files/acilis/initramfs.sh", KOK=str(self.k),
                     PATH=f"{self.k}/bin:{os.environ['PATH']}")
        self.assertEqual(s.returncode, 0, s.stderr)
        self.assertEqual(sorted(os.listdir(self.asil.parent)), ["initramfs.img", "vmlinuz"])
        self.assertIn("BUILD_ID", self.oku("usr/lib/os-release"))
        self.assertEqual(self.oku("gorulen"), 'PRETTY_NAME="Arristo"\nVERSION_ID=45\n')
        return s.stdout, "eski" not in self.asil.read_text(encoding="utf-8")

    def test_saglamsa_degisir(self):
        cikti, degisti = self.kur(self.IYI)
        self.assertTrue(degisti, cikti)
        self.assertEqual(self.asil.stat().st_mode & 0o777, 0o600)

    def test_bozuksa_eskisi_kalir(self):
        for yeni, hata in ((self.IYI, 1), ("", 0), (self.IYI.replace("ostree-prepare-root", "x"), 0),
                           (self.IYI.replace("\nostree\n", "\n"), 0), (self.IYI.replace("two-step", "x"), 0),
                           (self.IYI + "x" * 5000, 0)):
            cikti, degisti = self.kur(yeni, hata)
            self.assertFalse(degisti)
            self.assertIn("UYARI: initramfs yenilenmedi", cikti)


class KurulumUsb(Klasor):
    def test_logo_kurulum_ayarina_girer(self):
        yol = self.k / "iso.toml"
        shutil.copy(KOK / "disk_config/iso.toml", yol)
        for _ in range(2):
            iso_marka.ekle(yol)
        ayar = tomllib.loads(yol.read_text(encoding="utf-8"))["customizations"]
        self.assertEqual(ayar["iso"]["volume_id"], "ARRISTO")
        ks = ayar["installer"]["kickstart"]["contents"]
        self.assertEqual(ks.count("%pre\n"), 1)
        self.assertEqual(ks.count("%end\n"), len(re.findall(r"(?m)^%(pre|post)$", ks)))
        self.assertIn("lang tr_TR.UTF-8", ks)
        # Bölümü sahte bir kurulum ortamında gerçekten çalıştır
        betik = re.search(r"(?s)%pre\n(.*?)%end", ks)[1].replace("/usr/share/anaconda", str(self.k / "a"))
        self.yaz("a/pixmaps/fedora/sidebar-logo.png", "eski")
        self.yaz("a/anaconda-gtk.css", ".logo {}\n")
        s = calistir("sh", "-c", betik)
        self.assertEqual((s.returncode, s.stderr), (0, ""))
        self.assertEqual((self.k / "a/pixmaps/fedora/sidebar-logo.png").read_bytes(), iso_marka.LOGO.read_bytes())
        self.assertIn("arristo-logo.png", self.oku("a/anaconda-gtk.css"))

    def test_menu_yazilari_ayni_uzunlukta_cevrilir(self):
        sinif = "--class fedora --class gnu-linux --class gnu --class os "
        for ing, tr in (("Install Arristo 45", "Arristo 45 kur"),
                        ("Test this media & install Arristo 45", "Arristo 45 kur (USB kontrol edilerek)"),
                        ("Install Arristo 45 in basic graphics mode", "Arristo 45 kur (basit ekran modu)"),
                        ("Rescue a Arristo system", "Arristo sistemini kurtar")):
            eski = f"\tmenuentry '{ing}' {sinif}{{\n\t\tlinux /x\n}}\n".encode()
            yeni = iso_marka.cevir(eski)
            self.assertEqual(len(eski), len(yeni))
            self.assertIn(f"menuentry '{tr}'".encode(), yeni)
            self.assertTrue(yeni.endswith(b"{\n\t\tlinux /x\n}\n"))
        self.assertIn(b"'Sorun giderme -->'", iso_marka.cevir(b"submenu 'Troubleshooting -->' {"))
        for ayni in (b"menuentry 'Baska' {", b"menuentry 'Rescue a Arristo system'{", b"Install Arristo 45"):
            self.assertEqual(iso_marka.cevir(ayni), ayni)


@unittest.skipUnless(shutil.which("shellcheck"), "shellcheck yok")
class Kabuk(unittest.TestCase):
    def test_shellcheck(self):
        for ad in ("build_files/build.sh", "build_files/moduller/75-kimlik.sh", "build_files/acilis/initramfs.sh", MENU):
            s = calistir("shellcheck", KOK / ad)
            self.assertEqual(s.returncode, 0, s.stdout)


if __name__ == "__main__":
    unittest.main()
