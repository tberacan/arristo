# Renk noktaları: gerçek masaüstünde bakılacaklar

Birim testleri eklentiyi sahte KIO ile dener. Aşağıdakiler ancak gerçek imajda, Dolphin açıkken görülür.

## Derleme günlüğü

- [ ] `Renk noktası eklentisi hazır (Qt ..., KIO ...)` yazıyor, `UYARI: renk noktası` yazmıyor
- [ ] `/usr/lib64/qt6/plugins/kf6/overlayicon/arristo_renk_noktasi.so` var
- [ ] Son imajda `cmake`, `gcc-c++` ve `kf6-kio-devel` yok (`rpm -q` ile)
- [ ] `filenamesearch bulunamadı` uyarısı çıkmıyor

## Hazırlık (CI betiği için, oturum açık kullanıcıyla)

```bash
mkdir -p ~/renkler && cd ~/renkler
for r in kirmizi turuncu sari yesil mavi mor gri; do
    touch "$r.txt"; mkdir -p "$r-klasor"
    arristo-etiket renk "$r" "$r.txt" "$r-klasor"
done
touch renksiz.txt; mkdir dolphinden; setfattr -n user.xdg.tags -v Mavi dolphinden
dolphin ~/renkler &
```

## Ekran görüntüleri

1. **Simge görünümü:** yedi `.txt` dosyasının sol altında kendi renginde nokta var, `renksiz.txt` temiz.
2. **Klasörler:** boyalı klasörde sadece simgenin kendi noktası var, ikinci bir nokta yok. `dolphinden` klasörünün simgesi boyanmamış, sol altında mavi nokta var.
3. **Yazı yok:** yeni kullanıcıda dosya adının altında "Kırmızı" gibi renk adı yazmıyor.
4. **Boylar:** en küçük, orta ve en büyük yakınlaştırmada nokta seçiliyor. Ayrıntı ve sıkışık görünümde de bak.
5. **Açık renk düzeni:** nokta açık zeminde de okunuyor.
6. **Canlı değişim:** pencere açıkken `arristo-etiket renk mavi kirmizi.txt`, 1 saniye sonra nokta mavi. `arristo-etiket kaldir kirmizi.txt`, nokta kayboluyor (yenilemeden).
7. **Sağ tık menüsü:** "Renk ver" satırında üç renkli simge var (tek kırmızı nokta değil), alt menünün başında boş çizgi yok.
8. **Kısayol oku ve nokta birlikte:** `ln -s mavi.txt kisayol`; ok ile nokta farklı köşelerde.
9. **Arama:** Bilgisayar penceresinden "mavi" ara, Dolphin sonuçları listeliyor ve noktalar orada da var.

## Güncelleme yapan kullanıcı

- [ ] Önceki sürümde renk adı yazıyordu; güncellemeden sonraki ilk girişte yazı kalkıyor, nokta geliyor.
- [ ] Kullanıcı görünüm ayarını kendisi değiştirdiyse ayarı aynı kalıyor.
