// ============================================================================
//  test_su.cpp  —  Su seviyesi sensörü: ham değer ve KALİBRASYON
// ============================================================================
//
//  BAĞLANTI:
//    "+" -> 5V      "-" -> GND      "S" -> A1
//
//  NASIL ÇALIŞIR?
//    Sensörün üstündeki çizgiler (iletken izler) suya girince su, izler
//    arasında akım iletir. Ne kadar çok iz ıslanırsa A1'deki gerilim o kadar
//    artar. Kuru: ~0-50, ıslak ucu: ~300-500, tamamen batmış: ~600+.
//
//  KALİBRASYON
//    1) Sensör KURU iken değeri not et (örn. 10).
//    2) Bir bardak suya yalnızca ALT UCUNU (~1 cm) daldır, değeri not et
//       (örn. 420). "Su baskını" dediğimiz an bu.
//    3) Eşik = ikisinin arasında, ıslak değere yakın. Örn: 300.
//    4) include/config.h -> SU_ESIK  (veya {"cmd":"config","water":300})
//    Not: Alarm, değer "eşik - 50" altına inip 5 sn öyle kalınca biter.
//    Kurulama sonrası değer hemen 0'a inmeyebilir; peçeteyle kurula.
//
//  İPUCU: Bu ucuz sensörler sürekli enerjili kalınca zamanla paslanır.
//  Prototip için sorun değil; uzun süreli kullanımda değişebilir.
// ============================================================================

#include <Arduino.h>
#include "config.h"

unsigned long sonYazma = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: SU SEVIYESI SENSORU (pin A1) ==="));
    Serial.println(F("Once KURU degeri, sonra ucu suya batmis degeri not et."));
    Serial.print(F("Su anki esik (SU_ESIK): "));
    Serial.println(SU_ESIK);
}

void loop() {
    unsigned long simdi = millis();
    if (simdi - sonYazma < 500) {
        return;
    }
    sonYazma = simdi;

    int deger = analogRead(PIN_SU);
    Serial.print(F("Su ham degeri: "));
    Serial.print(deger);

    if (deger >= SU_ESIK) {
        Serial.println(F("   -> ESIK USTU (ana programda SU BASKINI alarmi)"));
    } else if (deger < 50) {
        Serial.println(F("   -> kuru"));
    } else {
        Serial.println(F("   -> biraz islak, esigin altinda"));
    }
}
