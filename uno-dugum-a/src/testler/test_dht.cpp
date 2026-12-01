// ============================================================================
//  test_dht.cpp  —  DHT11 sıcaklık sensörü testi (yalnızca sıcaklık kullanılır)
// ============================================================================
//
//  BAĞLANTI (3 bacaklı modül):
//    DHT  "+" / VCC  -> 5V
//    DHT  "-" / GND  -> GND
//    DHT  "S" / DATA / OUT -> D2
//  (4 bacaklı çıplak DHT11 kullanıyorsan DATA ile 5V arasına 10K direnç
//   koyman gerekir; modüllerde bu direnç zaten üstündedir.)
//
//  NE GÖRMELİSİN?
//    Her 2 saniyede bir:  "Sicaklik: 24.0 C"
//    Sensörü avucuna al: sıcaklık birkaç saniyede yavaşça artmalı.
//
//  "OKUNAMADI" YAZIYORSA:
//    - DATA kablosu gerçekten D2'de mi?
//    - VCC/GND ters mi? (Ters takmak sensörü ısıtır ve bozabilir!)
//    - Wokwi'de DHT22 kullanılıyor; gerçek kartta config.h'de DHT_TIP DHT11 olmalı.
//
//  BİLMEN GEREKEN
//    - DHT11 en fazla saniyede ~1 kez okunabilir; biz 2 sn'de bir okuyoruz.
//    - DHT11 yalnızca 0..50 °C ölçer (±2 °C hassasiyet). Bu yüzden yangın
//      sıcaklığı eşiği en fazla 50 olabilir.
// ============================================================================

#include <Arduino.h>
#include "config.h"
#include <DHT.h>     // Adafruit DHT kütüphanesi

// DHT nesnesi: hangi pin, hangi tip (config.h'de DHT_TIP = DHT11).
DHT dht(PIN_DHT, DHT_TIP);

unsigned long sonOkuma = 0;
unsigned long hataSayisi = 0;
unsigned long basariSayisi = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    dht.begin();

    Serial.println(F("=== TEST: DHT SICAKLIK (pin D2) ==="));
    Serial.println(F("Her 2 saniyede bir sicaklik yazilacak."));
    Serial.println(F("Sensoru avucuna al: degerler yavasca artmali."));
    Serial.println(F("Ilk okuma 2 sn sonra gelir (sensor acilista hazirlaniyor)."));
}

void loop() {
    unsigned long simdi = millis();
    if (simdi - sonOkuma < 2000) {
        return;   // 2 sn dolmadı; loop'tan çık (loop hemen yeniden başlar)
    }
    sonOkuma = simdi;

    // readTemperature(): °C döndürür. (Nem bu projede kullanılmıyor.)
    // Okuma başarısızsa NAN ("sayı değil") döner; isnan() bunu yakalar.
    float sicaklik = dht.readTemperature();

    if (isnan(sicaklik)) {
        hataSayisi++;
        Serial.print(F("OKUNAMADI! Kablolari kontrol et. (toplam hata: "));
        Serial.print(hataSayisi);
        Serial.println(F(")"));
        return;
    }

    basariSayisi++;
    Serial.print(F("Sicaklik: "));
    Serial.print(sicaklik, 1);        // 1 ondalık basamak
    Serial.print(F(" C"));
    Serial.print(F("   (basarili: "));
    Serial.print(basariSayisi);
    Serial.print(F(", hata: "));
    Serial.print(hataSayisi);
    Serial.println(F(")"));
}
