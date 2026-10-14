// ============================================================================
//  seri_protokol.h  —  Laptop ile konuşma: komutları okuma, cevap/durum yazma
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  PROTOKOL.md'deki "sözleşme"nin Arduino tarafındaki uygulaması:
//    - Laptoptan satır satır gelen JSON komutlarını okur ve çalıştırır
//      (ping, status, arm, siren, silence, lock, lcd, config).
//    - Her komuta TAM OLARAK BİR "ack" (alındı/cevap) gönderir.
//    - "hello" (açılış) ve "state" (durum) mesajlarını gönderir.
//
//  SERİ PORT VE BAUD NEDİR?
//  ------------------------
//  Arduino ile laptop USB kablosu üzerinden "seri port" ile konuşur: veriler
//  bit bit, sırayla gönderilir. Baud = saniyede gönderilen bit sayısı.
//  115200 baud ≈ saniyede 11.500 karakter. İki tarafın hızı AYNI olmalı,
//  yoksa karakterler anlamsız çıkar.
//  Windows'ta port "COM3" gibi, Linux'ta "/dev/ttyACM0" gibi görünür.
//  Port açıldığında Arduino kendini YENİDEN BAŞLATIR (bu normaldir).
//
//  Okuma sırası: json_yazici.h -> BU DOSYA -> seri_protokol.cpp -> sensorler.h
// ============================================================================

#pragma once
#include <Arduino.h>

// Açılışta bir kez:  {"type":"hello","node":"A","fw":"1.0.0","proto":1}
void helloGonder();

// loop() içinde sürekli: seri porttan gelen baytları toplar; bir satır
// tamamlanınca (\n gelince) komutu çalıştırır ve cevabını gönderir.
void komutlariOku();

// "state" mesajını HEMEN gönderir.
void durumGonder();

// loop() içinde sürekli: DURUM_ARALIK_MS (2 sn) dolduysa "state" gönderir,
// ardından "sound" için ses tepesini sıfırlar (yeni 2 saniye başlar).
void periyodikDurumGonder();
