// ============================================================================
//  test_sustur.cpp  —  Alarm susturma butonu testi
// ============================================================================
//
//  BAĞLANTI:
//    Butonun bir ucu -> D6, diğer ucu -> GND   (dahili pull-up kullanılır)
//
//  NE GÖRMELİSİN?
//    Butona her basışta "BASILDI (sayi: N)" yazar, bırakınca "birakildi".
// ============================================================================

#include <Arduino.h>
#include "config.h"

bool sonDurum = false;
unsigned long sonDegisim = 0;
bool kararli = false;
unsigned long sayac = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_SUSTUR, INPUT_PULLUP);
    Serial.println(F("=== TEST: SUSTUR BUTONU (pin D6) ==="));
}

void loop() {
    unsigned long simdi = millis();
    bool ham = (digitalRead(PIN_SUSTUR) == LOW);   // basılıyken LOW
    if (ham != sonDurum) {
        sonDurum = ham;
        sonDegisim = simdi;
    } else if (ham != kararli && simdi - sonDegisim >= SUSTUR_DEBOUNCE_MS) {
        kararli = ham;
        if (ham) {
            sayac++;
            Serial.print(F("BASILDI (sayi: "));
            Serial.print(sayac);
            Serial.println(F(")"));
        } else {
            Serial.println(F("birakildi"));
        }
    }
}
