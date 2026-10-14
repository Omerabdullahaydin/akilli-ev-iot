// ============================================================================
//  kilit_rfid.cpp  —  Servo kilit ve RC522 RFID okuyucunun kodu
// ============================================================================
//
//  SERVO NASIL ÇALIŞIR? (ve PWM nedir?)
//  ------------------------------------
//  PWM (Pulse Width Modulation = darbe genişlik modülasyonu): Bir pini çok
//  hızlı şekilde açıp kapatarak "ne kadar süre açık kaldığı" ile bilgi
//  taşımaktır. Arduino'da analogWrite() bununla LED parlaklığı/motor hızı
//  ayarlar. Servo da benzer bir sinyal ister: her 20 ms'de bir gelen kısa
//  bir darbe; darbenin uzunluğu açıyı belirler. Servo kütüphanesinde darbe
//  ~0,5 ms ise servo 0°'ye, ~1,5 ms ise 90°'ye, ~2,4 ms ise 180°'ye gider. Servo kütüphanesi bu darbeleri arka planda,
//  UNO'nun Timer1 adlı zamanlayıcısıyla üretir. (Bu yüzden Servo
//  kütüphanesi varken D9 ve D10'da analogWrite çalışmaz; biz orada
//  zaten PWM kullanmıyoruz, RFID için dijital pin olarak kullanıyoruz.)
//
//  NEDEN 700 ms SONRA "detach" (bırakma) YAPIYORUZ?
//  -----------------------------------------------
//  attach() ile servo sinyali başlar; servo konumunu ZORLA korur ve sürekli
//  akım çeker. Ayrıca DHT okuması gibi işler kesmeleri kısa süre kapatınca
//  darbe uzunluğu bozulur ve servo "tıkırdar/titrer". SG90 90°'lik dönüşü
//  ~0,2-0,3 sn'de tamamlar; biz güvenli olsun diye 700 ms bekleyip detach()
//  ile sinyali kesiyoruz. SG90'ın dişlileri
//  yük yokken konumunu zaten korur. Sonuç: daha az akım, titreme yok.
//
//  RFID (RC522) NASIL ÇALIŞIR?
//  ---------------------------
//  RC522 13,56 MHz'lik bir radyo alanı oluşturur. Kart yaklaşınca bu
//  alandan enerji alır ve kendi kimlik numarasını (UID, 4-10 bayt) söyler.
//  Arduino, RC522 ile SPI hattı üzerinden konuşur (D11 MOSI, D12 MISO,
//  D13 SCK, D10 SS). SPI, I2C'den hızlı bir başka kablolu haberleşme yoludur.
//  !! RC522 3.3V ile beslenir. 5V pinine bağlarsan BOZULUR. !!
//
//  ENGELLEME: Önde kart yokken her yoklama yaklaşık 25 ms sürer (RC522
//  kartın cevabını bu kadar bekler). Bu yüzden her turda değil 150 ms'de
//  bir yokluyoruz.
//
//  Okuma sırası: kilit_rfid.h -> BU DOSYA -> seri_protokol.cpp'ye geri dön
// ============================================================================

#include "kilit_rfid.h"
#include "config.h"
#include "json_yazici.h"   // "rfid" olayı için

#if OZELLIK_SERVO
#include <Servo.h>
#endif

#if OZELLIK_RFID
#include <SPI.h>
#include <MFRC522.h>
#endif


// ============================================================================
//  SERVO DEĞİŞKENLERİ
// ============================================================================
static bool kilitAcikMi = false;   // son istenen konum ("lock_open")

#if OZELLIK_SERVO
static Servo kilitServo;                  // servo nesnesi
static bool servoBagli = false;           // şu an attach edilmiş mi
static unsigned long servoBaglanmaZamani = 0;
#endif


// ============================================================================
//  RFID DEĞİŞKENLERİ
// ============================================================================
#if OZELLIK_RFID
// RFID nesnesi: hangi pin SS (çip seçme), hangi pin RST (sıfırlama).
static MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);
static bool rfidBulundu = false;          // açılışta okuyucu cevap verdi mi
static unsigned long sonYoklama = 0;

// En son GÖNDERİLEN kart: aynı kart 2 sn içinde tekrar gönderilmesin diye.
// En uzun UID 10 bayttır -> 20 onaltılık karakter + '\0' = 21.
static char sonUid[21] = "";
static unsigned long sonUidZamani = 0;


// 0..15 arası bir sayıyı onaltılık (hex) karaktere çevirir: 10 -> 'A'.
// Onaltılık sayı sistemi: 0-9 ve A-F harfleri; 1 bayt = 2 hex karakter.
static char hexKarakter(uint8_t deger) {
    if (deger < 10) {
        return '0' + deger;          // '0' karakterinin üstüne ekle: '0'..'9'
    }
    return 'A' + (deger - 10);       // 'A'..'F'
}

// Kartın UID baytlarını "DEADBEEF" gibi büyük harfli hex metne çevirir.
static void uidMetneCevir(char* hedef) {
    uint8_t konum = 0;
    for (uint8_t i = 0; i < rfid.uid.size; i++) {   // for: her bayt için bir kez
        uint8_t bayt = rfid.uid.uidByte[i];
        hedef[konum]     = hexKarakter(bayt >> 4);    // >> 4: üst 4 biti al
        hedef[konum + 1] = hexKarakter(bayt & 0x0F);  // & 0x0F: alt 4 biti al
        konum += 2;
    }
    hedef[konum] = '\0';
}

// Okuyucuyu yoklar; yeni kart varsa "rfid" olayı gönderir.
static void rfidYokla(unsigned long simdi) {
    if (!rfidBulundu) {
        return;
    }
    if (simdi - sonYoklama < RFID_ARALIK_MS) {
        return;
    }
    sonYoklama = simdi;

    // 1) Alanda YENİ bir kart var mı? 2) Varsa numarasını okuyabildik mi?
    if (!rfid.PICC_IsNewCardPresent()) {
        return;
    }
    if (!rfid.PICC_ReadCardSerial()) {
        return;
    }

    char uid[21];
    uidMetneCevir(uid);

    // Kartı "uyut" (HaltA): okuyucunun üstünde durmaya devam etse bile
    // kaldırılıp tekrar yaklaştırılana kadar bir daha cevap vermez.
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();

    // Aynı kart 2 sn içinde tekrar okutulduysa gönderme.
    bool ayniKart = (strcmp(uid, sonUid) == 0);
    if (ayniKart && simdi - sonUidZamani < RFID_TEKRAR_MS) {
        return;
    }

    olayBasla(F("rfid"));
    jsonMetinRam(F("uid"), uid);
    jsonBitir();

    strcpy(sonUid, uid);
    sonUidZamani = simdi;
}
#endif  // OZELLIK_RFID


// ============================================================================
//  DIŞARIYA AÇIK FONKSİYONLAR
// ============================================================================

void kilitRfidBaslat() {
#if OZELLIK_RFID
    SPI.begin();
    rfid.PCD_Init();
    // Okuyucunun sürüm kaydını oku. Takılı değilse SPI hattı 0x00 veya 0xFF
    // döndürür; o zaman RFID'yi hiç yoklamayız (her seferinde boşuna
    // beklemeyelim).
    byte surum = rfid.PCD_ReadRegister(MFRC522::VersionReg);
    rfidBulundu = (surum != 0x00 && surum != 0xFF);
#endif

    // Servo açılışta "kapalı" konuma gitsin ki gerçek konum ile
    // "lock_open":false bilgisi birbirini tutsun.
    kilidiAyarla(false);
}

void kilitRfidGuncelle() {
    unsigned long simdi = millis();

#if OZELLIK_SERVO
    // Servo bağlı ve 700 ms geçtiyse bırak.
    if (servoBagli && simdi - servoBaglanmaZamani >= SERVO_BIRAKMA_MS) {
        kilitServo.detach();
        // detach() darbenin ORTASINA denk gelirse sinyal pini HIGH (5V)
        // kalabilir. Neden? Servo kütüphanesi darbeyi arka planda (kesmeyle)
        // önce HIGH yapıp sonra LOW'a çeker; detach() ise yalnızca "bu kanal
        // artık pasif" diye işaretler ve pasif kanalın pinine bir daha
        // dokunmaz. Pin HIGH'ta kalırsa servo bozuk sinyal alır, titreyebilir
        // veya bir uca doğru gidebilir. Garantiye almak için pini biz LOW
        // yapıyoruz. (Bir sonraki attach() pini yine kendisi yönetir.)
        digitalWrite(PIN_SERVO, LOW);
        servoBagli = false;
    }
#endif

#if OZELLIK_RFID
    rfidYokla(simdi);
#else
    (void)simdi;   // RFID kapalıyken "simdi kullanılmadı" uyarısını önler
#endif
}

void kilidiAyarla(bool acik) {
#if OZELLIK_SERVO
    kilitAcikMi = acik;

    int aci = KILIT_KAPALI_ACI;
    if (acik) {
        aci = KILIT_ACIK_ACI;
    }

    // Önce açıyı yaz, SONRA attach et. Servo kütüphanesi write() ile
    // verilen değeri saklar; attach() sinyali bu değerle başlatır. Ters
    // sırada yapsaydık servo bir an kütüphanenin varsayılanı olan 90°
    // sinyalini alıp gereksiz yere oynayabilirdi.
    kilitServo.write(aci);
    if (!servoBagli) {
        kilitServo.attach(PIN_SERVO);
        servoBagli = true;
    }
    // 700 ms'lik süreyi (yeniden) başlat. Servo hareket ederken yeni komut
    // gelirse süre uzar; detach ancak son hareketten 700 ms sonra olur.
    servoBaglanmaZamani = millis();
#else
    (void)acik;   // servo kapalı: hiçbir şey yapma
#endif
}

bool kilitAcik() {
    return kilitAcikMi;
}
