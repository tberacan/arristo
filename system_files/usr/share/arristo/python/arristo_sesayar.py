"""Ses Geçişi'nin ayar dosyası ve açma kapama. Hizmet, Ayarlar sayfası ve karşılama ekranı ortak kullanır."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

KLASOR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "arristo"
DOSYA = KLASOR / "ses-gecisi.json"
ACIK = KLASOR / "ses-gecisi-acik"  # bu dosya varsa hizmet oturumla birlikte başlar
HIZMET = "arristo-ses-gecisi.service"
OB_AD, OB_YOL = "org.arristo.SesGecisi", "/org/arristo/SesGecisi"

VARSAYILAN = {
    "kulaklik": "",            # cihazın kalıcı kimliği (arristo_ses.Cihaz.anahtar)
    "kulaklik_adi": "",
    "ekran": "",
    "ekran_adi": "",
    "otomatik": True,
    "ekranda_mikrofon_kapali": False,
    "geri_sayim": 60,
    "gosterge": True,
    "simge": True,             # üst çubukta simge
}
SURELER = (15, 30, 60, 90, 120)


def duzelt(veri):
    """Elle bozulmuş ya da eski dosyadan yalnız geçerli değerler alınır."""
    ayar = dict(VARSAYILAN)
    for ad, varsayilan in VARSAYILAN.items():
        if isinstance(veri, dict) and type(veri.get(ad)) is type(varsayilan):
            ayar[ad] = veri[ad]
    if ayar["geri_sayim"] not in SURELER:
        ayar["geri_sayim"] = 60
    return ayar


def oku():
    try:
        return duzelt(json.loads(DOSYA.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return dict(VARSAYILAN)


def yaz(ayar):
    KLASOR.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=KLASOR, prefix=".ses-gecisi")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(ayar, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(gecici, DOSYA)
    except OSError:
        Path(gecici).unlink(missing_ok=True)
        raise


def acik_mi():
    return ACIK.exists()


def ac(acik):
    """Açar ya da kapatır. Hizmet başlatılamazsa hata verir."""
    KLASOR.mkdir(parents=True, exist_ok=True)
    if acik:
        ACIK.touch()
    else:
        ACIK.unlink(missing_ok=True)
    subprocess.run(["systemctl", "--user", "restart" if acik else "stop", HIZMET], check=True, timeout=20,
                   capture_output=True)
