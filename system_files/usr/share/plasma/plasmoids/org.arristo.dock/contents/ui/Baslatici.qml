// Program menüsü: üstte arama, solda programlar, sağda "Kaldığın yer", altta güç düğmeleri.
// Yazı alanı hep odakta kalır: açılır açılmaz yazmak aramayı başlatır, oklar listede gezdirir.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.plasma5support as Plasma5Support
import "kod/dock.js" as Hesap

FocusScope {
    id: menu

    property var kok

    // Taslaktaki ölçüler 920x578, yazı boyu büyüdükçe menü de büyür
    readonly property real b: Kirigami.Units.gridUnit / 18
    readonly property size istenen: Qt.size(Math.min(900 * b, Screen.width * 0.9), Math.min(560 * b, Screen.height * 0.75))
    readonly property size enAz: Qt.size(Math.min(620 * b, istenen.width), Math.min(400 * b, istenen.height))

    readonly property bool koyu: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property color cukur: Qt.rgba(0, 0, 0, koyu ? 0.4 : 0.05)
    readonly property bool araniyor: arama.text.trim() !== ""
    readonly property var liste: araniyor ? sonuclar : programlar

    property var programModeli: null
    property bool bekleyenEnter: false

    function calistir(model, satir) {
        if (!model || satir < 0 || satir >= model.count) {
            return;
        }
        model.trigger(satir, "", null);
        kok.expanded = false;
    }

    function hazirla() {
        arama.clear();
        bekleyenEnter = false;
        programlar.currentIndex = -1;
        programlar.positionViewAtBeginning();
        sonYerler.currentIndex = -1;
        arama.forceActiveFocus();
    }
    Component.onCompleted: {
        kokModel.refresh();  // autoPopulate kapalı, liste kendiliğinden dolmaz
        hazirla();
    }
    Connections {
        target: menu.kok
        function onExpandedChanged() {
            // Kapanırken temizlenir, yeniden açılınca eski arama bir an görünmez
            menu.hazirla();
        }
    }

    // --- Modeller -----------------------------------------------------------

    function programlariBul() {
        for (let i = 0; i < kokModel.count; ++i) {
            const m = kokModel.modelForRow(i);
            if (m && m.description === "KICKER_ALL_MODEL") {
                programModeli = m;
                return;
            }
        }
        programModeli = null;
        if (kokModel.count > 0) {
            console.warn("org.arristo.dock: program listesi alınamadı");
        }
    }

    Kicker.RootModel {
        id: kokModel
        autoPopulate: false
        appletInterface: menu.kok
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: true
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        showFavoritesPlaceholder: false
        onRefreshed: menu.programlariBul()
        onCountChanged: menu.programlariBul()
    }
    Kicker.RunnerModel {
        id: aramaModeli
        appletInterface: menu.kok
        mergeResults: true
        query: arama.text
    }
    Kicker.RecentUsageModel {
        id: sonModel
    }
    Kicker.SystemModel {
        id: gucModeli
    }
    KCoreAddons.KUser {
        id: kullanici
    }

    // --- Görünüm ------------------------------------------------------------

    component Baslik: PlasmaComponents.Label {
        font.weight: Font.DemiBold
        opacity: 0.75
        textFormat: Text.PlainText
    }

    component Vurgu: Rectangle {
        property bool secili: false
        property bool uzerinde: false
        radius: 12
        color: Kirigami.Theme.textColor
        opacity: secili ? 0.14 : uzerinde ? 0.07 : 0
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        PlasmaComponents.TextField {
            id: arama

            Layout.fillWidth: true
            Layout.margins: Math.round(12 * menu.b)
            Layout.preferredHeight: Math.round(46 * menu.b)
            focus: true
            leftPadding: Math.round(46 * menu.b)
            rightPadding: Math.round(14 * menu.b)
            placeholderText: "Yazmaya başla: program, dosya, ayar"
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.15
            Accessible.name: "Ara"
            background: Rectangle {
                radius: 12
                color: menu.cukur
                border.width: 1
                border.color: Qt.alpha(Kirigami.Theme.textColor, 0.16)

                Kirigami.Icon {
                    x: Math.round(15 * menu.b)
                    anchors.verticalCenter: parent.verticalCenter
                    width: Kirigami.Units.iconSizes.smallMedium
                    height: width
                    source: "search-symbolic"
                    opacity: 0.75
                }
            }

            onTextChanged: menu.bekleyenEnter = false
            Keys.onPressed: olay => {
                const l = menu.liste;
                switch (olay.key) {
                case Qt.Key_Escape:
                    if (text !== "") {
                        clear();
                    } else {
                        menu.kok.expanded = false;
                    }
                    break;
                case Qt.Key_Return:
                case Qt.Key_Enter:
                    if (l.count > 0) {
                        menu.calistir(l.model, Math.max(0, l.currentIndex));
                    } else if (menu.araniyor) {
                        // Hızlı yazıp Enter'a basıldı, sonuç birazdan gelir
                        menu.bekleyenEnter = true;
                        enterSuresi.restart();
                    }
                    break;
                case Qt.Key_Down:
                    menu.git(l, 0, 1);
                    break;
                case Qt.Key_Up:
                    menu.git(l, 0, -1);
                    break;
                case Qt.Key_Right:
                    if (menu.araniyor) {
                        return;
                    }
                    menu.git(l, 1, 0);
                    break;
                case Qt.Key_Left:
                    if (menu.araniyor) {
                        return;
                    }
                    menu.git(l, -1, 0);
                    break;
                default:
                    return;
                }
                olay.accepted = true;
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: Math.round(12 * menu.b)
            Layout.rightMargin: Math.round(12 * menu.b)
            spacing: Math.round(14 * menu.b)

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: Math.round(8 * menu.b)

                Baslik {
                    text: menu.araniyor ? "Sonuçlar" : "Programlar"
                }

                GridView {
                    id: programlar

                    readonly property int sutun: Math.max(3, Math.floor(width / (112 * menu.b)))

                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: !menu.araniyor
                    clip: true
                    cellWidth: Math.floor(width / sutun)
                    cellHeight: Math.round(112 * menu.b)
                    boundsBehavior: Flickable.StopAtBounds
                    currentIndex: -1
                    highlightMoveDuration: 0
                    model: menu.programModeli
                    PlasmaComponents.ScrollBar.vertical: PlasmaComponents.ScrollBar {}

                    delegate: MouseArea {
                        id: program

                        required property int index
                        required property var model

                        width: programlar.cellWidth
                        height: programlar.cellHeight
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        preventStealing: true   // liste kaydırma sürüklemeyi yutmasın, tekerlek yine kaydırır
                        Accessible.role: Accessible.Button
                        Accessible.name: model.display ?? ""
                        Accessible.onPressAction: menu.calistir(programlar.model, index)

                        // Dock'a bırakılınca sabitlenir, çöpe bırakılınca kaldırma penceresi açılır
                        drag.target: tutulan
                        drag.threshold: Qt.styleHints.startDragDistance
                        onPressed: programSimgesi.grabToImage(r => tutulan.Drag.imageSource = r.url)
                        Item {
                            id: tutulan
                            Drag.active: program.drag.active
                            Drag.dragType: Drag.Automatic
                            Drag.supportedActions: Qt.CopyAction
                            Drag.hotSpot: Qt.point(programSimgesi.width / 2, programSimgesi.height / 2)
                            Drag.mimeData: ({ "text/uri-list": String(program.model.url ?? "") })
                        }
                        onClicked: olay => {
                            if (olay.button === Qt.RightButton) {
                                menu.sagTik(program, model);
                            } else {
                                menu.calistir(programlar.model, index);
                            }
                        }

                        Vurgu {
                            anchors.fill: parent
                            anchors.margins: 3
                            secili: program.GridView.isCurrentItem
                            uzerinde: program.containsMouse
                        }
                        Kirigami.Icon {
                            id: programSimgesi
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: Math.round(12 * menu.b)
                            width: Math.round(54 * menu.b)
                            height: width
                            roundToIconSize: false
                            source: program.model.decoration
                            fallback: "application-x-executable"
                        }
                        PlasmaComponents.Label {
                            anchors.top: programSimgesi.bottom
                            anchors.topMargin: Math.round(6 * menu.b)
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.margins: 6
                            text: program.model.display ?? ""
                            textFormat: Text.PlainText
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.WordWrap
                            maximumLineCount: 2
                            lineHeight: 0.95
                            elide: Text.ElideRight
                        }
                    }
                }

                ListView {
                    id: sonuclar

                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: menu.araniyor
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    highlightMoveDuration: 0
                    // modelForRow bağ kurmaz, count değişince yeniden sorulur
                    model: menu.araniyor && aramaModeli.count > 0 ? aramaModeli.modelForRow(0) : null
                    PlasmaComponents.ScrollBar.vertical: PlasmaComponents.ScrollBar {}
                    onCountChanged: {
                        currentIndex = count > 0 ? 0 : -1;
                        if (count > 0 && menu.bekleyenEnter) {
                            menu.bekleyenEnter = false;
                            menu.calistir(model, 0);
                        }
                    }

                    delegate: Satir {
                        width: sonuclar.width
                        secili: ListView.isCurrentItem
                        altYazi: model.group || model.description || ""
                        onClicked: menu.calistir(sonuclar.model, index)
                    }

                    PlasmaComponents.Label {
                        anchors.centerIn: parent
                        visible: sonuclar.count === 0 && !aramaModeli.querying
                        text: "Sonuç yok"
                        opacity: 0.7
                    }
                }
            }

            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                color: Kirigami.Theme.textColor
                opacity: 0.12
            }

            ColumnLayout {
                Layout.preferredWidth: Math.round(250 * menu.b)
                Layout.maximumWidth: Layout.preferredWidth
                Layout.fillHeight: true
                spacing: Math.round(8 * menu.b)

                Baslik {
                    text: "Kaldığın yer"
                }
                ListView {
                    id: sonYerler
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    activeFocusOnTab: count > 0
                    keyNavigationEnabled: true
                    currentIndex: -1
                    highlightMoveDuration: 0
                    model: sonModel
                    onActiveFocusChanged: {
                        if (activeFocus && currentIndex < 0) {
                            currentIndex = 0;
                        }
                    }
                    Keys.onReturnPressed: menu.calistir(sonModel, currentIndex)
                    Keys.onEnterPressed: menu.calistir(sonModel, currentIndex)
                    Keys.onEscapePressed: arama.forceActiveFocus()

                    delegate: Satir {
                        width: sonYerler.width
                        secili: ListView.isCurrentItem && sonYerler.activeFocus
                        altYazi: model.description || ""
                        onClicked: menu.calistir(sonModel, index)
                    }

                    PlasmaComponents.Label {
                        width: parent.width
                        visible: sonYerler.count === 0
                        text: "Açtığın dosyalar ve programlar burada görünür."
                        wrapMode: Text.WordWrap
                        opacity: 0.7
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: Math.round(8 * menu.b)
            Layout.preferredHeight: Math.round(52 * menu.b)
            radius: 12
            color: menu.cukur

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Math.round(18 * menu.b)
                anchors.rightMargin: Math.round(8 * menu.b)
                spacing: 4

                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: kullanici.fullName || kullanici.loginName
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    font.weight: Font.Medium
                }
                PlasmaComponents.ToolButton {
                    visible: windows.var_
                    Layout.preferredHeight: Math.round(38 * menu.b)
                    leftPadding: Math.round(12 * menu.b)
                    rightPadding: leftPadding
                    text: "Windows'a geç"
                    Accessible.name: text
                    Keys.onReturnPressed: clicked()
                    Keys.onEnterPressed: clicked()
                    onClicked: {
                        menu.kok.expanded = false;
                        windows.connectSource(windows.gec);
                    }
                }
                Repeater {
                    model: gucModeli
                    delegate: PlasmaComponents.ToolButton {
                        required property int index
                        required property var model
                        readonly property string ad: ({ suspend: "Uyku", reboot: "Yeniden başlat", shutdown: "Kapat" })[model.favoriteId] ?? ""

                        visible: ad !== ""
                        Layout.preferredHeight: Math.round(38 * menu.b)
                        leftPadding: Math.round(12 * menu.b)
                        rightPadding: leftPadding
                        text: ad
                        Accessible.name: ad
                        Keys.onReturnPressed: clicked()
                        Keys.onEnterPressed: clicked()
                        onClicked: menu.calistir(gucModeli, index)
                    }
                }
            }
        }
    }

    // Yalnız bilgisayarda Windows varsa görünür
    Plasma5Support.DataSource {
        id: windows

        property bool var_: false
        readonly property string sor: "/usr/libexec/arristo-windows var"
        readonly property string gec: "kdialog --title 'Windows' --icon system-reboot --yes-label 'Yeniden başlat' --no-label 'Vazgeç'"
            + " --yesno 'Bilgisayar yeniden başlayıp bir kereliğine Windows ile açılacak.\n\nAçık işlerini kaydet.' && /usr/libexec/arristo-windows gec"

        engine: "executable"
        Component.onCompleted: connectSource(sor)
        onNewData: (kaynak, veri) => {
            disconnectSource(kaynak);
            if (kaynak === sor) {
                var_ = veri["exit code"] === 0;
            }
        }
    }

    Timer {
        id: enterSuresi
        interval: 1500
        onTriggered: menu.bekleyenEnter = false
    }

    // Seçimi ızgarada ya da listede kaydırır
    function git(l, yan, asagi) {
        if (l.count === 0) {
            return;
        }
        const sutun = l === programlar ? programlar.sutun : 1;
        if (l.currentIndex < 0) {
            l.currentIndex = 0;
        } else {
            const yeni = l.currentIndex + yan + asagi * sutun;
            l.currentIndex = Math.max(0, Math.min(l.count - 1, yeni));
        }
        l.positionViewAtIndex(l.currentIndex, GridView.Contain);
    }

    function sagTik(oge, veri) {
        const adres = String(veri.favoriteId ?? "");
        if (adres === "") {
            return;
        }
        const m = kok.gorevler;
        const parca = Qt.createComponent("Menu.qml");
        if (parca.status !== Component.Ready) {
            console.warn("org.arristo.dock: menü yüklenemedi: " + parca.errorString());
            return;
        }
        const ogeler = [
            m.launcherPosition(adres) !== -1
                ? { yazi: "Dock'tan kaldır", simge: "window-unpin", is: () => m.requestRemoveLauncher(adres) }
                : { yazi: "Dock'ta tut", simge: "window-pin", is: () => m.requestAddLauncher(adres) }
        ];
        if (kok.cop && Hesap.kaldirKomutu(adres) !== "") {
            ogeler.push({ yazi: "Programı kaldır…", simge: "edit-delete", is: () => { kok.cop.kaldir(adres); kok.expanded = false; } });
        }
        parca.createObject(menu, { visualParent: oge }).goster(ogeler);
    }
}
