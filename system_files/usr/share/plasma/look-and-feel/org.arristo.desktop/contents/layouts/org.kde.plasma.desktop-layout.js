// Arristo masaüstü düzeni: üstte ince çubuk, altta küçük dock

// Üst çubuk
var ust = new Panel;
ust.location = "top";
ust.height = Math.round(gridUnit * 1.7);
ust.lengthMode = "fill";
ust.floating = false;
ust.addWidget("org.arristo.ustbar");
ust.addWidget("org.kde.plasma.appmenu");
ust.addWidget("org.kde.plasma.panelspacer");
var saat = ust.addWidget("org.kde.plasma.digitalclock");
saat.currentConfigGroup = ["Appearance"];
saat.writeConfig("showDate", true);
saat.writeConfig("dateDisplayFormat", 1);
ust.addWidget("org.kde.plasma.panelspacer");
ust.addWidget("org.arristo.modlar");
ust.addWidget("org.kde.plasma.systemtray");

// Dock
var yeniDock = typeof knownWidgetTypes !== "undefined" && knownWidgetTypes.indexOf("org.arristo.dock") >= 0;
var dock = new Panel;
dock.location = "bottom";
dock.height = yeniDock ? 56 : Math.round(gridUnit * 3);
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "none";  // hep görünür, pencereler üstüne binmez
// Kurulu olmayan program boş simge bırakır. Firefox ilk açılışta sonradan kurulur,
// o zaman dock'a arristo-gorunum ekler.
var baslaticilar = ["applications:io.github.kolunmi.Bazaar.desktop"];
baslaticilar.push(applicationExists("org.arristo.Dosyalar.desktop")
    ? "applications:org.arristo.Dosyalar.desktop" : "preferred://filemanager");
if (applicationExists("org.mozilla.firefox.desktop")) {
    baslaticilar.push("applications:org.mozilla.firefox.desktop");
}
baslaticilar.push("applications:steam.desktop");
if (yeniDock) {
    dock.opacity = "opaque";  // dock zeminini kendi çizer, bu başlatıcının arkasını kapatır
    // Başlatıcı, programlar ve çöp tek parçada. Açılamazsa arristo-dock eskisini kurar.
    var parca = dock.addWidget("org.arristo.dock");
    parca.currentConfigGroup = ["General"];
    parca.writeConfig("launchers", baslaticilar);
} else {
    var menu = dock.addWidget("org.kde.plasma.kickoff");
    menu.currentConfigGroup = ["General"];
    menu.writeConfig("icon", "arristo");
    menu.writeConfig("favoritesDisplay", 0);
    menu.writeConfig("applicationsDisplay", 0);
    menu.currentConfigGroup = ["Shortcuts"];
    menu.writeConfig("global", "Alt+F1");
    var gorevler = dock.addWidget("org.kde.plasma.icontasks");
    gorevler.currentConfigGroup = ["General"];
    gorevler.writeConfig("launchers", baslaticilar);
    dock.addWidget("org.kde.plasma.trash");
}

// Duvar kağıdı, masaüstünde simge yok
var masalar = desktopsForActivity(currentActivity());
for (var i = 0; i < masalar.length; i++) {
    masalar[i].wallpaperPlugin = "org.kde.image";
    masalar[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    masalar[i].writeConfig("Image", "file:///usr/share/wallpapers/Arristo/");
}
