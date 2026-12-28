#!/bin/bash
# Program Kur: indirilen dosyayı sürükle bırak ile kurma
set -euxo pipefail
MIMEAPPS="${MIMEAPPS:-/etc/xdg/mimeapps.list}"
UYG=org.arristo.Kurucu.desktop

chmod 0755 /usr/bin/arristo-kurucu /usr/libexec/arristo-indirme-izleyici

### Gereken paketler
# squashfs-tools: AppImage'ın adını ve simgesini, onu çalıştırmadan okumak için
dnf5 install -y squashfs-tools desktop-file-utils shared-mime-info python3-gobject-base
# Eski AppImage'lar libfuse.so.2 ve fusermount ister. Fedora Atomic bunları çıkardı,
# Bazzite yalnız fuse-libs'i geri ekliyor. fuse paketi yoksa fuse3'ünkü aynı işi görür.
ldconfig -p | grep -F 'libfuse.so.2' || dnf5 install -y fuse-libs
if ! command -v fusermount; then
    dnf5 install -y fuse || ln -s fusermount3 /usr/bin/fusermount
fi

### Dosya türleri: çift tıklanınca bizim pencere açılsın
# Var olan dosyayı ezmeden, yalnız bu türlerin satırlarını değiştirir. Arşivler (zip, tar)
# Ark'ta kalır, "Birlikte aç" ile yine bize gelebilir.
python3 - "${MIMEAPPS}" "${UYG}" <<'PY'
import pathlib, sys
yol, uyg = pathlib.Path(sys.argv[1]), sys.argv[2]
turler = """application/vnd.appimage application/x-iso9660-appimage application/x-appimage
application/vnd.flatpak application/vnd.flatpak.ref
application/vnd.microsoft.portable-executable application/x-ms-dos-executable
application/x-msdownload application/x-msi application/x-ms-installer
application/vnd.debian.binary-package application/x-deb application/x-debian-package
application/x-rpm application/x-redhat-package-manager application/x-arristo-run""".split()
satirlar = yol.read_text().splitlines() if yol.exists() else []
baslik, sonuc, eklendi = "", [], False
bizim = [f"{t}={uyg}" for t in turler]
for s in satirlar:
    if s.strip().startswith("["):
        baslik = s.strip()
    if baslik == "[Default Applications]" and s.split("=")[0].strip() in turler:
        continue
    sonuc.append(s)
    if s.strip() == "[Default Applications]" and not eklendi:
        sonuc += bizim
        eklendi = True
if not eklendi:
    sonuc += ["[Default Applications]", *bizim]
yol.parent.mkdir(parents=True, exist_ok=True)
yol.write_text("\n".join(sonuc) + "\n")
PY
# AppImage "çalıştırılabilir dosya" sayıldığı için KDE bizim pencereyi atlayıp dosyayı doğrudan
# çalıştırmak istiyor. Bu bağı kaldırınca çift tıklama Program Kur'a gelir.
python3 - /usr/share/mime/packages/freedesktop.org.xml <<'PY'
import pathlib, re, sys
yol = pathlib.Path(sys.argv[1])
s = yol.read_text()
for tur in ("application/vnd.appimage", "application/x-iso9660-appimage"):
    def ayikla(m):
        return re.sub(r'\s*<sub-class-of type="application/x-executable"\s*/>', "", m.group(0))
    s, n = re.subn(rf'<mime-type type="{re.escape(tur)}">.*?</mime-type>', ayikla, s, flags=re.S)
    print(f"{tur}: {n} tanım")
yol.write_text(s)
PY
update-mime-database /usr/share/mime
update-desktop-database /usr/share/applications
gtk-update-icon-cache -f /usr/share/icons/hicolor || true

### İndirme bildirimi her kullanıcıda açık gelsin
systemctl --global enable arristo-indirme.service

### Kontrol: bir şey eksikse derleme burada dursun
desktop-file-validate "/usr/share/applications/${UYG}"
grep -qx "application/vnd.appimage=${UYG}" "${MIMEAPPS}"
grep -qx "application/vnd.flatpak.ref=${UYG}" "${MIMEAPPS}"
ldconfig -p | grep -F 'libfuse.so.2'
command -v fusermount
command -v unsquashfs
command -v flatpak
command -v umu-run
[[ -L /etc/systemd/user/graphical-session.target.wants/arristo-indirme.service ]]
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/share/arristo/python python3 -c "import arristo_kurulum"
for f in /usr/bin/arristo-kurucu /usr/libexec/arristo-indirme-izleyici; do
    python3 -c 'import ast, sys; ast.parse(open(sys.argv[1]).read())' "$f"
done
command -v bazaar || echo "UYARI: bazaar bulunamadı, mağaza araması çalışmaz"
python3 -c 'import icoextract' || echo "UYARI: icoextract yok, Windows programları genel simgeyle görünür"
