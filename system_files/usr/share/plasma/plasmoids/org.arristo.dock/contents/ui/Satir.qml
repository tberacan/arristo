// Başlatıcıdaki satır: simge, ad ve altında küçük açıklama
import QtQuick
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

MouseArea {
    id: satir

    required property int index
    required property var model
    property bool secili: false
    property string altYazi: ""

    height: Math.round(Kirigami.Units.gridUnit * 2.8)
    hoverEnabled: true

    Accessible.role: Accessible.Button
    Accessible.name: model.display ?? ""
    Accessible.description: altYazi
    Accessible.onPressAction: clicked(null)

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: 10
        color: Kirigami.Theme.textColor
        opacity: satir.secili ? 0.14 : satir.containsMouse ? 0.07 : 0
    }
    Kirigami.Icon {
        id: simge
        anchors.verticalCenter: parent.verticalCenter
        x: Kirigami.Units.largeSpacing
        width: Math.round(Kirigami.Units.gridUnit * 1.7)
        height: width
        roundToIconSize: false
        source: satir.model.decoration
    }
    Column {
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: simge.right
        anchors.leftMargin: Kirigami.Units.largeSpacing * 1.5
        anchors.right: parent.right
        anchors.rightMargin: Kirigami.Units.largeSpacing

        PlasmaComponents.Label {
            width: parent.width
            text: satir.model.display ?? ""
            textFormat: Text.PlainText
            elide: Text.ElideRight
        }
        PlasmaComponents.Label {
            width: parent.width
            visible: text !== ""
            text: satir.altYazi
            textFormat: Text.PlainText
            elide: Text.ElideMiddle
            font: Kirigami.Theme.smallFont
            opacity: 0.7
        }
    }
}
