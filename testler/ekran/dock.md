# Dock ve başlatıcı: gerçek imajda bakılacaklar

Hızlı ön deneme (Plasma gerekmez): `python3 testler/ekran/dock_taklit.py /tmp/dock-ekran`. Aşağıdakiler yalnızca gerçek KWin ve plasmashell ile görülebilir.

## Kayıtlar

- `journalctl --user -u plasma-plasmashell` içinde `org.arristo.dock` ile başlayan hiçbir satır olmamalı. Olursa hangi parçanın yüklenemediğini söyler.
- Aynı kayıtta `org.arristo.dock/contents/ui/` geçen `Error`, `Unable to assign`, `is not a type`, `Binding loop` olmamalı.
- `~/.config/arristo/dock-sorunlu` olmamalı, `dock-denetim` olmalı.
- Derleme kaydında `60-dock.sh` için `UYARI` satırı olmamalı (özellikle `org/kde/layershell`).

## Ekran görüntüleri (1920x1080)

1. **Duruyor.** Altta ortada tek zemin, köşeleri yuvarlak. Arkasında Plasma'nın kendi panel zemini veya gölgesi görünmemeli. Sıra: logo, programlar, çizgi, çöp.
2. **Fare ortadaki simgede, 300 ms sonra.** Simge yaklaşık 76 px, komşular kademeli küçülüyor, adı üstünde. Üst kenardan hiçbir simge kesilmemeli.
3. **Fare logoda ve çöpte.** Zemin iki uçta da simgeyi içine alacak kadar uzamalı.
4. **Hareket sırasında 3-4 kare.** Üst katman açılırken duran dock'a göre kayma, çift görüntü veya yanıp sönme olmamalı.
5. **Fare dock'tan çıktıktan 500 ms sonra.** 1 numaralı görüntüyle aynı olmalı ve üst katman penceresi kapanmış olmalı.
6. **Logoya tıklama ve Meta tuşu.** Menü dock'un üstünde ortada, büyümüş simgeler menünün üstüne binmiyor. Yeniden basınca kapanıyor.
7. **Menü açıkken "ste" yazma.** Tıklamadan arama başlıyor, Steam ilk sırada, Enter açıyor, Esc önce aramayı siler sonra kapatır.
8. **Eco modunda fare simgede.** Büyüme yok, ad yine görünüyor. Diğer modlarda zemin, vurgu ve logo moda uyuyor.
9. **%125 ve %150 ölçek.** 2 ve 4 numara yeniden.

## Davranış

- Dock'un hemen üstündeki bir pencere düğmesine tıklama pencereye gitmeli (panel yüksekliği 56 + üstte ve altta 8 px, fazlası değil).
- Program aç: nokta beliriyor. Öndeki programın simgesine tıkla: küçülüyor, simgesine doğru gidiyor. Yeniden tıkla: geri geliyor. İki pencereli programda tıklama sırayla dolaşıyor.
- Sağ tık: pencereler, "Yeni pencere", "Dock'ta tut" / "Dock'tan kaldır", "Kapat".
- Simgeyi sürükleyip sıra değiştir, oturumu kapatıp aç: sıra kalmalı.
- Pencereyi dock'un üstüne getir: dock gizlenmeli, fare alta gidince gelmeli, büyüme gizlenmeye engel olmamalı.
- Çöpe dosya bırak, "Çöp kutusunu boşalt…" soru sormalı.
- İkinci ekrana taşınan panelde büyüyen simgeler aynı ekranda açılmalı.
- Tam ekran oyunda üst katman penceresi yok olmalı.

## Geçiş

- Eski düzende (kickoff + icontasks + trash) sabit programların sırasını değiştir, oturumu yeniden aç: yeni dock aynı sırayla gelmeli, eskiler gitmeli.
- `arristo-dock eski`: üç eski parça aynı programlarla dönmeli. `arristo-dock yeni`: yeniden geçmeli.
- Bozuk dock: `Sira.qml` içine hatalı satır koyup `~/.config/arristo/dock-denetim` dosyasını sil, oturumu yeniden aç. 1 dakika içinde eski dock ve bir bildirim gelmeli.
