#!/usr/bin/env python3
"""Hile koruması listesinin sistemle gelen kopyasını yeniler (kaynak: Are We Anti-Cheat Yet, MIT).

    python3 araclar/oyun_listesi.py
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo"
sys.path.insert(0, str(KOK / "python"))
import arristo_oyunum as o  # noqa: E402

yeni = o.kucult(o.indir(o.LISTE_ADRESI, 60))
assert len(yeni) > 500
(KOK / "oyun/hile-korumasi.json").write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in yeni) + "\n]\n", "utf-8")
print(len(yeni), "oyun")
