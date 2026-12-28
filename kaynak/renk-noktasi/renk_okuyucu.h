// Dosyanın renk etiketini hızlı ve takılmadan okur. KIO'ya bağlı değildir, ayrıca denenebilir.
// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <QByteArray>
#include <QCache>
#include <QHash>
#include <QString>

#include <sys/types.h>
#include <time.h>

// Hangi yol hangi diskte? /proc/self/mountinfo'dan okur, diske hiç dokunmaz.
class DiskTablosu
{
public:
    DiskTablosu();
    ~DiskTablosu();
    DiskTablosu(const DiskTablosu &) = delete;
    DiskTablosu &operator=(const DiskTablosu &) = delete;

    void oku(const QByteArray &mountinfo);
    void tazele(); // disk takılıp çıkarıldıysa yeniden okur

    // Bağlantıları izleyip gerçek yolu bulur ve her adımda diski denetler.
    // Yerel olmayan bir diske (ağ, sshfs, autofs) varacaksa ona dokunmadan false döner.
    bool yerelYol(const QByteArray &yol, QByteArray *gercek, struct stat *bilgi) const;

private:
    QHash<QByteArray, bool> m_yerel; // bağlama noktası -> yerel mi
    int m_fd = -1;
};

class RenkOkuyucu
{
public:
    explicit RenkOkuyucu(int onbellek = 4096);

    // Etiket yoksa ya da okunamıyorsa boş döner. Dönen değer simge adıdır.
    QString simge(const QByteArray &yol);
    void unut(const QByteArray &yol);

    static QString etikettenSimge(const QByteArray &etiketler);

private:
    struct Kayit {
        dev_t dev;
        ino_t ino;
        timespec ctime;
        QString simge;
    };
    DiskTablosu m_diskler;
    QCache<QByteArray, Kayit> m_onbellek;
};
