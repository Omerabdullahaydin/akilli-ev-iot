// ============================================================================
//  test_pir.cpp  —  HC-SR501 PIR hareket sensörü testi
// ============================================================================
//
//  BAĞLANTI (beyaz kubbeyi çıkarınca pin yazıları görünür):
//    VCC -> 5V      OUT -> A1      GND -> GND
//
//  PIR NASIL ÇALIŞIR?
//    PIR (Passive InfraRed) vücut ısısının (kızılötesi ışığın) hareketini
//    algılar. Hareket görünce OUT ucunu birkaç saniye HIGH (3.3V) yapar.
//    Modülün üstündeki iki turuncu vida (pot):
//      "Sx" / Sensitivity : algılama mesafesi (~3..7 m)
//      "Tx" / Time        : hareket bitince OUT'un HIGH kalma süresi
//                           (en sola çevirince ~3 sn; testte en kısası iyi)
//    Köşedeki jumper (H/L): H = hareket sürdükçe süre uzar (önerilen).
//
//  ISINMA: PIR açıldıktan sonra ~30-60 sn boyunca rastgele tetiklenir.
//  Bu NORMALDİR. Ana program da bu yüzden ilk 60 sn hareketi yok sayar.
//
//  NE GÖRMELİSİN?
//    1 dakika bekle (ekranda geri sayım var). Sonra elini sensörün önünde
//    salla: "HAREKET VAR" yazmalı. Hareketsiz kalınca birkaç saniye sonra
//    "HAREKET BITTI" yazmalı.
// ============================================================================

#include <Arduino.h>
#include "config.h"

bool sonDurum = false;              // en son bildirilen durum
unsigned long sonGeriSayim = 0;
bool isinmaMesajiYazildi = false;

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_PIR, INPUT);   // PIR'in çıkışını okuyacağız

    Serial.println(F("=== TEST: PIR HAREKET SENSORU (pin A1) ==="));
    Serial.println(F("PIR acilista ~60 sn isinir; bu surede rastgele tetiklenebilir."));
    Serial.println(F("Geri sayim bitince elini sensorun onunde salla."));
}

void loop() {
    unsigned long simdi = millis();

    // Isınma geri sayımı (her 5 sn'de bir yaz)
    if (simdi < ISINMA_MS) {
        if (simdi - sonGeriSayim >= 5000) {
            sonGeriSayim = simdi;
            Serial.print(F("Isiniyor... kalan: "));
            Serial.print((ISINMA_MS - simdi) / 1000);
            Serial.println(F(" sn (bu sirada gelen hareketler guvenilmez)"));
        }
    } else if (!isinmaMesajiYazildi) {
        isinmaMesajiYazildi = true;
        Serial.println(F(">>> Isinma bitti. Simdi elini salla!"));
    }

    // digitalRead(pin): pindeki gerilim HIGH mı LOW mu?
    bool hareket = (digitalRead(PIN_PIR) == HIGH);

    // Yalnızca DEĞİŞİNCE yaz (yoksa ekran aynı satırla dolar).
    if (hareket != sonDurum) {
        sonDurum = hareket;
        if (hareket) {
            Serial.println(F("HAREKET VAR   (OUT = HIGH)"));
        } else {
            Serial.println(F("HAREKET BITTI (OUT = LOW)"));
        }
    }
}
