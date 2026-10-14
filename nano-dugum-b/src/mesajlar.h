// =============================================================================
//  mesajlar.h  -  Laptopa giden JSON mesajları: "NELER VAR" listesi
// =============================================================================
//
//  BU DOSYA NEDİR?
//    NANO'nun laptopa gönderdiği bütün mesajların fonksiyon listesi.
//    Biçimler PROTOKOL.md'deki ile BİREBİR aynıdır. Dört tür mesaj var:
//      hello -> "ben açıldım"           (kart açılınca bir kez)
//      ack   -> "komutunu aldım"        (her komuta tam olarak bir tane)
//      state -> "şu anki durumum bu"    (status komutundan ve ayar komutlarından sonra)
//      event -> "bir şey oldu"          (buton, dokunma, pot, perde vardı)
//
//  JSON NEDİR?
//    Veriyi metin olarak yazmanın standart bir yolu. Süslü parantez { } bir
//    "nesne"dir; içinde "anahtar":değer çiftleri virgülle sıralanır:
//        {"type":"ack","id":17,"ok":true}
//    Metinler tırnak içinde, sayılar ve true/false tırnaksız yazılır.
//    Köşeli parantez [ ] bir listedir: "rgb":[255,120,0]
//    Hem Arduino hem Python JSON'u kolayca okuyabildiği için seçildi.
//
//  KİM KULLANIYOR?
//    main.cpp          -> mesajHello()
//    seri_protokol.cpp -> mesajAckBasarili(), mesajAckHata(), mesajDurum()
//    girisler.cpp      -> mesajOlayButon(), mesajOlayDokunma(), mesajOlayPot()
//    perde.cpp         -> mesajOlayPerdeBitti()
//
//  F() MAKROSU VE "const __FlashStringHelper*" NEDİR?
//    NANO'da iki tür bellek var:
//      Flash (32 KB, 2 KB'ı bootloader'a ayrılmış): Programın kendisi
//                     burada durur. Bol ama program çalışırken yalnızca okunur.
//      RAM   (2 KB) : Değişkenler burada durur. ÇOK az!
//    Normalde koda yazdığın her "metin" kart açılınca RAM'e de kopyalanır.
//    F("metin") yazınca metin yalnızca Flash'ta kalır, RAM harcamaz.
//    F(...) ifadesinin türünün adı "const __FlashStringHelper*" dır (uzun ve
//    garip bir ad ama anlamı basit: "Flash'ta duran bir metin"). Aşağıdaki
//    bazı fonksiyonlar bu türden parametre alır; çağırırken F("mode") gibi
//    yazman yeterli.
// =============================================================================

#pragma once

#include <Arduino.h>

// {"type":"hello","node":"B","fw":"1.0.0","proto":1}
void mesajHello();

// {"type":"ack","id":17,"ok":true}
// id: komuttaki numara (komutta yoksa 0).
// uint16_t = işaretsiz 16 bitlik tam sayı, 0..65535 (protokoldeki id aralığı).
void mesajAckBasarili(uint16_t id);

// {"type":"ack","id":17,"ok":false,"err":"bad_arg"}
// hataKodu: F("parse"), F("too_long"), F("no_cmd"), F("unknown_cmd"), F("bad_arg")
void mesajAckHata(uint16_t id, const __FlashStringHelper* hataKodu);

// {"type":"state","node":"B","light":80,"rgb":[255,120,0],"fan":60,
//  "curtain":40,"curtain_target":100,"relay":false,"touch":false,"pot":57}
void mesajDurum();

// {"type":"event","name":"button","which":"mode"}   (hangisi: F("mode") / F("silence"))
void mesajOlayButon(const __FlashStringHelper* hangisi);

// {"type":"event","name":"touch","on":true}
void mesajOlayDokunma(bool dokunuluyor);

// {"type":"event","name":"pot","value":57}
void mesajOlayPot(uint8_t deger);

// {"type":"event","name":"curtain_done","pos":100}
void mesajOlayPerdeBitti(uint8_t konum);
