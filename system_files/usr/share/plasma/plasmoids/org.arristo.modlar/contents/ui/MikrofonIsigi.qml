/*
    SPDX-FileCopyrightText: 2027 Arristo
    SPDX-License-Identifier: GPL-3.0-or-later

    Mikrofon kullanılırken yanan küçük ışık. KDE'nin büyük mikrofon simgesi yerine geçer
    (o, üst çubuktaki oka basınca açılan listede durur). Hangi programın kullandığı ipucunda yazar.
*/
import QtQuick
import org.kde.plasma.private.volume

Item {
    id: isik

    property var adlar: []
    readonly property bool acik: kullananlar.count > 0
    readonly property string yazi: !acik ? "" : adlar.length > 0 ? "Mikrofonu kullanan: " + adlar.join(", ") : "Mikrofon kullanılıyor"

    implicitWidth: 8
    implicitHeight: 8

    PulseObjectFilterModel {
        id: kullananlar
        filters: [ { role: "VirtualStream", value: false } ]
        sourceModel: SourceOutputModel {}
    }
    // Model rolleri ancak delegede okunabiliyor
    Instantiator {
        model: kullananlar
        delegate: QtObject {
            required property var model
            readonly property string ad: model.Client ? model.Client.name : (model.Name || "")
        }
        onObjectAdded: isik.topla(this)
        onObjectRemoved: Qt.callLater(() => isik.topla(this))
    }
    function topla(liste) {
        const yeni = [];
        for (let i = 0; i < liste.count; ++i) {
            const o = liste.objectAt(i);
            if (o && o.ad !== "" && !yeni.includes(o.ad)) {
                yeni.push(o.ad);
            }
        }
        adlar = yeni;
    }

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "#FF9F2E"
        opacity: isik.acik ? 1 : 0
        Behavior on opacity {
            NumberAnimation {
                duration: 200
            }
        }
    }
}
