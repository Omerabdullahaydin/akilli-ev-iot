// ============================================================================
//  kilit_rfid.h  —  Servo kilit göstergesi ve RFID kart okuyucu
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  İki "kapı" parçası burada:
//   - SERVO KİLİT: Laptop {"cmd":"lock","open":true} gönderince servo
//     KILIT_ACIK_ACI (90°) konumuna, false gelince KILIT_KAPALI_ACI (0°)
//     konumuna döner. Prototipte gerçek kilit değil, bir "gösterge"dir.
//   - RFID (RC522): Okuyucuya kart/anahtarlık yaklaştırılınca kartın
//     numarasını (UID) laptopa {"type":"event","name":"rfid","uid":"..."}
//     olarak gönderir.
//
//  DİKKAT — İŞ BÖLÜMÜ: Bu kart, okutulan kartın "doğru" olup olmadığına
//  KARAR VERMEZ. Yalnızca numarayı bildirir. Kartı tanıyıp kilidi açma
//  kararı laptoptaki Modül 5'in (güvenlik) işidir; karar verince bize
//  "lock" komutu gönderir.
//
//  Okuma sırası: ekran.cpp -> BU DOSYA -> kilit_rfid.cpp
// ============================================================================

#pragma once
#include <Arduino.h>

// setup() içinde bir kez: RFID okuyucuyu başlatır, servoyu kapalı konuma getirir.
void kilitRfidBaslat();

// loop() içinde sürekli: servoyu zamanı gelince bırakır, RFID'yi yoklar.
void kilitRfidGuncelle();

// "lock" komutu: true = açık konum, false = kapalı konum.
void kilidiAyarla(bool acik);

// Kilit şu an açık konumda mı? ("state" mesajındaki lock_open)
bool kilitAcik();
