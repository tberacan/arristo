"""Ses Geçişi'nin çekirdeği. Windows sürümünün Testler.cs dosyasındaki Broadcast'siz senaryolar;
numaralar onun HATALAR.md listesindekilerdir. Saat, mikrofon ve cihazlar taklittir."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_sesgecis as sg  # noqa: E402
from arristo_sesgecis import (CIHAZ_YOK, CIKIS, EKRAN, ENGELLI, GIRIS, KAPATTIM, KULAKLIK,  # noqa: E402
                              SESSIZDEYIM, SESSIZLIK, SINYAL, YOK)


class Taklit(sg.Motor):
    def __init__(self):
        super().__init__(sg.Ayar("H410", "LG TV"))
        self.saat, self.mik, self.dinliyor = 1000.0, SESSIZLIK, False
        self.tv_var, self.red, self.uyur, self.bosta = True, False, False, 0
        self.tv, self.kul, self.kulmik = "tv", "kulaklik", "kulaklik-mik"
        self.cikis, self.giris, self.cikislar, self.girisler = "tv", "webcam", [], []
        self.sorular = self.sorunlar = self.uyarilar = 0
        self.soru_acik, self.mesaj = False, ""

    def calis(self, sn):
        for _ in range(round(sn * 20)):
            self.saat += .05
            self.tur()
        return self

    def uyu(self, saat): self.saat += saat * 3600
    def simdi(self): return self.saat
    def bosta_sure(self): return self.bosta
    def kendi_uyur_mu(self): return self.uyur
    def dinlemeyi_birak(self): self.dinliyor = False
    def uyari_sesi(self, son): self.uyarilar += 1
    def varsayilan_mi(self, yon, k): return (self.cikis if yon == CIKIS else self.giris) == k

    def dinle(self):
        self.dinliyor = True
        return self.mik

    def bul(self, yon, ad):
        if ad == "LG TV":
            return self.tv if yon == CIKIS and self.tv_var else None
        if self.mik == CIHAZ_YOK:
            return None
        return self.kul if yon == CIKIS else self.kulmik

    def varsayilan_yap(self, yon, k):
        if self.red:
            raise RuntimeError("reddedildi")
        if yon == CIKIS:
            self.cikis = k
            self.cikislar.append(k)
        else:
            self.giris = k
            self.girisler.append(k)

    def soru(self, sn):
        self.soru_acik = sn > 0
        self.sorular += sn > 0

    def sorun(self, metin):
        self.sorunlar += 1
        self.mesaj = metin


def kapali(): return Taklit().calis(6)


def acik():
    e = kapali()
    e.mik = SINYAL
    return e.calis(20)


def soruda():
    e = acik()
    e.mik = SESSIZLIK
    return e.calis(6)


class SesGecis(unittest.TestCase):
    def test_temel_akis(self):
        e = Taklit().calis(2.5)
        self.assertEqual((e.hedef, e.sorular), (EKRAN, 0))
        self.assertEqual(e.girisler, [], "ekrana geçince mikrofona dokunulmaz")
        e.mik = SINYAL
        e.calis(.2)
        self.assertEqual((e.cikis, e.giris, e.hazir, e.durum), ("kulaklik", "kulaklik-mik", True, "Kulaklık"))
        e.calis(20)
        self.assertEqual(e.cikislar, ["kulaklik"])
        e.mik = SESSIZLIK
        e.calis(4)
        self.assertFalse(e.soru_acik)
        e.calis(2)
        self.assertTrue(e.soru_acik and e.hedef == KULAKLIK)
        e.yanitla(KAPATTIM)
        e.calis(.2)
        self.assertEqual((e.cikis, e.soru_acik), ("tv", False))
        self.assertEqual(e.giris, "kulaklik-mik")

    def test_tek_sinyal_yetmez(self):
        e = kapali()
        e.mik = SINYAL
        e.calis(.05)
        e.mik = SESSIZLIK
        e.calis(5)
        self.assertEqual(e.hedef, EKRAN)

    def test_yanitlar(self):
        self.assertEqual(soruda().calis(60).cikis, "tv")
        e = soruda()
        e.yanitla(SESSIZDEYIM)
        e.calis(300)
        self.assertEqual((e.cikis, e.soru_acik, e.sorular), ("kulaklik", False, 1))
        e = soruda()
        e.mik = SINYAL
        e.calis(.2)
        self.assertEqual((e.soru_acik, e.hedef), (False, KULAKLIK))

    def test_02_elle_ekran(self):
        e = acik()
        e.sec(EKRAN)
        e.calis(2)
        self.assertEqual(e.cikis, "tv")
        e.mik = SESSIZLIK
        self.assertTrue(e.calis(8).soru_acik)
        e.mik = SINYAL
        self.assertEqual(e.calis(5).cikis, "tv")

    def test_03_mikrofona_ulasilamiyor(self):
        e = acik()
        e.mik = ENGELLI
        e.calis(120)
        self.assertEqual((e.cikis, e.sorular, e.sorunlar), ("kulaklik", 0, 1))
        e.mik = SINYAL
        self.assertEqual(e.calis(1).durum, "Kulaklık")
        e = acik()
        e.mik = CIHAZ_YOK
        e.calis(6)
        self.assertEqual((e.hedef, e.sorular), (EKRAN, 0))

    def test_04_uyari_sesi(self):
        e = soruda()
        self.assertEqual(e.uyarilar, 1)
        e.calis(50)
        self.assertEqual((e.uyarilar, e.soru_acik), (2, True))

    def test_05_kapali_kulaklik_secilirse(self):
        e = kapali()
        e.sec(KULAKLIK)
        self.assertTrue(e.calis(6).soru_acik)
        self.assertEqual(e.calis(62).cikis, "tv")

    def test_06_uyku(self):
        e = soruda().calis(14)
        e.uyu(3)
        e.calis(5)
        self.assertEqual((e.soru_acik, e.hedef), (True, KULAKLIK))
        e = acik()
        e.uyu(3)
        e.mik = SESSIZLIK
        e.calis(1)
        e.mik = SINYAL
        self.assertEqual(e.calis(2).sorular, 0)

    def test_07_cihazlar_gec_gelir(self):
        e = Taklit()
        e.mik = CIHAZ_YOK
        e.calis(8)
        self.assertEqual(e.hedef, YOK)
        e.mik = SINYAL
        e.calis(1)
        self.assertEqual((e.hedef, e.cikislar), (KULAKLIK, ["kulaklik"]))

    def test_08_yarim_saat_sonra_yeniden_sorar(self):
        e = soruda()
        e.yanitla(SESSIZDEYIM)
        self.assertEqual(e.calis(1790).sorular, 1)
        e.calis(20)
        self.assertEqual((e.sorular, e.soru_acik), (2, True))

    def test_09_ekran_yok(self):
        e = soruda()
        e.tv_var = False
        e.yanitla(KAPATTIM)
        e.calis(30)
        self.assertEqual(e.sorunlar, 1)
        self.assertIn("Ekran hoparlörü bulunamadı", e.mesaj)
        e.tv_var = True
        e.calis(4)
        self.assertEqual((e.cikis, e.durum), ("tv", "Ekran hoparlörü"))

    def test_10_gecis_reddedilir(self):
        e = kapali()
        e.red, e.mik = True, SINYAL
        e.calis(15)
        self.assertEqual((e.durum, e.sorunlar, e.hazir), ("Ses cihazı değiştirilemedi", 1, False))
        e.red = False
        e.calis(5)
        self.assertEqual((e.cikis, e.giris, e.durum), ("kulaklik", "kulaklik-mik", "Kulaklık"))

    def test_11_otomatik_gecis(self):
        e = acik()
        e.otomatik = False
        e.sec(EKRAN)
        e.calis(5)
        self.assertFalse(e.dinliyor)
        e.otomatik = True
        self.assertEqual(e.calis(2).cikis, "kulaklik")
        e = kapali()
        e.otomatik = False
        e.sec(KULAKLIK)
        self.assertEqual(e.calis(30).sorular, 0)
        e.otomatik = True
        self.assertEqual(e.calis(70).cikis, "tv")

    def test_12_bosta(self):
        e = kapali()
        e.bosta, e.mik = 1000, SINYAL
        self.assertEqual(e.calis(1).hedef, KULAKLIK)
        e = kapali()
        e.bosta, e.uyur, e.mik = 1000, True, SINYAL
        e.calis(5)
        self.assertEqual((e.hedef, e.dinliyor), (EKRAN, False))

    def test_13_sessizdeyimden_sonra_yeniden_sormaz(self):
        e = soruda()
        e.yanitla(SESSIZDEYIM)
        e.calis(5)
        e.sec(KULAKLIK)
        self.assertEqual(e.calis(30).sorular, 1)

    def test_15_cihaz_kimligi_degisir(self):
        e = acik()
        e.mik, e.cikis = CIHAZ_YOK, "tv"
        e.calis(3)
        e.kul, e.kulmik, e.mik = "kulaklik2", "mik2", SINYAL
        e.calis(10)
        self.assertEqual((e.cikis, e.giris), ("kulaklik2", "mik2"))
        for yeni in ("tv2", "tv"):
            e = kapali().calis(24)
            e.tv_var, e.cikis = False, "kulaklik"
            e.calis(10)
            e.tv_var, e.tv = True, yeni
            e.calis(10)
            self.assertEqual((e.cikis, e.sorunlar), (yeni, 0))

    def test_15_elle_secime_dokunulmaz(self):
        e = acik()
        e.uyu(1)
        e.cikis = "tv"
        self.assertEqual(e.calis(5).cikis, "kulaklik", "uykuda değişen düzeltilir")
        for olay in (False, True):
            e = acik()
            e.cikis = "tv"
            if olay:
                e.disarida_degisti()
            self.assertEqual(e.calis(10).cikis, "tv")
        e.uyu(1)
        self.assertEqual(e.calis(20).cikis, "tv")
        e.yeniden_uygula()
        self.assertEqual(e.calis(5).cikis, "kulaklik")

    def test_19_ayar_degisikligi(self):
        e = acik()
        e.sec(EKRAN)
        e.calis(12)
        e.tv = "tv2"
        e.ekran_degisti()
        e.calis(5)
        self.assertEqual((e.hedef, e.cikis), (EKRAN, "tv2"))
        e = soruda()
        e.yanitla(SESSIZDEYIM)
        e.calis(5)
        e.ekran_degisti()
        e.calis(70)
        self.assertEqual((e.sorular, e.hedef), (1, KULAKLIK))
        e = acik()
        e.sec(EKRAN)
        e.calis(12)
        e.kulaklik_degisti()
        self.assertEqual(e.calis(5).hedef, EKRAN)

    def test_20_33_uyanis(self):
        e = acik()
        e.uyu(1)
        e.mik = CIHAZ_YOK
        e.calis(8)
        e.mik = SINYAL
        self.assertEqual(e.calis(5).hedef, KULAKLIK)
        e = acik()
        e.uyu(1)
        e.mik = CIHAZ_YOK
        self.assertEqual(e.calis(20).hedef, EKRAN)
        e = soruda()
        e.yanitla(KAPATTIM)
        e.calis(2)
        e.uyu(1)
        e.tv_var = False
        self.assertEqual(e.calis(5).sorunlar, 0)

    def test_21_alici(self):
        self.assertEqual(sg.sade_ad("2- Legion H410"), sg.sade_ad("Legion H410 #2"))
        self.assertNotEqual(sg.sade_ad("Legion H4"), sg.sade_ad("Legion H410"))
        e = Taklit()
        e.mik = CIHAZ_YOK
        self.assertIn("alıcı", e.calis(20).durum_yazisi)
        e.mik = SINYAL
        self.assertNotIn("alıcı", e.calis(5).durum_yazisi)

    def test_22_uyari_takili_kalmaz(self):
        e = acik()
        e.mik = ENGELLI
        e.calis(12)
        e.uyu(1)
        e.mik = SINYAL
        self.assertEqual(e.calis(10).durum, "Kulaklık")
        e.mik = ENGELLI
        self.assertEqual(e.calis(15).sorunlar, 2)
        e.otomatik = False
        self.assertEqual(e.calis(5).durum, "Kulaklık")

    def test_sistemden_kisilan_mikrofon_kapali_kulaklik_sanilmaz(self):
        e = acik()
        e.mik = sg.KISIK
        e.calis(600)
        self.assertEqual((e.hedef, e.sorular, e.sorunlar), (KULAKLIK, 0, 0))
        e.mik = SESSIZLIK
        self.assertTrue(e.calis(6).soru_acik)

    def test_gecici_secim_kullanici_secimi_sanilmaz(self):
        e = acik().calis(3.9)  # düzenli denetim olayın hemen ardına denk gelsin
        e.cikis = "tv"
        e.disarida_degisti()
        e.calis(.5)
        e.kul = "kulaklik2"
        e.disarida_degisti()
        self.assertEqual(e.calis(1).cikis, "kulaklik2")

    def test_ekranda_mikrofon_kapali(self):
        e = kapali()
        self.assertTrue(e.dinliyor)
        e.ayar.ekranda_mikrofon_kapali = True
        e.mik = SINYAL
        e.calis(60)
        self.assertEqual((e.hedef, e.dinliyor), (EKRAN, False))
        e.sec(KULAKLIK)
        e.calis(10)
        self.assertEqual((e.cikis, e.dinliyor, e.sorular), ("kulaklik", True, 0))
        e.mik = SESSIZLIK
        e.calis(6)
        e.yanitla(KAPATTIM)
        e.calis(.3)
        self.assertEqual((e.cikis, e.dinliyor), ("tv", False))
        e.mik = CIHAZ_YOK
        self.assertTrue(e.calis(4).alici_yok)
        e.mik = SESSIZLIK
        e.calis(4)
        self.assertEqual((e.alici_yok, e.dinliyor), (False, False))

    def test_kulaklik_acikken_elle_ekran(self):
        """Bera, 2 Ocak: seçenek açıkken ve kulaklık açıkken elle ekrana geçince mikrofon bırakılmalı."""
        e = acik()
        e.ayar.ekranda_mikrofon_kapali = True
        e.sec(EKRAN)
        e.calis(20)
        self.assertEqual((e.cikis, e.dinliyor, e.sorular), ("tv", False, 0))
        e.sec(KULAKLIK)
        e.calis(5)
        self.assertEqual((e.cikis, e.dinliyor), ("kulaklik", True))


if __name__ == "__main__":
    unittest.main()
