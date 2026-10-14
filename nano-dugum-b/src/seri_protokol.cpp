// =============================================================================
//  seri_protokol.cpp  -  Laptoptan gelen komutlar: "NASIL YAPILIR"
// =============================================================================
//
//  BU DOSYA NEDİR?
//    Laptoptan gelen her satırı alıp şu adımlardan geçiren kod:
//      1. Karakterleri tek tek topla, "\n" gelince satır tamam (satır okuyucu).
//      2. Satırı JSON olarak çöz (ArduinoJson kütüphanesi ile).
//      3. "id" ve "cmd" alanlarını oku.
//      4. Komuta göre ilgili modülü çağır (ışık, fan, perde...).
//      5. Cevap ver: her komuta tam olarak bir "ack"; durumu değiştiren
//         başarılı komutlardan sonra hemen ardından bir "state".
//    Kurallar PROTOKOL.md'nin 1-5. bölümlerinden birebir alındı.
//
//  BAĞLANTILAR
//    config.h      -> SATIR_MAKS_UZUNLUK (160)
//    aktuatorler.h -> isikAyarla(), rgbAyarla(), fanAyarla(), roleAyarla(), hepsiniKapat()
//    perde.h       -> perdeHedefAyarla(), perdeSifirla()
//    mesajlar.h    -> mesajAckBasarili(), mesajAckHata(), mesajDurum()
//    ArduinoJson.h -> JSON çözme (platformio.ini'deki lib_deps ile indirilir)
//
//  OKUMA ÖNERİSİ: En alttaki seriProtokolGuncelle()'den başla, oradan
//  satiriIsle()'ye, sonra komut fonksiyonlarına çık.
//
//  BU DOSYADA İLK KEZ GEÇEN KAVRAMLAR
//    char          -> tek bir karakter (1 bayt). 'a' gibi tek tırnakla yazılır.
//    char dizisi   -> karakterlerden oluşan liste, yani bir metin.
//                     C/C++'ta metinlerin sonunda görünmez bir '\0' (sıfır)
//                     karakteri bulunur; "metin burada bitti" demektir.
//                     Bu yüzden 160 karakterlik satır için 161 yer ayırıyoruz.
//    const char*   -> "bir metnin başlangıç adresi". Metni kopyalamadan
//                     fonksiyonlara vermenin yolu.
//    strcmp(a, b)  -> iki metni karşılaştırır; AYNIYSA 0 döner (dikkat: 0!).
//    while         -> koşul doğru olduğu sürece içindeki kodu tekrarlayan döngü.
//    String sınıfı -> Arduino'nun hazır metin sınıfı. Bilerek KULLANMIYORUZ:
//                     RAM'de sürekli yer açıp kapattığı için 2 KB RAM'li NANO'da
//                     bir süre sonra belleği parçalayıp kartı kilitleyebilir.
// =============================================================================

#include <Arduino.h>
#include <ArduinoJson.h>
#include "config.h"
#include "seri_protokol.h"
#include "aktuatorler.h"
#include "perde.h"
#include "mesajlar.h"


// =============================================================================
//  SATIR OKUYUCU DEĞİŞKENLERİ
// =============================================================================

// Gelen karakterleri satır tamamlanana kadar burada biriktiririz.
// +1: metnin sonuna konacak '\0' karakteri için.
static char satirTamponu[SATIR_MAKS_UZUNLUK + 1];

// Tamponda şu an kaç karakter var.
static int satirUzunlugu = 0;

// Satır 160 karakteri aştı mı? Aştıysa satır sonuna kadar gelen her şeyi
// atarız ve satır bitince "too_long" hatası göndeririz.
static bool satirTasti = false;


// =============================================================================
//  ALAN OKUMA YARDIMCISI
// =============================================================================

// Komuttaki bir alanı tam sayı olarak okur ve aralığını kontrol eder.
//   komut   : JSON nesnesi, örn. {"cmd":"fan","speed":60}
//   anahtar : alanın adı, örn. "speed"
//   enAz, enCok : izin verilen aralık, örn. 0 ve 100
//   sonuc   : okunan sayı buraya yazılır ("&" = aslını değiştir, kopyasını değil)
// Alan yoksa, tam sayı değilse (örn. "60" metni ya da 60.5) veya aralık
// dışındaysa false döner. Her şey yolundaysa true döner.
static bool tamSayiAlaniOku(JsonObject komut, const char* anahtar,
                            long enAz, long enCok, long& sonuc) {
  // is<long>(): "bu alan bir tam sayı mı?" sorusu.
  if (!komut[anahtar].is<long>()) {
    return false;
  }
  long deger = komut[anahtar].as<long>();   // as<long>(): değeri tam sayı olarak al
  if (deger < enAz || deger > enCok) {      // "||" = "veya"
    return false;
  }
  sonuc = deger;
  return true;
}


// =============================================================================
//  KOMUT FONKSİYONLARI
//  Her biri: argümanlar geçerliyse komutu uygular ve true döner; geçersizse
//  hiçbir şeyi DEĞİŞTİRMEDEN false döner (o zaman "bad_arg" gönderilir).
//
//  JsonObject: JSON belgesindeki { } nesnesine bakan hafif bir "tutamaç".
//  Kopyalamak ucuzdur, içindeki veriyi çoğaltmaz.
//  komut["level"] -> nesnedeki "level" alanı.
//  .isNull()      -> alan yoksa (ya da değeri null ise) true.
// =============================================================================

// {"cmd":"light","level":0..100}  veya  {"cmd":"light","on":true/false}
static bool komutIsik(JsonObject komut) {
  // Kural 1: "level" varsa o kullanılır ("on" o zaman dikkate alınmaz).
  if (!komut["level"].isNull()) {
    long seviye;
    if (!tamSayiAlaniOku(komut, "level", 0, 100, seviye)) {
      return false;
    }
    isikAyarla((uint8_t)seviye);
    return true;
  }

  // Kural 2: "level" yoksa "on" bakılır.
  if (!komut["on"].isNull()) {
    if (!komut["on"].is<bool>()) {
      return false;               // "on" var ama true/false değil
    }
    if (komut["on"].as<bool>()) {
      isikAc();                   // son sıfır olmayan parlaklık (ilk açılışta 100)
    } else {
      isikAyarla(0);
    }
    return true;
  }

  // Kural 3: ikisi de yoksa hata.
  return false;
}

// {"cmd":"rgb","r":0..255,"g":0..255,"b":0..255}  (üçü de zorunlu)
static bool komutRgb(JsonObject komut) {
  long kirmizi;
  long yesil;
  long mavi;
  // Önce ÜÇÜNÜ de kontrol et, sonra uygula. Böylece biri hatalıysa LED'in
  // rengi yarım yamalak değişmez.
  if (!tamSayiAlaniOku(komut, "r", 0, 255, kirmizi)) {
    return false;
  }
  if (!tamSayiAlaniOku(komut, "g", 0, 255, yesil)) {
    return false;
  }
  if (!tamSayiAlaniOku(komut, "b", 0, 255, mavi)) {
    return false;
  }
  rgbAyarla((uint8_t)kirmizi, (uint8_t)yesil, (uint8_t)mavi);
  return true;
}

// {"cmd":"fan","speed":0..100}
static bool komutFan(JsonObject komut) {
  long hiz;
  if (!tamSayiAlaniOku(komut, "speed", 0, 100, hiz)) {
    return false;
  }
  fanAyarla((uint8_t)hiz);
  return true;
}

// {"cmd":"curtain","pos":0..100}
static bool komutPerde(JsonObject komut) {
  long konum;
  if (!tamSayiAlaniOku(komut, "pos", 0, 100, konum)) {
    return false;
  }
  // Yalnızca hedefi ayarlar ve HEMEN döner. Motoru perdeGuncelle() sürer;
  // varınca "curtain_done" olayı gönderilir.
  perdeHedefAyarla((uint8_t)konum);
  return true;
}

// {"cmd":"relay","on":true/false}
static bool komutRole(JsonObject komut) {
  if (!komut["on"].is<bool>()) {
    return false;                 // "on" yok ya da true/false değil
  }
  roleAyarla(komut["on"].as<bool>());
  return true;
}


// =============================================================================
//  BİR SATIRI İŞLE
// =============================================================================
static void satiriIsle(const char* satir) {
  // ---- 1) JSON'u çöz ----
  // JsonDocument: ArduinoJson'un çözülen JSON'u tuttuğu "belge". İhtiyacı olan
  // belleği kendisi ayırır. Bu fonksiyonun içinde tanımlandığı için fonksiyon
  // bitince kendiliğinden silinir ve belleği geri verir.
  JsonDocument belge;

  // deserializeJson: metni (satir) çözüp belgeye doldurur. Bir hata olursa
  // "hata" değişkeni bunu söyler. "if (hata)" = "hata varsa".
  DeserializationError hata = deserializeJson(belge, satir);
  if (hata) {
    // Geçerli JSON değil. id'yi okuyamadığımız için 0 gönderiyoruz.
    mesajAckHata(0, F("parse"));
    return;
  }

  // Geçerli JSON ama { } nesnesi değil (örn. sadece 5 ya da [1,2]): yine "parse".
  if (!belge.is<JsonObject>()) {
    mesajAckHata(0, F("parse"));
    return;
  }
  JsonObject komut = belge.as<JsonObject>();

  // ---- 2) id'yi oku ----
  // PROTOKOL.md: id isteğe bağlı, 1..65535 arası tam sayı. Yoksa veya geçersizse 0.
  uint16_t id = 0;
  long idDegeri;
  if (tamSayiAlaniOku(komut, "id", 1, 65535, idDegeri)) {
    id = (uint16_t)idDegeri;
  }

  // ---- 3) cmd'yi oku ----
  // is<const char*>(): "bu alan bir metin mi?" Değilse ya da hiç yoksa: no_cmd.
  if (!komut["cmd"].is<const char*>()) {
    mesajAckHata(id, F("no_cmd"));
    return;
  }
  const char* ad = komut["cmd"].as<const char*>();

  // Not: Karşılaştırdığımız kısa komut adları ("light" gibi) RAM'de durur.
  // Toplamı ~60 bayt; kodu okunur tutmak için bu küçük bedeli kabul ettik.
  // Tanımadığımız alanlara (örn. "room":"salon") hiç bakmıyoruz, yani yok sayılıyorlar.

  // ---- 4a) Durumu DEĞİŞTİRMEYEN komutlar ----
  if (strcmp(ad, "ping") == 0) {
    mesajAckBasarili(id);         // yalnızca ack
    return;
  }
  if (strcmp(ad, "status") == 0) {
    mesajAckBasarili(id);         // ack + state
    mesajDurum();
    return;
  }

  // ---- 4b) Durumu DEĞİŞTİREN komutlar ----
  // tanindi : bu komut adını biliyor muyuz?
  // basarili: argümanlar geçerli miydi ve komut uygulandı mı?
  bool tanindi = true;
  bool basarili = false;

  if (strcmp(ad, "light") == 0) {
    basarili = komutIsik(komut);
  } else if (strcmp(ad, "rgb") == 0) {
    basarili = komutRgb(komut);
  } else if (strcmp(ad, "fan") == 0) {
    basarili = komutFan(komut);
  } else if (strcmp(ad, "curtain") == 0) {
    basarili = komutPerde(komut);
  } else if (strcmp(ad, "curtain_zero") == 0) {
    perdeSifirla();               // argümanı yok, her zaman başarılı
    basarili = true;
  } else if (strcmp(ad, "relay") == 0) {
    basarili = komutRole(komut);
  } else if (strcmp(ad, "all_off") == 0) {
    hepsiniKapat();               // argümanı yok, her zaman başarılı
    basarili = true;
  } else {
    tanindi = false;
  }

  // ---- 5) Cevap ver ----
  if (!tanindi) {
    mesajAckHata(id, F("unknown_cmd"));
    return;
  }
  if (!basarili) {
    mesajAckHata(id, F("bad_arg"));
    return;
  }
  // PROTOKOL.md: önce ack, HEMEN ardından state.
  // (Değer aynı kalmış olsa bile, örn. ışık zaten 50 iken tekrar 50 istendiyse,
  //  state gönderiyoruz; laptop her ayar komutundan sonra güncel durumu görür.)
  mesajAckBasarili(id);
  mesajDurum();
}


// =============================================================================
//  SATIR TAMAMLANDI ("\n" geldi)
// =============================================================================
static void satirBitti() {
  if (satirTasti) {
    // Satır 160 karakteri aşmıştı; fazlasını zaten attık. id'yi bilemeyiz: 0.
    mesajAckHata(0, F("too_long"));
  } else if (satirUzunlugu > 0) {
    // Metnin sonuna '\0' koy ki "metin burada bitiyor" bilinsin, sonra işle.
    satirTamponu[satirUzunlugu] = '\0';
    satiriIsle(satirTamponu);
  }
  // (Boş satır geldiyse, örn. Serial Monitor'da boşken Enter'a basıldıysa,
  //  bu bir komut değil; sessizce yok sayıyoruz.)

  // Bir sonraki satır için tamponu sıfırla.
  satirUzunlugu = 0;
  satirTasti = false;
}


// =============================================================================
//  ANA FONKSİYON (loop() her turda çağırır)
// =============================================================================
void seriProtokolGuncelle() {
  // Serial.available(): seri portta okunmayı bekleyen kaç karakter var?
  // (Arduino gelen karakterleri arka planda 64 baytlık bir tampona koyar;
  //  biz oradan teker teker alıyoruz.) Hiç yoksa döngüye girilmez, hemen çıkılır.
  while (Serial.available() > 0) {
    // Serial.read(): bekleyen karakterlerden ilkini al.
    char karakter = (char)Serial.read();

    // "\r" (satır başı) karakterini yok say. Windows bazen satır sonunu
    // "\r\n" olarak gönderir; biz yalnızca "\n"e bakıyoruz.
    if (karakter == '\r') {
      continue;   // "continue" = döngünün bu turunu bitir, sıradaki karaktere geç
    }

    // Satır sonu: satırı işle ve fonksiyondan çık. Bir seferde yalnızca BİR
    // satır işliyoruz ki perde motoru ve butonlar da sıra bulsun; kalan
    // karakterler bir sonraki loop() turunda okunur.
    if (karakter == '\n') {
      satirBitti();
      return;
    }

    // Satır zaten taştıysa satır sonuna kadar gelen her şeyi at.
    if (satirTasti) {
      continue;
    }

    // Yer varsa karakteri tampona ekle; yoksa "taştı" diye işaretle.
    if (satirUzunlugu < SATIR_MAKS_UZUNLUK) {
      satirTamponu[satirUzunlugu] = karakter;
      satirUzunlugu = satirUzunlugu + 1;
    } else {
      satirTasti = true;
    }
  }
}
