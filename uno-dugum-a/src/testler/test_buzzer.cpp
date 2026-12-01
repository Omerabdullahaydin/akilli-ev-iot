// ============================================================================
//  test_buzzer.cpp  —  Buzzer testi (tone() ile, ana programdaki ritimlerle)
// ============================================================================
//
//  BAĞLANTI:
//    Buzzer "+" (uzun bacak / üstünde + yazan) -> D4
//    Buzzer "-"                                 -> GND
//  (3 bacaklı buzzer MODÜLÜ ise: VCC -> 5V, GND -> GND, I/O veya S -> D4)
//
//  Ses tone() ile üretilir: hem pasif hem aktif buzzerda çalışır.
//
//  NE DUYMALISIN? (her adım Serial Monitor'da da yazar)
//    1) 1 sn sürekli öt                 (siren, 1800 Hz)
//    2) 2 sn sessizlik
//    3) 4 sn hızlı ritim: 1800/1200 Hz, 180 ms (alarm sesi)
//    4) 3 sn sessizlik, sonra baştan.
// ============================================================================

#include <Arduino.h>
#include "config.h"

// Test adımları. Her adımın bir modu ve süresi var.
// enum: okunaklı adlar listesi (bkz. alarm.cpp'deki açıklama).
enum Mod { SESSIZ, SUREKLI, HIZLI };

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
    { HIZLI,   4000, "ALARM sesi: 1800/1200 Hz, 180 ms (yangin, gaz, yakin)" },
    { SESSIZ,  3000, "Sessiz olmali. Sonra test bastan baslar." },
};
// Dizideki eleman sayısı = toplam bayt / bir elemanın baytı
const uint8_t ADIM_SAYISI = sizeof(adimlar) / sizeof(adimlar[0]);

uint8_t adimNo = 0;
unsigned long adimBaslangic = 0;
unsigned long sonDegisim = 0;
bool otuyor = false;

// hz > 0: o frekansta çal. 0: sustur.
void buzzerNota(unsigned int hz) {
    if (hz > 0) {
        tone(PIN_BUZZER, hz);
    } else {
        noTone(PIN_BUZZER);
        digitalWrite(PIN_BUZZER, LOW);
    }
}

// Yeni bir adıma geç ve ekrana ne duyulması gerektiğini yaz.
void adimaBasla(uint8_t no) {
    adimNo = no;
    adimBaslangic = millis();
    sonDegisim = adimBaslangic;
    otuyor = (adimlar[no].mod != SESSIZ);   // sessiz değilse "öterek" başla
    buzzerNota(otuyor ? BUZZER_YUKSEK_HZ : 0);
    Serial.print(F("Simdi: "));
    Serial.println(adimlar[no].aciklama);
}

void setup() {
    Serial.begin(SERI_HIZ);
    pinMode(PIN_BUZZER, OUTPUT);
    buzzerNota(0);

    Serial.println(F("=== TEST: BUZZER (pin D4) ==="));
    Serial.println(F("Asagidaki her satiri okurken buzzer'i dinle."));
    adimaBasla(0);
}

void loop() {
    unsigned long simdi = millis();
    const Adim& adim = adimlar[adimNo];   // & : kopya değil, dizideki elemanın kendisi

    // Kesik modlarda yarım periyot dolunca aç/kapa.
    if (adim.mod == HIZLI) {
        unsigned long yarim = BUZZER_HIZLI_MS;
        if (simdi - sonDegisim >= yarim) {
            sonDegisim = simdi;
            otuyor = !otuyor;
            buzzerNota(otuyor ? BUZZER_YUKSEK_HZ : BUZZER_ALCAK_HZ);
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
