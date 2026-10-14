// ============================================================================
//  test_i2c_tarayici.cpp  —  I2C hattındaki cihazları bul (LCD adresi kaç?)
// ============================================================================
//
//  BAĞLANTI (LCD'nin arkasındaki 4 pinli I2C kartı):
//    GND -> GND     VCC -> 5V     SDA -> A4     SCL -> A5
//
//  NE YAPAR?
//    I2C'de her cihazın bir adresi vardır (1..127). Bu program bütün
//    adresleri tek tek "orada kimse var mı?" diye yoklar ve cevap verenleri
//    listeler. LCD sırt kartları genelde 0x27 (PCF8574) veya 0x3F (PCF8574A)
//    adresindedir.
//
//  NE GÖRMELİSİN?
//    "Cihaz bulundu: 0x27"  -> config.h'de LCD_ADRES 0x27 kalsın.
//    "Cihaz bulundu: 0x3F"  -> config.h'de LCD_ADRES'i 0x3F yap.
//    "Hic cihaz bulunamadi" -> kabloları kontrol et (SDA/SCL yer
//                              değiştirmiş olabilir), 5V/GND bağlı mı?
//    Tarama 5 saniyede bir tekrarlanır; kabloyu takıp çıkarınca sonucu görürsün.
// ============================================================================

#include <Arduino.h>
#include "config.h"
#include <Wire.h>    // I2C kütüphanesi (Arduino ile birlikte gelir)

void setup() {
    Serial.begin(SERI_HIZ);
    Wire.begin();
    // Hat sorunluysa (ör. SDA kısa devre) tarama sonsuza dek takılmasın:
    // 5 ms'de cevap gelmezse vazgeç ve I2C donanımını sıfırla.
    Wire.setWireTimeout(5000, true);

    Serial.println(F("=== TEST: I2C TARAYICI (SDA A4, SCL A5) ==="));
}

void loop() {
    Serial.println(F("Taraniyor..."));
    uint8_t bulunan = 0;

    // Adres 1'den 126'ya kadar her birine "boş bir mesaj" gönder.
    for (uint8_t adres = 1; adres < 127; adres++) {
        Wire.beginTransmission(adres);
        // endTransmission() sonucu: 0 = cihaz "buradayım" dedi (ACK).
        uint8_t sonuc = Wire.endTransmission();

        if (sonuc == 0) {
            bulunan++;
            Serial.print(F("  Cihaz bulundu: 0x"));
            if (adres < 16) {
                Serial.print('0');          // 0x07 gibi iki haneli yaz
            }
            Serial.print(adres, HEX);       // HEX: onaltılık sistemde yaz
            if (adres == 0x27 || adres == 0x3F) {
                Serial.print(F("   <- buyuk ihtimalle LCD (config.h LCD_ADRES)"));
            }
            Serial.println();
        } else if (sonuc == 5) {
            Serial.println(F("  ! I2C zaman asimi: hat takili. SDA/SCL kablolarini kontrol et."));
            break;   // döngüden çık
        }
    }

    if (bulunan == 0) {
        Serial.println(F("Hic cihaz bulunamadi. Kablolari kontrol et (SDA->A4, SCL->A5)."));
    } else {
        Serial.print(F("Toplam bulunan cihaz: "));
        Serial.println(bulunan);
    }
    Serial.println();

    // Bu test programında delay() kullanmak sorun değil: başka yapacak işimiz yok.
    delay(5000);
}
