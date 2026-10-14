// ============================================================================
//  test_kapi.cpp  —  Kapı/pencere düğmesi testi (INPUT_PULLUP ve debounce)
// ============================================================================
//
//  BAĞLANTI (dirence gerek YOK):
//    Düğmenin bir bacağı -> D7
//    Çapraz karşısındaki bacağı -> GND
//  (4 bacaklı küçük "tact" düğmelerde bacaklar ikişer ikişer içeriden
//   bağlıdır. Hangi ikilinin bağlı olduğunu karıştırmamak için ÇAPRAZ
//   köşedeki iki bacağı kullan: onlar her zaman düğme üzerinden bağlanır.)
//
//  INPUT_PULLUP NEDİR?
//    Pinin içinde 5V'a giden ~35 kΩ'luk bir direnç açılır. Düğme
//    basılı değilken pin bu dirençle HIGH okur; basınca pin doğrudan
//    GND'ye bağlanır ve LOW okur. Harici direnç gerekmez ve pin hiçbir
//    zaman "havada" kalmaz.
//
//  DEBOUNCE NEDİR?
//    Mekanik kontaklar basınca birkaç ms titrer: pin LOW-HIGH-LOW-HIGH olur.
//    Bu test HEM ham (titreyen) değişimleri sayar HEM de 50 ms kuralıyla
//    temizlenmiş sonucu yazar. Bir kez basınca "ham degisim" sayısının
//    bazen 2'den fazla arttığını görebilirsin: işte o titreşim!
//
//  NE GÖRMELİSİN?
//    Düğmeye bas:   "KAPI ACIK"   (config.h KAPI_BASILIYKEN_ACIK = 1 iken)
//    Düğmeyi bırak: "KAPI KAPALI"
// ============================================================================

#include <Arduino.h>
#include "config.h"

bool sonHam = false;                // en son okunan ham değer (basılı mı)
unsigned long sonHamDegisim = 0;    // ham değerin en son değiştiği an
bool temizDurum = false;            // debounce edilmiş "basılı mı"
unsigned long hamDegisimSayisi = 0; // titreşimleri görmek için sayaç

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_KAPI, INPUT_PULLUP);

    sonHam = (digitalRead(PIN_KAPI) == LOW);   // LOW = basılı
    temizDurum = sonHam;

    Serial.println(F("=== TEST: KAPI DUGMESI (pin D7, INPUT_PULLUP) ==="));
    Serial.println(F("Dugmeye bas ve birak. Her degisimde bir satir yazilacak."));
    if (KAPI_BASILIYKEN_ACIK) {
        Serial.println(F("Ayar: KAPI_BASILIYKEN_ACIK = 1 -> basiliyken kapi ACIK sayilir."));
    } else {
        Serial.println(F("Ayar: KAPI_BASILIYKEN_ACIK = 0 -> basili DEGILKEN kapi ACIK sayilir (reed switch)."));
    }
}

void loop() {
    unsigned long simdi = millis();
    bool ham = (digitalRead(PIN_KAPI) == LOW);

    // 1) Ham değer değişti mi? (titreşim dahil her değişim)
    if (ham != sonHam) {
        sonHam = ham;
        sonHamDegisim = simdi;
        hamDegisimSayisi++;
    }

    // 2) Ham değer 50 ms boyunca sabit kaldı ve temiz durumdan farklı mı?
    if (ham != temizDurum && simdi - sonHamDegisim >= KAPI_DEBOUNCE_MS) {
        temizDurum = ham;

        // Basılı mı -> kapı açık mı? (config.h ayarına göre)
        bool kapiAcik = temizDurum;
        if (!KAPI_BASILIYKEN_ACIK) {
            kapiAcik = !temizDurum;
        }

        if (kapiAcik) {
            Serial.print(F("KAPI ACIK   "));
        } else {
            Serial.print(F("KAPI KAPALI "));
        }
        Serial.print(F("(dugme "));
        if (temizDurum) {
            Serial.print(F("basili"));
        } else {
            Serial.print(F("birakildi"));
        }
        Serial.print(F(", simdiye kadar ham degisim sayisi: "));
        Serial.print(hamDegisimSayisi);
        Serial.println(F(")"));
    }
}
