// =============================================================================
//  config.h  -  Düğüm B (Arduino NANO) için TÜM pinler ve ayarlar
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Projenin "ayar paneli". Hangi parça hangi pine bağlı, fan en az hangi
//    güçte döner, perde bir uçtan öbür uca kaç adım gider... gibi sayıların
//    hepsi burada. Bir pini ya da ayarı değiştirmek istersen YALNIZCA bu
//    dosyayı değiştirirsin; diğer dosyalar sayıları buradan okur.
//
//  KİMLER KULLANIYOR?
//    - Ana program: src/main.cpp, src/aktuatorler.cpp, src/perde.cpp,
//      src/girisler.cpp, src/mesajlar.cpp, src/seri_protokol.cpp
//    - Test programları: src/testler/test_*.cpp
//    Hepsi dosyanın başında  #include "config.h"  yazarak bu dosyayı alır.
//
//  OKUMAYA NEREDEN BAŞLAMALI?
//    Projeyi ilk kez okuyorsan önce bu dosyayı, sonra src/main.cpp'yi oku.
//    Tam okuma sırası README.md dosyasında yazıyor.
//
//  "#include" NEDİR?
//    #include "dosya.h" satırı, o dosyanın içeriğini tam o noktaya
//    "kopyala-yapıştır" yapar. Böylece bir dosyada yazılanı başka dosyalarda
//    kullanabiliriz. <Arduino.h> gibi köşeli parantez = sistem/kütüphane
//    dosyası, "config.h" gibi tırnak = bizim projemizin dosyası.
//
//  "#define" NEDİR?
//    #define AD DEGER satırı, derleyiciden ÖNCE çalışan "ön işlemci"ye
//    (preprocessor) şunu söyler: "Kodda AD gördüğün her yere DEGER yaz."
//    Bu bir "bul-değiştir" işlemidir; RAM'de yer kaplamaz.
//      Örnek:  #define FAN_MIN_PWM 80
//    Bundan sonra kodda FAN_MIN_PWM yazan her yer, derlemeden önce 80 olur.
//    (C++'ta benzer iş "const int FAN_MIN_PWM = 80;" ile de yapılır. Biz burada
//    #define kullanıyoruz çünkü aşağıdaki #ifndef yöntemi yalnızca #define ile
//    çalışır.)
//
//  "#ifndef ... #endif" NEDEN VAR?
//    #ifndef X  =  "X daha önce tanımlanMAMIŞSA aşağıdakini yap".
//    Böylece bir değeri bu dosyayı açmadan, platformio.ini içinden ezebilirsin:
//        build_flags = -D FAN_MIN_PWM=100
//    PlatformIO bu bayrağı derleyiciye verir, FAN_MIN_PWM önceden tanımlanmış
//    olur ve buradaki 80 hiç kullanılmaz. Değiştirmek için iki yol da olur:
//    ya buradaki sayıyı değiştir ya da platformio.ini'ye build_flags ekle.
// =============================================================================

// "#pragma once": Bu dosya bir derlemede birden çok kez #include edilse bile
// içeriği yalnızca BİR kez alınsın. (Yoksa aynı şey iki kez tanımlanır, hata olur.)
#pragma once

// Arduino.h: Arduino'nun temel tanımları (A0, A1, HIGH, LOW, pinMode...).
// Aşağıda A0 gibi adlar kullandığımız için ekliyoruz.
#include <Arduino.h>


// =============================================================================
//  1) PROGRAM BİLGİLERİ
// =============================================================================

// Firmware (karttaki programın) sürümü. "hello" mesajında laptopa bildirilir.
// Tırnak içinde, çünkü bu bir metin (string).
#ifndef FW_SURUM
#define FW_SURUM "1.0.0"
#endif

// Protokol sürümü (PROTOKOL.md "sürüm 1"). "hello" mesajında gönderilir.
#ifndef PROTO_SURUM
#define PROTO_SURUM 1
#endif

// Seri port hızı (baud). Baud = saniyede gönderilen bit sayısı.
// 115200 baud ile saniyede yaklaşık 11.500 karakter gider.
// Laptop tarafı ve Serial Monitor da AYNI hızı kullanmalı.
#ifndef SERI_HIZ
#define SERI_HIZ 115200
#endif

// Laptoptan gelen bir satırın en fazla uzunluğu (bayt). PROTOKOL.md: 160.
// "\n" ve "\r" bu sayıya dahil değil.
#ifndef SATIR_MAKS_UZUNLUK
#define SATIR_MAKS_UZUNLUK 160
#endif


// =============================================================================
//  2) PİNLER (takım raporundaki pin planı)
// =============================================================================
//
//  Kodda dijital pinler yalnızca numarasıyla yazılır: D2 için 2, D11 için 11.
//  Analog pinler için Arduino.h içindeki A0, A1, ... A7 adları kullanılır.
//
//  NANO'da PWM (aşağıda açıklanıyor) verebilen pinler: D3, D5, D6, D9, D10, D11.
//  Bu yüzden parlaklık/hız ayarlanacak parçalar bu pinlere bağlandı.
//
//  D0 ve D1 USB seri haberleşme için ayrılmıştır, onlara bir şey bağlama.
//  NANO'da boş kalan pinler: D9, D13 (karttaki LED), A2, A3, A4, A6.

// Röle modülü giriş pini. Modül "low level" tetiklidir:
// pin LOW olunca röle çeker (kontak kapanır), HIGH olunca bırakır.
#ifndef PIN_ROLE
#define PIN_ROLE 2
#endif

// RGB LED'in üç ayağı (her birine 220 ohm direnç). Üçü de PWM pini.
#ifndef PIN_RGB_KIRMIZI
#define PIN_RGB_KIRMIZI 3
#endif
#ifndef PIN_RGB_YESIL
#define PIN_RGB_YESIL 5
#endif
#ifndef PIN_RGB_MAVI
#define PIN_RGB_MAVI 6
#endif

// 28BYJ-48 step motorun sürücü kartı ULN2003'ün IN1..IN4 girişleri.
// (Step motor = "adım adım" dönen motor; her adımda küçük bir açı döner.)
#ifndef PIN_STEP_IN1
#define PIN_STEP_IN1 4
#endif
#ifndef PIN_STEP_IN2
#define PIN_STEP_IN2 7
#endif
#ifndef PIN_STEP_IN3
#define PIN_STEP_IN3 8
#endif
#ifndef PIN_STEP_IN4
#define PIN_STEP_IN4 12
#endif

// Fan (DC motor). Pin, 1K direnç üzerinden BC547 transistörün tabanına
// (base) gider; transistör motoru açıp kapatan bir "elektronik anahtar"dır.
// PWM pini, çünkü hız ayarlayacağız.
#ifndef PIN_FAN
#define PIN_FAN 10
#endif

// Beyaz LED (oda ışığını temsil eder), 330 ohm dirençle. PWM pini.
#ifndef PIN_ISIK
#define PIN_ISIK 11
#endif

// TTP223 kapasitif dokunmatik sensörün çıkışı. Dokununca HIGH verir.
#ifndef PIN_DOKUNMATIK
#define PIN_DOKUNMATIK A0
#endif

// Buton 1 "mod" ve Buton 2 "alarmı sustur". Butonun bir ayağı pine, öbür
// ayağı GND'ye bağlanır. Basılınca pin LOW olur (açıklama girisler.cpp'de).
#ifndef PIN_BUTON_MOD
#define PIN_BUTON_MOD A1
#endif
#ifndef PIN_BUTON_SUSTUR
#define PIN_BUTON_SUSTUR A5
#endif

// 10K potansiyometre (döner ayar düğmesi) orta ayağı. A7 YALNIZCA analog
// okuyabilir (NANO'da A6 ve A7 dijital pin olarak kullanılamaz).
#ifndef PIN_POT
#define PIN_POT A7
#endif


// =============================================================================
//  3) AYARLAR
// =============================================================================

// ----- PWM nedir? -------------------------------------------------------------
//  Arduino gerçek bir "yarım voltaj" üretemez; pin ya 0V ya 5V'tur. PWM
//  (Pulse Width Modulation = darbe genişlik modülasyonu) pini saniyede
//  yüzlerce kez çok hızlı açıp kapatır. analogWrite(pin, 0..255) ile pinin ne
//  kadar süre AÇIK kalacağını seçeriz: 0 = hep kapalı, 255 = hep açık,
//  128 = yarı yarıya. LED ve motor bu hızlı titreşimi "ortalama" olarak
//  algılar: LED yarı parlak yanar, motor daha yavaş döner.
// -----------------------------------------------------------------------------

// Fanın dönmeye başladığı en düşük PWM değeri (0..255). Bunun altında motor
// yalnızca vızıldar ama dönmez. Gerçek değeri test_fan programıyla bulup
// buraya yaz. "fan" komutunda 1..100 arası hızlar FAN_MIN_PWM..255 arasına
// dağıtılır.
#ifndef FAN_MIN_PWM
#define FAN_MIN_PWM 80
#endif

// "Kick-start" (ilk tekme) süresi, milisaniye. Duran bir motoru düşük güçle
// çalıştırmak zordur; bu yüzden fan dururken çalıştırılınca önce bu süre
// boyunca tam güç (255) verilir, sonra istenen hıza inilir.
#ifndef FAN_KICK_MS
#define FAN_KICK_MS 150
#endif

// Perde tamamen kapalıdan (0) tamamen açığa (100) kaç YARIM ADIM gider.
// 28BYJ-48 motoru yarım adım sürüşte bir tam tur için yaklaşık 4096 adım atar.
// Varsayılan 4096 = perde bir tur dönünce tamamen açılır. Senin perde
// düzeneğin daha fazla tur istiyorsa bu sayıyı büyüt (ör. 3 tur = 12288).
#ifndef PERDE_TAM_ADIM
#define PERDE_TAM_ADIM 4096
#endif

// İki adım arasındaki bekleme, mikrosaniye (1 saniye = 1.000.000 us).
// Küçük sayı = hızlı motor. Ama yaklaşık 1000'in altına inersen 28BYJ-48
// adım kaçırabilir veya dönmeden sadece titreyebilir. 1200 us ile bir tur yaklaşık 5 saniye sürer.
#ifndef ADIM_ARALIGI_US
#define ADIM_ARALIGI_US 1200
#endif

// Perde ters yönde mi hareket ediyor? ("aç" deyince kapanıyorsa) 1 yap.
// Motorun kablosunu sökmeden yönü yazılımla çevirir.
#ifndef PERDE_TERS_YON
#define PERDE_TERS_YON 0
#endif

// RGB LED tipi. RGB LED'lerin iki türü vardır:
//   Ortak KATOT (0): uzun ayak GND'ye gider. Pin HIGH = renk yanar.
//   Ortak ANOT  (1): uzun ayak 5V'a gider.  Pin LOW  = renk yanar (ters!).
// Elindeki LED'in türünü bilmiyorsan 0 bırak, test_rgb'yi çalıştır: renkler
// ters çıkıyorsa (kırmızı yerine camgöbeği vb., ya da "kapalı"da LED yanıyorsa)
// burayı 1 yap.
#ifndef RGB_ORTAK_ANOT
#define RGB_ORTAK_ANOT 0
#endif

// Buton titreşimini (debounce) süzme süresi, milisaniye. Açıklama girisler.cpp'de.
#ifndef DEBOUNCE_MS
#define DEBOUNCE_MS 30
#endif

// Potansiyometre olayı için en az değişim (0..100 ölçeğinde). PROTOKOL.md: 3.
// Küçük titremeler yüzünden sürekli mesaj gitmesin diye.
#ifndef POT_ESIK
#define POT_ESIK 3
#endif

// İki potansiyometre olayı arasında en az bu kadar milisaniye geçmeli. PROTOKOL.md: 150.
#ifndef POT_ARALIK_MS
#define POT_ARALIK_MS 150
#endif

// Potansiyometre kaç milisaniyede bir okunsun. analogRead() yaklaşık 0,1 ms
// sürdüğü için her döngüde değil, ara ara okuyoruz (perde motoru aksamasın).
#ifndef POT_OKUMA_MS
#define POT_OKUMA_MS 20
#endif
