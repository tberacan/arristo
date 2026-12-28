/*
    SPDX-FileCopyrightText: 2026 Arristo
    SPDX-License-Identifier: GPL-3.0-or-later

    Arristo dock'u. Parçalar:
      Dock.qml       panelin içindeki dock: fare, klavye, sürükleme, menü
      UstKatman.qml  fare gelince dock'un üstüne açılan saydam pencere, büyüyen simgeler burada
      Sira.qml       simge dizisinin çizimi, yukarıdaki ikisi de bunu kullanır
      Baslatici.qml  logoya veya Meta tuşuna basınca açılan program menüsü
      CopKutusu.qml  çöpün durumu, açma ve boşaltma
    Son iki dosya ve üst katman ayrı ayrı yüklenir: biri bozulursa dock çalışmaya devam eder.
*/
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import "kod/dock.js" as Hesap

PlasmoidItem {
    id: ana

    readonly property bool dikey: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // Eco modu animasyonları kapatır, o zaman simgeler de büyümez
    readonly property bool animasyon: Kirigami.Units.longDuration > 1
    readonly property int buyume: animasyon ? Math.max(0, Math.min(60, Plasmoid.configuration.buyume)) : 0
    readonly property string logo: Plasmoid.configuration.icon || "arristo"
    readonly property var gorevler: gorevModeli
    readonly property var cop: copYukleyici.item
    readonly property bool copDolu: cop ? cop.dolu : false

    property bool dockHazir: false      // Dock.qml açılınca yazar
    property var ilkZemin

    function uyar(ne) {
        console.warn("org.arristo.dock: " + ne);
    }

    preferredRepresentation: compactRepresentation
    activationTogglesExpanded: true
    // Simgenin adını kendimiz yazıyoruz, Plasma'nın ipucu üstüne binmesin
    toolTipMainText: ""
    toolTipSubText: ""

    Plasmoid.icon: logo
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    // Program ilgi isteyince gizli dock ortaya çıkar, menü açıkken gizlenmez. Bağ yerine elle
    // yazılır: Plasma'nın CompactApplet'i de bu değeri yazıp bağı koparıyor.
    readonly property int durum: expanded ? PlasmaCore.Types.RequiresAttentionStatus
        : gorevModeli.anyTaskDemandsAttention ? PlasmaCore.Types.NeedsAttentionStatus : PlasmaCore.Types.PassiveStatus
    onDurumChanged: Qt.callLater(() => Plasmoid.status = durum)

    // Panelin zeminini biz çiziyoruz. Kullanıcı panele başka parça koyduysa Plasma'nınki kalır.
    function zeminiAyarla() {
        const kap = Plasmoid.containment;
        const panelde = [PlasmaCore.Types.TopEdge, PlasmaCore.Types.BottomEdge, PlasmaCore.Types.LeftEdge,
            PlasmaCore.Types.RightEdge].includes(Plasmoid.location);
        if (!kap || !panelde) {
            return;
        }
        if (ilkZemin === undefined) {
            ilkZemin = kap.backgroundHints;
        }
        kap.backgroundHints = kap.applets.length === 1 ? PlasmaCore.Types.NoBackground : ilkZemin;
    }

    Component.onCompleted: {
        gorevModeli.launcherList = Plasmoid.configuration.launchers;
        gorevModeli.okundu = true;
        zeminiAyarla();
        if (Plasmoid.configuration.yokla !== "") {
            Qt.callLater(yanitla);
        }
    }
    Component.onDestruction: {
        if (ilkZemin !== undefined && Plasmoid.containment) {
            Plasmoid.containment.backgroundHints = ilkZemin;
        }
    }

    // arristo-dock "çalışıyor musun?" diye sorar. Yanıt gelmezse eski dock'a dönülür.
    function yanitla() {
        if (dockHazir) {
            Plasmoid.configuration.yanit = Plasmoid.configuration.yokla;
            if (typeof Plasmoid.configuration.writeConfig === "function") {
                Plasmoid.configuration.writeConfig();   // soran betik hemen okuyabilsin
            }
        }
    }
    onDockHazirChanged: Qt.callLater(yanitla)

    Connections {
        target: Plasmoid.containment
        ignoreUnknownSignals: true
        function onAppletsChanged() {
            Qt.callLater(ana.zeminiAyarla);
        }
    }
    Connections {
        target: Plasmoid.configuration
        function onYoklaChanged() {
            Qt.callLater(ana.yanitla);
        }
        function onLaunchersChanged() {
            if (!Hesap.esitMi(gorevModeli.launcherList, Plasmoid.configuration.launchers)) {
                gorevModeli.launcherList = Plasmoid.configuration.launchers;
            }
        }
    }

    TaskManager.ActivityInfo {
        id: etkinlik
    }
    TaskManager.TasksModel {
        id: gorevModeli

        activity: etkinlik.currentActivity
        filterByActivity: true
        filterByVirtualDesktop: false
        filterByScreen: false
        sortMode: TaskManager.TasksModel.SortManual
        separateLaunchers: true
        launchInPlace: true
        hideActivatedLaunchers: true
        groupMode: TaskManager.TasksModel.GroupApplications
        groupInline: false
        groupingWindowTasksThreshold: -1

        // İlk açılışta boş liste ayara yazılıp sabit programları silmesin
        property bool okundu: false
        onLauncherListChanged: {
            if (okundu && !Hesap.esitMi(launcherList, Plasmoid.configuration.launchers)) {
                Plasmoid.configuration.launchers = launcherList;
            }
        }
    }

    Loader {
        id: copYukleyici
        source: "CopKutusu.qml"
        onStatusChanged: {
            if (status === Loader.Error) {
                ana.uyar("çöp kutusu yüklenemedi, simgesi yalnızca klasörü açacak");
            }
        }
    }

    compactRepresentation: Dock {
        kok: ana
    }

    fullRepresentation: Item {
        id: menuKabi

        Layout.minimumWidth: icerik.item ? icerik.item.enAz.width : Kirigami.Units.gridUnit * 20
        Layout.minimumHeight: icerik.item ? icerik.item.enAz.height : Kirigami.Units.gridUnit * 8
        Layout.preferredWidth: icerik.item ? icerik.item.istenen.width : Layout.minimumWidth
        Layout.preferredHeight: icerik.item ? icerik.item.istenen.height : Layout.minimumHeight

        Loader {
            id: icerik
            anchors.fill: parent
            focus: true
            Component.onCompleted: setSource("Baslatici.qml", { kok: ana })
            onStatusChanged: {
                if (status === Loader.Error) {
                    ana.uyar("başlatıcı yüklenemedi");
                }
            }
        }
        PlasmaComponents.Label {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.gridUnit
            visible: icerik.status === Loader.Error
            text: "Program menüsü açılamadı.\nAlt + Boşluk ile program arayabilirsin."
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }
}
