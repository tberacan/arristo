// SPDX-License-Identifier: Apache-2.0
#include "renk_okuyucu.h"

#include <QFile>
#include <QList>

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <sys/stat.h>
#include <sys/xattr.h>
#include <unistd.h>

namespace
{
constexpr char ETIKET[] = "user.xdg.tags";
constexpr int EN_FAZLA_BAGLANTI = 16;

// İzin listesi: burada olmayan her şey (nfs, cifs, fuse.sshfs, autofs...) cevap
// vermeyip Dolphin'i dondurabilir, onlara hiç bakmayız.
bool yerelTur(const QByteArray &tur)
{
    static const QList<QByteArray> turler = {
        "btrfs", "ext2", "ext3", "ext4", "xfs", "f2fs", "bcachefs", "zfs", "jfs", "tmpfs", "ramfs", "overlay",
        "composefs", "erofs", "squashfs", "ntfs", "ntfs3", "fuseblk", "vfat", "exfat", "udf", "iso9660",
    };
    return turler.contains(tur);
}

// mountinfo boşluk gibi karakterleri \040 biçiminde yazar
QByteArray kacisCoz(const QByteArray &s)
{
    QByteArray sonuc;
    sonuc.reserve(s.size());
    const auto rakam = [&s](qsizetype i) {
        return i < s.size() && s[i] >= '0' && s[i] <= '7';
    };
    for (qsizetype i = 0; i < s.size(); ++i) {
        if (s[i] == '\\' && rakam(i + 1) && rakam(i + 2) && rakam(i + 3)) {
            sonuc += char((s[i + 1] - '0') * 64 + (s[i + 2] - '0') * 8 + (s[i + 3] - '0'));
            i += 3;
        } else {
            sonuc += s[i];
        }
    }
    return sonuc;
}

// arristo-etiket klasörün simgesini de boyar ve o simgede zaten bir nokta vardır.
// İkinci bir nokta koymamak için .directory dosyasına bakılır (sadece renkli klasörlerde).
bool simgesiBoyali(const QByteArray &klasor)
{
    const int fd = ::open((klasor + "/.directory").constData(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0) {
        return false;
    }
    struct stat s;
    QByteArray metin(8192, Qt::Uninitialized);
    const ssize_t n = ::fstat(fd, &s) == 0 && S_ISREG(s.st_mode) ? ::read(fd, metin.data(), metin.size()) : 0;
    ::close(fd);
    metin.truncate(qMax<ssize_t>(n, 0));
    return metin.contains("\nX-Arristo-Renk=") && metin.contains("\nIcon=folder-");
}
}

DiskTablosu::DiskTablosu()
    : m_fd(::open("/proc/self/mountinfo", O_RDONLY | O_CLOEXEC))
{
    QFile f(QStringLiteral("/proc/self/mountinfo"));
    if (f.open(QIODevice::ReadOnly)) {
        oku(f.readAll());
    }
}

DiskTablosu::~DiskTablosu()
{
    if (m_fd >= 0) {
        ::close(m_fd);
    }
}

void DiskTablosu::oku(const QByteArray &mountinfo)
{
    m_yerel.clear();
    const auto satirlar = mountinfo.split('\n');
    for (const QByteArray &satir : satirlar) {
        const qsizetype ayrac = satir.indexOf(" - ");
        if (ayrac < 0) {
            continue;
        }
        const auto sol = satir.left(ayrac).split(' ');
        const auto sag = satir.mid(ayrac + 3).split(' ');
        if (sol.size() > 4) {
            // Aynı yere iki kez bağlanmışsa en son bağlanan görünür
            m_yerel.insert(kacisCoz(sol[4]), yerelTur(sag[0]));
        }
    }
}

void DiskTablosu::tazele()
{
    // Çekirdek, bağlamalar değişince bu dosyada POLLERR/POLLPRI verir; beklemeden sorulur
    pollfd p{m_fd, POLLPRI, 0};
    if (m_fd < 0 || ::poll(&p, 1, 0) <= 0 || !(p.revents & (POLLERR | POLLPRI))) {
        return;
    }
    QFile f(QStringLiteral("/proc/self/mountinfo"));
    if (f.open(QIODevice::ReadOnly)) {
        oku(f.readAll());
    }
}

bool DiskTablosu::yerelYol(const QByteArray &yol, QByteArray *gercek, struct stat *bilgi) const
{
    if (!yol.startsWith('/') || yol.contains('\0')) {
        return false;
    }
    const bool kokYerel = m_yerel.value("/", false);
    bool yerel = kokYerel;
    int baglanti = 0;
    QByteArray simdi; // kök için boş
    QList<QByteArray> kalan = yol.split('/');
    if (!yerel || ::lstat("/", bilgi) != 0) {
        return false;
    }
    while (!kalan.isEmpty()) {
        const QByteArray parca = kalan.takeFirst();
        if (parca.isEmpty() || parca == ".") {
            continue;
        }
        if (parca == "..") {
            // Bağlantı hedeflerinde seyrek görülür: üst klasörden yeniden başla
            const QByteArray ust = simdi.left(qMax<qsizetype>(simdi.lastIndexOf('/'), 0));
            if (++baglanti > EN_FAZLA_BAGLANTI) {
                return false;
            }
            kalan = ust.split('/') + kalan;
            simdi.clear();
            yerel = kokYerel;
            if (::lstat("/", bilgi) != 0) {
                return false;
            }
            continue;
        }
        const QByteArray sonraki = simdi + '/' + parca;
        const auto disk = m_yerel.constFind(sonraki);
        if (disk != m_yerel.constEnd()) {
            yerel = *disk;
        }
        if (!yerel || ::lstat(sonraki.constData(), bilgi) != 0) {
            return false;
        }
        if (!S_ISLNK(bilgi->st_mode)) {
            simdi = sonraki;
            continue;
        }
        char hedef[PATH_MAX];
        const ssize_t n = ::readlink(sonraki.constData(), hedef, sizeof hedef);
        if (n <= 0 || n >= ssize_t(sizeof hedef) || ++baglanti > EN_FAZLA_BAGLANTI) {
            return false;
        }
        const QByteArray h(hedef, n);
        // Göreli hedef, bağlantının durduğu klasörden devam eder
        kalan = (h.startsWith('/') ? h : simdi + '/' + h).split('/') + kalan;
        simdi.clear();
        yerel = kokYerel;
        if (::lstat("/", bilgi) != 0) {
            return false;
        }
    }
    *gercek = simdi.isEmpty() ? QByteArray("/") : simdi;
    return true;
}

RenkOkuyucu::RenkOkuyucu(int onbellek)
    : m_onbellek(onbellek)
{
}

void RenkOkuyucu::unut(const QByteArray &yol)
{
    m_onbellek.remove(yol);
}

QString RenkOkuyucu::etikettenSimge(const QByteArray &etiketler)
{
    // arristo_dosya.py içindeki RENKLER ile aynı olmalı, testler/test_renk.py denetler
    static const QHash<QByteArray, QString> simgeler = {
        {"Kırmızı", QStringLiteral("arristo-renk-kirmizi-nokta")},
        {"Turuncu", QStringLiteral("arristo-renk-turuncu-nokta")},
        {"Sarı", QStringLiteral("arristo-renk-sari-nokta")},
        {"Yeşil", QStringLiteral("arristo-renk-yesil-nokta")},
        {"Mavi", QStringLiteral("arristo-renk-mavi-nokta")},
        {"Mor", QStringLiteral("arristo-renk-mor-nokta")},
        {"Gri", QStringLiteral("arristo-renk-gri-nokta")},
    };
    const auto liste = etiketler.split(',');
    for (const QByteArray &etiket : liste) {
        const auto i = simgeler.constFind(etiket.trimmed());
        if (i != simgeler.constEnd()) {
            return *i;
        }
    }
    return {};
}

QString RenkOkuyucu::simge(const QByteArray &yol)
{
    m_diskler.tazele();
    QByteArray gercek;
    struct stat s;
    if (!m_diskler.yerelYol(yol, &gercek, &s)) {
        m_onbellek.remove(yol);
        return {};
    }
    if (const Kayit *k = m_onbellek.object(yol)) {
        if (k->dev == s.st_dev && k->ino == s.st_ino && k->ctime.tv_sec == s.st_ctim.tv_sec
            && k->ctime.tv_nsec == s.st_ctim.tv_nsec) {
            return k->simge;
        }
    }
    QByteArray deger(512, Qt::Uninitialized);
    ssize_t n = ::lgetxattr(gercek.constData(), ETIKET, deger.data(), deger.size());
    if (n < 0 && errno == ERANGE) {
        deger.resize(65536); // çekirdeğin izin verdiği en büyük boy
        n = ::lgetxattr(gercek.constData(), ETIKET, deger.data(), deger.size());
    }
    QString sonuc = n > 0 ? etikettenSimge(deger.left(n)) : QString();
    // Boya değişince klasörün ctime'ı da değişir, önbellek bu yüzden eskimez
    if (!sonuc.isEmpty() && S_ISDIR(s.st_mode) && simgesiBoyali(gercek)) {
        sonuc.clear();
    }
    m_onbellek.insert(yol, new Kayit{s.st_dev, s.st_ino, s.st_ctim, sonuc});
    return sonuc;
}
