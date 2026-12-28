#!/bin/bash
# Türkçe: Bazzite'ın İngilizce yazıları ve Araçlar penceresi
set -euxo pipefail
CTX="${CTX:-/ctx}"

# GitHub'a tarayıcıdan yükleme çalıştırma iznini silebilir
chmod 0755 /usr/bin/arristo-araclar /usr/bin/arristo-kaldir
python3 "${CTX}/turkce/yama.py" /
python3 "${CTX}/turkce/ceviri_ekle.py" /

### KRunner, Portal'ın İngilizce işlerini arama sonuçlarına katmasın
# Paket kaldırılamazsa eklenti dosyasını silmek aynı işi görür
if rpm -q krunner-yafti; then
    rpm -e krunner-yafti || rm -f /usr/lib64/qt6/plugins/kf6/krunner/krunner-yafti.so
fi
[[ ! -e /usr/lib64/qt6/plugins/kf6/krunner/krunner-yafti.so ]]

### Giriş ekranı kullanıcının dilini izlesin
chmod 0755 /usr/libexec/arristo-dil
systemctl enable arristo-dil.service
[[ -f /usr/share/locale/tr/LC_MESSAGES/plasma_login.mo ]] || echo "UYARI: giriş ekranının Türkçe çevirisi yok"

### Araçlar penceresi
# PyYAML listeyi okumak için şart
python3 -c 'import yaml' || dnf5 install -y python3-pyyaml
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
[[ -x /usr/bin/ksshaskpass ]] || echo "UYARI: ksshaskpass yok, şifre isteyen araçlar çalışmaz"
[[ -x /usr/bin/ujust ]] || echo "UYARI: ujust yok, araçlar çalışmaz"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/share/arristo/python python3 - <<'PY'
import arristo_araclar as a
import arristo_kaldir  # noqa: F401
for yol in ("/usr/bin/arristo-araclar", "/usr/bin/arristo-kaldir"):
    with open(yol, encoding="utf-8") as f:
        compile(f.read(), yol, "exec")
gorunen = {x.kimlik for x in a.araclar(kosul=lambda _: True)}
for eksik in sorted(set(a.IZINLI) - gorunen):
    print("UYARI: Araçlar penceresinde görünmeyecek, Bazzite değiştirmiş olabilir:", eksik)
assert len(gorunen) >= 10, "Araçlar penceresi neredeyse boş"
PY

### Kalan İngilizce yazılar derleme kaydında "TARAMA" diye aranabilir
if [[ -f "${CTX}/turkce/tarama.py" ]]; then
    python3 "${CTX}/turkce/tarama.py" / | sed 's/^/TARAMA: /' || true
fi
