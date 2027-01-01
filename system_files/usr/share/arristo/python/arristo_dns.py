"""Adres defteri (DNS) seçenekleri. Karşılama, Ayarlar ve yetkili yardımcı ortak kullanır."""
import subprocess
from collections import namedtuple
from pathlib import Path

Secenek = namedtuple("Secenek", "kimlik ad aciklama sunucular")
SECENEKLER = (
    Secenek("cloudflare", "Cloudflare", "Hızlı ve gizliliğe önem verir. Arristo'nun varsayılanı.",
            "1.1.1.1#cloudflare-dns.com 1.0.0.1#cloudflare-dns.com "
            "2606:4700:4700::1111#cloudflare-dns.com 2606:4700:4700::1001#cloudflare-dns.com"),
    Secenek("google", "Google", "Yaygın ve kararlı.",
            "8.8.8.8#dns.google 8.8.4.4#dns.google 2001:4860:4860::8888#dns.google 2001:4860:4860::8844#dns.google"),
    Secenek("quad9", "Quad9", "Bilinen zararlı siteleri engeller.",
            "9.9.9.9#dns.quad9.net 149.112.112.112#dns.quad9.net 2620:fe::fe#dns.quad9.net 2620:fe::9#dns.quad9.net"),
    Secenek("adguard", "AdGuard", "Reklam ve izleyicilerin çoğunu engeller. Bazı siteler bozulabilir.",
            "94.140.14.14#dns.adguard-dns.com 94.140.15.15#dns.adguard-dns.com "
            "2a10:50c0::ad1:ff#dns.adguard-dns.com 2a10:50c0::ad2:ff#dns.adguard-dns.com"),
    Secenek("otomatik", "İnternet sağlayıcım", "Modemin ne veriyorsa o kullanılır. İş ya da okul ağında bunu seç.", ""),
)
SECENEK = {s.kimlik: s for s in SECENEKLER}
VARSAYILAN = "cloudflare"
AYAR = Path("/etc/systemd/resolved.conf.d/50-arristo-dns.conf")  # sistemdeki aynı adlı dosyanın yerine geçer
YARDIMCI = "/usr/libexec/arristo-dns-yardimci"


def icerik(kimlik):
    s = SECENEK[kimlik]
    bas = f"# Arristo Ayarlar yazdı, elle değiştirme. Seçim: {kimlik}\n"
    return bas + (f"[Resolve]\nDNS={s.sunucular}\nDomains=~.\nDNSOverTLS=opportunistic\n" if s.sunucular else "")


def simdiki(ayar=AYAR):
    try:
        ilk = ayar.read_text(encoding="utf-8").split("\n", 1)[0]
    except OSError:
        return VARSAYILAN
    kimlik = ilk.rpartition("Seçim: ")[2].strip()
    return kimlik if kimlik in SECENEK else ""  # "": kullanıcı dosyayı kendisi yazmış


def sec(kimlik):
    """Değiştirir. Olmazsa kullanıcıya gösterilecek cümleyi, olduysa None döndürür."""
    try:
        kod = subprocess.run(["pkexec", YARDIMCI, kimlik], capture_output=True, timeout=60).returncode
    except (OSError, subprocess.SubprocessError):
        kod = 1
    if kod == 3:
        return f"{SECENEK[kimlik].ad} bu ağda yanıt vermedi, eski seçimin duruyor."
    return "DNS değiştirilemedi, biraz sonra tekrar dene." if kod else None
