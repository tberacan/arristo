"""Kulaklık ölçümünün hesap kısmı: kulaklık kapalıyken mikrofon Linux'ta da tam sıfır mı veriyor?

Ses dosyaya yazılmaz, hiçbir yere gönderilmez. Yalnızca sayılar tutulur."""
import array
import json
import subprocess
import time

ALICI = ("17ef", "a093")  # Lenovo Legion H410 alıcısı
# (başlık, ne yapılacağı, beklenen: True sinyal, False tam sıfır)
ADIMLAR = (
    ("Kulaklığı aç", "Kulaklığı aç, mikrofonu açık olsun. Başına tak, ölçüm sürerken bir şeyler söyle.", True),
    ("Mikrofonu sessize al", "Kulaklığın üstündeki düğmeyle mikrofonu sessize al. Konuşmaya devam edebilirsin.", False),
    ("Sesini geri aç", "Aynı düğmeyle mikrofonu yeniden aç ve konuş.", True),
    ("Kulaklığı kapat", "Kulaklığı güç düğmesinden tamamen kapat. Alıcı takılı kalsın.", False),
)
ISINMA = 1.0  # akış açılırken gelen ilk veriler sayılmaz
SURE = 5.0


def mikrofonlar(cikti=None):
    """Gerçek mikrofonlar, H410 en başta."""
    if cikti is None:
        cikti = subprocess.run(["pactl", "-f", "json", "list", "sources"], capture_output=True, text=True,
                               timeout=10, check=True, env={"LC_ALL": "C", "PATH": "/usr/bin"} | _ortam()).stdout
    liste = []
    for k in json.loads(cikti):
        o = k.get("properties", {})
        if o.get("device.class") == "monitor" or k["name"].endswith(".monitor"):
            continue
        usb = tuple(str(o.get(f"device.{a}.id", "")).lower().removeprefix("0x") for a in ("vendor", "product"))
        liste.append({"ad": k["name"], "aciklama": k.get("description") or k["name"], "usb": usb,
                      "bicim": k.get("sample_specification", ""), "h410": usb == ALICI})
    return sorted(liste, key=lambda m: not m["h410"])


def _ortam():
    import os
    return {a: d for a, d in os.environ.items() if a in ("XDG_RUNTIME_DIR", "HOME", "DBUS_SESSION_BUS_ADDRESS")}


def say(parca):
    """float32 veri: (örnek sayısı, sıfır olmayanlar, en yüksek değer). -0.0 sıfırdır."""
    d = array.array("f")
    d.frombytes(parca[:len(parca) // 4 * 4])
    dolu = [abs(x) for x in d if x != 0.0]
    return len(d), len(dolu), max(dolu, default=0.0)


def olc(ad, sure=SURE, isinma=ISINMA, ilerleme=lambda _oran: None):
    """Mikrofonu dinler, 50 ms'lik dilimlerin kaçında sinyal olduğunu sayar."""
    s = subprocess.Popen(["parec", "-d", ad, "--raw", "--format=float32le", "--rate=48000", "--channels=1",
                          "--latency-msec=50", "--client-name=Arristo ölçümü"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ornek = dolu = dilim = dolu_dilim = 0
    tepe, ilk = 0.0, None
    basla = time.monotonic()
    try:
        while (gecen := time.monotonic() - basla) < sure + isinma:
            parca = s.stdout.read(48000 // 20 * 4)
            if not parca:
                break
            ilerleme(min(1.0, gecen / (sure + isinma)))
            if ilk is None:
                ilk = gecen
            if gecen < isinma:
                continue
            n, d, t = say(parca)
            ornek, dolu, tepe = ornek + n, dolu + d, max(tepe, t)
            dilim, dolu_dilim = dilim + 1, dolu_dilim + (d > 0)
    finally:
        s.kill()
        s.wait()
        s.stdout.close()
    return {"ornek": ornek, "dolu": dolu, "tepe": tepe, "dilim": dilim, "dolu_dilim": dolu_dilim}


def uygun_mu(sonuc, beklenen):
    """Beklenen True: hemen her dilimde sinyal. False: tek bir sıfır olmayan örnek bile yok."""
    if not sonuc["dilim"]:
        return False
    return sonuc["dolu_dilim"] / sonuc["dilim"] >= .9 if beklenen else sonuc["dolu"] == 0


def hukum(sonuclar):
    """(kısa sonuç, açıklama)"""
    if any(not s["dilim"] for s in sonuclar):
        return "Mikrofondan veri gelmedi", "Alıcı takılı mı, başka bir program mikrofonu kilitlemiş mi, bak ve yeniden dene."
    tutan = [uygun_mu(s, a[2]) for s, a in zip(sonuclar, ADIMLAR)]
    if all(tutan):
        return "Yöntem burada da çalışıyor", "Kapalı ve sessiz kulaklık tam sıfır veriyor, açık kulaklık vermiyor."
    if tutan[0] and tutan[2] and all(s["tepe"] < min(sonuclar[0]["tepe"], sonuclar[2]["tepe"]) / 50
                                     for s in (sonuclar[1], sonuclar[3])):
        return "Tam sıfır değil ama ayırt ediliyor", "Eşik değeriyle çalışabilir. Sayılara bakılacak."
    return "Beklenen gibi çıkmadı", "Adımlar doğru yapıldıysa başka bir yol bulmamız gerekiyor."


def rapor(mik, sonuclar):
    satir = [f"Mikrofon: {mik['aciklama']}", f"USB: {':'.join(mik['usb'])}  Biçim: {mik['bicim']}"]
    for s, a in zip(sonuclar, ADIMLAR):
        satir.append(f"{'✓' if uygun_mu(s, a[2]) else '✗'} {a[0]}: {s['dolu_dilim']}/{s['dilim']} dilimde sinyal, "
                     f"{s['dolu']}/{s['ornek']} örnek, tepe {s['tepe']:.6f}")
    return "\n".join(satir)
