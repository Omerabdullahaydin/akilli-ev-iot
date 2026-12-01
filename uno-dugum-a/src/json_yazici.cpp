// ============================================================================
//  json_yazici.cpp  —  json_yazici.h'de listelenen fonksiyonların kodu
// ============================================================================
//
//  Burada her fonksiyon JSON mesajının küçük bir parçasını Serial.print ile
//  seri porta (USB kablosu üzerinden laptopa) yazar.
//
//  Serial.print("x")  : metni gönderir, satır sonu EKLEMEZ.
//  Serial.println("x"): metni gönderir ve sonuna "\r\n" ekler.
//  Protokol her mesajın yalnızca "\n" ile bitmesini istediği için println
//  KULLANMIYORUZ; satır sonunu jsonBitir() içinde '\n' olarak elle yazıyoruz.
//
//  JSON'da metinler çift tırnak (") içinde yazılır. C++'ta bir metnin içine
//  çift tırnak koymak için \" yazılır (ters bölü = "kaçış" karakteri).
//  Örnek: F(",\"") seri porta  ,"  karakterlerini gönderir.
//  Tek bir karakter göndermek için tek tırnak kullanılır: Serial.print('{');
// ============================================================================

#include "json_yazici.h"

// "static" değişken: Yalnızca BU dosyanın içinden görülebilir. Başka bir
// .cpp dosyası bu adı göremez, yanlışlıkla değiştiremez.
// Dizi yazarken ilk elemandan önce virgül koymamak için kullanıyoruz.
static bool diziIlkEleman = true;


void jsonBasla(FlashMetin tip) {
    Serial.print(F("{\"type\":\""));   // {"type":"
    Serial.print(tip);                  // event
    Serial.print('"');                  // "
}

void olayBasla(FlashMetin olayAdi) {
    jsonBasla(F("event"));
    jsonMetin(F("name"), olayAdi);
}

void jsonAnahtar(FlashMetin anahtar) {
    // Her alan virgülle başlar, çünkü "type" alanı her zaman ilk sıradadır.
    Serial.print(F(",\""));             // ,"
    Serial.print(anahtar);              // open
    Serial.print(F("\":"));             // ":
}

void jsonMetin(FlashMetin anahtar, FlashMetin deger) {
    jsonAnahtar(anahtar);
    Serial.print('"');
    Serial.print(deger);
    Serial.print('"');
}

void jsonMetinRam(FlashMetin anahtar, const char* deger) {
    // Not: Bu fonksiyon metnin içinde çift tırnak (") veya ters bölü (\)
    // olmadığını varsayar. Biz yalnızca RFID kart numarası gibi harf ve
    // rakamlardan oluşan metinler için kullanıyoruz, o yüzden sorun yok.
    jsonAnahtar(anahtar);
    Serial.print('"');
    Serial.print(deger);
    Serial.print('"');
}

void jsonSayi(FlashMetin anahtar, long deger) {
    jsonAnahtar(anahtar);
    Serial.print(deger);
}

void jsonOndalik(FlashMetin anahtar, float deger) {
    jsonAnahtar(anahtar);
    // print(sayı, 1): virgülden (noktadan) sonra 1 basamak yaz. 24 -> "24.0"
    Serial.print(deger, 1);
}

void jsonMantik(FlashMetin anahtar, bool deger) {
    jsonAnahtar(anahtar);
    // if/else: koşul doğruysa ilk blok, değilse else bloğu çalışır.
    if (deger) {
        Serial.print(F("true"));
    } else {
        Serial.print(F("false"));
    }
}

void jsonBos(FlashMetin anahtar) {
    jsonAnahtar(anahtar);
    Serial.print(F("null"));
}

void jsonDiziBasla(FlashMetin anahtar) {
    jsonAnahtar(anahtar);
    Serial.print('[');
    diziIlkEleman = true;
}

void jsonDiziElemani(FlashMetin deger) {
    // İlk elemandan önce virgül yok; sonrakilerin önünde virgül var:
    // ["fire","gas"]
    if (!diziIlkEleman) {   // ! işareti "değil" demek: "ilk eleman DEĞİLSE"
        Serial.print(',');
    }
    diziIlkEleman = false;
    Serial.print('"');
    Serial.print(deger);
    Serial.print('"');
}

void jsonDiziSayi(long deger) {
    if (!diziIlkEleman) {
        Serial.print(',');
    }
    diziIlkEleman = false;
    Serial.print(deger);
}

void jsonDiziBitir() {
    Serial.print(']');
}

void jsonBitir() {
    Serial.print('}');
    Serial.print('\n');   // '\n' = "satır sonu" (LF) karakteri
}
