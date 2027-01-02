"""Fortnite hazırlığı: yeni Easy Anti-Cheat'in (Linux v2) istediklerini denetler.

Denetimi Bazzite'ın kendi aracı yapar (`ujust check-anticheat`), burada çıktısı Türkçeye çevrilir ve
sıradaki adım seçilir. Sıra önemlidir: anahtar tanıtılmadan Secure Boot açılırsa sistem açılmaz,
Secure Boot kapalıyken çekirdek kilitlenirse NVIDIA sürücüsü yüklenmez.
"""
import re
import subprocess

DENETLE = ["ujust", "check-anticheat"]
AYARLA = ["ujust", "check-anticheat", "--set-kargs"]
GERI_AL = ["ujust", "check-anticheat", "--unset-kargs"]
ANAHTAR = "ujust enroll-secure-boot-key"
ANAHTAR_DOSYALARI = ("/etc/pki/akmods/certs/akmods-ublue.der", "/usr/share/ublue-os/sb_pubkey.der")

# Bazzite'taki ad -> (Türkçe ad, geçemezse ne yapılacağı, kim yapar)
MADDELER = {
    "Supported hardware": ("Desteklenen cihaz", "Bu cihazın BIOS'u Secure Boot'u tam desteklemiyor. Açma, sistem açılmayabilir.", "yok"),
    "Secure Boot enabled": ("Secure Boot", "BIOS'tan açılacak", "bios"),
    "Only well-known Machine Owner Keys": ("Yalnız bilinen anahtarlar", "Bilgisayarda Epic'in tanımadığı bir anahtar kayıtlı", "elle"),
    "TPM 2.0": ("TPM 2.0", "BIOS'tan açılacak. Adı fTPM, PTT ya da Security Device olabilir", "bios"),
    "Measured boot": ("Ölçümlü açılış", "TPM açılınca çoğu bilgisayarda kendiliğinden gelir", "bios"),
    "Signed kernel": ("İmzalı çekirdek", "Arristo'nun çekirdeği tanınmadı", "elle"),
    "Signed kernel modules": ("İmzalı sürücüler", "Secure Boot açılınca yeniden bakılır", "sonra"),
    "IOMMU enabled, passthrough disabled": ("IOMMU", "", "karisik"),
    "Kernel lockdown integrity mode": ("Çekirdek kilidi", "Arristo ayarlayacak", "ayar"),
    "Kexec disabled": ("Kexec kapalı", "Arristo ayarlayacak", "ayar"),
    "BPF LSM active": ("BPF koruması", "Arristo ayarlayacak", "ayar"),
}


def coz(metin):
    """Çıktıdan [(kimlik, durum, açıklama)]. durum: PASS, FAIL, SKIP"""
    metin = re.sub(r"\x1b\[[0-9;]*[A-Za-z]|\x1b\(B", "", metin)
    sonuc = []
    for satir in metin.splitlines():
        if m := re.match(r"\[(PASS|FAIL|SKIP)\]\s+(.+?)\s*$", satir):
            sonuc.append([m[2], m[1], ""])
        elif sonuc and satir.startswith("       "):
            sonuc[-1][2] += satir.strip() + " "
    return [tuple(x) for x in sonuc if x[0] in MADDELER]


def satirlar(maddeler):
    """[(ad, açıklama, geçti mi)]. Geçti mi None: henüz bakılamaz."""
    sonuc = []
    for kimlik, durum, ham in maddeler:
        ad, ne, _kim = MADDELER[kimlik]
        if kimlik == "IOMMU enabled, passthrough disabled":
            ne = "BIOS'tan açılacak: IOMMU, AMD-Vi ya da VT-d" if "BIOS" in ham else "Arristo ayarlayacak"
        if "Couldn't read" in ham:   # Secure Boot kapalıyken anahtarlar okunamaz, bu bir hata değil
            ne, durum = "Secure Boot açılınca yeniden bakılır", "SKIP"
        sonuc.append((ad, "" if durum == "PASS" else ne, {"PASS": True, "FAIL": False, "SKIP": None}[durum]))
    return sonuc


def siradaki(maddeler, anahtar_var):
    """Yapılacak tek adım: anahtar, bios, ayar, hazir, elle, yok"""
    durum = {k: (d, ham) for k, d, ham in maddeler}
    kalan = {k for k, (d, _h) in durum.items() if d != "PASS"}
    if not durum or "Supported hardware" in kalan:
        return "yok"
    if "Secure Boot enabled" in kalan:
        return "bios" if anahtar_var else "anahtar"
    if kalan & {"TPM 2.0", "Measured boot"} or "BIOS" in durum.get("IOMMU enabled, passthrough disabled", ("", ""))[1]:
        return "bios"
    if kalan & {"Only well-known Machine Owner Keys", "Signed kernel", "Signed kernel modules"}:
        return "elle"
    return "ayar" if kalan else "hazir"


def anahtar_tanitildi():
    """Bazzite'ın sürücü anahtarı BIOS'a tanıtılmış mı?"""
    for yol in ANAHTAR_DOSYALARI:
        try:
            s = subprocess.run(["mokutil", "--test-key", yol], capture_output=True, text=True, timeout=15, env={"PATH": "/usr/bin:/usr/sbin", "LC_ALL": "C"})
        except (OSError, subprocess.SubprocessError):
            return False
        if "already enrolled" in s.stdout + s.stderr:
            return True
    return False


def kos(komut, girdi=""):
    """(kod, çıktı)"""
    try:
        s = subprocess.run(komut, input=girdi, capture_output=True, text=True, timeout=600)
        return s.returncode, s.stdout + s.stderr
    except (OSError, subprocess.SubprocessError) as h:
        return 1, str(h)
