"""Dock'u ve başlatıcıyı Plasma olmadan çalıştırır: org.kde.* yerine küçük taklitler koyar.

    python3 testler/ekran/dock_taklit.py çıktı_klasörü [senaryo ...]

Gereken: Xvfb, libXtst, qml6 (qml6-module-qtquick, -controls, -layouts, -window) ve imagemagick.
Gerçek Plasma'nın yerini tutmaz: panelin, KWin'in ve gerçek modellerin davranışı burada yok.
Yakaladığı şeyler: QML'in yüklenmesi, hesaplar, fare ve klavye, görünüm.
"""
import ctypes
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
PAYLAS = KOK / "system_files/usr/share"
PARCA = PAYLAS / "plasma/plasmoids/org.arristo.dock/contents"
QML = next((q for q in ("/usr/lib/qt6/bin/qml", shutil.which("qml6") or "") if q and Path(q).exists()), None)
GENISLIK, YUKSEKLIK = 1440, 900

# Taklit modüller: {modül: {tür: gövde}}. "!" ile başlayan tür tekildir (singleton).
MODULLER = {
    "org.kde.plasma.plasmoid": {
        "PlasmoidItem": """import QtQuick
Item { property bool expanded: false; property bool activationTogglesExpanded: false
    property string toolTipMainText; property string toolTipSubText
    property Component compactRepresentation; property Component fullRepresentation; property var preferredRepresentation }""",
        "!Plasmoid": """pragma Singleton
import QtQuick
QtObject { property int status: 1; property int location: 4; property int formFactor: 2; property var sahtePanel
    property bool ayarAcildi: false
    readonly property var eylem: ({ trigger: () => ayarAcildi = true })
    function internalAction(ad) { return eylem; }
    property QtObject configuration: QtObject {
        property var launchers: ["applications:magaza.desktop", "applications:dosyalar.desktop", "applications:web.desktop", "applications:steam.desktop"]
        property string icon: "arristo"; property int buyume: 34; property string yokla: ""; property string yanit: "" }
    property QtObject containment: QtObject { property int backgroundHints: 1; property var applets: [1]
        function internalAction(ad) { return Plasmoid.eylem; } } }""",
    },
    "org.kde.plasma.core": {
        "Types": """import QtQuick
QtObject { enum Yer { Floating, Desktop, FullScreen, TopEdge, BottomEdge, LeftEdge, RightEdge }
    enum Bicim { Planar, MediaCenter, Horizontal, Vertical } enum Zemin { NoBackground, StandardBackground }
    enum Durum { UnknownStatus, PassiveStatus, ActiveStatus, NeedsAttentionStatus, RequiresAttentionStatus } }""",
        "ToolTipArea": "import QtQuick\nItem { property bool active; property string mainText; property string subText }",
    },
    "org.kde.plasma.components": {
        "Label": "import QtQuick\nText { color: \"#F1F2F3\"; font.family: \"Inter\"; font.pointSize: 10 }",
        "TextField": """import QtQuick
import QtQuick.Controls.Basic as C
C.TextField { color: "#F1F2F3"; placeholderTextColor: "#8b939b"; font.family: "Inter"; verticalAlignment: Text.AlignVCenter }""",
        "ToolButton": """import QtQuick
import QtQuick.Controls.Basic as C
C.ToolButton { id: d; contentItem: Text { text: d.text; color: "#F1F2F3"; font.family: "Inter"; font.pointSize: 10
    verticalAlignment: Text.AlignVCenter } background: Rectangle { radius: 8; color: d.hovered ? "#25303B" : "transparent" } }""",
        "ScrollBar": "import QtQuick.Controls.Basic as C\nC.ScrollBar {}",
    },
    "org.kde.plasma.extras": {
        "Menu": """import QtQuick
Item { enum Yer { FloatingPopup, TopPosedLeftAlignedPopup, TopPosedRightAlignedPopup, LeftPosedTopAlignedPopup,
        LeftPosedBottomAlignedPopup, BottomPosedLeftAlignedPopup, BottomPosedRightAlignedPopup, RightPosedTopAlignedPopup }
    enum Durum { Opening, Open, Closing, Closed }
    property var visualParent; property int placement; property int status: Menu.Closed; property var liste: []
    function addMenuItem(o) { liste.push(o); }
    function openRelative() { status = Menu.Open; console.log("MENU " + liste.map(o => o.separator ? "-" : o.text + (o.enabled ? "" : " (kapalı)")).join("|")); } }""",
        "MenuItem": "import QtQuick\nItem { property string text; property var icon; property bool separator; property bool checkable; property bool checked; signal clicked }",
    },
    "org.kde.plasma.plasma5support": {
        "DataSource": """import QtQuick
QtObject { property string engine; signal newData(string kaynak, var veri)
    function connectSource(k) { console.log("KOMUT " + k); } function disconnectSource(k) {} }""",
    },
    "org.kde.kirigami": {
        "!Units": """pragma Singleton
import QtQuick
QtObject { property int gridUnit: 18; property int smallSpacing: 4; property int largeSpacing: 8; property int longDuration: SURE
    property QtObject iconSizes: QtObject { property int small: 16; property int smallMedium: 22; property int medium: 32 } }""",
        "!Theme": """pragma Singleton
import QtQuick
QtObject { property color backgroundColor: "#0D1218"; property color textColor: "#F1F2F3"; property color activeTextColor: "#5BBEFF"
    property color neutralTextColor: "#F2B632"; property color highlightColor: "#1A77D9"
    property font defaultFont: Qt.font({ family: "Inter", pointSize: 10 }); property font smallFont: Qt.font({ family: "Inter", pointSize: 8 }) }""",
        "!ColorUtils": """pragma Singleton
import QtQuick
QtObject { readonly property int nda: 0; enum P { Dark, Light } function brightnessForColor(c) { return c.hslLightness < 0.5 ? 0 : 1; } }""",
        "Icon": """import QtQuick
Item { id: i; property var source; property string fallback; property bool roundToIconSize; property bool active
    readonly property var yollar: (YOLLAR)
    readonly property string yol: yollar[source] ?? ""
    Rectangle { anchors.fill: parent; anchors.margins: parent.width * 0.06; radius: width * 0.23; visible: i.yol === "" && !String(i.source).endsWith("symbolic")
        color: Qt.hsva((String(i.source).length * 0.13) % 1, 0.5, 0.75, 1)
        Text { anchors.centerIn: parent; text: String(i.source).slice(0, 1).toUpperCase(); color: "white"; font.pixelSize: parent.height * 0.5; font.bold: true } }
    Image { anchors.fill: parent; source: i.yol; sourceSize: Qt.size(128, 128); smooth: true; mipmap: true } }""",
    },
    "org.kde.taskmanager": {
        "ActivityInfo": "import QtQuick\nQtObject { property string currentActivity: \"a\" }",
        "!AbstractTasksModel": "",  # kur() yazar: büyük harfli rol adları QML özelliği olamaz
        "TasksModel": """import QtQuick
ListModel { id: m
    enum S { SortDisabled, SortManual } enum G { GroupDisabled, GroupApplications }
    property string activity; property bool filterByActivity; property bool filterByVirtualDesktop; property bool filterByScreen
    property int sortMode; property bool separateLaunchers; property bool launchInPlace; property bool hideActivatedLaunchers
    property int groupMode; property bool groupInline; property int groupingWindowTasksThreshold
    property bool anyTaskDemandsAttention: false; property var launcherList: []
    function makeModelIndex(i, j) { return { i: i, j: j }; }
    function rowCount(ix) { return ix ? (get(ix.i).pencereler || 0) : count; }
    function data(ix, rol) { const o = get(ix.i); if (!o) return undefined;
        if (ix.j !== undefined) return rol === 0 ? o.display + " " + (ix.j + 1) : rol === AbstractTasksModel.IsActive ? !!o.IsActive && ix.j === 0 : undefined;
        if (rol === 0) return o.display; return o[AbstractTasksModel.adlar[rol - 257]]; }
    function launcherPosition(u) { return launcherList.indexOf(String(u)); }
    function yaz(ad, ix) { console.log(ad + " " + ix.i + (ix.j === undefined ? "" : "." + ix.j)); }
    function requestActivate(ix) { yaz("GETIR", ix); } function requestToggleMinimized(ix) { yaz("KUCULT", ix); }
    function requestNewInstance(ix) { yaz("YENI", ix); } function requestClose(ix) { yaz("KAPAT", ix); }
    function requestAddLauncher(u) { console.log("EKLE " + u); } function requestRemoveLauncher(u) { console.log("CIKAR " + u); }
    function move(a, b) { const o = JSON.parse(JSON.stringify(get(a))); remove(a); insert(b, o); return true; }
    function requestPublishDelegateGeometry() {} function requestOpenUrls() {}
    function syncLaunchers() { console.log("ESITLE " + Array.from({ length: count }, (_, i) => get(i).AppName).join(",")); }
    Component.onCompleted: { const t = [["Mağaza", "io.github.kolunmi.Bazaar", 0], ["Dosyalar", "system-file-manager", 1], ["Firefox", "web-browser", 2], ["Steam", "applications-games", 0], ["Müzik", "multimedia-audio-player", 1]];
        const ad = ["magaza", "dosyalar", "web", "steam", "muzik"];
        for (let i = 0; i < t.length; ++i) { const p = t[i][2];
            append({ AppName: t[i][0], display: t[i][0], decoration: t[i][1], IsWindow: p === 1, IsGroupParent: p > 1, IsLauncher: p === 0, pencereler: p,
                IsActive: i === 1, IsStartup: false, IsDemandingAttention: i === 4, IsMinimized: false, IsClosable: p > 0, CanLaunchNewInstance: true,
                LauncherUrlWithoutIcon: "applications:" + ad[i] + ".desktop" }); } }
    onAnyTaskDemandsAttentionChanged: {} }""",
    },
    "org.kde.coreaddons": {"KUser": "import QtQuick\nQtObject { property string fullName: \"Bera\"; property string loginName: \"bera\" }"},
    "org.kde.plasma.private.kicker": {
        "ListeModeli": """import QtQuick
ListModel { property string description; property var ogeler: []; property string ad
    function trigger(i, a, b) { console.log("CALISTIR " + ad + " " + get(i).display); return true; }
    Component.onCompleted: { for (const o of ogeler) append({ display: o[0], decoration: o[1], description: o[2] ?? "", group: o[2] ?? "", favoriteId: o[3] ?? "applications:" + o[1] + ".desktop" }); } }""",
        "RootModel": """import QtQuick
ListeModeli { property bool autoPopulate; property var appletInterface; property int appNameFormat; property bool flat; property bool sorted
    property bool showSeparators; property bool showTopLevelItems; property bool showAllApps; property bool showAllAppsCategorized
    property bool showRecentApps; property bool showRecentDocs; property bool showPowerSession; property bool showFavoritesPlaceholder; signal refreshed
    ogeler: [["Bütün programlar", "x"]]
    property var hepsi: ListeModeli { ad: "program"; description: "KICKER_ALL_MODEL"; ogeler: [["Ayarlar", "preferences-system"], ["Discord", "discord"], ["Dosya Yöneticisi", "org.kde.dolphin"], ["Dosyalar", "system-file-manager"],
        ["Ekran Görüntüsü", "spectacle"], ["Firefox", "web-browser"], ["Fotoğraflar", "gwenview"], ["Hesap Makinesi", "accessories-calculator"], ["LibreOffice Writer", "libreoffice"], ["Lutris", "lutris"], ["Mağaza", "system-software-install"],
        ["Metin Düzenleyici", "kate"], ["Müzik", "multimedia-audio-player"], ["OBS Studio", "obs"], ["Posta", "internet-mail"], ["Steam", "applications-games"], ["Takvim", "office-calendar"], ["Terminal", "konsole"]] }
    // Gerçeği gibi: autoPopulate kapalıysa refresh() çağrılana kadar boştur
    property bool dolu: autoPopulate
    function refresh() { dolu = true; refreshed(); }
    function modelForRow(i) { return dolu ? hepsi : null; } }""",
        "RunnerModel": """import QtQuick
QtObject { id: r; property var appletInterface; property bool mergeResults; property string query; property bool querying: false
    property int count: 1
    property var sonuc: ListeModeli { ad: "sonuc" }
    onQueryChanged: { sonuc.clear(); if (query.startsWith("d")) for (const o of [["Dosyalar", "system-file-manager", "Programlar"], ["Discord", "discord", "Programlar"], ["Dosya Yöneticisi", "org.kde.dolphin", "Programlar"], ["Dil ve bölge", "preferences-system", "Sistem ayarları"]]) sonuc.append({ display: o[0], decoration: o[1], group: o[2], description: "", favoriteId: "" }); }
    function modelForRow(i) { return sonuc; } }""",
        "RecentUsageModel": """import QtQuick
ListeModeli { ad: "son"; ogeler: [["Steam", "applications-games", "Oyun mağazası"], ["Notlar.odt", "accessories-text-editor", "Belgeler"], ["İndirilenler", "folder-downloads", ""], ["Ekran görüntüsü.png", "gwenview", "Resimler"], ["Firefox", "web-browser", "Web tarayıcısı"]] }""",
        "SystemModel": """import QtQuick
ListeModeli { ad: "guc"; ogeler: [["Lock", "a", "", "lock-screen"], ["Sleep", "b", "", "suspend"], ["Hibernate", "c", "", "hibernate"], ["Restart", "d", "", "reboot"], ["Shut Down", "e", "", "shutdown"]] }""",
    },
    "Qt.labs.folderlistmodel": {"FolderListModel": "import QtQuick\nListModel { property var folder; property bool showHidden; property bool showDirs; property bool showDotAndDotDot\n Component.onCompleted: append({ a: 1 }) }"},
    "QtCore": {"!StandardPaths": "pragma Singleton\nimport QtQuick\nQtObject { readonly property int genericDataLocation: 1; function writableLocation(x) { return \"file:///yok\"; } }"},
}
ROLLER = ["AppId", "AppName", "GenericName", "LauncherUrl", "LauncherUrlWithoutIcon", "WinIdList", "MimeType", "MimeData", "IsWindow", "IsStartup",
          "IsLauncher", "HasLauncher", "IsGroupParent", "ChildCount", "IsGroupable", "IsActive", "IsClosable", "IsMinimized", "IsDemandingAttention",
          "StackingOrder", "LastActivated", "CanLaunchNewInstance"]

SAHNE = """import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
Window { id: w; width: 1440; height: 900; visible: true; color: "#030406"; title: "sahne"; flags: Qt.FramelessWindowHint
    Image { anchors.fill: parent; source: "DUVAR"; fillMode: Image.PreserveAspectCrop }
    Ana { id: ana; anchors.fill: parent }
    Item { id: panel; property int alignment: Qt.AlignCenter; property int lengthMode: 1; property int offset: 0
        width: (yukle.item ? yukle.item.Layoutlar : 0) + 24; height: 72
        anchors.bottom: parent.bottom; x: Math.round((w.width - width) / 2)
        Component.onCompleted: Plasmoid.sahtePanel = panel
        Loader { id: yukle; x: 12; y: 8; height: 56; width: parent.width - 24; sourceComponent: ana.compactRepresentation; onLoaded: item.sahneyeKoy(w.contentItem) } }
    Rectangle { visible: ana.expanded; color: "#0D1218"; border.color: "#2B3743"; radius: 14; width: 920; height: 580; x: 260; y: 236
        Loader { id: menu; anchors.fill: parent; anchors.margins: 10; sourceComponent: ana.fullRepresentation; focus: true } }
    Component.onCompleted: console.log("HAZIR")
}
"""


def donustur(ad, s):
    """Taklit edilemeyen iki şeyi düzeltir: iliştirilmiş özellikler ve ayrı pencere."""
    s = re.sub(r"^(\s+)Plasmoid\.(\w+): ", r"\1property var _\2: ", s, flags=re.M)
    s = s.replace("Accessible.ignored:", "property bool _gizli:")  # eski Qt ile de çalışsın
    s = s.replace("StandardPaths.GenericDataLocation", "1").replace("Kirigami.ColorUtils.Dark", "0")
    if ad == "UstKatman.qml":
        s = s.replace("import org.kde.layershell as LayerShell\n", "").replace("\nWindow {", "\nItem {", 1)
        s = re.sub(r"^    LayerShell\.Window\.anchors:.*\n.*\n.*\n", "", s, flags=re.M)
        s = re.sub(r"^    LayerShell\..*\n", "", s, flags=re.M)
        s = s.replace("    flags: ", "    property var screen\n    property int flags: ").replace("    color: \"transparent\"", "    property color color")
        s = s.replace("    transientParent:", "    property var transientParent:").replace("    title:", "    property string title:")
        s = s.replace("    visible: false\n", "    visible: false\n    x: parent ? Math.round((parent.width - width) / 2) : 0\n    y: parent ? parent.height - height : 0\n    z: 5\n", 1)
    if ad == "Dock.qml":
        s = s.replace("dock.Window.window", "Plasmoid.sahtePanel").replace("mapToItem(null,", "mapToItem(Plasmoid.sahtePanel,")
        s = s.replace("    property var kok\n", "    property var kok\n    readonly property real Layoutlar_: olcu.uzunluk\n    function sahneyeKoy(s) { if (katman) katman.parent = s; }\n", 1)
        s = s.replace("Layoutlar_", "sahteUzunluk")
    return s


def simge_yollari():
    yol = {}
    for klasor in ("icons/Arristo/scalable/apps", "icons/Arristo/scalable/places", "icons/hicolor/512x512/apps"):
        for f in (PAYLAS / klasor).glob("*.*"):
            yol[f.stem] = f.as_uri()
    return yol


def kur(hedef, animasyon=True, bozuk=()):
    """Taklitleri ve dönüştürülmüş dock'u hedef klasöre yazar, sahnenin yolunu döndürür."""
    hedef = Path(hedef)
    for modul, turler in MODULLER.items():
        if modul in bozuk:
            continue
        d = hedef / "moduller" / modul.replace(".", "/")
        d.mkdir(parents=True)
        satirlar = [f"module {modul}"]
        for tur, govde in turler.items():
            tekil, tur = tur.startswith("!"), tur.lstrip("!")
            govde = govde.replace("SURE", "200" if animasyon else "1").replace("YOLLAR", json.dumps(simge_yollari()))
            (d / f"{tur}.qml").write_text(govde + "\n", "utf-8")
            satirlar.append(("singleton " if tekil else "") + f"{tur} 1.0 {tur}.qml")
        (d / "qmldir").write_text("\n".join(satirlar) + "\n")
    tm = hedef / "moduller/org/kde/taskmanager"
    (tm / "AbstractTasksModel.qml").write_text(
        "pragma Singleton\nimport QtQuick\nQtObject { readonly property var adlar: " + json.dumps(ROLLER) + " }\n")
    (tm / "TasksModel.qml").write_text((tm / "TasksModel.qml").read_text().replace("AbstractTasksModel.IsActive", str(257 + ROLLER.index("IsActive"))))
    ui = hedef / "ui"
    shutil.copytree(PARCA / "ui", ui)
    for f in ui.glob("*.qml"):
        f.write_text(donustur(f.name, f.read_text("utf-8")), "utf-8")
    dock = (ui / "Dock.qml").read_text("utf-8").replace(
        "readonly property var roller: TaskManager.AbstractTasksModel",
        "readonly property var roller: (" + json.dumps({r: 257 + i for i, r in enumerate(ROLLER)}) + ")")
    (ui / "Dock.qml").write_text(dock, "utf-8")
    (ui / "main.qml").rename(ui / "Ana.qml")
    sahne = ui / "Sahne.qml"
    sahne.write_text(SAHNE.replace("Layoutlar", "sahteUzunluk").replace(
        "DUVAR", (PAYLAS / "wallpapers/Arristo/contents/screenshot.jpg").as_uri()), "utf-8")
    return sahne


class Oturum:
    """Xvfb içinde sahneyi açar, gerçek fare ve klavye olayları gönderir."""

    def __init__(self, animasyon=True, bozuk=()):
        self.gecici = tempfile.TemporaryDirectory()
        sahne = kur(self.gecici.name, animasyon, bozuk)
        x11 = ctypes.CDLL("libX11.so.6")
        x11.XOpenDisplay.restype = ctypes.c_void_p
        self.x11, self.xt, self.d = x11, ctypes.CDLL("libXtst.so.6"), None
        while not self.d:  # numara doluysa Xvfb hemen kapanır, başka numara denenir
            self.ekran = f":{random.randint(100, 9999)}"
            self.x = subprocess.Popen(["Xvfb", self.ekran, "-noreset", "-nolisten", "tcp", "-screen", "0", f"{GENISLIK}x{YUKSEKLIK}x24"],
                                      stderr=subprocess.DEVNULL)
            son = time.time() + 10
            while not self.d and self.x.poll() is None and time.time() < son:
                time.sleep(0.1)
                self.d = ctypes.c_void_p(x11.XOpenDisplay(self.ekran.encode())) or None
        self.kayit = Path(self.gecici.name) / "kayit"
        with open(self.kayit, "w") as f:
            self.qml = subprocess.Popen(
                [QML, "-I", str(Path(self.gecici.name) / "moduller"), str(sahne)], stdout=f, stderr=subprocess.STDOUT,
                env={**os.environ, "DISPLAY": self.ekran, "QT_QPA_PLATFORM": "xcb", "QT_QUICK_BACKEND": "software", "QT_FORCE_STDERR_LOGGING": "1", "LC_ALL": "C.UTF-8"})
        son = time.time() + 20
        while "HAZIR" not in self.oku() and time.time() < son and self.qml.poll() is None:
            time.sleep(0.1)
        time.sleep(0.6)
        # Pencere yöneticisi yok, klavye odağını elle ver
        x11.XSetInputFocus(self.d, ctypes.c_ulong(1), 1, 0)
        self.git(700, 300)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for p in (self.qml, self.x):
            p.terminate()
            p.wait()
        self.gecici.cleanup()

    def oku(self):
        return self.kayit.read_text("utf-8", errors="replace") if self.kayit.exists() else ""

    def bekle(self, sn=0.35):
        self.x11.XSync(self.d, 0)
        time.sleep(sn)

    def git(self, x, y, sn=0.35):
        self.xt.XTestFakeMotionEvent(self.d, 0, x, y, 0)
        self.bekle(sn)

    def dugme(self, no=1, basili=None):
        for b in ((1, 0) if basili is None else (int(basili),)):
            self.xt.XTestFakeButtonEvent(self.d, no, b, 0)
            self.bekle(0.12)

    def tus(self, ad, sn=0.15):
        self.x11.XStringToKeysym.restype = ctypes.c_ulong
        kod = self.x11.XKeysymToKeycode(self.d, ctypes.c_ulong(self.x11.XStringToKeysym(ad.encode())))
        for b in (1, 0):
            self.xt.XTestFakeKeyEvent(self.d, kod, b, 0)
        self.bekle(sn)

    def resim(self, yol):
        subprocess.run(["import", "-display", self.ekran, "-window", "root", str(yol)], check=True)


def main(arg):
    cikti = Path(arg[0])
    cikti.mkdir(parents=True, exist_ok=True)
    with Oturum() as o:
        o.resim(cikti / "1-duruyor.png")
        y = YUKSEKLIK - 36
        for ad, x in (("2-sol", 558), ("3-orta", 700), ("4-sag", 880)):
            o.git(x, y)
            o.resim(cikti / f"{ad}.png")
        o.git(558, y)
        o.dugme()
        o.git(700, 200)
        o.resim(cikti / "5-baslatici.png")
        for h in "dos":
            o.tus(h)
        o.resim(cikti / "6-arama.png")
        print(o.oku())


if __name__ == "__main__":
    main(sys.argv[1:] or ["/tmp/dock-ekran"])
