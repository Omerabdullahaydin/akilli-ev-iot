// ============================================================================
//  test_ses.cpp  —  Ses sensörü: tepe değer, alkış ve KALİBRASYON
// ============================================================================
//
//  BAĞLANTI (KY-038 / KY-037 / LM393 tipi modül):
//    "+" / VCC -> 5V     G / GND -> GND     A0 / AO (analog) -> A3
//    (D0 / DO ucu kullanılmıyor.)
//
//  NASIL ÇALIŞIR?
//    Mikrofonun sinyali, sessizken bir "orta" değer etrafında durur (ör. 500).
//    Ses gelince değer bu ortanın altına-üstüne hızla salınır. Alkış gibi
//    ani sesler kısa ama yüksek bir tepe yapar. Bu yüzden ses sensörünü çok
//    sık okuyup EN YÜKSEK değere bakıyoruz.
//
//  KALİBRASYON
//    1) Sessiz odada "tepe" değerini izle (örn. 520..530 arası oynar).
//    2) Bir kez alkışla, tepe değerini not et (örn. 750).
//    3) Eşik = ikisinin arasında, alkışa yakın: örn. 650.
//       include/config.h -> ALKIS_ESIK   (veya {"cmd":"config","clap":650})
//    4) Sessizken bile tepe değeri eşiğe çok yakınsa veya hiç
//       değişmiyorsa modülün üstündeki mavi potu (vidayı) küçük
//       tornavidayla çevir: "orta" değer kayar. Sessizken ~500 civarı ideal.
//
//  NE GÖRMELİSİN?
//    Her 250 ms'de bir "tepe: 527". Alkışlayınca ">>> ALKIS! <<<" yazmalı.
// ============================================================================

#include <Arduino.h>
#include "config.h"

int pencereTepe = 0;                  // son 250 ms'nin en yüksek değeri
unsigned long pencereBaslangic = 0;
unsigned long sonAlkis = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: SES SENSORU (pin A3) ==="));
    Serial.println(F("Sessizken tepe degerini izle, sonra bir kez alkisla."));
    Serial.print(F("Su anki alkis esigi (ALKIS_ESIK): "));
    Serial.println(ALKIS_ESIK);
}

void loop() {
    unsigned long simdi = millis();

    // Her turda oku (alkışı kaçırmamak için mümkün olduğunca sık).
    int deger = analogRead(PIN_SES);
    if (deger > pencereTepe) {
        pencereTepe = deger;
    }

    // Alkış: eşik aşıldı ve son alkıştan beri 300 ms geçti.
    if (deger >= ALKIS_ESIK && simdi - sonAlkis >= ALKIS_BEKLEME_MS) {
        sonAlkis = simdi;
        Serial.print(F(">>> ALKIS! <<<  (deger "));
        Serial.print(deger);
        Serial.println(F(")"));
    }

    // 250 ms'de bir pencerenin tepesini yaz ve sıfırla.
    if (simdi - pencereBaslangic >= 250) {
        Serial.print(F("tepe: "));
        Serial.println(pencereTepe);
        pencereTepe = 0;
        pencereBaslangic = simdi;
    }
}
