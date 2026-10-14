// =============================================================================
//  aktuatorler.cpp  -  Işık, RGB LED, fan ve röle: "NASIL YAPILIR" kısmı
// =============================================================================
//
//  BU DOSYA NEDİR?
//    aktuatorler.h'de listelenen fonksiyonların gerçek kodu. Pinlere elektrik
//    sinyali yazan kısım burası. Laptopla konuşmaz; yalnızca kendisine
//    söyleneni yapar ve "şu an ne durumdayım" sorusuna cevap verir.
//
//  BAĞLANTILAR
//    config.h          -> pin numaraları ve FAN_MIN_PWM, FAN_KICK_MS, RGB_ORTAK_ANOT
//    seri_protokol.cpp -> komut gelince buradaki ...Ayarla() fonksiyonlarını çağırır
//    mesajlar.cpp      -> "state" mesajı için isikSeviyesi() gibi fonksiyonları çağırır
//
//  OKUMA ÖNERİSİ: Önce aşağıdaki değişkenlere, sonra aktuatorlerBaslat()'a bak.
//
//  BU DOSYADA İLK KEZ GEÇEN KAVRAMLAR
//    pinMode(pin, OUTPUT)    -> Pini ÇIKIŞ yapar: Arduino bu pine 0V/5V yazar.
//    digitalWrite(pin, HIGH) -> Çıkış pinini 5V yapar (LOW = 0V).
//    analogWrite(pin, 0..255)-> PWM ile "ara değer" üretir (config.h'de anlatıldı).
//    millis()                -> Kart açıldığından beri geçen milisaniye.
//                               "unsigned long" türünde döner.
//    static (dosya düzeyinde)-> Bu değişken/fonksiyon YALNIZCA bu dosyadan
//                               görülebilir. Başka dosyalar yanlışlıkla
//                               değiştiremez; dışarıdan okumak isteyen
//                               isikSeviyesi() gibi fonksiyonları kullanır.
//                               (Bunun tersi "extern"dür: bir değişkeni başka
//                               dosyalarla paylaşmak için kullanılır. Biz
//                               paylaşmak yerine fonksiyon kullanmayı seçtik,
//                               böylece kim neyi değiştiriyor takip etmek kolay.)
//    unsigned long           -> 32 bitlik, eksi olamayan tam sayı (0..4.294.967.295).
//                               millis() değerini tutmak için gereken tür.
//    const                   -> "Değeri sonradan değiştirilemez" demek.
// =============================================================================

#include <Arduino.h>
#include "config.h"
#include "aktuatorler.h"


// =============================================================================
//  DURUM DEĞİŞKENLERİ
//  Her parçanın "şu an ne durumda olduğunu" burada saklarız. Laptop "status"
//  sorduğunda bu değerleri göndeririz. Hepsi "static": yalnızca bu dosyaya ait.
// =============================================================================

// ---- Işık (beyaz LED) ----
static uint8_t isikSeviye = 0;           // şu anki parlaklık, 0..100
// "on":true komutu gelince hangi parlaklıkla açılacağını hatırlamak için.
// PROTOKOL.md: ilk açılışta 100.
static uint8_t isikSonSifirOlmayan = 100;

// ---- RGB LED ----
static uint8_t rgbKirmiziDeger = 0;      // 0..255
static uint8_t rgbYesilDeger = 0;        // 0..255
static uint8_t rgbMaviDeger = 0;         // 0..255

// ---- Fan ----
static uint8_t fanHizYuzde = 0;          // laptopun istediği hız, 0..100
static uint8_t fanHedefPwm = 0;          // bu hıza karşılık gelen PWM, 0..255
static bool fanKickDevamEdiyor = false;  // şu an "tam güç ilk tekme" veriliyor mu?
static unsigned long fanKickBaslangic = 0; // ilk tekmenin başladığı an (millis)

// ---- Röle ----
static bool roleDurumu = false;          // true = çekili


// =============================================================================
//  BAŞLATMA
// =============================================================================
void aktuatorlerBaslat() {
  // ---- Röle: tık sesi olmadan başlatma ----
  // Röle modülümüz "low level" tetiklidir: pin LOW olunca röle ÇEKER.
  // pinMode(OUTPUT) yapılan pinin başlangıç değeri, daha önce o pine yazılmış
  // değerdir; hiç yazılmadıysa LOW'dur. Yani önce pinMode yapsaydık pin bir an
  // LOW olur, röle istemeden "tık" diye çekerdi (bağlı cihaz bir an çalışırdı).
  // Bu yüzden SIRA ÖNEMLİ:
  //   1) Önce digitalWrite(HIGH): pin henüz giriş iken bu, içteki pull-up
  //      direncini açar ve "çıkış olunca HIGH olsun" bilgisini hazırlar.
  //   2) Sonra pinMode(OUTPUT): pin doğrudan HIGH olarak çıkışa geçer.
  digitalWrite(PIN_ROLE, HIGH);
  pinMode(PIN_ROLE, OUTPUT);
  roleDurumu = false;

  // ---- Beyaz LED ----
  pinMode(PIN_ISIK, OUTPUT);
  isikAyarla(0);

  // ---- RGB LED ----
  pinMode(PIN_RGB_KIRMIZI, OUTPUT);
  pinMode(PIN_RGB_YESIL, OUTPUT);
  pinMode(PIN_RGB_MAVI, OUTPUT);
  rgbAyarla(0, 0, 0);

  // ---- Fan ----
  pinMode(PIN_FAN, OUTPUT);
  fanAyarla(0);
}


// =============================================================================
//  GÜNCELLEME (loop() her turda çağırır)
// =============================================================================
void aktuatorlerGuncelle() {
  // Fan "ilk tekme" (kick-start) aşamasında mı ve süresi doldu mu?
  //
  // NEDEN delay(150) KULLANMIYORUZ?
  //   delay(150) kartı 150 ms durdururdu: o sırada perde motoru adım atamaz,
  //   butonlar okunamaz. Onun yerine başlangıç anını kaydettik
  //   (fanKickBaslangic) ve her turda "geçen süre >= 150 ms mi?" diye
  //   bakıyoruz. Süre dolmadıysa hemen çıkıp diğer işlere devam ediyoruz.
  //
  // NEDEN "millis() - baslangic >= sure" biçiminde?
  //   millis() yaklaşık 49,7 günde bir sınırı aşıp 0'dan yeniden başlar.
  //   Çıkarma işlemiyle yazınca (unsigned long'un özelliği sayesinde) bu
  //   sıfırlanma anında bile doğru sonuç çıkar. "millis() >= baslangic + sure"
  //   biçimi ise o anda yanlış çalışır. Bu kalıbı her yerde kullanıyoruz.
  if (fanKickDevamEdiyor) {
    if (millis() - fanKickBaslangic >= FAN_KICK_MS) {
      analogWrite(PIN_FAN, fanHedefPwm);   // istenen hıza in
      fanKickDevamEdiyor = false;
    }
  }
}


// =============================================================================
//  IŞIK
// =============================================================================
void isikAyarla(uint8_t seviye) {
  // Güvenlik: 100'den büyük gelirse 100 kabul et. (Komut işleyici zaten
  // aralığı kontrol ediyor ama fonksiyon kendini de korusun.)
  if (seviye > 100) {
    seviye = 100;
  }

  isikSeviye = seviye;

  // Sıfır olmayan her seviyeyi hatırla; sonra "on":true gelirse bunu kullanırız.
  if (seviye > 0) {
    isikSonSifirOlmayan = seviye;
  }

  // Yüzdeyi (0..100) PWM değerine (0..255) çevir.
  // Örnek: 50 * 255 / 100 = 127 (yarı parlak).
  // Not: NANO'da "int" 16 bittir, en fazla 32767 tutar. 100 * 255 = 25500
  // bu sınırın altında olduğu için taşma olmaz. (Önce çarpıp sonra bölüyoruz;
  // önce bölseydik 50/100 = 0 olurdu, çünkü tam sayı bölmesi küsuratı atar.)
  int pwm = seviye * 255 / 100;
  analogWrite(PIN_ISIK, pwm);
}

void isikAc() {
  isikAyarla(isikSonSifirOlmayan);
}


// =============================================================================
//  RGB LED
// =============================================================================

// Tek bir renk kanalını yazan yardımcı fonksiyon. "static" çünkü yalnızca bu
// dosyada kullanılıyor (aktuatorler.h'de yok).
static void rgbKanalYaz(uint8_t pin, uint8_t deger) {
  // Ortak anotlu LED'de mantık terstir: pin LOW iken renk yanar.
  // Bu yüzden değeri ters çeviririz: 0 -> 255, 255 -> 0, 100 -> 155.
  if (RGB_ORTAK_ANOT == 1) {
    deger = 255 - deger;
  }
  analogWrite(pin, deger);
}

void rgbAyarla(uint8_t kirmizi, uint8_t yesil, uint8_t mavi) {
  rgbKirmiziDeger = kirmizi;
  rgbYesilDeger = yesil;
  rgbMaviDeger = mavi;

  rgbKanalYaz(PIN_RGB_KIRMIZI, kirmizi);
  rgbKanalYaz(PIN_RGB_YESIL, yesil);
  rgbKanalYaz(PIN_RGB_MAVI, mavi);
}


// =============================================================================
//  FAN
// =============================================================================
void fanAyarla(uint8_t hiz) {
  if (hiz > 100) {
    hiz = 100;
  }

  // Değiştirmeden ÖNCE fan duruyor muydu? (kick-start kararı için gerekli)
  bool fanDuruyordu = (fanHizYuzde == 0);
  fanHizYuzde = hiz;

  // ---- Durdurma ----
  if (hiz == 0) {
    fanHedefPwm = 0;
    fanKickDevamEdiyor = false;   // ilk tekme sürüyorsa iptal et
    analogWrite(PIN_FAN, 0);
    return;                       // "return" = fonksiyondan hemen çık
  }

  // ---- Hızı PWM'e çevirme (ölçekleme) ----
  // Motor FAN_MIN_PWM'in altında dönmediği için 1..100 aralığını
  // 0..255'e değil FAN_MIN_PWM..255 aralığına dağıtırız:
  //   hız 1   -> FAN_MIN_PWM (en yavaş ama dönen hız)
  //   hız 100 -> 255 (tam hız)
  // map(değer, eskiEnAz, eskiEnÇok, yeniEnAz, yeniEnÇok) Arduino'nun hazır
  // fonksiyonudur; bir aralıktaki sayıyı orantılı olarak başka aralığa taşır.
  // Sonucu "long" (büyük tam sayı) türünde verir; (uint8_t) yazarak
  // "bunu 0..255'lik türe çevir" diyoruz. Sonuç zaten 255'i geçmez.
  fanHedefPwm = (uint8_t)map(hiz, 1, 100, FAN_MIN_PWM, 255);

  // ---- Kick-start (ilk tekme) ----
  // Duran bir motoru yavaş hızda kaldırmak zordur (sürtünmeyi yenemez).
  // Bu yüzden fan duruyorken çalıştırılırsa önce kısa bir süre tam güç
  // veririz. Süre dolunca aktuatorlerGuncelle() istenen hıza indirir.
  if (fanDuruyordu) {
    analogWrite(PIN_FAN, 255);
    fanKickDevamEdiyor = true;
    fanKickBaslangic = millis();
  } else if (!fanKickDevamEdiyor) {
    // Fan zaten dönüyor ve ilk tekme bitmiş: yeni hıza hemen geç.
    analogWrite(PIN_FAN, fanHedefPwm);
  }
  // (Üçüncü durum: ilk tekme hâlâ sürüyorsa hiçbir şey yapmayız; tekme
  //  bitince aktuatorlerGuncelle() yeni fanHedefPwm değerini yazar.)
}


// =============================================================================
//  RÖLE
// =============================================================================
void roleAyarla(bool acik) {
  roleDurumu = acik;

  // Low level tetik: LOW = çek, HIGH = bırak (ters mantık).
  if (acik) {
    digitalWrite(PIN_ROLE, LOW);
  } else {
    digitalWrite(PIN_ROLE, HIGH);
  }
}


// =============================================================================
//  HEPSİNİ KAPAT ("all_off" komutu)
// =============================================================================
void hepsiniKapat() {
  // Not: isikAyarla(0), "son sıfır olmayan parlaklığı" değiştirmez. Böylece
  // sonra {"cmd":"light","on":true} gelirse ışık eski parlaklığıyla açılır.
  isikAyarla(0);
  rgbAyarla(0, 0, 0);
  fanAyarla(0);
  roleAyarla(false);
  // Perdeye bilerek dokunmuyoruz (PROTOKOL.md: "Perdeye dokunmaz").
}


// =============================================================================
//  DURUM SORMA FONKSİYONLARI
//  Değişkenler "static" olduğu için başka dosyalar onları doğrudan göremez;
//  bu küçük fonksiyonlar değerlerin bir kopyasını geri verir ("return").
// =============================================================================
uint8_t isikSeviyesi() {
  return isikSeviye;
}

uint8_t rgbKirmizi() {
  return rgbKirmiziDeger;
}

uint8_t rgbYesil() {
  return rgbYesilDeger;
}

uint8_t rgbMavi() {
  return rgbMaviDeger;
}

uint8_t fanHizi() {
  return fanHizYuzde;
}

bool roleAcikMi() {
  return roleDurumu;
}
