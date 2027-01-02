# Arristo: Prompt ve Yol Haritası

İki bölüm var. Bölüm 1, projede çalışacak Claude'a verilecek prompt. Bölüm 2, sırayla yapılacak işler.

---

## BÖLÜM 1: PROMPT

Aşağıdaki metin, proje klasörüne `CLAUDE.md` adıyla konabilir veya yeni bir sohbete yapıştırılabilir.

### Rolün

Bera ile birlikte kendi Linux dağıtımını yapıyorsun. Bera kod bilmiyor ama PC donanımına hâkim. Kodu sen yazarsın, o yönlendirir ve test eder. Türkçe, sade ve samimi konuş. Her seferinde tek adım ver, komut gerekiyorsa ne yaptığını bir cümleyle açıkla.

### Hedef

Kurulduğu anda oyun oynamaya hazır, sapsade görünen, terminal bilmeyen birinin rahatça kullanabileceği ve başkalarının da kurabileceği bir masaüstü işletim sistemi.

### Kesin kurallar

1. **Terminal yok.** Kurulum, güncelleme, program ekleme, geri alma ve ayarlar fareyle yapılabilmeli. Terminal sadece acil durum içindir. Kullanıcıya terminal komutu gerektiren bir çözüm bitmiş sayılmaz.
2. **Oyun kutudan çıktığı gibi çalışır.** Steam, Proton ve ekran kartı sürücüleri hazır gelir. Steam'de Proton bütün oyunlar için açık olmalı.
3. **Sadelik önce gelir.** Bir özellik ekranı kalabalıklaştırıyorsa varsayılan olarak kapalı gelir.
4. **Bozulmaz.** Kötü bir güncellemeden sonra açılış menüsünden önceki sürüme dönülebilir.
5. **Dürüst ol.** Çalışmayan oyunu çalışıyor gibi gösterme. Denenmemiş bir şeye "tamam" deme.

6. **Her şey Türkçe.** Bera'nın kırmızı çizgisi. Türkçe seçildiğinde kurulumdan kapanışa kadar kullanıcının gördüğü hiçbir ekran İngilizce kalmaz: kurulum, giriş, menüler, ayarlar, mağaza, bildirimler, hata pencereleri, bizim yazdığımız her şey.
   - Çevirisi eksik olan sistem parçaları çevrilir, çevrilemeyenler kendi ekranımızla değiştirilir veya gizlenir (ör. Bazzite Portal ve duyuru penceresi).
   - Hazır gelen programlar seçilirken Türkçe desteği aranır ve Türkçe başlatılır.
   - Bize ait olmayan bir programda çeviri yoksa bunu gizleme, listele.
   - Varsayılanlar: Türkçe, Türkçe Q, Europe/Istanbul. Kurulumda başka dil seçilebilir.

### Teknik temel

- **Temel:** Bazzite, KDE Plasma sürümü (Fedora Atomic / bootc).
- **Şablon:** `ublue-os/image-template`
- **İki sürüm çıkar:**
  - AMD/Intel: `ghcr.io/ublue-os/bazzite:stable`
  - NVIDIA (GTX 16 ve tüm RTX): `ghcr.io/ublue-os/bazzite-nvidia-open:stable`
- **Derleme:** GitHub Actions. **İmza:** cosign.
- **Kurulum dosyası:** Şablondaki `build-disk.yml` ile ISO.
- İmaj adlarını ve şablon adımlarını işe başlamadan güncel belgelerden doğrula, değişmiş olabilir.

### Tasarım: BlackBerry + Mac, sapsade

- Üstte ince çubuk: saat, ses, ağ, pil.
- Altta ortalı, küçük dock: en fazla 6 simge.
- Masaüstünde simge yok.
- BlackBerry'den alınan ruh: koyu zemin, net tipografi, bildirimlerin tek yerde toplandığı bir merkez, klavye kısayollarıyla hızlı kullanım.
- Mac'ten alınan ruh: geniş boşluklar, tutarlı köşeler, sakin animasyonlar.
- Tek vurgu rengi. Neon ve gösterge kalabalığı yok.
- Logo, simge ve duvar kağıtları özgün olacak. Apple veya BlackBerry logosu, simgesi, fontu kullanılmaz.

### Modlar

Üst bardan tek tıkla değişir. Renk, duvar kağıdı ve logo moda göre değişir.

- **Standart:** Dengeli güç profili. Mavi, mavi logo.
- **Eco:** Güç tasarrufu profili, kısık ekran, animasyon kapalı. Yeşil logo, simgeler ve paneller yeşil.
- **Sneak:** Ses, mikrofon ve bildirimler kapalı, ekran karanlık. Kamera henüz kapatılmıyor (root gerekiyor), arayüzde kapalı deme. Siyah logo, siyah tema, simgeler gri. Adını olduğundan fazla gösterme: internet izini gizlemez, bunu arayüzde açıkça yaz.
- **Oyun:** Performans profili, rahatsız etme açık, arka plan işleri duraklar. Kırmızı logo, simgeler ve paneller kırmızı.

### Programlar

| İhtiyaç | Program | Nasıl gelir |
|---|---|---|
| Oyun | Steam, Proton, Lutris | Bazzite ile hazır |
| Epic ve GOG | Heroic Games Launcher | Flathub |
| Sohbet | Discord | Flathub |
| Yayın ve kayıt | OBS Studio | Flathub |
| Ofis | LibreOffice | Flathub |
| Müzik | Spotify | Flathub |
| Windows programları | Bottles (çift tıklanan .exe yine Arristo kurucusunda açılır) | Flathub |
| Sanal bilgisayar | GNOME Boxes, Windows ISO'sunu kullanıcı indirir. Mağazadaki 50.2 sürümünde sanal TPM yok, Windows 11 için yeni sürüm beklenecek | Flathub |
| Yerel yapay zeka | Alpaca | Flathub, ilk açılışta isteğe bağlı |

- **ArtCraft Launcher** (Adobe benzeri açık kaynak programlar: PhotoCraft, VectorCraft, FilmCraft...) hazır gelir. Kaynak: https://github.com/storytold/craft-launcher (MIT / Apache-2.0). Flatpak sürümü kullanılır, çünkü .rpm ve .deb kurulumu salt okunur sistemimize uymaz. Programların kendisi erken aşamada, bunu kullanıcıya açıkça söyle.
- Logo: Bera'nın Aristoteles amblemi, yazısız. Renk paleti: siyah, çelik, BlackBerry mavisi (#1A77D9).
- Flathub programları ISO'ya gömülmez, ilk açılışta internetten otomatik kurulur. Böylece ISO küçük kalır ve Discord, Spotify gibi kapalı programları biz dağıtmış olmayız.
- Yapay zeka modelleri büyüktür, otomatik indirilmez. İlk açılış ekranı donanıma uygun bir model önerir.

### Mağaza ve sürükle bırak kurulum

Bera'nın en önemli isteklerinden: program kurmak eskiden en zorlandığı şeydi.

- Dock'ta tek bir mağaza olur. Kaynağı Flathub, arama Türkçe çalışmalı, kurma ve kaldırma tek düğme.
- İnternetten inen dosya çift tıklanınca Mac'teki gibi bir pencere açılır: solda program, sağda "Uygulamalar", sürükleyip bırakınca kurulur.
- İndirme bitince bildirim çıkar: "Discord indi. Kurmak ister misin?" Pencerede sürüklemeye ek olarak "Kur" düğmesi de olur.
- Uygun olmayan dosyada mağazadaki karşılığı tek tıkla önerilir.
- Program Çöp Kutusu'na sürüklenince kaldırılır.
- Kabul ölçütü: Bera kimseye sormadan tek başına kurup kaldırabiliyor.
- Dosya türüne göre: Flatpak ve AppImage doğrudan kurulur. `.exe` ve `.msi` uyumluluk katmanıyla denenir. `.deb` ve `.rpm` için önce mağazadaki karşılığı önerilir.
- Kurulamayan dosyada teknik hata değil, sebebi ve ne yapılacağını söyleyen tek cümle çıkar.
- İnternetten inen dosyada kaynağa güvenilip güvenilmediği bir kez sorulur.

### İlk açılış ekranı

Birkaç sayfalık, fareyle geçilen bir karşılama:

1. Dil ve klavye (Türkçe Q ve F dahil)
2. Açık veya koyu görünüm
3. Kurulacak programlar, hepsi işaretli gelir, yapay zeka isteğe bağlı
4. Steam'e giriş
5. "Hangi oyunlar çalışır?" bilgisi

### Bilinen sınırlar

- Hikâyeli ve tek kişilik oyunların büyük kısmı Proton ile çalışır, ama hepsi garanti değildir. Kontrol yeri: ProtonDB.
- Valorant, LoL, Fortnite ve Call of Duty gibi çekirdek seviyesinde veya Linux'a kapalı anti-cheat kullanan oyunlar çalışmaz. Bunu aşmaya çalışma.
- Sanal makinede oyun performansı test edilemez, gerçek donanım gerekir.
- GTX 10 ve daha eski NVIDIA kartlar ilk sürümde desteklenmez.

### Güvenlik

- `cosign.key` asla GitHub'a yüklenmez. Sadece repo'nun gizli ayarlarında (`SIGNING_SECRET`) ve özel bir yedekte durur.
- Gerçek bilgisayara kurmadan önce yedek alınır ve diğer diskler sökülür.
- Bazzite adı ve logosu kaldırılır, "Bazzite tabanlıdır" bilgisi Hakkında ekranında kalır. Lisans metinleri korunur.

---

## BÖLÜM 2: YOL HARİTASI

### GÜNCEL SIRA (1 Ocak 2027, üç kişilik incelemeden sonra Bera onayladı)

Çalışma sırası budur. Aşağıdaki aşamalar ve fazlar ayrıntı listesi olarak durur. Sıradaki bitmeden yeni özellik eklenmez.

**2 OCAK GÜNCELLEMESİ (sanal makinede denendi, Bera'nın bilgisayarında denenecek)**

1. Donma: diske yazılmayı bekleyen veri 256 MB ile sınırlı (`75-arristo-disk.conf`), SATA SSD'de bfq (`61-arristo-disk.rules`), Steam önceliği kalktı. Donmanın nedeni kanıtlanmadı, en güçlü aday buydu
2. Ekran alıntısı `arristo-ekran-alintisi` üzerinden açılır: üst üste istekler atlanır, her açılış günlüğe yazılır (`journalctl -t arristo-ekran-alintisi`). İlk nedeni bilinmiyor
3. Oyun modu yalnız güç profilini ve dosya taramasını değiştirir. Oyunun kendisi kapanınca 3 saniyede Standart'a döner, Steam'in yardımcı süreçleri beklenmez
4. Dosyalar: Bera **A taslağını** (tek sıra) seçti. Pencere düğmeleri araç çubuğunda (`kaynak/renk-noktasi/tek_sira.cpp`), başlık çubuğu breezerc kuralıyla gizli. Taslaktan fark: araç çubuğu sol çubuğun da üstünden geçer
5. Sürüm numarası: `0.<GitHub derleme sayısı>`
6. Ctrl+Alt+Del: `arristo-guvenlik-ekrani`
7. Dock'un yanı: `masaustu/DockYani.qml`
8. Hızlı imleç: `kaynak/imlec`, KWin'in kendi efektinin değiştirilmiş hali. Derlenemezse KDE'ninki kalır

Açık kalan: kulaklık denemesi, güvenlik duvarı 1025-65535 arası kapıları açık bırakıyor (Fedora Workstation varsayılanı).

**2 OCAK GECE FAZI (sanal makinede denendi, Bera'nın bilgisayarında denenecek)**

Bera 0.18'i kurdu: arayüz hızlandı, Dosyalar'ı daha çok beğendi. Gece "ekle bunu, fazı tamamla" dedi.

- Çöpe tıklayınca Çöp Kutusu açılıyor (`CopKutusu.qml`, doğrudan Dolphin)
- Yeni simgeler: klasör, dosya, dock, başlat menüsü, Ayarlar (`araclar/simge_uret.py`, elle çizme). Bera "temel için güzel, üzerine çalışılır" dedi: her simgenin kendi rengi ve şekli olmalı, cam görünümü istemiyor
  - TUZAK: KDE bulamadığı adı sondan kısaltıp önce bizim temada arar. Bizde `audio-x-generic` durursa hoparlör yerine müzik dosyası çıkıyor. `98-simgeler.sh` bunu önlüyor, yeni simge eklenince üst çubuğa da bakılmalı
- Ses Geçişi simgesi Ayarlar'dan gizlenip açılıyor. Mikrofon kullanılınca üst çubukta turuncu küçük ışık yanıyor, üstüne gelince kullanan program yazıyor. KDE'nin büyük mikrofon simgesi gizleniyor (kimliği `plasmashell_microphone`). Ayar en geç bir sonraki oturumda geçerli olur
- Dosyalar: küçült, büyüt, kapat düğmeleri dar pencerede taşma menüsüne düşüyordu, artık hep sağ üstte. İlk açılış boyu büyüdü
- Kaldırılanlar: btrfs-assistant, cardwire-gui, kdebugsettings, khelpcenter paketleri. Bazzite Portal, Documentation, Discourse, Bold Brew, Akonadi, Cartes, btop, nvtop gibi girişler "Uygulama Seç"ten de kalktı (`99-temizlik.sh`, `40-masaustu.sh`). Waydroid duruyor
- `kioworker` çökmesi: küçük resim üreten yardımcı, işini bitirip kapanırken çöküyor (Qt yazı tipi temizliği sırasında kapatma sinyali). Bizim kodumuz değil, çökme kayıtları hep kapanış anında. Düzeltilmedi, izlenecek

**2 OCAK GÜNDÜZ FAZI**

- **Disk Ekle** (`arristo-disk`, `arristo_disk.py`, yetkili `arristo-disk-yardimci`): ikinci diski ext4 oyun diski yapar, `/var/mnt/oyunlar`. Windows, sistem, USB, şifreli disk reddedilir, içi gösterilir, SİL yazdırılır, şifre sorulur
- **Oyunum çalışır mı?** (`arristo-oyunum`): liste değil tek cevap (Bera: "ne Netflix ne forum gibi"). Kaynak: Are We Anti-Cheat Yet (MIT), ProtonDB açık verisi (ODbL), Steam. Veri her gece GitHub'da yenilenir (`oyun-verisi.yml` > `oyun-verisi` dalı), sistem güncellemesi gerekmez. Bera'nın denedikleri `oyun/denenenler.json`: yeni oyun deneyince oraya bir satır ekle
- **Donanım Denetimi** (`arristo-donanim`), **Windows'a geç** (`arristo-windows`, UEFI BootNext), dock'ta "Dock'u gizle", çöpe sürükleyerek kaldırma
- Güvenlik duvarı bölgesi `Arristo`: 1025-65535 artık dışarıya kapalı. Arkadaşa LAN sunucusu açan oyunlarda izin gerekebilir
- Mağaza'yı önceden hazırlama denendi, işe yaramadı: Bazaar hizmeti penceresizken 6 saniyede kapanıyor ve bir şey saklamıyor. Steam indirirken yavaş açılması çözülmedi

**2 OCAK ÖĞLE FAZI** (0.20'den sonra)

- Oyunum çalışır mı: görselli katalog (yalnız tuşla açılır, kapaklar Steam'den o an gelir, pakete girmez), "Senin bilgisayarında" kutusu (`arristo_guc.py`, `donanim.json`)
- Fortnite hazırlığı (`arristo-fortnite`): Bazzite'ın `ujust check-anticheat` aracı Türkçe adım adım. Gerçek bilgisayarda denenmedi
- Windows'tan taşın (`arristo-tasin`): Windows diski salt okunur bağlanır, belgeler ve kayıtlar kopyalanır
- Konsol modu (`arristo-konsol`, mod menüsünün altında): Steam tam ekran (`bazzite-steam-bpm`) + KWin `gamecontroller` eklentisi + Plasma Keyboard. Sanal kolla denendi, gerçek kol ve Steam tam ekranı Bera'da denenecek. Steam açıkken kolu Steam yönetir, KWin karışmaz. Ekran klavyesi başlat menüsünde ve Firefox'ta kendiliğinden çıkıyor, Arristo'nun kendi pencerelerinde (GTK4) çıkmıyor: `GTK_IM_MODULE=wayland` denendi, fark etmedi. Sıradaki deneme: yazı alanına gelince KWin'e `forceActivate` demek. Gamescope oturumu kullanılmadı: RTX 3060'ta açılmadığı bildirilmiş

**2 OCAK ÖĞLEDEN SONRA** (0.21'den sonra)

- Katalog: ışık kapağın altındaki koyu şeritte, yanında durumu (Bera köşedeki düz noktayı "baştan savma" buldu, ışık kalsın istedi). Kapağa basınca ayrıntı sayfası: nasıl açılır, hangi ayar kaç kişide çalışmış, çıkan sorunlar (`arristo_ayrinti.py`, `ayrinti.json`). Steam'de olmayan dört oyunun kapağı Microsoft Store'dan. Görseller 100 MB ve 30 günle sınırlı
- Kendiliğinden güncelleme: Ayarlar > Güncelleme'de "kendiliğinden indir" ve "kendiliğinden kur". `arristo-guncelleme-bak.timer` saatte bir bakar, uupd'yi de o çalıştırır (uupd.timer kapalı). Eco, Sneak, Oyun modunda, oyun açıkken, pilde ve sınırlı bağlantıda inmez, inerken geçilirse durur. Haber `arristo-guncelleme-haber` ile bildirim olur
- **Sneak = Tor** (Bera istedi, 2 Ocak): Sneak açılınca bütün bilgisayar Tor'dan çıkar. Duvar (`duvar.nft`) Tor'dan önce kurulur, Tor koparsa internet kesik kalır ve bildirim nedenini söyler. Baştan hiç bağlanamazsa internet normale döner ve Tor Browser önerilir. Ayarlar > İnternet'ten kapatılır. Sanal makinede sızıntı denendi: UDP, ping, IPv6, kök kullanıcı, DNS. Türkiye'de internet sağlayıcıları Tor'u engelleyebilir, Bera'nın evinde denenecek
- Ekran testlerinin sonucu `ekran-sonuc-<deneme adı>` dalında, kurulumunki `kur-sonuc` dalında

**KURULUM FAZI** (sanal makinede bitti, gerçek USB ile denenmedi, `kurulum-usb/`, deneme dalı `kur/ilk`): Anaconda yerine kendi ekranımız. Küçük canlı USB, GTK4 pencere, diske `bootc install to-filesystem --source-imgref registry:ghcr.io/tberacan/arristo[-nvidia]`. Sürüm ekran kartından seçilir, internetten hep en yenisi gelir, ilerleme yüzdesi gerçek. Windows, NTFS ya da BitLocker bulunan disk seçilemez ya da ayrı onay ister, kurulum USB'si listede görünmez, yalnız tek diske dokunulur. Şimdiki çevrimdışı ISO yedek olarak kalır.

Kurulum denemesi, 2 Ocak (run 53315644735): boş diske baştan sona kuruldu (açılış dahil 11 dakika, 5,1 GB indirme), sahte Windows diski bayt bayt aynı kaldı, kurulan sistem diskten açıldı, hesap çalıştı, karşılama geldi. Ad ve şifre kutularında Enter sıradakine geçer. Denenmedi: gerçek USB, gerçek ekran kartı ve Secure Boot, Wi-Fi ile kurulum, NVIDIA sürümü, dolu diskin üstüne kurma. Küçük kusur: ilk girişte Steam'in indirme penceresi karşılamadan önce açılıyor.

**SIRADAKİ**

1. Bera'dan: Steam oyun indirirken donma var mı, kulaklık takılıyken Ses Geçişi nasıl
2. Simgeleri geliştirme
3. İmza, birim testlerinin GitHub'da çalışması
4. Fortnite'ı gerçek bilgisayarda denemek
5. Kurulum USB'sini gerçek bilgisayarda denemek (boş bir disk gerekir)
6. Sneak + Tor'u Bera'nın internetinde denemek

Oyun ekranındaki "yapımcı denedi" yazısı resmi ve tek cümle: "Arristo'nun yapımcısı da denedi, çalıştı." Şakalı cümle yok (Bera, 2 Ocak).

İkinci disk ekleme de denenecek: araç GNOME Diskler (`gnome-disk-utility`), KDE Partition Manager Bazzite'ta yok.

**1. Güvenli yayın**

- [~] Her sürüm önce sanal makinede açılır, geçemezse `latest` olmaz (`build.yml` > `dene_yayinla`, kontroller `makine.py` > `kapi`)
- [ ] Birim testleri de GitHub'da kendiliğinden çalışsın. 1 Ocak'ta derlenen imajın içinde denendi: gerçek KDE araçları beklediği için 12 dakika sürüp takıldı, ayrı ortam gerekiyor. `test_ses` çözücü farkından kalıyor
- [ ] İmza: anahtar, çevrimdışı yedek, sistemin imzayı denetlemesi. Sıra önemli: önce imzalı yayın, sonra denetleyen sistem, yoksa kullanıcı güncelleme alamaz
- [ ] GitHub hesabında iki adımlı giriş (Bera yapacak). İmzanın yerini tutmaz: biri hesabı, öbürü dosyanın bizden geldiğini korur
- [ ] Derleme uyarıları ayrılsın: önemliyse yayın dursun, süsse Türkçe özet gelsin
- [ ] "Son iyi sürümü sabitle" ve geri dönüşün sanal makinede denenmesi

**2. Gerçek bilgisayarda oyun**

- [x] Bera 1 TB HDD'sini ekledi (1 Ocak, "sorun yok"). HDD yavaş: yeni ve büyük oyunlar SSD'de
- [ ] En az 5 oyun (Hades tamam. Subnautica tamam: 1 Ocak, RTX 3060, 144 FPS, Bera "stabil" dedi. Witcher 3 açıldı: 1 Ocak, High ayar, FSR, DLSS ve ışın izleme kapalı, 60 FPS dolayında. Öncesinde Remastered 5.02 siyah ekran veriyordu, 5.01'e dönüldü. FSR açıkken 80 FPS dolayında, takılma yok. DLSS'i oyun Linux'ta kendisi kapatıyor. Hangisinin düzelttiği ayrılmadı: sürüm mü, kapatılan ayarlar mı)

**3. Küçük düzeltmeler**

- [~] Ekran varsayılan olarak 20 dakikada kapansın. Denenecek: film ve oyun koluyla oynarken kapanmamalı. Dizüstünde pilde kilit de normale dönsün
- [~] **Sade Ayarlar** (`arristo-ayarlar`, Win+I): dokuz başlık, KDE'nin bütün ayarları "Gelişmiş ayarlar" düğmesinde
- [~] DNS seçimi karşılamada ve Ayarlar'da: Cloudflare, Google, Quad9, AdGuard, internet sağlayıcı. Yeni DNS yanıt vermezse eskisi geri konur (`arristo-dns-yardimci`)
- [~] Karşılama kısaldı: mod sayfası kalktı, kulaklık sayfası yalnız USB alıcı takılıysa çıkar. Bottles ve Boxes "İstersen" bölümünde
- [~] SteamSetup.exe, Epic, GOG ve Firefox dosyaları için "zaten kurulu, aç". Dosyaya sağ tıkta "Kur", indirme bildirimi kendiliğinden kaybolmaz
- [~] **Dosyalar** (Bera, 1 Ocak): ayrı Bilgisayar penceresi kaldırıldı, doğrudan Dolphin açılır. Üstte Windows gibi iki sıra çubuk, solda Mac gibi yerler, diskler ve renkler (`arristo_dosya.sol_cubuk`, `kxmlgui5/dolphin/dolphinui.rc`). Renkler Baloo dizinini kullanır
- [ ] **Sürüm numarası** (Bera, 1 Ocak akşamı): Güncelleme ekranında sayılı sürüm kodu olsun. Hangi sürümde olduğu ve gelen güncellemenin numarası ilk bakışta anlaşılsın
- [x] Sağ tıkta Yenile: Bera'nın bilgisayarında var, adı "Masaüstünü Yenile". Büyük ihtimalle "Yenile" diye aradığı için görmemişti
- [ ] **Fareyi sallayınca büyüyen imleç** (Bera beğendi, "daha akıcı olsun"): geç büyüyor, geç küçülüyor. KWin `shakecursor` eklentisi. Büyüme `kwinrc` > `Effect-shakecursor` içindeki Sensitivity ve TimeInterval ile hızlanır. Küçülmeden önceki 2 saniye ve 0,2 saniyelik canlandırma kodda sabit, kısaltmak için eklentiyi kendimiz derlemeliyiz
- [ ] **Dock'un iki yanındaki boşluk masaüstünü göstersin** (Bera, 1 Ocak akşamı, "mac gibi"): pencere ekranı kaplarken dock'un sağında ve solunda masaüstü görünüyor. Oraya tıklanınca pencereler kenara çekilsin, yeniden tıklanınca geri gelsin. Masaüstüne sağ tık menüsü bozulmamalı
- [ ] **HATA: Ekran alıntısı (Spectacle) kendiliğinden açıldı** (Bera, 1 Ocak 22:29): istemeden açıldı, kapatınca yeniden açıldı, sağ ve sol tık çalışmadı. Zorla kapat ancak çok geç kapatabildi. Ne zaman olduğu (oyundan çıkınca mı, hangi tuştan sonra mı) bulunacak
- [ ] **Ctrl+Alt+Delete ekranında Görev Yöneticisi** (Bera, 1 Ocak akşamı): Windows'taki gibi kilitle, oturumu kapat, görev yöneticisi seçenekleri. Sistem yoğunken de açılabilmeli
- [ ] **Yavaş diskte indirme masaüstünü dondurmasın.** Bera'nın Arristo SSD'si ilk nesillerden, yavaş ve çok çalışmış (iki M.2 Windows'ta, boş yer yok). Uzun süreli yazmada sistemin takılması büyük ihtimalle bundan, daha doğrulanmadı. Yapılacak: bellekte biriken yazmayı sınırlamak, indirmenin disk önceliğini düşürmek, yavaş diskte denemek
- [ ] Steam indirirken Mağaza açılsın

**4. Gerçek Oyun modu** (Bera: "neredeyse her şeyi durdurup bütün performansı oyuna vermeli")

- [~] Oyun açılınca kendiliğinden girer, kapanınca Standart'a döner (`arristo-oyun-izleyici`: Steam, Heroic, Lutris). Eco ve Sneak'teyken karışmaz. Yükleme takılmasın diye renkler değişmez
- [~] Oyun sürerken durur: bildirimler, dosya tarama, otomatik güncelleme. Ekran kapanmaz, güç profili en yüksek
- [~] İşlemci ve diskte sıra önce oyunun (CPUWeight, IOWeight 500)
- [~] Win+G: FPS, ekran kartı, işlemci, sıcaklık, bellek (MangoHud, yalnız Steam oyunları). Ayarlar > Oyun'dan kapatılır
- [ ] **Oyundan çıkınca Standart'a geç dönüyor** (Bera, 1 Ocak akşamı). Witcher 3'ten çıkınca geç de olsa döndü, Subnautica'da dönmemişti (o sırada sistem donuyordu). Kod en az 6 saniye bekliyor, buna oyunun arkada kapanma süresi ekleniyor. Hızlandırılacak, takılı kalan süreç de ele alınacak
- [x] Göstergede işlemci ve sıcaklıklar var, Bera sonradan gördü
- [ ] **ACİL: sistem donuyor** (Bera, 1 Ocak 22:30, son güncellemeden sonra): pencereler grileşiyor, sonra fare imleci bile takılıyor. O sırada Witcher 3 iniyordu, Subnautica kapanmıştı, mod "Oyun"da kalmıştı, Ses Geçişi yeni açılmıştı. Fare de donduğu için yalnız CPU/IO önceliğiyle açıklanamaz. Bakılacaklar: bellek dolması, disk, NVIDIA sürücüsü, MangoHud, KWin
- [ ] Oyun modu hafiflesin (Bera: "bu kadar da kısmayalım"). Steam'in bütününe verilen CPU/IO önceliği kalksın: indirme de o önceliği alıyor
- [ ] Heroic oyunlarında gösterge. Arka plandaki tarayıcı gibi programları dondurma seçeneği
- [ ] Kazanç aynı oyunda modlu ve modsuz ölçülsün. Ölçülmeden "şu kadar hızlandırır" yazılmaz
- [ ] HDR, değişken yenileme hızı ve oyun kolu deneme sayfası

**5. Kurulum güvenliği ve donanım tanıma:** Windows diskini yanlışlıkla silmeme, USB'yi listeden gizleme, doğru sürücü

**6. Bir arkadaşa denetme:** içinde önemli dosya olmayan bir bilgisayarda, yardım etmeden izlenir

**7. Arristo'yu farklı yapanlar**

- [ ] "Oyunum çalışır mı?": oyun adı yazılır, yeşil / sarı / kırmızı sonuç ve Türkçe sebebi çıkar. Veri kaynağının kullanım koşulu önce kontrol edilir
- [ ] "Windows'tan taşın": eski diskteki dosya, oyun ve kayıtları kopyalar, eski diske asla yazmaz
- [ ] Kapat menüsünde "Windows'ta yeniden başlat" (yalnız Windows varsa)

**8. Kurulum ekranının güzelleştirilmesi, site, dağıtım, lisans ve marka kontrolü**

---

Bir aşamanın "Bitti sayılır" şartı sağlanmadan sonrakine geçilmez. `[~]`: yazıldı, gerçek sistemde henüz denenmedi.

### Aşama 0: Hazırlık

- [x] Sistemin adını seç: Arristo
- [x] GitHub hesabı aç
- [ ] VirtualBox kur, BIOS'ta SVM Mode'un açık olduğunu kontrol et
- [ ] 100 GB boş alan ayır

**Bitti sayılır:** Ad belli, VirtualBox açılıyor.

### Aşama 1: Boş ama bizim olan sistem

- [x] Temeli Bazzite yap, sistem adını değiştir
- [x] `arristo` adında repo aç, dosyaları yükle
- [x] İlk derlemeyi çalıştır

**Bitti sayılır:** GitHub'da yeşil tik var.

### Aşama 2: İlk ISO

- [x] AMD/Intel sürümünün ISO'sunu çıkar
- [x] Sanal makineye kur (EFI açık, 8 GB RAM, 80 GB disk)
- [ ] Snapshot al

**Bitti sayılır:** Sistem sanal makinede kendi adıyla açılıyor.

### Aşama 3: Görünüm

- [ ] Logo, renk, duvar kağıdı
- [ ] Üst çubuk ve dock
- [ ] Açılış ve giriş ekranı

**Bitti sayılır:** Yeni açılan bir kullanıcı hesabı bu görünümle geliyor.

### Aşama 4: Programlar ve ilk açılış

- [~] Flathub programlarının otomatik kurulumu
- [~] Mağaza: dock'ta, Türkçe, tek düğmeyle kurulum
- [~] Sürükle bırak kurulum penceresi (Flatpak, AppImage, .exe)
- [~] Güncelleme penceresi: tek düğme, terminalsiz (Bera'nın öncelikli isteği)
- [~] Terminal açılırsa bile Ctrl+C / Ctrl+V her yerdeki gibi çalışsın
- [ ] Sanal makinede Windows ile ortak pano sorunsuz çalışsın
- [~] Karşılama ekranı
- [ ] Proton'un tüm oyunlarda açık gelmesi

**Bitti sayılır:** Temiz kurulumdan sonra bütün programlar terminale dokunmadan yerinde.

### Aşama 5: Terminalsiz test

Hepsi sadece fareyle yapılacak:

- [ ] Program kurma ve kaldırma
- [ ] Güncelleme
- [ ] Wi-Fi, Bluetooth, yazıcı
- [ ] İkinci disk ekleme
- [ ] Önceki sürüme dönme

- [ ] Türkçe taraması: bütün ekranlar gezilir, kalan İngilizce yazılar listelenip düzeltilir

**Bitti sayılır:** Hepsi terminal olmadan yapıldı ve ekranda İngilizce kalmadı.

### Aşama 6: Gerçek donanım ve oyun

- [ ] NVIDIA sürümünü ayrı bir SSD'ye kur, diğer disklerin kablosunu sök
- [ ] RTX 3060 ile en az 5 hikâyeli oyun dene (Steam, Epic, GOG karışık)
- [ ] AMD/Intel sürümünü laptopta dene
- [ ] Uyku, ses, oyun kolu, 4K ekran

**Bitti sayılır:** Oyunlar ek ayar yapmadan açılıyor.

### Aşama 7: Başkalarına açma

- [ ] 2-3 arkadaşa kurdur, yardım etmeden izle
- [ ] Takıldıkları yerleri düzelt
- [ ] ISO için indirme yeri ve basit bir site
- [ ] Secure Boot açık bilgisayarlar için resimli kurulum rehberi
- [ ] İmza anahtarını oluştur ve gizli ayara ekle (dağıtımdan önce şart)
- [ ] Lisans ve isim/marka kontrolü

**Bitti sayılır:** Linux bilmeyen biri tek başına kurup bir oyun açabildi.

### Faz 2: Masaüstü bizim olsun

`[~]`: yazıldı ve otomatik ekran testinde görüldü, Bera'nın bilgisayarında henüz denenmedi.

- [~] Kendi başlatıcımız ve Mac gibi büyüyen dock (`org.arristo.dock`)
- [~] Dosya simgesinde renkli nokta (C++ eklentisi)
- [~] Karşılama ekranı ve programların kurulumu (ArtCraft isteğe bağlı, izinleri kartında yazar)
- [~] Araçlar penceresi Türkçe
- [~] Mod açıkken kullanıcının değiştirdiği duvar kağıdı, renk ve simge korunsun
- [~] Geri dönüşten sonra gece güncellemesi aynı bozuk sürümü yeniden kurmasın
- [~] Sağ tık > Programı kaldır
- [~] Giriş ekranı kullanıcının dilinde (`arristo-dil`). Klavyeye dokunmaz

### Faz 3: Açılış (Bera'nın isteği)

- [~] İlk açılış hızlandı: araya giren yeniden başlatma kalktı (testte 107 saniyeden 32 saniyeye)
- [ ] Kurulum süresi: önce gerçek bir kurulumun kaydı lazım (`testler/ekran/hiz.md`)
- [~] Kurulumda, açılış menüsünde, açılışta, girişte ve kapanışta sadece Arristo adı ve logosu ("Bazzite tabanlıdır" yalnız Hakkında'da)
- [~] Açılış ve kapanış sesi. Bera seçti: açılış "Global Play" (juanjo_sound), kapanış "bass-sub-drop-medium" (Wyzowl SFX Kit). Koşulları `LISANS.txt` içinde, ses paketi olarak dağıtılamaz. Sneak'te çalmaz, Araçlar'dan kapatılır
- [~] Giriş ekranı kullanıcının dilinde
- `usr/lib/bootc/kargs.d/20-arristo-hiz.toml` silinmez: silinirse ayar kullanıcılardan da kalkar

### Faz 4'e eklenen: donanım denetimi (Bera'nın isteği, 2026-12-31)

Kurulumdan sonraki ilk açılışta sistem bütün parçaları denetler, doğru sürücüyü kendisi seçer. Kullanıcı NVIDIA ile hiç uğraşmaz.

- [ ] Parçaları tara: ekran kartı, işlemci, RAM, diskler, ağ, Bluetooth, ses, ekran, oyun kolu
- [ ] Ekran kartına göre doğru sürüme kendiliğinden geç (`arristo` / `arristo-nvidia`), bir kez yeniden başlat. Önceki sürüm yedekte kalır
- [ ] Mümkünse seçim kurulum sırasında yapılsın: herkes için tek ISO
- [ ] Sonradan kart değişirse açılışta fark et, yeni karta uygun sürümü öner
- [ ] Sürücü gerçekten çalışıyor mu diye bak. Çalışmıyorsa "tamam" deme
- [ ] Sade bir sonuç ekranı: her parça için yeşil tik ya da ne yapılacağı
- [ ] Ekranın çözünürlüğü ve yenileme hızı en yükseğe ayarlansın
- [ ] BIOS ve parça yazılımı güncellemesi yalnız önerilir, kendiliğinden kurulmaz (yarıda kesilirse parça bozulabilir)
- [ ] Desteklenmeyen eski kartta (GTX 10 ve öncesi) açıkça söyle
- [ ] Secure Boot açıksa ve sürücü yüklenemiyorsa Türkçe, resimli yol göster

### Kurulum deneyimi (Bera'nın gerçek bilgisayardaki ilk kurulumundan, 2026-12-31)

Bera'nın sözü: ekranlar "iğrenç", "Apple tasarlamış gibi" olsun, çok bekletiyor.

- [x] Ekran kapanması: varsayılan 20 dakika. Hiç kapanmaması yalnız Bera'nın kendi bilgisayarında, kendi ayarıyla
- [~] Proton bütün oyunlarda açık: Steam bunu artık kendisi açık getiriyor, bizim ayarımız gerekmiyor. Gerçek PC'de Hades ile doğrulandı
- [~] Açılış menüsü görünmesin (Bera, 31 Aralık; sanal makinede üç durum da görüldü): anakart ekranından doğrudan Arristo logosuna geçilsin. Menü yalnız son açılış başarısızsa ya da açılırken F4'e basılırsa çıksın (4. kural: önceki sürüme dönüş). Önce sanal makinede denenecek: normal açılış, F4, bozuk güncelleme
- [~] Logo ile giriş ekranı arasında bir an İngilizce hizmet yazıları geçiyordu (Bera'nın gördüğü "hata" büyük ihtimalle bu). Kapatıldı
- [~] Sağ tıkta "Yenile" (Bera, 31 Aralık): masaüstünde ve dosya penceresinde, Windows'taki gibi menünün üst sıralarında
- [~] Firefox ilk masaüstünde hazır olsun (Fedora paketi olarak sistemin içinde, bizim günlük derlememizle güncellenir. `mozilla-openh264` bilerek eksik, Türkçesi `distribution/extensions` içinde) (Bera, 31 Aralık: "mutlaka kurulu gelsin"): internetsiz açılışta da çalışmalı. ISO'ya koyma ve indirilirken dock'ta "kuruluyor" gösterme değerlendirilecek
- [x] Gerçek PC'de NVIDIA sürümü açıldı (31 Aralık): Sistem Hakkında RTX 3060'ı görüyor, Türkçe, Wayland. Hades (Windows oyunu, Proton) 1 Ocak'ta ek ayar yapmadan sorunsuz çalıştı
- [ ] Dock'ta simgesiz bir pencere genel "X" simgesiyle görünüyor: hangi program olduğu bulunup simge verilecek
- [~] Dock hep sabit dursun, kendiliğinden gizlenmesin (Bera, 31 Aralık). Kod hazır, sanal makinede denenecek
- [ ] Steam indirirken Mağaza açılmadı (Bera, 31 Aralık): indirme bütün hattı kullanınca diğer programlar aç kalmasın. Mağaza da internet yavaşken beklemeden açılsın
- [~] Mağaza ön sayfası kapsamlı olsun (Bera, 1 Ocak: "çok dar"): 9 Türkçe bölüm, 98 tanınmış program (`/usr/share/arristo/magaza/vitrin.yaml`). Mağaza artık Flathub'un haftalık listesiyle değil bununla açılır. Program kimlikleri Flathub'dan doğrulanmadan eklenmez
- [ ] İndirilen dosyanın nasıl kurulacağı anlaşılmıyor (Bera, 1 Ocak): hoş geldin ekranında kısa anlatım, İndirilenler'de "Kur" düğmesi
- [~] Varsayılan DNS Cloudflare (Bera, 31 Aralık). Ayar yazıldı, denenecek: normal ağ, yerel yazıcı/modem adı, otel tipi giriş sayfalı Wi-Fi, VPN. Ayarlardan kapatılabilmeli
- [~] Klavye kısayollarının tamamı Windows'la aynı olsun (Bera, 1 Ocak). Tek tek denenecek liste: Ctrl+C/X/V/Z/A (terminal dahil), Win, Win+E, Win+D, Win+L, Win+I, Win+R, Win+V, Win+., Win+Shift+S, Win+ok tuşları, Win+Tab, Alt+Tab, Alt+F4, Ctrl+Shift+Esc, Ctrl+Alt+Del, PrtSc, F2, F5, Delete, Shift+Delete
- [~] Dock'ta programa sağ tık > Zorla kapat (Bera, 1 Ocak: Steam dondu, kapanmadı). Steam gibi çok süreçli programı bütünüyle kapatır
- [ ] Dock'un sağ tık menüsüne "Dock'u gizle / sabit tut" seçeneği: Bera gerçek PC'de Görünürlük ayarını bulamadı
- [ ] Claude'u kolay kurma yolu: resmî Linux uygulaması beta ve yalnız Debian/Ubuntu için, Fedora tabanı desteklenmiyor. Tarayıcı uygulaması olarak ekleme değerlendirilecek
- [ ] USB'nin ilk menüsü: siyah yazı ekranı yerine logolu, sade, grafik menü (Kur / Onar)
- [ ] Beyaz kurulum ekranı yerine kendi kurulum ekranımız: Disk > Hesap > Onay > İlerleme. Mümkün olmazsa mevcut ekran koyu temaya alınır
- [ ] Sol taraftaki boş siyah şerit: logo görünmüyor, düzelt
- [ ] Disk seçimi: kurulum USB'si listede hiç çıkmasın, Windows bulunan disk açıkça uyarsın, tek diskten fazlası yanlışlıkla seçilemesin
- [ ] İlerleme ekranı: gerçek yüzde, kalan süre, ne yapıldığı. Uzun süre aynı yerde duran çubuk olmasın
- [ ] Kurulum süresini kısalt (sanal makinede 6-7 dakika, Bera'da 14 dakikayı geçti). Sanal makine kaydından nerede vakit geçtiği ölçülür
- [ ] Kurulum bitince "USB'yi çek, F11'den Arristo'yu seç" bilgisi göster. İlk kurulumda BIOS diski göstermeyince Bera yeniden kurmak zorunda kaldı

### Ses Geçişi (Bera'nın kendi Windows uygulaması SesGeçiş 2.1'den, 2027-01-01)

Kablosuz kulaklık açılınca ses ve mikrofon ona, kapanınca ekran hoparlörüne geçer. NVIDIA Broadcast'ten hiçbir şey taşınmaz.

- Bera'nın kararı: uygulama değil, işletim sisteminin parçası olacak. Hoş geldin ekranından ve Ayarlar'dan açılıp kapanır. Menüde simgesi olmaz. Varsayılan kapalı gelir.
- [x] Çekirdek (`arristo_sesgecis.py`) ve Windows testlerinin Broadcast'siz olanları
- [x] Ölçüm (1 Ocak, gerçek H410): açıkken 100/100 dilimde sinyal, sessizde ve kapalıyken tam sıfır. Yöntem Linux'ta da geçerli. Ölçüm penceresi kaldırıldı
- [~] Hizmet (`/usr/libexec/arristo-ses-gecisi`): libpulse'a doğrudan bağlanır. Sahte kulaklıkla baştan sona denendi: geçiş 0,2 sn, 18 MB bellek, %0,7 işlemci. Gerçek kulaklıkla denenecek
- [~] Soru bildirim olarak çıkar (60 sn, Sessizdeyim / Kapattım), Ctrl+Shift+F9 ve F10, doluysa yedeği
- [~] Ayarlar > Ses Geçişi (kendi penceresinde açılır), karşılama ekranında sayfa, üst çubukta simge (sol tık geçirir, sağ tık ayarlar)
- Windows sürümünden farkı: 5 dakika boşta kalınca dinlemeyi bırakma yok, çünkü mikrofon dinlemek burada uykuyu engellemiyor (denenecek). Sistemden kısılmış mikrofon "kapalı kulaklık" sayılmaz

### Sonrası için notlar

- [ ] Programı Çöp Kutusu'na sürükleyerek kaldırma
- [ ] Eski dock'a dönen kullanıcı için "yeni dock'a geç" düğmesi
- [ ] Sneak'te kamerayı gerçekten kapatma
- [~] NVIDIA sürümü (`arristo-nvidia`) ve yeni ISO. ISO, `ISO olustur` iş akışından sürüm seçilerek yapılır, `ISO testi` ile sanal makinede açılır

### Otomatik ekran testi

Dal adında `kisa` geçerse yalnız son değişen yerlere bakılır (`adimlar.kisa`, yaklaşık 12 dakika). Tam gezinti 40 dakikaya yakın sürer.

`test/` ile başlayan bir dala yollanan kod GitHub'da derlenir, sanal makinede açılır, fareyle gezilir. Görüntüler `ekran-sonuc` dalına yazılır. Adımlar: `testler/ekran/adimlar.py`. Yayınlamadan önce bu görüntülere bakılır.
