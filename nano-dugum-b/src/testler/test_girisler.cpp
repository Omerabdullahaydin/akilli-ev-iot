// =============================================================================
//  test_girisler.cpp  -  Butonlar, dokunmatik sensör ve potansiyometre testi
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Bütün girişleri 5 kez/saniye okuyup tek satırda ekrana yazar:
//      Mod: serbest | Sustur: serbest | Dokunmatik: yok | Pot: 512 -> %50
//    Butona bas, sensöre dokun, potu çevir; yazının değiştiğini görmelisin.
//    Burada titreşim süzme (debounce) YOK, ham değerleri görüyoruz. Ana
//    programdaki girisler.cpp bunlara debounce ekler.
//
//  KABLOLAMA
//    Buton 1 "mod":    bir ayağı A1, çapraz ayağı GND
//    Buton 2 "sustur": bir ayağı A5, çapraz ayağı GND
//      (4 ayaklı butonlarda yan yana ayaklar içeriden bağlıdır; çapraz
//       köşedeki iki ayağı kullanırsan hata yapmazsın.)
//    TTP223 dokunmatik: VCC -> 5V, GND -> GND, I/O (veya SIG) -> A0
//    Potansiyometre: kenar ayaklar 5V ve GND'ye, ORTA ayak A7'ye
//
//  NE GÖRMELİSİN?
//    Butonlara basınca "BASILI", dokunmatiğe dokununca "DOKUNULUYOR".
//    Potu bir uçtan öbür uca çevirince sayı 0'dan 1023'e (yüzde 0'dan 100'e).
//    Dokunmatik bağlı değilken A0 "havada" kalır ve rastgele değişebilir; bu
//    normaldir, modülü bağlayınca düzelir. (Pot bağlı değilken A7 için de aynı.)
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_girisler seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pinler config.h'den gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

void setup() {
  // Butonlar: INPUT_PULLUP -> basılı değilken HIGH, basılıyken LOW.
  // (Neden böyle olduğu src/girisler.cpp'nin başında anlatılıyor.)
  pinMode(PIN_BUTON_MOD, INPUT_PULLUP);
  pinMode(PIN_BUTON_SUSTUR, INPUT_PULLUP);

  // Dokunmatik: TTP223 çıkışı kendisi HIGH/LOW verir, düz INPUT yeter.
  pinMode(PIN_DOKUNMATIK, INPUT);

  // A7 (pot) yalnızca analog okur; pinMode gerekmez.

  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_girisler: Buton / dokunmatik / pot testi ==="));
  Serial.println(F("Butonlara bas, sensore dokun, potu cevir. Degerler asagida degismeli."));
  Serial.println();
}

void loop() {
  // ---- Oku ----
  int modOkunan = digitalRead(PIN_BUTON_MOD);        // LOW = basılı
  int susturOkunan = digitalRead(PIN_BUTON_SUSTUR);  // LOW = basılı
  int dokunmaOkunan = digitalRead(PIN_DOKUNMATIK);   // HIGH = dokunuluyor
  int potHam = analogRead(PIN_POT);                  // 0..1023

  // 0..1023 -> 0..100 (ana programdaki ile aynı hesap, yuvarlamalı)
  long potYuzde = (potHam * 100L + 511) / 1023;

  // ---- Yazdır (hepsi tek satırda) ----
  Serial.print(F("Mod: "));
  if (modOkunan == LOW) {
    Serial.print(F("BASILI "));
  } else {
    Serial.print(F("serbest"));
  }

  Serial.print(F(" | Sustur: "));
  if (susturOkunan == LOW) {
    Serial.print(F("BASILI "));
  } else {
    Serial.print(F("serbest"));
  }

  Serial.print(F(" | Dokunmatik: "));
  if (dokunmaOkunan == HIGH) {
    Serial.print(F("DOKUNULUYOR"));
  } else {
    Serial.print(F("yok        "));
  }

  Serial.print(F(" | Pot: "));
  Serial.print(potHam);
  Serial.print(F(" -> %"));
  Serial.println(potYuzde);

  // Saniyede 5 kez yazdır (her 200 ms'de bir). Testte delay() sorun değil.
  delay(200);
}
