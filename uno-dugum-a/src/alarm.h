// ============================================================================
//  alarm.h  —  Yerel acil durum alarmı, siren, susturma ve güvenlik modu
// ============================================================================
//
//  BU DOSYA NE İŞE YARAR?
//  ----------------------
//  alarm.cpp, sensör değerlerine bakıp YANGIN ve GAZ KAÇAĞI
//  durumlarını kendi kendine tespit eder ve buzzer'ı öttürür.
//
//  NEDEN KARTIN KENDİSİ KARAR VERİYOR? (GÜVENLİK!)
//  -----------------------------------------------
//  Sistemin "beyni" laptop olsa da acil durum kararı Arduino'da verilir.
//  Çünkü laptoptaki Python programı çökebilir, donabilir veya hiç
//  çalıştırılmamış olabilir. Gaz kaçağı tam o anda olursa kimse uyarılmaz.
//  Arduino ise basit, tek işe odaklı ve güvenilirdir: ENERJİSİ OLDUĞU
//  SÜRECE alarmı çalar.
//  DİKKAT: Bizim kurulumda UNO elektriğini laptopun USB'sinden alıyor. USB
//  kablosu çıkarsa veya laptop tamamen kapanıp USB'ye güç vermezse UNO da
//  kapanır ve alarm ÇALAMAZ. Gerçek bağımsızlık için UNO'nun ayrı bir güç
//  kaynağından (ör. DC jakından 7-12V adaptör) beslenmesi gerekir.
//  Laptop varsa ona da "alarm" olayı
//  gönderilir (bildirim, sesli uyarı vb. onun işi), ama alarmın çalması
//  laptopa BAĞLI DEĞİLDİR.
//
//  FONKSİYONLARLA ERİŞİM
//  ---------------------
//  sensorler.h'de veriyi "extern" ile doğrudan açmıştık. Burada farklı
//  yaptık: alarm durumları alarm.cpp içinde "static" (gizli) değişkenlerde
//  duruyor; diğer dosyalar yalnızca aşağıdaki fonksiyonlarla okuyup
//  değiştirebiliyor. Neden? Alarm durumu güvenlik açısından kritik; başka
//  bir dosyanın yanlışlıkla "yangin = false" yazıp alarmı susturması
//  mümkün olmasın. Değişiklik yalnızca kurallara uygun fonksiyonlardan geçer.
//
//  Okuma sırası: sensorler.cpp -> BU DOSYA -> alarm.cpp -> ekran.h
// ============================================================================

#pragma once
#include <Arduino.h>

// setup() içinde bir kez: buzzer pinini ayarlar ve HEMEN susturur.
void alarmBaslat();

// loop() içinde sürekli: alarm kurallarını uygular, buzzer ritmini yürütür.
void alarmGuncelle();

// --- Laptop komutları için ---
void guvenlikModuAyarla(bool acik);   // "arm" komutu
void sirenAyarla(bool acik);          // "siren" komutu
void alarmiSustur();                  // "silence" komutu

// --- Durum sorgulama (state mesajı ve LCD için) ---
bool guvenlikModuAcik();
bool sirenAcik();
bool susturuldu();
unsigned long susturmaKalanDakika();  // LCD'de "Susturuldu 4 dk" yazmak için

bool yanginAlarmi();
bool gazAlarmi();     // DİKKAT: yangın varken de true olabilir (bkz. alarm.cpp)
bool yakinAlarmi();   // HC-SR04: cisim eşikten yakın
bool herhangiAlarmVar();
