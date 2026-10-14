// =============================================================================
//  main.cpp  -  Düğüm B (Arduino NANO) ANA PROGRAMI - buradan başla
// =============================================================================
//
//  BU DOSYA NEDİR?
//    NANO'nun asıl programının giriş kapısı. Kendisi neredeyse hiçbir iş
//    yapmaz; işleri ilgili dosyalara dağıtır (bir "orkestra şefi" gibi).
//
//  DÜĞÜM B'NİN SİSTEMDEKİ GÖREVİ
//    Laptop (projenin "beyni") USB kablosuyla bu karta JSON komutları yollar:
//      {"cmd":"light","level":50}  -> "ışığı %50 yap"
//    NANO komutu uygular (ışık, RGB LED, fan, perde motoru, röle) ve cevap
//    yollar. Ayrıca butonlara basılınca, dokunmatik sensöre dokununca ya da
//    potansiyometre çevrilince laptopa haber verir. Kararları NANO VERMEZ;
//    yalnızca söyleneni yapar ve gördüğünü bildirir. Bütün mesaj biçimleri
//    proje kökündeki PROTOKOL.md dosyasında tanımlıdır.
//
//  DOSYALAR VE OKUMA SIRASI
//    1. include/config.h      Tüm pinler ve ayarlar
//    2. src/main.cpp          (bu dosya) setup() ve loop()
//    3. src/aktuatorler.h/.cpp Işık, RGB LED, fan, röle (çıkışlar)
//    4. src/perde.h/.cpp      Perde step motoru (arka planda hareket)
//    5. src/girisler.h/.cpp   Butonlar, dokunmatik, potansiyometre (girişler)
//    6. src/mesajlar.h/.cpp   Laptopa giden JSON mesajları (hello/ack/state/event)
//    7. src/seri_protokol.h/.cpp Laptoptan gelen satırları okuma ve komutları işleme
//    Her ".h" dosyası "neler var" listesidir, ".cpp" dosyası "nasıl yapılır"
//    kısmıdır (ayrıntı aktuatorler.h'nin başında).
//
//  ARDUINO PROGRAMI NASIL ÇALIŞIR? (setup ve loop)
//    Her Arduino programında iki özel fonksiyon vardır:
//      setup() -> Kart açılınca (veya reset atılınca) BİR KEZ çalışır.
//                 Pinleri hazırlamak gibi başlangıç işleri burada yapılır.
//      loop()  -> setup() bittikten sonra SONSUZA KADAR tekrar tekrar çalışır.
//                 Bitince hemen baştan başlar (saniyede binlerce kez).
//    "Fonksiyon" = bir isim altında toplanmış kod parçası. Adıyla çağrılınca
//    içindeki kod çalışır. "void" = bu fonksiyon geriye bir değer döndürmez.
//
//  NEDEN loop() İÇİNDE "delay()" YOK? (engellemeyen kod)
//    delay(1000) kartı 1 saniye boyunca TAMAMEN durdurur; o sırada butonlar
//    okunamaz, gelen komutlar beklemede kalır, motor adım atamaz. Biz birçok
//    işi "aynı anda" yapmak istiyoruz. Bu yüzden her modülün "Guncelle"
//    fonksiyonu çok kısa sürer: "Şu an yapılacak bir şey var mı? Varsa yap,
//    yoksa hemen çık." Zamanı ölçmek için millis() (açılıştan beri geçen
//    milisaniye) ve micros() (mikrosaniye) kullanılır. Ayrıntılar
//    aktuatorler.cpp (fan) ve perde.cpp (motor) içinde.
// =============================================================================

// Arduino'nun temel fonksiyonları (pinMode, digitalWrite, Serial, millis...).
#include <Arduino.h>

// Projemizin dosyaları. Her biri o modülün "neler sunduğunu" anlatır.
#include "config.h"
#include "aktuatorler.h"
#include "perde.h"
#include "girisler.h"
#include "mesajlar.h"
#include "seri_protokol.h"


// -----------------------------------------------------------------------------
// setup(): kart açılınca bir kez çalışır.
// -----------------------------------------------------------------------------
void setup() {
  // Seri portu (USB üzerinden laptopla konuşma hattı) başlat.
  // Serial = Arduino'nun hazır seri port nesnesi. Hız config.h'den: 115200 baud.
  Serial.begin(SERI_HIZ);

  // Çıkışları güvenli başlangıç durumuna getir: ışık, RGB, fan kapalı,
  // röle bırakılmış. (Röleyi tık sesi olmadan başlatmanın püf noktası
  // aktuatorler.cpp içinde anlatılıyor.)
  aktuatorlerBaslat();

  // Perde motorunun pinlerini hazırla. Kart açıldığında perdenin nerede
  // olduğunu bilemeyiz; o anki konumu 0 (kapalı) kabul ederiz.
  perdeBaslat();

  // Butonlar, dokunmatik sensör ve potansiyometreyi hazırla.
  girislerBaslat();

  // Laptopa "ben açıldım" de: {"type":"hello","node":"B",...}
  // PROTOKOL.md: kart açıldıktan en geç 2 saniye içinde hello gönderilmeli.
  mesajHello();
}


// -----------------------------------------------------------------------------
// loop(): durmadan tekrar tekrar çalışır. Her tur çok kısa sürer.
// -----------------------------------------------------------------------------
void loop() {
  // 1) Laptoptan gelen karakterleri oku; bir satır tamamlandıysa komutu işle.
  seriProtokolGuncelle();

  // 2) Fanın "kick-start" süresi dolduysa fanı istenen hıza indir.
  aktuatorlerGuncelle();

  // 3) Perde hedefine varmadıysa ve sırası geldiyse motoru bir adım ilerlet.
  perdeGuncelle();

  // 4) Butonlara, dokunmatik sensöre ve potansiyometreye bak; değişiklik
  //    varsa laptopa olay (event) mesajı gönder.
  girislerGuncelle();
}
