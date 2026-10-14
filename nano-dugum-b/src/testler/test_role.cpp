// =============================================================================
//  test_role.cpp  -  Röle modülü testi: 2 saniyede bir çek/bırak
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Röleyi 2 saniyede bir çektirip bırakır. Röle, küçük bir sinyalle büyük
//    bir devreyi açıp kapatan elektrikli bir anahtardır; çekince içinden
//    "tık" sesi gelir.
//
//  GÜVENLİK: Bu prototipte röleye 220V (şebeke elektriği) BAĞLAMA.
//    Rölenin kontaklarına en fazla küçük bir 5V/12V devre (ör. bir LED) bağla.
//
//  KABLOLAMA
//    Röle modülü VCC -> 5V,  GND -> GND,  IN -> D2
//
//  "LOW LEVEL TETİK" NEDİR?
//    Modülümüz IN pini LOW (0V) olunca çeker, HIGH (5V) olunca bırakır.
//    Yani mantık ters. Bazı modüllerin üzerinde H/L yazan bir atlama teli
//    (jumper) vardır; L konumunda olmalı.
//
//  NASIL ÇALIŞTIRILIR?
//    env:test_role seç -> Upload -> Serial Monitor.
//
//  Ana programdan bağımsızdır. Pin numarası config.h'den (PIN_ROLE) gelir.
// =============================================================================

#include <Arduino.h>
#include "config.h"

void setup() {
  // SIRA ÖNEMLİ: önce HIGH yaz, sonra çıkış yap. Böylece pin hiçbir an LOW
  // olmaz ve röle açılışta istemeden "tık" diye çekmez.
  // (Ayrıntılı açıklama: src/aktuatorler.cpp, aktuatorlerBaslat())
  digitalWrite(PIN_ROLE, HIGH);
  pinMode(PIN_ROLE, OUTPUT);

  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_role: Role testi ==="));
  Serial.println(F("Role 2 saniyede bir CEKIP BIRAKACAK. Her degisimde 'tik' sesi duymalisin."));
  Serial.println(F("Hic ses yoksa: VCC/GND/IN kablolarini ve modul uzerindeki jumper'i kontrol et."));
  Serial.println(F("Durumlar ters ise (BIRAKTI yazarken LED yaniyorsa): modul high-level tetikli"));
  Serial.println(F("olabilir; jumper'i L konumuna al."));
  Serial.println();
}

void loop() {
  // Çek: low level tetik -> LOW
  digitalWrite(PIN_ROLE, LOW);
  Serial.println(F("Role CEKTI (pin LOW): 'tik' sesi + modul uzerindeki LED YANMALI."));
  delay(2000);

  // Bırak: HIGH
  digitalWrite(PIN_ROLE, HIGH);
  Serial.println(F("Role BIRAKTI (pin HIGH): 'tik' sesi + modul uzerindeki LED SONMELI."));
  delay(2000);
}
