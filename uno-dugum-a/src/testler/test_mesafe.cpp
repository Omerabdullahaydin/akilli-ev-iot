// ============================================================================
//  test_mesafe.cpp  —  HC-SR04 ultrasonik mesafe sensörü testi
// ============================================================================
//
//  BAĞLANTI:
//    VCC -> 5V     Trig -> D4     Echo -> D5     GND -> GND
//
//  NASIL ÇALIŞIR?
//    Trig'e 10 µs'lik darbe verilir, sensör ultrason "bağırır". Ses bir
//    cisme çarpıp döner; Echo ucu bu yolculuk süresi kadar HIGH kalır.
//    Ses 1 cm'yi gidip dönmek için ~58 µs harcar: mesafe = süre / 58.
//
//  NE GÖRMELİSİN?
//    Saniyede ~5 kez "Mesafe: 42 cm". Elini sensöre yaklaştırıp uzaklaştır;
//    sayı değişmeli. Cetvelle ölç: ±1-2 cm tutmalı.
//    Eşiğin (config.h YAKLASMA_CM = 30) altına inince "<< YAKIN" yazar.
//    Önde 4 m içinde hiçbir şey yoksa "olcum yok (yanki gelmedi)" yazar.
//
//  İPUCU: Yumuşak/eğik yüzeyler (kumaş, açılı duvar) sesi yutar veya başka
//  yöne yansıtır; ölçüm kaçabilir. Sensörü kapıya dik bakacak şekilde koy.
// ============================================================================

#include <Arduino.h>
#include "config.h"

unsigned long sonOlcum = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_TRIG, OUTPUT);
    pinMode(PIN_ECHO, INPUT);
    digitalWrite(PIN_TRIG, LOW);

    Serial.println(F("=== TEST: HC-SR04 MESAFE (Trig D4, Echo D5) ==="));
    Serial.println(F("Elini sensore yaklastir/uzaklastir; cm degeri degismeli."));
    Serial.print(F("Yaklasma esigi (config.h YAKLASMA_CM): "));
    Serial.print(YAKLASMA_CM);
    Serial.println(F(" cm"));
}

void loop() {
    unsigned long simdi = millis();
    if (simdi - sonOlcum < 200) {
        return;
    }
    sonOlcum = simdi;

    // Tetik darbesi
    digitalWrite(PIN_TRIG, LOW);
    delayMicroseconds(2);
    digitalWrite(PIN_TRIG, HIGH);
    delayMicroseconds(10);
    digitalWrite(PIN_TRIG, LOW);

    // pulseIn(pin, HIGH, zamanAsimi): pin HIGH olunca saymaya başlar, LOW
    // olunca durur, süreyi µs olarak verir. Zaman aşımında 0 döner.
    unsigned long sure = pulseIn(PIN_ECHO, HIGH, MESAFE_ZAMAN_ASIMI_US);

    if (sure == 0) {
        Serial.println(F("olcum yok (yanki gelmedi: onde cisim yok veya > ~4 m)"));
        return;
    }

    unsigned long cm = sure / 58;
    Serial.print(F("Mesafe: "));
    Serial.print(cm);
    Serial.print(F(" cm   (yanki suresi "));
    Serial.print(sure);
    Serial.print(F(" us)"));
    if (cm < YAKLASMA_CM) {
        Serial.print(F("   << YAKIN"));
    }
    Serial.println();
}
