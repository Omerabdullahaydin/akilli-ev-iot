// =============================================================================
//  test_rgb.cpp  -  RGB LED testi: kırmızı, yeşil, mavi, beyaz, kapalı
// =============================================================================
//
//  BU DOSYA NEDİR?
//    "Ruh hâli" RGB LED'ini dener. Sırayla kırmızı, yeşil, mavi ve beyaz
//    yakar, sonra söndürür; her adımda ne görmen gerektiğini ekrana yazar.
//    Asıl amacı: LED'inin ortak anotlu mu ortak katotlu mu olduğunu ve
//    renk kablolarının doğru pinlere gidip gitmediğini anlamak.
//
//  KABLOLAMA
//    D3 -> 220 ohm -> kırmızı (R) ayağı
//    D5 -> 220 ohm -> yeşil  (G) ayağı
//    D6 -> 220 ohm -> mavi   (B) ayağı
//    En UZUN ayak (ortak ayak):
//      Ortak katot LED ise -> GND
//      Ortak anot  LED ise -> 5V
//    (Hangisi olduğunu bilmiyorsan önce GND'ye bağla ve dene. Hiçbir renk
//     yanmıyorsa ortak ayağı 5V'a al ve config.h'de RGB_ORTAK_ANOT'u 1 yap.)
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_rgb seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pinler ve RGB_ORTAK_ANOT config.h'den gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

// Tek bir renk kanalını yazar. Ortak anotlu LED'de mantık ters olduğu için
// (LOW = yanar) değeri ters çeviririz: 255 - deger. Ana programdaki
// aktuatorler.cpp de aynı şeyi yapar.
void kanalYaz(uint8_t pin, uint8_t deger) {
  if (RGB_ORTAK_ANOT == 1) {
    deger = 255 - deger;
  }
  analogWrite(pin, deger);
}

// Üç kanalı birden yazar.
void renkYap(uint8_t kirmizi, uint8_t yesil, uint8_t mavi) {
  kanalYaz(PIN_RGB_KIRMIZI, kirmizi);
  kanalYaz(PIN_RGB_YESIL, yesil);
  kanalYaz(PIN_RGB_MAVI, mavi);
}

void setup() {
  pinMode(PIN_RGB_KIRMIZI, OUTPUT);
  pinMode(PIN_RGB_YESIL, OUTPUT);
  pinMode(PIN_RGB_MAVI, OUTPUT);
  renkYap(0, 0, 0);

  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_rgb: RGB LED testi ==="));
  if (RGB_ORTAK_ANOT == 1) {
    Serial.println(F("Ayar: RGB_ORTAK_ANOT = 1 (ortak ayak 5V'a bagli olmali)"));
  } else {
    Serial.println(F("Ayar: RGB_ORTAK_ANOT = 0 (ortak ayak GND'ye bagli olmali)"));
  }
  Serial.println(F("IPUCU: Renkler ters cikiyorsa (kirmizi yerine camgobegi/acik mavi,"));
  Serial.println(F("       ya da 'KAPALI' adiminda LED beyaz yaniyorsa) config.h'de"));
  Serial.println(F("       RGB_ORTAK_ANOT'u 1 yap ve tekrar yukle."));
  Serial.println();
}

void loop() {
  Serial.println(F("Simdi KIRMIZI yanmali.  (Baska renk yaniyorsa D3 kablosunu kontrol et)"));
  renkYap(255, 0, 0);
  delay(2000);

  Serial.println(F("Simdi YESIL yanmali.    (Baska renk yaniyorsa D5 kablosunu kontrol et)"));
  renkYap(0, 255, 0);
  delay(2000);

  Serial.println(F("Simdi MAVI yanmali.     (Baska renk yaniyorsa D6 kablosunu kontrol et)"));
  renkYap(0, 0, 255);
  delay(2000);

  Serial.println(F("Simdi BEYAZ yanmali.    (Uc renk birden; hafif pembe/mavimsi olabilir, normal)"));
  renkYap(255, 255, 255);
  delay(2000);

  Serial.println(F("Simdi KAPALI olmali.    (Yaniyorsa RGB_ORTAK_ANOT ayarin yanlis)"));
  renkYap(0, 0, 0);
  delay(2000);

  Serial.println(F("--- basa donuyorum ---"));
}
