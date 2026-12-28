// Sağ tık menüsü. Öğeler Hesap.gorevMenusu biçiminde bir liste olarak gelir.
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras

PlasmaExtras.Menu {
    id: menu

    property bool gosterildi: false
    signal kapandi

    placement: Plasmoid.location === PlasmaCore.Types.LeftEdge ? PlasmaExtras.Menu.RightPosedTopAlignedPopup
        : Plasmoid.location === PlasmaCore.Types.TopEdge ? PlasmaExtras.Menu.BottomPosedLeftAlignedPopup
        : Plasmoid.location === PlasmaCore.Types.RightEdge ? PlasmaExtras.Menu.LeftPosedTopAlignedPopup
        : PlasmaExtras.Menu.TopPosedLeftAlignedPopup

    readonly property Component ogeParcasi: Component {
        PlasmaExtras.MenuItem {}
    }

    function goster(ogeler) {
        for (const o of ogeler) {
            const oge = ogeParcasi.createObject(menu);
            if (o.ayrac) {
                oge.separator = true;
            } else {
                oge.text = o.yazi;
                if (o.simge) {
                    oge.icon = o.simge;
                }
                if (o.isaretli !== undefined && o.isaretli) {
                    oge.checkable = true;
                    oge.checked = true;
                }
                oge.enabled = o.etkin !== false;
                oge.clicked.connect(o.is);
            }
            menu.addMenuItem(oge);
        }
        gosterildi = true;
        menu.openRelative();
    }

    onStatusChanged: {
        if (gosterildi && status === PlasmaExtras.Menu.Closed) {
            kapandi();
            menu.destroy(1000);
        }
    }
}
