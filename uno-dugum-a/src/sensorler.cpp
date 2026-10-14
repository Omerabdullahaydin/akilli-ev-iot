// ============================================================================
//  sensorler.cpp  —  Bütün sensörleri okur, değerleri saklar, olay üretir
// ============================================================================
//
//  BU DOSYA NE YAPAR?
//  ------------------
//  sensorleriGuncelle() her loop() turunda çağrılır. Her sensörün kendi
//  "okuma zamanı" vardır (DHT 2 sn'de bir, mesafe 150 ms'de bir ...).
//  Zamanı gelmeyen sensör atlanır, böylece fonksiyon çok çabuk biter ve
//  kart seri portu, alarmı, ekranı da aksatmadan idare edebilir.
//
//  Ürettiği olaylar (laptopa giden "event" mesajları):
//    motion    : PIR hareket algıladı / hareket bitti
//    door      : kapı açıldı / kapandı
//    intrusion : güvenlik modu açıkken hareket veya kapı açılması
//    approach  : kapının önüne biri yaklaştı (HC-SR04)
//    clap      : yüksek ses (alkış)
//
//  millis() VE "ENGELLEMEYEN KOD" (bu projenin en önemli fikri!)
//  ------------------------------------------------------------
//  millis(): Kart açıldığından beri geçen süreyi milisaniye olarak verir
//  (unsigned long tipinde). Bir saat gibi düşün.
//
//  Yeni başlayanlar genelde şöyle yazar:
//      sensörü oku;  delay(2000);   // 2 saniye bekle
//  delay() beklerken kart HİÇBİR ŞEY yapamaz: laptoptan gelen komutu
//  okuyamaz, buzzer'ı öttüremez, kapının açıldığını kaçırır. Gaz alarmı
//  çalarken 2 saniye sağır kalmak kabul edilemez.
//
//  Bunun yerine "zamanı geldi mi?" diye bakarız:
//      if (millis() - sonOkuma >= 2000) {   // son okumadan 2 sn geçti mi?
//          sonOkuma = millis();             // şimdiyi "son okuma" olarak kaydet
//          sensörü oku;
//      }
//  Zamanı gelmediyse if bloğu atlanır ve kod hemen devam eder. Buna
//  "engellemeyen (non-blocking) kod" denir. Bütün proje böyle yazıldı.
//
//  Neden "millis() - sonOkuma >= süre" yazıyoruz da "millis() >= sonOkuma
//  + süre" yazmıyoruz? millis() yaklaşık 49,7 günde bir taşar ve sıfırdan
//  başlar. Çıkarma yöntemi unsigned (işaretsiz) aritmetik sayesinde taşma
//  anında bile doğru sonuç verir; toplama yöntemi vermez.
//
//  Okuma sırası: sensorler.h -> BU DOSYA -> alarm.h / alarm.cpp
// ============================================================================

#include "sensorler.h"
#include "config.h"
#include "json_yazici.h"   // olay mesajlarını yazmak için
#include "alarm.h"         // guvenlikModuAcik() için (intrusion olayı)

// Adafruit'in DHT kütüphanesi. DHT sensörünün özel, çok hızlı sinyalini
// çözmek zor iş; kütüphane bunu bizim yerimize yapar.
#include <DHT.h>


// ============================================================================
//  DEĞİŞKENLER
// ============================================================================

// sensorler.h'de "extern" ile adı duyurulan değişkenlerin ASIL tanımı burada.
// "= {}" hepsini sıfırla/false ile başlat demek.
SensorVerileri sensor = {};

// Eşiklerin başlangıç değerleri config.h'den gelir. Sıra, struct'taki
// alanların sırasıyla aynıdır: gaz, su, yanginSicaklik, yaklasmaCm, alkis.
Esikler esik = { GAZ_ESIK, SU_ESIK, YANGIN_SICAKLIK, YAKLASMA_CM, ALKIS_ESIK };

// DHT nesnesi. "Nesne" (object), bir kütüphanenin sunduğu "alet"tir:
// dht.read(), dht.readTemperature() gibi fonksiyonlarını kullanırız.
// Parantez içindeki değerler: hangi pinde, hangi tip sensör.
static DHT dht(PIN_DHT, DHT_TIP);

// Aşağıdaki "static" değişkenler yalnızca bu dosyaya aittir (başka dosya
// göremez). Fonksiyonlar bittikten sonra da değerlerini korurlar.

// --- Zamanlayıcılar: her sensörün en son ne zaman okunduğu ---
static unsigned long sonDhtOkuma    = 0;
static unsigned long sonAnalogOkuma = 0;

// --- Isınma ---
static bool isinmaBitti = false;

// --- DHT ---
static uint8_t dhtHataSayaci = 0;   // art arda kaç kez okunamadı

// --- Kapı (debounce için) ---
static bool kapiSonHam = false;              // en son okunan ham (zıplayan) değer
static unsigned long kapiSonDegisim = 0;     // ham değerin en son değiştiği an

// Özelliği kapalı olan sensörün değişkenlerini hiç oluşturmuyoruz (#if).
// Böylece RAM harcanmaz, derleyici de "kullanılmayan değişken" uyarısı vermez.

// --- Mesafe / yaklaşma ---
#if OZELLIK_MESAFE
static unsigned long sonMesafeOlcum = 0;
static uint8_t yakinOlcumSayaci   = 0;       // art arda kaç ölçüm eşiğin altında
static bool    yaklasmaBildirildi = false;   // "approach" gönderildi, kişi henüz uzaklaşmadı
#endif

// --- Ses ---
// (Tepe değerin kendisi "sensor.sesTepe" içinde durur; aşağıdakiler yardımcı.)
#if OZELLIK_SES
static int sesSonDeger = 0;                  // ses sensöründen EN SON okunan değer
static unsigned long sonAlkis = 0;           // en son "clap" olayının gönderildiği an
#endif


// ============================================================================
//  YARDIMCI FONKSİYONLAR
// ============================================================================
//  "static" fonksiyon: yalnızca bu dosyanın içinden çağrılabilir.
//  Bir fonksiyon, bir işi yapan ve adı olan kod bloğudur. Parantez içindeki
//  "unsigned long simdi" bir PARAMETREdir: fonksiyonu çağıran, o anki zamanı
//  ona verir. (Her fonksiyonun ayrı ayrı millis() çağırması yerine loop
//  turunun başında bir kez okuyup dağıtıyoruz; böylece hepsi aynı "şimdi"yi görür.)

// Kapı düğmesini okur ve "kapı açık mı?" sorusunun cevabını döndürür.
// "bool" döndürür: true = açık, false = kapalı.
static bool kapiAcikMiOku() {
    // INPUT_PULLUP: Pinin içinde 5V'a giden bir direnç (pull-up) açılır.
    // Düğme basılı DEĞİLKEN pin bu direnç sayesinde HIGH okur.
    // Düğmeye basınca pin GND'ye bağlanır ve LOW okur.
    // Yani: LOW = basılı. (Ters gibi görünür ama en yaygın ve güvenli yöntem
    // budur: harici direnç gerekmez, boşta kalan pin rastgele okumaz.)
    bool basili = (digitalRead(PIN_KAPI) == LOW);

    // config.h'deki ayara göre "basılı" ne demek, ona karar ver.
    if (KAPI_BASILIYKEN_ACIK) {
        return basili;     // düğme basılıyken kapı açık
    } else {
        return !basili;    // reed switch: kontak açıkken (bırakılmış) kapı açık
    }
}

// Güvenlik modu açıksa "intrusion" (izinsiz giriş) olayı gönderir.
// kaynak: F("motion") veya F("door")
static void izinsizGirisKontrol(FlashMetin kaynak) {
    if (guvenlikModuAcik()) {
        olayBasla(F("intrusion"));
        jsonMetin(F("src"), kaynak);
        jsonBitir();
    }
    // Not: Siren çalmak gibi bir karar burada VERİLMEZ. Kararı laptop
    // (Modül 5 - güvenlik) verir ve gerekirse "siren" komutu yollar.
}


// ----------------------------------------------------------------------------
//  Isınma kontrolü
// ----------------------------------------------------------------------------
static void isinmaGuncelle(unsigned long simdi) {
    // Kart açılınca millis() 0'dan başlar. 60 sn geçince ısınma biter.
    // Bir kez bittiğinde "isinmaBitti" hep true kalır (millis() 49 gün sonra
    // taşıp sıfıra dönse bile ısınma tekrar başlamaz).
    if (!isinmaBitti && simdi >= ISINMA_MS) {
        isinmaBitti = true;
    }
}


// ----------------------------------------------------------------------------
//  DHT11: Sıcaklık ve nem (2 saniyede bir)
// ----------------------------------------------------------------------------
//  ENGELLEME UYARISI: DHT okuması yaklaşık 25 ms sürer. Bunun ~5 ms'lik
//  kısmında kütüphane KESMELERİ (interrupt) kapatır, çünkü sensörün
//  mikrosaniyelik sinyallerini kaçırmamalıdır. Kesmeler kapalıyken seri
//  porttan gelen baytlar tampona alınamaz ve KAYBOLABİLİR. Bu yüzden
//  laptop tarafındaki köprü, bir komuta "ack" (cevap) gelmezse aynı komutu
//  tekrar gönderir. Bütün komutlar "mutlak değer" ayarladığı için (ör.
//  "kilit açık olsun") aynı komutun iki kez gelmesi zararsızdır.
//
//  RAM UYARISI: DHT kütüphanesi okuma sırasında geçici olarak 320 baytlık
//  bir dizi kullanır (yığında / stack). Programın sabit RAM kullanımını
//  düşük tutmamızın bir nedeni de bu.
static void dhtGuncelle(unsigned long simdi) {
    if (simdi - sonDhtOkuma < DHT_ARALIK_MS) {
        return;   // zamanı gelmedi, fonksiyondan hemen çık
    }
    sonDhtOkuma = simdi;

    // read(true): "true" = kütüphanenin kendi 2 sn kuralını bekleme, şimdi oku.
    // (Zamanlamayı zaten biz yapıyoruz.) Başarılıysa true döner.
    bool okundu = dht.read(true);
    // Az önce okunan değerleri al (tekrar sensöre gitmez, hafızadan verir).
    float t = dht.readTemperature();   // °C
    float h = dht.readHumidity();      // %

    // isnan = "is not a number" (sayı değil mi?). Okuma başarısızsa
    // kütüphane NAN ("sayı değil") adlı özel bir değer döndürür.
    if (okundu && !isnan(t) && !isnan(h)) {
        sensor.sicaklik   = t;
        sensor.nem        = (int)(h + 0.5);   // en yakın tam sayıya yuvarla
        sensor.dhtGecerli = true;
        dhtHataSayaci     = 0;
    } else {
        // Tek bir hatalı okuma normaldir (kablo gürültüsü). Hemen "null"
        // demek yerine son iyi değeri koruyoruz. Art arda 3 hata olursa
        // sensör gerçekten yok/bozuk demektir: değer artık geçersiz.
        if (dhtHataSayaci < 255) {
            dhtHataSayaci++;
        }
        if (dhtHataSayaci >= DHT_HATA_LIMITI) {
            sensor.dhtGecerli = false;
        }
    }
}


// ----------------------------------------------------------------------------
//  PIR (HC-SR501): Hareket
// ----------------------------------------------------------------------------
static void pirGuncelle() {
#if OZELLIK_PIR
    // Isınma süresinde PIR güvenilmez (açılışta rastgele tetiklenir).
    // Bu sürede hareket yok sayılır ve olay üretilmez.
    if (!isinmaBitti) {
        sensor.hareketVar = false;
        return;
    }

    // HC-SR501 hareket görünce OUT ucunu birkaç saniye HIGH yapar.
    // Bu süreyi modülün üstündeki "Time" potu belirler; bu yüzden ayrıca
    // debounce gerekmez.
    bool simdikiHareket = (digitalRead(PIN_PIR) == HIGH);

    // Yalnızca DEĞİŞİM anında olay gönder (yoksa her turda mesaj yağardı).
    if (simdikiHareket != sensor.hareketVar) {
        sensor.hareketVar = simdikiHareket;

        olayBasla(F("motion"));
        jsonMantik(F("on"), simdikiHareket);
        jsonBitir();

        // Hareket BAŞLADIYSA ve güvenlik modu açıksa: izinsiz giriş!
        if (simdikiHareket) {
            izinsizGirisKontrol(F("motion"));
        }
    }
#endif
}


// ----------------------------------------------------------------------------
//  Kapı düğmesi: DEBOUNCE (zıplama önleme)
// ----------------------------------------------------------------------------
//  Mekanik bir düğmeye basınca kontaklar birkaç milisaniye boyunca
//  titreşir: pin çok hızlı şekilde LOW-HIGH-LOW-HIGH... olur. Kart bunu
//  "kapı 10 kez açılıp kapandı" sanabilir. Debounce = "değer 50 ms boyunca
//  hiç değişmeden aynı kaldıysa ona inan" kuralıdır.
static void kapiGuncelle(unsigned long simdi) {
    bool ham = kapiAcikMiOku();

    if (ham != kapiSonHam) {
        // Değer az önce değişti (belki zıplıyor). Saati yeniden başlat.
        kapiSonHam = ham;
        kapiSonDegisim = simdi;
    } else if (ham != sensor.kapiAcik && simdi - kapiSonDegisim >= KAPI_DEBOUNCE_MS) {
        // Değer 50 ms'dir sabit ve bildiğimiz durumdan farklı: gerçek değişim.
        sensor.kapiAcik = ham;

        olayBasla(F("door"));
        jsonMantik(F("open"), ham);
        jsonBitir();

        // Kapı AÇILDIYSA ve güvenlik modu açıksa: izinsiz giriş!
        if (ham) {
            izinsizGirisKontrol(F("door"));
        }
    }
}


// ----------------------------------------------------------------------------
//  HC-SR04: Mesafe ve "approach" (yaklaşma) olayı  (150 ms'de bir)
// ----------------------------------------------------------------------------
//  Nasıl çalışır? Trig ucuna 10 µs'lik bir darbe verilir. Sensör insan
//  kulağının duyamayacağı bir ses (ultrason, 40 kHz) gönderir. Ses bir
//  cisme çarpıp geri dönene kadar Echo ucu HIGH kalır. Bu HIGH süresini
//  ölçeriz. Ses havada 1 cm'yi ~29 µs'de gider; gidip DÖNDÜĞÜ için
//  1 cm mesafe ~58 µs eder. Yani: mesafe(cm) = süre(µs) / 58.
//
//  ENGELLEME: pulseIn() yankıyı beklerken programı durdurur. Önde cisim
//  yoksa en fazla 25 ms (25000 µs) bekler, sonra 0 döndürür. Kesmeler
//  açık kaldığı için seri port baytları kaybolmaz, tamponda birikir.
static void mesafeGuncelle(unsigned long simdi) {
#if OZELLIK_MESAFE
    if (simdi - sonMesafeOlcum < MESAFE_ARALIK_MS) {
        return;
    }
    sonMesafeOlcum = simdi;

    // 1) Tetik darbesi: önce 2 µs LOW (temiz başlangıç), sonra 10 µs HIGH.
    //    delayMicroseconds() da bekler ama mikrosaniye ölçeğinde; zararsız.
    digitalWrite(PIN_TRIG, LOW);
    delayMicroseconds(2);
    digitalWrite(PIN_TRIG, HIGH);
    delayMicroseconds(10);
    digitalWrite(PIN_TRIG, LOW);

    // 2) Echo ucunun HIGH kalma süresini ölç (zaman aşımı 25000 µs).
    unsigned long sure = pulseIn(PIN_ECHO, HIGH, MESAFE_ZAMAN_ASIMI_US);

    // 3) Süreyi santimetreye çevir. 0 = yankı gelmedi (önde cisim yok/çok uzak).
    if (sure == 0) {
        sensor.mesafeGecerli = false;
    } else {
        sensor.mesafeGecerli = true;
        sensor.mesafeCm = (int)(sure / 58);
    }

    // 4) Yaklaşma mantığı
    //    - Art arda 2 ölçüm eşiğin altındaysa bir kez "approach" gönder.
    //      (Tek ölçüme güvenmiyoruz; HC-SR04 arada bir saçma değer verebilir.)
    //    - Kişi "eşik + 15 cm"den uzağa gidene kadar tekrar gönderme.
    //      (Kapının önünde duran biri için saniyede 6 kez olay gitmesin.)
    bool yakin = sensor.mesafeGecerli && sensor.mesafeCm < esik.yaklasmaCm;
    if (yakin) {
        if (yakinOlcumSayaci < 2) {
            yakinOlcumSayaci++;
        }
    } else {
        yakinOlcumSayaci = 0;   // seri bozuldu, saymaya baştan başla
    }

    if (!yaklasmaBildirildi && yakinOlcumSayaci >= 2) {
        yaklasmaBildirildi = true;
        olayBasla(F("approach"));
        jsonSayi(F("dist_cm"), sensor.mesafeCm);
        jsonBitir();
    }

    // Yankı gelmemesi (ölçüm yok) de "önde kimse yok" sayılır.
    bool uzaklasti = !sensor.mesafeGecerli ||
                     sensor.mesafeCm > esik.yaklasmaCm + YAKLASMA_PAYI_CM;
    if (yaklasmaBildirildi && uzaklasti) {
        yaklasmaBildirildi = false;   // bir sonraki yaklaşma tekrar bildirilebilir
    }
#else
    (void)simdi;   // mesafe sensörü kapalıyken "simdi kullanılmadı" uyarısını önler
#endif
}


// ----------------------------------------------------------------------------
//  Analog sensörler: MQ-2 gaz, su seviyesi, LDR ışık  (100 ms'de bir)
// ----------------------------------------------------------------------------
//  analogRead(pin): Pindeki gerilimi ölçer, 0 (0 V) ile 1023 (5 V) arası bir
//  tam sayı döndürür. Bir okuma yaklaşık 0,1 ms sürer.
static void analogSensorleriGuncelle(unsigned long simdi) {
    if (simdi - sonAnalogOkuma < ANALOG_ARALIK_MS) {
        return;
    }
    sonAnalogOkuma = simdi;

    // #if ... #endif: Önişlemci koşulu. Bayrak 0 ise aradaki satırlar
    // DERLENMEZ BİLE (programda hiç yer kaplamaz). Normal "if"ten farkı bu.
#if OZELLIK_MQ2
    sensor.gaz = analogRead(PIN_MQ2);
#endif

#if OZELLIK_SU
    sensor.su = analogRead(PIN_SU);
#endif

#if OZELLIK_LDR
    int ham = analogRead(PIN_LDR);
    // 0..1023 aralığını 0..100'e çevir. (long) dönüşümü şart: 1023*100 =
    // 102300 eder ve 2 baytlık int'e (en fazla 32767) SIĞMAZ; taşar ve
    // saçma sonuç verir. long 4 bayttır, sığar.
    long yuzde = (long)ham * 100L / 1023L;
    if (LDR_TERS) {
        yuzde = 100 - yuzde;
    }
    sensor.isik = (int)yuzde;
#endif
}


// ----------------------------------------------------------------------------
//  Ses sensörü: tepe değer ve "clap" (alkış) olayı  (her turda)
// ----------------------------------------------------------------------------
//  Alkış çok kısa (birkaç ms) bir ses patlamasıdır. 100 ms'de bir bakarsak
//  kaçırabiliriz; bu yüzden ses sensörünü HER loop turunda okuyoruz.
//
//  "sound" (TEPE DEĞER) NASIL HESAPLANIYOR?
//  PROTOKOL.md: "sound, son 2 saniyedeki en yüksek değerdir." Ses değeri
//  sürekli inip çıktığı için tek bir anlık ölçüm yerine en yükseğini
//  saklıyoruz; yoksa 2 saniyede bir gönderilen "state" kısa bir alkışı
//  neredeyse hiç yakalayamazdı.
//    - Burada her ölçümde: yeni değer sensor.sesTepe'den büyükse onu sakla.
//    - seri_protokol.cpp her PERİYODİK "state"i (2 sn'de bir) gönderdikten
//      hemen sonra sesTepesiniSifirla()'yı çağırır; yeni 2 saniye başlar.
//  Sonuç: Her periyodik "state", tam olarak son 2 saniyenin en yüksek sesini
//  taşır. Bir komuttan sonra (ör. "status") giden "state" ise son periyodik
//  state'ten bu yana (en fazla 2 sn) ölçülen en yükseği gösterir.
//  (Python simülatörü de aynı kuralı kullanır; iki taraf aynı davranır.)
static void sesGuncelle(unsigned long simdi) {
#if OZELLIK_SES
    int deger = analogRead(PIN_SES);
    sesSonDeger = deger;   // sıfırlama anında kullanmak için sakla

    // a) Son periyodik state'ten bu yana görülen en yüksek değeri takip et.
    if (deger > sensor.sesTepe) {
        sensor.sesTepe = deger;
    }

    // b) Alkış: değer eşiği aştıysa ve son alkıştan beri 300 ms geçtiyse.
    //    (Bir alkışın sesi birkaç ölçüm boyunca yüksek kalır; 300 ms bekleme
    //    süresi tek alkışın 5 ayrı "clap" olarak gitmesini önler.)
    if (deger >= esik.alkis && simdi - sonAlkis >= ALKIS_BEKLEME_MS) {
        sonAlkis = simdi;
        olayBasla(F("clap"));
        jsonBitir();
    }
#else
    (void)simdi;   // ses sensörü kapalıyken "simdi kullanılmadı" uyarısını önler
#endif
}


// ============================================================================
//  DIŞARIYA AÇIK FONKSİYONLAR (sensorler.h'de listelenenler)
// ============================================================================

void sensorleriBaslat() {
    dht.begin();

    // pinMode(pin, mod): Pinin görevini belirler.
    //   INPUT        : giriş (sensörün çıkışını okuyacağız)
    //   OUTPUT       : çıkış (biz HIGH/LOW vereceğiz)
    //   INPUT_PULLUP : giriş + içerideki pull-up direnci açık (düğmeler için)
#if OZELLIK_PIR
    pinMode(PIN_PIR, INPUT);
#endif
    pinMode(PIN_KAPI, INPUT_PULLUP);

#if OZELLIK_MESAFE
    pinMode(PIN_TRIG, OUTPUT);
    digitalWrite(PIN_TRIG, LOW);   // digitalWrite(pin, HIGH/LOW): çıkışı 5V/0V yap
    pinMode(PIN_ECHO, INPUT);
#endif
    // Analog pinler (A0..A3) için pinMode gerekmez; analogRead kendisi ayarlar.

    // Kapının açılıştaki durumunu öğren. (Açılışta "door" olayı göndermiyoruz;
    // durum zaten "state" mesajında gidecek.)
    kapiSonHam      = kapiAcikMiOku();
    sensor.kapiAcik = kapiSonHam;
    kapiSonDegisim  = millis();

    // Diğer başlangıç değerleri. dhtGecerli = false: ilk başarılı okumaya
    // kadar sıcaklık/nem null gider (DHT11 açılışta ~1 sn hazırlanır).
    sensor.dhtGecerli    = false;
    sensor.hareketVar    = false;
    sensor.mesafeGecerli = false;
#if OZELLIK_SES
    // Ses tepesi 0 yerine ilk ölçümle başlasın. (loop() içinde komutlar
    // sensörlerden ÖNCE işlendiği için, ilk turda gelen bir "status"
    // komutu yoksa "sound":0 gibi yanlış bir değer görürdü.)
    sesSonDeger    = analogRead(PIN_SES);
    sensor.sesTepe = sesSonDeger;
#endif
}

void sensorleriGuncelle() {
    // Bu turdaki "şimdi"yi bir kez oku, herkese aynısını ver.
    unsigned long simdi = millis();

    isinmaGuncelle(simdi);
    dhtGuncelle(simdi);
    pirGuncelle();
    kapiGuncelle(simdi);
    mesafeGuncelle(simdi);
    analogSensorleriGuncelle(simdi);
    sesGuncelle(simdi);
}

void sesTepesiniSifirla() {
#if OZELLIK_SES
    // Yeni 2 saniyelik dönem başlıyor. Tepeyi 0'a değil, EN SON ölçülen
    // değere çekiyoruz: böylece hemen ardından gelen bir "state" bile o anki
    // gerçek ses seviyesini gösterir (0 göstermez).
    sensor.sesTepe = sesSonDeger;
#endif
    // Ses sensörü kapalıysa (OZELLIK_SES = 0) yapacak bir şey yok;
    // "sound" zaten null gönderiliyor.
}

bool isinmaSuruyor() {
    return !isinmaBitti;
}

unsigned long isinmaKalanSaniye() {
    if (isinmaBitti) {
        return 0;
    }
    unsigned long gecen = millis();
    if (gecen >= ISINMA_MS) {
        return 0;
    }
    // Yukarı yuvarla: 59,2 sn kaldıysa "60" göster (999 eklemenin nedeni bu).
    return (ISINMA_MS - gecen + 999UL) / 1000UL;
}
