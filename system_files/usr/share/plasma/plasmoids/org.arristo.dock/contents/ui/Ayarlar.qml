// Dock ayarları. Simgelerin duran boyu panelin yüksekliğinden gelir, burada büyüme seçilir.
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kcmutils as KCM
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support

KCM.SimpleKCM {
    id: sayfa

    property alias cfg_buyume: buyume.value

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: "Farenin altında büyüme:"

            Controls.Slider {
                id: buyume
                Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                from: 0
                to: 60
                stepSize: 2
                Accessible.name: "Farenin altında büyüme"
            }
            Controls.Label {
                text: buyume.value === 0 ? "Kapalı" : buyume.value + " piksel"
            }
        }
        Controls.Button {
            Kirigami.FormData.label: "Beğenmedin mi?"
            text: "Eski dock'a dön"
            icon.name: "edit-undo"
            onClicked: calistirici.connectSource("/usr/bin/arristo-dock eski")
        }
    }

    Plasma5Support.DataSource {
        id: calistirici
        engine: "executable"
        onNewData: kaynak => disconnectSource(kaynak)
    }
}
