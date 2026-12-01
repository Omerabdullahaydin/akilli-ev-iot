// ============================================================================
//  serit.cpp  —  WS2812B şerit LED: "nasıl yapılır" kısmı
// ============================================================================
//
//  GÜÇ UYARISI
//  -----------
//  30 LED tam beyazda yaklaşık 1,8 A çeker; bu USB'den gelen akımın çok
//  üstündedir. Şerit AYRI bir 5V adaptörden beslenmeli, adaptörün GND'si
//  Arduino GND'sine bağlanmalıdır. Şeridin + ucuna 1000 uF kondansatör,
//  veri hattının önüne 330-470 ohm direnç koy. SERIT_MAX_PARLAKLIK ile
//  parlaklık bir üst sınırla kısılır (config.h).
//
//  NEDEN SADECE DEĞİŞİNCE show() ÇAĞIRIYORUZ?
//  ------------------------------------------
//  show() şeride veriyi gönderirken yaklaşık 1 ms boyunca kesmeleri kapatır.
//  Bu sürede seri porttan gelen baytlar kaybolabilir. Bu yüzden yalnızca
//  renk gerçekten değiştiğinde gönderiyoruz.
//
//  Okuma sırası: serit.h -> BU DOSYA -> seri_protokol.cpp'ye geri dön
// ============================================================================

#include "serit.h"
#include "config.h"

#if OZELLIK_SERIT
#include <Adafruit_NeoPixel.h>
static Adafruit_NeoPixel serit(SERIT_LED_SAYISI, PIN_SERIT, NEO_GRB + NEO_KHZ800);
#endif

// Şu anki renk (0..255) ve "on":true için hatırlanan son beyaz seviye.
static uint8_t renkK = 0;
static uint8_t renkY = 0;
static uint8_t renkM = 0;
static uint8_t sonSifirOlmayanSeviye = 100;   // PROTOKOL.md: ilk açılışta 100

// Renk değişkenlerini şeride yazar.
static void seritiGuncelle() {
#if OZELLIK_SERIT
    uint32_t renk = serit.Color(renkK, renkY, renkM);
    for (uint16_t i = 0; i < SERIT_LED_SAYISI; i++) {
        serit.setPixelColor(i, renk);
    }
    serit.show();
#endif
}

void seritBaslat() {
#if OZELLIK_SERIT
    serit.begin();
    serit.setBrightness(SERIT_MAX_PARLAKLIK);
    serit.clear();
    serit.show();
#endif
}

void seritIsikAyarla(uint8_t seviye) {
    if (seviye > 100) {
        seviye = 100;
    }
    if (seviye > 0) {
        sonSifirOlmayanSeviye = seviye;
    }
    // 0..100 -> 0..255 (uint16_t: çarpım 255*100 = 25500, uint8_t'e sığmaz)
    uint8_t deger = (uint8_t)(((uint16_t)seviye * 255) / 100);
    renkK = deger;
    renkY = deger;
    renkM = deger;
    seritiGuncelle();
}

void seritRenkAyarla(uint8_t kirmizi, uint8_t yesil, uint8_t mavi) {
    renkK = kirmizi;
    renkY = yesil;
    renkM = mavi;
    seritiGuncelle();
}

void seritSonSeviyeyiAc() {
    seritIsikAyarla(sonSifirOlmayanSeviye);
}

void seritKapat() {
    renkK = 0;
    renkY = 0;
    renkM = 0;
    seritiGuncelle();
}

uint8_t seritKirmizi() { return renkK; }
uint8_t seritYesil()   { return renkY; }
uint8_t seritMavi()    { return renkM; }

uint8_t seritSeviye() {
    uint8_t enBuyuk = renkK;
    if (renkY > enBuyuk) { enBuyuk = renkY; }
    if (renkM > enBuyuk) { enBuyuk = renkM; }
    // 0..255 -> 0..100, yuvarlayarak
    return (uint8_t)(((uint16_t)enBuyuk * 100 + 127) / 255);
}
