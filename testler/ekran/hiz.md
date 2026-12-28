# Hız: sanal makinede ölçülecekler

Aynı makinede (4 işlemci, 8 GB) eski ve yeni imajla yapılır. Süreler makineye göre değişir, bu yüzden
her ölçümü üç kez al, ortancasını yaz. "Önce" sütunu 28 Aralık 2026 kaydındandır (5f1cbf3).

## 1. İlk açılış (temiz disk)
- [ ] Ekran görüntülerinde "Bilgisayarın hazırlanıyor" hiç görünmüyor.
- [ ] Bilgisayar kendi kendine yeniden başlamıyor: `journalctl --list-boots` tek satır.
- [ ] `grep -o bluetooth.disable_ertm=1 /proc/cmdline` tek satır yazıyor.
- [ ] `journalctl -b -u bazzite-hardware-setup` içinde "No karg changes needed" var.
- [ ] `makine.py` çıktısındaki "Masaüstü hazır" süresi. Önce: yaklaşık 70 sn.

Not: saat kaynağı `hpet` veya `acpi_pm` olan sanal makinede Bazzite `tsc=directsync` ekler ve bir kez
yeniden başlatır. Bu donanıma özel gerçek bir ihtiyaçtır, hata değildir.
Bak: `cat /sys/devices/system/clocksource/clocksource0/current_clocksource`

## 2. Sonraki açılışlar
İlk açılıştan sonra bir kez yeniden başlatıp ölç.

| Ölçüm | Komut | Önce |
|---|---|---|
| Toplam | `systemd-analyze` | 7,5 sn (userspace 5,1) |
| Ağ hazır | `systemd-analyze critical-chain network.target` | 4,35 sn |
| Giriş ekranı | `systemd-analyze critical-chain plasmalogin.service` | yaklaşık 5,0 sn |
| iwd geçişi | `systemctl show -P ConditionResult bazzite-iwd-migration` | 787 ms, artık `no` olmalı |

- [ ] `systemd-analyze critical-chain plasmalogin.service` içinde tuned ve iwd-migration yok.
- [ ] `systemctl is-active tuned tuned-ppd NetworkManager firewalld cups` hepsi `active`.
- [ ] `systemctl --failed` listesinde yeni bir hizmet yok.
- [ ] Gerçek bilgisayarda Wi-Fi bağlanıyor, Bluetooth oyun kolu çalışıyor.

## 3. Eski kurulumun güncellenmesi (Bera'nın sanal makinesi)
- [ ] Güncelleyip yeniden başlat: yalnız o bir yeniden başlatma oluyor, "hazırlanıyor" yazısı gelmiyor.
- [ ] `/proc/cmdline` içinde `bluetooth.disable_ertm=1` duruyor.
- [ ] Açılış menüsü görünüyor, önceki sürüm seçilebiliyor ve açılıyor.

## 4. Oturum
- [ ] Karşılamayı kapat, oturumu yeniden aç. `systemctl --user show -P ExecMainStatus 'app-arristo\x2dkarsilama@autostart'`
      0 yazıyor ve pencere gelmiyor.

## 5. ISO ile kurulum (yalnız ISO yapıldıktan sonra)
- [ ] Kurulum hatasız bitiyor, 1. bölümdeki ilk dört madde ISO kurulumunda da geçiyor.
- [ ] Kurulumun nerede vakit harcadığı: kurulum biterken Ctrl+Alt+F2 ile
      `grep -E 'Deploy|Pull|Task (started|completed)|bootc' /tmp/anaconda.log /tmp/packaging.log` çıktısını sakla.
      Sıkıştırma değişikliğine bu kayda bakıp karar verilecek.
