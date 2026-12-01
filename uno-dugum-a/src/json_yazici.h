// ============================================================================
//  json_yazici.h  —  Seri porta JSON mesajı yazan küçük yardımcı fonksiyonlar
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  Kart laptopa her şeyi JSON biçiminde, satır satır gönderir. Örnek:
//      {"type":"event","name":"door","open":true}
//  Bu dosyadaki fonksiyonlar böyle bir satırı PARÇA PARÇA seri porta yazar.
//  Diğer dosyalar (sensorler.cpp, alarm.cpp ...) mesaj göndermek istediğinde
//  bunları çağırır:
//
//      olayBasla(F("door"));           //  {"type":"event","name":"door"
//      jsonMantik(F("open"), true);    //  ,"open":true
//      jsonBitir();                    //  }  ve satır sonu
//
//  JSON NEDİR?
//  -----------
//  JSON (JavaScript Object Notation), veriyi metin olarak yazmanın standart
//  bir yoludur. Süslü parantez { } bir "nesne" demektir; içinde
//  "anahtar":değer çiftleri virgülle ayrılır. Değer bir metin ("salon"),
//  sayı (24.5), mantıksal (true/false), boş (null) veya dizi ([...]) olabilir.
//  Python bu metni tek satırda sözlüğe (dict) çevirebildiği için laptop
//  tarafı işini çok kolay yapar.
//
//  NEDEN ArduinoJson İLE YAZMIYORUZ?
//  ---------------------------------
//  Gelen komutları okumak (parse) için ArduinoJson kütüphanesini kullanıyoruz
//  (bkz. seri_protokol.cpp). Ama mesaj YAZARKEN onu kullanmıyoruz, çünkü
//  ArduinoJson önce tüm mesajı RAM'de kurar, sonra yazar. UNO'nun 2 KB
//  RAM'i var; 17 alanlı "state" mesajı için birkaç yüz bayt harcamak riskli.
//  Bu fonksiyonlar ise her parçayı ANINDA seri porta yazar, neredeyse hiç RAM
//  harcamaz. Anahtar adları da F() sayesinde Flash bellekte durur.
//
//  F() MAKROSU VE RAM (çok önemli!)
//  --------------------------------
//  UNO'da iki tür bellek var:
//    Flash (32 KB): Programın kendisi burada durur. Kalıcıdır.
//    RAM   (2 KB) : Değişkenler burada durur. Çok küçüktür!
//  Normalde kodda yazdığın her "metin" açılışta RAM'e de kopyalanır.
//  F("metin") yazarsan metin YALNIZCA Flash'ta kalır, RAM harcamaz.
//  F() ile yazılmış bir metnin tipi "const __FlashStringHelper*" gibi uzun ve
//  korkutucu bir addır. Okunması kolay olsun diye ona aşağıda "FlashMetin"
//  adını verdik.
//
//  Okuma sırası: config.h -> main.cpp -> BU DOSYA -> seri_protokol.cpp -> ...
// ============================================================================

#pragma once
#include <Arduino.h>

// typedef: Var olan bir tipe yeni (daha kısa/anlaşılır) bir ad verir.
// Bundan sonra "FlashMetin" yazmak "const __FlashStringHelper*" yazmakla aynı.
// Sondaki * işareti "işaretçi" (pointer) demektir: metnin kendisini değil,
// metnin bellekte NEREDE durduğunu (adresini) tutar.
typedef const __FlashStringHelper* FlashMetin;

// ---------------------------------------------------------------------------
//  Fonksiyon bildirimleri (declaration)
// ---------------------------------------------------------------------------
//  Bir .h dosyasında fonksiyonun yalnızca "imzası" yazılır: adı, aldığı
//  PARAMETRELER (parantez içindeki girdiler) ve döndürdüğü tip. "void" =
//  hiçbir şey döndürmez. Fonksiyonun asıl kodu json_yazici.cpp'dedir.

// Yeni bir mesaj başlatır:  {"type":"<tip>"
void jsonBasla(FlashMetin tip);

// Bir olay (event) mesajı başlatır:  {"type":"event","name":"<olayAdi>"
void olayBasla(FlashMetin olayAdi);

// Yalnızca anahtarı yazar:  ,"anahtar":   (değeri sonra sen yazarsın)
void jsonAnahtar(FlashMetin anahtar);

// Metin değerli alan:  ,"anahtar":"deger"   (deger Flash'taki sabit bir metin)
void jsonMetin(FlashMetin anahtar, FlashMetin deger);

// Metin değerli alan, ama değer RAM'deki bir metin (ör. RFID kart numarası)
void jsonMetinRam(FlashMetin anahtar, const char* deger);

// Tam sayı değerli alan:  ,"anahtar":123
void jsonSayi(FlashMetin anahtar, long deger);

// Ondalıklı sayı, virgülden sonra 1 basamak:  ,"anahtar":24.5
void jsonOndalik(FlashMetin anahtar, float deger);

// Mantıksal (bool) alan:  ,"anahtar":true   veya   ,"anahtar":false
void jsonMantik(FlashMetin anahtar, bool deger);

// Boş (null) alan:  ,"anahtar":null   (değer yok / ölçülemedi / özellik kapalı)
void jsonBos(FlashMetin anahtar);

// Metin dizisi:  ,"anahtar":["a","b"]
//   jsonDiziBasla(F("alarms"));  jsonDiziElemani(F("fire"));  jsonDiziBitir();
void jsonDiziBasla(FlashMetin anahtar);
void jsonDiziElemani(FlashMetin deger);

// Sayı dizisi elemanı:  ,"rgb":[255,120,0]
//   jsonDiziBasla(F("rgb"));  jsonDiziSayi(255);  jsonDiziSayi(120);  jsonDiziBitir();
void jsonDiziSayi(long deger);
void jsonDiziBitir();

// Mesajı bitirir:  }  ve satır sonu "\n"
void jsonBitir();
