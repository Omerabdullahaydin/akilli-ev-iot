// ============================================================================
//  main.cpp  —  Düğüm A (Arduino UNO) ana programı: BURADAN BAŞLA
// ============================================================================
//
//  BU KART NE YAPAR?
//  -----------------
//  "Yapay Zekâ Destekli Akıllı Ev Arkadaşı" projesinde iki Arduino var:
//    Düğüm A (bu kart, UNO) : SENSÖRLER + yerel acil durum alarmı
//    (Tek kart: ışık/RGB de bu karttaki şerit LED ile yapılır)
//  İkisi de USB kablosuyla laptopa bağlıdır. Laptop "beyin"dir (Python,
//  yapay zekâ, ses, mobil uygulama orada). Arduino'lar laptopla her satırı
//  bir JSON mesajı olan basit bir dille konuşur. Bu dilin kuralları proje
//  kökündeki PROTOKOL.md dosyasında yazar.
//
//  BU KARTIN GÖREVLERİ
//  -------------------
//   1) Sensörleri okumak: sıcaklık, mesafe, hareket, kapı, gaz,
//      ışık, RFID kart.
//   2) Olayları laptopa bildirmek: "kapı açıldı", "hareket var".
//   3) Her 2 saniyede bir tüm durumu ("state") göndermek.
//   4) Laptoptan gelen komutları uygulamak: güvenlik modu, siren, ışık/renk,
//      LCD mesajı, eşik ayarı...
//   5) Yangın / gaz kaçağında laptop OLMASA BİLE buzzer'ı öttürmek.
//
//  DOSYALAR VE OKUMA SIRASI
//  ------------------------
//   1. include/config.h      : pinler, eşikler, ayarlar
//   2. src/main.cpp          : (bu dosya) setup() ve loop()
//   3. src/json_yazici.h/.cpp: JSON mesajı yazan küçük yardımcılar
//   4. src/seri_protokol.h/.cpp: komut okuma, ack, state, hello
//   5. src/sensorler.h/.cpp  : sensör okuma ve olaylar
//   6. src/alarm.h/.cpp      : acil durum kuralları, buzzer
//   7. src/ekran.h/.cpp      : LCD
//   8. src/rfid.h/.cpp       : RFID kart okuyucu
//   9. src/serit.h/.cpp      : şerit LED (ışık ve ruh hâli rengi)
//   src/testler/             : her parçayı tek tek deneyen küçük programlar
//                              (ana programa dahil DEĞİL, ayrı ayrı yüklenir)
//
//  ARDUINO PROGRAMININ İSKELETİ: setup() ve loop()
//  -----------------------------------------------
//  Her Arduino programında bu iki fonksiyon bulunur:
//    setup(): Kart açıldığında (veya reset'e basıldığında) BİR KEZ çalışır.
//             Hazırlık işleri burada yapılır.
//    loop() : setup() bittikten sonra SONSUZA KADAR tekrar tekrar çalışır.
//             Bir tur bitince hemen yenisi başlar (saniyede binlerce kez).
//  Bizim loop() her turda sırayla "bir bakış" atar: komut geldi mi, sensör
//  okuma zamanı geldi mi, alarm durumu değişti mi... Hiçbiri uzun süre
//  beklemez (delay kullanmıyoruz; nedeni sensorler.cpp'nin başında).
// ============================================================================

// Arduino.h: Arduino'nun temel fonksiyonları (pinMode, millis, Serial...).
// Arduino IDE bunu gizlice ekler; PlatformIO'da kendimiz yazarız.
#include <Arduino.h>

// Kendi dosyalarımız. Her biri "o modülde hangi fonksiyonlar var" listesini getirir.
#include "config.h"
#include "seri_protokol.h"
#include "sensorler.h"
#include "alarm.h"
#include "ekran.h"
#include "rfid.h"
#include "serit.h"


void setup() {
    // 1) Seri portu (laptop bağlantısını) başlat. Hız PROTOKOL.md'deki gibi 115200.
    Serial.begin(SERI_HIZ);

    // 2) Buzzer'ı HEMEN sustur. Pin ayarlanmadan önce buzzer'ın ötüp
    //    ötmeyeceği belli olmaz; bu yüzden ilk iş bu.
    alarmBaslat();

    // 3) Sensör pinlerini ayarla (hızlı, birkaç ms).
    sensorleriBaslat();

    // 4) Laptopa "ben geldim" de. PROTOKOL: port açılınca kart yeniden
    //    başlar ve EN GEÇ 2 saniye içinde "hello" göndermelidir. Kartın
    //    açılış programı (bootloader, yeni program yüklenmesini bekleyen
    //    küçük program) zaten ~0,5-1 sn yiyor ve LCD'nin başlatılması
    //    ~1,1 sn sürüyor; bu yüzden hello'yu yavaş işlerden ÖNCE
    //    gönderiyoruz. Bu arada gelen komutlar tamponda bekler.
    helloGonder();

    // 5) Yavaş başlatmalar: LCD (~1,1 sn), RFID ve şerit LED.
    ekranBaslat();
    rfidBaslat();
    seritBaslat();
}


void loop() {
    // Sıra önemli değil ama mantıklı bir sıra seçtik:
    komutlariOku();          // laptoptan komut geldiyse işle, ack gönder
    sensorleriGuncelle();    // zamanı gelen sensörleri oku, olayları gönder
    alarmGuncelle();         // acil durum kurallarını uygula, buzzer'ı yönet
    rfidGuncelle();          // RFID kart yokla
    ekranGuncelle();         // LCD'yi güncelle (saniyede bir, değiştiyse)
    periyodikDurumGonder();  // 2 saniye dolduysa "state" gönder
}
