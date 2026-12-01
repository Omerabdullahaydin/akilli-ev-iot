// ============================================================================
//  test_mesafe.cpp  —  HC-SR04 mesafe sensörü testi
// ============================================================================
//
//  BAĞLANTI:
//    HC-SR04  VCC  -> 5V
//    HC-SR04  GND  -> GND
//    HC-SR04  Trig -> D3
//    HC-SR04  Echo -> D5
//
//  NE GÖRMELİSİN?
//    Her 300 ms'de:  "Mesafe: 42 cm"  veya yankı yoksa  "Mesafe: yok"
//    Elini sensörün önüne yaklaştır: sayı küçülmeli. 25 cm'nin altında
//    "<<< COK YAKIN (alarm esigi) >>>" yazar.
//
//  BİLMEN GEREKEN
//    Trig'e 10 mikrosaniyelik darbe verilir, sensör ses yollar, Echo pini
//    sesin gidip gelme süresi kadar HIGH kalır. Mesafe = süre * 0.0343 / 2.
//    Trig ile Echo yer değiştirirse hep "yok" yazar (sensör bozulmaz).
// ============================================================================

#include <Arduino.h>
#include "config.h"

unsigned long sonYazdirma = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_TRIG, OUTPUT);
    pinMode(PIN_ECHO, INPUT);
    digitalWrite(PIN_TRIG, LOW);
    Serial.println(F("=== TEST: HC-SR04 MESAFE (Trig D3, Echo D5) ==="));
}

void loop() {
    unsigned long simdi = millis();
    if (simdi - sonYazdirma < 300) {
        return;
    }
    sonYazdirma = simdi;

    digitalWrite(PIN_TRIG, LOW);
    delayMicroseconds(2);
    digitalWrite(PIN_TRIG, HIGH);
    delayMicroseconds(10);
    digitalWrite(PIN_TRIG, LOW);

    unsigned long sure = pulseIn(PIN_ECHO, HIGH, MESAFE_ZAMAN_ASIMI_US);
    if (sure == 0) {
        Serial.println(F("Mesafe: yok"));
        return;
    }
    int cm = (int)((sure * 343UL) / 20000UL);
    Serial.print(F("Mesafe: "));
    Serial.print(cm);
    Serial.print(F(" cm"));
    if (cm <= MESAFE_ESIK_CM) {
        Serial.print(F("   <<< COK YAKIN (alarm esigi) >>>"));
    }
    Serial.println();
}
