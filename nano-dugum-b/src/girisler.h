// =============================================================================
//  girisler.h  -  Butonlar, dokunmatik sensör, potansiyometre: "NELER VAR"
// =============================================================================
//
//  BU DOSYA NEDİR?
//    girisler.cpp'deki fonksiyonların listesi. NANO'nun "duyuları":
//      - Buton 1 "mod"      (A1)  -> basılınca {"type":"event","name":"button","which":"mode"}
//      - Buton 2 "sustur"   (A5)  -> basılınca {"type":"event","name":"button","which":"silence"}
//      - Dokunmatik TTP223  (A0)  -> değişince {"type":"event","name":"touch","on":true/false}
//      - Potansiyometre     (A7)  -> çevrilince {"type":"event","name":"pot","value":57}
//    NANO bu olaylara kendisi tepki VERMEZ; yalnızca laptopa haber verir.
//    Örneğin "sustur" butonuna basılınca alarmı susturma kararını laptop
//    verir ve UNO'ya komut yollar.
//
//  KİM KULLANIYOR?
//    main.cpp     -> girislerBaslat(), girislerGuncelle()
//    mesajlar.cpp -> dokunmatikAktifMi(), potDegeri() ("state" mesajı için)
// =============================================================================

#pragma once

#include <Arduino.h>

// Giriş pinlerini hazırlar ve ilk değerleri okur (açılışta olay gönderilmez).
void girislerBaslat();

// loop() içinde sürekli çağrılır. Değişiklik varsa olay mesajı gönderir.
void girislerGuncelle();

// Dokunmatik sensöre şu an dokunuluyor mu? (titreşimden arındırılmış değer)
bool dokunmatikAktifMi();

// Potansiyometrenin son okunan değeri, 0..100.
uint8_t potDegeri();
