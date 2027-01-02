// Simge dizisi. Hem panelde (duran) hem üst katmanda (büyüyen) aynı bileşen çizilir,
// bu yüzden biri diğerinin yerine geçerken göz farkı görmez.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import "kod/dock.js" as Hesap

Item {
    id: sira_

    property var kok
    property var olcu
    property bool dikey: false
    property real fare: 0
    property int buyume: 0
    property real oran: 0           // 0 duruyor, 1 tam büyük
    property int uzerinde: -1       // farenin veya klavyenin gösterdiği simge
    property int basili: -1
    property int suruklenen: -1
    property bool etiketler: false
    property bool odakCizgisi: false
    property bool erisilir: true    // ekran okuyucu yalnızca paneldekini görsün

    // Renkler dışarıdan gelir: üst katman ayrı pencere olduğu için temayı kendisi bilemez
    property color zemin
    property color cizgi
    property color yazi
    property color isik
    property color uyari
    property color etiketZemini

    readonly property var yer: Hesap.yerlesim(olcu, fare, buyume, oran)
    readonly property int altPay: Hesap.ALT
    readonly property alias logoOge: logo
    readonly property alias copOge: cop

    function gorevOge(i) {
        return gorevSirasi.itemAt(i);
    }
    function oge(i) {
        return i <= 0 ? logo : i >= olcu.adet - 1 ? cop : gorevOge(i - 1);
    }

    signal basildi(int no)

    Rectangle {
        id: zeminCizimi
        x: sira_.dikey ? 0 : sira_.yer.bas
        y: sira_.dikey ? sira_.yer.bas : 0
        width: sira_.dikey ? sira_.width : sira_.yer.son - sira_.yer.bas
        height: sira_.dikey ? sira_.yer.son - sira_.yer.bas : sira_.height
        radius: Math.min(16, Math.min(width, height) / 2)
        color: sira_.zemin
        border.width: 1
        border.color: sira_.cizgi
        antialiasing: true
    }

    Rectangle {
        readonly property real uzun: Math.round(sira_.olcu.boy * 0.76)
        width: sira_.dikey ? uzun : 1
        height: sira_.dikey ? 1 : uzun
        x: sira_.dikey ? (sira_.width - width) / 2 : sira_.yer.ayrac
        y: sira_.dikey ? sira_.yer.ayrac : (sira_.height - height) / 2
        color: Qt.alpha(sira_.yazi, 0.25)
    }

    DockSimge {
        id: logo
        sira: sira_
        no: 0
        kaynak: sira_.kok.logo
        ad: "Başlatıcı"
    }

    Repeater {
        id: gorevSirasi
        model: sira_.kok.gorevler
        delegate: DockSimge {
            sira: sira_
            required property int index
            required property var model
            no: index + 1
            kaynak: model.decoration
            ad: model.AppName || model.display || "Program"
            calisiyor: !!model.IsWindow || !!model.IsGroupParent
            etkin: !!model.IsActive
            dikkat: !!model.IsDemandingAttention
            basliyor: !!model.IsStartup
        }
    }

    DockSimge {
        id: cop
        sira: sira_
        no: sira_.olcu.adet - 1
        kaynak: sira_.kok.copDolu ? "user-trash-full" : "user-trash"
        ad: "Çöp Kutusu"
    }

    // Farenin altındaki simgenin adı
    Rectangle {
        id: etiket
        readonly property int no: sira_.uzerinde
        readonly property var hedef: no >= 0 ? sira_.yer.konum[no] : undefined
        readonly property string ad: {
            const o = no >= 0 ? sira_.oge(no) : null;
            return o === cop && sira_.suruklenen >= 0 ? "Kaldırmak için bırak" : o ? o.ad : "";
        }
        visible: sira_.etiketler && ad !== "" && hedef !== undefined
        width: Math.ceil(etiketYazisi.width) + 22
        height: Math.ceil(etiketYazisi.implicitHeight) + 10
        radius: 8
        color: sira_.etiketZemini
        x: visible ? Math.round(hedef + sira_.yer.boy[no] / 2 - width / 2) : 0
        y: visible ? Math.round(sira_.height - sira_.altPay - sira_.yer.boy[no] - 10 - height) : 0

        Text {
            id: etiketYazisi
            anchors.centerIn: parent
            width: Math.min(implicitWidth, 260)
            text: etiket.ad
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: sira_.yazi
            font: Kirigami.Theme.defaultFont
        }
    }
}
