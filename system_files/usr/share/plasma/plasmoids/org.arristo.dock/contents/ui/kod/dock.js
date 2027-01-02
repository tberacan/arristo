.pragma library

// Dock'un arayüzden bağımsız hesapları. testler/test_dock.py bunları node ile dener.
//
// Fare konumu her zaman DURAN dock'un ölçüsündedir. Büyümüş dizilim, farenin altındaki
// nokta yerinden oynamayacak şekilde kaydırılır. Böylece duran dock'ta hangi hücredeysek
// ekranda gördüğümüz simge de odur: tıklama hiçbir zaman komşuya gitmez.

const ETKI = 2.5;          // büyüme kaç simge uzağa yayılır
const UST_ALT = 14;        // simgenin üstünde ve altında kalan toplam boşluk
const ALT = 8;             // simgenin altı, çalışıyor noktası burada
const EN_KUCUK = 16;

// kalinlik: panelin kalınlığı, adet: logo ve çöp dahil simge sayısı, enCok: sığması gereken uzunluk
function olcu(kalinlik, adet, enCok) {
    let boy = Math.max(EN_KUCUK, Math.min(96, Math.round(kalinlik) - UST_ALT));
    let o;
    do {
        const oran = boy / 42;
        o = {
            boy: boy,
            bosluk: Math.max(2, Math.round(8 * oran)),
            kenar: Math.max(4, Math.round(10 * oran)),
            ayrac: Math.max(5, Math.round(13 * oran)),
            adet: adet
        };
        o.uzunluk = 2 * o.kenar + adet * o.boy + (adet - 1) * o.bosluk + o.ayrac;
        boy--;
    } while (enCok > 0 && o.uzunluk > enCok && boy >= EN_KUCUK);
    return o;
}

// i numaralı simgenin duran dock'taki başlangıcı. Son simge (çöp) ayraçtan sonra gelir.
function bas(o, i) {
    return o.kenar + i * (o.boy + o.bosluk) + (i === o.adet - 1 ? o.ayrac : 0);
}

function orta(o, i) {
    return bas(o, i) + o.boy / 2;
}

// Farenin üstünde durduğu simge. Boşluklar en yakın simgeye sayılır.
function hucre(o, x) {
    if (!(x >= 0 && x <= o.uzunluk)) {
        return -1;
    }
    let enYakin = 0;
    for (let i = 1; i < o.adet; ++i) {
        if (Math.abs(orta(o, i) - x) < Math.abs(orta(o, enYakin) - x)) {
            enYakin = i;
        }
    }
    return enYakin;
}

// fare: duran dock'taki konum, buyume: en çok kaç piksel, oran: 0 (duruyor) ile 1 (tam büyük) arası
function yerlesim(o, fare, buyume, oran) {
    const buyu = buyume * oran;
    const boy = [];
    const konum = [];
    const adim = o.boy + o.bosluk;
    for (let i = 0; i < o.adet; ++i) {
        const u = Math.abs(orta(o, i) - fare) / adim;
        const c = u < ETKI ? Math.cos(u / ETKI * Math.PI / 2) : 0;
        boy.push(o.boy + buyu * c * c);
    }
    let x = o.kenar;
    for (let i = 0; i < o.adet; ++i) {
        if (i === o.adet - 1) {
            x += o.ayrac;
        }
        konum.push(x);
        x += boy[i] + o.bosluk;
    }
    const uzunluk = x - o.bosluk + o.kenar;

    // Farenin altındaki nokta büyümüş dizilimde nereye gitti?
    let r0 = 0, b0 = 0, r1 = o.uzunluk, b1 = uzunluk;
    for (let i = 0; i < o.adet; ++i) {
        const kenarlar = [[bas(o, i), konum[i]], [bas(o, i) + o.boy, konum[i] + boy[i]]];
        for (const [r, b] of kenarlar) {
            if (r <= fare) {
                r0 = r;
                b0 = b;
            } else if (r < r1) {
                r1 = r;
                b1 = b;
            }
        }
    }
    const f = Math.max(0, Math.min(o.uzunluk, fare));
    const kay = f - (b0 + (r1 > r0 ? (f - r0) / (r1 - r0) * (b1 - b0) : 0));
    return {
        boy: boy,
        konum: konum.map(k => k + kay),
        bas: kay,
        son: uzunluk + kay,
        // Ayraç çizgisi: sondan bir önceki simge ile çöp arasının ortası
        ayrac: o.adet > 1 ? konum[o.adet - 1] + kay - (o.bosluk + o.ayrac) / 2 : 0
    };
}

// Büyümüş dizilim iki yana en çok bu kadar taşar
function tasma(buyume) {
    return Math.ceil(buyume * 2.6);
}

// Sürüklenen görevin yeni sırası (görevler 0'dan sayılır, logo ve çöp yerinden oynamaz)
function hedefSira(o, x) {
    const i = hucre(o, Math.max(0, Math.min(o.uzunluk, x)));
    return Math.max(0, Math.min(o.adet - 3, i - 1));
}

// --- Görevler. m: TasksModel, R: rol numaraları (TaskManager.AbstractTasksModel) ---

function pencereler(m, R, sira) {
    const ust = m.makeModelIndex(sira);
    if (!m.data(ust, R.IsGroupParent)) {
        return m.data(ust, R.IsWindow) ? [ust] : [];
    }
    const liste = [];
    for (let i = 0; i < m.rowCount(ust); ++i) {
        liste.push(m.makeModelIndex(sira, i));
    }
    return liste;
}

function enYeni(m, liste, rol) {
    let secilen, deger = -1;
    for (const p of liste) {
        const d = m.data(p, rol);
        if (d !== undefined && Number(d) > deger) {
            deger = Number(d);
            secilen = p;
        }
    }
    return secilen;
}

// Tıklama: kapalıysa aç, tek pencereyse getir ya da küçült, çok pencereyse sırayla dolaş
function tikla(m, R, sira) {
    const ust = m.makeModelIndex(sira);
    const liste = pencereler(m, R, sira);
    if (liste.length === 0) {
        m.requestActivate(ust);
        return "ac";
    }
    const etkin = liste.findIndex(p => m.data(p, R.IsActive));
    if (liste.length > 1) {
        const p = etkin >= 0 ? liste[(etkin + 1) % liste.length]
            : enYeni(m, liste, R.LastActivated) ?? enYeni(m, liste, R.StackingOrder) ?? liste[0];
        m.requestActivate(p);
        return "dolas";
    }
    if (m.data(liste[0], R.IsMinimized)) {
        m.requestToggleMinimized(liste[0]);
        m.requestActivate(liste[0]);
        return "getir";
    }
    if (etkin === 0) {
        m.requestToggleMinimized(liste[0]);
        return "kucult";
    }
    m.requestActivate(liste[0]);
    return "getir";
}

function kisalt(yazi, uzunluk) {
    const s = String(yazi ?? "").replace(/\s+/g, " ").trim();
    return s.length > uzunluk ? s.slice(0, uzunluk - 1).trimEnd() + "…" : s;
}

// Sağ tık menüsü. {yazi, simge, isaretli, is} ya da {ayrac: true} listesi döner.
function gorevMenusu(m, R, sira, kaldir, zorlaKapat) {
    const ust = m.makeModelIndex(sira);
    const liste = pencereler(m, R, sira);
    const menu = [];
    for (const p of liste) {
        // QMenu tek & işaretini kısayol sanar
        menu.push({
            yazi: kisalt(m.data(p, 0), 48).replace(/&/g, "&&") || "Adsız pencere",
            isaretli: !!m.data(p, R.IsActive),
            is: () => m.requestActivate(p)
        });
    }
    if (liste.length > 0) {
        menu.push({ ayrac: true });
    }
    if (m.data(ust, R.IsLauncher)) {
        menu.push({ yazi: "Aç", simge: "document-open-symbolic", is: () => m.requestActivate(ust) });
    } else if (m.data(ust, R.CanLaunchNewInstance)) {
        menu.push({ yazi: "Yeni pencere", simge: "window-new-symbolic", is: () => m.requestNewInstance(ust) });
    }
    const adres = m.data(ust, R.LauncherUrlWithoutIcon);
    if (adres !== undefined && String(adres) !== "") {
        if (m.launcherPosition(adres) !== -1) {
            menu.push({ yazi: "Dock'tan kaldır", simge: "window-unpin", is: () => m.requestRemoveLauncher(adres) });
        } else {
            menu.push({ yazi: "Dock'ta tut", simge: "window-pin", is: () => m.requestAddLauncher(adres) });
        }
        if (kaldir && kaldirKomutu(adres) !== "") {
            menu.push({ yazi: "Programı kaldır…", simge: "edit-delete", is: () => kaldir(adres) });
        }
    }
    // Donan pencere "kapatılamaz" görünebilir, zorla kapatma o yüzden IsClosable'a bakmaz
    if (liste.length > 0) {
        menu.push({ ayrac: true });
        menu.push({ yazi: liste.length > 1 ? "Hepsini kapat" : "Kapat", simge: "window-close-symbolic", is: () => m.requestClose(ust) });
        const pidler = liste.map(p => m.data(p, R.AppPid)).filter(p => p > 1);
        if (zorlaKapat && pidler.length > 0) {
            menu.push({ yazi: "Zorla kapat", simge: "process-stop", is: () => zorlaKapat(adres, pidler) });
        }
    }
    return menu;
}

function esitMi(a, b) {
    return a.length === b.length && a.every((x, i) => String(x) === String(b[i]));
}

function programMi(adres) {
    return /\.desktop$/.test(String(adres).split("?")[0]);
}

// Kabuğa giden tek değişken değer: tek tırnak içinde, içindeki tırnaklar kaçırılmış
function kabukTirnagi(s) {
    return "'" + String(s).replace(/'/g, "'\\''") + "'";
}

// Onay penceresini açar. Kaldırılamayan programda pencere nedenini söyler.
function kaldirKomutu(adres) {
    const a = String(adres).split("?")[0];
    return programMi(a) ? "/usr/bin/arristo-kaldir " + kabukTirnagi(a) : "";
}

function zorlaKapatKomutu(adres, pidler) {
    const a = String(adres || "").split("?")[0], p = pidler.filter(x => Number.isInteger(x) && x > 1);
    return p.length === 0 ? "" : "/usr/libexec/arristo-zorla-kapat " + kabukTirnagi(programMi(a) ? a : "") + " " + p.join(" ");
}

// Menüden ya da dock'tan gelen program. Masaüstündeki kısayol dosyası program sayılmaz, o çöpe gider.
function kuruluProgramMi(adres) {
    const a = String(adres).split("?")[0];
    return programMi(a) && (a.startsWith("applications:") || /^file:\/.*\/applications\//.test(a));
}

function copeAt(adresler) {
    const yerel = adresler.map(String).filter(a => a.startsWith("file:/"));
    return yerel.length === 0 ? "" : "kioclient move " + yerel.map(kabukTirnagi).join(" ") + " trash:/";
}
