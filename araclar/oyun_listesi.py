#!/usr/bin/env python3
"""Sistemle gelen oyun bilgilerini yeniler. Her yayından önce çalıştırılabilir.

    python3 araclar/oyun_listesi.py                          hile koruması listesi (Are We Anti-Cheat Yet, MIT)
    python3 araclar/oyun_listesi.py reports_piiremoved.json  ayrıca oyuncu bildirimlerinin özeti (ProtonDB, ODbL)

İkincisinin dosyası: https://github.com/bdefore/protondb-data > reports > en yeni arşiv
"""
import collections
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo"
sys.path.insert(0, str(KOK / "python"))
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


yeni = o.kucult(o.indir(o.LISTE_ADRESI, 60))
assert len(yeni) > 500
(KOK / "oyun/hile-korumasi.json").write_text(f"[\n{satirlar(yeni)}\n]\n", "utf-8")
print(len(yeni), "oyunun hile koruması")
if len(sys.argv) > 1:
    protondb(sys.argv[1])
