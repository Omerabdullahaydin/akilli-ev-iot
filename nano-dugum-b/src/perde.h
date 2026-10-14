// =============================================================================
//  perde.h  -  Perde step motoru: "NELER VAR" listesi
// =============================================================================
//
//  BU DOSYA NEDİR?
//    perde.cpp'deki fonksiyonların listesi. Perde, 28BYJ-48 step motoru ve
//    ULN2003 sürücü kartıyla hareket eder. Motor "arka planda" döner: komut
//    gelince yalnızca hedef ayarlanır, motor loop() her döndüğünde bir adım
//    ilerler. Bu sırada kart başka işleri de yapmaya devam eder.
//
//  KONUM NASIL ÖLÇÜLÜYOR?
//    0   = perde tamamen kapalı
//    100 = perde tamamen açık
//    Motorun kaç adım attığını sayarak konumu hesaplarız. Ama kart
//    kapanınca bu bilgi kaybolur; bu yüzden açılışta konum 0 kabul edilir.
//    Perde gerçekte başka yerdeyse önce elle kapat ya da "curtain_zero"
//    komutuyla "şu anki yer 0 olsun" de.
//
//  KİM KULLANIYOR?
//    main.cpp          -> perdeBaslat(), perdeGuncelle()
//    seri_protokol.cpp -> perdeHedefAyarla() ("curtain"), perdeSifirla() ("curtain_zero")
//    mesajlar.cpp      -> perdeKonumYuzde(), perdeHedefYuzde() ("state" mesajı)
// =============================================================================

#pragma once

#include <Arduino.h>

// Motor pinlerini çıkış yapar, bobinleri kapatır, konumu 0 kabul eder.
void perdeBaslat();

// loop() içinde sürekli çağrılır. Hedefe varılmadıysa ve iki adım arasındaki
// süre (ADIM_ARALIGI_US) dolduysa motoru BİR adım ilerletir. Hedefe varınca
// bobinleri kapatır ve laptopa "curtain_done" olayını gönderir.
void perdeGuncelle();

// Yeni hedef konum, 0..100. Hemen döner; hareketi perdeGuncelle() yapar.
void perdeHedefAyarla(uint8_t yuzde);

// Motoru hareket ettirmeden "şu anki konum 0 (kapalı)" kabul et.
// Hareket sürüyorsa durdurur. Kalibrasyon (ayar) için kullanılır.
void perdeSifirla();

// Şu anki konum ve hedef, 0..100 ("state" mesajındaki curtain / curtain_target).
uint8_t perdeKonumYuzde();
uint8_t perdeHedefYuzde();
