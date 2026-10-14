// =============================================================================
//  seri_protokol.h  -  Laptoptan gelen komutlar: "NELER VAR" listesi
// =============================================================================
//
//  BU DOSYA NEDİR?
//    seri_protokol.cpp'nin dışarıya açtığı tek fonksiyonun listesi.
//    Bu modül laptoptan gelen karakterleri toplar, bir satır tamamlanınca
//    JSON olarak çözer, komutu uygular ve cevabı (ack, gerekirse state) yollar.
//
//  KİM KULLANIYOR?
//    main.cpp -> seriProtokolGuncelle() (loop() içinde, her turda)
//
//  Bu modül diğer modüllerin hepsini kullanır:
//    aktuatorler.h (ışık, RGB, fan, röle), perde.h (perde), mesajlar.h (cevaplar)
// =============================================================================

#pragma once

// loop() içinde sürekli çağrılır. Seri porttan gelmiş karakterleri okur;
// satır sonu ("\n") gelince o satırdaki komutu işler. Hiç beklemez:
// okunacak karakter yoksa hemen çıkar.
void seriProtokolGuncelle();
