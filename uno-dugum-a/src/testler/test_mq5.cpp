// ============================================================================
//  test_mq5.cpp  —  MQ-5 gaz sensörü: ısınma ve KALİBRASYON
// ============================================================================
//
//  BAĞLANTI:
//    VCC -> 5V      GND -> GND      AO (analog çıkış) -> A0
//    (DO ucu kullanılmıyor; o, modülün üstündeki potla ayarlanan basit
//     bir "eşik aşıldı" çıkışıdır.)
//
//  !! GÜVENLİK: MQ-5 bir hobi sensörüdür, GERÇEK GAZ ALARM CİHAZI DEĞİLDİR.
//  !! Evdeki gerçek güvenlik için sertifikalı dedektör kullanılmalıdır.
//
//  ISINMA
//    MQ-5'nin içinde küçük bir ısıtıcı var (dokununca ılık olması normal).
//    Açıldıktan sonra değer önce yüksek başlar, 1-3 dakikada oturur.
//    YENİ bir sensör ilk kullanımda birkaç saat (üretici 24-48 saat öneriyor)
//    çalıştırılınca daha kararlı olur.
//
//  KALİBRASYON (eşiği kendi sensörüne göre seçmek)
//    1) Bu testi yükle, sensörü TEMİZ havada (cam açık değil, normal oda)
//       en az 3 dakika çalıştır.
//    2) Ekrandaki "son 10 sn ortalama" değerini not et. Örn: 180.
//       Her sensör farklıdır: 80 de olabilir, 300 de.
//    3) Eşik = temiz hava değeri + 150..250 arası bir pay. Örn: 180 + 200 = 380.
//    4) Bu değeri include/config.h'deki GAZ_ESIK'e yaz (ya da çalışırken
//       laptoptan {"cmd":"config","gas":380} gönder).
//    5) Deneme: Bir çakmağın gazını YAKMADAN, 1-2 saniye sensörün yakınına
//       bırak. Değer hızla yükselmeli, sonra yavaşça inmeli.
//       ASLA ateşle deneme; işin bitince odayı havalandır.
// ============================================================================

#include <Arduino.h>
#include "config.h"

unsigned long sonYazma = 0;
long toplam = 0;             // ortalama için toplam (long: büyük sayılar sığsın)
int ornekSayisi = 0;
int enDusuk = 1023;
int enYuksek = 0;

void setup() {
    Serial.begin(SERI_HIZ);
    Serial.println(F("=== TEST: MQ-5 GAZ SENSORU (pin A0) ==="));
    Serial.println(F("Sensor isiniyor; ilk 1-3 dakikadaki degerlere guvenme."));
    Serial.println(F("Temiz havada 3 dk bekle, 'ortalama' degerini not et."));
    Serial.println(F("Esik = temiz hava degeri + 150..250. config.h -> GAZ_ESIK"));
    Serial.print(F("Su anki esik (GAZ_ESIK): "));
    Serial.println(GAZ_ESIK);
}

void loop() {
    // Saniyede ~10 örnek al ve biriktir.
    static unsigned long sonOrnek = 0;   // static: loop bitince de değerini korur
    unsigned long simdi = millis();

    if (simdi - sonOrnek >= 100) {
        sonOrnek = simdi;
        int deger = analogRead(PIN_MQ5);     // 0..1023
        toplam += deger;
        ornekSayisi++;
        if (deger < enDusuk) {
            enDusuk = deger;
        }
        if (deger > enYuksek) {
            enYuksek = deger;
        }
    }

    // 10 saniyede bir özet yaz.
    if (simdi - sonYazma >= 10000 && ornekSayisi > 0) {
        sonYazma = simdi;
        long ortalama = toplam / ornekSayisi;

        Serial.print(F("["));
        Serial.print(simdi / 1000);
        Serial.print(F(" sn] son 10 sn ortalama: "));
        Serial.print(ortalama);
        Serial.print(F("  (en dusuk "));
        Serial.print(enDusuk);
        Serial.print(F(", en yuksek "));
        Serial.print(enYuksek);
        Serial.print(F(")"));
        if (simdi < 180000UL) {
            Serial.print(F("  <- henuz isiniyor"));
        }
        if (ortalama >= GAZ_ESIK) {
            Serial.print(F("  !! ESIK USTU !!"));
        }
        Serial.println();

        // Bir sonraki 10 sn için sıfırla.
        toplam = 0;
        ornekSayisi = 0;
        enDusuk = 1023;
        enYuksek = 0;
    }
}
