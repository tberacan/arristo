#!/usr/bin/python3
"""Kurulum USB'sine (ISO) Arristo adını ve logosunu koyar. Yalnızca ISO yapılırken çalışır.

    iso_marka.py ekle iso.toml   kurulum penceresinin logosunu ve renklerini kurulum ayarına gömer
    iso_marka.py menu x.iso      USB'den açılınca gelen menünün yazılarını Türkçe yapar

"ekle": kurulum programı (anaconda) penceresini açmadan önce %pre bölümünü çalıştırır, logoyu o koyar.

"menu": ISO yeniden paketlenmez. Yazılar yerinde ve aynı uzunlukta değiştirilir, yani dosyaların yeri
ve ISO'nun açılış düzeni aynı kalır. Yalnızca menü dosyalarının bulunduğu yerlere bakılır. Bir şey
ters giderse bütün baytlar geri konur ve ISO eski haliyle kalır.
xorriso ve isomd5sum (implantisomd5) gerekir.
"""
import base64
import re
import struct
import subprocess
import sys
from pathlib import Path

LOGO = Path(__file__).resolve().parent.parent / "disk_config/marka/sidebar-logo.png"
ISARET = "# ARRISTO-MARKA"

# Kurulum penceresinin sol şeridi ve üst çubuğu: koyu çelik zemin, bizim logo
CSS = """
@define-color product_bg_color #0a0f14;
.logo-sidebar { background-image: none; background-color: #0a0f14; }
.logo { background-image: url('/usr/share/anaconda/pixmaps/arristo-logo.png'); background-position: 50% 20px;
  background-repeat: no-repeat; background-color: transparent; }
.product-logo { background-image: none; }
AnacondaSpokeWindow #nav-box { background-image: none; background-color: #0a0f14; color: white; }
"""


def on_betik():
    resim = base64.encodebytes(LOGO.read_bytes()).decode()
    return f"""{ISARET}
%pre
P=/usr/share/anaconda/pixmaps
mkdir -p $P
base64 -d > $P/arristo-logo.png <<'SON'
{resim}SON
for f in $P/sidebar-logo.png $P/*/sidebar-logo.png; do
  if [ -e "$f" ]; then cp $P/arristo-logo.png "$f"; fi
done
for f in /usr/share/anaconda/anaconda-gtk.css $P/*.css $P/*/*.css; do
  if [ -e "$f" ]; then cat >> "$f" <<'SON'
{CSS}SON
  fi
done
%end
"""


def ekle(yol):
    metin = Path(yol).read_text(encoding="utf-8")
    if ISARET in metin:
        return
    bas = 'contents = """\n'
    if metin.count(bas) != 1:
        raise SystemExit("UYARI: iso.toml beklenen biçimde değil, kurulum penceresine logo eklenmedi")
    Path(yol).write_text(metin.replace(bas, bas + on_betik()), encoding="utf-8")
    print("Kurulum penceresine Arristo logosu eklendi")


# --- USB menüsü

# GRUB düz yazılı ekranda ş, ğ, ı harflerini gösteremeyebilir, bu yüzden yazılar onlarsız seçildi
CEVIRI = (
    (rb"Install (.+) in basic graphics mode", rb"\1 kur (basit ekran modu)"),
    (rb"Test this media & install (.+)", rb"\1 kur (USB kontrol edilerek)"),
    (rb"Install (.+?)(?: using)? in FIPS mode", rb"\1 kur (FIPS modu)"),
    (rb"Install (.+)", rb"\1 kur"),
    (rb"Rescue an? (.+) system", rb"\1 sistemini kurtar"),
    (rb"Troubleshooting -->", rb"Sorun giderme -->"),
    (rb"Boot (?:from )?(?:first|local) drive", rb"Kurmadan devam et"),
    (rb"UEFI Firmware Settings", "BIOS menüsü".encode()),
)
SATIR = re.compile(rb"(?m)^([ \t]*(?:menuentry|submenu) )(['\"])([^'\"\n]*)\2([^\n{]*)\{")


def satiri_cevir(m):
    bas, tirnak, ad, son = m.groups()
    for ing, tr in CEVIRI:
        yeni, sayi = re.subn(rb"^" + ing + rb"$", tr, ad)
        if sayi:
            break
    else:
        return m[0]
    # --class yalnızca simge seçer. Yer açılması gerekirse sondan başlayarak çıkarılır.
    while True:
        govde = bas + tirnak + yeni + tirnak + son
        bosluk = len(m[0]) - len(govde) - 1
        if bosluk >= 0:
            return govde + b" " * bosluk + b"{"
        kisa = re.sub(rb"^(.*?)\s*--class \S+\s*$", rb"\1 ", son, flags=re.S)
        if kisa == son:
            return m[0]
        son = kisa


def cevir(veri):
    yeni = SATIR.sub(satiri_cevir, veri)
    assert len(yeni) == len(veri)
    return yeni


def bolgeler(iso):
    """Menü dosyalarının ISO içindeki yerleri: (başlangıç, uzunluk)"""
    cikti = subprocess.run(["xorriso", "-indev", iso, "-find", "/", "-type", "f", "-exec", "report_lba", "--"],
                           capture_output=True, text=True, check=True).stdout
    yerler = set()
    for m in re.finditer(r"^File data lba:\s*\d+\s*,\s*(\d+)\s*,\s*\d+\s*,\s*(\d+)\s*,\s*'(.*)'$", cikti, re.M):
        if re.search(r"/(grub\.cfg|efiboot\.img)$", m[3], re.I):
            yerler.add((int(m[1]) * 2048, int(m[2])))
    # EFI bölümü dosya olarak görünmeyebilir, bölüm tablosundan da bak
    with open(iso, "rb") as f:
        mbr = f.read(512)
        for i in range(4):
            kayit = mbr[446 + 16 * i:462 + 16 * i]
            ilk, sayi = struct.unpack("<II", kayit[8:16])
            if kayit[4] == 0xEF and sayi:
                yerler.add((ilk * 512, sayi * 512))
        f.seek(512)
        gpt = f.read(92)
        if gpt[:8] == b"EFI PART":
            tablo, adet, boy = struct.unpack("<QII", gpt[72:88])
            f.seek(tablo * 512)
            for _ in range(min(adet, 128)):
                kayit = f.read(boy)
                if kayit[:16] == bytes.fromhex("28732ac11ff8d211ba4b00a0c93ec93b"):
                    ilk, son = struct.unpack("<QQ", kayit[32:48])
                    yerler.add((ilk * 512, (son - ilk + 1) * 512))
    # Bir menü dosyası ya da EFI bölümü bundan büyük olmaz
    return sorted(y for y in yerler if 0 < y[1] <= 256 * 1024 * 1024)


def menu(iso):
    yerler = bolgeler(iso)
    with open(iso, "r+b") as f:
        f.seek(32768)
        yedek = [(32768, f.read(2048))]  # denetim toplamı burada durur
        sayac = 0
        try:
            for bas, uzunluk in yerler:
                f.seek(bas)
                eski = f.read(uzunluk)
                yeni = cevir(eski)
                if yeni != eski:
                    yedek.append((bas, eski))
                    f.seek(bas)
                    f.write(yeni)
                    sayac += 1
            if not sayac:
                raise RuntimeError("menü satırı bulunamadı")
            f.flush()
            # Menüdeki "USB kontrol edilerek" seçeneği bu toplama bakar, yenilenmezse kurulum durur
            subprocess.run(["implantisomd5", "--force", iso], check=True)
            subprocess.run(["checkisomd5", iso], check=True, stdout=subprocess.DEVNULL)
        except Exception as hata:
            for bas, eski in reversed(yedek):
                f.seek(bas)
                f.write(eski)
            f.flush()
            raise SystemExit(f"UYARI: USB menüsü İngilizce kaldı: {hata}") from hata
    print(f"USB menüsü Türkçe oldu ({sayac} yerde)")


if __name__ == "__main__":
    isler = {"ekle": ekle, "menu": menu}
    if len(sys.argv) != 3 or sys.argv[1] not in isler:
        raise SystemExit(__doc__)
    isler[sys.argv[1]](sys.argv[2])
