// Dolphin'de renk verilmiş dosya ve klasörlerin simgesine renkli nokta koyar.
// SPDX-License-Identifier: Apache-2.0
#include "renk_okuyucu.h"
#include "tek_sira.h"

#include <KOverlayIconPlugin>

#include <QDBusConnection>
#include <QFile>
#include <QStringList>
#include <QUrl>

class RenkNoktasi : public KOverlayIconPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.kde.overlayicon.arristo")

public:
    RenkNoktasi()
    {
        // arristo-etiket de, Dolphin'in kendisi ve Baloo da etiket değişince bu sinyali
        // gönderir. Ayrı bir sinyal uydurmak, Dolphin'den verilen etiketleri kaçırırdı.
        QDBusConnection::sessionBus().connect(QString(), QStringLiteral("/files"), QStringLiteral("org.kde"), QStringLiteral("changed"), this, SLOT(degisti(QStringList)));
        TekSira::kur();
    }

    QStringList getOverlays(const QUrl &adres) override
    {
        if (!adres.isLocalFile()) {
            return {};
        }
        const QString simge = m_okuyucu.simge(QFile::encodeName(adres.toLocalFile()));
        return simge.isEmpty() ? QStringList() : QStringList{simge};
    }

private Q_SLOTS:
    void degisti(const QStringList &yollar)
    {
        for (const QString &yol : yollar) {
            if (!yol.startsWith(QLatin1Char('/'))) {
                continue;
            }
            const QUrl adres = QUrl::fromLocalFile(yol);
            m_okuyucu.unut(QFile::encodeName(yol));
            // Renk kalktığında da haber ver: Dolphin boş listeyi kendiliğinden işlemiyor
            Q_EMIT overlaysChanged(adres, getOverlays(adres));
        }
    }

private:
    RenkOkuyucu m_okuyucu;
};

#include "renk_noktasi.moc"
