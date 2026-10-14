// ============================================================================
//  test_rfid.cpp  —  RC522 RFID kart okuyucu testi
// ============================================================================
//
//  BAĞLANTI (RC522 modülünün pin yazılarına göre):
//    SDA  -> D10        SCK  -> D13       MOSI -> D11      MISO -> D12
//    IRQ  -> (boş)      GND  -> GND       RST  -> D9
//    3.3V -> 3.3V   !!! 5V'A BAĞLAMA, MODÜL BOZULUR !!!
//
//  NE GÖRMELİSİN?
//    Açılışta: "RC522 bulundu, surum: 0x92" (0x91, 0x92, 0x88, 0x12 gibi).
//      "0x00" veya "0xFF" yazıyorsa okuyucu cevap vermiyor: kabloları
//      kontrol et (özellikle SDA->D10, RST->D9 ve 3.3V).
//    Kart/anahtarlığı okuyucuya 1-3 cm yaklaştır:
//      "Kart okundu, UID: DEADBEEF (4 bayt)"
//    Bu UID'leri not et: laptoptaki Modül 5 (güvenlik) hangi kartların
//    "ev halkı" olduğunu bu numaralarla bilecek.
// ============================================================================

#include <Arduino.h>
#include "config.h"
#include <SPI.h>
#include <MFRC522.h>

MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: RC522 RFID (SS D10, RST D9, SPI D11-D13, 3.3V!) ==="));

    SPI.begin();
    rfid.PCD_Init();

    // Sürüm kaydını okuyarak okuyucunun cevap verip vermediğine bak.
    byte surum = rfid.PCD_ReadRegister(MFRC522::VersionReg);
    if (surum == 0x00 || surum == 0xFF) {
        Serial.print(F("RC522 CEVAP VERMIYOR (okunan: 0x"));
        Serial.print(surum, HEX);
        Serial.println(F("). Kablolari ve 3.3V beslemeyi kontrol et."));
    } else {
        Serial.print(F("RC522 bulundu, surum: 0x"));
        Serial.println(surum, HEX);
    }
    Serial.println(F("Simdi bir karti okuyucuya 1-3 cm yaklastir..."));
}

void loop() {
    // Yeni kart yoksa hemen çık. (Kart yokken bu yoklama ~25 ms sürer.)
    if (!rfid.PICC_IsNewCardPresent()) {
        return;
    }
    if (!rfid.PICC_ReadCardSerial()) {
        return;
    }

    Serial.print(F("Kart okundu, UID: "));
    for (byte i = 0; i < rfid.uid.size; i++) {
        byte b = rfid.uid.uidByte[i];
        if (b < 0x10) {
            Serial.print('0');      // tek haneli baytların başına 0 koy: 0A
        }
        Serial.print(b, HEX);       // HEX büyük harf yazar: DE AD BE EF
    }
    Serial.print(F("  ("));
    Serial.print(rfid.uid.size);
    Serial.println(F(" bayt)"));

    // Kartı uyut: kaldırıp tekrar yaklaştırana kadar tekrar okunmaz.
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
    Serial.println(F("Karti kaldirip tekrar yaklastirirsan yine okunur."));
}
