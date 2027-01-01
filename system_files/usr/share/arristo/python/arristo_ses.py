"""Ses sistemine (PipeWire'ın PulseAudio arayüzü) doğrudan bağlanır.

pactl gibi bir komut sürekli çalıştırılmaz: libpulse ctypes ile kullanılır, değişiklikler olay olarak gelir.
Mikrofon verisine yalnızca "hepsi sıfır mı" diye bakılır, saklanmaz."""
import ctypes as c
import ctypes.util
import re

from arristo_sesgecis import CIKIS, GIRIS

BOS = 0xFFFFFFFF
HAZIR, BOZUK, BITTI = 4, 5, 6  # pa_context_state
AKIS_HAZIR, AKIS_BOZUK = 2, (3, 4)
ORNEK = 48000


class Bicim(c.Structure):
    _fields_ = [("format", c.c_int), ("rate", c.c_uint32), ("channels", c.c_uint8)]


class Kanallar(c.Structure):
    _fields_ = [("channels", c.c_uint8), ("map", c.c_int * 32)]


class Duzey(c.Structure):
    _fields_ = [("channels", c.c_uint8), ("values", c.c_uint32 * 32)]


class Tampon(c.Structure):
    _fields_ = [(a, c.c_uint32) for a in ("maxlength", "tlength", "prebuf", "minreq", "fragsize")]


class Giris(c.Structure):
    """pa_sink_port_info / pa_source_port_info"""
    _fields_ = [("name", c.c_char_p), ("description", c.c_char_p), ("priority", c.c_uint32), ("available", c.c_int)]


class CihazBilgi(c.Structure):
    """pa_sink_info ve pa_source_info aynı düzendedir."""
    _fields_ = [("name", c.c_char_p), ("index", c.c_uint32), ("description", c.c_char_p), ("sample_spec", Bicim),
                ("channel_map", Kanallar), ("owner_module", c.c_uint32), ("volume", Duzey), ("mute", c.c_int),
                ("monitor", c.c_uint32), ("monitor_name", c.c_char_p), ("latency", c.c_uint64), ("driver", c.c_char_p),
                ("flags", c.c_int), ("proplist", c.c_void_p), ("configured_latency", c.c_uint64),
                ("base_volume", c.c_uint32), ("state", c.c_int), ("n_volume_steps", c.c_uint32), ("card", c.c_uint32),
                ("n_ports", c.c_uint32), ("ports", c.c_void_p), ("active_port", c.POINTER(Giris))]


class SunucuBilgi(c.Structure):
    _fields_ = [("user_name", c.c_char_p), ("host_name", c.c_char_p), ("server_version", c.c_char_p),
                ("server_name", c.c_char_p), ("sample_spec", Bicim), ("default_sink", c.c_char_p),
                ("default_source", c.c_char_p)]


CIHAZ_CB = c.CFUNCTYPE(None, c.c_void_p, c.POINTER(CihazBilgi), c.c_int, c.c_void_p)
SUNUCU_CB = c.CFUNCTYPE(None, c.c_void_p, c.POINTER(SunucuBilgi), c.c_void_p)
OLAY_CB = c.CFUNCTYPE(None, c.c_void_p, c.c_int, c.c_uint32, c.c_void_p)
SONUC_CB = c.CFUNCTYPE(None, c.c_void_p, c.c_int, c.c_void_p)


def _kitaplik():
    k = c.CDLL(ctypes.util.find_library("pulse") or "libpulse.so.0")
    p, m, i, u, z = c.c_void_p, c.c_char_p, c.c_int, c.c_uint32, c.c_size_t
    for ad, sonuc, girdi in (
            ("pa_mainloop_new", p, ()), ("pa_mainloop_get_api", p, (p,)), ("pa_mainloop_iterate", i, (p, i, p)),
            ("pa_mainloop_free", None, (p,)), ("pa_context_new", p, (p, m)), ("pa_context_connect", i, (p, m, i, p)),
            ("pa_context_get_state", i, (p,)), ("pa_context_disconnect", None, (p,)), ("pa_context_unref", None, (p,)),
            ("pa_context_set_subscribe_callback", None, (p, OLAY_CB, p)), ("pa_context_subscribe", p, (p, i, p, p)),
            ("pa_context_get_sink_info_list", p, (p, CIHAZ_CB, p)), ("pa_context_get_source_info_list", p, (p, CIHAZ_CB, p)),
            ("pa_context_get_server_info", p, (p, SUNUCU_CB, p)), ("pa_context_set_default_sink", p, (p, m, SONUC_CB, p)),
            ("pa_context_set_default_source", p, (p, m, SONUC_CB, p)), ("pa_operation_unref", None, (p,)),
            ("pa_proplist_gets", m, (p, m)), ("pa_stream_new", p, (p, m, c.POINTER(Bicim), p)),
            ("pa_stream_connect_record", i, (p, m, c.POINTER(Tampon), i)), ("pa_stream_get_state", i, (p,)),
            ("pa_stream_peek", i, (p, c.POINTER(p), c.POINTER(z))), ("pa_stream_drop", i, (p,)),
            ("pa_stream_disconnect", i, (p,)), ("pa_stream_unref", None, (p,))):
        f = getattr(k, ad)
        f.restype, f.argtypes = sonuc, girdi
    return k


class Cihaz:
    def __init__(self, ad, aciklama, yon, usb="", hdmi=False, kisik=False, bagli=True):
        self.ad, self.aciklama, self.yon, self.usb = ad, aciklama, yon, usb
        self.hdmi, self.kisik, self.bagli = hdmi, kisik, bagli

    @property
    def anahtar(self):
        """Ayar dosyasında duran kalıcı kimlik. USB aygıt başka girişe takılsa da aynı kalır."""
        return f"usb:{self.usb}" if self.usb else f"ad:{self.ad}"


def sec(cihazlar, yon, anahtar):
    """Anahtara uyan, bağlı cihaz ya da None."""
    if not anahtar:
        return None
    adaylar = [x for x in cihazlar if x.yon == yon and x.bagli]
    for x in adaylar:
        if x.anahtar == anahtar:
            return x
    # Ekran kartının başka HDMI/DP çıkışına takılan ekran: adın sonu değişir, kart aynı kalır
    if anahtar.startswith("ad:") and ".hdmi" in anahtar:
        kart = anahtar[3:].split(".hdmi")[0]
        for x in adaylar:
            if x.hdmi and x.ad.split(".hdmi")[0] == kart:
                return x
    return None


def kulakliklar(cihazlar):
    """Hem hoparlörü hem mikrofonu olan USB aygıtlar: [(anahtar, görünen ad)]"""
    mik = {x.usb for x in cihazlar if x.yon == GIRIS and x.usb}
    return list({x.anahtar: x.aciklama for x in cihazlar if x.yon == CIKIS and x.usb in mik}.items())


def ekranlar(cihazlar):
    """Kulaklık dışındaki çıkışlar, ekranlar başta."""
    kul = {a for a, _ in kulakliklar(cihazlar)}
    return [(x.anahtar, x.aciklama) for x in sorted(cihazlar, key=lambda x: not x.hdmi)
            if x.yon == CIKIS and x.bagli and x.anahtar not in kul]


class Ses:
    """Tek iş parçacığı: dondur() düzenli çağrılır, geri çağrılar onun içinde çalışır."""

    def __init__(self, degisince=lambda: None):
        self.k, self.degisince = _kitaplik(), degisince
        self.cihazlar, self.varsayilan, self.hazir = [], [None, None], False
        self._toplanan, self._bekleyen, self._yeniden = {}, 0, False
        self._akis, self._akis_ad, self._dongu, self._baglam = None, None, None, None
        # Geri çağrılar bellekten silinmesin diye nesnede durur
        self._cikis_cb = CIHAZ_CB(lambda _b, i, son, _v: self._cihaz(CIKIS, i, son))
        self._giris_cb = CIHAZ_CB(lambda _b, i, son, _v: self._cihaz(GIRIS, i, son))
        self._sunucu_cb = SUNUCU_CB(self._sunucu)
        self._olay_cb = OLAY_CB(lambda *_: setattr(self, "_yeniden", True))
        self._bos_cb = SONUC_CB(0)
        self._dongu = self.k.pa_mainloop_new()
        self.baglan()

    def baglan(self):
        self.ayril()
        self._baglam = self.k.pa_context_new(self.k.pa_mainloop_get_api(self._dongu), "Arristo Ses Geçişi".encode())
        self.k.pa_context_connect(self._baglam, None, 0, None)
        self._abone = False

    def ayril(self):
        self.dinlemeyi_birak()
        if self._baglam:
            self.k.pa_context_disconnect(self._baglam)
            self.k.pa_context_unref(self._baglam)
            self._baglam = None
        self.hazir, self._bekleyen = False, 0

    @property
    def bagli(self):
        return bool(self._baglam) and self.k.pa_context_get_state(self._baglam) == HAZIR

    @property
    def koptu(self):
        return not self._baglam or self.k.pa_context_get_state(self._baglam) in (BOZUK, BITTI)

    def _birak(self, islem):
        if islem:
            self.k.pa_operation_unref(islem)

    def dondur(self):
        for _ in range(200):
            if self.k.pa_mainloop_iterate(self._dongu, 0, None) <= 0:
                break
        if not self.bagli:
            return
        if not self._abone:
            self._abone = self._yeniden = True
            self.k.pa_context_set_subscribe_callback(self._baglam, self._olay_cb, None)
            self._birak(self.k.pa_context_subscribe(self._baglam, 0x1 | 0x2 | 0x80, None, None))  # çıkış, giriş, sunucu
        if self._yeniden and not self._bekleyen:
            self._yeniden, self._toplanan, self._bekleyen = False, {CIKIS: [], GIRIS: []}, 3
            self._birak(self.k.pa_context_get_sink_info_list(self._baglam, self._cikis_cb, None))
            self._birak(self.k.pa_context_get_source_info_list(self._baglam, self._giris_cb, None))
            self._birak(self.k.pa_context_get_server_info(self._baglam, self._sunucu_cb, None))

    def _ozellik(self, liste, ad):
        return (self.k.pa_proplist_gets(liste, ad.encode()) or b"").decode(errors="replace")

    def _cihaz(self, yon, isaretci, son):
        if son or not isaretci:
            self._bir_bitti()
            return
        i = isaretci.contents
        ad = (i.name or b"").decode(errors="replace")
        if yon == GIRIS and (i.monitor != BOS or ad.endswith(".monitor")):
            return
        usb = [self._ozellik(i.proplist, f"device.{a}.id").lower().removeprefix("0x") for a in ("vendor", "product")]
        usb = ":".join(x.zfill(4) for x in usb) if ad.startswith(("alsa_output.usb", "alsa_input.usb")) and all(usb) else ""
        aciklama = (i.description or b"").decode(errors="replace")
        if not aciklama or aciklama == "(null)":  # H410 alıcısı adını böyle veriyor
            aciklama = next((a for a in (self._ozellik(i.proplist, o) for o in
                                         ("device.product.name", "alsa.card_name", "node.nick", "alsa.long_card_name"))
                             if a and a != "(null)"), ad)
        elif re.search("hdmi|displayport", ad + aciklama, re.I) and (ekran := self._ozellik(i.proplist, "alsa.name")) \
                and not re.match(r"(HDMI|DisplayPort)\b", ekran, re.I):
            aciklama = ekran  # ekranın kendi adı, "GA106 HDMI Audio" değil
        gr = i.active_port.contents if i.active_port else None
        self._toplanan[yon].append(Cihaz(ad, aciklama, yon, usb, ".hdmi" in ad, bool(i.mute), not gr or gr.available != 1))

    def _sunucu(self, _baglam, isaretci, _veri):
        if isaretci:
            i = isaretci.contents
            self.varsayilan = [(x or b"").decode(errors="replace") for x in (i.default_sink, i.default_source)]
        self._bir_bitti()

    def _bir_bitti(self):
        self._bekleyen -= 1
        if self._bekleyen == 0:
            self.cihazlar = self._toplanan[CIKIS] + self._toplanan[GIRIS]
            self.hazir = True
            self.degisince()

    def varsayilan_yap(self, yon, ad):
        if not self.bagli:
            raise OSError("ses sistemine bağlı değil")
        f = self.k.pa_context_set_default_sink if yon == CIKIS else self.k.pa_context_set_default_source
        self._birak(f(self._baglam, ad.encode(), self._bos_cb, None))
        # Çalan sesler varsayılanı kendileri izler. Tek tek taşınırlarsa oraya sabitlenir, sonra geri gelmezler.
        self.varsayilan[yon] = ad
        self._yeniden = True

    def dinle(self, ad):
        """None: dinlenemiyor, "": henüz veri yok, True: sinyal, False: tam sıfır"""
        if not self.bagli:
            return None
        if self._akis_ad != ad:
            self.dinlemeyi_birak()
            bicim = Bicim(3, ORNEK, 1)  # PA_SAMPLE_S16LE
            self._akis = self.k.pa_stream_new(self._baglam, "Kulaklık açık mı".encode(), c.byref(bicim), None)
            tampon = Tampon(BOS, BOS, BOS, BOS, ORNEK * 2 // 20)
            # DONT_MOVE: kullanıcı başka mikrofon seçerse bu akış oraya kaymasın. ADJUST_LATENCY: 50 ms'lik parçalar
            if not self._akis or self.k.pa_stream_connect_record(self._akis, ad.encode(), c.byref(tampon), 0x0200 | 0x2000) < 0:
                self.dinlemeyi_birak()
                return None
            self._akis_ad = ad
            return ""
        durum = self.k.pa_stream_get_state(self._akis)
        if durum in AKIS_BOZUK:
            self.dinlemeyi_birak()
            return None
        if durum != AKIS_HAZIR:
            return ""
        sonuc, veri, boy = "", c.c_void_p(), c.c_size_t()
        for _ in range(64):
            if self.k.pa_stream_peek(self._akis, c.byref(veri), c.byref(boy)) < 0 or not boy.value:
                break
            if veri.value:
                sonuc = bool(sonuc) or any(c.string_at(veri.value, boy.value))
            self.k.pa_stream_drop(self._akis)
        return sonuc

    def dinlemeyi_birak(self):
        if self._akis:
            self.k.pa_stream_disconnect(self._akis)
            self.k.pa_stream_unref(self._akis)
        self._akis = self._akis_ad = None
