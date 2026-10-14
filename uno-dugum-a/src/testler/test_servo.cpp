// ============================================================================
//  test_servo.cpp  —  SG90 servo (kilit göstergesi) testi
// ============================================================================
//
//  BAĞLANTI:
//    Kahverengi (GND)       -> HARİCİ 5V güç kaynağının GND'si VE Arduino GND
//    Kırmızı   (+5V)        -> HARİCİ 5V güç kaynağının +5V'u
//    Turuncu/sarı (sinyal)  -> D8
//
//  NEDEN HARİCİ GÜÇ? NEDEN ORTAK GND?
//    Servo hareket ederken bir anda birkaç yüz mA akım çekebilir. USB'den
//    beslenen Arduino'nun 5V pini bunu karşılayamaz: kart yeniden başlar
//    veya seri bağlantı kopar. Bu yüzden servo ayrı bir 5V kaynaktan
//    beslenir. Ama sinyalin "0 V" noktası iki tarafta aynı olmalı ki servo
//    sinyali doğru okusun: bu yüzden GND'ler BİRLEŞTİRİLİR (ortak GND).
//
//  NE GÖRMELİSİN?
//    Servo kolu sırayla: 0° (kapalı) -> 90° (açık) -> 0° ... 3 sn arayla.
//    Her hareketten 0,7 sn sonra "detach" yapılır; servo artık zorlamaz.
//    Serial Monitor her adımı yazar.
//
//  SERVO TİTRİYOR / KART RESETLENİYORSA: Güç yetersiz. Harici 5V'u ve
//  ortak GND'yi kontrol et.
// ============================================================================

#include <Arduino.h>
#include "config.h"
#include <Servo.h>

Servo servo;

bool acik = false;                   // şu anki hedef: açık mı?
unsigned long sonHareket = 0;
bool bagli = false;

void servoyuGotur(int aci) {
    servo.write(aci);                // önce açıyı yaz (kütüphane saklar)
    if (!bagli) {
        servo.attach(PIN_SERVO);     // sonra sinyali başlat
        bagli = true;
    }
    sonHareket = millis();
}

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: SG90 SERVO (pin D8, HARICI 5V!) ==="));
    Serial.println(F("Servo 3 sn arayla kapali (0) ve acik (90) konuma gidecek."));
    Serial.println(F("Simdi KAPALI konuma gitmeli."));
    servoyuGotur(KILIT_KAPALI_ACI);
}

void loop() {
    unsigned long simdi = millis();

    // Hareketten 700 ms sonra sinyali kes (detach).
    if (bagli && simdi - sonHareket >= SERVO_BIRAKMA_MS) {
        servo.detach();
        // detach() darbenin ortasına denk gelirse pin HIGH (5V) kalabilir:
        // kütüphane pasif kanalın pinine bir daha dokunmaz. Servo bozuk
        // sinyal alıp titremesin diye pini garantiye alıp LOW yapıyoruz.
        digitalWrite(PIN_SERVO, LOW);
        bagli = false;
        Serial.println(F("  (detach: sinyal kesildi, servo artik zorlamiyor)"));
    }

    // 3 saniyede bir yön değiştir.
    if (simdi - sonHareket >= 3000) {
        acik = !acik;
        if (acik) {
            Serial.print(F("Simdi ACIK konuma gitmeli: "));
            Serial.print(KILIT_ACIK_ACI);
            Serial.println(F(" derece"));
            servoyuGotur(KILIT_ACIK_ACI);
        } else {
            Serial.print(F("Simdi KAPALI konuma gitmeli: "));
            Serial.print(KILIT_KAPALI_ACI);
            Serial.println(F(" derece"));
            servoyuGotur(KILIT_KAPALI_ACI);
        }
    }
}
