#!/usr/bin/env python3
"""Oyun bilgilerini yeniler. Elle çalıştırmak gerekmez: .github/workflows/oyun-verisi.yml her gece çalıştırır.

    python3 araclar/oyun_listesi.py                          hile koruması listesi (Are We Anti-Cheat Yet, MIT)
    python3 araclar/oyun_listesi.py reports_piiremoved.json  ayrıca oyuncu bildirimlerinin özeti (ProtonDB, ODbL)

İkincisinin dosyası: https://github.com/bdefore/protondb-data > reports > en yeni arşiv
"""
import collections
import json
import re
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo"
sys.path.insert(0, str(KOK / "python"))
import arristo_ayrinti as ay  # noqa: E402
import arristo_guc as g  # noqa: E402
import arristo_oyunum as o  # noqa: E402

AY18 = 548 * 24 * 3600


def satirlar(veri):
    return ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in veri)


def protondb(yol):
    """Son 18 ayın bildirimleri: [numara, ad, bildirim sayısı, çalıştı yüzdesi]. Kişisel bilgi ve yorum alınmaz."""
    bildirimler = json.loads(Path(yol).read_text("utf-8"))
    en_yeni = max(int(x.get("timestamp") or 0) for x in bildirimler)
    sayi, adlar = collections.defaultdict(lambda: [0, 0]), {}
    for x in bildirimler:
        no, sonuc = str(((x.get("app") or {}).get("steam") or {}).get("appId") or ""), (x.get("responses") or {}).get("verdict")
        if no.isdigit() and sonuc in ("yes", "no") and int(x.get("timestamp") or 0) > en_yeni - AY18:
            sayi[no][sonuc == "yes"] += 1
            adlar[no] = x["app"].get("title") or ""
    veri = [[int(no), adlar[no], h + e, round(100 * e / (h + e))] for no, (h, e) in sorted(sayi.items(), key=lambda s: int(s[0])) if h + e >= 3 and adlar[no]]
    tarih = time.strftime("%Y-%m-%d", time.gmtime(en_yeni))
    (KOK / "oyun/protondb.json").write_text(f'{{"tarih":"{tarih}","oyunlar":[\n{satirlar(veri)}\n]}}\n', "utf-8")
    print(len(veri), "oyunun oyuncu bildirimi,", tarih)
    # Ekran kartına göre: aynı kartla kaç oyuncuda çalışmış
    kartli = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    gecerli_no = {str(x[0]) for x in veri}
    for x in bildirimler:
        no, sonuc = str(((x.get("app") or {}).get("steam") or {}).get("appId") or ""), (x.get("responses") or {}).get("verdict")
        if no not in gecerli_no or sonuc not in ("yes", "no") or int(x.get("timestamp") or 0) <= en_yeni - AY18:
            continue
        gpu = str((x.get("systemInfo") or {}).get("gpu") or "")
        marka = next((m for m, d in (("nvidia", r"nvidia|geforce"), ("amd", r"\bamd|radeon|\bati\b"), ("intel", r"intel")) if re.search(d, gpu, re.I)), "")
        for anahtar in {marka, *(g.kartlar(gpu)[:1])} - {""}:
            kartli[no][anahtar][sonuc == "yes"] += 1
    ozet = {no: {a: [h + e, round(100 * e / (h + e))] for a, (h, e) in sorted(k.items()) if h + e >= 5} for no, k in sorted(kartli.items(), key=lambda s: int(s[0]))}
    ozet = {no: k for no, k in ozet.items() if k}
    (KOK / "oyun/donanim.json").write_text(json.dumps(ozet, separators=(",", ":")).replace("},", "},\n") + "\n", "utf-8")
    print(len(ozet), "oyunda ekran kartı özeti")
    # Hangi ayarla nasıl çalışmış
    sayac = collections.defaultdict(ay.Sayac)
    for x in bildirimler:
        no, r = str(((x.get("app") or {}).get("steam") or {}).get("appId") or ""), x.get("responses") or {}
        if no in gecerli_no and r.get("verdict") in ("yes", "no") and int(x.get("timestamp") or 0) > en_yeni - AY18:
            sayac[no].ekle(r)
    ayrinti = {no: s for no, c in sorted(sayac.items(), key=lambda s: int(s[0])) if len(s := c.ozet()) > 1}
    (KOK / "oyun/ayrinti.json").write_text("{\n" + ",\n".join(f'"{no}":{json.dumps(s, separators=(",", ":"))}' for no, s in ayrinti.items()) + "\n}\n", "utf-8")
    print(len(ayrinti), "oyunun ayrıntısı")


def en_yeni(adlar):
    """reports/reports_jan1_2027.tar.gz adlarından en yenisi."""
    aylar = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    tarihli = [((int(m[3]), aylar.index(m[1]), int(m[2])), ad) for ad in adlar
               if (m := re.fullmatch(r"reports/reports_([a-z]{3})[a-z]*(\d+)_(\d{4})\.tar\.gz", ad)) and m[1] in aylar]
    return max(tarihli)[1]


if sys.argv[1:] == ["--en-yeni"]:
    print(en_yeni(sys.stdin.read().split()))
    sys.exit(0)

yeni = o.kucult(o.indir(o.LISTE_ADRESI, 60))
assert len(yeni) > 500
(KOK / "oyun/hile-korumasi.json").write_text(f"[\n{satirlar(yeni)}\n]\n", "utf-8")
print(len(yeni), "oyunun hile koruması")
if len(sys.argv) > 1:
    protondb(sys.argv[1])
