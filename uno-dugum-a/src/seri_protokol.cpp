// ============================================================================
//  seri_protokol.cpp  —  Komutları okuyup çalıştıran, cevap ve durum yazan kod
// ============================================================================
//
//  BİR KOMUTUN YOLCULUĞU
//  ---------------------
//  1) Laptop şunu gönderir:   {"id":17,"cmd":"light","level":80}\n
//  2) Baytlar USB'den gelir ve Arduino'nun "seri tampon"unda (gelen
//     baytların biriktiği kutu, 256 bayt — platformio.ini'ye bak) bekler.
//  3) komutlariOku() her loop turunda tampondaki baytları tek tek alıp
//     "satir" dizisine ekler. '\n' (satır sonu) gelince satır tamamdır.
//  4) komutuIsle() satırı ArduinoJson ile çözer (parse), "cmd" alanına bakıp
//     ilgili işi yapar (ör. seritIsikAyarla(80)).
//  5) Cevap: {"type":"ack","id":17,"ok":true}
//     Komut durumu değiştirdiyse hemen ardından bir "state" mesajı.
//
//  "TAM OLARAK BİR ack" KURALI
//  ---------------------------
//  komutuIsle() içinde her komut yalnızca "sonuc" adlı değişkeni doldurur
//  (nullptr = başarılı, F("bad_arg") gibi bir metin = hata kodu); ack
//  fonksiyonun SONUNDA tek bir yerden gönderilir. Böylece bir komutun
//  yanlışlıkla iki ack göndermesi veya hiç göndermemesi mümkün olmaz.
//  (Aynı fonksiyondaki "hata" adlı değişken başka bir şeydir: yalnızca
//  JSON çözme hatasını tutar.)
//
//  KAYIP BAYTLAR VE TEKRAR GÖNDERME
//  --------------------------------
//  DHT okuması kesmeleri birkaç ms kapattığından (bkz. sensorler.cpp) o
//  sırada gelen baytlar kaybolabilir. Bozulmuş satır "parse" hatası alır
//  veya hiç ack gelmez. Laptoptaki köprü ack gelmezse komutu tekrar yollar.
//  Protokolde "aç/kapa değiştir" (toggle) gibi komut yoktur, hepsi
//  "şu değer olsun" der; bu yüzden tekrar göndermek güvenlidir.
//
//  Okuma sırası: seri_protokol.h -> BU DOSYA -> sensorler.h
// ============================================================================

#include "seri_protokol.h"
#include "config.h"
#include "json_yazici.h"
#include "sensorler.h"
#include "alarm.h"
#include "ekran.h"
#include "rfid.h"
#include "serit.h"

// ArduinoJson: JSON metnini çözümleyen (parse eden) kütüphane.
// '{"cmd":"light","level":80}' metnini, alanlarına tek tek
// ulaşabileceğimiz bir yapıya çevirir.
#include <ArduinoJson.h>


// ============================================================================
//  DEĞİŞKENLER
// ============================================================================

// Gelen satırın biriktiği dizi: en fazla 160 karakter + '\0' için 1.
static char satir[SATIR_MAX + 1];
static uint8_t satirUzunluk = 0;      // şu ana kadar kaç karakter geldi
static bool satirCokUzun = false;     // 160'ı aştı mı (aştıysa satır sonuna kadar atıyoruz)

static unsigned long sonDurumZamani = 0;   // en son periyodik "state" ne zaman gitti

// ---------------------------------------------------------------------------
//  enum (numaralandırma) NEDİR?
// ---------------------------------------------------------------------------
//  Birkaç seçenekten yalnızca biri olabilen bir durum için okunaklı adlar
//  tanımlar. Arka planda bunlar 0, 1, 2 sayılarıdır ama kodda "ALAN_HATALI"
//  yazmak "2" yazmaktan çok daha anlaşılırdır. "AlanSonucu" artık bir TİP
//  adıdır (int, bool gibi): "AlanSonucu s;" diye değişken tanımlanabilir ve
//  bu değişken yalnızca aşağıdaki üç değerden birini alır.
//
// Bir JSON alanını okumaya çalışınca üç sonuç olabilir:
enum AlanSonucu {
    ALAN_YOK,       // alan hiç gönderilmemiş (veya null)
    ALAN_GECERLI,   // alan var, tipi ve aralığı doğru
    ALAN_HATALI     // alan var ama tipi yanlış veya aralık dışında -> "bad_arg"
};


// ============================================================================
//  ALAN OKUMA YARDIMCILARI
// ============================================================================
//  JsonObjectConst: Çözülmüş JSON nesnesine "salt okunur" (değiştirmeden)
//  erişim sağlayan ArduinoJson tipi. komut[F("level")] diyerek "level" alanına
//  ulaşırız. Gelen alan bir JsonVariantConst'tur: "herhangi bir tipte
//  olabilecek bir değer". .isNull(), .is<long>(), .as<long>() ile sorgularız.
//    .is<long>()        -> değer bir tam sayı mı?
//    .is<bool>()        -> değer true/false mu?
//    .is<const char*>() -> değer bir metin mi?
//  ("<long>" gibi açılı parantez, fonksiyona "hangi tipi soruyorsun"
//  bilgisini verir. Bunu kütüphane kullanıyor; biz kendimiz yazmıyoruz.)
//
//  "long& deger": referans parametre. Fonksiyon okuduğu sayıyı bu yolla
//  çağırana geri verir (dönüş değerini zaten AlanSonucu için kullanıyoruz).

// Tam sayı alanı oku ve [enAz, enCok] aralığında mı kontrol et.
static AlanSonucu sayiAlaniOku(JsonObjectConst komut, FlashMetin anahtar,
                               long enAz, long enCok, long& deger) {
    JsonVariantConst alan = komut[anahtar];
    if (alan.isNull()) {
        return ALAN_YOK;
    }
    if (!alan.is<long>()) {
        return ALAN_HATALI;      // ör. "level":"yuksek" veya 12.5 gibi
    }
    long okunan = alan.as<long>();
    // || = "veya": iki koşuldan EN AZ BİRİ doğruysa bütün ifade doğrudur.
    // Yani "enAz'dan küçük VEYA enCok'tan büyük" ise aralık dışıdır.
    if (okunan < enAz || okunan > enCok) {
        return ALAN_HATALI;      // aralık dışı
    }
    deger = okunan;
    return ALAN_GECERLI;
}

// true/false alanı oku.
static AlanSonucu mantikAlaniOku(JsonObjectConst komut, FlashMetin anahtar, bool& deger) {
    JsonVariantConst alan = komut[anahtar];
    if (alan.isNull()) {
        return ALAN_YOK;
    }
    if (!alan.is<bool>()) {
        return ALAN_HATALI;      // ör. "on":1 veya "on":"evet" kabul edilmez
    }
    deger = alan.as<bool>();
    return ALAN_GECERLI;
}

// Komut adı karşılaştırma. strcmp_P, RAM'deki bir metni Flash'taki
// (PSTR ile yazılmış) bir metinle karşılaştırır; aynıysa 0 döner.
static bool adiBu(const char* ad, const char* flashAd) {
    return strcmp_P(ad, flashAd) == 0;
}


// ============================================================================
//  MESAJ GÖNDERME
// ============================================================================

void helloGonder() {
    jsonBasla(F("hello"));
    jsonMetin(F("node"), F("A"));
    jsonMetin(F("fw"), F(FW_SURUM));
    jsonSayi(F("proto"), PROTOKOL_SURUM);
    jsonBitir();
}

// {"type":"ack","id":17,"ok":true}  veya  {"type":"ack","id":17,"ok":false,"err":"bad_arg"}
// hata == nullptr ise başarılı demektir. (nullptr = "boş işaretçi", hiçbir
// metni göstermiyor.)
static void ackGonder(unsigned int id, FlashMetin hata) {
    jsonBasla(F("ack"));
    jsonSayi(F("id"), id);
    if (hata == nullptr) {
        jsonMantik(F("ok"), true);
    } else {
        jsonMantik(F("ok"), false);
        jsonMetin(F("err"), hata);
    }
    jsonBitir();
}

// Bütün durumu tek satırda gönderir. Örnek (tek satırdır, burada bölündü):
// {"type":"state","node":"A","temp":24.0,"motion":false,
//  "door_open":false,"dist_cm":123,"gas":312,"light":64,
//  "armed":false,"alarms":[],"silenced":false,"siren":false,
//  "lamp":0,"rgb":[0,0,0],"warming":false}
// Derlemede kapatılmış (OZELLIK_x = 0) parçaların alanları null gider.
void durumGonder() {
    jsonBasla(F("state"));
    jsonMetin(F("node"), F("A"));

    // Sıcaklık (DHT art arda 3 kez okunamadıysa null)
    if (sensor.dhtGecerli) {
        jsonOndalik(F("temp"), sensor.sicaklik);
    } else {
        jsonBos(F("temp"));
    }

    // #if ... #else ... #endif: Önişlemci (derlemeden önce çalışan "bul-
    // değiştir" aşaması) koşulu. OZELLIK_PIR 1 ise yalnızca #if ile #else
    // arasındaki satır, 0 ise yalnızca #else ile #endif arasındaki satır
    // programa girer; öbürü HİÇ DERLENMEZ (Flash'ta yer bile kaplamaz).
    // Normal "if"ten farkı bu: karar kart çalışırken değil, derlerken verilir.
#if OZELLIK_PIR
    jsonMantik(F("motion"), sensor.hareketVar);
#else
    jsonBos(F("motion"));
#endif

    jsonMantik(F("door_open"), sensor.kapiAcik);

    // HC-SR04 mesafesi (cm). Yankı yoksa ya da sensör kapalıysa null.
#if OZELLIK_MESAFE
    if (sensor.mesafeCm >= 0) {
        jsonSayi(F("dist_cm"), sensor.mesafeCm);
    } else {
        jsonBos(F("dist_cm"));
    }
#else
    jsonBos(F("dist_cm"));
#endif

#if OZELLIK_MQ5
    jsonSayi(F("gas"), sensor.gaz);
#else
    jsonBos(F("gas"));
#endif

#if OZELLIK_LDR
    jsonSayi(F("light"), sensor.isik);
#else
    jsonBos(F("light"));
#endif

    jsonMantik(F("armed"), guvenlikModuAcik());

    // Aktif acil durumlar. Yangın varken gaz ayrıca listelenmez.
    jsonDiziBasla(F("alarms"));
    if (yanginAlarmi()) {
        jsonDiziElemani(F("fire"));
    }
    if (gazAlarmi() && !yanginAlarmi()) {
        jsonDiziElemani(F("gas"));
    }
    if (yakinAlarmi()) {
        jsonDiziElemani(F("near"));
    }
    jsonDiziBitir();

    jsonMantik(F("silenced"), susturuldu());
    jsonMantik(F("siren"), sirenAcik());

    // Şerit LED: "lamp" = beyaz ışık seviyesi (0..100), "rgb" = şu anki renk.
    // (Şerit takılı değilse OZELLIK_SERIT=0: değerler hep 0 olarak gider.)
    jsonSayi(F("lamp"), seritSeviye());
    jsonDiziBasla(F("rgb"));
    jsonDiziSayi(seritKirmizi());
    jsonDiziSayi(seritYesil());
    jsonDiziSayi(seritMavi());
    jsonDiziBitir();

    jsonMantik(F("warming"), isinmaSuruyor());
    jsonBitir();
}

void periyodikDurumGonder() {
    unsigned long simdi = millis();
    if (simdi - sonDurumZamani >= DURUM_ARALIK_MS) {
        sonDurumZamani = simdi;
        durumGonder();
    }
}


// ============================================================================
//  KOMUTLAR
// ============================================================================
//  Her komut fonksiyonu bir FlashMetin döndürür:
//    nullptr       -> başarılı
//    F("bad_arg")  -> hatalı alan
//    F("disabled") -> özellik derlemede kapalı

// {"cmd":"light","level":0..100}  veya  {"cmd":"light","on":true/false}
// level varsa o kullanılır (0 = kapalı). level yoksa ve on:true ise son sıfır
// olmayan seviye açılır (ilk açılışta 100). on:false ise 0 olur.
// İkisi de yoksa veya hatalıysa "bad_arg".
static FlashMetin isikKomutu(JsonObjectConst komut) {
#if OZELLIK_SERIT
    long seviye = 0;
    bool acik = false;
    AlanSonucu sSeviye = sayiAlaniOku(komut, F("level"), 0, 100, seviye);

    // PROTOKOL.md kuralı: "level" geçerliyse "on" hiç okunmaz (hatalı olsa bile
    // sorun değil). Yalnızca "level" yoksa "on" doğrulanır.
    if (sSeviye == ALAN_HATALI) {
        return F("bad_arg");
    }
    AlanSonucu sAcik = ALAN_YOK;
    if (sSeviye != ALAN_GECERLI) {
        sAcik = mantikAlaniOku(komut, F("on"), acik);
        if (sAcik == ALAN_HATALI) {
            return F("bad_arg");
        }
    }
    if (sSeviye == ALAN_GECERLI) {
        seritIsikAyarla((uint8_t)seviye);
    } else if (sAcik == ALAN_GECERLI) {
        if (acik) {
            seritSonSeviyeyiAc();
        } else {
            seritIsikAyarla(0);
        }
    } else {
        return F("bad_arg");     // ne level ne on gelmiş
    }
    return nullptr;
#else
    (void)komut;
    return F("disabled");
#endif
}

// {"cmd":"rgb","r":0..255,"g":0..255,"b":0..255}  (üçü de zorunlu)
static FlashMetin rgbKomutu(JsonObjectConst komut) {
#if OZELLIK_SERIT
    long k = 0;
    long y = 0;
    long m = 0;
    if (sayiAlaniOku(komut, F("r"), 0, 255, k) != ALAN_GECERLI ||
        sayiAlaniOku(komut, F("g"), 0, 255, y) != ALAN_GECERLI ||
        sayiAlaniOku(komut, F("b"), 0, 255, m) != ALAN_GECERLI) {
        return F("bad_arg");     // biri yok veya aralık dışı
    }
    seritRenkAyarla((uint8_t)k, (uint8_t)y, (uint8_t)m);
    return nullptr;
#else
    (void)komut;
    return F("disabled");
#endif
}

// {"cmd":"lcd","l1":"Hos geldin","l2":"Ahmet","sec":5}
// l1 ve l2'den en az biri olmalı (olmayan satır boş kalır). sec: 1..60, yoksa 10.
static FlashMetin lcdKomutu(JsonObjectConst komut) {
#if OZELLIK_LCD
    JsonVariantConst l1 = komut[F("l1")];
    JsonVariantConst l2 = komut[F("l2")];

    if (l1.isNull() && l2.isNull()) {
        return F("bad_arg");
    }
    if (!l1.isNull() && !l1.is<const char*>()) {
        return F("bad_arg");     // l1 var ama metin değil
    }
    if (!l2.isNull() && !l2.is<const char*>()) {
        return F("bad_arg");
    }

    long saniye = LCD_MESAJ_VARSAYILAN_SN;
    if (sayiAlaniOku(komut, F("sec"), 1, 60, saniye) == ALAN_HATALI) {
        return F("bad_arg");
    }

    const char* metin1 = "";
    const char* metin2 = "";
    if (!l1.isNull()) {
        metin1 = l1.as<const char*>();
    }
    if (!l2.isNull()) {
        metin2 = l2.as<const char*>();
    }
    // ekranMesajGoster metni kendi dizisine kopyalar (16 karakterde keser).
    // Bu önemli: "belge" fonksiyon bitince silinecek, metin1/metin2 onun
    // içini gösteriyor.
    ekranMesajGoster(metin1, metin2, (uint8_t)saniye);
    return nullptr;
#else
    (void)komut;
    return F("disabled");
#endif
}

// {"cmd":"config","gas":450,"fire_temp":40,"near_cm":30}
// Hepsi isteğe bağlı ama en az biri olmalı. Biri bile hatalıysa HİÇBİRİ
// uygulanmaz (yarım yamalak ayar olmasın).
static FlashMetin configKomutu(JsonObjectConst komut) {
    long gaz = 0;
    long yangin = 0;
    long yakin = 0;

    AlanSonucu sGaz      = sayiAlaniOku(komut, F("gas"),       0, 1023, gaz);
    AlanSonucu sYangin   = sayiAlaniOku(komut, F("fire_temp"), 0, 50,   yangin);
    AlanSonucu sYakin    = sayiAlaniOku(komut, F("near_cm"),   5, 200,  yakin);

    // 1) Hatalı alan var mı?
    if (sGaz == ALAN_HATALI || sYangin == ALAN_HATALI || sYakin == ALAN_HATALI) {
        return F("bad_arg");
    }
    // 2) Hiç alan yok mu?
    if (sGaz == ALAN_YOK && sYangin == ALAN_YOK && sYakin == ALAN_YOK) {
        return F("bad_arg");
    }
    // 3) Hepsi geçerli: gelenleri uygula. (int) dönüşümü güvenli, çünkü
    //    aralıkları yukarıda kontrol ettik (en fazla 1023).
    if (sGaz == ALAN_GECERLI)      { esik.gaz = (int)gaz; }
    if (sYangin == ALAN_GECERLI)   { esik.yanginSicaklik = (int)yangin; }
    if (sYakin == ALAN_GECERLI)    { esik.yakinCm = (int)yakin; }
    return nullptr;
}

// Tek satırlık bir komutu çözer, çalıştırır ve cevabını gönderir.
static void komutuIsle(char* metin) {
    // JsonDocument: çözülen JSON'un saklandığı yer. Fonksiyonun İÇİNDE
    // oluşturulduğu için fonksiyon bitince otomatik silinir ve kullandığı
    // RAM geri verilir. (ArduinoJson 7 bu belleği gerektikçe "heap" denen
    // serbest RAM alanından alır; bir komut için birkaç yüz bayt yeter.)
    JsonDocument belge;

    // ---- 1) JSON'u çöz ----
    DeserializationError hata = deserializeJson(belge, metin);
    // Çözülemediyse veya gelen şey bir nesne { } değilse (ör. [1,2] veya 5):
    // id'yi okuyamayız, 0 ile cevap veririz.
    if (hata || !belge.is<JsonObject>()) {
        ackGonder(0, F("parse"));
        return;
    }
    JsonObjectConst komut = belge.as<JsonObjectConst>();

    // ---- 2) id (isteğe bağlı, 1..65535). Yoksa/geçersizse 0. ----
    // unsigned int UNO'da 2 bayttır: 0..65535, tam olarak bu aralık.
    unsigned int id = 0;
    long idDegeri = 0;
    if (sayiAlaniOku(komut, F("id"), 1, 65535, idDegeri) == ALAN_GECERLI) {
        id = (unsigned int)idDegeri;
    }

    // ---- 3) cmd (zorunlu, metin) ----
    JsonVariantConst cmdAlani = komut[F("cmd")];
    if (!cmdAlani.is<const char*>()) {
        ackGonder(id, F("no_cmd"));
        return;
    }
    const char* ad = cmdAlani.as<const char*>();

    // ---- 4) Komutu çalıştır ----
    FlashMetin sonuc = nullptr;      // nullptr = şimdilik hata yok
    bool durumGonderilsin = false;   // ack'tan sonra "state" de gitsin mi?
    bool deger = false;

    if (adiBu(ad, PSTR("ping"))) {
        // Hiçbir şey yapma; yalnızca ack gider. ("Orada mısın?" sorusu)

    } else if (adiBu(ad, PSTR("status"))) {
        durumGonderilsin = true;

    } else if (adiBu(ad, PSTR("arm"))) {
        if (mantikAlaniOku(komut, F("on"), deger) == ALAN_GECERLI) {
            guvenlikModuAyarla(deger);
            durumGonderilsin = true;
        } else {
            sonuc = F("bad_arg");
        }

    } else if (adiBu(ad, PSTR("siren"))) {
        if (mantikAlaniOku(komut, F("on"), deger) == ALAN_GECERLI) {
            sirenAyarla(deger);
            durumGonderilsin = true;
        } else {
            sonuc = F("bad_arg");
        }

    } else if (adiBu(ad, PSTR("silence"))) {
        alarmiSustur();
        durumGonderilsin = true;

    } else if (adiBu(ad, PSTR("light"))) {
        sonuc = isikKomutu(komut);
        durumGonderilsin = true;     // yalnızca başarılıysa gönderilecek (aşağıya bak)

    } else if (adiBu(ad, PSTR("rgb"))) {
        sonuc = rgbKomutu(komut);
        durumGonderilsin = true;

    } else if (adiBu(ad, PSTR("all_off"))) {
#if OZELLIK_SERIT
        seritKapat();
#endif
        durumGonderilsin = true;

    } else if (adiBu(ad, PSTR("lcd"))) {
        sonuc = lcdKomutu(komut);    // durum alanlarını değiştirmez: yalnızca ack

    } else if (adiBu(ad, PSTR("config"))) {
        sonuc = configKomutu(komut); // eşikler "state"te yok: yalnızca ack

    } else {
        sonuc = F("unknown_cmd");    // bu kart bu komutu tanımıyor
    }

    // ---- 5) Cevap: önce ack, başarılıysa ve gerekiyorsa hemen ardından state ----
    ackGonder(id, sonuc);
    if (sonuc == nullptr && durumGonderilsin) {
        durumGonder();
    }
}


// ============================================================================
//  SATIR OKUMA
// ============================================================================

void komutlariOku() {
    // Serial.available(): tamponda okunmayı bekleyen kaç bayt var?
    // while (koşul) { ... }: Koşul doğru olduğu SÜRECE süslü parantezin
    // içini tekrar tekrar çalıştırır (döngü). Burada: "tamponda bayt
    // kaldıkça bir bayt al ve işle". Tampon boşalınca döngü biter.
    while (Serial.available() > 0) {
        // Serial.read(): tampondan BİR bayt al.
        char c = (char)Serial.read();

        // '\r' (satır başı, CR) karakterini yok say. Windows bazen satır
        // sonuna "\r\n" koyar; biz yalnızca '\n'e bakıyoruz.
        if (c == '\r') {
            continue;   // continue: döngünün başına dön, sıradaki bayta geç
        }

        // ---- Satır bitti ----
        if (c == '\n') {
            if (satirCokUzun) {
                ackGonder(0, F("too_long"));
            } else if (satirUzunluk > 0) {
                satir[satirUzunluk] = '\0';   // metnin sonunu işaretle
                komutuIsle(satir);
            }
            // (Boş satırlar sessizce yok sayılır.)

            // Bir sonraki satır için sıfırla.
            satirUzunluk = 0;
            satirCokUzun = false;

            // Bir turda en fazla BİR komut işle; alarm, sensörler ve ekran
            // da sıra alsın. Tamponda kalan baytlar bir sonraki turda okunur.
            return;
        }

        // ---- Satırın ortası ----
        if (satirCokUzun) {
            continue;   // zaten çok uzun: satır sonuna kadar her şeyi at
        }
        if (satirUzunluk < SATIR_MAX) {
            satir[satirUzunluk] = c;
            satirUzunluk++;        // ++ : değişkeni bir artır (satirUzunluk = satirUzunluk + 1)
        } else {
            satirCokUzun = true;   // 161. karakter geldi: bu satır geçersiz
        }
    }
}
