// Dosyalar'da tek sıra: pencerenin küçült, büyüt ve kapat düğmeleri araç çubuğuna gelir, başlık çubuğu kalkar.
// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <QObject>

class TekSira : public QObject
{
    Q_OBJECT

public:
    // Yalnız Dolphin'in içinde iş görür, başka programda hiçbir şey yapmaz
    static void kur();
    bool eventFilter(QObject *nesne, QEvent *olay) override;

private:
    using QObject::QObject;
};
