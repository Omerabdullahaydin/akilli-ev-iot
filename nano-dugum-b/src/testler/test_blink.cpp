// =============================================================================
//  test_blink.cpp  -  ADIM 1: Kart ve yükleme çalışıyor mu?
// =============================================================================
//
//  BU DOSYA NEDİR?
//    En basit Arduino programı. HİÇ KABLO GEREKMEZ: NANO'nun üzerindeki küçük
//    dahili LED (D13'e bağlı, genelde "L" yazar) yarım saniyede bir yanıp
//    söner ve Serial Monitor'a ne olduğu yazılır.
//
//  NE ZAMAN KULLANILIR?
//    - Kartı ilk kez taktığında: sürücü, USB kablosu ve yükleme çalışıyor mu?
//    - Bir şeyler ters gittiğinde: "Sorun kartta mı, benim kodumda mı?"
//
//  NASIL ÇALIŞTIRILIR?
//    VS Code alt çubuğunda env olarak "env:test_blink" seç, Upload (sağa ok)
//    düğmesine bas, sonra Serial Monitor'u (fiş simgesi) aç.
//    Yükleme "not in sync" hatası verirse platformio.ini'deki board satırını
//    "board = nanoatmega328" yap (eski bootloader'lı klon kartlar için).
//
//  BU PROGRAM ANA PROGRAMDAN BAĞIMSIZDIR. Kendi setup() ve loop()'u vardır.
//  platformio.ini'deki build_src_filter sayesinde yalnızca bu dosya derlenir.
//
//  NEDEN BURADA delay() KULLANIYORUZ?
//    Ana programda delay() kullanmıyoruz çünkü kart aynı anda birçok iş yapmalı
//    (main.cpp'deki açıklamaya bak). Bu test ise tek bir iş yapıyor; beklemek
//    bir şeyi aksatmıyor. Kod daha kısa ve anlaşılır olsun diye delay() iyi.
// =============================================================================

#include <Arduino.h>
#include "config.h"   // SERI_HIZ için

// LED_BUILTIN: Arduino'nun "karttaki dahili LED'in pini" için hazır adı.
// NANO'da 13'tür. "const int": değişmeyen bir tam sayı.
const int DAHILI_LED = LED_BUILTIN;

void setup() {
  // pinMode(pin, OUTPUT): bu pini ÇIKIŞ yap (Arduino bu pine voltaj yazacak).
  pinMode(DAHILI_LED, OUTPUT);

  // Seri portu başlat. Serial Monitor'daki hız da 115200 olmalı
  // (platformio.ini'deki monitor_speed bunu ayarlıyor).
  Serial.begin(SERI_HIZ);

  // F("..."): metni RAM yerine Flash bellekte tut (RAM'imiz yalnızca 2 KB).
  // Serial.println: metni yazar ve alt satıra geçer.
  Serial.println(F("=== test_blink: NANO hazir! ==="));
  Serial.println(F("Karttaki kucuk 'L' LED'i yarim saniyede bir yanip sonmeli."));
}

void loop() {
  // digitalWrite(pin, HIGH): pini 5V yap -> LED yanar.
  digitalWrite(DAHILI_LED, HIGH);
  Serial.println(F("LED yandi"));
  delay(500);   // 500 milisaniye (yarım saniye) bekle

  // digitalWrite(pin, LOW): pini 0V yap -> LED söner.
  digitalWrite(DAHILI_LED, LOW);
  Serial.println(F("LED sondu"));
  delay(500);
}
