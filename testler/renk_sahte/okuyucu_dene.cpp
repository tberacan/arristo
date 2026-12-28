// DiskTablosu ve RenkOkuyucu'nun KIO'suz denemesi.
// okuyucu_dene yol MOUNTINFO_DOSYASI YOL...   her yol için gerçek yolu ya da "-" yazar
// okuyucu_dene hiz YOL                        10000 okumanın süresini (ms) yazar
#include "renk_okuyucu.h"

#include <QElapsedTimer>
#include <QFile>

#include <cstdio>
#include <sys/stat.h>

int main(int argc, char **argv)
{
    if (argc < 3) {
        return 2;
    }
    if (QByteArray(argv[1]) == "hiz") {
        RenkOkuyucu o;
        QElapsedTimer t;
        t.start();
        for (int i = 0; i < 10000; ++i) {
            o.simge(argv[2]);
        }
        std::printf("%lld\n", static_cast<long long>(t.elapsed()));
        return 0;
    }
    QFile f(QFile::decodeName(argv[2]));
    if (!f.open(QIODevice::ReadOnly)) {
        return 2;
    }
    DiskTablosu d;
    d.oku(f.readAll());
    for (int i = 3; i < argc; ++i) {
        QByteArray gercek;
        struct stat s;
        std::puts(d.yerelYol(argv[i], &gercek, &s) ? gercek.constData() : "-");
    }
}
