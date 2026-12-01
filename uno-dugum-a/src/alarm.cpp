// ============================================================================
//  alarm.cpp  —  Acil durum kuralları ve buzzer ritimleri
// ============================================================================
//
//  KURALLAR (PROTOKOL.md "Yerel acil durum kuralları" tablosu)
//  ------------------------------------------------------------
//  | Alarm | Başlar                                   | Biter                                 |
//  |-------|------------------------------------------|---------------------------------------|
//  | fire  | gaz >= gaz eşiği VE sıcaklık >= fire_temp | bu koşul 5 sn boyunca sağlanmazsa     |
//  |       | (ısınma bitmiş olmalı)                    |                                       |
//  | gas   | gaz >= gaz eşiği (ısınma bitmiş olmalı)   | gaz < eşik-50 durumu 5 sn sürerse     |
//  | near  | HC-SR04 mesafesi <= yakınlık eşiği (25 cm) | mesafe > eşik+5 cm (ya da yankı yok) 5 sn sürerse |
//
//  BUZZER:
//   - Susturulmamış bir acil durum varsa kesik kesik öter:
//       fire, gas veya near -> her 180 ms'de yüksek (1800 Hz) / alçak (1200 Hz) ses
//   - Yoksa ve "siren" açıksa sürekli öter.
//   - Ses tone() ile çalınır (donanım ekibinin kodundaki gibi).
//   - Acil durum ritmi sirenden ÖNCELİKLİDİR.
//
//  SUSTURMA ("silence" komutu ya da D6'daki sustur butonu):
//   - Buzzer SUSTURMA_MS (5 dk) susar, siren de kapanır.
//   - 5 dk dolunca tehlike hâlâ sürüyorsa buzzer tekrar öter.
//   - Bu sırada YENİ bir alarm başlarsa (ör. gaz varken yangın da başladı)
//     susturma hemen iptal olur: yeni tehlike mutlaka duyulmalı.
//
//  YANGIN VE GAZ BİRLİKTE:
//   Gaz alarmı kendi kuralına göre bağımsız olarak takip edilir; "gas"
//   olayları da kendi başlangıç/bitişinde gönderilir. Ama yangın varken
//   "state" mesajındaki "alarms" listesinde yalnızca "fire" görünür
//   (yangın zaten gazı içeriyor). Bu ayrım seri_protokol.cpp'de yapılır.
//
//  Okuma sırası: alarm.h -> BU DOSYA -> ekran.h
// ============================================================================

#include "alarm.h"
#include "config.h"
#include "sensorler.h"     // sensor.gaz, sensor.sicaklik, esik.gaz ...
#include "json_yazici.h"   // "alarm" olayını göndermek için
#include "ekran.h"         // alarm başlayınca/bitince LCD hemen yenilensin


// ============================================================================
//  Bir acil durumun (fire / gas) hafızası
// ============================================================================
//  İki alarmın da takip edilmesi gereken bilgileri aynı: aktif mi, bitiş
//  süresi saymaya başladı mı, ne zaman başladı. Bunu bir struct'ta topladık
//  ve aynı struct'tan iki tane oluşturduk.
struct AcilDurum {
    bool aktif;                    // alarm şu an çalıyor mu
    bool bitisSayiyor;             // "bitiş koşulu" sağlanıyor ve 5 sn sayılıyor mu
    unsigned long bitisBaslangic;  // bitiş koşulunun sağlanmaya başladığı an
};

// = {false, false, 0}: alanlara sırayla başlangıç değeri ver.
static AcilDurum yangin = {false, false, 0};
static AcilDurum gaz    = {false, false, 0};
static AcilDurum yakin  = {false, false, 0};   // HC-SR04: cisim çok yakın

// Laptopun kontrol ettiği durumlar
static bool guvenlikModu = false;     // "armed"
static bool siren        = false;     // "siren"

// Susturma
static bool susturmaAktif = false;
static unsigned long susturmaBaslangic = 0;

// ---------------------------------------------------------------------------
//  enum (numaralandırma) — hatırlatma (ilk kez seri_protokol.cpp'de anlatıldı)
// ---------------------------------------------------------------------------
//  Birkaç seçenekten yalnızca biri olabilen bir durum için okunaklı adlar
//  tanımlar. Arka planda bunlar 0, 1, 2, 3 sayılarıdır ama kodda
//  "BUZZER_SUREKLI" yazmak "2" yazmaktan çok daha anlaşılırdır.
//  Buzzer her an bu üç moddan TAM OLARAK BİRİNDEDİR; buzzerGuncelle()
//  hangi modda olması gerektiğine bakıp gerekirse moda geçer. Bu da küçük
//  bir "durum makinesi"dir (aşağıda, acilDurumuGuncelle()'nin üstünde
//  anlatılıyor).
enum BuzzerModu {
    BUZZER_SESSIZ,        // hiç ötme
    BUZZER_SUREKLI,       // siren: kesintisiz öt
    BUZZER_HIZLI_KESIK    // alarm: 180 ms'de bir yüksek/alçak ses
};

static BuzzerModu buzzerModu = BUZZER_SESSIZ;
static bool buzzerOtuyor = false;              // kesik ritimde şu an "öt" fazında mıyız
static unsigned long buzzerSonDegisim = 0;     // ritimde son aç/kapa anı


// ============================================================================
//  YARDIMCI FONKSİYONLAR
// ============================================================================

// Buzzer'ı çalar ya da susturur. tone(pin, frekans) pine o frekansta kare
// dalga üretir (arka planda, bir zamanlayıcı ile); noTone() durdurur.
// hz = 0 ise susar.
static void buzzerNota(unsigned int hz) {
    if (hz > 0) {
        tone(PIN_BUZZER, hz);
    } else {
        noTone(PIN_BUZZER);
        digitalWrite(PIN_BUZZER, LOW);
    }
}

// Eski ad: otsun = true -> yüksek ses, false -> sessiz.
static void buzzerYaz(bool otsun) {
    buzzerNota(otsun ? BUZZER_YUKSEK_HZ : 0);
}

// "alarm" olayını laptopa gönderir:  {"type":"event","name":"alarm","kind":"gas","on":true}
static void alarmOlayiGonder(FlashMetin tur, bool acik) {
    olayBasla(F("alarm"));
    jsonMetin(F("kind"), tur);
    jsonMantik(F("on"), acik);
    jsonBitir();
}

// ---------------------------------------------------------------------------
//  "DURUM MAKİNESİ" (state machine) NEDİR?
// ---------------------------------------------------------------------------
//  Bir şeyin her an belli sayıda "hâl"den yalnızca BİRİNDE olduğu ve bu
//  hâller arasında belli kurallarla geçtiği programlama kalıbıdır. Trafik
//  lambası iyi bir örnektir: kırmızı -> yeşil -> sarı -> kırmızı...
//  Her loop turunda "şu an hangi hâldeyim, geçiş koşulu sağlandı mı?" diye
//  bakarız; delay() ile beklemeyiz.
//
//  Her acil durum (yangin / gaz) şu ÜÇ hâlden birindedir. Hâli, struct'ın
//  iki alanı (aktif, bitisSayiyor) birlikte belirler:
//
//    [KAPALI]             aktif = false
//        | başlama koşulu sağlandı -> "alarm on:true" olayı gönder
//        v
//    [AÇIK]               aktif = true,  bitisSayiyor = false
//        | bitiş koşulu sağlanmaya başladı -> kronometreyi başlat
//        v
//    [AÇIK, BİTİŞ SAYIYOR] aktif = true, bitisSayiyor = true
//        | - bitiş koşulu bozuldu (değer yine yükseldi) -> [AÇIK]'a geri dön
//        | - bitiş koşulu 5 sn kesintisiz sürdü -> "alarm on:false" olayı
//        v
//    [KAPALI]
//
//  Neden böyle? Alarm, değer eşiğin altına bir an düştü diye hemen bitmesin;
//  ancak tehlike 5 saniye boyunca gerçekten ortadan kalkınca bitsin. Hangi
//  hâlde olduğumuzu hatırladığımız için bu kuralı delay() kullanmadan,
//  her turda birkaç satırla uygulayabiliyoruz.
//
// ---------------------------------------------------------------------------
//  Tek bir acil durumu kurallara göre güncelleyen ORTAK fonksiyon
// ---------------------------------------------------------------------------
//  İki alarm da aynı mantıkla çalışır; kodu iki kez yazmak yerine bir kez
//  yazıp iki kez çağırıyoruz.
//
//  Parametreler:
//    d            : güncellenecek alarm (yangin veya gaz)
//    baslamaKosulu: alarmın BAŞLAMASI için gereken koşul şu an sağlanıyor mu
//    bitisKosulu  : alarmın BİTMESİ için gereken koşul şu an sağlanıyor mu
//    tur          : olay mesajında yazacak ad: "fire", "gas"
//    simdi        : şu anki zaman (millis)
//
//  "AcilDurum& d" içindeki & işareti "referans" demektir: fonksiyona
//  struct'ın bir KOPYASI değil KENDİSİ verilir. Fonksiyon d.aktif'i
//  değiştirince asıl "gaz" değişkeni değişir. (& olmasaydı kopya değişir,
//  asıl değişken etkilenmezdi.)
static void acilDurumuGuncelle(AcilDurum& d, bool baslamaKosulu, bool bitisKosulu,
                               FlashMetin tur, unsigned long simdi) {
    if (!d.aktif) {
        // ---- Alarm şu an KAPALI: başlamalı mı? ----
        if (baslamaKosulu) {
            d.aktif = true;
            d.bitisSayiyor = false;
            alarmOlayiGonder(tur, true);
            // Yeni bir tehlike başladı: önceki susturma geçersiz, buzzer
            // hemen ötsün. (Güvenlik: yeni tehlike asla sessiz kalmamalı.)
            susturmaAktif = false;
            ekranYenile();
        }
    } else {
        // ---- Alarm şu an AÇIK: bitmeli mi? ----
        if (bitisKosulu) {
            if (!d.bitisSayiyor) {
                // Bitiş koşulu ŞİMDİ sağlanmaya başladı: kronometreyi başlat.
                d.bitisSayiyor = true;
                d.bitisBaslangic = simdi;
            } else if (simdi - d.bitisBaslangic >= ALARM_BITIS_MS) {
                // 5 saniyedir kesintisiz sağlanıyor: alarm gerçekten bitti.
                d.aktif = false;
                d.bitisSayiyor = false;
                alarmOlayiGonder(tur, false);
                ekranYenile();
            }
        } else {
            // Değer yine tehlikeli bölgeye girdi: kronometreyi sıfırla.
            d.bitisSayiyor = false;
        }
    }
}

// ---------------------------------------------------------------------------
//  Buzzer'ı o anki duruma göre öttürür (her turda çağrılır)
// ---------------------------------------------------------------------------
static void buzzerGuncelle(unsigned long simdi) {
    // 1) Hangi modda olmalıyız? (Öncelik sırası yukarıdan aşağıya.)
    BuzzerModu istenen;
    bool alarmVar = yangin.aktif || gaz.aktif || yakin.aktif;               // || = "veya"

    if (alarmVar && !susturmaAktif) {                        // && = "ve"
        istenen = BUZZER_HIZLI_KESIK;
    } else if (siren) {
        istenen = BUZZER_SUREKLI;
    } else {
        istenen = BUZZER_SESSIZ;
    }

    // 2) Mod değiştiyse: yeni moda "öterek" başla.
    if (istenen != buzzerModu) {
        buzzerModu = istenen;
        buzzerSonDegisim = simdi;
        buzzerOtuyor = (istenen != BUZZER_SESSIZ);
        buzzerYaz(buzzerOtuyor);
        return;
    }

    // 3) Kesik modlarda yarım periyot dolunca aç/kapa değiştir.
    //    (delay() kullanmadan, millis() ile ritim tutuyoruz.)
    if (buzzerModu == BUZZER_HIZLI_KESIK) {
        if (simdi - buzzerSonDegisim >= BUZZER_HIZLI_MS) {
            buzzerSonDegisim = simdi;
            buzzerOtuyor = !buzzerOtuyor;   // yüksek ses <-> alçak ses (kesik ritimde susmaz)
            buzzerNota(buzzerOtuyor ? BUZZER_YUKSEK_HZ : BUZZER_ALCAK_HZ);
        }
    }
}


// ============================================================================
//  DIŞARIYA AÇIK FONKSİYONLAR
// ============================================================================

void alarmBaslat() {
    pinMode(PIN_BUZZER, OUTPUT);
    buzzerYaz(false);   // açılışta buzzer kesinlikle sussun
    pinMode(PIN_SUSTUR, INPUT_PULLUP);   // buton basılınca LOW okunur
}

// Sustur butonu: basıldığı an (bırakılıp tekrar basılınca yine) alarmı
// susturur. Debounce: ham değer SUSTUR_DEBOUNCE_MS boyunca aynı kalırsa kabul edilir.
static bool susturSonHam = false;
static bool susturKararli = false;
static unsigned long susturSonDegisim = 0;

static void susturButonuKontrol(unsigned long simdi) {
    bool ham = (digitalRead(PIN_SUSTUR) == LOW);
    if (ham != susturSonHam) {
        susturSonHam = ham;
        susturSonDegisim = simdi;
    } else if (ham != susturKararli && simdi - susturSonDegisim >= SUSTUR_DEBOUNCE_MS) {
        susturKararli = ham;
        if (ham) {
            alarmiSustur();   // yalnızca basma anında
        }
    }
}

void alarmGuncelle() {
    unsigned long simdi = millis();
    bool isiniyor = isinmaSuruyor();

    // ---- Koşulları hesapla ----
    // MQ-5 takılı değilse (OZELLIK_MQ5 = 0) veya ısınıyorsa gaz ölçümüne
    // güvenmiyoruz: gaz ve yangın alarmı başlayamaz.
    bool gazOlcumuGuvenilir = OZELLIK_MQ5 && !isiniyor;

    bool gazYuksek = gazOlcumuGuvenilir && sensor.gaz >= esik.gaz;
    bool gazDustu  = sensor.gaz < esik.gaz - ALARM_HISTEREZIS;

    // Yangın için sıcaklığın da ölçülebiliyor olması gerekir (DHT null değil).
    bool yanginKosulu = gazYuksek && sensor.dhtGecerli &&
                        sensor.sicaklik >= esik.yanginSicaklik;

    // ---- İki alarmı kurallarına göre güncelle ----
    // Yangının bitişinde histerezis yok: "koşul sağlanmıyorsa" yeterli.
    acilDurumuGuncelle(yangin, yanginKosulu, !yanginKosulu, F("fire"),  simdi);
    acilDurumuGuncelle(gaz,    gazYuksek,    gazDustu,      F("gas"),   simdi);

#if OZELLIK_MESAFE
    bool cokYakin = sensor.mesafeCm >= 0 && sensor.mesafeCm <= esik.yakinCm;
    bool uzaklasti = sensor.mesafeCm < 0 || sensor.mesafeCm > esik.yakinCm + MESAFE_PAYI_CM;
    acilDurumuGuncelle(yakin, cokYakin, uzaklasti, F("near"), simdi);
#endif

    susturButonuKontrol(simdi);

    // ---- Susturma süresi doldu mu? ----
    if (susturmaAktif && simdi - susturmaBaslangic >= SUSTURMA_MS) {
        susturmaAktif = false;   // tehlike sürüyorsa buzzer aşağıda tekrar öter
        ekranYenile();
    }

    // ---- Buzzer ----
    buzzerGuncelle(simdi);
}

void guvenlikModuAyarla(bool acik) {
    guvenlikModu = acik;
}

void sirenAyarla(bool acik) {
    siren = acik;
}

void alarmiSustur() {
    susturmaAktif = true;
    susturmaBaslangic = millis();
    siren = false;
    ekranYenile();
}

bool guvenlikModuAcik() { return guvenlikModu; }
bool sirenAcik()        { return siren; }
bool susturuldu()       { return susturmaAktif; }
bool yanginAlarmi()     { return yangin.aktif; }
bool gazAlarmi()        { return gaz.aktif; }
bool yakinAlarmi()      { return yakin.aktif; }

bool herhangiAlarmVar() {
    return yangin.aktif || gaz.aktif || yakin.aktif;
}

unsigned long susturmaKalanDakika() {
    if (!susturmaAktif) {
        return 0;
    }
    unsigned long gecen = millis() - susturmaBaslangic;
    if (gecen >= SUSTURMA_MS) {
        return 0;
    }
    // Yukarı yuvarla: 4 dk 10 sn kaldıysa "5" göster.
    return (SUSTURMA_MS - gecen + 59999UL) / 60000UL;
}
