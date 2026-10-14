// ============================================================================
//  ekran.h  —  16x2 I2C LCD ekranın diğer dosyalara açık kısmı
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  LCD'de gösterilecek üç tür ekran var. Öncelik sırasıyla:
//    1) ALARM EKRANI  : "!! YANGIN !!", "!! GAZ KACAGI !!", "!! SU BASKINI !!"
//                       Alarm varken her şeyin önüne geçer.
//    2) GEÇİCİ MESAJ  : Laptop {"cmd":"lcd","l1":"...","l2":"..."} gönderince
//                       birkaç saniye gösterilir (ör. "Hos geldin").
//    3) DURUM EKRANI  : Normalde: sıcaklık, nem, kapı durumu, güvenlik modu.
//
//  LCD'ye yalnızca ASCII karakter yazılır (Türkçe ş, ğ, ı... LCD'de bozuk
//  görünür). Laptoptaki köprü Türkçe harfleri zaten çevirip gönderir.
//
//  OZELLIK_LCD = 0 ise bu fonksiyonlar hiçbir şey yapmaz; diğer dosyalar
//  yine de onları rahatça çağırabilir.
//
//  Okuma sırası: alarm.cpp -> BU DOSYA -> ekran.cpp -> kilit_rfid.h
// ============================================================================

#pragma once
#include <Arduino.h>

// setup() içinde bir kez. DİKKAT: LCD kütüphanesinin başlatması ~1,1 saniye
// sürer (ekranın kendine gelmesi için bekliyor).
void ekranBaslat();

// loop() içinde sürekli. Saniyede bir (veya istenince hemen) ekranı yeniler.
void ekranGuncelle();

// "lcd" komutu: iki satırlık geçici mesajı "saniye" kadar göster.
// 16 karakterden uzun satırlar kesilir.
void ekranMesajGoster(const char* satir1, const char* satir2, uint8_t saniye);

// "Bir şey değişti, 1 saniyeyi bekleme, bir sonraki turda hemen yenile."
// (Alarm başlayınca/bitince alarm.cpp çağırır.)
void ekranYenile();
