// KIO'daki KOverlayIconPlugin ile aynı imzayı taşıyan test sahtesi
#pragma once
#include <QObject>
#include <QStringList>
#include <QUrl>

class KOverlayIconPlugin : public QObject
{
    Q_OBJECT
public:
    explicit KOverlayIconPlugin(QObject *parent = nullptr);
    ~KOverlayIconPlugin() override;
    virtual QStringList getOverlays(const QUrl &item) = 0;
Q_SIGNALS:
    void overlaysChanged(const QUrl &url, const QStringList &overlays);
};
