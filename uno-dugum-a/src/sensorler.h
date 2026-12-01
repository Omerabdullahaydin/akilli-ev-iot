// ============================================================================
//  sensorler.h  —  Sensör verileri ve alarm eşikleri (diğer dosyalara açık kısım)
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  sensorler.cpp bütün sensörleri okur ve son değerleri "sensor" adlı tek bir
//  değişkende toplar. Diğer dosyalar bu değerlere ihtiyaç duyar:
//    - alarm.cpp        : gaz/sıcaklık değerlerine bakıp alarm kararı verir
//    - ekran.cpp        : LCD'ye sıcaklık, kapı durumu yazar
//    - seri_protokol.cpp: "state" mesajında hepsini laptopa gönderir
//  Bu .h dosyası onlara "sensor diye bir değişken var, içinde şunlar var"
//  bilgisini verir.
//
//  Ayrıca alarm EŞİKLERİ de burada ("esik" değişkeni). Laptop "config"
//  komutuyla bunları çalışırken değiştirebilir.
//
//  Okuma sırası: ... -> seri_protokol.cpp -> BU DOSYA -> sensorler.cpp -> alarm.cpp
// ============================================================================

#pragma once
#include <Arduino.h>

// ---------------------------------------------------------------------------
//  struct (yapı) NEDİR?
// ---------------------------------------------------------------------------
//  Birbiriyle ilgili birkaç değişkeni tek bir paket altında toplar.
//  Örneğin "sensor.sicaklik", "sensor.gaz" diye nokta ile içine ulaşırız.
//  Bu sadece bir KALIP (şablon) tanımıdır; asıl değişken aşağıda "extern"
//  satırında adı geçen ve sensorler.cpp içinde oluşturulan "sensor"dür.

struct SensorVerileri {
    // DHT11 (yalnızca sıcaklık)
    bool  dhtGecerli;    // true: sicaklik güvenilir. false: art arda 3 kez okunamadı -> null
    float sicaklik;      // °C, ör. 24.0

    // PIR (hareket). Isınma süresince her zaman false tutulur.
    bool  hareketVar;

    // Kapı (debounce edilmiş, yani zıplamaları temizlenmiş değer)
    bool  kapiAcik;

    // HC-SR04 mesafe: cm. Yankı gelmediyse (önde cisim yok) -1 olur.
    int   mesafeCm;

    // Analog sensörler (ham değer 0..1023)
    int   gaz;           // MQ-5
    int   isik;          // LDR, 0..100'e çevrilmiş hali
};

// Alarm eşikleri. Başlangıç değerleri config.h'den gelir.
struct Esikler {
    int gaz;             // "gas"         0..1023
    int yanginSicaklik;  // "fire_temp"   0..50 °C
    int yakinCm;         // "near_cm"     5..200 cm
};

// ---------------------------------------------------------------------------
//  extern NEDİR?
// ---------------------------------------------------------------------------
//  "extern SensorVerileri sensor;" şunu söyler: "sensor adında bir değişken
//  VAR, ama burada oluşturulmuyor; projedeki başka bir .cpp dosyasında
//  (sensorler.cpp) oluşturuldu. Sen sadece adını bil ve kullan."
//  Eğer extern yazmasaydık, bu .h dosyasını #include eden her .cpp kendi
//  ayrı "sensor" kopyasını yaratmaya çalışırdı ve derleyici "aynı değişken
//  birden fazla tanımlandı" hatası verirdi.
extern SensorVerileri sensor;
extern Esikler esik;

// ---------------------------------------------------------------------------
//  Fonksiyonlar
// ---------------------------------------------------------------------------

// setup() içinde bir kez çağrılır: pinleri ayarlar, DHT'yi başlatır.
void sensorleriBaslat();

// loop() içinde sürekli çağrılır: zamanı gelen sensörleri okur, olay üretir
// (motion, door, intrusion) ve mesafeyi ölçer. Hiçbir zaman uzun süre beklemez.
void sensorleriGuncelle();

// Açılıştan sonraki ilk ISINMA_MS (60 sn) içindeysek true döner.
bool isinmaSuruyor();

// Isınmanın bitmesine kaç saniye kaldı (LCD'de geri sayım için).
unsigned long isinmaKalanSaniye();
