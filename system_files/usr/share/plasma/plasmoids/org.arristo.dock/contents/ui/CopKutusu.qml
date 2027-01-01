// Çöp kutusunun durumu ve işleri. Plasma'nın çöp modülü yalnızca kendi parçasının içinden
// kullanılabildiği için klasöre doğrudan bakıyoruz.
import QtQuick
import QtCore
import Qt.labs.folderlistmodel
import org.kde.plasma.plasma5support as Plasma5Support
import "kod/dock.js" as Hesap

Item {
    id: cop

    readonly property bool dolu: klasor.count > 0
    readonly property string yol: StandardPaths.writableLocation(StandardPaths.GenericDataLocation) + "/Trash/files"

    // Soru penceresi olmadan boşaltılmaz: silinen geri gelmez
    readonly property string bosaltKomutu: "kdialog --title 'Çöp Kutusu' --icon user-trash-full"
        + " --yes-label 'Boşalt' --no-label 'Vazgeç'"
        + " --warningyesno 'Çöp kutusundaki her şey kalıcı olarak silinecek. Bu geri alınamaz.' && ktrash6 --empty"

    // Genel açma yolu (openUrlExternally) kullanılmaz: KDE trash:/ adresinin türünü bulamayınca program sorar
    function ac() {
        calistirici.connectSource("systemd-run --user --collect --quiet --slice=app.slice dolphin --new-window trash:/");
    }
    function bosalt() {
        calistirici.connectSource(bosaltKomutu);
    }
    function kaldir(adres) {
        calistirici.connectSource(Hesap.kaldirKomutu(adres));
    }
    function zorlaKapat(adres, pidler) {
        const komut = Hesap.zorlaKapatKomutu(adres, pidler);
        if (komut !== "") {
            calistirici.connectSource(komut);
        }
    }
    function at(adresler) {
        const komut = Hesap.copeAt(adresler);
        if (komut !== "") {
            calistirici.connectSource(komut);
        }
    }
    // Klasör dock açıldığında henüz yoksa (hiç dosya silinmemiş) model onu sonradan fark etmez,
    // Dock.qml fare her geldiğinde yeniden baktırır
    function yenile() {
        if (klasor.count === 0) {
            klasor.folder = "";
            klasor.folder = yol;
        }
    }

    FolderListModel {
        id: klasor
        folder: cop.yol
        showHidden: true
        showDirs: true
        showDotAndDotDot: false
    }
    Plasma5Support.DataSource {
        id: calistirici
        engine: "executable"
        onNewData: (kaynak, veri) => {
            disconnectSource(kaynak);
            // kdialog'da "Vazgeç" 1 döndürür, hata değildir. arristo-kaldir sonucu kendi penceresinde söyler
            const kod = veri["exit code"];
            if (kod !== 0 && !(kod === 1 && kaynak === cop.bosaltKomutu) && !kaynak.startsWith("/usr/bin/arristo-kaldir ")) {
                console.warn("org.arristo.dock: çöp işlemi olmadı (" + kod + "): " + veri["stderr"]);
            }
            cop.yenile();
        }
    }
}
