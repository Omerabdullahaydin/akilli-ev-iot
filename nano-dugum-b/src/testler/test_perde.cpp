// =============================================================================
//  test_perde.cpp  -  28BYJ-48 step motor testi: bir tur ileri, bir tur geri
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Perde motorunu dener: bir tam tur "ileri" (perde AÇILMA yönü), 2 saniye
//    bekleme, bir tam tur "geri" (KAPANMA yönü), 2 saniye bekleme... sonsuza
//    kadar. Motorun nasıl adım attığını (yarım adım deseni) en sade hâliyle
//    gösterir. Ana programdaki perde.cpp aynı deseni, BEKLEMEDEN (engellemeyen
//    biçimde) uygular.
//
//  KABLOLAMA
//    Motorun beyaz fişi -> ULN2003 kartındaki beyaz yuvaya (tek yönde girer)
//    ULN2003 IN1 -> D4, IN2 -> D7, IN3 -> D8, IN4 -> D12
//    ULN2003 "+" -> HARİCİ 5V,  "-" -> GND
//    Harici güç kaynağının GND'si ile NANO'nun GND'si BİRLEŞTİRİLMELİ.
//    (Motoru NANO'nun 5V pininden besleme: çok akım çeker, kart resetlenebilir.)
//
//  NE GÖRMELİSİN?
//    ULN2003 kartındaki 4 küçük LED (A, B, C, D) hızla sırayla yanar ve motor
//    mili yaklaşık 5 saniyede bir tam tur döner.
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_perde seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pinler, ADIM_ARALIGI_US ve PERDE_TERS_YON
//  config.h'den gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

// 28BYJ-48'in yarım adım sürüşte bir tam turu yaklaşık 4096 adımdır.
// "long" kullanıyoruz çünkü sayaç değişkenlerini büyük sayılarla da güvenle
// kullanabilmek istiyoruz (NANO'da int en fazla 32767).
const long BIR_TUR_ADIM = 4096;

// Yarım adım deseni (perde.cpp'deki ile aynı). Satır = adım, sütun = IN1..IN4.
const uint8_t DESEN[8][4] = {
  { 1, 0, 0, 0 },
  { 1, 1, 0, 0 },
  { 0, 1, 0, 0 },
  { 0, 1, 1, 0 },
  { 0, 0, 1, 0 },
  { 0, 0, 1, 1 },
  { 0, 0, 0, 1 },
  { 1, 0, 0, 1 }
};

// Desende şu an hangi satırdayız (0..7).
uint8_t desenSirasi = 0;

// Desenin bir satırını dört pine yaz.
void bobinleriYaz(uint8_t sira) {
  digitalWrite(PIN_STEP_IN1, DESEN[sira][0]);
  digitalWrite(PIN_STEP_IN2, DESEN[sira][1]);
  digitalWrite(PIN_STEP_IN3, DESEN[sira][2]);
  digitalWrite(PIN_STEP_IN4, DESEN[sira][3]);
}

// Bütün bobinlerin elektriğini kes (motor ısınmasın).
void bobinleriKapat() {
  digitalWrite(PIN_STEP_IN1, LOW);
  digitalWrite(PIN_STEP_IN2, LOW);
  digitalWrite(PIN_STEP_IN3, LOW);
  digitalWrite(PIN_STEP_IN4, LOW);
}

// Verilen sayıda adım at. ileri = true -> perde açılma yönü.
void adimAt(long adimSayisi, bool ileri) {
  // config.h'de PERDE_TERS_YON 1 ise yönü çevir ("!" = değil).
  bool desendeIleri = ileri;
  if (PERDE_TERS_YON == 1) {
    desendeIleri = !ileri;
  }

  for (long i = 0; i < adimSayisi; i = i + 1) {
    if (desendeIleri) {
      desenSirasi = desenSirasi + 1;
      if (desenSirasi > 7) {
        desenSirasi = 0;
      }
    } else {
      if (desenSirasi == 0) {
        desenSirasi = 7;
      } else {
        desenSirasi = desenSirasi - 1;
      }
    }
    bobinleriYaz(desenSirasi);

    // Bir sonraki adımdan önce kısa bekle. delayMicroseconds = mikrosaniye
    // cinsinden bekleme (1 ms = 1000 us). Testte beklemek sorun değil.
    delayMicroseconds(ADIM_ARALIGI_US);
  }
  bobinleriKapat();
}

void setup() {
  pinMode(PIN_STEP_IN1, OUTPUT);
  pinMode(PIN_STEP_IN2, OUTPUT);
  pinMode(PIN_STEP_IN3, OUTPUT);
  pinMode(PIN_STEP_IN4, OUTPUT);
  bobinleriKapat();

  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_perde: Step motor testi ==="));
  Serial.println(F("Motor bir tur ILERI, sonra bir tur GERI donecek (her tur ~5 sn)."));
  Serial.println(F("Motor donmuyor, sadece titriyorsa:"));
  Serial.println(F("  - IN1..IN4 kablolarinin sirasini kontrol et (D4, D7, D8, D12)"));
  Serial.println(F("  - Harici 5V ve ortak GND'yi kontrol et"));
  Serial.println(F("  - config.h'de ADIM_ARALIGI_US'i buyut (ornegin 2000)"));
  Serial.println();
}

void loop() {
  Serial.println(F("Simdi ILERI (perde ACILMA yonu) bir tam tur donmeli..."));
  adimAt(BIR_TUR_ADIM, true);
  Serial.println(F("  -> Durdu. Bobinler kapatildi. 2 sn bekleniyor."));
  delay(2000);

  Serial.println(F("Simdi GERI (perde KAPANMA yonu) bir tam tur donmeli..."));
  adimAt(BIR_TUR_ADIM, false);
  Serial.println(F("  -> Durdu. Mil baslangic noktasina donmus olmali. 2 sn bekleniyor."));
  Serial.println(F("  (Perde ters yone gidiyorsa config.h'de PERDE_TERS_YON'u 1 yap.)"));
  Serial.println();
  delay(2000);
}
