// Eklentiyi Dolphin gibi yükleyip dener. Sisteme kurulmaz, sadece derlemede ve testlerde çalışır.
// Kullanım: arristo-renk-dene EKLENTI.so [--dinle MILISANIYE] [YOL...]
// SPDX-License-Identifier: Apache-2.0
#include <KOverlayIconPlugin>

#include <QCoreApplication>
#include <QFile>
#include <QPluginLoader>
#include <QTimer>
#include <QUrl>

#include <cstdio>

static void yaz(const char *ne, const QUrl &adres, const QStringList &simgeler)
{
    std::printf("%s\t%s\t%s\n", ne, simgeler.join(QLatin1Char(',')).toUtf8().constData(), QFile::encodeName(adres.toLocalFile()).constData());
    std::fflush(stdout);
}

int main(int argc, char **argv)
{
    QCoreApplication uygulama(argc, argv);
    QStringList arg = uygulama.arguments().mid(1);
    if (arg.isEmpty()) {
        std::fprintf(stderr, "Kullanım: arristo-renk-dene EKLENTI.so [--dinle MILISANIYE] [YOL...]\n");
        return 2;
    }
    QPluginLoader yukleyici(arg.takeFirst());
    auto *eklenti = qobject_cast<KOverlayIconPlugin *>(yukleyici.instance());
    if (!eklenti) {
        std::fprintf(stderr, "Eklenti yüklenemedi: %s\n", qPrintable(yukleyici.errorString()));
        return 1;
    }
    int sure = 0;
    if (arg.size() >= 2 && arg.first() == QLatin1String("--dinle")) {
        sure = arg.at(1).toInt();
        arg = arg.mid(2);
    }
    QObject::connect(eklenti, &KOverlayIconPlugin::overlaysChanged, &uygulama, [](const QUrl &a, const QStringList &s) {
        yaz("degisti", a, s);
    });
    for (const QString &yol : std::as_const(arg)) {
        const QUrl adres = QUrl::fromLocalFile(yol);
        yaz("simge", adres, eklenti->getOverlays(adres));
    }
    if (sure <= 0) {
        return 0;
    }
    std::puts("hazir");
    std::fflush(stdout);
    QTimer::singleShot(sure, &uygulama, &QCoreApplication::quit);
    return uygulama.exec();
}
