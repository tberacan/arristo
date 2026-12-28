// Dock'taki tek simge: resmi, çalışıyor noktası ve klavye çerçevesi
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: simge

    property var sira               // Sira.qml
    property int no: 0
    property var kaynak
    property string ad: ""
    property bool calisiyor: false
    property bool etkin: false
    property bool dikkat: false
    property bool basliyor: false
    readonly property real boy: sira.yer.boy[no] ?? sira.olcu.boy
    readonly property real tamBoy: sira.olcu.boy + sira.buyume

    x: sira.dikey ? (sira.width - boy) / 2 : (sira.yer.konum[no] ?? 0)
    y: sira.dikey ? (sira.yer.konum[no] ?? 0) : sira.height - sira.altPay - boy
    width: boy
    height: boy

    Accessible.ignored: !sira.erisilir
    Accessible.role: Accessible.Button
    Accessible.name: ad
    Accessible.description: dikkat ? "İlgini istiyor" : etkin ? "Önde" : calisiyor ? "Açık" : ""
    Accessible.focusable: true
    Accessible.onPressAction: sira.basildi(no)

    // Program açılırken nefes alır gibi solup parlar
    SequentialAnimation on opacity {
        running: simge.basliyor && sira.kok.animasyon
        loops: Animation.Infinite
        alwaysRunToEnd: true
        NumberAnimation { to: 0.45; duration: 450; easing.type: Easing.InOutSine }
        NumberAnimation { to: 1; duration: 450; easing.type: Easing.InOutSine }
    }

    // Simge hep en büyük halinde hazırlanır, büyürken yalnızca ölçeklenir:
    // her karede yeniden çizilmez, bulanıklaşmaz
    Kirigami.Icon {
        id: resim
        width: simge.tamBoy
        height: simge.tamBoy
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        transformOrigin: Item.Bottom
        scale: simge.boy / simge.tamBoy
        smooth: true
        roundToIconSize: false
        source: simge.kaynak
        fallback: "application-x-executable"
        opacity: simge.no === sira.suruklenen ? 0.55 : simge.no === sira.basili ? 0.75 : 1
    }

    // Klavyeyle gezerken seçili simge
    Rectangle {
        visible: sira.odakCizgisi && simge.no === sira.uzerinde
        anchors.fill: parent
        anchors.margins: -3
        radius: 10
        color: "transparent"
        border.width: 2
        border.color: sira.isik
    }

    // Çalışıyor noktası: açık program küçük nokta, öndeki program geniş ve renkli
    Rectangle {
        id: nokta
        visible: simge.calisiyor || simge.dikkat
        readonly property real en: simge.dikkat ? 16 : simge.etkin ? 12 : 4
        width: sira.dikey ? 4 : en
        height: sira.dikey ? en : 4
        radius: 2
        color: simge.dikkat ? sira.uyari : simge.etkin ? sira.isik : Qt.alpha(sira.yazi, 0.7)
        x: sira.dikey ? -(sira.width - simge.boy) / 2 + 2 : (simge.width - width) / 2
        y: sira.dikey ? (simge.height - height) / 2 : simge.height + 2

        SequentialAnimation on opacity {
            running: simge.dikkat && sira.kok.animasyon
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { to: 0.25; duration: 500; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1; duration: 500; easing.type: Easing.InOutSine }
        }
    }
}
