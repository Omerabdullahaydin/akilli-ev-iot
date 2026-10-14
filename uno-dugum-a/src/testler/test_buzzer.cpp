// ============================================================================
//  test_buzzer.cpp  —  Aktif buzzer testi (ana programdaki ritimlerle)
// ============================================================================
//
//  BAĞLANTI:
//    Buzzer "+" (uzun bacak / üstünde + yazan) -> D6
//    Buzzer "-"                                 -> GND
//  (3 bacaklı buzzer MODÜLÜ ise: VCC -> 5V, GND -> GND, I/O veya S -> D6)
//
//  AKTİF / PASİF BUZZER FARKI:
//    Aktif buzzer'ın içinde kendi osilatörü vardır: gerilim verince kendisi
//    "biiip" der. Pasif buzzer'a ise ton (frekans) üretmek gerekir.
//    Bu proje AKTİF buzzer kullanır. Pasif buzzer takarsan sadece "tık"
//    sesi duyarsın.
//
//  NE DUYMALISIN? (her adım Serial Monitor'da da yazar)
//    1) 1 sn sürekli öt            (siren)
//    2) 2 sn sessizlik
//    3) 4 sn hızlı kesik: 200/200  (yangın / gaz ritmi)
//    4) 2 sn sessizlik
//    5) 5 sn yavaş kesik: 600/600  (su baskını ritmi)
//    6) 3 sn sessizlik, sonra baştan.
//
//  TERS ÇALIŞIYORSA: "Sessiz" denen yerde ötüyor, "öt" denen yerde
//  susuyorsa buzzer modülün LOW ile tetikleniyordur: config.h'de
//  BUZZER_OTEN_SEVIYE değerini LOW yap.
// ============================================================================

#include <Arduino.h>
#include "config.h"

// Test adımları. Her adımın bir modu ve süresi var.
// enum: okunaklı adlar listesi (bkz. alarm.cpp'deki açıklama).
enum Mod { SESSIZ, SUREKLI, HIZLI, YAVAS };

// struct ile her adımı paketliyoruz: mod, süre (ms), ekrana yazılacak açıklama.
struct Adim {
    Mod mod;
    unsigned long sureMs;
    const char* aciklama;
};

// Adımların listesi (dizi). Açıklama metinleri kısa tutuldu çünkü bu dizi
// RAM'de duruyor.
const Adim adimlar[] = {
    { SUREKLI, 1000, "1 sn SUREKLI otmeli (siren)" },
    { SESSIZ,  2000, "Sessiz olmali" },
    { HIZLI,   4000, "HIZLI kesik otmeli: 200 ms / 200 ms (yangin, gaz)" },
    { SESSIZ,  2000, "Sessiz olmali" },
    { YAVAS,   5000, "YAVAS kesik otmeli: 600 ms / 600 ms (su baskini)" },
    { SESSIZ,  3000, "Sessiz olmali. Sonra test bastan baslar." },
};
// Dizideki eleman sayısı = toplam bayt / bir elemanın baytı
const uint8_t ADIM_SAYISI = sizeof(adimlar) / sizeof(adimlar[0]);

uint8_t adimNo = 0;
unsigned long adimBaslangic = 0;
unsigned long sonDegisim = 0;
bool otuyor = false;

void buzzerYaz(bool otsun) {
    if (otsun) {
        digitalWrite(PIN_BUZZER, BUZZER_OTEN_SEVIYE);
    } else {
        digitalWrite(PIN_BUZZER, !BUZZER_OTEN_SEVIYE);
    }
}

// Yeni bir adıma geç ve ekrana ne duyulması gerektiğini yaz.
void adimaBasla(uint8_t no) {
    adimNo = no;
    adimBaslangic = millis();
    sonDegisim = adimBaslangic;
    otuyor = (adimlar[no].mod != SESSIZ);   // sessiz değilse "öterek" başla
    buzzerYaz(otuyor);
    Serial.print(F("Simdi: "));
    Serial.println(adimlar[no].aciklama);
}

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_BUZZER, OUTPUT);
    buzzerYaz(false);

    Serial.println(F("=== TEST: AKTIF BUZZER (pin D6) ==="));
    Serial.println(F("Asagidaki her satiri okurken buzzer'i dinle."));
    adimaBasla(0);
}

void loop() {
    unsigned long simdi = millis();
    const Adim& adim = adimlar[adimNo];   // & : kopya değil, dizideki elemanın kendisi

    // Kesik modlarda yarım periyot dolunca aç/kapa.
    if (adim.mod == HIZLI || adim.mod == YAVAS) {
        unsigned long yarim = BUZZER_YAVAS_MS;
        if (adim.mod == HIZLI) {
            yarim = BUZZER_HIZLI_MS;
        }
        if (simdi - sonDegisim >= yarim) {
            sonDegisim = simdi;
            otuyor = !otuyor;
            buzzerYaz(otuyor);
        }
    }

    // Adımın süresi dolduysa bir sonrakine geç (sonuncudan sonra başa dön).
    if (simdi - adimBaslangic >= adim.sureMs) {
        uint8_t sonraki = adimNo + 1;
        if (sonraki >= ADIM_SAYISI) {
            sonraki = 0;
        }
        adimaBasla(sonraki);
    }
}
