/*
    SPDX-FileCopyrightText: 2026 Arristo
    SPDX-License-Identifier: GPL-3.0-or-later
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    // Komutlar sabittir, içlerine hiçbir değer eklenmez
    readonly property string durumKomutu: "/usr/bin/arristo-mod durum"
    readonly property var modlar: [
        {
            kimlik: "standart",
            ad: "Standart",
            aciklama: "Günlük kullanım. Kendi ayarların geçerli.",
            komut: "/usr/bin/arristo-mod standart"
        },
        {
            kimlik: "eco",
            ad: "Eco",
            aciklama: "Pil için: az güç, kısık ekran, animasyon yok.",
            komut: "/usr/bin/arristo-mod eco"
        },
        {
            kimlik: "sneak",
            ad: "Sneak",
            aciklama: "Ses, mikrofon, bildirim kapalı, ekran kısık. İnternet Tor'dan geçer, yavaşlar.",
            komut: "/usr/bin/arristo-mod sneak"
        },
        {
            kimlik: "oyun",
            ad: "Oyun",
            aciklama: "Tam güç, bildirim yok, dosya taraması durur.",
            komut: "/usr/bin/arristo-mod oyun"
        }
    ]

    readonly property string konsolDurumu: "/usr/bin/arristo-konsol durum"
    property bool konsol: false
    property bool konsolGeciyor: false
    property string etkin: "standart"
    property string eksik: ""
    property string gecilen: ""     // geçiş sürerken seçilen mod
    property string hata: ""
    property string mikrofon: ""   // ışık yanarken: kim kullanıyor
    readonly property var etkinMod: modlar.find(m => m.kimlik === etkin) ?? modlar[0]

    function yenile() {
        if (gecilen === "") {
            calistirici.connectSource(durumKomutu);
        }
        if (!konsolGeciyor) {
            calistirici.connectSource(konsolDurumu);
        }
    }

    function konsolDegistir() {
        if (konsolGeciyor) {
            return;
        }
        konsolGeciyor = true;
        calistirici.connectSource("/usr/bin/arristo-konsol degistir");
    }

    function sec(mod) {
        if (gecilen !== "") {
            return;
        }
        hata = "";
        gecilen = mod.kimlik;
        calistirici.connectSource(mod.komut);
    }

    // arristo-mod çıktısı: ilk satır mod, varsa ikinci satır "eksik: ..."
    function oku(cikti) {
        const satirlar = cikti.trim().split("\n");
        if (!modlar.some(m => m.kimlik === satirlar[0])) {
            return false;
        }
        etkin = satirlar[0];
        const satir = satirlar.find(s => s.startsWith("eksik: "));
        eksik = satir ? satir.slice(7) : "";
        return true;
    }

    Plasmoid.icon: "arristo"
    toolTipMainText: "Mod: " + etkinMod.ad
    toolTipSubText: mikrofon !== "" ? mikrofon : etkinMod.aciklama
    preferredRepresentation: compactRepresentation

    Component.onCompleted: yenile()
    onExpandedChanged: {
        if (expanded) {
            hata = "";
            yenile();
        }
    }

    Plasma5Support.DataSource {
        id: calistirici
        engine: "executable"
        onNewData: (kaynak, veri) => {
            disconnectSource(kaynak);
            if (kaynak.startsWith("/usr/bin/arristo-konsol ")) {
                root.konsol = String(veri["stdout"] ?? "").trim() === "acik";
                if (kaynak !== root.konsolDurumu) {
                    root.konsolGeciyor = false;
                    root.expanded = false;
                }
                return;
            }
            const oldu = root.oku(String(veri["stdout"] ?? "")) && veri["exit code"] === 0;
            if (kaynak !== root.durumKomutu) {
                root.gecilen = "";
                root.hata = oldu ? "" : "Mod değiştirilemedi. Biraz sonra yeniden dene.";
            }
        }
    }

    // Mod başka yerden değişirse arristo-mod bu ayarı yazar
    Connections {
        target: Plasmoid.configuration
        function onModChanged() {
            root.yenile();
        }
    }

    compactRepresentation: MouseArea {
        id: ozet

        property bool acikti: false

        implicitWidth: satir.implicitWidth + Kirigami.Units.smallSpacing * 2
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
        hoverEnabled: true
        activeFocusOnTab: true

        onPressed: acikti = root.expanded
        onClicked: root.expanded = !acikti
        Keys.onPressed: event => {
            if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Select].includes(event.key)) {
                root.expanded = !root.expanded;
                event.accepted = true;
            }
        }

        Accessible.role: Accessible.Button
        Accessible.name: "Mod: " + root.etkinMod.ad
        Accessible.onPressAction: root.expanded = !root.expanded

        RowLayout {
            id: satir
            anchors.centerIn: parent
            spacing: Kirigami.Units.smallSpacing

            // Ayrı yüklenir: ses parçası bozulursa mod düğmesi çalışmaya devam eder
            Loader {
                id: isikYukleyici
                Layout.rightMargin: Kirigami.Units.smallSpacing
                visible: item !== null && item.acik
                source: "MikrofonIsigi.qml"
                onStatusChanged: {
                    if (status === Loader.Error) {
                        console.warn("org.arristo.modlar: mikrofon ışığı yüklenemedi");
                    }
                }
                Binding {
                    target: root
                    property: "mikrofon"
                    value: isikYukleyici.item ? isikYukleyici.item.yazi : ""
                }
            }
            Image {
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
                sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
                source: Qt.resolvedUrl("../images/" + root.etkinMod.kimlik + ".svg")
            }
            PlasmaComponents.Label {
                text: root.etkinMod.ad
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
            }
            Kirigami.Icon {
                Layout.preferredWidth: Math.round(Kirigami.Units.iconSizes.small * 0.7)
                Layout.preferredHeight: Layout.preferredWidth
                source: "arrow-down-symbolic"
                opacity: 0.75
            }
        }
    }

    fullRepresentation: ColumnLayout {
        id: menu

        Layout.minimumWidth: Kirigami.Units.gridUnit * 22
        Layout.preferredWidth: Layout.minimumWidth
        Layout.maximumWidth: Layout.minimumWidth
        Layout.minimumHeight: implicitHeight
        Layout.preferredHeight: implicitHeight
        Layout.maximumHeight: implicitHeight
        spacing: Kirigami.Units.smallSpacing

        Repeater {
            model: root.modlar

            delegate: PlasmaComponents.ItemDelegate {
                id: sira

                required property var modelData
                readonly property bool secili: root.etkin === modelData.kimlik
                readonly property bool geciliyor: root.gecilen === modelData.kimlik

                Layout.fillWidth: true
                Layout.minimumHeight: Math.round(Kirigami.Units.gridUnit * 3.8)
                leftPadding: Kirigami.Units.largeSpacing * 1.5
                rightPadding: leftPadding
                topPadding: Kirigami.Units.largeSpacing
                bottomPadding: Kirigami.Units.largeSpacing
                opacity: root.gecilen === "" || geciliyor ? 1 : 0.5

                onClicked: root.sec(modelData)
                Keys.onReturnPressed: root.sec(modelData)
                Keys.onEnterPressed: root.sec(modelData)

                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.ad
                Accessible.description: modelData.aciklama
                Accessible.checkable: true
                Accessible.checked: secili

                background: Rectangle {
                    radius: Kirigami.Units.largeSpacing
                    color: sira.secili ? Kirigami.Theme.alternateBackgroundColor : "transparent"
                    border.width: sira.visualFocus ? 2 : 0
                    border.color: Kirigami.Theme.focusColor

                    Rectangle {
                        anchors.fill: parent
                        radius: parent.radius
                        color: Kirigami.Theme.textColor
                        opacity: sira.down ? 0.12 : sira.hovered ? 0.06 : 0
                    }
                }

                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing * 1.5

                    Image {
                        Layout.preferredWidth: Math.round(Kirigami.Units.gridUnit * 1.6)
                        Layout.preferredHeight: Layout.preferredWidth
                        sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
                        source: Qt.resolvedUrl("../images/" + sira.modelData.kimlik + ".svg")
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        PlasmaComponents.Label {
                            Layout.fillWidth: true
                            text: sira.modelData.ad
                            font.weight: Font.DemiBold
                            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.1
                            textFormat: Text.PlainText
                        }
                        PlasmaComponents.Label {
                            Layout.fillWidth: true
                            text: sira.modelData.aciklama
                            wrapMode: Text.WordWrap
                            opacity: 0.8
                            textFormat: Text.PlainText
                        }
                    }
                    Item {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.small
                        Layout.preferredHeight: Kirigami.Units.iconSizes.small

                        Image {
                            anchors.fill: parent
                            visible: sira.secili && root.gecilen === ""
                            sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
                            source: Qt.resolvedUrl("../images/onay-" + sira.modelData.kimlik + ".svg")
                        }
                        PlasmaComponents.BusyIndicator {
                            anchors.fill: parent
                            visible: sira.geciliyor
                            running: visible
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.rightMargin: Kirigami.Units.largeSpacing
            implicitHeight: 1
            color: Kirigami.Theme.textColor
            opacity: 0.12
        }

        PlasmaComponents.ItemDelegate {
            id: konsolSirasi

            Layout.fillWidth: true
            Layout.minimumHeight: Math.round(Kirigami.Units.gridUnit * 3.8)
            leftPadding: Kirigami.Units.largeSpacing * 1.5
            rightPadding: leftPadding
            topPadding: Kirigami.Units.largeSpacing
            bottomPadding: Kirigami.Units.largeSpacing

            onClicked: root.konsolDegistir()
            Keys.onReturnPressed: root.konsolDegistir()
            Keys.onEnterPressed: root.konsolDegistir()

            Accessible.role: Accessible.Button
            Accessible.name: konsolAdi.text
            Accessible.description: konsolAciklama.text

            background: Rectangle {
                radius: Kirigami.Units.largeSpacing
                color: root.konsol ? Kirigami.Theme.alternateBackgroundColor : "transparent"
                border.width: konsolSirasi.visualFocus ? 2 : 0
                border.color: Kirigami.Theme.focusColor

                Rectangle {
                    anchors.fill: parent
                    radius: parent.radius
                    color: Kirigami.Theme.textColor
                    opacity: konsolSirasi.down ? 0.12 : konsolSirasi.hovered ? 0.06 : 0
                }
            }

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing * 1.5

                Image {
                    Layout.preferredWidth: Math.round(Kirigami.Units.gridUnit * 1.6)
                    Layout.preferredHeight: Layout.preferredWidth
                    sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
                    source: Qt.resolvedUrl("../images/konsol.svg")
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2

                    PlasmaComponents.Label {
                        id: konsolAdi
                        Layout.fillWidth: true
                        text: root.konsol ? "Konsol modunu kapat" : "Konsol modunu aç"
                        font.weight: Font.DemiBold
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.1
                        textFormat: Text.PlainText
                    }
                    PlasmaComponents.Label {
                        id: konsolAciklama
                        Layout.fillWidth: true
                        text: root.konsol ? "Fare ve klavye ayarların eski haline döner." : "Steam tam ekran açılır, her şey oyun koluyla çalışır."
                        wrapMode: Text.WordWrap
                        opacity: 0.8
                        textFormat: Text.PlainText
                    }
                }
                PlasmaComponents.BusyIndicator {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.small
                    Layout.preferredHeight: Kirigami.Units.iconSizes.small
                    visible: root.konsolGeciyor
                    running: visible
                }
            }
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            visible: text !== "" && root.gecilen === ""
            text: root.hata !== "" ? root.hata : root.eksik !== "" ? "Bu bilgisayarda yapılamadı: " + root.eksik + "." : ""
            color: Kirigami.Theme.neutralTextColor
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
        }
    }
}
