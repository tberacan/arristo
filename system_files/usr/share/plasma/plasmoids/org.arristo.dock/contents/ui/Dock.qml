// Panelin içindeki dock. Bütün fare ve klavye işleri burada, üst katman yalnızca çizer.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.taskmanager as TaskManager
import "kod/dock.js" as Hesap

Item {
    id: dock

    property var kok

    readonly property bool dikey: kok.dikey
    readonly property var roller: TaskManager.AbstractTasksModel
    readonly property int adet: gorevSayisi + 2
    property int gorevSayisi: kok.gorevler.count
    readonly property real kalinlik: dikey ? width : height
    readonly property var olcu: Hesap.olcu(kalinlik > 0 ? kalinlik : 56, adet,
        (dikey ? Screen.height : Screen.width) - Kirigami.Units.gridUnit * 6)

    // Büyüme
    property real fare: 0                       // duran dock'un ölçüsünde, 0 baştaki kenar
    property real oran: 0
    property int uzerinde: -1
    property int basili: -1
    property int suruklenen: -1
    property bool menuAcik: false
    property bool klavyede: false
    readonly property bool altta: Plasmoid.location === PlasmaCore.Types.BottomEdge
    readonly property bool yakin: (alan.containsMouse || klavyede) && !kok.expanded && !menuAcik
    property var katman: null
    // Üst katman yoksa simgeler ancak panelin içine sığacak kadar büyür
    readonly property int buyume: katmanli ? kok.buyume : Math.min(10, kok.buyume)
    readonly property bool katmanli: katman !== null && altta
    readonly property int tasma: Hesap.tasma(buyume)

    readonly property color zemin: Qt.alpha(Kirigami.Theme.backgroundColor, 1)
    readonly property color yazi: Kirigami.Theme.textColor
    readonly property color cizgi: Qt.tint(zemin, Qt.alpha(yazi, 0.16))
    readonly property color isik: Kirigami.Theme.activeTextColor
    readonly property color uyari: Kirigami.Theme.neutralTextColor
    readonly property color etiketZemini: Qt.tint(zemin, Qt.alpha(yazi, 0.09))

    Layout.minimumWidth: dikey ? 0 : olcu.uzunluk
    Layout.preferredWidth: dikey ? -1 : olcu.uzunluk
    Layout.maximumWidth: dikey ? Infinity : olcu.uzunluk
    Layout.minimumHeight: dikey ? olcu.uzunluk : 0
    Layout.preferredHeight: dikey ? olcu.uzunluk : -1
    Layout.maximumHeight: dikey ? olcu.uzunluk : Infinity

    activeFocusOnTab: true
    Accessible.role: Accessible.ToolBar
    Accessible.name: "Dock"

    Component.onCompleted: {
        katmaniKur();
        plasmaCizgisiniGizle();
        kok.dockHazir = true;
    }
    Component.onDestruction: {
        if (katman) {
            katman.destroy();
        }
    }

    // --- Üst katman ---------------------------------------------------------

    function katmaniKur() {
        const parca = Qt.createComponent("UstKatman.qml");
        if (parca.status !== Component.Ready) {
            kok.uyar("üst katman yüklenemedi, simgeler az büyüyecek: " + parca.errorString());
            return;
        }
        const yeni = parca.createObject(null, { dock: dock });
        if (!yeni) {
            kok.uyar("üst katman oluşturulamadı, simgeler az büyüyecek");
            return;
        }
        katman = yeni;
    }

    // CompactApplet açıkken bütün parçanın altına çizgi çeker, dock'ta anlamı yok
    function plasmaCizgisiniGizle() {
        for (let p = dock.parent; p; p = p.parent) {
            if (p.expandedFeedback) {
                p.expandedFeedback.visible = false;
                return;
            }
        }
    }

    function katmaniAc() {
        const p = dock.Window.window;
        if (!katmanli || !p) {
            return;
        }
        const yer = dock.mapToItem(null, 0, 0);
        katman.panel = p;
        katman.dockX = yer.x;
        katman.dockY = yer.y;
        const ekranlar = Application.screens;
        for (let i = 0; !katman.visible && i < ekranlar.length; ++i) {
            if (ekranlar[i].name === Screen.name) {
                katman.screen = ekranlar[i];
            }
        }
        katman.visible = true;
    }

    onYakinChanged: {
        buyut.stop();
        if (yakin) {
            kapat.stop();
            katmaniAc();
            if (kok.cop) {
                kok.cop.yenile();
            }
        }
        if (!kok.animasyon) {
            oran = yakin ? 1 : 0;
        } else {
            buyut.to = yakin ? 1 : 0;
            buyut.start();
        }
        if (!yakin) {
            uzerinde = -1;
            kapat.start();
        }
    }
    // Menü veya başlatıcı açılırken üst katman hemen çekilsin, üstüne binmesin
    function hemenKapat() {
        buyut.stop();
        oran = 0;
        if (katman) {
            katman.visible = false;
        }
    }

    NumberAnimation {
        id: buyut
        target: dock
        property: "oran"
        duration: Math.round(Kirigami.Units.longDuration * 0.7)
        easing.type: Easing.OutCubic
    }
    Timer {
        id: kapat
        interval: buyut.duration + 60
        onTriggered: {
            if (!dock.yakin && dock.katman) {
                dock.katman.visible = false;
            }
        }
    }
    Connections {
        target: dock.kok
        function onExpandedChanged() {
            if (dock.kok.expanded) {
                dock.klavyede = false;
                dock.hemenKapat();
            }
        }
    }

    // --- Çizim --------------------------------------------------------------

    Sira {
        id: sira
        anchors.fill: parent
        kok: dock.kok
        olcu: dock.olcu
        dikey: dock.dikey
        fare: dock.fare
        buyume: dock.katmanli ? 0 : dock.buyume
        oran: dock.katmanli ? 0 : dock.oran
        uzerinde: dock.uzerinde
        basili: dock.basili
        suruklenen: dock.suruklenen
        odakCizgisi: dock.klavyede && !dock.katmanli
        zemin: dock.zemin
        cizgi: dock.cizgi
        yazi: dock.yazi
        isik: dock.isik
        uyari: dock.uyari
        etiketZemini: dock.etiketZemini
        onBasildi: no => dock.calistir(no)
    }

    // Üst katman yoksa ad için Plasma'nın ipucu
    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        active: !dock.katmanli && dock.uzerinde >= 0
        mainText: {
            const o = dock.uzerinde >= 0 ? sira.oge(dock.uzerinde) : null;
            return o ? o.ad : "";
        }
    }

    // --- İşler --------------------------------------------------------------

    function gorevMi(no) {
        return no > 0 && no < adet - 1;
    }

    function calistir(no) {
        if (no === 0) {
            kok.expanded = !kok.expanded;
        } else if (gorevMi(no)) {
            Hesap.tikla(kok.gorevler, roller, no - 1);
        } else if (no === adet - 1) {
            copuAc();
        }
    }

    function copuAc() {
        if (kok.cop) {
            kok.cop.ac();
        } else {
            Qt.openUrlExternally("trash:/");
        }
    }

    // Panelin kendi ayarı: 0 hep durur, 1 fare kenara gelince çıkar
    function gizlemeOgesi() {
        const p = dock.Window.window;
        if (!p || p.visibilityMode === undefined) {
            return [];
        }
        const gizli = p.visibilityMode !== 0;
        return [{ yazi: gizli ? "Dock hep görünsün" : "Dock'u gizle", simge: gizli ? "window-pin" : "view-hidden-symbolic",
            is: () => p.visibilityMode = gizli ? 0 : 1 }];
    }

    function menuAc(no) {
        let ogeler;
        if (gorevMi(no)) {
            ogeler = Hesap.gorevMenusu(kok.gorevler, roller, no - 1, kok.cop ? kok.cop.kaldir : null, kok.cop ? kok.cop.zorlaKapat : null);
        } else if (no === 0) {
            ogeler = [
                { yazi: "Başlatıcıyı aç", simge: "arristo", is: () => kok.expanded = true },
                { ayrac: true },
                ...gizlemeOgesi(),
                { yazi: "Dock ayarları…", simge: "configure", is: () => Plasmoid.internalAction("configure").trigger() },
                { yazi: "Paneli düzenle…", simge: "document-edit", is: () => Plasmoid.containment.internalAction("configure").trigger() }
            ];
        } else {
            ogeler = [
                { yazi: "Aç", simge: "document-open-symbolic", is: copuAc },
                { yazi: "Çöp kutusunu boşalt…", simge: "trash-empty-symbolic", etkin: kok.cop !== null && kok.copDolu, is: () => kok.cop.bosalt() }
            ];
            const gizle = gizlemeOgesi();
            if (gizle.length > 0) {
                ogeler.push({ ayrac: true }, ...gizle);
            }
        }
        if (ogeler.length === 0) {
            return;
        }
        const parca = Qt.createComponent("Menu.qml");
        if (parca.status !== Component.Ready) {
            kok.uyar("sağ tık menüsü yüklenemedi: " + parca.errorString());
            return;
        }
        const menu = parca.createObject(dock, { visualParent: sira.oge(no) });
        menuAcik = true;
        hemenKapat();
        menu.kapandi.connect(() => menuAcik = false);
        menu.goster(ogeler);
    }

    // Pencere küçülürken dock'taki simgesine doğru gitsin
    function yerleriBildir() {
        for (let i = 0; i < gorevSayisi; ++i) {
            const oge = sira.gorevOge(i);
            if (oge && oge.calisiyor) {
                const sira_ = kok.gorevler.makeModelIndex(i);
                try {
                    kok.gorevler.requestPublishDelegateGeometry(sira_, Qt.rect(0, 0, oge.width, oge.height), oge);
                } catch (hata) {
                    // Plasma 6.9'da ortadaki değer kalktı
                    kok.gorevler.requestPublishDelegateGeometry(sira_, oge);
                }
            }
        }
    }
    Timer {
        id: yerZamanlayici
        interval: 400
        onTriggered: dock.yerleriBildir()
    }
    Connections {
        target: dock.kok.gorevler
        ignoreUnknownSignals: true
        function onDataChanged() {
            yerZamanlayici.restart();
        }
        function onCountChanged() {
            yerZamanlayici.restart();
        }
    }
    onOlcuChanged: {
        yerZamanlayici.restart();
        if (yakin) {
            Qt.callLater(katmaniAc);
        }
    }

    // --- Fare ---------------------------------------------------------------

    MouseArea {
        id: alan

        property bool menuyduAcik: false
        property real basilanYer: 0

        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        preventStealing: true

        function yer(olay) {
            return dock.dikey ? olay.y : olay.x;
        }
        function gez(x) {
            dock.klavyede = false;
            dock.fare = Math.max(0, Math.min(dock.olcu.uzunluk, x));
            dock.uzerinde = dock.yakin ? Hesap.hucre(dock.olcu, dock.fare) : -1;
        }

        onEntered: gez(dock.dikey ? mouseY : mouseX)
        onPositionChanged: olay => {
            const x = yer(olay);
            gez(x);
            if (!(pressedButtons & Qt.LeftButton) || !dock.gorevMi(dock.basili)) {
                return;
            }
            if (dock.suruklenen < 0 && Math.abs(x - basilanYer) > Qt.styleHints.startDragDistance) {
                dock.suruklenen = dock.basili;
            }
            if (dock.suruklenen >= 0) {
                const hedef = Hesap.hedefSira(dock.olcu, x);
                if (hedef !== dock.suruklenen - 1 && dock.kok.gorevler.move(dock.suruklenen - 1, hedef)) {
                    dock.suruklenen = hedef + 1;
                    dock.basili = hedef + 1;
                }
            }
        }
        onPressed: olay => {
            menuyduAcik = dock.kok.expanded;
            basilanYer = yer(olay);
            const no = Hesap.hucre(dock.olcu, basilanYer);
            if (olay.button === Qt.RightButton) {
                dock.menuAc(no);
            } else {
                dock.basili = no;
            }
        }
        onReleased: olay => {
            const no = Hesap.hucre(dock.olcu, yer(olay));
            const ayni = no >= 0 && no === dock.basili && containsMouse;
            const suruklendi = dock.suruklenen >= 0;
            // Dock'taki program çöpün üstünde bırakıldı: kaldırma penceresi sorar, kendiliğinden silmez
            if (suruklendi && no === dock.adet - 1 && dock.kok.cop) {
                const m = dock.kok.gorevler;
                const adres = m.data(m.makeModelIndex(dock.suruklenen - 1), dock.roller.LauncherUrlWithoutIcon);
                if (Hesap.kaldirKomutu(adres ?? "") !== "") {
                    dock.kok.cop.kaldir(adres);
                }
            }
            birak();
            if (suruklendi || !ayni || olay.button === Qt.RightButton) {
                return;
            }
            if (olay.button === Qt.MiddleButton) {
                if (dock.gorevMi(no)) {
                    dock.kok.gorevler.requestNewInstance(dock.kok.gorevler.makeModelIndex(no - 1));
                }
            } else if (no === 0) {
                dock.kok.expanded = !menuyduAcik;
            } else {
                dock.calistir(no);
            }
        }
        onCanceled: birak()

        function birak() {
            if (dock.suruklenen >= 0) {
                dock.kok.gorevler.syncLaunchers();
            }
            dock.suruklenen = -1;
            dock.basili = -1;
        }
    }

    // Dosya bırakma: program dosyası dock'a eklenir, programın üstüne bırakılan dosya
    // onunla açılır, çöpün üstüne bırakılan çöpe gider
    DropArea {
        id: birakma
        anchors.fill: parent

        property int hedef: -1

        onPositionChanged: olay => {
            const no = Hesap.hucre(dock.olcu, dock.dikey ? olay.y : olay.x);
            if (no !== hedef) {
                hedef = no;
                oneGetir.restart();
            }
        }
        onExited: {
            hedef = -1;
            oneGetir.stop();
        }
        onDropped: olay => {
            const no = Hesap.hucre(dock.olcu, dock.dikey ? olay.y : olay.x);
            const adresler = olay.hasUrls ? Array.from(olay.urls) : [];
            hedef = -1;
            oneGetir.stop();
            if (adresler.length === 0) {
                olay.accepted = false;
            } else if (no === dock.adet - 1 && dock.kok.cop) {
                // Program kaldırılır (pencere sorar), dosya çöpe gider
                adresler.filter(Hesap.kuruluProgramMi).forEach(a => dock.kok.cop.kaldir(a));
                const dosyalar = adresler.filter(a => !Hesap.kuruluProgramMi(a));
                if (dosyalar.length > 0) {
                    dock.kok.cop.at(dosyalar);
                }
                olay.accept(Qt.CopyAction);
            } else if (adresler.every(Hesap.programMi)) {
                adresler.forEach(a => dock.kok.gorevler.requestAddLauncher(a));
                olay.accept(Qt.CopyAction);
            } else if (dock.gorevMi(no)) {
                dock.kok.gorevler.requestOpenUrls(dock.kok.gorevler.makeModelIndex(no - 1), adresler);
                olay.accept(Qt.CopyAction);
            } else {
                olay.accepted = false;
            }
        }
        Timer {
            id: oneGetir
            interval: 600
            onTriggered: {
                const no = birakma.hedef;
                const oge = dock.gorevMi(no) ? sira.gorevOge(no - 1) : null;
                if (oge && oge.calisiyor && !oge.etkin) {
                    Hesap.tikla(dock.kok.gorevler, dock.roller, no - 1);
                }
            }
        }
    }

    // --- Klavye -------------------------------------------------------------

    function klavyeyleGit(no) {
        klavyede = true;
        uzerinde = Math.max(0, Math.min(adet - 1, no));
        fare = Hesap.orta(olcu, uzerinde);
    }
    onActiveFocusChanged: {
        if (activeFocus && !alan.containsMouse) {
            klavyeyleGit(0);
        } else if (!activeFocus) {
            klavyede = false;
        }
    }
    Keys.onPressed: olay => {
        const no = uzerinde < 0 ? 0 : uzerinde;
        switch (olay.key) {
        case Qt.Key_Left:
        case Qt.Key_Up:
            klavyeyleGit(no - 1);
            break;
        case Qt.Key_Right:
        case Qt.Key_Down:
            klavyeyleGit(no + 1);
            break;
        case Qt.Key_Home:
            klavyeyleGit(0);
            break;
        case Qt.Key_End:
            klavyeyleGit(adet - 1);
            break;
        case Qt.Key_Space:
        case Qt.Key_Return:
        case Qt.Key_Enter:
        case Qt.Key_Select:
            calistir(no);
            break;
        case Qt.Key_Menu:
            menuAc(no);
            break;
        default:
            return;
        }
        olay.accepted = true;
    }
}
