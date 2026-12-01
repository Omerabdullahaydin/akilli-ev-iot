// ============================================================================
//  rfid.cpp  —  RC522 RFID okuyucunun kodu
// ============================================================================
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
//  Okuma sırası: rfid.h -> BU DOSYA -> seri_protokol.cpp'ye geri dön
// ============================================================================

#include "rfid.h"
#include "config.h"
#include "json_yazici.h"   // "rfid" olayı için

#if OZELLIK_RFID
#include <SPI.h>
#include <MFRC522.h>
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

void rfidBaslat() {
#if OZELLIK_RFID
    SPI.begin();
    rfid.PCD_Init();
    // Okuyucunun sürüm kaydını oku. Takılı değilse SPI hattı 0x00 veya 0xFF
    // döndürür; o zaman RFID'yi hiç yoklamayız (her seferinde boşuna
    // beklemeyelim).
    byte surum = rfid.PCD_ReadRegister(MFRC522::VersionReg);
    rfidBulundu = (surum != 0x00 && surum != 0xFF);
#endif
}

void rfidGuncelle() {
    unsigned long simdi = millis();

#if OZELLIK_RFID
    rfidYokla(simdi);
#else
    (void)simdi;   // RFID kapalıyken "simdi kullanılmadı" uyarısını önler
#endif
}
