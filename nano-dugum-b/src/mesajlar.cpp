// =============================================================================
//  mesajlar.cpp  -  Laptopa giden JSON mesajları: "NASIL YAPILIR"
// =============================================================================
//
//  BU DOSYA NEDİR?
//    PROTOKOL.md'deki mesajları seri porta yazan kod. Her fonksiyon tek bir
//    satırlık JSON üretir ve sonuna "\n" (satır sonu) koyar.
//
//  BAĞLANTILAR
//    aktuatorler.h, perde.h, girisler.h -> "state" mesajı için o anki değerleri sorarız
//    config.h                           -> FW_SURUM, PROTO_SURUM
//    mesajlar.h                         -> bu dosyanın "menüsü"
//
//  SERİ PORT NEDİR?
//    NANO ile laptop USB kablosu üzerinden "seri" haberleşir: bilgi bit bit,
//    sırayla gönderilir. Serial.print(...) karta değil, kablonun öbür ucuna
//    (laptopa) yazı gönderir. Python köprüsü veya VS Code'un Serial Monitor'u
//    bu yazıyı okur.
//
//  NEDEN ArduinoJson İLE DEĞİL DE ELLE YAZIYORUZ?
//    Gelen komutları okumak için ArduinoJson kullanıyoruz (seri_protokol.cpp).
//    Giden mesajlar ise hep aynı kalıpta ve içlerinde yalnızca sayılar ile
//    true/false var. Bunları F("...") ile parça parça yazmak RAM harcamaz ve
//    tam olarak ne gönderildiğini gözünle görmeni sağlar.
//
//  \" NEDİR?
//    C++'ta metin tırnak içinde yazılır: "merhaba". Metnin İÇİNDE tırnak
//    karakteri lazımsa (JSON'da çok lazım) önüne ters bölü konur: \"
//    Örnek:  F("{\"type\":\"ack\"")  karta şu metni yazdırır:  {"type":"ack"
//
//  NEDEN Serial.println() DEĞİL?
//    println() satır sonuna "\r\n" (iki karakter) koyar. PROTOKOL.md her
//    mesajın "\n" ile bitmesini istiyor; bu yüzden satırı mesajiBitir() ile
//    yalnızca "\n" koyarak bitiriyoruz.
//
//  Serial.print() BEKLETİR Mİ?
//    Serial.print() yazıyı önce bir "gönderme tamponu"na koyar, kart onu arka
//    planda yavaş yavaş yollar. Tampon doluysa print() yer açılana kadar
//    bekler. platformio.ini'de bu tamponu 256 bayta çıkardık; en uzun
//    mesaj grubumuz (ack + state + curtain_done, yaklaşık 230 bayt) sığdığı
//    için print() pratikte hiç beklemez ve perde motoru aksamaz.
// =============================================================================

#include <Arduino.h>
#include "config.h"
#include "mesajlar.h"
#include "aktuatorler.h"
#include "perde.h"
#include "girisler.h"


// =============================================================================
//  KÜÇÜK YARDIMCILAR (yalnızca bu dosyada)
// =============================================================================

// Mesajı satır sonu karakteriyle bitirir. '\n' tek tırnakla yazıldığı için
// bir metin değil TEK bir karakterdir ("yeni satır" karakteri).
static void mesajiBitir() {
  Serial.print('\n');
}

// true/false değerini JSON'daki gibi tırnaksız yazar.
static void boolYaz(bool deger) {
  if (deger) {
    Serial.print(F("true"));
  } else {
    Serial.print(F("false"));
  }
}


// =============================================================================
//  hello
// =============================================================================
void mesajHello() {
  // Çıktı: {"type":"hello","node":"B","fw":"1.0.0","proto":1}
  Serial.print(F("{\"type\":\"hello\",\"node\":\"B\",\"fw\":\""));
  Serial.print(F(FW_SURUM));
  Serial.print(F("\",\"proto\":"));
  Serial.print(PROTO_SURUM);
  Serial.print('}');
  mesajiBitir();
}


// =============================================================================
//  ack
// =============================================================================
void mesajAckBasarili(uint16_t id) {
  // Çıktı: {"type":"ack","id":17,"ok":true}
  Serial.print(F("{\"type\":\"ack\",\"id\":"));
  Serial.print(id);
  Serial.print(F(",\"ok\":true}"));
  mesajiBitir();
}

void mesajAckHata(uint16_t id, const __FlashStringHelper* hataKodu) {
  // Çıktı: {"type":"ack","id":17,"ok":false,"err":"bad_arg"}
  Serial.print(F("{\"type\":\"ack\",\"id\":"));
  Serial.print(id);
  Serial.print(F(",\"ok\":false,\"err\":\""));
  Serial.print(hataKodu);
  Serial.print(F("\"}"));
  mesajiBitir();
}


// =============================================================================
//  state
// =============================================================================
void mesajDurum() {
  // Çıktı (tek satır):
  // {"type":"state","node":"B","light":80,"rgb":[255,120,0],"fan":60,
  //  "curtain":40,"curtain_target":100,"relay":false,"touch":false,"pot":57}
  Serial.print(F("{\"type\":\"state\",\"node\":\"B\",\"light\":"));
  Serial.print(isikSeviyesi());

  Serial.print(F(",\"rgb\":["));
  Serial.print(rgbKirmizi());
  Serial.print(',');
  Serial.print(rgbYesil());
  Serial.print(',');
  Serial.print(rgbMavi());

  Serial.print(F("],\"fan\":"));
  Serial.print(fanHizi());

  Serial.print(F(",\"curtain\":"));
  Serial.print(perdeKonumYuzde());

  Serial.print(F(",\"curtain_target\":"));
  Serial.print(perdeHedefYuzde());

  Serial.print(F(",\"relay\":"));
  boolYaz(roleAcikMi());

  Serial.print(F(",\"touch\":"));
  boolYaz(dokunmatikAktifMi());

  Serial.print(F(",\"pot\":"));
  Serial.print(potDegeri());

  Serial.print('}');
  mesajiBitir();
}


// =============================================================================
//  event (olaylar)
// =============================================================================
void mesajOlayButon(const __FlashStringHelper* hangisi) {
  // Çıktı: {"type":"event","name":"button","which":"mode"}
  Serial.print(F("{\"type\":\"event\",\"name\":\"button\",\"which\":\""));
  Serial.print(hangisi);
  Serial.print(F("\"}"));
  mesajiBitir();
}

void mesajOlayDokunma(bool dokunuluyor) {
  // Çıktı: {"type":"event","name":"touch","on":true}
  Serial.print(F("{\"type\":\"event\",\"name\":\"touch\",\"on\":"));
  boolYaz(dokunuluyor);
  Serial.print('}');
  mesajiBitir();
}

void mesajOlayPot(uint8_t deger) {
  // Çıktı: {"type":"event","name":"pot","value":57}
  Serial.print(F("{\"type\":\"event\",\"name\":\"pot\",\"value\":"));
  Serial.print(deger);
  Serial.print('}');
  mesajiBitir();
}

void mesajOlayPerdeBitti(uint8_t konum) {
  // Çıktı: {"type":"event","name":"curtain_done","pos":100}
  Serial.print(F("{\"type\":\"event\",\"name\":\"curtain_done\",\"pos\":"));
  Serial.print(konum);
  Serial.print('}');
  mesajiBitir();
}
