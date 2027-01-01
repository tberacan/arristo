"""Güncelleme penceresinin arka tarafı: komutlar ve ekranda yazacaklar.

Burada pencere kodu yok, böylece ekran olmadan da denenebilir.
"""
import json
import os
import re
import shutil
import subprocess
from collections import namedtuple
from datetime import datetime

YARDIMCI = "/usr/libexec/arristo-guncelleme-yardimci"
PKEXEC = "pkexec"
FLATPAK = "flatpak"
SYSTEMCTL = "systemctl"
DENETLEME_SURESI = 120

AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
         "Eylül", "Ekim", "Kasım", "Aralık")

SIMGE = "org.arristo.Guncelleme"
SIMGE_TAMAM = SIMGE + "-tamam"
SIMGE_HATA = SIMGE + "-hata"

# baslik/aciklama: ekrandaki yazılar, dugme: ana düğmenin yazısı (None: gizli),
# eylem: düğmeye basınca olacak iş
Ekran = namedtuple("Ekran", "ad baslik aciklama dugme eylem simge")

HATALAR = {
    "baglanti": ("İnternete ulaşılamadı",
                 "İnternet bağlantını kontrol et, sonra tekrar dene."),
    "disk": ("Diskte yeterli yer yok",
             "Kullanmadığın oyun veya dosyaları sil, çöp kutusunu boşalt, sonra tekrar dene."),
    "sunucu": ("Güncelleme sunucusu yanıt vermiyor",
               "Sorun senin bilgisayarında değil. Bir süre sonra tekrar dene."),
    "imza": ("Güncelleme doğrulanamadı",
             "İndirilen güncellemenin güvenli olduğu doğrulanamadı, bu yüzden kurulmadı. "
             "Daha sonra tekrar dene."),
    "degistirilmis": ("Bu sistem buradan güncellenemiyor",
                      "Sisteme sonradan ek paket kurulmuş. Bilgisayarın çalışmaya devam eder, "
                      "ama güncelleme için bu paketlerin kaldırılması gerekiyor."),
    "yetki": ("İzin alınamadı",
              "Güncelleme için yönetici hesabının şifresi gerekiyor. "
              "Yönetici hesabıyla giriş yapıp tekrar dene."),
    "programlar": ("Bazı programlar güncellenemedi",
                   "Sistemin güncel. Programlar için internet bağlantını kontrol edip tekrar dene."),
    "onceki_yok": ("Dönülecek önceki sürüm yok",
                   "Arristo henüz hiç güncellenmemiş ya da eski sürüm silinmiş."),
    "genel": ("Bir şeyler ters gitti",
              "Bilgisayarını yeniden başlatıp tekrar dene. "
              "Yine olmazsa Ayrıntılar bölümündeki yazı, yardım isterken işe yarar."),
}


def tarih_yaz(iso):
    """2026-12-20T19:22:16Z -> 20 Aralık 2026"""
    try:
        t = datetime.fromisoformat(iso[:10])
    except (TypeError, ValueError):
        return ""
    return f"{t.day} {AYLAR[t.month - 1]} {t.year}"


def surum_yaz(girdi):
    """Sürümü okunur yazar: "0.58 (20 Aralık 2026)". Numaradan önceki sürümlerde yalnız tarih vardır."""
    girdi = girdi or {}
    no, tarih = surum_no(girdi), tarih_yaz(girdi.get("tarih"))
    return f"{no} ({tarih})" if no and tarih else no or tarih or girdi.get("surum") or ""


def surum_no(girdi):
    surum = str((girdi or {}).get("surum") or "")
    return surum if re.fullmatch(r"\d+\.\d{1,6}", surum) else ""


def hata_ekrani(kod):
    baslik, aciklama = HATALAR.get(kod, HATALAR["genel"])
    return Ekran("hata", baslik, aciklama, "Tekrar dene", "denetle", SIMGE_HATA)


def denetleniyor_ekrani():
    return Ekran("denetleniyor", "Güncelleme aranıyor", "Bu birkaç saniye sürebilir.",
                 None, None, SIMGE)


def mesgul_ekrani():
    return Ekran("mesgul", "Güncelleniyor",
                 "Arristo şu anda arka planda kendini güncelliyor. "
                 "Bilgisayarını kullanmaya devam edebilirsin.", None, None, SIMGE)


def guncelleniyor_ekrani(asama=None):
    aciklama = {
        "sistem": "Sistem indiriliyor ve hazırlanıyor.",
        "programlar": "Programların güncelleniyor.",
    }.get(asama, "Hazırlanıyor.")
    return Ekran("guncelleniyor", "Güncelleniyor",
                 aciklama + "\nBu sırada bilgisayarını kullanabilirsin.", None, None, SIMGE)


def yeniden_ekrani(sonuc):
    if sonuc.get("geri_sirada"):
        baslik = "Yeniden başlatınca önceki sürüme dönülecek"
        aciklama = "Önceki sürüm hazır. Dosyalarına dokunulmaz."
    else:
        baslik = "Yeniden başlatınca tamamlanacak"
        gelen = surum_no(sonuc.get("yeni"))
        aciklama = f"Sürüm {gelen} hazır." if gelen else "Güncelleme hazır."
        if sonuc.get("programlar_tamam") is False:
            aciklama += " Bazı programlar güncellenemedi, onları sonra tekrar deneyebilirsin."
    return Ekran("yeniden", baslik, aciklama + "\nAçık işlerini kaydetmeyi unutma.",
                 "Yeniden başlat", "yeniden-baslat", SIMGE)


def sonuc_ekrani(sonuc):
    """Denetleme, güncelleme veya geri dönme sonucunu ekrana çevirir."""
    if not sonuc.get("tamam"):
        if sonuc.get("hata") == "mesgul":
            return mesgul_ekrani()
        return hata_ekrani(sonuc.get("hata"))
    if sonuc.get("geri_sirada"):
        return yeniden_ekrani(sonuc)
    sistem = sonuc.get("guncelleme_var")
    # Güncelleme yapıldıktan hemen sonra program listesi yoktur
    programlar = sonuc.get("programlar") or {}
    sayi = programlar.get("sayi", 0)
    parca = programlar.get("parca", 0)
    if sonuc.get("hazir") and not sistem:
        return yeniden_ekrani(sonuc)
    if sonuc.get("bekletiliyor") and sistem is False:
        return Ekran("var", "Önceki sürümü kullanıyorsun",
                     "Bıraktığın sürüm kendiliğinden yeniden kurulmaz. Daha yenisi çıkınca "
                     "güncellemeler kendiliğinden sürer.\nBeklemek istemezsen şimdi güncelleyebilirsin, "
                     "ama aynı sorun geri gelebilir.", "Yine de güncelle", "guncelle", SIMGE)
    if sonuc.get("eski_surumde") and sistem is False:
        return Ekran("var", "Güncelleme var",
                     "Şu anda daha eski bir sürüm kullanıyorsun. "
                     "Güncellersen en yeni sürüme geçersin.", "Güncelle", "guncelle", SIMGE)
    if sistem or parca:
        if sistem and sayi:
            ne = f"Sistem ve {sayi} program için"
        elif sistem:
            ne = "Sistem için"
        elif sayi:
            ne = f"{sayi} program için"
        else:
            ne = "Programların kullandığı parçalar için"
        aciklama = f"{ne} yenilik hazır."
        gelen, simdiki = surum_no({"surum": sonuc.get("gelen_surum")}), surum_no(sonuc.get("kurulu"))
        if sistem and gelen and gelen != simdiki:
            aciklama += f"\nYeni sürüm: {gelen}" + (f", sendeki: {simdiki}" if simdiki else "")
        return Ekran("var", "Güncelleme var", aciklama, "Güncelle", "guncelle", SIMGE)
    if sonuc.get("programlar_tamam") is False:
        return hata_ekrani("programlar")
    aciklama = "Yapman gereken bir şey yok."
    if programlar.get("denetlenemedi"):
        aciklama = "Sistem güncel, ama programların denetlenemedi. Biraz sonra tekrar dene."
    return Ekran("guncel", "Arristo güncel", aciklama, "Denetle", "denetle", SIMGE_TAMAM)


def _ortam():
    return {**os.environ, "LC_ALL": "C.UTF-8"}


def yardimci_calistir(komut, olay):
    """Yardımcıyı yönetici izniyle çalıştırır ve sonucunu döndürür.

    Başarı için hem çıkış kodu 0 hem de "tamam" kaydı şarttır.
    """
    try:
        surec = subprocess.Popen([PKEXEC, YARDIMCI, komut], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, errors="replace")
    except OSError as e:
        olay("kayit", {"metin": str(e)})
        return {"tamam": False, "hata": "genel"}
    sonuc = None
    with surec:
        for satir in surec.stdout:
            try:
                veri = json.loads(satir)
                tur = veri.pop("tur")
            except (ValueError, KeyError, AttributeError, TypeError):
                if satir.strip():
                    olay("kayit", {"metin": satir.strip()})
                continue
            if tur == "sonuc":
                sonuc = veri
            else:
                olay(tur, veri)
    kod = surec.returncode
    if sonuc is None and kod == 126:
        return {"tamam": False, "hata": "iptal"}
    if sonuc is None and kod == 127:
        return {"tamam": False, "hata": "yetki"}
    if sonuc is None or (sonuc.get("tamam") and kod != 0):
        olay("kayit", {"metin": f"Yardımcı beklenmedik biçimde kapandı (kod {kod})"})
        return {"tamam": False, "hata": "genel"}
    return sonuc


def _flatpak_liste(kapsam, *ek):
    s = subprocess.run([FLATPAK, "remote-ls", "--updates", kapsam, "--columns=ref", *ek],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
                       env=_ortam(), timeout=DENETLEME_SURESI, check=False)
    if s.returncode != 0:
        raise OSError(s.stderr.strip() or f"flatpak kodu {s.returncode}")
    return [x.strip() for x in s.stdout.splitlines() if x.strip()]


def programlari_denetle(olay):
    """Güncellenecek programları sayar. sayi: programlar, parca: hepsi."""
    ozet = {"sayi": 0, "parca": 0, "kullanici": 0}
    if not shutil.which(FLATPAK):
        return ozet
    for kapsam in ("--system", "--user"):
        try:
            hepsi = _flatpak_liste(kapsam)
            if hepsi:
                ozet["sayi"] += len(_flatpak_liste(kapsam, "--app"))
        except (OSError, subprocess.TimeoutExpired) as e:
            olay("kayit", {"metin": f"Programlar denetlenemedi: {e}"})
            ozet["denetlenemedi"] = True
            continue
        ozet["parca"] += len(hepsi)
        if kapsam == "--user":
            ozet["kullanici"] = len(hepsi)
        for ref in hepsi:
            olay("kayit", {"metin": f"Güncellenecek: {ref}"})
    return ozet


def denetle(olay):
    sonuc = yardimci_calistir("denetle", olay)
    if sonuc.get("tamam") and not sonuc.get("geri_sirada"):
        sonuc["programlar"] = programlari_denetle(olay)
    return sonuc


def guncelle(olay):
    sonuc = yardimci_calistir("guncelle", olay)
    if not sonuc.get("tamam") or not shutil.which(FLATPAK):
        return sonuc
    # Yalnızca bu kullanıcıya kurulu programlar yönetici izni istemez
    olay("asama", {"asama": "programlar"})
    try:
        s = subprocess.run([FLATPAK, "update", "--user", "-y", "--noninteractive"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace",
                           env=_ortam(), check=False)
        olay("kayit", {"metin": s.stdout.strip()})
        tamam = s.returncode == 0
    except OSError as e:
        olay("kayit", {"metin": str(e)})
        tamam = False
    if not tamam:
        sonuc["programlar_tamam"] = False
    return sonuc


def geri_don(olay):
    return yardimci_calistir("geri-don", olay)


def mesgul_mu(olay):
    return yardimci_calistir("durum", olay).get("hata") == "mesgul"


def yeniden_baslat(olay):
    """Bilgisayarı yeniden başlatır. İstek kabul edilmezse False döner."""
    try:
        s = subprocess.run([SYSTEMCTL, "reboot"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace", check=False)
    except OSError as e:
        olay("kayit", {"metin": str(e)})
        return False
    if s.stdout.strip():
        olay("kayit", {"metin": s.stdout.strip()})
    return s.returncode == 0
