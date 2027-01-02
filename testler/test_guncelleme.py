"""Güncelleme ekibinin testleri. Gerçek sisteme dokunmaz: bootc, flatpak ve pkexec sahtedir."""
import contextlib
import fcntl
import importlib.util
import io
import json
import os
import stat
import sys
import tempfile
import unittest
import xml.dom.minidom
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent / "system_files"
YARDIMCI = KOK / "usr/libexec/arristo-guncelleme-yardimci"
sys.path.insert(0, str(KOK / "usr/share/arristo/python"))
import arristo_guncelleme as g  # noqa: E402

# Ortak sahte bootc: davranışı klasördeki dosyalardan okur.
SAHTE_BOOTC = """\
import json, os, sys, time
d = {d!r}
def oku(ad, yoksa=""):
    try:
        with open(os.path.join(d, ad)) as f: return f.read()
    except OSError: return yoksa
def yaz(ad, metin):
    with open(os.path.join(d, ad), "w") as f: f.write(metin)
with open(os.path.join(d, "cagrilar"), "a") as f: f.write("bootc " + " ".join(sys.argv[1:]) + "\\n")
def girdi(tarih, **ek):
    return dict(image=dict(version="45." + tarih,
                timestamp=f"{{tarih[:4]}}-{{tarih[4:6]}}-{{tarih[6:]}}T03:00:00Z",
                imageDigest="sha256:" + tarih), incompatible=False, downloadOnly=False, **ek)
a = sys.argv[1:]
hata = oku("bootc_hata")
if a[:1] == ["status"]:
    if oku("durum_bozuk"): print("bu json degil"); sys.exit(0)
    s = dict(booted=girdi(oku("kurulu", "20261214")), staged=None, rollback=None,
             rollbackQueued=bool(oku("geri_sirada")))
    if oku("sahne"): s["staged"] = girdi("20261227")
    if oku("indirilmis"): s["staged"] = dict(girdi("20261227"), downloadOnly=True)
    if oku("degistirilmis"): s["booted"]["incompatible"] = True
    if oku("onceki"): s["rollback"] = girdi(oku("onceki"))
    print(json.dumps(dict(apiVersion="org.containers.bootc/v1", kind="BootcHost", status=s)))
elif a == ["upgrade", "--check"]:
    if hata: print(hata, file=sys.stderr); sys.exit(1)
    if oku("anlasilmaz"): print("???"); sys.exit(0)
    print("Update available for: docker://ghcr.io/ornek/arristo:latest\\n  Version: 45.20261227\\n"
          "  Digest: sha256:" + oku("yeni_ozet", "20261227")
          if oku("yeni") else "No changes in: docker://ghcr.io/ornek/arristo:latest")
elif a == ["upgrade", "--download-only"]:
    if hata: print(hata, file=sys.stderr); sys.exit(1)
    time.sleep(float(oku("yavas", "0")))
    yaz("indirilmis", "1")
elif a[:2] == ["upgrade", "--quiet"]:
    fd = int(a[a.index("--progress-fd") + 1])
    with os.fdopen(fd, "w") as f:
        for i in range(1, 6):
            f.write(json.dumps(dict(type="ProgressBytes", task="pulling",
                                    bytes=i * 10, bytesTotal=100)) + "\\n")
            f.flush(); time.sleep(float(oku("yavas", "0")))
        if hata: print(hata, file=sys.stderr); sys.exit(1)
        f.write(json.dumps(dict(type="ProgressSteps", task="staging", steps=3, stepsTotal=3)) + "\\n")
    if oku("yeni"): yaz("sahne", "1"); print("Queued for next boot: ghcr.io/ornek/arristo:latest")
    else: print("No update available.")
elif a == ["rollback"]:
    if hata: print(hata, file=sys.stderr); sys.exit(1)
    if not oku("geri_etkisiz"): yaz("geri_sirada", "1")
    print("Next boot: rollback deployment")
else:
    sys.exit(2)
"""

SAHTE_FLATPAK = """\
import os, sys, time
d = {d!r}
def oku(ad, yoksa=""):
    try:
        with open(os.path.join(d, ad)) as f: return f.read()
    except OSError: return yoksa
a = sys.argv[1:]
with open(os.path.join(d, "cagrilar"), "a") as f: f.write("flatpak " + " ".join(a) + "\\n")
if a[0] == "remote-ls":
    if oku("flatpak_liste_hata"): print("error: Unable to load summary", file=sys.stderr); sys.exit(1)
    if "--system" in a:
        uyg = oku("flatpak_uyg").split()
        print("\\n".join(uyg if "--app" in a else uyg + oku("flatpak_parca").split()))
elif a[0] == "update":
    time.sleep(float(oku("yavas", "0")) * 4)
    if oku("flatpak_hata"): print("error: While pulling"); sys.exit(1)
    print("Updating app/org.mozilla.firefox/x86_64/stable")
"""

# pkexec gibi davranır; yardımcıyı sahte yollarla, yetkisiz çalıştırır.
SAHTE_PKEXEC = """\
import os, sys
from importlib.machinery import SourceFileLoader
import importlib.util
sys.dont_write_bytecode = True
d = {d!r}
if os.path.exists(os.path.join(d, "sifre_iptal")) and sys.argv[2] in ("guncelle", "geri-don"):
    print("Error executing command as another user: Request dismissed", file=sys.stderr); sys.exit(126)
if os.path.exists(os.path.join(d, "yetki_yok")):
    sys.exit(127)
l = SourceFileLoader("yardimci", sys.argv[1])
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("yardimci", l)); l.exec_module(m)
m.BOOTC, m.FLATPAK, m.INHIBIT = d + "/bootc", d + "/flatpak", d + "/yok"
m.KILIT, m.KILIT_DENEME, m.DISK_YOLU, m.EN_AZ_BOS = d + "/kilit", 1, d, 0
m.GERI_KAYDI, m.UUPD_ORTAMI = d + "/durum/geri.json", d + "/calisma/uupd.env"
m.AYAR_DOSYASI, m.HABER, m.SON_BAKIM = d + "/durum/ayar.json", d + "/calisma/haber.json", d + "/durum/bakim"
m.KISI_KLASORU, m.SYSTEMCTL = d + "/kisi", d + "/systemctl"
m.ORTAM = dict(m.ORTAM, PATH=d)
kod = m.main(sys.argv[1:])
if os.path.exists(os.path.join(d, "kod_boz")): kod = 9
sys.exit(kod)
"""


def sahte_kur(d):
    """Sahte programları d klasörüne yazar."""
    for ad, metin in (("bootc", SAHTE_BOOTC), ("flatpak", SAHTE_FLATPAK), ("pkexec", SAHTE_PKEXEC)):
        yol = Path(d) / ad
        yol.write_text(f"#!{sys.executable}\n" + metin.format(d=str(d)), encoding="utf-8")
        yol.chmod(0o755)
    yol = Path(d) / "systemctl"
    yol.write_text(f'#!/bin/sh\necho "systemctl $*" >> "{d}/cagrilar"\n'
                   f'[ ! -e "{d}/yeniden_hata" ]\n', encoding="utf-8")
    yol.chmod(0o755)


def yardimci_yukle():
    yukleyici = SourceFileLoader("arristo_yardimci", str(YARDIMCI))
    modul = importlib.util.module_from_spec(
        importlib.util.spec_from_loader("arristo_yardimci", yukleyici))
    yukleyici.exec_module(modul)
    return modul


class SahteliTest(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.d = Path(gecici.name)
        sahte_kur(self.d)
        for ad, deger in (("PKEXEC", str(self.d / "pkexec")), ("FLATPAK", str(self.d / "flatpak")),
                          ("SYSTEMCTL", str(self.d / "systemctl")), ("YARDIMCI", str(YARDIMCI))):
            eski = getattr(g, ad)
            setattr(g, ad, deger)
            self.addCleanup(setattr, g, ad, eski)
        self.olaylar = []

    def olay(self, tur, veri):
        self.olaylar.append((tur, veri))

    def ayar(self, **dosyalar):
        for ad, deger in dosyalar.items():
            (self.d / ad).write_text(deger, encoding="utf-8")

    def cagrilar(self):
        yol = self.d / "cagrilar"
        return yol.read_text(encoding="utf-8").splitlines() if yol.exists() else []


class DenetleTesti(SahteliTest):
    def ekran(self):
        return g.sonuc_ekrani(g.denetle(self.olay))

    def test_guncel(self):
        e = self.ekran()
        self.assertEqual((e.ad, e.baslik, e.eylem), ("guncel", "Arristo güncel", "denetle"))

    def test_sistem_ve_program(self):
        self.ayar(yeni="1", flatpak_uyg="org.a/x86_64/stable org.b/x86_64/stable",
                  flatpak_parca="org.gl/x86_64/1")
        e = self.ekran()
        self.assertEqual(e.eylem, "guncelle")
        self.assertIn("Sistem ve 2 program", e.aciklama)

    def test_yalnizca_parca(self):
        self.ayar(flatpak_parca="org.gl/x86_64/1")
        self.assertEqual(self.ekran().eylem, "guncelle")

    def test_onceden_hazirlanmis(self):
        self.ayar(sahne="1")
        self.assertEqual(self.ekran().eylem, "yeniden-baslat")

    def test_hazirlanmistan_daha_yenisi_var(self):
        self.ayar(sahne="1", yeni="1")
        self.assertEqual(self.ekran().eylem, "guncelle")

    def test_indirilmis_ama_uygulanmayacak(self):
        self.ayar(indirilmis="1")
        self.assertEqual(self.ekran().eylem, "guncelle")

    def test_eski_surumde_guncel_denmez(self):
        self.ayar(kurulu="20261214", onceki="20261220")
        e = self.ekran()
        self.assertEqual(e.ad, "var")
        self.assertIn("daha eski", e.aciklama)

    def test_surum_numarasi(self):
        self.assertEqual(g.surum_yaz({"surum": "0.58", "tarih": "2026-12-20T19:22:16Z"}), "0.58 (20 Aralık 2026)")
        self.assertEqual(g.surum_yaz({"surum": "latest.20261220-abc1234", "tarih": "2026-12-20T19:22:16Z"}), "20 Aralık 2026")
        e = g.sonuc_ekrani({"tamam": True, "guncelleme_var": True, "gelen_surum": "0.59", "kurulu": {"surum": "0.58"}})
        self.assertIn("Yeni sürüm: 0.59, sendeki: 0.58", e.aciklama)
        e = g.sonuc_ekrani({"tamam": True, "guncelleme_var": True, "gelen_surum": "0.59", "kurulu": {"surum": "latest.2"}})
        self.assertTrue(e.aciklama.endswith("Yeni sürüm: 0.59"))
        self.assertIn("Sürüm 0.59 hazır", g.yeniden_ekrani({"yeni": {"surum": "0.59"}}).aciklama)

    def test_geri_donus_sirada(self):
        self.ayar(geri_sirada="1", onceki="20261201")
        self.assertIn("önceki sürüme", self.ekran().baslik)

    def test_cevrimdisi(self):
        self.ayar(bootc_hata="error: pinging container registry: dial tcp: lookup ghcr.io: no such host")
        self.assertEqual(self.ekran().baslik, "İnternete ulaşılamadı")

    def test_anlasilmayan_cikti_guncel_sayilmaz(self):
        self.ayar(anlasilmaz="1")
        self.assertEqual(self.ekran().ad, "hata")

    def test_bozuk_durum(self):
        self.ayar(durum_bozuk="1")
        self.assertEqual(self.ekran().ad, "hata")

    def test_program_listesi_alinamazsa_soylenir(self):
        self.ayar(flatpak_liste_hata="1")
        self.assertIn("denetlenemedi", self.ekran().aciklama)

    def test_degistirilmis_sistem(self):
        self.ayar(degistirilmis="1")
        self.assertEqual(self.ekran().ad, "hata")

    def test_arka_planda_guncelleniyor(self):
        with open(self.d / "kilit", "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.assertEqual(self.ekran().ad, "mesgul")
            self.assertTrue(g.mesgul_mu(self.olay))
        self.assertFalse(g.mesgul_mu(self.olay))


class GuncelleTesti(SahteliTest):
    def test_basarili(self):
        self.ayar(yeni="1")
        e = g.sonuc_ekrani(g.guncelle(self.olay))
        self.assertEqual(e.baslik, "Yeniden başlatınca tamamlanacak")
        oranlar = [v["oran"] for t, v in self.olaylar if t == "ilerleme"]
        self.assertEqual(oranlar, sorted(oranlar))
        self.assertAlmostEqual(oranlar[-1], 1.0)
        self.assertEqual([v["asama"] for t, v in self.olaylar if t == "asama"],
                         ["sistem", "programlar", "programlar"])
        self.assertIn("flatpak update --system -y --noninteractive", self.cagrilar())
        self.assertFalse(any("reboot" in c for c in self.cagrilar()))

    def test_yalnizca_programlar(self):
        self.assertEqual(g.sonuc_ekrani(g.guncelle(self.olay)).ad, "guncel")

    def test_sistem_hatasi(self):
        self.ayar(yeni="1", bootc_hata="error: write /ostree: no space left on device")
        self.assertEqual(g.sonuc_ekrani(g.guncelle(self.olay)).baslik, "Diskte yeterli yer yok")
        self.assertFalse(any(c.startswith("flatpak") for c in self.cagrilar()))

    def test_program_hatasi_gizlenmez(self):
        self.ayar(flatpak_hata="1")
        self.assertEqual(g.sonuc_ekrani(g.guncelle(self.olay)).ad, "hata")
        self.ayar(yeni="1")
        e = g.sonuc_ekrani(g.guncelle(self.olay))
        self.assertEqual(e.ad, "yeniden")
        self.assertIn("Bazı programlar güncellenemedi", e.aciklama)

    def test_sifre_iptal(self):
        self.ayar(sifre_iptal="1")
        self.assertEqual(g.guncelle(self.olay), {"tamam": False, "hata": "iptal"})
        self.assertEqual(self.cagrilar(), [])

    def test_yetki_yok(self):
        self.ayar(yetki_yok="1")
        self.assertEqual(g.sonuc_ekrani(g.guncelle(self.olay)).baslik, "İzin alınamadı")

    def test_cikis_kodu_bozuksa_basari_denmez(self):
        self.ayar(yeni="1", kod_boz="1")
        self.assertFalse(g.guncelle(self.olay)["tamam"])


class GeriDonTesti(SahteliTest):
    def test_basarili_ve_tekrar_edilmez(self):
        self.ayar(onceki="20261201")
        for _ in range(2):
            self.assertEqual(g.sonuc_ekrani(g.geri_don(self.olay)).eylem, "yeniden-baslat")
        self.assertEqual(self.cagrilar().count("bootc rollback"), 1)

    def test_onceki_yok(self):
        self.assertEqual(g.geri_don(self.olay)["hata"], "onceki_yok")

    def test_etkisiz_kaldiysa_basari_denmez(self):
        self.ayar(onceki="20261201", geri_etkisiz="1")
        self.assertFalse(g.geri_don(self.olay)["tamam"])

    def test_yeniden_baslatma(self):
        self.assertTrue(g.yeniden_baslat(self.olay))
        self.assertEqual(self.cagrilar(), ["systemctl reboot"])
        self.ayar(yeniden_hata="1")
        self.assertFalse(g.yeniden_baslat(self.olay))


class GeceGuncellemesiTesti(SahteliTest):
    """Geri dönülen sürüm uupd ile yeniden kurulmamalı."""

    def gece(self):
        s = g.yardimci_calistir("otomatik", self.olay)
        self.assertTrue(s["tamam"], self.olaylar)
        self.assertEqual("--disable-module-system" in (self.d / "calisma/uupd.env").read_text(),
                         s["sistem_atlandi"])
        return s["sistem_atlandi"]

    def geri_don_ve_yeniden_baslat(self):
        self.ayar(kurulu="20261220", onceki="20261214")
        self.assertTrue(g.geri_don(self.olay)["tamam"])
        self.assertTrue(self.gece())  # daha yeniden başlatılmadı, sıradaki dönüş bozulmasın
        (self.d / "geri_sirada").unlink()
        self.ayar(kurulu="20261214", onceki="20261220")

    def test_normalde_karismaz(self):
        self.assertFalse(self.gece())

    def test_kotu_surum_atlanir_yenisi_cikinca_surer(self):
        self.geri_don_ve_yeniden_baslat()
        self.assertTrue(self.gece())
        e = g.sonuc_ekrani(g.denetle(self.olay))
        self.assertEqual((e.baslik, e.eylem), ("Önceki sürümü kullanıyorsun", "guncelle"))
        self.ayar(yeni="1", yeni_ozet="20261220")  # diskten silinmiş aynı sürüm
        self.assertTrue(self.gece())
        self.assertEqual(g.sonuc_ekrani(g.denetle(self.olay)).baslik, "Önceki sürümü kullanıyorsun")
        self.ayar(yeni_ozet="20261227")
        self.assertEqual(g.sonuc_ekrani(g.denetle(self.olay)).baslik, "Güncelleme var")
        self.assertFalse(self.gece())
        self.assertFalse((self.d / "durum/geri.json").exists())

    def test_cevrimdisiyken_bekletme_surer(self):
        self.geri_don_ve_yeniden_baslat()
        self.ayar(bootc_hata="dial tcp: no such host")
        self.assertTrue(self.gece())
        (self.d / "bootc_hata").unlink()
        self.ayar(durum_bozuk="1")
        self.assertTrue(self.gece())

    def test_kullanici_guncelleyince_biter(self):
        self.geri_don_ve_yeniden_baslat()
        self.ayar(bootc_hata="no such host")
        g.guncelle(self.olay)
        self.assertTrue((self.d / "durum/geri.json").exists())
        (self.d / "bootc_hata").unlink()
        self.assertTrue(g.guncelle(self.olay)["tamam"])
        self.assertFalse(self.gece())

    def test_ileri_donus_eski_surumu_kotu_saymaz(self):
        self.geri_don_ve_yeniden_baslat()
        self.assertTrue(g.geri_don(self.olay)["tamam"])
        self.assertFalse((self.d / "durum/geri.json").exists())

    def test_basarisiz_geri_donus_kayit_birakmaz(self):
        self.ayar(onceki="20261201", geri_etkisiz="1")
        g.geri_don(self.olay)
        self.assertFalse((self.d / "durum/geri.json").exists())

    def test_bozuk_kayit(self):
        (self.d / "durum").mkdir()
        for icerik in ("", "[]", '{"ozet": 3}'):
            (self.d / "durum/geri.json").write_text(icerik)
            self.assertFalse(self.gece())


class KendiligindenTesti(SahteliTest):
    """Otomatik indir ve otomatik kur ayarları, modlar."""

    def bak(self):
        s = g.yardimci_calistir("bak", self.olay)
        haber = self.d / "calisma/haber.json"
        return s, json.loads(haber.read_text()) if haber.exists() else None

    def komut(self, ad):
        self.assertTrue(g.yardimci_calistir(ad, self.olay)["tamam"], self.olaylar)

    def test_ikisi_acik(self):
        self.ayar(yeni="1")
        s, _h = self.bak()
        self.assertTrue(s["tamam"], self.olaylar)
        self.assertIn("systemctl start uupd.service", self.cagrilar())
        self.assertNotIn("bootc upgrade --download-only", self.cagrilar())

    def test_indir_kapali(self):
        self.komut("indir-kapat")
        self.ayar(yeni="1")
        _s, h = self.bak()
        self.assertEqual(h, {"durum": "var", "surum": "45.20261227"})
        self.assertFalse([c for c in self.cagrilar() if "start" in c or "download" in c])

    def test_kur_kapali(self):
        self.komut("kur-kapat")
        self.ayar(yeni="1")
        _s, h = self.bak()
        self.assertEqual(h["durum"], "indi")
        self.assertIn("bootc upgrade --download-only", self.cagrilar())
        g.yardimci_calistir("otomatik", self.olay)
        self.assertIn("--disable-module-system", (self.d / "calisma/uupd.env").read_text())
        once = self.cagrilar().count("bootc upgrade --download-only")
        self.bak()   # inmişse yeniden inmez
        self.assertEqual(self.cagrilar().count("bootc upgrade --download-only"), once)

    def test_modlarda_inmez(self):
        (self.d / "kisi/1000").mkdir(parents=True)
        self.ayar(yeni="1")
        for mod in ("eco", "sneak", "oyun"):
            (self.d / "kisi/1000/arristo-mod").write_text(mod + "\n")
            s, h = self.bak()
            self.assertEqual((s["atlandi"], h), (mod, None))
        self.assertEqual(self.cagrilar(), [])
        (self.d / "kisi/1000/arristo-mod").write_text("standart\n")
        self.assertNotIn("atlandi", self.bak()[0])
        (self.d / "kisi/1000/arristo-oyunda").touch()
        self.assertEqual(self.bak()[0]["atlandi"], "oyun")

    def test_inerken_moda_gecince_durur(self):
        import threading
        self.komut("kur-kapat")
        (self.d / "kisi/1000").mkdir(parents=True)
        self.ayar(yeni="1", yavas="30")
        threading.Timer(1, lambda: (self.d / "kisi/1000/arristo-mod").write_text("sneak\n")).start()
        s, _h = self.bak()
        self.assertEqual((s["tamam"], s["hata"]), (False, "durduruldu"))
        self.assertFalse((self.d / "indirilmis").exists())

    def test_bozuk_ayar(self):
        (self.d / "durum").mkdir()
        for metin in ("", "[]", '{"indir": "evet"}'):
            (self.d / "durum/ayar.json").write_text(metin)
            self.assertTrue(self.bak()[0]["tamam"])


class YardimciTesti(unittest.TestCase):
    def setUp(self):
        self.y = yardimci_yukle()

    def test_yalnizca_sabit_komutlar(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for argv in ([], ["x"], ["x", "--help"], ["x", "guncelle", "fazla"], ["x", "guncelle;id"]):
                self.assertEqual(self.y.main(argv), 2)

    def test_hata_kodlari(self):
        for metin, kod in (("No space left on device", "disk"),
                           ("lookup ghcr.io: Temporary failure in name resolution", "baglanti"),
                           ("manifest unknown", "sunucu"), ("bilinmeyen", "genel")):
            self.assertEqual(self.y.hata_kodu(metin), kod)

    def test_ilerleme_orani(self):
        o = self.y.ilerleme_orani
        self.assertAlmostEqual(o({"type": "ProgressBytes", "task": "pulling",
                                  "bytes": 50, "bytesTotal": 100}), 0.4)
        self.assertAlmostEqual(o({"type": "ProgressSteps", "task": "staging",
                                  "steps": 9, "stepsTotal": 3}), 1.0)
        for bozuk in ({}, [], {"type": "Start"}, {"type": "ProgressBytes", "task": "pulling",
                                                 "bytes": 1, "bytesTotal": 0}):
            self.assertIsNone(o(bozuk))

    def test_kapanan_pencere_guncellemeyi_bozmaz(self):
        okuma, yazma = os.pipe()
        os.close(okuma)
        with os.fdopen(yazma, "w") as f, contextlib.redirect_stdout(f):
            self.y.yaz("kayit", metin="x")
            os.dup2(os.open(os.devnull, os.O_WRONLY), f.fileno())


class DosyaTesti(unittest.TestCase):
    def test_her_hata_kodunun_ekrani_var(self):
        y = yardimci_yukle()
        kodlar = {k for k, _ in y.HATA_IZLERI} | {"genel", "onceki_yok", "yetki", "programlar"}
        self.assertLessEqual(kodlar, set(g.HATALAR))

    def test_polkit_yalnizca_yardimciya_ait(self):
        yol = KOK / "usr/share/polkit-1/actions/org.arristo.guncelleme.policy"
        eylemler = {}
        for e in xml.dom.minidom.parse(str(yol)).getElementsByTagName("action"):
            notlar = {n.getAttribute("key").rsplit(".", 1)[1]: n.firstChild.data
                      for n in e.getElementsByTagName("annotate")}
            self.assertEqual(notlar["path"], "/usr/libexec/arristo-guncelleme-yardimci")
            eylemler[notlar["argv1"]] = e.getElementsByTagName("allow_active")[0].firstChild.data
        self.assertEqual(eylemler, {"durum": "yes", "denetle": "yes",
                                    "guncelle": "auth_admin_keep", "geri-don": "auth_admin_keep",
                                    "indir-ac": "yes", "indir-kapat": "yes", "kur-ac": "yes", "kur-kapat": "yes"})
        self.assertEqual(set(eylemler), set(yardimci_yukle().KOMUTLAR))

    def test_dosyalar(self):
        for yol in (YARDIMCI, KOK / "usr/bin/arristo-guncelleme"):
            self.assertTrue(yol.stat().st_mode & stat.S_IXUSR)
        self.assertTrue(YARDIMCI.read_text(encoding="utf-8").startswith("#!/usr/bin/python3 -I\n"))
        for simge in (g.SIMGE, g.SIMGE_TAMAM, g.SIMGE_HATA):
            xml.dom.minidom.parse(str(KOK / f"usr/share/icons/hicolor/scalable/apps/{simge}.svg"))

    def test_tarih(self):
        self.assertEqual(g.tarih_yaz("2026-12-20T19:22:16.42Z"), "20 Aralık 2026")
        self.assertEqual(g.tarih_yaz(None), "")


if __name__ == "__main__":
    unittest.main()
