// ============================================================================
//  test_ldr.cpp  —  LDR (ışığa duyarlı direnç) testi ve KALİBRASYON
// ============================================================================
//
//  BAĞLANTI (gerilim bölücü):
//      5V ---[ LDR ]---+---[ 10K direnç ]--- GND
//                      |
//                      A2
//
//  GERİLİM BÖLÜCÜ NEDİR?
//    Seri bağlı iki direnç, aradaki noktada gerilimi "paylaştırır". LDR'nin
//    direnci aydınlıkta düşer (birkaç kΩ), karanlıkta çok yükselir (yüzlerce
//    kΩ). LDR 5V tarafında olduğu için: ışık artınca A2'deki gerilim ARTAR.
//    Arduino gerilimi değil sadece "değeri" görür: 0 (karanlık) .. 1023 (çok parlak).
//
//  NE GÖRMELİSİN?
//    Elinle LDR'yi kapat: değer DÜŞMELİ.
//    Telefon fenerini tut: değer YÜKSELMELİ.
//    Tersi oluyorsa LDR ile 10K yer değiştirmiştir: config.h'de LDR_TERS 1 yap.
//
//  "light" DEĞERİ
//    Ana program 0..1023'ü 0..100'e çevirip "light" olarak gönderir.
//    Laptop örneğin "light < 20 ise akşam oldu, ışığı aç" gibi kararlar
//    verebilir; o eşiği seçmek için bu testteki yüzdeleri not et
//    (oda karanlıkken / gündüz / lamba açıkken).
// ============================================================================

#include <Arduino.h>
#include "config.h"

unsigned long sonYazma = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: LDR ISIK SENSORU (pin A2) ==="));
    Serial.println(F("Elinle kapat: deger dusmeli. Fener tut: deger yukselmeli."));
}

void loop() {
    unsigned long simdi = millis();
    if (simdi - sonYazma < 500) {
        return;
    }
    sonYazma = simdi;

    int ham = analogRead(PIN_LDR);

    // Ana programdaki aynı hesap: 0..1023 -> 0..100 (long ile, taşmasın).
    long yuzde = (long)ham * 100L / 1023L;
    if (LDR_TERS) {
        yuzde = 100 - yuzde;
    }

    Serial.print(F("LDR ham: "));
    Serial.print(ham);
    Serial.print(F("   light: "));
    Serial.print(yuzde);
    Serial.print(F(" / 100   "));

    // Basit bir çubuk grafik: her 5 puan için bir '#'
    for (long i = 0; i < yuzde; i += 5) {
        Serial.print('#');
    }
    Serial.println();
}
