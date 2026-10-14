// ============================================================================
//  test_lcd.cpp  —  16x2 I2C LCD testi
// ============================================================================
//
//  BAĞLANTI:
//    GND -> GND     VCC -> 5V     SDA -> A4     SCL -> A5
//  ÖNCE test_i2c_tarayici ile adresi bul ve config.h'deki LCD_ADRES'e yaz.
//
//  NE GÖRMELİSİN?
//    Üst satır: "Merhaba!"     Alt satır: "Sayac: 0", 1, 2, ... (saniyede bir)
//    Her 5 saniyede bir arka ışık kısa süre söner-yanar.
//    Serial Monitor da ne olması gerektiğini yazar.
//
//  EKRAN BOŞ VEYA SADECE KUTUCUKLAR VARSA (en sık sorun!)
//    LCD'nin arkasındaki mavi kutudaki küçük vidayı (kontrast potu) küçük
//    bir tornavidayla yavaşça çevir. Yazı genelde bir noktada belirir.
//    - Arka ışık hiç yanmıyorsa: sırt kartındaki "LED" jumper'ı takılı mı?
//    - Serial'de "LCD BULUNAMADI" yazıyorsa: adres veya kablo yanlış.
// ============================================================================

#include <Arduino.h>
#include "config.h"
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// LCD nesnesi: adres, 16 sütun, 2 satır.
LiquidCrystal_I2C lcd(LCD_ADRES, 16, 2);

unsigned long sonSayac = 0;
unsigned long sayac = 0;
unsigned long sonIsikTesti = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: 16x2 I2C LCD (SDA A4, SCL A5) ==="));
    Serial.print(F("Kullanilan adres (config.h LCD_ADRES): 0x"));
    Serial.println(LCD_ADRES, HEX);

    Wire.begin();
    Wire.setWireTimeout(5000, true);

    // Önce LCD adreste cevap veriyor mu bakalım.
    Wire.beginTransmission(LCD_ADRES);
    if (Wire.endTransmission() != 0) {
        Serial.println(F("LCD BULUNAMADI! test_i2c_tarayici ile adresi kontrol et."));
        Serial.println(F("(Program yine de devam ediyor.)"));
    }

    Serial.println(F("LCD baslatiliyor (~1 sn)..."));
    lcd.init();
    lcd.backlight();

    lcd.setCursor(0, 0);           // sütun 0, satır 0 (üst satır)
    lcd.print(F("Merhaba!"));
    Serial.println(F("Simdi ust satirda 'Merhaba!' yazmali."));
    Serial.println(F("Alt satirda saniyede bir artan 'Sayac' gormelisin."));
    Serial.println(F("Yazi yoksa: arkadaki kontrast vidasini cevir."));
}

void loop() {
    unsigned long simdi = millis();

    // Saniyede bir sayacı güncelle.
    if (simdi - sonSayac >= 1000) {
        sonSayac = simdi;
        lcd.setCursor(0, 1);       // alt satırın başı
        lcd.print(F("Sayac: "));
        lcd.print(sayac);
        sayac++;
    }

    // 5 saniyede bir arka ışık testi.
    if (simdi - sonIsikTesti >= 5000) {
        sonIsikTesti = simdi;
        Serial.println(F("Simdi arka isik 0,5 sn sonmeli..."));
        lcd.noBacklight();
        delay(500);                // testte kısa bir delay sorun değil
        lcd.backlight();
        Serial.println(F("...ve tekrar yanmali."));
    }
}
