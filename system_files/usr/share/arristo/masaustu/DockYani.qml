// Bir pencere ekranı kaplarken dock'un iki yanındaki boşluğa tıklayınca masaüstü görünür, bir daha
// tıklayınca pencereler geri gelir. Masaüstünün içine 97-masaustu.sh yerleştirir.
// TapHandler tıklamayı yalnız izler, tutmaz: sağ tık menüsü ve sürükleme aynen çalışır.
import QtQuick
import org.kde.taskmanager as TaskManager
import org.kde.kwindowsystem

Item {
    id: yan

    property var masaustu           // masaüstünün kendisi, yükleyen verir
    readonly property rect bos: masaustu && masaustu.availableScreenRect ? masaustu.availableScreenRect : Qt.rect(0, 0, width, height)
    readonly property var ekran: masaustu && masaustu.screenGeometry ? masaustu.screenGeometry : Qt.rect(0, 0, 0, 0)

    TaskManager.VirtualDesktopInfo {
        id: masalar
    }
    TaskManager.TasksModel {
        id: kaplayanlar
        filterByVirtualDesktop: true
        virtualDesktop: masalar.currentDesktop
        filterByScreen: yan.ekran.width > 0
        screenGeometry: yan.ekran
        filterMinimized: true
        filterNotMaximized: true
        groupMode: TaskManager.TasksModel.GroupDisabled
    }

    Item {
        anchors {
            left: parent.left
            right: parent.right
            bottom: parent.bottom
        }
        height: Math.max(0, yan.height - yan.bos.y - yan.bos.height)

        TapHandler {
            acceptedButtons: Qt.LeftButton
            gesturePolicy: TapHandler.DragThreshold
            onTapped: {
                if (KWindowSystem.showingDesktop || kaplayanlar.count > 0) {
                    KWindowSystem.showingDesktop = !KWindowSystem.showingDesktop;
                }
            }
        }
    }
}
