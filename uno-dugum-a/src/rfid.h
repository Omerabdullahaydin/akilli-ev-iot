// ============================================================================
//  rfid.h  —  RFID kart okuyucu (RC522)
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  Okuyucuya kart/anahtarlık yaklaştırılınca kartın numarasını (UID)
//  laptopa {"type":"event","name":"rfid","uid":"..."} olarak gönderir.
//
//  DİKKAT — İŞ BÖLÜMÜ: Bu kart, okutulan kartın "doğru" olup olmadığına
//  KARAR VERMEZ. Yalnızca numarayı bildirir. Kartı tanıma kararı laptoptaki
//  Modül 5'in (güvenlik) işidir.
//
//  Okuma sırası: ekran.cpp -> BU DOSYA -> rfid.cpp
// ============================================================================

#pragma once
#include <Arduino.h>

// setup() içinde bir kez: RFID okuyucuyu başlatır.
void rfidBaslat();

// loop() içinde sürekli: RFID'yi yoklar.
void rfidGuncelle();
