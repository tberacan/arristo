// Eski dock (başlatıcı + görevler + çöp) ile org.arristo.dock arasında geçiş.
// arristo-dock başına `var ISLEM = "ad", VERI = {...};` ekleyip Plasma'ya gönderir.
// Her işlem "SONUC:" ile başlayan bir JSON satırı yazar.

var YENI = "org.arristo.dock";
var MENU = "org.kde.plasma.kickoff";
var GOREV = "org.kde.plasma.icontasks";
var COP = "org.kde.plasma.trash";

function ilk(panel, tur) {
    var w = panel.widgets(tur);
    return w.length > 0 ? w[0] : null;
}

function docklar() {
    var liste = [], p = panels();
    for (var i = 0; i < p.length; i++) {
        var w = p[i].widgets(YENI);
        for (var j = 0; j < w.length; j++) {
            liste.push({ panel: p[i], parca: w[j] });
        }
    }
    return liste;
}

// Arristo'nun eski dock'u: altta, içeriği kadar geniş, başlatıcı ile görevlerin birlikte durduğu panel.
// Kullanıcı bunu değiştirdiyse kendi düzeni vardır, otomatik geçiş ona dokunmaz (zorla: komutla istendi).
function eskiPanel(zorla) {
    var p = panels();
    for (var i = 0; i < p.length; i++) {
        var bizim = p[i].location === "bottom" && p[i].lengthMode === "fit";
        if ((bizim || zorla) && ilk(p[i], MENU) && ilk(p[i], GOREV)) {
            return p[i];
        }
    }
    return null;
}

function genel(parca) {
    parca.currentConfigGroup = ["General"];
    return parca;
}

function varMi(parca, anahtar) {
    var k = genel(parca).configKeys;
    for (var i = 0; i < k.length; i++) {
        if (String(k[i]) === anahtar) {
            return true;
        }
    }
    return false;
}

function listeOku(parca) {
    var d = genel(parca).readConfig("launchers", []), liste = [];
    if (typeof d === "string") {
        d = d.split(",");
    }
    for (var i = 0; d && i < d.length; i++) {
        if (String(d[i]).length > 0) {
            liste.push(String(d[i]));
        }
    }
    return liste;
}

var islemler = {
    // Yeni dock'u eskisinin yanına koyar, sabit programları sırasıyla taşır. Eskiye dokunmaz.
    ekle: function () {
        if (docklar().length > 0) {
            return { durum: "vardi" };
        }
        var panel = eskiPanel(VERI.zorla);
        if (!panel) {
            if (!VERI.zorla) {
                return { durum: "yok" };
            }
            panel = new Panel;
            panel.location = "bottom";
            panel.alignment = "center";
            panel.lengthMode = "fit";
            panel.floating = true;
            panel.hiding = "dodgewindows";
            panel.height = 56;
        }
        var menu = ilk(panel, MENU), gorev = ilk(panel, GOREV);
        var liste = gorev && varMi(gorev, "launchers") ? listeOku(gorev) : null;
        var simge = menu ? String(genel(menu).readConfig("icon", "arristo")) : "arristo";
        var yeni = genel(panel.addWidget(YENI));
        if (liste !== null) {
            yeni.writeConfig("launchers", liste);
        }
        yeni.writeConfig("icon", simge);
        yeni.reloadConfig();
        return { durum: docklar().length > 0 ? "eklendi" : "eklenemedi" };
    },

    // Çalışan dock bu değeri "yanit"a geri yazar
    yokla: function () {
        var d = docklar();
        for (var i = 0; i < d.length; i++) {
            genel(d[i].parca).writeConfig("yokla", VERI.soru);
            d[i].parca.reloadConfig();
        }
        return { adet: d.length };
    },
    yanit: function () {
        var d = docklar(), tamam = 0;
        for (var i = 0; i < d.length; i++) {
            if (String(genel(d[i].parca).readConfig("yanit", "")) === VERI.soru) {
                tamam++;
            }
        }
        return { adet: d.length, tamam: tamam };
    },

    // Yeni dock çalışıyor: aynı paneldeki eski üç parçayı kaldırır
    tamamla: function () {
        var d = docklar(), kalkan = 0;
        for (var i = 0; i < d.length; i++) {
            var panel = d[i].panel, turler = [MENU, GOREV, COP], yer = -1;
            for (var t = 0; t < turler.length; t++) {
                var w = ilk(panel, turler[t]);
                if (w) {
                    yer = yer < 0 ? w.index : Math.min(yer, w.index);
                    w.remove();
                    kalkan++;
                }
            }
            // Dock zeminini kendi çizer. Bu, başlatıcının arkasındaki yazıların görünmesini önler.
            panel.opacity = "opaque";
            if (yer >= 0) {
                d[i].parca.index = yer;
                // Kullanıcının seçtiği yüksekliğe dokunma, yalnızca bizim eski ölçümüzü değiştir
                if (Math.abs(panel.height - Math.round(gridUnit * 3)) <= 2) {
                    panel.height = 56;
                }
            }
        }
        return { kalkan: kalkan };
    },

    // Yeni dock'u kaldırır. Eskisi yanında duruyorsa o kalır, yoksa sabit programlarıyla yeniden kurar.
    geri: function () {
        var d = docklar();
        for (var i = 0; i < d.length; i++) {
            var panel = d[i].panel, yeni = d[i].parca;
            var liste = varMi(yeni, "launchers") ? listeOku(yeni) : VERI.varsayilan;
            var simge = String(genel(yeni).readConfig("icon", "arristo"));
            var yer = yeni.index;
            if (!ilk(panel, MENU)) {
                var menu = genel(panel.addWidget(MENU));
                menu.writeConfig("icon", simge);
                menu.writeConfig("favoritesDisplay", 0);
                menu.writeConfig("applicationsDisplay", 0);
                menu.reloadConfig();
                menu.index = yer++;
            }
            if (!ilk(panel, GOREV)) {
                var gorev = genel(panel.addWidget(GOREV));
                gorev.writeConfig("launchers", liste);
                gorev.reloadConfig();
                gorev.index = yer++;
            }
            if (!ilk(panel, COP)) {
                panel.addWidget(COP).index = yer;
            }
            yeni.remove();
            if (panel.opacity === "opaque") {
                panel.opacity = "adaptive";
            }
            if (panel.height === 56) {
                panel.height = Math.round(gridUnit * 3);
            }
        }
        return { adet: d.length };
    }
};

// Plasma adını panelleri yüklemeden önce alır. O anki boş listeden sonuç çıkarılmaz.
print("SONUC:" + JSON.stringify(panels().length === 0 && !VERI.zorla ? { durum: "bekle" } : islemler[ISLEM]()));
