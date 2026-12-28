# oturum.sh içinden çağrılır; cek ADI [BEKLEME] ekran görüntüsü alır.
for m in eco sneak oyun standart; do timeout 60 arristo-mod $m; cek "10-mod-$m" 5; done
pencere() { "${@:2}" >"$CIKTI/$1.log" 2>&1 & local p=$!; cek "$1" 7; kill $p 2>/dev/null; sleep 1; }
pencere 20-dosyalar arristo-dosyalar
pencere 21-guncelleme arristo-guncelleme
pencere 22-kurucu arristo-kurucu
mkdir -p ~/Belgeler/Renkli/{Kirmizi,Mavi,Yesil}; touch ~/Belgeler/Renkli/{mor,sari}.txt
arristo-etiket hazirla; arristo-etiket --help > "$CIKTI/etiket.log" 2>&1
arristo-etiket renk kirmizi ~/Belgeler/Renkli/Kirmizi; arristo-etiket renk mavi ~/Belgeler/Renkli/Mavi; arristo-etiket renk mor ~/Belgeler/Renkli/mor.txt
pencere 23-dolphin dolphin ~/Belgeler/Renkli
pencere 24-ayarlar systemsettings
pencere 25-magaza gtk-launch io.github.kolunmi.Bazaar
