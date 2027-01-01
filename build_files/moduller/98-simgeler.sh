#!/bin/bash
# Dosya türü simgeleri: Breeze'in bildiği her tür adı bizim çizimlerimizden birine bağlanır.
# Bağlanmazsa KDE önce tam adı Breeze'de bulur ve karışık görünür. Programlar sistem simgelerini /usr/share'den okur.
set -euo pipefail
KOK="${KOK:-}"
python3 - "${KOK}/usr/share/icons" <<'PY'
import os
import re
import sys
from pathlib import Path

SIMGE = Path(sys.argv[1])
# Sıra önemli: ilk tutan kazanır
KURAL = (
    (r"^audio-|^audiobook", "audio-x-generic"), (r"^video-|flash-video|realmedia|matroska|x-subrip|x-srt", "video-x-generic"),
    (r"(7z|zip|rar|gzip|tar$|tarz|compress|bzip|xz|lzma|lha|lzop|zstd|x-ace|x-arc|x-arj|x-ar$|cpio|archive|x-deb|debian|x-rpm|source-rpm|flatpak|snap$|package|xpinstall|x-jar|android)", "package-x-generic"),
    (r"(ms-dos-executable|msdownload|portable-executable|x-msi|ms-shortcut|appimage$|x-executable$|x-desktop)", "application-x-ms-dos-executable"),
    (r"(iso|cd-image|diskimage|qemu-disk|vdi-disk|disk-image|k3b|x-cue|ms-wim|squashfs|-rom$)", "application-x-cd-image"),
    (r"(spreadsheet|ms-excel|sun.xml.calc|stardivision.calc|gnumeric|\.xls|\.xlt|text-csv|applix-spreadsheet|quattropro)", "x-office-spreadsheet"),
    (r"(presentation|powerpoint|impress|\.ppt|\.pot)", "x-office-presentation"),
    (r"(opendocument\.text|wordprocessing|ms-word|msword|writer|x-office-document|\.doc|\.dot|abiword|kword|wordperfect|application-rtf|text-rtf|epub|fictionbook)", "x-office-document"),
    (r"(application-pdf|postscript|djvu|bzdvi|gzdvi|x-dvi)", "application-pdf"),
    (r"(opendocument\.(graphics|image|draw)|sun.xml.draw|stardivision.draw|^image|x-krita|illustrator|x-wmf)", "image-x-generic"),
    (r"(script|json|xml|toml|sql|perl|php|ruby|python|java|x-awk|x-m4|text-css|text-html|text-x-(c|h|lua|go|rust|makefile|cmake|patch|qml|moc|java|sass|scss|tcl|haskell|kotlin|csharp|objc|pascal|nfo)|x-theme|x-designer|godot|gdscript)", "text-x-script"),
    (r"^text-|^unknown$|octet-stream|zerosize|x-trash|partial-download|mimearchive|xliff|troff|x-generic$", "text-x-generic"),
)
adlar = {p.stem for tema in ("breeze", "breeze-dark") for b in ("16", "22", "32", "48", "64")
         for p in (SIMGE / tema / "mimetypes" / b).glob("*.svg")}
adlar |= {"application-vnd.microsoft.portable-executable", "application-x-msdownload", "application-x-msi", "image-jpeg", "image-png",
          "image-webp", "image-avif", "image-heif", "video-mp4", "video-x-matroska", "video-webm", "audio-mpeg", "audio-flac", "text-plain"}
for tema in ("Arristo", "ArristoEco", "ArristoSneak", "ArristoOyun"):
    sayi = 0
    for yer in ("scalable", "kucuk"):
        klasor = SIMGE / tema / yer / "mimetypes"
        for ad in adlar:
            hedef = next((h for d, h in KURAL if re.search(d, ad)), None)
            if hedef and not ad.startswith("inode-") and not (klasor / f"{ad}.svg").exists():
                assert (klasor / f"{hedef}.svg").is_file(), hedef
                os.symlink(f"{hedef}.svg", klasor / f"{ad}.svg")
                sayi += 1
    print("Dosya türü simgesi:", tema, sayi)
    assert sayi > 50
PY
for t in Arristo ArristoEco ArristoSneak ArristoOyun; do
    gtk-update-icon-cache -f "${KOK}/usr/share/icons/${t}" || true
done
