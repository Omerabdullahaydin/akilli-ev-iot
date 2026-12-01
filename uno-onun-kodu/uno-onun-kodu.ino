// ============================================================================
//  Alarm + WS2812B + MQ-5 + LDR Sistemi  —  köprüye bağlanabilen sürüm
// ============================================================================
//
//  BU DOSYA NEDİR?
//  Donanım ekibinin test edilmiş Arduino kodunun AYNISI; üstüne yalnızca
//  laptoptaki Python köprüsüyle konuşmak için "seri JSON protokolü" eklendi.
//
//  DEĞİŞMEYENLER (onun kodundaki gibi)
//    * Pinler, eşikler (mesafe 25 cm, gaz 400, ışık 600), LED sayısı.
//    * Alarm mantığı: mesafe ya da gaz tetiklerse alarm, buton susturur,
//      tehlike geçip 2,5 sn dolunca alarm yeniden kurulur.
//    * Buzzer sesi: tone() ile 1800 / 1200 Hz, 180 ms'de bir değişir.
//    * Şerit: alarmda kırmızı; alarm yokken ışık >= 600 ise yeşil, değilse mavi.
//
//  DEĞİŞENLER (ve nedenleri)
//    1) Seri hız 9600 -> 115200. Köprü 115200 konuşur.
//    2) Her 300 ms'de yazılan düz metin satırı kapatıldı (METIN_CIKTISI 0).
//       Köprü her satırı JSON bekler; karışık metin gelmesin diye.
//    3) Şerit LED, rengi DEĞİŞMEDİKÇE yeniden yazılmıyor. NeoPixel yazarken
//       kesmeler kapanır; her turda yazılırsa 115200'lük seri porttan gelen
//       komutların baytları kaçabilir.
//    4) EKLENDİ: laptop komutları (ping, status, light, rgb, all_off, arm,
//       siren, silence, lcd, config) ve hello / state / event / ack mesajları.
//       Ayrıntı: PROTOKOL.md
//
//  BU KARTTA OLMAYANLAR (donanım yok): sıcaklık, PIR, kapı, LCD, RFID.
//    state'te temp = null, motion = false, door_open = false gider.
//    Nem modülü donanımdan çıkarıldı; onun kodundaki NEM_PIN (D2) kaldırıldı.
//    D2 artık boş.
//
//  Kütüphane: Adafruit NeoPixel (Arduino IDE > Kütüphane Yöneticisi).
// ============================================================================

#include <Adafruit_NeoPixel.h>

// ---- Onun kodundaki pinler ve sabitler (DEĞİŞTİRME) -------------------------
const int TRIG_PIN = 3;
const int BUZZER_PIN = 4;
const int ECHO_PIN = 5;
const int BUTON_PIN = 6;
const int LED_PIN = 8;
const int MQ5_PIN = A0;
const int LDR_PIN = A2;

const int LED_SAYISI = 30;
float esikMesafeCm = 25.0;            // onda const; config komutu değiştirebilsin diye değişken
int gazEsikDegeri = 400;              // onda const; aynı sebep
const int ISIK_ESIK_DEGERI = 600;
const unsigned long YENIDEN_KURMA_MS = 2500;
const int SES_MODU = 1;

// ---- Köprü protokolü ayarları -----------------------------------------------
#define METIN_CIKTISI 0               // 1 yaparsan eski düz metin satırı da yazılır
const unsigned long STATE_ARALIK_MS = 2000;
const int MAKS_SATIR = 160;           // PROTOKOL.md: en fazla 160 bayt

Adafruit_NeoPixel serit(LED_SAYISI, LED_PIN, NEO_GRB + NEO_KHZ800);

int alarmAktif = 0;
int susturuldu = 0;
unsigned long susturmaZamani = 0;
unsigned long sonYazdirma = 0;
unsigned long oncekiSesZamani = 0;
bool sesDurumu = false;

// ---- Köprü için ek durum ----------------------------------------------------
bool lapAktif = false;                // laptop şerit rengini kendisi mi belirliyor?
uint8_t lapR = 0, lapG = 0, lapB = 0; // laptopun istediği renk
int sonSeviye = 100;                  // "son sıfır olmayan parlaklık" (light on:true için)
int lapSeviye = 0;                    // state'teki "lamp" (laptop beyaz ışık seviyesi)
bool armedMi = false;
bool sirenIstek = false;
bool oncekiGaz = false, oncekiMesafe = false;
unsigned long sonState = 0;
uint32_t sonSeritRenk = 0xFFFFFFFF;   // şeride en son yazılan renk (önbellek)
uint8_t gorR = 0, gorG = 0, gorB = 0; // şeritte şu an görünen renk (state "rgb")

char satir[MAKS_SATIR + 1];
int satirUzunluk = 0;
bool satirTasti = false;

// ---- Onun fonksiyonları (yalnızca "değişmedi ise yazma" önbelleği eklendi) ---
void seritRenkAyarla(uint32_t renk) {
  if (renk == sonSeritRenk) return;   // EKLENDİ: aynı rengi tekrar yazma
  sonSeritRenk = renk;
  gorR = (renk >> 16) & 0xFF;
  gorG = (renk >> 8) & 0xFF;
  gorB = renk & 0xFF;
  for (int i = 0; i < LED_SAYISI; i++) {
    serit.setPixelColor(i, renk);
  }
  serit.show();
}

float mesafeOlcCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  long sure = pulseIn(ECHO_PIN, HIGH, 30000);
  if (sure == 0) {
    return -1.0;
  }
  return (sure * 0.0343) / 2.0;
}

void alarmSesiniGuncelle(unsigned long simdi) {
  if (SES_MODU == 1) {
    if (simdi - oncekiSesZamani >= 180) {
      oncekiSesZamani = simdi;
      sesDurumu = !sesDurumu;
      tone(BUZZER_PIN, sesDurumu ? 1800 : 1200);
    }
  } else if (SES_MODU == 2) {
    if (simdi - oncekiSesZamani >= 200) {
      oncekiSesZamani = simdi;
      sesDurumu = !sesDurumu;
      if (sesDurumu) {
        tone(BUZZER_PIN, 1000);
      } else {
        noTone(BUZZER_PIN);
        digitalWrite(BUZZER_PIN, LOW);
      }
    }
  }
}

// Onun loop() içindeki "buton basıldı" bloğu; laptop `silence` komutu da kullansın diye fonksiyona alındı.
void sustur(unsigned long simdi) {
  alarmAktif = 0;
  susturuldu = 1;
  susturmaZamani = simdi;
  sesDurumu = false;
  noTone(BUZZER_PIN);
  digitalWrite(BUZZER_PIN, LOW);
}

// ============================================================================
//  KÖPRÜ PROTOKOLÜ (JSON satırları) — ArduinoJson kullanmadan, elle ayrıştırma
// ============================================================================

// ham dizesinde "ad": alanını bulur, ":" sonrasının başlangıcını döndürür (yoksa nullptr)
const char* alanBul(const char* ham, const char* ad) {
  char kalip[20];
  snprintf(kalip, sizeof(kalip), "\"%s\"", ad);
  const char* p = strstr(ham, kalip);
  if (!p) return nullptr;
  p += strlen(kalip);
  while (*p == ' ') p++;
  if (*p != ':') return nullptr;
  p++;
  while (*p == ' ') p++;
  return p;
}

// Sonuç: 0 = alan yok, 1 = tamam, -1 = alan var ama sayı değil / ondalıklı
int tamSayiOku(const char* ham, const char* ad, long &deger) {
  const char* p = alanBul(ham, ad);
  if (!p) return 0;
  char* son;
  long v = strtol(p, &son, 10);
  if (son == p || *son == '.' || *son == 'e' || *son == 'E') return -1;
  deger = v;
  return 1;
}

// Sonuç: 0 = alan yok, 1 = tamam, -1 = true/false değil
int boolOku(const char* ham, const char* ad, bool &deger) {
  const char* p = alanBul(ham, ad);
  if (!p) return 0;
  if (strncmp(p, "true", 4) == 0) { deger = true; return 1; }
  if (strncmp(p, "false", 5) == 0) { deger = false; return 1; }
  return -1;
}

void ackGonder(long id, bool ok, const char* hata) {
  Serial.print(F("{\"type\":\"ack\",\"id\":"));
  Serial.print(id);
  Serial.print(F(",\"ok\":"));
  Serial.print(ok ? F("true") : F("false"));
  if (!ok) {
    Serial.print(F(",\"err\":\""));
    Serial.print(hata);
    Serial.print('"');
  }
  Serial.println('}');
}

void alarmOlayiGonder(const char* tur, bool acik) {
  Serial.print(F("{\"type\":\"event\",\"name\":\"alarm\",\"kind\":\""));
  Serial.print(tur);
  Serial.print(F("\",\"on\":"));
  Serial.print(acik ? F("true") : F("false"));
  Serial.println('}');
}

void stateGonder(float mesafe, int gaz, int isik) {
  bool gazVar = (gaz >= gazEsikDegeri);
  bool yakinVar = (mesafe > 0 && mesafe <= esikMesafeCm);
  Serial.print(F("{\"type\":\"state\",\"node\":\"A\",\"temp\":null,\"dist_cm\":"));
  if (mesafe < 0) Serial.print(F("null")); else Serial.print((int)(mesafe + 0.5));
  Serial.print(F(",\"motion\":false,\"door_open\":false,\"gas\":"));
  Serial.print(gaz);
  Serial.print(F(",\"light\":"));
  Serial.print((int)((long)isik * 100L / 1023L));
  Serial.print(F(",\"armed\":"));
  Serial.print(armedMi ? F("true") : F("false"));
  Serial.print(F(",\"alarms\":["));
  if (gazVar) Serial.print(F("\"gas\""));
  if (gazVar && yakinVar) Serial.print(',');
  if (yakinVar) Serial.print(F("\"near\""));
  Serial.print(F("],\"silenced\":"));
  Serial.print(susturuldu ? F("true") : F("false"));
  Serial.print(F(",\"siren\":"));
  Serial.print(sirenIstek ? F("true") : F("false"));
  // lamp: şeridin beyaz ışık seviyesi (0-100) = en parlak kanal / 255
  int enParlak = max(gorR, max(gorG, gorB));
  Serial.print(F(",\"lamp\":"));
  Serial.print((int)((long)enParlak * 100L / 255L));
  Serial.print(F(",\"rgb\":["));
  Serial.print(gorR); Serial.print(',');
  Serial.print(gorG); Serial.print(',');
  Serial.print(gorB);
  Serial.println(F("],\"warming\":false}"));
}

// Laptop rengi hemen şeride yazılsın (state komuttan hemen sonra gidiyor, eski renk görünmesin).
// Alarm varken şerit kırmızı kalır; laptop rengi alarm bitince uygulanır.
void seritiHemenGuncelle() {
  if (alarmAktif == 0) seritRenkAyarla(serit.Color(lapR, lapG, lapB));
}

// Tek bir komut satırını işler. Dönüş: komuttan sonra state gönderilsin mi?
bool komutIsle(const char* ham, float mesafe, int gaz, int isik, unsigned long simdi) {
  long id = 0;
  tamSayiOku(ham, "id", id);

  const char* c = alanBul(ham, "cmd");
  if (!c || *c != '"') { ackGonder(id, false, "bad_json"); return false; }
  c++;
  char cmd[12];
  int n = 0;
  while (*c && *c != '"' && n < (int)sizeof(cmd) - 1) cmd[n++] = *c++;
  cmd[n] = 0;
  if (*c != '"') { ackGonder(id, false, "unknown_cmd"); return false; }

  if (!strcmp(cmd, "ping")) { ackGonder(id, true, nullptr); return false; }
  if (!strcmp(cmd, "status")) { ackGonder(id, true, nullptr); return true; }

  if (!strcmp(cmd, "light")) {
    long seviye = 0; bool acik = false;
    int s = tamSayiOku(ham, "level", seviye);
    int o = boolOku(ham, "on", acik);
    if (s == 1) {
      if (seviye < 0 || seviye > 100) { ackGonder(id, false, "bad_arg"); return false; }
    } else if (s == -1) {
      ackGonder(id, false, "bad_arg"); return false;
    } else if (o == 1) {
      seviye = acik ? sonSeviye : 0;
    } else {
      ackGonder(id, false, "bad_arg"); return false;   // ikisi de yok ya da hatalı
    }
    if (seviye > 0) sonSeviye = (int)seviye;
    lapSeviye = (int)seviye;
    uint8_t v = (uint8_t)((seviye * 255L) / 100L);
    lapR = lapG = lapB = v;
    lapAktif = true;
    seritiHemenGuncelle();
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "rgb")) {
    long r, g, b;
    if (tamSayiOku(ham, "r", r) != 1 || tamSayiOku(ham, "g", g) != 1 || tamSayiOku(ham, "b", b) != 1 ||
        r < 0 || r > 255 || g < 0 || g > 255 || b < 0 || b > 255) {
      ackGonder(id, false, "bad_arg"); return false;
    }
    lapR = r; lapG = g; lapB = b;
    lapAktif = true;
    seritiHemenGuncelle();
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "all_off")) {
    lapR = lapG = lapB = 0; lapSeviye = 0; lapAktif = true;
    seritiHemenGuncelle();
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "arm")) {
    bool acik;
    if (boolOku(ham, "on", acik) != 1) { ackGonder(id, false, "bad_arg"); return false; }
    armedMi = acik;
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "siren")) {
    bool acik;
    if (boolOku(ham, "on", acik) != 1) { ackGonder(id, false, "bad_arg"); return false; }
    sirenIstek = acik;
    if (!acik && alarmAktif == 0) {
      sesDurumu = false; noTone(BUZZER_PIN); digitalWrite(BUZZER_PIN, LOW);
    }
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "silence")) {
    sirenIstek = false;
    sustur(simdi);
    ackGonder(id, true, nullptr);
    return true;
  }

  if (!strcmp(cmd, "lcd")) { ackGonder(id, false, "disabled"); return false; }   // bu kartta LCD yok

  if (!strcmp(cmd, "config")) {
    long g, nc, ft;
    int rg = tamSayiOku(ham, "gas", g);
    int rn = tamSayiOku(ham, "near_cm", nc);
    int rf = tamSayiOku(ham, "fire_temp", ft);
    if (rg == 0 && rn == 0 && rf == 0) { ackGonder(id, false, "bad_arg"); return false; }
    if (rg == -1 || rn == -1 || rf == -1 ||
        (rg == 1 && (g < 0 || g > 1023)) || (rn == 1 && (nc < 5 || nc > 200)) || (rf == 1 && (ft < 0 || ft > 50))) {
      ackGonder(id, false, "bad_arg"); return false;
    }
    if (rg == 1) gazEsikDegeri = (int)g;
    if (rn == 1) esikMesafeCm = (float)nc;
    // fire_temp: bu kartta sıcaklık sensörü yok; geçerliyse kabul edilir, kullanılmaz.
    ackGonder(id, true, nullptr);
    return false;
  }

  ackGonder(id, false, "unknown_cmd");
  return false;
}

// Seri porttan gelen baytları satır satır toplar; satır bitince işler.
void seriOku(float mesafe, int gaz, int isik, unsigned long simdi) {
  while (Serial.available() > 0) {
    char ch = (char)Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      if (satirTasti) {
        ackGonder(0, false, "too_long");
      } else if (satirUzunluk > 0) {
        satir[satirUzunluk] = 0;
        if (komutIsle(satir, mesafe, gaz, isik, simdi)) stateGonder(mesafe, gaz, isik);
      }
      satirUzunluk = 0;
      satirTasti = false;
      continue;
    }
    if (satirTasti) continue;
    if (satirUzunluk >= MAKS_SATIR) { satirTasti = true; continue; }
    satir[satirUzunluk++] = ch;
  }
}

void setup() {
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(BUTON_PIN, INPUT_PULLUP);
  pinMode(MQ5_PIN, INPUT);
  pinMode(LDR_PIN, INPUT);

  serit.begin();
  serit.setBrightness(40);
  seritRenkAyarla(serit.Color(0, 0, 255));

  Serial.begin(115200);                                   // onda 9600'dü
  Serial.println(F("{\"type\":\"hello\",\"node\":\"A\",\"fw\":\"onun-kodu-1\",\"proto\":1}"));
}

void loop() {
  float mesafe = mesafeOlcCm();
  int gazDegeri = analogRead(MQ5_PIN);
  int isikDegeri = analogRead(LDR_PIN);
  bool butonBasili = (digitalRead(BUTON_PIN) == LOW);
  unsigned long simdi = millis();

  bool mesafeTetik = (mesafe > 0 && mesafe <= esikMesafeCm);
  bool gazTetik = (gazDegeri >= gazEsikDegeri);
  bool algilandi = (mesafeTetik || gazTetik);

  seriOku(mesafe, gazDegeri, isikDegeri, simdi);          // EKLENDİ: laptop komutları

  if (butonBasili) {
    sustur(simdi);
  }

  if (!butonBasili && susturuldu == 1 && !algilandi && (simdi - susturmaZamani >= YENIDEN_KURMA_MS)) {
    susturuldu = 0;
  }

  if (algilandi && susturuldu == 0) {
    alarmAktif = 1;
  }

  // EKLENDİ: tehlike bittiğinde alarm kendiliğinden kapansın (onun kodunda alarm,
  // butona basılana kadar açık kalıyordu; o davranış korunuyor, bu satır YOK).

  // EKLENDİ: alarm türü değişince laptopa olay gönder
  if (gazTetik != oncekiGaz) { oncekiGaz = gazTetik; alarmOlayiGonder("gas", gazTetik); }
  if (mesafeTetik != oncekiMesafe) { oncekiMesafe = mesafeTetik; alarmOlayiGonder("near", mesafeTetik); }

  if (alarmAktif == 1) {
    seritRenkAyarla(serit.Color(255, 0, 0));
    alarmSesiniGuncelle(simdi);
  } else {
    if (sirenIstek) {
      alarmSesiniGuncelle(simdi);                         // EKLENDİ: laptop sireni
    } else {
      sesDurumu = false;
      noTone(BUZZER_PIN);
      digitalWrite(BUZZER_PIN, LOW);
    }

    if (lapAktif) {
      seritRenkAyarla(serit.Color(lapR, lapG, lapB));     // EKLENDİ: laptop şerit rengi
    } else if (isikDegeri >= ISIK_ESIK_DEGERI) {
      seritRenkAyarla(serit.Color(0, 255, 0));
    } else {
      seritRenkAyarla(serit.Color(0, 0, 255));
    }
  }

  if (simdi - sonState >= STATE_ARALIK_MS) {
    sonState = simdi;
    stateGonder(mesafe, gazDegeri, isikDegeri);
  }

#if METIN_CIKTISI
  if (simdi - sonYazdirma >= 300) {
    sonYazdirma = simdi;
    Serial.print("Mesafe: ");
    if (mesafe < 0) {
      Serial.print("Yok");
    } else {
      Serial.print(mesafe, 1);
      Serial.print(" cm");
    }
    Serial.print(" | Gaz(A0): ");
    Serial.print(gazDegeri);
    Serial.print(" | Isik(A2): ");
    Serial.print(isikDegeri);
    Serial.print(" | Alarm: ");
    Serial.println(alarmAktif);
  }
#endif
}
