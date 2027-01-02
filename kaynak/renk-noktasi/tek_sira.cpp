// Dolphin'in pencere başlığına görünmez bir işaret konur. /etc/xdg/breezerc içindeki kural yalnız bu işareti
// taşıyan pencerenin başlık çubuğunu gizler. Eklenti yüklenmezse işaret de olmaz, pencere eski başlığıyla açılır:
// düğmesiz pencere hiç ortaya çıkmaz. Sorulan küçük pencereler (Özellikler gibi) başlıklarını korur.
// SPDX-License-Identifier: Apache-2.0
#include "tek_sira.h"

#include <QAction>
#include <QApplication>
#include <QEvent>
#include <QHBoxLayout>
#include <QIcon>
#include <QMainWindow>
#include <QMouseEvent>
#include <QPointer>
#include <QScreen>
#include <QToolBar>
#include <QToolButton>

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

// Düğmeler çubuğun sağ ucuna sabitlenir, çubuğun kendi düzeni onlara ayrılan yere girmez.
// Çubuğa eylem olarak eklenselerdi dar pencerede "»" menüsüne düşerlerdi.
static void yerlestir(QToolBar *ana)
{
    if (auto *k = ana->findChild<QWidget *>(QStringLiteral("arristoPencere"), Qt::FindDirectChildrenOnly)) {
        const int en = k->sizeHint().width();
        // Çubuğun kendi düğmeleriyle aynı hizada dursun
        const QWidget *es = nullptr;
        for (auto *t : ana->findChildren<QToolButton *>(Qt::FindDirectChildrenOnly)) {
            if (t->isVisible() && t->objectName() != QLatin1String("qt_toolbar_ext_button")) {
                es = t;
                break;
            }
        }
        k->setGeometry(ana->width() - en - 8, es ? es->y() : 0, en, es ? es->height() : ana->height());
        k->raise();
    }
}

static void dugmeleriKoy(QMainWindow *pencere)
{
    QToolBar *ana = cubuk(pencere);
    if (!ana) {
        return;
    }
    ana->setMovable(false);
    auto *k = ana->findChild<QWidget *>(QStringLiteral("arristoPencere"), Qt::FindDirectChildrenOnly);
    if (!k) {
        QAction *kucult = dugme(pencere, "kucult", QStringLiteral("Küçült"), "window-minimize-symbolic");
        QAction *buyutme = dugme(pencere, "buyut", QStringLiteral("Büyüt"), "window-maximize-symbolic");
        QAction *kapat = dugme(pencere, "kapat", QStringLiteral("Kapat"), "window-close-symbolic");
        QObject::connect(kucult, &QAction::triggered, pencere, &QWidget::showMinimized);
        QObject::connect(buyutme, &QAction::triggered, pencere, [pencere] {
            buyut(pencere);
        });
        QObject::connect(kapat, &QAction::triggered, pencere, &QWidget::close);
        k = new QWidget(ana);
        k->setObjectName(QStringLiteral("arristoPencere"));
        auto *d = new QHBoxLayout(k);
        d->setContentsMargins(0, 0, 0, 0);
        d->setSpacing(2);
        for (QAction *a : {kucult, buyutme, kapat}) {
            auto *t = new QToolButton(k);
            t->setAutoRaise(true);
            t->setFocusPolicy(Qt::NoFocus);
            t->setToolButtonStyle(Qt::ToolButtonIconOnly);
            t->setIconSize(ana->iconSize());
            t->setDefaultAction(a);
            d->addWidget(t, 0, Qt::AlignVCenter);
        }
        k->show();
    }
    ana->setContentsMargins(8, 6, k->sizeHint().width() + 20, 6);
    yerlestir(ana);
}

// Dolphin'in ilk açılış boyu dar: adres kutusu ve düğmeler sığmıyor. Kullanıcının kendi büyüttüğü boya dokunulmaz.
static void ilkBoy(QMainWindow *pencere)
{
    if (pencere->property("arristoBoy").toBool()) {
        return;
    }
    pencere->setProperty("arristoBoy", true);
    if (pencere->width() <= 760 && pencere->screen() && !pencere->isMaximized()) {
        const QSize yer = pencere->screen()->availableSize();
        pencere->resize(qMin(1100, yer.width() * 7 / 10), qMin(700, yer.height() * 3 / 4));
    }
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
        if (olay->type() == QEvent::Show) {
            ilkBoy(p);
        }
        baslikIsaretle(p);
        if (auto *a = p->findChild<QAction *>(QStringLiteral("arristo_buyut"), Qt::FindDirectChildrenOnly)) {
            a->setIcon(QIcon::fromTheme(p->isMaximized() ? QStringLiteral("window-restore-symbolic") : QStringLiteral("window-maximize-symbolic")));
            a->setText(p->isMaximized() ? QStringLiteral("Önceki boyut") : QStringLiteral("Büyüt"));
        }
        break;
    }
    case QEvent::Resize: {
        auto *c = qobject_cast<QToolBar *>(nesne);
        if (c && c->objectName() == QLatin1String("mainToolBar")) {
            yerlestir(c);
            QMetaObject::invokeMethod(c, [c] { yerlestir(c); }, Qt::QueuedConnection); // düğmeler yerleştikten sonra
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
