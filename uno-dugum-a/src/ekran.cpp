// ============================================================================
//  ekran.cpp  —  16x2 LCD ekranı yöneten kod
// ============================================================================
//
//  I2C NEDİR?
//  ----------
//  LCD normalde 16 kablo ister. Arkasındaki küçük "I2C sırt kartı"
//  (PCF8574 entegresi) sayesinde yalnızca 4 kablo yeter: VCC, GND,
//  SDA (veri, A4) ve SCL (saat, A5). I2C hattına birden fazla cihaz
//  bağlanabilir; her birinin bir ADRESİ vardır (bizim LCD: 0x27 veya 0x3F).
//  Wire kütüphanesi I2C konuşmasını, LiquidCrystal_I2C kütüphanesi de LCD
//  komutlarını bizim yerimize halleder.
//
//  C'DE METİN (char dizisi)
//  ------------------------
//  "char satir[17];" 17 karakterlik bir kutu dizisi demektir. C'de metinler
//  böyle saklanır ve metnin bittiği yere '\0' (sıfır karakteri) konur.
//  16 karakterlik bir LCD satırı için 16 + 1 ('\0' için) = 17 kutu gerekir.
//  Kullandığımız hazır fonksiyonlar:
//    strcpy(hedef, kaynak) : metni kopyala
//    strcmp(a, b)          : iki metni karşılaştır; aynıysa 0 döner
//    strlen(m)             : metnin uzunluğu
//    snprintf(hedef, boyut, "kalıp", değerler...): kalıba göre metin üret,
//         ör. "Gaz%d" + 45 -> "Gaz45". En fazla "boyut" kadar yazar,
//         taşmaz (taşan kısmı keser).
//  Sonunda _P olanlar (strcpy_P, snprintf_P) aynı işi yapar ama kalıp
//  metni PSTR("...") ile Flash'ta tutulur, RAM harcamaz. (PSTR, F()'nin
//  bu tür C fonksiyonları için olan kardeşidir.)
//
//  NEDEN "YALNIZCA DEĞİŞTİYSE" YAZIYORUZ?
//  --------------------------------------
//  I2C yavaştır: 16 karakteri LCD'ye yazmak ~20 ms sürer ve bu sırada kart
//  başka iş yapamaz. Ayrıca her seferinde silip yazmak ekranı titretir.
//  Bu yüzden ekranda şu an ne yazdığını hafızada tutuyoruz (ekrandaki1/2)
//  ve yalnızca DEĞİŞEN satırı yeniden yazıyoruz.
//
//  Okuma sırası: ekran.h -> BU DOSYA -> rfid.h
// ============================================================================

#include "ekran.h"
#include "config.h"
#include "sensorler.h"   // sıcaklık, kapı, ısınma
#include "alarm.h"       // alarm türü, susturma, güvenlik modu

// OZELLIK_LCD = 0 ise aşağıdaki her şey (#if ile #endif arası) derlenmez.
#if OZELLIK_LCD

#include <Wire.h>
#include <LiquidCrystal_I2C.h>

#define LCD_SUTUN 16
#define LCD_SATIR 2

// LCD nesnesi: adres, sütun sayısı, satır sayısı.
static LiquidCrystal_I2C lcd(LCD_ADRES, LCD_SUTUN, LCD_SATIR);

// Açılışta LCD I2C hattında cevap verdi mi? Vermediyse (takılı değilse /
// adres yanlışsa) hiç yazmaya çalışmayız; zaman kaybetmeyiz.
static bool lcdBulundu = false;

// Ekranda ŞU AN yazan metin (gereksiz yeniden yazmayı önlemek için).
static char ekrandaki1[LCD_SUTUN + 1];
static char ekrandaki2[LCD_SUTUN + 1];

// "lcd" komutuyla gelen geçici mesaj
static char mesaj1[LCD_SUTUN + 1];
static char mesaj2[LCD_SUTUN + 1];
static bool mesajVar = false;
static unsigned long mesajBaslangic = 0;
static unsigned long mesajSuresiMs  = 0;

// Yenileme zamanlaması
static unsigned long sonYenileme = 0;
static bool hemenYenile = false;


// ============================================================================
//  YARDIMCI FONKSİYONLAR
// ============================================================================

// Satırı 16 karaktere kadar boşlukla doldurur. Neden? "Sic 24.0C" yazan bir
// satırın üstüne "Sic 5.0C" yazarsak eski metnin son harfi ekranda kalır.
// Boşluklar eski harfleri siler.
// "char* satir": işaretçi; fonksiyon metnin KENDİSİNİ (kopyasını değil) değiştirir.
static void bosluklaTamamla(char* satir) {
    uint8_t uzunluk = strlen(satir);
    while (uzunluk < LCD_SUTUN) {      // while: koşul doğru olduğu sürece tekrarla
        satir[uzunluk] = ' ';
        uzunluk++;                     // ++ : bir artır
    }
    satir[LCD_SUTUN] = '\0';
}

// Laptoptan gelen metni en fazla 16 karakter olacak şekilde kopyalar.
// LCD'nin gösteremeyeceği karakterleri '?' yapar.
static void guvenliKopyala(char* hedef, const char* kaynak) {
    uint8_t i = 0;
    while (i < LCD_SUTUN && kaynak[i] != '\0') {
        char c = kaynak[i];
        // Yazdırılabilir ASCII karakterler 32 (boşluk) ile 126 (~) arasıdır.
        // UNO'da "char" işaretlidir: Türkçe harflerin UTF-8 baytları (128+)
        // burada negatif görünür, yani "c < 32" koşuluna takılır.
        if (c < 32 || c > 126) {
            c = '?';
        }
        hedef[i] = c;
        i++;
    }
    hedef[i] = '\0';
}

// Bir satırı, ekrandakinden farklıysa LCD'ye yazar.
static void satirYaz(uint8_t satirNo, char* yeni, char* ekrandaki) {
    bosluklaTamamla(yeni);
    if (strcmp(yeni, ekrandaki) == 0) {
        return;   // aynı metin zaten ekranda, I2C'yi boşuna meşgul etme
    }
    lcd.setCursor(0, satirNo);   // imleci satırın başına götür (sütun 0)
    lcd.print(yeni);
    strcpy(ekrandaki, yeni);     // artık ekranda bu yazıyor
}

// Sıcaklığı "24.0" gibi metne çevirir.
// AVR'nin snprintf'i ondalıklı sayı (%f) YAZAMAZ; bu yüzden dtostrf kullanılır:
// dtostrf(sayı, en az genişlik, virgülden sonra basamak, hedef)
static void sicaklikMetni(char* hedef) {
    dtostrf(sensor.sicaklik, 4, 1, hedef);
}

// ---- 1) Alarm ekranı ----
static void alarmEkraniHazirla(char* s1, char* s2) {
    char sic[8];
    // Öncelik: yangın > gaz > yakınlık
    if (yanginAlarmi()) {
        strcpy_P(s1, PSTR("!! YANGIN !!"));
        sicaklikMetni(sic);
        snprintf_P(s2, LCD_SUTUN + 1, PSTR("Gaz:%d  %sC"), sensor.gaz, sic);
    } else if (gazAlarmi()) {
        strcpy_P(s1, PSTR("!! GAZ KACAGI !!"));
        snprintf_P(s2, LCD_SUTUN + 1, PSTR("Gaz degeri: %d"), sensor.gaz);
    } else {
        strcpy_P(s1, PSTR("!! COK YAKIN !!"));
        if (sensor.mesafeCm >= 0) {
            snprintf_P(s2, LCD_SUTUN + 1, PSTR("Mesafe: %d cm"), sensor.mesafeCm);
        } else {
            strcpy_P(s2, PSTR("Mesafe: --"));
        }
    }

    // Susturulduysa alt satırda kalan süreyi göster. %lu = unsigned long.
    if (susturuldu()) {
        snprintf_P(s2, LCD_SUTUN + 1, PSTR("Susturuldu %lu dk"), susturmaKalanDakika());
    }
}

// ---- 3) Durum ekranı ----
//   Satır 1: "Sicaklik 24.0C"
//   Satır 2: "Isiniyor 42 sn"  (ilk 60 sn)  veya  "Kapi:Kapali Koru"
//            "Koru" yazısı = güvenlik modu (arm) açık.
static void durumEkraniHazirla(char* s1, char* s2) {
    if (sensor.dhtGecerli) {
        char sic[8];
        sicaklikMetni(sic);
        // %s = metin, %d = tam sayı, %% = yüzde işaretinin kendisi
        snprintf_P(s1, LCD_SUTUN + 1, PSTR("Sicaklik %sC"), sic);
    } else {
        strcpy_P(s1, PSTR("Sicaklik --.-C"));
    }

    if (isinmaSuruyor()) {
        snprintf_P(s2, LCD_SUTUN + 1, PSTR("Isiniyor %lu sn"), isinmaKalanSaniye());
    } else {
        if (sensor.kapiAcik) {
            strcpy_P(s2, PSTR("Kapi:Acik   "));
        } else {
            strcpy_P(s2, PSTR("Kapi:Kapali "));
        }
        if (guvenlikModuAcik()) {
            strcat_P(s2, PSTR("Koru"));   // strcat: metnin sonuna ekle
        }
    }
}

#endif  // OZELLIK_LCD


// ============================================================================
//  DIŞARIYA AÇIK FONKSİYONLAR
// ============================================================================

void ekranBaslat() {
#if OZELLIK_LCD
    Wire.begin();   // I2C'yi başlat (UNO'da A4 = SDA, A5 = SCL)

    // ZAMAN AŞIMI: I2C hattında bir sorun olursa (kablo gevşek, gürültü,
    // hat takılı kaldı) eski Wire kütüphanesi SONSUZA KADAR bekleyip kartı
    // kilitleyebiliyordu. O zaman alarm da çalışmaz! setWireTimeout ile
    // "5000 µs içinde cevap gelmezse vazgeç ve I2C donanımını sıfırla
    // (true)" diyoruz. Böylece LCD bozulsa bile kart çalışmaya devam eder.
    Wire.setWireTimeout(5000, true);

    // LCD adresinde biri cevap veriyor mu? endTransmission() 0 dönerse
    // "evet, buradayım" demektir.
    Wire.beginTransmission(LCD_ADRES);
    lcdBulundu = (Wire.endTransmission() == 0);
    if (!lcdBulundu) {
        return;   // LCD yok: ekran fonksiyonları sessizce hiçbir şey yapmaz
    }

    lcd.init();        // ~1,1 sn sürer (kütüphanenin içindeki bekleme)
    lcd.backlight();   // arka ışığı aç
    lcd.setCursor(0, 0);
    lcd.print(F("Akilli Ev"));
    lcd.setCursor(0, 1);
    lcd.print(F("Dugum A basladi"));
    // Açılış yazısı 1 sn ekranda kalsın, sonra durum ekranı gelir.
    sonYenileme = millis();
#endif
}

void ekranGuncelle() {
#if OZELLIK_LCD
    if (!lcdBulundu) {
        return;
    }

    unsigned long simdi = millis();
    // Zamanı gelmediyse ve acil yenileme istenmediyse çık.
    if (!hemenYenile && simdi - sonYenileme < LCD_YENILEME_MS) {
        return;
    }
    sonYenileme = simdi;
    hemenYenile = false;

    // Geçici mesajın süresi doldu mu?
    if (mesajVar && simdi - mesajBaslangic >= mesajSuresiMs) {
        mesajVar = false;
    }

    // Yeni metni hazırla (öncelik sırasına göre).
    char yeni1[LCD_SUTUN + 1];
    char yeni2[LCD_SUTUN + 1];
    if (herhangiAlarmVar()) {
        alarmEkraniHazirla(yeni1, yeni2);
    } else if (mesajVar) {
        strcpy(yeni1, mesaj1);
        strcpy(yeni2, mesaj2);
    } else {
        durumEkraniHazirla(yeni1, yeni2);
    }

    // Değişen satırları yaz.
    satirYaz(0, yeni1, ekrandaki1);
    satirYaz(1, yeni2, ekrandaki2);

    // Yazarken I2C zaman aşımı olduysa ekrandaki yazı bozulmuş olabilir:
    // hafızadaki kopyayı silelim ki bir sonraki turda her şey baştan yazılsın.
    if (Wire.getWireTimeoutFlag()) {
        Wire.clearWireTimeoutFlag();
        ekrandaki1[0] = '\0';
        ekrandaki2[0] = '\0';
    }
#endif
}

void ekranMesajGoster(const char* satir1, const char* satir2, uint8_t saniye) {
#if OZELLIK_LCD
    guvenliKopyala(mesaj1, satir1);
    guvenliKopyala(mesaj2, satir2);
    mesajVar = true;
    mesajBaslangic = millis();
    mesajSuresiMs = (unsigned long)saniye * 1000UL;
    hemenYenile = true;   // mesaj hemen görünsün
#else
    // LCD kapalı: hiçbir şey yapma. (void) "bu parametreyi bilerek
    // kullanmıyorum" demektir; derleyici uyarısını önler.
    (void)satir1;
    (void)satir2;
    (void)saniye;
#endif
}

void ekranYenile() {
#if OZELLIK_LCD
    hemenYenile = true;
#endif
}
