// Üst çubuğun solu: Arristo logosu ve öndeki programın adı
import QtQuick
import QtQuick.Layouts

import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: kok

    readonly property bool dikey: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property string baslik: {
        const etkin = gorevler.activeTask;
        if (!etkin.valid) {
            return "Masaüstü";
        }
        // Program adı yoksa pencere başlığı
        return gorevler.data(etkin, TaskManager.AbstractTasksModel.AppName)
            || gorevler.data(etkin, Qt.DisplayRole)
            || "Masaüstü";
    }

    preferredRepresentation: fullRepresentation
    toolTipMainText: baslik
    toolTipSubText: ""

    TaskManager.TasksModel {
        id: gorevler
        groupMode: TaskManager.TasksModel.GroupDisabled
    }

    fullRepresentation: RowLayout {
        spacing: Kirigami.Units.smallSpacing * 2

        // Yazı kadar yer kaplar, uzun adlar aşağıdaki sınırda kesilir
        Layout.minimumWidth: kok.dikey ? 0 : implicitWidth
        Layout.maximumWidth: kok.dikey ? Infinity : implicitWidth

        Accessible.role: Accessible.StaticText
        Accessible.name: kok.baslik

        Kirigami.Icon {
            source: "arristo-mini"
            Layout.alignment: Qt.AlignCenter
            Layout.leftMargin: kok.dikey ? 0 : Kirigami.Units.smallSpacing * 2
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
        }

        PlasmaComponents.Label {
            visible: !kok.dikey
            text: kok.baslik
            textFormat: Text.PlainText
            font.weight: Font.DemiBold
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            Layout.fillHeight: true
            Layout.maximumWidth: Kirigami.Units.gridUnit * 14
            Layout.rightMargin: Kirigami.Units.smallSpacing
        }
    }
}
