import QtQuick

Rectangle {
    id: kok
    color: "#030406"
    property int stage

    Image {
        id: amblem
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -30
        source: "images/arristo.png"
        width: 180
        height: 180
        sourceSize.width: 320
        sourceSize.height: 320
        smooth: true
        opacity: 0
        NumberAnimation on opacity { from: 0; to: 1; duration: 600; easing.type: Easing.OutCubic }
    }
    Rectangle {
        anchors.top: amblem.bottom
        anchors.topMargin: 44
        anchors.horizontalCenter: parent.horizontalCenter
        width: 180
        height: 4
        radius: 2
        color: "#1C252E"
        Rectangle {
            height: parent.height
            radius: 2
            color: "#1A77D9"
            width: parent.width * Math.min(1, kok.stage / 6)
            Behavior on width { NumberAnimation { duration: 250; easing.type: Easing.OutCubic } }
        }
    }
}
