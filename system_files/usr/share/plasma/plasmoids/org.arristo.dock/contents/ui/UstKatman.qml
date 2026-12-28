// Büyüyen simgelerin penceresi. Yalnızca fare dock'tayken vardır.
//
// Neden ayrı pencere: panel ince kalmalı (yoksa üstündeki boş şerit tıklamaları yutar), ama
// panelin penceresi simgeleri kendi sınırında keser. Bu pencere saydamdır, yer ayırmaz ve
// fareyi hiç almaz; bütün tıklamalar altındaki panele gider. Panelin tam üstüne, aynı
// görüntüyle açıldığı için yer değiştirme görünmez.
// Fare yokken kapalı durması önemli: açık kalsa tam ekran oyunlarda gecikme eklerdi.
import QtQuick
import QtQuick.Window
import org.kde.layershell as LayerShell

Window {
    id: katman

    property var dock
    property var panel              // dock'un içinde durduğu panel penceresi
    property real dockX: 0          // dock'un o penceredeki yeri
    property real dockY: 0

    readonly property int etiketPayi: 48
    readonly property bool tamBoy: panel ? panel.lengthMode === 0 : false
    readonly property int hiza: panel ? panel.alignment : Qt.AlignCenter
    readonly property int kayma: panel && panel.lengthMode === 2 ? panel.offset : 0
    // Uçtaki simgelerin adı da sığsın diye yanlarda en az 150 px
    readonly property int pay: tamBoy ? 0 : Math.max(150, dock ? dock.tasma : 0)
    readonly property bool solda: !tamBoy && hiza === Qt.AlignLeft
    readonly property bool sagda: !tamBoy && hiza === Qt.AlignRight
    // Panelin sol kenarı bu pencerede nerede?
    readonly property int panelX: solda ? kayma : pay

    flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    transientParent: null
    visible: false
    title: "Arristo Dock"

    // Panel gibi ortalanır. Genişlik iki yanda eşit arttığı için ortası panelle aynı piksele düşer.
    width: panel ? panel.width + (solda || sagda ? pay + kayma : 2 * pay) : 1
    height: panel && dock ? Math.ceil(panel.height - dockY + dock.buyume + etiketPayi) : 1

    LayerShell.Window.scope: "dock"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    LayerShell.Window.anchors: solda ? LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft
        : sagda ? LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorRight
        : LayerShell.Window.AnchorBottom

    Sira {
        x: katman.panelX + katman.dockX
        y: katman.panel ? katman.height - (katman.panel.height - katman.dockY) : 0
        width: katman.dock ? katman.dock.width : 0
        height: katman.dock ? katman.dock.height : 0

        erisilir: false
        kok: katman.dock.kok
        olcu: katman.dock.olcu
        fare: katman.dock.fare
        buyume: katman.dock.buyume
        oran: katman.dock.oran
        uzerinde: katman.dock.uzerinde
        basili: katman.dock.basili
        suruklenen: katman.dock.suruklenen
        odakCizgisi: katman.dock.klavyede
        etiketler: katman.dock.yakin
        zemin: katman.dock.zemin
        cizgi: katman.dock.cizgi
        yazi: katman.dock.yazi
        isik: katman.dock.isik
        uyari: katman.dock.uyari
        etiketZemini: katman.dock.etiketZemini
    }
}
