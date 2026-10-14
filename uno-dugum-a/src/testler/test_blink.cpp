// ============================================================================
//  test_blink.cpp  —  ADIM 0: Kart çalışıyor mu, yükleme oluyor mu?
// ============================================================================
//
//  NE TEST EDER?
//    Hiç kablo takmadan: kartın üstündeki "L" yazan küçük LED (D13'e bağlı)
//    yarım saniyede bir yanıp söner ve Serial Monitor'a mesaj yazılır.
//    Bu çalışıyorsa: USB kablosu, sürücü, PlatformIO ve yükleme TAMAM.
//
//  NASIL ÇALIŞTIRILIR?
//    pio run -d uno-dugum-a -e test_blink -t upload
//    pio device monitor -d uno-dugum-a -e test_blink
//    (VS Code'da: alttaki mavi çubuktan env olarak "test_blink" seç,
//     sonra "Upload" (→) ve "Serial Monitor" (fiş simgesi) düğmelerine bas.)
//
//  NE GÖRMELİSİN?
//    Karttaki L LED'i yanıp sönmeli; Serial Monitor'da "LED YANDI" /
//    "LED SONDU" satırları gelmeli.
//
//  BU DOSYADA ÖĞRENECEKLERİN
//    - setup()/loop() iskeleti
//    - pinMode / digitalWrite
//    - Serial.begin / Serial.println
//    - delay() KULLANMADAN millis() ile zamanlama ("engellemeyen kod")
//
//  NOT: D13, ana programda RFID okuyucunun SCK ucu. RC522 takılıyken bu
//  testi çalıştırmak zarar vermez (RC522 seçili olmadığı için sinyali
//  dinlemez), ama LED de çok sönük/parlak görünebilir.
// ============================================================================

#include <Arduino.h>
#include "config.h"

// LED_BUILTIN: Arduino'nun "karttaki LED hangi pinde" sabiti. UNO'da 13.
const uint8_t LED_PINI = LED_BUILTIN;

// Son değişim zamanı ve LED'in şu anki durumu.
// unsigned long: millis() ile aynı tip (4 bayt, sadece pozitif).
unsigned long sonDegisim = 0;
bool ledYaniyor = false;

// setup(): kart açılınca BİR KEZ çalışır.
void setup() {
    // Seri portu 115200 baud ile başlat. Serial Monitor da 115200 olmalı
    // (platformio.ini'de monitor_speed = 115200 yazıyor).
    Serial.begin(SERI_HIZ);

    // LED pinini ÇIKIŞ yap: bu pine biz gerilim vereceğiz.
    pinMode(LED_PINI, OUTPUT);

    // F("..."): metni Flash bellekte tut, RAM harcama.
    Serial.println(F("=== TEST: BLINK (kart calisiyor mu?) ==="));
    Serial.println(F("Karttaki L LED'i yarim saniyede bir yanip sonmeli."));
    Serial.println(F("Bu yazilari goruyorsan seri port da calisiyor demektir."));
}

// loop(): setup() bittikten sonra sonsuza kadar tekrar tekrar çalışır.
void loop() {
    unsigned long simdi = millis();   // karttaki "saat": açılıştan beri geçen ms

    // 500 ms geçtiyse LED'i değiştir. Geçmediyse hiçbir şey yapma.
    // (delay(500) yazsaydık kart o yarım saniye boyunca başka hiçbir şey
    //  yapamazdı. Bu yöntemle loop() saniyede binlerce kez döner ve araya
    //  başka işler eklenebilir.)
    if (simdi - sonDegisim >= 500) {
        sonDegisim = simdi;
        ledYaniyor = !ledYaniyor;     // true ise false, false ise true yap

        if (ledYaniyor) {
            digitalWrite(LED_PINI, HIGH);   // HIGH = 5V: LED yanar
            Serial.println(F("LED YANDI"));
        } else {
            digitalWrite(LED_PINI, LOW);    // LOW = 0V: LED söner
            Serial.println(F("LED SONDU"));
        }
    }
}
