"""Oyun açık mı? Steam, Heroic ve Lutris'ten açılan oyunları süreç listesinden tanır. Pencere kodu yoktur."""
import os
from pathlib import Path

KLASOR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "arristo"
DONUS = KLASOR / "oyun-donus"                # oyun bitince dönülecek mod
OTOMATIK_KAPALI = KLASOR / "oyun-otomatik-kapali"
GOSTERGE_KAPALI = KLASOR / "gosterge-kapali"
ORTAM = (b"HEROIC_APP_NAME=", b"LUTRIS_GAME_UUID=")


def isaretle(dosya, var):
    if var:
        KLASOR.mkdir(parents=True, exist_ok=True)
        dosya.touch()
    else:
        dosya.unlink(missing_ok=True)


def oyun_mu(ad, komut, ortam):
    """ad: sürecin kısa adı, komut: parametre listesi, ortam: ham ortam değişkenleri"""
    # Steam her oyunu "reaper SteamLaunch AppId=123 -- ..." ile başlatır, oyun kapanınca bu da kapanır
    if ad == "reaper":
        return b"SteamLaunch" in komut and any(k.startswith(b"AppId=") for k in komut)
    return any(o.startswith(ORTAM) for o in ortam.split(b"\0"))


class Tarayici:
    """Her süreci yalnız bir kez inceler, sonraki taramalar bu yüzden çok hafiftir."""

    def __init__(self, proc="/proc", uid=None):
        self.proc, self.uid, self.bilinen = Path(proc), os.getuid() if uid is None else uid, {}

    def tara(self):
        bulunan, simdi = [], {}
        for g in os.scandir(self.proc):
            if not g.name.isdigit():
                continue
            try:
                if g.stat().st_uid != self.uid:
                    continue
                stat = (self.proc / g.name / "stat").read_bytes()
                ad = stat[stat.index(b"(") + 1:stat.rindex(b")")].decode(errors="replace")
                basla = stat[stat.rindex(b")") + 2:].split()[19]
                # exec sonrası pid aynı kalır, ad değişir: o zaman yeniden bakılır
                anahtar = (g.name, basla, ad)
                if anahtar not in self.bilinen:
                    self.bilinen[anahtar] = oyun_mu(
                        ad, (self.proc / g.name / "cmdline").read_bytes().split(b"\0"),
                        (self.proc / g.name / "environ").read_bytes())
                simdi[anahtar] = self.bilinen[anahtar]
            except (OSError, ValueError, IndexError):
                continue
            if simdi[anahtar]:
                bulunan.append(int(g.name))
        self.bilinen = simdi
        return bulunan


# Oyun kapandıktan sonra da bir süre yaşayabilen yardımcılar. Yalnız bunlar kaldıysa oyun kapanmıştır.
YARDIMCI = {
    "reaper", "steam-launch-wr", "pressure-vessel", "pv-adverb", "srt-bwrap", "srt-logger", "bwrap", "bash", "sh", "env",
    "python", "python3", "proton", "umu-run", "wineserver", "wine", "wine64", "wine-preloader", "wine64-preloade", "start.exe",
    "services.exe", "winedevice.exe", "explorer.exe", "plugplay.exe", "svchost.exe", "rpcss.exe", "tabtip.exe", "steam.exe",
    "conhost.exe", "wineboot.exe", "xalia.exe", "iscriptevaluat", "crashpad_handle", "gamemoderun", "mangohud", "heroic",
    "legendary", "gogdl", "nile", "lutris-wrapper", "flatpak", "dbus-run-sessio", "xdg-dbus-proxy",
}


def yardimci_mi(ad):
    return ad.lower() in YARDIMCI or ad.startswith(("pressure-vessel", "python3.", "pv-", "srt-"))


def surecler(proc="/proc"):
    """{pid: (üst pid, ad)}. Zombiler sayılmaz."""
    sonuc = {}
    for g in os.scandir(proc):
        if g.name.isdigit():
            try:
                stat = (Path(proc) / g.name / "stat").read_bytes()
                kalan = stat[stat.rindex(b")") + 2:].split()
                if kalan[0] not in (b"Z", b"X"):
                    sonuc[int(g.name)] = (int(kalan[1]), stat[stat.index(b"(") + 1:stat.rindex(b")")].decode(errors="replace"))
            except (OSError, ValueError, IndexError):
                pass
    return sonuc


def oyun_penceresi_var(kokler, liste):
    """Oyunun kendisi (yardımcılar dışında bir süreç) çalışıyor mu? kokler: Tarayici'nin bulduğu süreçler."""
    kokler = set(kokler)
    for pid, (ust, ad) in liste.items():
        if yardimci_mi(ad):
            continue
        gorulen = set()
        while pid in liste and pid not in gorulen:
            if pid in kokler:
                return True
            gorulen.add(pid)
            pid = liste[pid][0]
    return False
