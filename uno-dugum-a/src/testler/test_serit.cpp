// ============================================================================
//  test_serit.cpp  —  WS2812B şerit LED: renkler ve parlaklık
// ============================================================================
//
//  NE TEST EDER?
//    Şerit LED'in veri hattını (D8) ve renk sırasını. Şerit sırayla kırmızı,
//    yeşil, mavi, beyaz yanar, sonra söner. Her renk 1,5 sn kalır.
//
//  NASIL ÇALIŞTIRILIR?
//    pio run -d uno-dugum-a -e test_serit -t upload
//    pio device monitor -d uno-dugum-a -e test_serit
//
//  KABLOLAMA
//    Şerit DIN  -> 330-470 ohm direnç -> D8
//    Şerit 5V   -> AYRI 5V adaptör (+) ve 1000 uF kondansatörün + ucu
//    Şerit GND  -> adaptör (-), kondansatörün - ucu VE Arduino GND
//    (USB'den şerit besleme: 30 LED tam beyazda ~1,8 A çeker, USB yetmez.)
//
//  NE GÖRMELİSİN?
//    Kırmızı -> yeşil -> mavi -> beyaz -> kapalı sırası. Renkler karışıksa
//    (kırmızı yerine yeşil yanıyorsa) şeridin renk sırası farklıdır:
//    serit.cpp'deki NEO_GRB yerine NEO_RGB dene.
//
//  BU DOSYADA ÖĞRENECEKLERİN
//    - Adreslenebilir LED: tek pinle her LED'e ayrı renk
//    - setBrightness ile güç sınırı
// ============================================================================

#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include "config.h"

static Adafruit_NeoPixel serit(SERIT_LED_SAYISI, PIN_SERIT, NEO_GRB + NEO_KHZ800);

static const uint32_t RENKLER[] = {
    0xFF0000,   // kırmızı
    0x00FF00,   // yeşil
    0x0000FF,   // mavi
    0xFFFFFF,   // beyaz
    0x000000    // kapalı
};
static const char* const ADLAR[] = {"KIRMIZI", "YESIL", "MAVI", "BEYAZ", "KAPALI"};

static uint8_t sira = 0;
static unsigned long sonDegisim = 0;

static void renkYaz(uint8_t i) {
    for (uint16_t k = 0; k < SERIT_LED_SAYISI; k++) {
        serit.setPixelColor(k, RENKLER[i]);
    }
    serit.show();
    Serial.print(F("Renk: "));
    Serial.println(ADLAR[i]);
}

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: SERIT LED (pin D8) ==="));
    serit.begin();
    serit.setBrightness(SERIT_MAX_PARLAKLIK);
    renkYaz(0);
    sonDegisim = millis();
}

void loop() {
    if (millis() - sonDegisim >= 1500UL) {
        sonDegisim = millis();
        sira = (sira + 1) % 5;
        renkYaz(sira);
    }
}
