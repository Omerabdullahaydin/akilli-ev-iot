// =============================================================================
//  test_led.cpp  -  Beyaz LED (D11) PWM testi: yavaşça parlayıp sönme
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Oda ışığını temsil eden beyaz LED'i dener. LED 0'dan tam parlaklığa
//    yavaşça çıkar, sonra yavaşça söner; bu sonsuza kadar tekrar eder.
//    Böylece hem kablolamayı hem de PWM'in (config.h'de anlatıldı) çalıştığını
//    gözünle görürsün.
//
//  KABLOLAMA
//    D11 -> 330 ohm direnç -> LED'in UZUN ayağı (+, anot)
//    LED'in KISA ayağı (-, katot) -> GND
//    (Direnç, LED'den geçen akımı sınırlar; dirençsiz LED ve pin yanabilir.)
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_led seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pin numarası config.h'den (PIN_ISIK) gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

void setup() {
  pinMode(PIN_ISIK, OUTPUT);
  Serial.begin(SERI_HIZ);

  Serial.println(F("=== test_led: Beyaz LED (D11) testi ==="));
  Serial.println(F("LED yaklasik 2,5 saniyede yavasca parlamali, sonra yavasca sonmeli."));
  Serial.println(F("Hic yanmiyorsa: LED ters takilmis olabilir (uzun ayak D11 tarafina)."));
  Serial.println(F("Yaniyor ama parlakligi degismiyorsa: kablo D11 yerine baska pine takili olabilir."));
}

void loop() {
  // ---- Parlama: 0'dan 255'e ----
  Serial.println(F("Simdi LED yavasca PARLAMALI..."));
  // "for" döngüsü: parlaklik = 0'dan başla, 255 olana kadar her turda 1 artır.
  //   int parlaklik = 0      -> başlangıç değeri
  //   parlaklik <= 255       -> bu koşul doğru olduğu sürece devam et
  //   parlaklik = parlaklik + 1 -> her turun sonunda yapılacak iş
  for (int parlaklik = 0; parlaklik <= 255; parlaklik = parlaklik + 1) {
    analogWrite(PIN_ISIK, parlaklik);   // PWM: 0 = kapalı, 255 = tam parlak
    delay(10);                          // 256 adım x 10 ms = yaklaşık 2,5 saniye
  }
  Serial.println(F("  -> Su an TAM PARLAK olmali (PWM = 255)."));
  delay(1000);

  // ---- Sönme: 255'ten 0'a ----
  Serial.println(F("Simdi LED yavasca SONMELI..."));
  for (int parlaklik = 255; parlaklik >= 0; parlaklik = parlaklik - 1) {
    analogWrite(PIN_ISIK, parlaklik);
    delay(10);
  }
  Serial.println(F("  -> Su an KAPALI olmali (PWM = 0)."));
  delay(1000);
}
