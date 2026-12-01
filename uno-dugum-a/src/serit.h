// ============================================================================
//  serit.h  —  WS2812B adreslenebilir RGB şerit LED (oda ışığı ve ruh hâli rengi)
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  Şerit LED'in rengini ve parlaklığını yönetir. Şeritteki 30 LED'in HEPSİ
//  aynı rengi gösterir. Laptoptan iki komut gelir:
//    {"cmd":"light","level":0..100}      -> beyaz ışık, o parlaklıkta
//    {"cmd":"rgb","r":..,"g":..,"b":..}  -> ruh hâli rengi
//  İkisi de aynı şeridi sürer; en son gelen komut geçerli olur.
//
//  WS2812B'nin her LED'inin içinde küçük bir çip vardır. Arduino tek bir
//  veri pininden (PIN_SERIT) renk bilgisini arka arkaya gönderir, her çip
//  kendi rengini alıp kalanını bir sonrakine aktarır. Bu yüzden şerit için
//  tek pin yeter; RGB LED'deki gibi üç PWM pini gerekmez.
//
//  Okuma sırası: seri_protokol.cpp -> BU DOSYA -> serit.cpp
// ============================================================================

#pragma once
#include <Arduino.h>

// setup() içinde bir kez: şeridi başlatır ve söndürür.
void seritBaslat();

// Beyaz ışık: seviye 0..100 (yüzde). 0 = kapalı.
void seritIsikAyarla(uint8_t seviye);

// Ruh hâli rengi: her kanal 0..255.
void seritRenkAyarla(uint8_t kirmizi, uint8_t yesil, uint8_t mavi);

// "on":true komutu için: son sıfır olmayan beyaz seviyeyi (ilk açılışta 100) açar.
void seritSonSeviyeyiAc();

// Işık, RGB ve şeridin tamamını kapatır ("all_off").
void seritKapat();

// "state" mesajı için: şu anki renk ve beyaz seviye karşılığı.
uint8_t seritKirmizi();
uint8_t seritYesil();
uint8_t seritMavi();
uint8_t seritSeviye();   // 0..100: en parlak kanalın yüzdesi (kapalıysa 0)
