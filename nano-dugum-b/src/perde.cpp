// =============================================================================
//  perde.cpp  -  Perde step motoru: "NASIL YAPILIR" kısmı
// =============================================================================
//
//  BU DOSYA NEDİR?
//    28BYJ-48 step motorunu, laptopu ve diğer işleri BEKLETMEDEN hedef
//    konuma götüren kod.
//
//  BAĞLANTILAR
//    config.h     -> PIN_STEP_IN1..IN4, PERDE_TAM_ADIM, ADIM_ARALIGI_US, PERDE_TERS_YON
//    mesajlar.h   -> hedefe varınca mesajOlayPerdeBitti() ile laptopa haber veririz
//    perde.h      -> bu dosyanın "menüsü"
//
//  STEP MOTOR NASIL DÖNER?
//    Motorun içinde 4 bobin (tel sargısı, elektrik verilince mıknatıs olur)
//    vardır. Bobinlere sırayla elektrik verince içteki mıknatıslı mil, o an
//    mıknatıslanan bobine doğru küçük bir açı döner. Sırayı ileri doğru
//    uygularsak bir yöne, geri doğru uygularsak öbür yöne döner.
//    Arduino pinleri motoru doğrudan süremeyecek kadar zayıftır; ULN2003
//    kartı pinlerden gelen küçük sinyali motorun istediği akıma çevirir.
//
//  "YARIM ADIM" SÜRÜŞ
//    8 adımlık bir desen kullanıyoruz: bir bobin, iki bobin, bir bobin, iki
//    bobin... Böylece her adım daha küçük olur, motor daha yumuşak döner.
//    28BYJ-48 bu sürüşte bir tam tur için yaklaşık 4096 adım atar.
//
//  NEDEN micros()?
//    İki adım arasında yaklaşık 1,2 ms (1200 mikrosaniye) beklemek gerekiyor.
//    millis() milisaniye hassasiyetinde olduğu için kaba kalır; micros()
//    mikrosaniye (milisaniyenin binde biri) ölçer. Yine delay() KULLANMIYORUZ:
//    "son adımdan beri yeterince zaman geçti mi?" diye bakıp geçmediyse hemen
//    çıkıyoruz (engellemeyen kod, main.cpp'de anlatıldı).
//    micros() yaklaşık 71 dakikada bir sıfırlanır; çıkarma ile yazdığımız
//    için bu bir sorun çıkarmaz (aktuatorler.cpp'deki açıklamanın aynısı).
//
//  BU DOSYADA İLK KEZ GEÇEN KAVRAMLAR
//    long  -> 32 bitlik, eksi de olabilen tam sayı (yaklaşık -2 milyar..+2 milyar).
//             Adım sayısı için kullanıyoruz; çünkü NANO'da "int" yalnızca
//             -32768..32767 tutabilir ve çok turlu bir perdede adım sayısı
//             bunu aşabilir.
//    dizi (array) -> Aynı türden birçok değeri tek isim altında tutan liste.
//             dizi[0] ilk eleman, dizi[1] ikinci eleman... (sayma 0'dan başlar)
// =============================================================================

#include <Arduino.h>
#include "config.h"
#include "perde.h"
#include "mesajlar.h"


// =============================================================================
//  YARIM ADIM DESENİ
//  Her satır bir adımı, her sütun bir bobini (IN1, IN2, IN3, IN4) gösterir.
//  1 = o bobine elektrik ver, 0 = verme. Satırları yukarıdan aşağı sırayla
//  uygularsak motor bir yöne, aşağıdan yukarı uygularsak öbür yöne döner.
//
//  [8][4] = 8 satır, 4 sütunluk iki boyutlu dizi (bir tablo gibi).
//  Not: AVR işlemcili kartlarda "const" diziler de RAM'de yer kaplar (burada
//  8 x 4 = 32 bayt). Çok küçük olduğu için sorun değil.
// =============================================================================
static const uint8_t YARIM_ADIM_DESENI[8][4] = {
  // IN1 IN2 IN3 IN4
  {  1,  0,  0,  0 },   // adım 0: yalnızca 1. bobin
  {  1,  1,  0,  0 },   // adım 1: 1. ve 2. bobin
  {  0,  1,  0,  0 },   // adım 2: yalnızca 2. bobin
  {  0,  1,  1,  0 },   // adım 3: 2. ve 3. bobin
  {  0,  0,  1,  0 },   // adım 4: yalnızca 3. bobin
  {  0,  0,  1,  1 },   // adım 5: 3. ve 4. bobin
  {  0,  0,  0,  1 },   // adım 6: yalnızca 4. bobin
  {  1,  0,  0,  1 }    // adım 7: 4. ve 1. bobin (sonra yine adım 0'a döner)
};


// =============================================================================
//  DURUM DEĞİŞKENLERİ (hepsi "static": yalnızca bu dosyaya ait)
// =============================================================================

// Perdenin şu anki konumu, ADIM cinsinden: 0 (kapalı) .. PERDE_TAM_ADIM (açık).
static long konumAdim = 0;

// Gidilmek istenen konum, ADIM cinsinden.
static long hedefAdim = 0;

// Laptopun istediği hedef, YÜZDE cinsinden (0..100). "state" ve
// "curtain_done" mesajlarında bu sayıyı aynen geri göndeririz.
static uint8_t hedefYuzde = 0;

// Desende hangi satırdayız (0..7). Konumdan ayrı tutuyoruz, çünkü
// "curtain_zero" konumu sıfırlar ama motorun mili gerçekte yerinden oynamaz;
// desende kaldığımız yerden devam etmeliyiz, yoksa motor bir anda zıplar.
static uint8_t desenSirasi = 0;

// Son adımın atıldığı an (micros() cinsinden).
static unsigned long sonAdimZamani = 0;

// "Hedefe varınca laptopa curtain_done gönder" hatırlatıcısı.
// "curtain" komutu gelince true olur, olay gönderilince false olur.
static bool bitisBildirimiBekliyor = false;


// =============================================================================
//  YARDIMCI FONKSİYONLAR (yalnızca bu dosyada kullanılır)
// =============================================================================

// Desenin verilen satırını dört pine yazar.
static void bobinleriYaz(uint8_t sira) {
  // Dizideki 1/0 değerini HIGH/LOW olarak yazıyoruz (Arduino'da HIGH = 1, LOW = 0).
  digitalWrite(PIN_STEP_IN1, YARIM_ADIM_DESENI[sira][0]);
  digitalWrite(PIN_STEP_IN2, YARIM_ADIM_DESENI[sira][1]);
  digitalWrite(PIN_STEP_IN3, YARIM_ADIM_DESENI[sira][2]);
  digitalWrite(PIN_STEP_IN4, YARIM_ADIM_DESENI[sira][3]);
}

// Dört bobinin de elektriğini keser.
// NEDEN? Step motor dururken bile bobinlerde akım varsa motor ve ULN2003
// ısınır, boşuna enerji harcanır. 28BYJ-48'in içinde bir dişli kutusu
// (redüktör) olduğu için mil, elektrik kesilince de kolay kolay dönmez;
// perde yerinde kalır. Bu yüzden hareket bitince bobinleri kapatıyoruz.
static void bobinleriKapat() {
  digitalWrite(PIN_STEP_IN1, LOW);
  digitalWrite(PIN_STEP_IN2, LOW);
  digitalWrite(PIN_STEP_IN3, LOW);
  digitalWrite(PIN_STEP_IN4, LOW);
}

// Motoru bir yarım adım döndürür.
// "ileri" parametresi true ise perde AÇILMA yönünde, false ise KAPANMA
// yönünde hareket eder.
static void birAdimAt(bool ileri) {
  // Motor ters bağlıysa (config.h'de PERDE_TERS_YON 1 ise) yönü çevir.
  // "!" işareti "değil" demektir: !true = false, !false = true.
  bool desendeIleri = ileri;
  if (PERDE_TERS_YON == 1) {
    desendeIleri = !ileri;
  }

  if (desendeIleri) {
    // Desende bir sonraki satıra geç: 0,1,2,...,7, sonra yine 0.
    desenSirasi = desenSirasi + 1;
    if (desenSirasi > 7) {
      desenSirasi = 0;
    }
  } else {
    // Desende bir önceki satıra geç: 7,6,5,...,0, sonra yine 7.
    if (desenSirasi == 0) {
      desenSirasi = 7;
    } else {
      desenSirasi = desenSirasi - 1;
    }
  }

  bobinleriYaz(desenSirasi);
}


// =============================================================================
//  BAŞLATMA
// =============================================================================
void perdeBaslat() {
  pinMode(PIN_STEP_IN1, OUTPUT);
  pinMode(PIN_STEP_IN2, OUTPUT);
  pinMode(PIN_STEP_IN3, OUTPUT);
  pinMode(PIN_STEP_IN4, OUTPUT);
  bobinleriKapat();

  // Kart, perdenin gerçekte nerede olduğunu bilemez: konumu 0 kabul ediyoruz.
  konumAdim = 0;
  hedefAdim = 0;
  hedefYuzde = 0;
  bitisBildirimiBekliyor = false;
}


// =============================================================================
//  GÜNCELLEME (loop() her turda çağırır, her seferinde EN FAZLA bir adım)
// =============================================================================
void perdeGuncelle() {
  // ---- Durum 1: Hedefteyiz ----
  if (konumAdim == hedefAdim) {
    // Yeni vardıysak (veya komut zaten bulunduğumuz yeri istediyse):
    // bobinleri kapat ve laptopa bir kez "curtain_done" gönder.
    if (bitisBildirimiBekliyor) {
      bobinleriKapat();
      bitisBildirimiBekliyor = false;
      mesajOlayPerdeBitti(hedefYuzde);
    }
    return;   // yapılacak başka bir şey yok
  }

  // ---- Durum 2: Hareket etmemiz lazım. Adım zamanı geldi mi? ----
  unsigned long simdi = micros();
  if (simdi - sonAdimZamani < ADIM_ARALIGI_US) {
    return;   // henüz erken; sonraki loop() turunda tekrar bakarız
  }
  // Bir sonraki adım için zamanı "şimdi"den başlat.
  // (Kart bir an meşgul kaldıysa kaçan adımları art arda atmaya çalışmayız;
  //  öyle yapsaydık motor çok hızlı adımlarda kayabilirdi.)
  sonAdimZamani = simdi;

  // ---- Hangi yöne? ----
  if (hedefAdim > konumAdim) {
    birAdimAt(true);      // açılma yönünde bir adım
    konumAdim = konumAdim + 1;
  } else {
    birAdimAt(false);     // kapanma yönünde bir adım
    konumAdim = konumAdim - 1;
  }
}


// =============================================================================
//  KOMUTLAR
// =============================================================================
void perdeHedefAyarla(uint8_t yuzde) {
  if (yuzde > 100) {
    yuzde = 100;
  }
  hedefYuzde = yuzde;

  // Yüzdeyi adıma çevir. Örnek: %40 ve 4096 tam adım -> 40 * 4096 / 100 = 1638.
  // "(long)" yazarak hesabı 32 bitlik sayılarla yapıyoruz. Yazmasaydık
  // 100 * 4096 = 409600 sayısı 16 bitlik int'e sığmaz ve sonuç bozulurdu
  // (buna "taşma" denir).
  hedefAdim = (long)yuzde * PERDE_TAM_ADIM / 100;

  // Hedefe varınca (zaten oradaysak bir sonraki turda hemen) laptopa
  // "curtain_done" gönderilsin. Hareket sürerken yeni bir "curtain" komutu
  // gelirse motor yeni hedefe döner; olay yalnızca son hedefe varınca gelir.
  bitisBildirimiBekliyor = true;
}

void perdeSifirla() {
  // Motoru hareket ettirmeden "buradası 0" kabul et ve varsa hareketi durdur.
  konumAdim = 0;
  hedefAdim = 0;
  hedefYuzde = 0;
  bitisBildirimiBekliyor = false;   // hareket iptal edildi, curtain_done gönderilmez
  bobinleriKapat();
}


// =============================================================================
//  DURUM SORMA
// =============================================================================
uint8_t perdeKonumYuzde() {
  // Adımı yüzdeye çevir, en yakın tam sayıya YUVARLAYARAK.
  // NEDEN YUVARLAMA? %40 hedefi 1638 adım eder (1638,4'ün küsuratı atıldı).
  // Geri çevirince 1638 * 100 / 4096 = 39,99 olur; tam sayı bölmesi küsuratı
  // atacağı için 39 çıkardı ve laptop "hedef 40 ama perde 39'da" görürdü.
  // Bölmeden önce bölenin yarısını eklemek, sonucu en yakın tam sayıya yuvarlar.
  long yuzde = (konumAdim * 100L + PERDE_TAM_ADIM / 2) / PERDE_TAM_ADIM;
  // ("100L" içindeki L harfi: bu sayı long türünde olsun demek.)
  return (uint8_t)yuzde;
}

uint8_t perdeHedefYuzde() {
  return hedefYuzde;
}
