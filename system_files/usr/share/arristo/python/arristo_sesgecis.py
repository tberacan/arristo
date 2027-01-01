"""Ses Geçişi'nin çekirdeği: kulaklık açık mı, kapalı mı, ses nereye gitmeli?

Bera'nın Windows için yazdığı SesGeçiş 2.1'in (C#) Broadcast'siz karşılığı. Burada ne ses sistemi
ne pencere var: dış dünyaya yalnızca "Dış dünya" başlığındaki işlevlerle dokunur, testler onları
taklit eder. Sayılar Windows'ta gerçek kulaklıkla ölçülenlerdir.
"""
import re
import time

YOK, KULAKLIK, EKRAN = "yok", "kulaklik", "ekran"
# Mikrofondan duyulan: alıcı yok / var ama dinlenemiyor / henüz veri gelmedi / tam sıfır / ses var
CIHAZ_YOK, ENGELLI, HENUZ_YOK, SESSIZLIK, SINYAL = "cihaz-yok", "engelli", "henuz-yok", "sessizlik", "sinyal"
# Mikrofon sistemden kısılmış (Sneak modu, ses menüsü): sıfır gelir ama kulaklık hakkında bir şey söylemez
KISIK = "kisik"
KAPATTIM, SESSIZDEYIM = "kapattim", "sessizdeyim"
CIKIS, GIRIS = 0, 1

ONAY = 2              # üst üste kaç sinyal kulaklığı açık saydırır
ILK_KARAR = 2         # açılışta bu kadar sessizlik "kapalı" demektir
KORUMA = 8            # yeni cihaz belirince sistem varsayılanı kendi değiştirebilir, seçim bu kadar korunur
BOSTA = 300
UYKU_BOSLUGU = 5      # iki tur arası bundan uzunsa bilgisayar uyumuştur
YENIDEN_SOR = 1800
SON_CAGRI = 10
DENETIM = 3


def sade_ad(ad):
    """Aynı aygıt başka USB girişinde "2- Legion H410" ya da "Legion H410 #2" adını alabilir."""
    ad = re.sub(r"^\d+- ", "", ad.strip())
    return re.sub(r" #\d+$", "", ad).casefold()


class Ayar:
    def __init__(self, kulaklik="", ekran=""):
        self.kulaklik, self.ekran = kulaklik, ekran
        self.sessiz_sure, self.geri_sayim = 5, 60
        self.ekranda_mikrofon_kapali = False


class Motor:
    def __init__(self, ayar):
        self.ayar = ayar
        self.otomatik = True
        self.hedef = YOK
        self.durum = "Kulaklık aranıyor…"
        self.hazir = False
        self.alici_yok = False
        # İstekler (pencereden, tepsiden)
        self._elle, self._yanit = None, None
        self._yeniden = self._yeni_kulaklik = self._yeni_ekran = self._disarida_degisti = False
        # Algılama. acik None: bilinmiyor
        self.acik = None
        self._tik, self._son_sinyal = 0, 0.0
        self._son_tur = self._uyandi = self._kayip = self._engel = self._sessizde = self._soru = None
        self._engel_uyarildi = self._son_cagri = self._ekranda_kal = False
        self._sonraki_kayip_denetimi = 0.0
        # Geçiş
        self._bekleyen = self._hemen = self._uyarildi = False
        self._basladi = self._sonraki_uygulama = self._sonraki_denetim = 0.0
        self._son_dis_degisim = float("-inf")
        self._istenen, self._hata = [None, None], [None, None]
        self._koru, self._tamam, self._birakildi = [0.0, 0.0], [False, False], [False, False]

    # ---------- Dış dünya ----------
    def simdi(self):
        # Uykuda geçen süreyi de sayar, saat ayarı değişse de geri gitmez
        return time.clock_gettime(time.CLOCK_BOOTTIME)

    def bosta_sure(self): return 0.0
    def kendi_uyur_mu(self): return False
    def dinle(self): raise NotImplementedError
    def dinlemeyi_birak(self): raise NotImplementedError
    def bul(self, yon, ad): raise NotImplementedError
    def varsayilan_mi(self, yon, kimlik): raise NotImplementedError
    def varsayilan_yap(self, yon, kimlik): raise NotImplementedError
    def uyari_sesi(self, son): pass
    def degisti(self): pass
    def sorun(self, metin): pass
    def soru(self, saniye): pass  # 0 pencereyi kapatır
    def kayit(self, metin): pass

    # ---------- İstekler ----------
    def sec(self, hedef): self._elle = hedef
    def yanitla(self, yanit): self._yanit = yanit
    def yeniden_uygula(self): self._yeniden = True
    def kulaklik_degisti(self): self._yeni_kulaklik = True
    def ekran_degisti(self): self._yeni_ekran = True
    def disarida_degisti(self): self._disarida_degisti = True

    @property
    def durum_yazisi(self):
        return self.durum + (" (kulaklık alıcısı takılı değil)" if self.alici_yok else "")

    # ---------- Tur: 50 ms'de bir ----------
    def tur(self):
        t = self.simdi()
        if self._son_tur is None:
            self._son_sinyal = t
        elif t - self._son_tur > UYKU_BOSLUGU:
            self._uyanis(t)
        self._son_tur = t

        elle, self._elle = self._elle, None
        if elle:
            self._elle_sec(elle, t)
        if self._yeni_kulaklik:
            self._yeni_kulaklik = False
            self._baska_kulaklik(t)
        if self._yeni_ekran:
            self._yeni_ekran = False
            if self.hedef == EKRAN:
                self._birakildi[CIKIS] = False
                self._bastan_denetle(t)
        self._algila(t)
        if self._yeniden:
            self._yeniden = False
            if self.hedef == KULAKLIK:
                self._birakildi = [False, False]
                self._bastan_denetle(t)
        if self._disarida_degisti:
            self._disarida_degisti = False
            self._son_dis_degisim = t
            self._hemen = self._hemen or self._bekleyen
            self._izle(t, False)
        elif t >= self._sonraki_denetim:
            self._sonraki_denetim = t + DENETIM
            self._izle(t, t - self._son_dis_degisim > 2)
        if self._bekleyen and (self._hemen or t >= self._sonraki_uygulama):
            self._hemen = False
            self._sonraki_uygulama = t + (3 if self._uyarildi else .3)
            self._uygula(t)

    # ---------- Algılama ----------
    def _uyanis(self, t):
        """Uykuda geçen süre sessizlik sayılmaz, geri sayım baştan başlar, cihazlar yeniden denetlenir."""
        self.kayit("Uykudan dönüldü")
        self.dinlemeyi_birak()
        self._tik, self._kayip, self._uyandi = 0, None, t
        self._son_sinyal = t + 5  # cihazların geri gelmesi için pay
        self._engeli_temizle(t)
        if self.hedef != YOK:
            self._bastan_denetle(t)
        if self._soru is not None:
            self._sor(t)

    def _baska_kulaklik(self, t):
        self.dinlemeyi_birak()
        self._soruyu_kapat()
        self._engeli_temizle(t)
        self._tik, self._sessizde, self._kayip, self._son_sinyal = 0, None, None, t
        self._ekranda_kal = self.hedef == EKRAN and self.acik is True  # elle seçilmiş ekran korunsun
        self.acik, self._birakildi = None, [False, False]
        if self.hedef != YOK:
            self._bastan_denetle(t)

    def _engeli_temizle(self, t):
        self._engel = None
        if not self._engel_uyarildi:
            return
        self._engel_uyarildi = False
        if self.hedef == YOK:
            self._durum("Kulaklık aranıyor…")
        else:
            self._yeniden_ac(t)

    def _alici(self, yok):
        if self.alici_yok != yok:
            self.alici_yok = yok
            self.degisti()

    def _algila(self, t):
        if not self.otomatik:
            self.dinlemeyi_birak()
            self._soruyu_kapat()
            self._engeli_temizle(t)
            self._alici(False)
            self.acik = self._sessizde = self._kayip = None
            self._son_sinyal, self._tik = t, 0
            return
        # Açık mikrofon otomatik uykuyu engelleyebilir
        if self.acik is False and self.bosta_sure() > BOSTA and self.kendi_uyur_mu():
            self.dinlemeyi_birak()
            self._son_sinyal, self._tik = t, 0
            return
        if self.ayar.ekranda_mikrofon_kapali and self.hedef == EKRAN:  # kulaklık açıkken elle ekrana geçilse de
            self._sessiz_bekle(t)
            return

        d = self.dinle()
        if d == SINYAL:
            self._tik += 1
            self._son_sinyal = t
        elif d != HENUZ_YOK:
            self._tik = 0
        if d == ENGELLI:
            self._engelli(t)
            return
        if self._engel is not None:
            self._son_sinyal = t
            self._engeli_temizle(t)

        if d == KISIK:
            self._son_sinyal, self._kayip = t, None
            self._soruyu_kapat()
            return
        if d == CIHAZ_YOK:
            # Alıcı takılı değil: soracak bir şey yok. Açılışta ve uyanışta cihazlar geç gelebilir.
            if self._kayip is None:
                self._kayip = t
            erken = self.acik is None or (self._uyandi is not None and self._kayip - self._uyandi < 5)
            if t - self._kayip < (15 if erken else self.ayar.sessiz_sure):
                return
            self._alici(True)
            if self.acik is not False:
                self._kapandi("alıcı bulunamadı")
            return
        if self._kayip is not None:
            self._kayip, self._son_sinyal = None, t
            self._alici(False)
            if self.hedef != YOK:
                self._bastan_denetle(t)

        if self._tik >= ONAY:
            self._sessizde = None
            self._soruyu_kapat()
            if self.acik is not True:
                self.acik = True
                if self.hedef != KULAKLIK and not self._ekranda_kal:
                    self._hedefle(KULAKLIK, "kulaklık açıldı", t)
                self._ekranda_kal = False
            return
        if self._soru is not None:
            self._yaniti_isle(t)
            return
        if self.acik is False:
            return
        if self._sessizde is not None:
            if t - self._sessizde < YENIDEN_SOR:
                return
            self._sessizde = None  # uzun süredir sessiz: bu arada kapanmış olabilir
        sessiz = t - self._son_sinyal
        if self.hedef == YOK and self.acik is None and d == SESSIZLIK and sessiz >= ILK_KARAR:
            self._kapandi("sinyal yok")
            return
        if sessiz < self.ayar.sessiz_sure:
            return
        # Sessize alınmış mikrofon da kapalı kulaklık da tam sıfır verir; ayrımı kullanıcı yapar
        if self.acik is True or self.hedef == KULAKLIK:
            self._sor(t)
        else:
            self._kapandi("sinyal yok")

    def _sessiz_bekle(self, t):
        """Mikrofonu açmadan bekler; alıcının takılı olup olmadığı dinlemeden de görülür."""
        self.dinlemeyi_birak()
        self._soruyu_kapat()
        self._engeli_temizle(t)
        self._kayip, self._son_sinyal, self._tik = None, t, 0
        if t < self._sonraki_kayip_denetimi:
            return
        self._sonraki_kayip_denetimi = t + DENETIM
        yok = self.bul(GIRIS, self.ayar.kulaklik) is None
        if self.alici_yok and not yok:
            self._bastan_denetle(t)
        self._alici(yok)

    def _engelli(self, t):
        """Mikrofon var ama dinlenemiyor: durum bilinmiyor, hiçbir şeyi değiştirme."""
        self._son_sinyal, self._kayip = t, None
        self._soruyu_kapat()
        if self._engel is None:
            self._engel = t
        elif not self._engel_uyarildi and t - self._engel >= 10:
            self._engel_uyarildi = True
            self._durum("Kulaklık mikrofonuna ulaşılamıyor")
            self.sorun("Kulaklık mikrofonuna ulaşılamıyor, otomatik geçiş bekliyor.")

    def _sor(self, t):
        self._yanit = None
        self._son_cagri = self.ayar.geri_sayim <= SON_CAGRI + 5
        self._soru = t + self.ayar.geri_sayim
        self.kayit("Sinyal yok, geri sayım başladı")
        self.soru(self.ayar.geri_sayim)
        self.uyari_sesi(False)

    def _yaniti_isle(self, t):
        if self._yanit == SESSIZDEYIM:
            self.kayit("Yanıt: sessizde")
            self._sessizde = t
            self._soruyu_kapat()
            if self.acik is not True:
                self.acik = True
                if self.hedef != KULAKLIK:
                    self._hedefle(KULAKLIK, "sessizde", t)
        elif self._yanit == KAPATTIM:
            self._kapandi("kapattım denildi")
        elif t >= self._soru:
            self._kapandi("geri sayım bitti")
        elif not self._son_cagri and self._soru - t <= SON_CAGRI:
            self._son_cagri = True
            self.uyari_sesi(True)

    def _soruyu_kapat(self):
        if self._soru is not None:
            self._soru = None
            self.soru(0)

    def _kapandi(self, neden):
        self.acik, self._ekranda_kal = False, False
        self._hedefle(EKRAN, "kulaklık kapandı: " + neden, self.simdi())

    def _elle_sec(self, hedef, t):
        if hedef == EKRAN:
            # Sinyal yokken elle ekrana geçmek "kulaklığı kapattım" demektir
            if self.acik is not False and t - self._son_sinyal >= 2:
                self.acik = False
        elif self._soru is not None:  # geri sayımda kulaklığı seçmek "sessizdeyim" demektir
            self._sessizde, self.acik = t, True
        elif self.acik is False:  # sinyal gelmezse normal geri sayım başlasın
            self.acik, self._son_sinyal = None, t
        self._hedefle(hedef, "elle", t)

    # ---------- Geçiş ----------
    def _hedefle(self, hedef, neden, t):
        if hedef == EKRAN:
            self._sessizde = None
        self._soruyu_kapat()
        self.kayit(f"Hedef: {hedef} ({neden})")
        self.hazir, self.hedef = False, hedef
        self._yeniden_ac(t)
        self._istenen, self._hata = [None, None], [None, None]
        self._tamam, self._birakildi = [False, False], [False, False]
        self.durum = "Kulaklığa geçiliyor…" if hedef == KULAKLIK else "Ekran hoparlörü bekleniyor…"
        self.degisti()

    def _yeniden_ac(self, t):
        self._bekleyen = self._hemen = True
        self._basladi, self._uyarildi = t, False

    def _bastan_denetle(self, t):
        self._yeniden_ac(t)
        self._tamam = [False, False]
        self._koru = [t + KORUMA, t + KORUMA]

    def _aranan(self, yon):
        """Bu yönde kullanılması gereken cihaz. Mikrofon seçimi ayrı durur: gürültü engelleme
        eklenirse yalnızca burası değişir. Ses ekrandayken mikrofona dokunulmaz."""
        if self.hedef == EKRAN:
            return self.bul(CIKIS, self.ayar.ekran) if yon == CIKIS else None
        return self.bul(yon, self.ayar.kulaklik)

    def _uygula(self, t):
        gecen, kulaklik = t - self._basladi, self.hedef == KULAKLIK
        cikis = self._aranan(CIKIS)
        cikis_tamam = cikis is not None and self._sagla(CIKIS, cikis, t)
        tamam = cikis_tamam
        if kulaklik:
            giris = self._aranan(GIRIS)
            if giris is None or not self._sagla(GIRIS, giris, t):
                tamam = False
        if tamam:
            self._durum("Kulaklık" if kulaklik else "Ekran hoparlörü")
        elif not kulaklik and cikis is None and gecen >= 10:
            self._uyar("Ekran hoparlörü bulunamadı", "Ekran hoparlörü bulunamadı. Ekran açık mı?")
        if any(self._hata) and gecen >= 5:
            self._uyar("Ses cihazı değiştirilemedi", "Ses cihazı değiştirilemedi. Denemeyi sürdürüyorum.")
        if tamam and not self.hazir:
            self.hazir = True
            self.degisti()
        if tamam and t > max(self._koru):
            self._bekleyen = False

    def _sagla(self, yon, kimlik, t):
        if self._birakildi[yon]:
            return True
        if self._istenen[yon] != kimlik:
            self._istenen[yon], self._tamam[yon] = kimlik, False
            self._koru = [t + KORUMA, t + KORUMA]
        if self._tamam[yon] and t > self._koru[yon]:
            return True
        ad = "Hoparlör" if yon == CIKIS else "Mikrofon"
        try:
            if not self.varsayilan_mi(yon, kimlik):
                self.varsayilan_yap(yon, kimlik)
                self.kayit(f"{ad} -> {kimlik}")
            self._tamam[yon], self._hata[yon] = True, None
        except (OSError, RuntimeError) as h:
            if self._hata[yon] != str(h):
                self.kayit(f"{ad} değiştirilemedi: {h}")
            self._hata[yon], self._tamam[yon] = str(h) or "hata", False
        return self._tamam[yon]

    def _izle(self, t, yerlesik):
        """Cihazlar yerinde mi, kullanıcı seçimi kendi değiştirdi mi?
        yerlesik: cihazlar bir süredir değişmiyor; sistemin geçici seçimi kullanıcınınki sanılmasın."""
        if self._bekleyen:
            return
        for yon in (CIKIS, GIRIS):
            if self._istenen[yon] is None or self._birakildi[yon]:
                continue
            kimlik = self._aranan(yon)
            if kimlik == self._istenen[yon]:
                continue
            self.kayit("Cihaz kayboldu, bekleniyor" if kimlik is None else "Cihazın kimliği değişti")
            self._bastan_denetle(t)
            self._uyarildi = kimlik is None  # ekran kapanıp açılabilir: uyarmadan bekle
            return
        if yerlesik:
            for yon in (CIKIS, GIRIS):
                if self._istenen[yon] is not None:
                    self._birakildi[yon] = not self.varsayilan_mi(yon, self._istenen[yon])

    def _uyar(self, durum, metin):
        if not self._uyarildi:
            self._uyarildi = True
            self._durum(durum)
            self.sorun(metin)

    def _durum(self, yazi):
        if self.durum != yazi:
            self.durum = yazi
            self.kayit("Durum: " + yazi)
            self.degisti()
