// ============================================================================
//  config.h  —  Düğüm A (Arduino UNO) için TÜM pin ve ayarlar
// ============================================================================
//
//  BU DOSYA NEDİR?
//  ---------------
//  Programın "ayar defteri". Hangi sensör hangi pine takılı, alarm eşikleri
//  kaç, hangi parça takılı/takılı değil... hepsi burada yazar.
//  Kodun geri kalanı bu sayıları ASLA kendisi yazmaz; hep buradaki adları
//  kullanır. Böylece bir pini veya eşiği değiştirmek istediğinde yalnızca
//  BU dosyayı düzenlersin.
//
//  KİMLER KULLANIR?
//  ----------------
//  - Ana program (src/*.cpp dosyalarının hepsi)
//  - Test programları (src/testler/test_*.cpp)
//  Yani kabloları bir kez buradaki pin planına göre takarsın; hem testler hem
//  ana program aynı pinleri kullanır.
//
//  OKUMAYA NEREDEN BAŞLAMALI?
//  --------------------------
//  Projeyi incelemeye bu dosyadan başla, sonra src/main.cpp'ye geç.
//  Okuma sırası README.md'de de yazıyor.
//
//  ".h" (header = başlık) DOSYASI NEDİR?
//  ------------------------------------
//  C++'ta iki tür kaynak dosya vardır:
//    .h   dosyası: "Neler var?" listesi (tanımlar, sabitler, fonksiyon adları).
//    .cpp dosyası: "Nasıl çalışıyor?" kısmı (fonksiyonların asıl kodu).
//  Bir .cpp dosyası başka bir dosyadaki şeyleri kullanmak isterse en üstte
//  #include "dosya.h" yazar. #include, derleyiciye "o dosyanın içeriğini
//  buraya kopyala-yapıştır" der.
// ============================================================================

// #pragma once: "Bu dosya bir .cpp içine iki kez kopyalanırsa ikincisini yok
// say" demektir. Aynı şey iki kez tanımlanınca derleyici hata verir; bu satır
// buna engel olur. Her .h dosyasının en üstünde bulunur.
#pragma once

// Arduino.h: Arduino'nun temel tanımlarını getirir. Örneğin HIGH/LOW,
// A0..A5 analog pin adları, uint8_t gibi tipler bu dosyadan gelir.
// Köşeli parantez <...> "sistemdeki/kütüphanedeki dosya" demektir;
// tırnak "..." ise "bizim projemizdeki dosya" demektir.
#include <Arduino.h>


// ============================================================================
//  BÖLÜM 1: VERİ TİPLERİ VE SABİTLER HAKKINDA KISA NOT
// ============================================================================
//
//  Arduino UNO 8 bitlik küçük bir işlemcidir. Sayıları tutan "kutu"ların
//  boyutu önemlidir, çünkü toplam RAM yalnızca 2048 bayttır:
//
//    uint8_t       : 1 bayt, 0 .. 255 arası (pin numaraları için ideal)
//    int           : 2 bayt, -32768 .. 32767 (UNO'da! Bilgisayarda 4 bayttır)
//    unsigned int  : 2 bayt, 0 .. 65535
//    long          : 4 bayt, yaklaşık -2 milyar .. +2 milyar
//    unsigned long : 4 bayt, 0 .. ~4.29 milyar (millis() bu tipi döndürür)
//    bool          : true (doğru) veya false (yanlış)
//    float         : ondalıklı sayı (24.5 gibi), 4 bayt
//
//  Sabit tanımlamanın iki yolu:
//
//    const uint8_t PIN_DHT = 2;
//      "const" = değiştirilemez. Tipi belli olan bir sabit. Derleyici yanlış
//      tipte kullanırsan uyarır. RAM harcamaz; derleyici sayıyı doğrudan
//      kodun içine yerleştirir. PİNLER için bunu kullandık.
//
//    #define GAZ_ESIK 400
//      Önişlemci (preprocessor) komutu: derlemeden ÖNCE, metinde geçen her
//      "GAZ_ESIK" kelimesi "400" ile değiştirilir (bul-değiştir gibi). Tipi
//      yoktur. Avantajı: platformio.ini'den "-D GAZ_ESIK=350" ile kodu hiç
//      açmadan değiştirilebilir. AYARLAR ve ÖZELLİK BAYRAKLARI için bunu
//      kullandık.
//
//    #ifndef GAZ_ESIK          -> "GAZ_ESIK daha önce tanımlanmadıysa..."
//    #define GAZ_ESIK 400      -> "...400 olarak tanımla"
//    #endif                    -> "koşul bitti"
//      Bu kalıp sayesinde platformio.ini'de build_flags ile verilen değer
//      (örn. -D GAZ_ESIK=350) önce tanımlanmış olur ve buradaki varsayılan
//      devreye girmez. Yani "varsayılan değer, ama dışarıdan ezilebilir".
//
//  Sayıların sonundaki "UL" eki: "unsigned long" demektir. UNO'da int 2
//  bayt olduğu için 60000 gibi büyük sayıları açıkça "uzun" diye işaretlemek
//  hesap hatalarını önler. Zaman (milisaniye) değerlerinin hepsinde UL var.


// ============================================================================
//  BÖLÜM 2: PİN PLANI  (donanım ekibinin Arduino kodundaki bağlantılar — DEĞİŞTİRME)
// ============================================================================
//
//  Dijital pinler D0..D13 diye, analog pinler A0..A5 diye adlandırılır.
//  D0 ve D1 USB seri haberleşme (laptop ile konuşma) için ayrılmıştır;
//  onlara hiçbir şey takma! Boş pin: A3 (ileride eklenecek parça için).

// --- Dijital pinler ---
const uint8_t PIN_DHT       = 2;   // DHT11 DATA ucu (yalnızca SICAKLIK kullanılır, nem okunmaz)
const uint8_t PIN_TRIG      = 3;   // HC-SR04 mesafe sensörü: Trig (tetik, çıkış)
const uint8_t PIN_BUZZER    = 4;   // Buzzer (tone() ile çalınır)
const uint8_t PIN_ECHO      = 5;   // HC-SR04 mesafe sensörü: Echo (yankı, giriş)
const uint8_t PIN_SUSTUR    = 6;   // Alarm susturma butonu (diğer ucu GND'ye)
const uint8_t PIN_KAPI      = 7;   // Kapı/pencere düğmesi (diğer ucu GND'ye)
const uint8_t PIN_SERIT     = 8;   // WS2812B şerit LED veri ucu (DIN). 330-470 ohm direnç üzerinden
const uint8_t PIN_RFID_RST  = 9;   // RC522 RFID: RST
const uint8_t PIN_RFID_SS   = 10;  // RC522 RFID: SDA (=SS, "çip seçme")
// D11 (MOSI), D12 (MISO), D13 (SCK): RC522'nin SPI hattı. Bunları kodda
// yazmıyoruz çünkü SPI donanımı UNO'da SABİT olarak bu pinlerdedir;
// SPI kütüphanesi onları kendisi kullanır.

// --- Analog pinler ---
// analogRead() bu pinlerdeki gerilimi 0..1023 arası bir sayıya çevirir:
// 0 V -> 0, 5 V -> 1023.
const uint8_t PIN_MQ5       = A0;  // MQ-5 gaz sensörü analog çıkışı (AO)
const uint8_t PIN_PIR       = A1;  // HC-SR501 hareket sensörünün OUT ucu (analog pin dijital okunur)
const uint8_t PIN_LDR       = A2;  // LDR + 10K gerilim bölücünün orta noktası
// A3: BOŞ
// A4 (SDA) ve A5 (SCL): LCD'nin I2C hattı. I2C de donanımda sabittir;
// Wire kütüphanesi bu pinleri kendisi kullanır.


// ============================================================================
//  BÖLÜM 3: ÖZELLİK BAYRAKLARI  (1 = parça takılı, 0 = takılı değil)
// ============================================================================
//
//  ÖNEMLİ: Bir sensörü henüz takmadıysan bayrağını 0 yap!
//  Neden? Boşta kalan (hiçbir şeye bağlı olmayan) bir analog pin "havada"
//  kalır ve elektriksel gürültü yüzünden RASTGELE değerler okur. Örneğin
//  MQ-5 takılı değilken A0 bir an 500 okursa program bunu "gaz kaçağı"
//  sanar ve SAHTE ALARM verir. Bayrak 0 olunca o sensör hiç okunmaz,
//  laptopa giden "state" mesajında değeri null (yok) olarak gider.
//
//  Bayrağı değiştirmenin iki yolu:
//   1) Buradaki 1'i 0 yap.
//   2) platformio.ini'deki env'e  build_flags = -D OZELLIK_MQ5=0  ekle.

#ifndef OZELLIK_LCD
#define OZELLIK_LCD     1   // 16x2 I2C LCD ekran
#endif

#ifndef OZELLIK_RFID
#define OZELLIK_RFID    1   // RC522 RFID kart okuyucu
#endif

#ifndef OZELLIK_SERIT
#define OZELLIK_SERIT   1   // WS2812B şerit LED (oda ışığı ve ruh hâli rengi)
#endif

#ifndef OZELLIK_MQ5
#define OZELLIK_MQ5     1   // MQ-5 gaz sensörü (0 ise gaz ve yangın alarmı da kapanır)
#endif

#ifndef OZELLIK_LDR
#define OZELLIK_LDR     1   // LDR ışık sensörü
#endif

#ifndef OZELLIK_MESAFE
#define OZELLIK_MESAFE  1   // HC-SR04 mesafe sensörü (0 ise yakınlık alarmı kapanır)
#endif

// PIR için de bayrak koyduk: PIR takılı değilken A1 pini de "havada" kalır ve
// rastgele HIGH/LOW okuyup sahte "motion" (ve güvenlik modu açıksa sahte
// "intrusion") olayları üretebilir. 0 olunca "motion" alanı null gider.
#ifndef OZELLIK_PIR
#define OZELLIK_PIR     1   // HC-SR501 hareket sensörü
#endif
// Not: DHT, kapı düğmesi ve sustur butonunun bayrağı yok, çünkü takılı olmasalar da zarar
// vermezler: DHT takılı değilse okuma başarısız olur ve sıcaklık null
// gider; kapı pini INPUT_PULLUP olduğu için boşta hep HIGH okur ("düğme
// basılı değil" = varsayılan ayarda "kapı kapalı"), rastgele değişmez.


// ============================================================================
//  BÖLÜM 4: DONANIM SEÇENEKLERİ
// ============================================================================

// DHT sensör tipi. Gerçek devrede DHT11 var. Wokwi simülatöründe DHT11
// olmadığı için platformio.ini'deki uno_wokwi env'i bunu DHT22 yapar.
// (DHT11 ve DHT22 adları DHT kütüphanesinin içinde tanımlıdır.)
#ifndef DHT_TIP
#define DHT_TIP DHT11
#endif

// Kapı düğmesinin anlamı.
//   1 -> Düğmeye BASILIYKEN kapı AÇIK sayılır. (Prototipte elle basıp
//        "kapı açıldı" senaryosunu denemek için en kolayı bu.)
//   0 -> Düğme BASILI DEĞİLKEN kapı açık sayılır.
// Neden 0 seçeneği var? İleride düğme yerine "reed switch" (manyetik kapı
// sensörü) takarsan: mıknatıs yanındayken (kapı KAPALIYKEN) reed switch'in
// kontağı kapanır, yani "basılı düğme" gibi davranır. Kapı açılınca mıknatıs
// uzaklaşır, kontak açılır = "bırakılmış düğme". Mantık tersine döndüğü için
// o zaman bu ayarı 0 yaparsın.
#ifndef KAPI_BASILIYKEN_ACIK
#define KAPI_BASILIYKEN_ACIK 1
#endif

// Buzzer sesleri. Donanım ekibinin kodundaki gibi tone() ile çalınır
// (tone() hem pasif hem aktif buzzerda çalışır). Alarmda iki ses sırayla
// çalınır; siren/sürekli modda yüksek ses çalar.
#ifndef BUZZER_YUKSEK_HZ
#define BUZZER_YUKSEK_HZ 1800
#endif
#ifndef BUZZER_ALCAK_HZ
#define BUZZER_ALCAK_HZ  1200
#endif

// LDR bağlantı yönü. Standart bağlantı: 5V -> LDR -> A2 -> 10K -> GND.
// Bu durumda ışık arttıkça okunan değer artar (LDR_TERS 0).
// Eğer LDR'yi GND tarafına, 10K'yı 5V tarafına taktıysan ışık arttıkça
// değer AZALIR; o zaman 1 yap ki "light" yine 100 = çok aydınlık olsun.
#ifndef LDR_TERS
#define LDR_TERS 0
#endif

// LCD'nin I2C adresi. LCD'nin arkasındaki küçük kartın (PCF8574) adresi
// genelde 0x27 (bazılarında 0x3F). Emin değilsen test_i2c_tarayici
// programını yükle; adresi o söyler. "0x" ön eki onaltılık (hex) sayı demek.
#ifndef LCD_ADRES
#define LCD_ADRES 0x27
#endif

// Şerit LED: kaç LED var ve en fazla ne kadar parlak yanabilir (0..255).
// 30 LED tam beyazda ~1,8 A çeker. 128 ile en fazla ~0,9 A çeker. Şeridi
// 5V adaptörden besliyorsan 255 yapabilirsin.
#ifndef SERIT_LED_SAYISI
#define SERIT_LED_SAYISI 30
#endif
#ifndef SERIT_MAX_PARLAKLIK
#define SERIT_MAX_PARLAKLIK 128
#endif


// ============================================================================
//  BÖLÜM 5: ALARM EŞİKLERİ  (varsayılanlar)
// ============================================================================
//  Bu değerler açılıştaki başlangıç değerleridir. Laptop çalışırken
//  {"cmd":"config", ...} komutuyla geçici olarak değiştirebilir (kart
//  yeniden başlayınca yine buradaki değerlere döner).
//  Kendi sensörlerine göre nasıl ayarlayacağın README.md'de
//  "Kalibrasyon" başlığında anlatılıyor.

// Gaz eşiği (MQ-5 ham değeri, 0..1023). Bunun üstü = gaz kaçağı.
#ifndef GAZ_ESIK
#define GAZ_ESIK 400
#endif

// Yakınlık eşiği (cm). HC-SR04 önündeki cisim bu mesafenin altına girerse
// "near" alarmı başlar (donanım ekibinin kodunda 25 cm).
#ifndef MESAFE_ESIK_CM
#define MESAFE_ESIK_CM 25
#endif

// Yangın sıcaklığı (°C). Gaz eşiği aşılmışken sıcaklık da bunun üstündeyse
// "yangın" sayılır. DHT11 en fazla 50 °C ölçebildiği için 50'den büyük olamaz.
#ifndef YANGIN_SICAKLIK
#define YANGIN_SICAKLIK 45
#endif

// Histerezis: Alarmın bitmesi için değerin "eşik - 50" altına inmesi gerekir.
// Neden? Değer tam eşiğin etrafında titreşirse (399, 401, 398, 402...)
// alarm saniyede birkaç kez açılıp kapanırdı. Arada bir "boşluk" bırakınca
// bu titreşim alarmı açıp kapatamaz. Termostatlar da böyle çalışır.
#ifndef ALARM_HISTEREZIS
#define ALARM_HISTEREZIS 50
#endif


// ============================================================================
//  BÖLÜM 6: ZAMANLAMALAR  (hepsi milisaniye: 1000 ms = 1 saniye)
// ============================================================================

// Alarm bitiş süresi: tehlike koşulu bu kadar süre boyunca KESİNTİSİZ
// ortadan kalkmış olmalı ki alarm bitsin (anlık düşüşler alarmı bitirmesin).
#ifndef ALARM_BITIS_MS
#define ALARM_BITIS_MS 5000UL
#endif

// "silence" komutu buzzer'ı bu kadar süre susturur (300000 ms = 5 dakika).
#ifndef SUSTURMA_MS
#define SUSTURMA_MS 300000UL
#endif

// Isınma süresi (60 sn). PIR ve MQ-5 açıldıktan sonra bir süre ısınır,
// bu sırada yanlış değer verir. Bu sürede hareket olayı ve gaz/yangın
// alarmı ÜRETİLMEZ.
#ifndef ISINMA_MS
#define ISINMA_MS 60000UL
#endif

// Laptopa "state" (durum) mesajı gönderme aralığı.
#ifndef DURUM_ARALIK_MS
#define DURUM_ARALIK_MS 2000UL
#endif

// --- Aşağıdakiler genelde değiştirilmez (PROTOKOL.md'de yazan değerler) ---
#define DHT_ARALIK_MS          2000UL   // DHT'yi kaç ms'de bir oku (DHT11 daha sık okunamaz)
#define DHT_HATA_LIMITI        3        // art arda kaç hatalı okumadan sonra değer null olsun
#define KAPI_DEBOUNCE_MS       50UL     // kapı düğmesi zıplama (debounce) süresi
#define ANALOG_ARALIK_MS       100UL    // gaz, ışık sensörlerini okuma aralığı
#define BUZZER_HIZLI_MS        180UL    // alarm ritmi: her 180 ms'de yüksek/alçak ses değişir
#define MESAFE_ARALIK_MS       100UL    // HC-SR04 ölçüm aralığı
#define MESAFE_ZAMAN_ASIMI_US  30000UL  // yankı en fazla bu kadar µs beklenir (~5 m)
#define MESAFE_PAYI_CM         5        // alarmın bitmesi için cisim eşik+5 cm ötede olmalı
#define SUSTUR_DEBOUNCE_MS     50UL     // sustur butonu zıplama süresi
#define RFID_ARALIK_MS         150UL    // RFID okuyucuyu kaç ms'de bir yokla
#define RFID_TEKRAR_MS         2000UL   // aynı kart bu süre içinde tekrar gönderilmez
#define LCD_YENILEME_MS        1000UL   // LCD durum ekranını kaç ms'de bir yenile
#define LCD_MESAJ_VARSAYILAN_SN 10      // "lcd" komutunda "sec" yoksa mesaj kaç saniye kalsın


// ============================================================================
//  BÖLÜM 7: PROTOKOL BİLGİLERİ
// ============================================================================
#define SERI_HIZ        115200   // baud (saniyedeki bit sayısı). Laptop da aynısını kullanır.
#define SATIR_MAX       160      // laptoptan gelen bir satır en fazla 160 bayt olabilir
#define FW_SURUM        "1.0.0"  // bu firmware'in sürümü ("hello" mesajında gider)
#define PROTOKOL_SURUM  1        // PROTOKOL.md sürümü
