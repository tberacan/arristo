// Var olan masaüstüne tek tek parça ekler. arristo-gorunum bunu Plasma'ya gönderir.
// Başına `var PARCA = "ad";` satırı eklenir. Her parça şunlardan birini döndürür:
//   "tamam": iş bitti (veya yapılacak bir şey yok), bir daha denenmez
//   "bekle": şimdi olmadı, sonraki oturumda yeniden denenir

var FIREFOX = "applications:org.mozilla.firefox.desktop";
var DOSYALAR = "applications:org.kde.dolphin.desktop";
var ESKI_DOSYALAR = "applications:org.arristo.Dosyalar.desktop";

// Üst çubuğumuz: sistem tepsisi olan üst panel, yoksa ilk üst panel
function ustPanel() {
    var hepsi = panels();
    var aday = null;
    for (var i = 0; i < hepsi.length; i++) {
        if (hepsi[i].location !== "top") {
            continue;
        }
        if (hepsi[i].widgets("org.kde.plasma.systemtray").length > 0) {
            return hepsi[i];
        }
        aday = aday || hepsi[i];
    }
    return aday;
}

function panelVar(tur) {
    var hepsi = panels();
    for (var i = 0; i < hepsi.length; i++) {
        if (hepsi[i].widgets(tur).length > 0) {
            return true;
        }
    }
    return false;
}

// Sabit programların durduğu parça: bizim dock, yoksa Plasma'nınki. İkisi de "launchers" kullanır.
function dockGorevleri() {
    var hepsi = panels();
    var turler = ["org.arristo.dock", "org.kde.plasma.icontasks"];
    for (var t = 0; t < turler.length; t++) {
        for (var i = 0; i < hepsi.length; i++) {
            var bulunan = hepsi[i].widgets(turler[t]);
            if (bulunan.length > 0) {
                return bulunan[0];
            }
        }
    }
    return null;
}

function baslaticilariOku(dock) {
    dock.currentConfigGroup = ["General"];
    var deger = dock.readConfig("launchers", []);
    if (typeof deger === "string") {
        deger = deger.split(",");
    }
    var liste = [];
    for (var i = 0; deger && i < deger.length; i++) {
        if (String(deger[i]).length > 0) {
            liste.push(String(deger[i]));
        }
    }
    return liste;
}

function baslaticilariYaz(dock, liste) {
    dock.currentConfigGroup = ["General"];
    dock.writeConfig("launchers", liste);
    dock.reloadConfig();
}

function dosyaMi(baslatici) {
    return baslatici.indexOf("preferred://filemanager") >= 0
        || baslatici.indexOf(ESKI_DOSYALAR) >= 0
        || baslatici.indexOf(DOSYALAR) >= 0;
}

var parcalar = {
    // Logo ve öndeki programın adı, en solda
    ustbar: function () {
        if (panelVar("org.arristo.ustbar")) {
            return "tamam";
        }
        var panel = ustPanel();
        if (!panel) {
            return "tamam";
        }
        panel.addWidget("org.arristo.ustbar").index = 0;
        return panelVar("org.arristo.ustbar") ? "tamam" : "bekle";
    },

    // Mod düğmesi, sistem tepsisinin hemen solunda
    modlar: function () {
        if (panelVar("org.arristo.modlar")) {
            return "tamam";
        }
        var panel = ustPanel();
        if (!panel) {
            return "tamam";
        }
        var tepsi = panel.widgets("org.kde.plasma.systemtray");
        var sira = tepsi.length > 0 ? tepsi[0].index : -1;
        var dugme = panel.addWidget("org.arristo.modlar");
        if (sira >= 0) {
            dugme.index = sira;
        }
        return panelVar("org.arristo.modlar") ? "tamam" : "bekle";
    },

    // Dock'taki dosya düğmesi doğrudan Dosyalar'ı (Dolphin) açsın, aradaki eski pencere kalktı
    dosyalar2: function () {
        if (!applicationExists("org.kde.dolphin.desktop")) {
            return "bekle";
        }
        var dock = dockGorevleri();
        if (!dock) {
            return "tamam";
        }
        var eski = baslaticilariOku(dock);
        var yeni = [];
        var yerlesti = false;
        var degisti = false;
        for (var i = 0; i < eski.length; i++) {
            if (!dosyaMi(eski[i])) {
                yeni.push(eski[i]);
            } else if (!yerlesti) {
                yerlesti = true;
                degisti = degisti || eski[i] !== DOSYALAR;
                yeni.push(DOSYALAR);
            } else {
                degisti = true;
            }
        }
        if (degisti) {
            baslaticilariYaz(dock, yeni);
        }
        return "tamam";
    },

    // KDE'nin büyük mikrofon simgesi oka basınca açılan listeye iner, yerine küçük ışık yanar (org.arristo.modlar)
    mikrofon: function () {
        var panel = ustPanel();
        var tepsi = panel && panelVar("org.arristo.modlar") ? panel.widgets("org.kde.plasma.systemtray") : [];
        if (tepsi.length === 0) {
            return "tamam";
        }
        // Plasma 6.8'de tepsinin ayarı kendi içindedir, eskiden ayrı bir kaptaydı
        tepsi[0].currentConfigGroup = [];
        var kap = Number(tepsi[0].readConfig("SystrayContainmentId", 0));
        var ic = kap > 0 && desktopById(kap) || tepsi[0];
        ic.currentConfigGroup = ["General"];
        var deger = ic.readConfig("hiddenItems");
        var gizli = (Array.isArray(deger) ? deger : String(deger || "").split(",")).filter(function (x) { return x !== ""; });
        if (gizli.indexOf("plasmashell_microphone") < 0) {
            gizli.push("plasmashell_microphone");
            ic.writeConfig("hiddenItems", gizli);
            ic.reloadConfig();
        }
        return "tamam";
    },

    // Dock eskiden pencere gelince kaçıyordu, artık sabit. Yalnız bizim eski ayarımız
    // değişir, kullanıcının kendi seçtiği başka bir gizleme biçimine dokunulmaz.
    sabitdock: function () {
        var hepsi = panels();
        for (var i = 0; i < hepsi.length; i++) {
            if (hepsi[i].location === "bottom" && hepsi[i].hiding === "dodgewindows") {
                hepsi[i].hiding = "none";
            }
        }
        return "tamam";
    },

    // Firefox sonradan kurulduğu için dock'a sonradan girer
    tarayici: function () {
        if (!applicationExists("org.mozilla.firefox.desktop")) {
            return "bekle";
        }
        var dock = dockGorevleri();
        if (!dock) {
            return "tamam";
        }
        var liste = baslaticilariOku(dock);
        var yer = liste.length;
        for (var i = 0; i < liste.length; i++) {
            if (liste[i].indexOf("preferred://browser") >= 0 || liste[i].indexOf(FIREFOX) >= 0) {
                return "tamam";
            }
            if (dosyaMi(liste[i])) {
                yer = i + 1;
            }
        }
        liste.splice(yer, 0, FIREFOX);
        baslaticilariYaz(dock, liste);
        return "tamam";
    }
};

// Plasma panelleri henüz yüklemediyse sonraki oturumda yeniden dene
print("SONUC:" + (panels().length === 0 ? "bekle" : parcalar[PARCA]()));
