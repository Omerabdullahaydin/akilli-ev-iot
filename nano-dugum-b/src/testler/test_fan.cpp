// =============================================================================
//  test_fan.cpp  -  Fan (DC motor) testi ve FAN_MIN_PWM ayarını bulma
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Fanın PWM değerini (0..255) adım adım artırır, sonra adım adım azaltır.
//    Her adımda o anki PWM değerini ekrana yazar. Böylece:
//      1) Kablolamanın (transistör, diyot) çalıştığını görürsün.
//      2) Fanın en düşük hangi PWM'de dönmeye devam ettiğini bulursun ->
//         bu sayı config.h'deki FAN_MIN_PWM ayarıdır.
//
//  KABLOLAMA (özet; ayrıntı takım raporunda)
//    D10 -> 1K direnç -> BC547 tabanı (base, orta ayak)
//    BC547 yayıcı (emitter) -> GND
//    BC547 toplayıcı (collector) -> motorun bir ucu
//    Motorun öbür ucu -> HARİCİ 5V
//    1N4007 diyot motora paralel, gri çizgili ucu (katot) 5V tarafına.
//      (Diyot, motor durunca oluşan ters voltaj darbesinin transistörü
//       yakmasını önler.)
//    Harici güç kaynağının GND'si ile NANO'nun GND'si BİRLEŞTİRİLMELİ.
//
//  DİKKAT: BC547 en fazla yaklaşık 100 mA akım taşıyabilir. Küçük DC
//    motorların çoğu bundan fazla çeker (özellikle kalkışta). Test sırasında
//    transistörü parmağınla kontrol et: çok ısınıyorsa motoru hemen durdur;
//    daha güçlü bir transistör (örn. TIP120) ya da "logic level" N-kanal
//    MOSFET gerekir.
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_fan seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pin numarası config.h'den (PIN_FAN) gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

// Her adımda PWM ne kadar değişsin ve her adımda kaç ms beklensin.
const int PWM_ADIMI = 15;          // 0, 15, 30, ..., 255
const int ADIM_SURESI_MS = 1000;   // her değerde 1 saniye kal

void setup() {
  pinMode(PIN_FAN, OUTPUT);
  analogWrite(PIN_FAN, 0);

  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_fan: Fan testi ==="));
  Serial.println(F("Once hiz yavas yavas ARTACAK, sonra yavas yavas AZALACAK."));
  Serial.println(F("Gorev: AZALIRKEN fanin hangi PWM degerinde DURDUGUNU not et."));
  Serial.println(F("FAN_MIN_PWM = durdugu degerin biraz ustu (ornegin durdugu 60 ise 75)."));
  Serial.println(F("Bu sayiyi include/config.h icindeki FAN_MIN_PWM'e yaz."));
  Serial.println(F("Hic donmuyorsa: harici 5V, ortak GND, transistor ayaklarini kontrol et."));
  Serial.println();
}

void loop() {
  // ---- Artırma: 0 -> 255 ----
  Serial.println(F(">>> Hiz ARTIYOR"));
  for (int pwm = 0; pwm <= 255; pwm = pwm + PWM_ADIMI) {
    analogWrite(PIN_FAN, pwm);
    Serial.print(F("PWM = "));
    Serial.print(pwm);
    if (pwm == 0) {
      Serial.println(F("   (fan DURMALI)"));
    } else if (pwm == 255) {
      Serial.println(F("   (TAM HIZ olmali)"));
    } else {
      Serial.println(F("   (donuyor mu? vizildiyor mu?)"));
    }
    delay(ADIM_SURESI_MS);
  }

  // ---- Azaltma: 255 -> 0 ----
  Serial.println(F("<<< Hiz AZALIYOR - fanin durdugu PWM'i not et"));
  for (int pwm = 255; pwm >= 0; pwm = pwm - PWM_ADIMI) {
    analogWrite(PIN_FAN, pwm);
    Serial.print(F("PWM = "));
    Serial.println(pwm);
    delay(ADIM_SURESI_MS);
  }

  // ---- Durdur ve bekle ----
  analogWrite(PIN_FAN, 0);
  Serial.println(F("Fan DURDU. 3 saniye sonra tekrar basliyor."));
  Serial.println();
  delay(3000);
}
