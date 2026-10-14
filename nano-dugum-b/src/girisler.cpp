// =============================================================================
//  girisler.cpp  -  Butonlar, dokunmatik sensör, potansiyometre: "NASIL"
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Giriş pinlerini okuyan, titreşimleri süzen (debounce) ve bir değişiklik
//    olunca laptopa olay (event) mesajı gönderen kod.
//
//  BAĞLANTILAR
//    config.h    -> pin numaraları, DEBOUNCE_MS, POT_ESIK, POT_ARALIK_MS, POT_OKUMA_MS
//    mesajlar.h  -> mesajOlayButon(), mesajOlayDokunma(), mesajOlayPot()
//    girisler.h  -> bu dosyanın "menüsü"
//
//  BU DOSYADA İLK KEZ GEÇEN KAVRAMLAR
//
//  digitalRead(pin) -> Giriş pinindeki voltajı okur: yaklaşık 5V ise HIGH,
//                      0V ise LOW döner.
//
//  INPUT_PULLUP NEDİR, NEDEN KULLANIYORUZ?
//    Butonun bir ayağı pine, öbür ayağı GND'ye (0V) bağlı. Butona basılınca
//    pin GND'ye bağlanır ve LOW okunur. Peki basılmadığında? Pin hiçbir yere
//    bağlı değildir, "havada" kalır (floating) ve elektriksel gürültü yüzünden
//    rastgele HIGH/LOW okunur. INPUT_PULLUP, işlemcinin içindeki bir direnci
//    (yaklaşık 20-50 kiloohm) pin ile 5V arasına bağlar. Böylece:
//        buton serbest -> pin direnç üzerinden 5V'a çekilir -> HIGH
//        buton basılı  -> pin doğrudan GND'ye bağlanır     -> LOW
//    Yani mantık TERS: basılı = LOW. Dışarıdan direnç takmaya gerek kalmaz.
//
//  DEBOUNCE (titreşim süzme) NEDİR?
//    Mekanik bir butona basınca içindeki metal parçalar birkaç milisaniye
//    boyunca sekerek açılıp kapanır. Arduino çok hızlı olduğu için tek bir
//    basışı "bas-bırak-bas-bırak..." diye 5-10 basış olarak görebilir.
//    Çözüm: Okunan değer DEBOUNCE_MS (30 ms) boyunca hiç değişmeden aynı
//    kalırsa onu "gerçek" kabul ederiz. Arada değişirse sayacı sıfırlarız.
//
//  analogRead(pin) -> Analog pindeki voltajı 0..1023 arası bir sayıya çevirir
//                     (0V -> 0, 5V -> 1023). Potansiyometreyi çevirdikçe orta
//                     ayaktaki voltaj 0V ile 5V arasında değişir.
//
//  struct (yapı) NEDİR?
//    Birbirine ait birkaç değişkeni tek bir paket hâlinde toplar. Örneğin
//    her buton için "pin numarası, şu anki durum, son değişim zamanı" lazım.
//    Bunları her buton için ayrı ayrı değişkenlerle yazmak yerine bir paket
//    (struct) tanımlarız ve her buton için o paketten bir tane oluştururuz.
//    Paketin içindeki bir değere nokta ile ulaşılır: butonMod.pin
//
//  "&" (referans) NEDİR?
//    Normalde bir fonksiyona değişken verince fonksiyon onun bir KOPYASINI
//    alır; kopyayı değiştirmek aslını değiştirmez. Parametre türünün yanına
//    "&" yazınca (DijitalGiris& giris) fonksiyon kopyayı değil ASLINI alır ve
//    onun üzerinde değişiklik yapabilir. Aynı fonksiyonu üç farklı giriş için
//    kullanabilmemizi sağlıyor.
// =============================================================================

#include <Arduino.h>
#include "config.h"
#include "girisler.h"
#include "mesajlar.h"


// =============================================================================
//  DİJİTAL GİRİŞ PAKETİ (struct)
//  Butonlar ve dokunmatik sensör için ortak bilgiler.
// =============================================================================
struct DijitalGiris {
  uint8_t pin;                     // hangi pine bağlı
  bool aktifLow;                   // true: LOW = basılı (buton), false: HIGH = aktif (dokunmatik)
  bool kararliDurum;               // titreşimden arındırılmış durum (true = basılı/dokunuluyor)
  bool sonOkunan;                  // en son okunan ham (süzülmemiş) değer
  unsigned long sonDegisimZamani;  // ham değerin en son değiştiği an (millis)
};

// Üç girişimiz için birer paket. Değerleri girislerBaslat() içinde dolduruyoruz.
static DijitalGiris butonMod;
static DijitalGiris butonSustur;
static DijitalGiris dokunmatik;

// ---- Potansiyometre değişkenleri ----
static uint8_t potYuzde = 0;              // son okunan değer, 0..100
static uint8_t potSonGonderilen = 0;      // laptopa en son gönderdiğimiz değer
static unsigned long potSonOkumaZamani = 0;
static unsigned long potSonOlayZamani = 0;


// =============================================================================
//  YARDIMCI FONKSİYONLAR
// =============================================================================

// Girişin pinini okur ve "aktif mi?" sorusunu cevaplar.
// Butonlarda LOW = aktif (basılı), dokunmatikte HIGH = aktif (dokunuluyor).
// Böylece programın geri kalanı ters mantıkla uğraşmaz: true = basılı.
static bool girisAktifMiOku(DijitalGiris& giris) {
  int okunan = digitalRead(giris.pin);
  if (giris.aktifLow) {
    return (okunan == LOW);
  } else {
    return (okunan == HIGH);
  }
}

// Bir giriş paketini doldurur ve ilk değeri okur.
static void girisHazirla(DijitalGiris& giris, uint8_t pin, bool aktifLow) {
  giris.pin = pin;
  giris.aktifLow = aktifLow;

  // Butonlar (aktifLow) için INPUT_PULLUP, dokunmatik için düz INPUT.
  // TTP223 modülü çıkışını kendisi HIGH ya da LOW'a sürer, pull-up gerekmez.
  if (aktifLow) {
    pinMode(pin, INPUT_PULLUP);
  } else {
    pinMode(pin, INPUT);
  }

  // Açılıştaki değeri "zaten böyleydi" kabul et: açılışta olay gönderilmez.
  bool ilkDeger = girisAktifMiOku(giris);
  giris.kararliDurum = ilkDeger;
  giris.sonOkunan = ilkDeger;
  giris.sonDegisimZamani = millis();
}

// Debounce: girişi okur; kararlı durum DEĞİŞTİYSE true, değişmediyse false döner.
static bool girisDegistiMi(DijitalGiris& giris) {
  bool simdikiOkuma = girisAktifMiOku(giris);
  unsigned long simdi = millis();

  // Ham değer bir önceki okumadan farklıysa: buton hâlâ sekiyor olabilir.
  // Zamanlayıcıyı yeniden başlat ve şimdilik bir şey deme.
  if (simdikiOkuma != giris.sonOkunan) {
    giris.sonOkunan = simdikiOkuma;
    giris.sonDegisimZamani = simdi;
    return false;
  }

  // Ham değer DEBOUNCE_MS boyunca aynı kaldıysa ve kabul ettiğimiz durumdan
  // farklıysa: gerçek bir değişiklik olmuş demektir.
  if (simdikiOkuma != giris.kararliDurum) {
    if (simdi - giris.sonDegisimZamani >= DEBOUNCE_MS) {
      giris.kararliDurum = simdikiOkuma;
      return true;
    }
  }
  return false;
}

// Potansiyometreyi okur ve 0..100'e çevirir.
static uint8_t potOku() {
  int ham = analogRead(PIN_POT);   // 0..1023

  // 0..1023'ü 0..100'e çevir. "+ 511" en yakın tam sayıya yuvarlamak için
  // (1023'ün yarısı). Örnek: ham 512 -> (51200 + 511) / 1023 = 50.
  // "100L": hesap 32 bitlik long ile yapılsın, 16 bitlik int'e sığmaz.
  long yuzde = (ham * 100L + 511) / 1023;
  return (uint8_t)yuzde;
}

// Potansiyometreyi ara ara okur, PROTOKOL.md kurallarına uyuyorsa olay gönderir.
static void potGuncelle() {
  unsigned long simdi = millis();

  // POT_OKUMA_MS (20 ms) dolmadıysa okuma yapma.
  if (simdi - potSonOkumaZamani < POT_OKUMA_MS) {
    return;
  }
  potSonOkumaZamani = simdi;

  potYuzde = potOku();

  // Son gönderilen değerden ne kadar farklı? (Farkın mutlak değeri:
  // eksi çıkarsa artıya çeviriyoruz, çünkü yön önemli değil.)
  int fark = (int)potYuzde - (int)potSonGonderilen;
  if (fark < 0) {
    fark = -fark;
  }

  // PROTOKOL.md: değer en az POT_ESIK (3) değiştiyse VE son olaydan beri en
  // az POT_ARALIK_MS (150 ms) geçtiyse gönder. Böylece potu hızlı çevirince
  // laptop mesaj yağmuruna tutulmaz.
  if (fark >= POT_ESIK && simdi - potSonOlayZamani >= POT_ARALIK_MS) {
    mesajOlayPot(potYuzde);
    potSonGonderilen = potYuzde;
    potSonOlayZamani = simdi;
  }
}


// =============================================================================
//  BAŞLATMA
// =============================================================================
void girislerBaslat() {
  // Butonlar: basılı = LOW (aktifLow = true)
  girisHazirla(butonMod, PIN_BUTON_MOD, true);
  girisHazirla(butonSustur, PIN_BUTON_SUSTUR, true);

  // Dokunmatik: dokununca HIGH (aktifLow = false)
  girisHazirla(dokunmatik, PIN_DOKUNMATIK, false);

  // Potansiyometre: A7 yalnızca analog okur, pinMode gerekmez.
  // İlk değeri "zaten gönderilmiş" sayıyoruz ki açılışta olay gitmesin.
  potYuzde = potOku();
  potSonGonderilen = potYuzde;
  potSonOkumaZamani = millis();
  potSonOlayZamani = millis();
}


// =============================================================================
//  GÜNCELLEME (loop() her turda çağırır)
// =============================================================================
void girislerGuncelle() {
  // Butonlar: yalnızca BASILDIĞI an bir kez olay gönder (bırakınca gönderme).
  // "&&" = "ve": iki koşul da doğru olmalı.
  // F("...") makrosu metni RAM yerine Flash bellekte tutar (mesajlar.h'de anlatılıyor).
  if (girisDegistiMi(butonMod) && butonMod.kararliDurum) {
    mesajOlayButon(F("mode"));
  }
  if (girisDegistiMi(butonSustur) && butonSustur.kararliDurum) {
    mesajOlayButon(F("silence"));
  }

  // Dokunmatik: hem dokununca (on:true) hem bırakınca (on:false) olay gönder.
  if (girisDegistiMi(dokunmatik)) {
    mesajOlayDokunma(dokunmatik.kararliDurum);
  }

  potGuncelle();
}


// =============================================================================
//  DURUM SORMA
// =============================================================================
bool dokunmatikAktifMi() {
  return dokunmatik.kararliDurum;
}

uint8_t potDegeri() {
  return potYuzde;
}
