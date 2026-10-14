// =============================================================================
//  aktuatorler.h  -  Işık, RGB LED, fan ve röle: "NELER VAR" listesi
// =============================================================================
//
//  BU DOSYA NEDİR?
//    aktuatorler.cpp dosyasındaki fonksiyonların listesi (başlık dosyası).
//    "Aktüatör" = bir şeyi hareket ettiren/değiştiren parça (LED, motor, röle).
//    Perde motoru da bir aktüatördür ama kendi dosyası var (perde.h/.cpp).
//
//  KİM KULLANIYOR?
//    main.cpp          -> aktuatorlerBaslat(), aktuatorlerGuncelle()
//    seri_protokol.cpp -> isikAyarla(), rgbAyarla(), fanAyarla() ... (komutlar)
//    mesajlar.cpp      -> isikSeviyesi(), fanHizi() ... ("state" mesajı için)
//
//  ".h" İLE ".cpp" ARASINDAKİ FARK NEDİR?
//    .h  (header, başlık dosyası): Bir restoran menüsü gibi; "hangi
//        fonksiyonlar var, ne alırlar, ne döndürürler" yazar. İçlerinde kod yok.
//    .cpp (kaynak dosyası): Mutfak; fonksiyonların gerçek kodu burada.
//    Başka bir dosya bu fonksiyonları kullanmak isterse yalnızca .h dosyasını
//    #include eder. Derleyici her .cpp dosyasını ayrı ayrı derler, sonra
//    "bağlayıcı" (linker) hepsini birleştirip tek bir program yapar.
//
//  TÜR (TYPE) ADLARI - bu dosyada ilk kez görülenler
//    void     -> "hiçbir şey". Fonksiyon geriye değer döndürmüyor demek.
//    uint8_t  -> işaretsiz (eksi olamayan) 8 bitlik tam sayı: 0..255.
//                RAM'de 1 bayt yer kaplar. PWM değeri (0..255) ve yüzdeler
//                (0..100) için tam uygun. ("u" = unsigned, "8" = 8 bit)
//    bool     -> yalnızca true (doğru) ya da false (yanlış) olabilir.
//
//  "FONKSİYON BİLDİRİMİ" NASIL OKUNUR?
//    void isikAyarla(uint8_t seviye);
//    |    |          |
//    |    |          +-- parametre: fonksiyona verilen değer (türü ve adı)
//    |    +-- fonksiyonun adı
//    +-- geri dönüş türü (void = bir şey döndürmez)
//    Sondaki ";" bunun yalnızca bir bildirim olduğunu, gövdenin (kodun)
//    başka yerde (aktuatorler.cpp'de) olduğunu gösterir.
// =============================================================================

#pragma once

#include <Arduino.h>

// ---- Başlatma ve güncelleme (main.cpp çağırır) ------------------------------

// Bütün çıkış pinlerini hazırlar ve her şeyi kapalı duruma getirir.
// setup() içinde bir kez çağrılır.
void aktuatorlerBaslat();

// loop() içinde sürekli çağrılır. Şu an yalnızca fanın kick-start süresinin
// dolup dolmadığına bakar. Çok kısa sürer, hiç beklemez.
void aktuatorlerGuncelle();

// ---- Komutlar (seri_protokol.cpp çağırır) -----------------------------------

// Beyaz LED parlaklığı, 0..100 (yüzde). 0 = kapalı.
void isikAyarla(uint8_t seviye);

// Işığı "son sıfır olmayan parlaklık" ile açar (ilk açılışta 100).
// {"cmd":"light","on":true} komutu bunu kullanır.
void isikAc();

// RGB LED rengi. Her kanal 0..255 (0 = o renk kapalı, 255 = tam parlak).
void rgbAyarla(uint8_t kirmizi, uint8_t yesil, uint8_t mavi);

// Fan hızı, 0..100 (yüzde). 0 = dur.
void fanAyarla(uint8_t hiz);

// Röle: true = çek (bağlı cihaz çalışır), false = bırak.
void roleAyarla(bool acik);

// "all_off" komutu: ışık 0, RGB 0,0,0, fan 0, röle kapalı. Perdeye dokunmaz.
void hepsiniKapat();

// ---- Şu anki durumu sorma (mesajlar.cpp "state" mesajı için çağırır) --------

uint8_t isikSeviyesi();   // 0..100
uint8_t rgbKirmizi();     // 0..255
uint8_t rgbYesil();       // 0..255
uint8_t rgbMavi();        // 0..255
uint8_t fanHizi();        // 0..100 (istenen hız; PWM değeri değil)
bool roleAcikMi();        // true = röle çekili
