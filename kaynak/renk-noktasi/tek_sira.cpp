// Dolphin'in pencere başlığına görünmez bir işaret konur. /etc/xdg/breezerc içindeki kural yalnız bu işareti
// taşıyan pencerenin başlık çubuğunu gizler. Eklenti yüklenmezse işaret de olmaz, pencere eski başlığıyla açılır:
// düğmesiz pencere hiç ortaya çıkmaz. Sorulan küçük pencereler (Özellikler gibi) başlıklarını korur.
// SPDX-License-Identifier: Apache-2.0
#include "tek_sira.h"

#include <QAction>
#include <QApplication>
#include <QEvent>
#include <QIcon>
#include <QMainWindow>
#include <QMouseEvent>
#include <QPointer>
#include <QToolBar>

static constexpr char16_t ISARET = 0x2060;

static QToolBar *cubuk(QMainWindow *pencere)
{
    return pencere->findChild<QToolBar *>(QStringLiteral("mainToolBar"), Qt::FindDirectChildrenOnly);
}

static void buyut(QWidget *pencere)
{
    pencere->isMaximized() ? pencere->showNormal() : pencere->showMaximized();
}

static QAction *dugme(QMainWindow *pencere, const char *ad, const QString &yazi, const char *simge)
{
    const QString kimlik = QLatin1String("arristo_") + QLatin1String(ad);
    if (auto *var = pencere->findChild<QAction *>(kimlik, Qt::FindDirectChildrenOnly)) {
        return var;
    }
    auto *a = new QAction(QIcon::fromTheme(QLatin1String(simge)), yazi, pencere);
    a->setObjectName(kimlik);
    a->setPriority(QAction::LowPriority); // yalnız simge görünsün
    return a;
}

// Düğmeler hep en sağda durur: araç çubuğu yeniden kurulursa sona geri alınır
static void dugmeleriKoy(QMainWindow *pencere)
{
    QToolBar *c = cubuk(pencere);
    if (!c) {
        return;
    }
    const bool ilk = !pencere->findChild<QAction *>(QStringLiteral("arristo_kapat"), Qt::FindDirectChildrenOnly);
    QAction *kucult = dugme(pencere, "kucult", QStringLiteral("Küçült"), "window-minimize-symbolic");
    QAction *buyutme = dugme(pencere, "buyut", QStringLiteral("Büyüt"), "window-maximize-symbolic");
    QAction *kapat = dugme(pencere, "kapat", QStringLiteral("Kapat"), "window-close-symbolic");
    if (ilk) {
        QObject::connect(kucult, &QAction::triggered, pencere, &QWidget::showMinimized);
        QObject::connect(buyutme, &QAction::triggered, pencere, [pencere] {
            buyut(pencere);
        });
        QObject::connect(kapat, &QAction::triggered, pencere, &QWidget::close);
    }
    const QList<QAction *> simdiki = c->actions();
    if (!simdiki.endsWith(kapat) || !simdiki.contains(kucult)) {
        for (QAction *a : {kucult, buyutme, kapat}) {
            c->removeAction(a);
            c->addAction(a);
        }
    }
    c->setMovable(false);
    c->setContentsMargins(8, 6, 8, 6);
}

static void baslikIsaretle(QWidget *pencere)
{
    const QString b = pencere->windowTitle();
    if (!b.startsWith(QChar(ISARET))) {
        pencere->setWindowTitle(QChar(ISARET) + b);
    }
}

void TekSira::kur()
{
    static QPointer<TekSira> tek;
    auto *u = qobject_cast<QApplication *>(QCoreApplication::instance());
    if (tek || !u || QCoreApplication::applicationName() != QLatin1String("dolphin")) {
        return;
    }
    tek = new TekSira(u);
    u->installEventFilter(tek);
}

bool TekSira::eventFilter(QObject *nesne, QEvent *olay)
{
    switch (olay->type()) {
    case QEvent::Show:
    case QEvent::WindowTitleChange:
    case QEvent::WindowStateChange: {
        auto *p = qobject_cast<QMainWindow *>(nesne);
        if (!p || !p->isWindow() || !p->inherits("DolphinMainWindow") || !cubuk(p)) {
            break;
        }
        dugmeleriKoy(p);
        baslikIsaretle(p);
        if (auto *a = p->findChild<QAction *>(QStringLiteral("arristo_buyut"), Qt::FindDirectChildrenOnly)) {
            a->setIcon(QIcon::fromTheme(p->isMaximized() ? QStringLiteral("window-restore-symbolic") : QStringLiteral("window-maximize-symbolic")));
            a->setText(p->isMaximized() ? QStringLiteral("Önceki boyut") : QStringLiteral("Büyüt"));
        }
        break;
    }
    case QEvent::ActionAdded: {
        auto *c = qobject_cast<QToolBar *>(nesne);
        auto *p = c ? qobject_cast<QMainWindow *>(c->parentWidget()) : nullptr;
        if (p && p->isVisible() && c->objectName() == QLatin1String("mainToolBar") && p->inherits("DolphinMainWindow")) {
            QMetaObject::invokeMethod(p, [p] { dugmeleriKoy(p); }, Qt::QueuedConnection);
        }
        break;
    }
    case QEvent::MouseButtonDblClick: {
        // Boş yere çift tık: başlık çubuğundaki gibi büyütür. Tutup sürüklemeyi Breeze zaten yapıyor
        auto *c = qobject_cast<QToolBar *>(nesne);
        auto *f = static_cast<QMouseEvent *>(olay);
        if (c && c->objectName() == QLatin1String("mainToolBar") && c->window()->inherits("DolphinMainWindow") && f->button() == Qt::LeftButton
            && !c->childAt(f->position().toPoint())) {
            buyut(c->window());
            return true;
        }
        break;
    }
    default:
        break;
    }
    return false;
}
