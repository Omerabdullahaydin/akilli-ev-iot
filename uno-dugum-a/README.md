# Düğüm A — Arduino UNO: Sensörler ve Yerel Acil Durum Alarmı

Bu klasör, **"Yapay Zekâ Destekli Akıllı Ev Arkadaşı"** projesinin **Modül 2 (Akıllı Ev ve IoT Kontrol)** kısmındaki **Arduino UNO** kartının programıdır (firmware). Bu README'yi, kodu hiç görmemiş biri baştan sona kendi başına kurabilsin diye yazdık: klasörlerin neden böyle olduğu, hangi dosyanın ne işe yaradığı, kartın nasıl yükleneceği, sensörlerin nasıl ayarlanacağı ve elle nasıl komut gönderileceği burada.

> **En kısa yol:** 1) [Kurulum](#5-kurulum-sıfırdan) → 2) `test_blink` ile kartı dene → 3) [Donanımı adım adım kur](#7-donanımı-adım-adım-kurma) → 4) Ana programı (`uno`) yükle → 5) [Elle komut gönder](#10-ana-programı-çalıştırma-ve-elle-komut-gönderme).

---

## İçindekiler

1. [Bu klasör ne işe yarar?](#1-bu-klasör-ne-işe-yarar)
2. [Proje kökünün yapısı](#2-proje-kökünün-yapısı)
3. [Bu klasörün iskeleti (ve sıfırdan nasıl kurulur)](#3-bu-klasörün-iskeleti-ve-sıfırdan-nasıl-kurulur)
4. [Kodu okuma sırası](#4-kodu-okuma-sırası)
5. [Kurulum (sıfırdan)](#5-kurulum-sıfırdan)
6. [Env'ler: derleme tarifleri](#6-envler-derleme-tarifleri)
7. [Donanımı adım adım kurma](#7-donanımı-adım-adım-kurma)
8. [Özellik bayrakları: henüz takılmayan parçalar](#8-özellik-bayrakları-henüz-takılmayan-parçalar)
9. [Kalibrasyon](#9-kalibrasyon)
10. [Ana programı çalıştırma ve elle komut gönderme](#10-ana-programı-çalıştırma-ve-elle-komut-gönderme)
11. [Kartın gönderdiği mesajlar](#11-kartın-gönderdiği-mesajlar)
12. [Yerel acil durum alarmı](#12-yerel-acil-durum-alarmı-laptop-olmadan)
13. [LCD ekranda ne görürsün?](#13-lcd-ekranda-ne-görürsün)
14. [Zamanlama: neden hiç delay() yok?](#14-zamanlama-neden-hiç-delay-yok)
15. [Bellek (RAM / Flash)](#15-bellek-ram--flash)
16. [Sorun giderme](#16-sorun-giderme)
17. [Küçük sözlük](#17-küçük-sözlük)

---

## 1. Bu klasör ne işe yarar?

Projede bir "beyin" (laptop) ve iki "el-göz" (Arduino kartları) var:

```
                 [ Telefon / mobil uygulama ]
                              |
          [ LAPTOP = BEYİN (Python) ]
          yapay zekâ, ses, senaryo motoru, mobil API
          kopru/  -> Arduino'larla konuşan Python paketi
                 |                         |
          USB (seri port)            USB (seri port)
          satır satır JSON           satır satır JSON
                 |                         |
   [ DÜĞÜM A: Arduino UNO ]      [ DÜĞÜM B: Arduino NANO ]
   SENSÖRLER + yerel alarm       AKTÜATÖRLER (ışık, RGB,
   (BU KLASÖR)                   fan, perde, röle)
```

Wi-Fi veya MQTT yok; iki kart da laptopa **USB kablosuyla** bağlı. Konuşma kuralları proje kökündeki **[`PROTOKOL.md`](../PROTOKOL.md)** dosyasında yazar (bu "sözleşme"dir; firmware, Python köprüsü ve simülatör ona uyar).

### Bu firmware NE yapar?

- **Sensörleri okur:** sıcaklık-nem (DHT11), hareket (PIR), kapı (düğme), mesafe (HC-SR04), gaz (MQ-2), su seviyesi, ışık (LDR), ses, RFID kart.
- **Olayları laptopa bildirir:** "kapı açıldı", "hareket var", "kapıya biri yaklaştı", "alkış", "kart okutuldu", "gaz alarmı başladı"...
- **Her 2 saniyede bir** bütün durumu tek satırda (`state`) gönderir.
- **Laptoptan gelen komutları uygular:** güvenlik modu, siren, susturma, servo kilit, LCD mesajı, eşik ayarı.
- **Yangın / gaz kaçağı / su baskınında laptop OLMASA BİLE buzzer'ı öttürür** ve LCD'de uyarı gösterir (güvenlik için; bkz. [Bölüm 12](#12-yerel-acil-durum-alarmı-laptop-olmadan)).

### Bu firmware NE YAPMAZ? (iş bölümü — önemli)

**RFID kartının doğru olup olmadığını kontrol etmek, sesli şifre, "eve biri geldi → şifre iste", "izinsiz giriş → siren çal" gibi alarm/güvenlik senaryoları Modül 5'in (Güvenlik) işidir ve laptopta çalışır.** Bu firmware yalnızca **donanım sürücülerini** (sensörü okumak, servoyu döndürmek, buzzer'ı öttürmek) ve **olayları** (`rfid`, `approach`, `intrusion`...) sağlar. Örneğin:

- Kart okutulunca kart yalnızca `{"type":"event","name":"rfid","uid":"DEADBEEF"}` gönderir. "Bu kart ev halkından mı?" kararını Modül 5 verir; kapıyı açmak isterse `{"cmd":"lock","open":true}` yollar.
- Güvenlik modu açıkken kapı açılırsa kart `intrusion` olayı gönderir ama **kendiliğinden siren çalmaz**. Sireni çalmak için laptop `{"cmd":"siren","on":true}` gönderir.
- Kartın kendi başına karar verdiği TEK şey, hayati tehlike olan **yangın / gaz / su** alarmıdır.

---

## 2. Proje kökünün yapısı

```
akilli-ev-iot/
├── README.md          <- Projenin giriş kapısı: genel resim, hangi belge ne zaman okunur
├── REHBER.md          <- Öğrenme rehberi: projeyi "sıfırdan kendim kuruyormuşum gibi" anlatır
├── PROTOKOL.md        <- Laptop ile kartlar arasındaki SÖZLEŞME (önce bunu oku)
├── WOKWI.md           <- Kartsız, bilgisayarda simülasyon kılavuzu
├── DONANIM.md         <- Donanım kurulumu: malzemeler, güvenlik, adım adım kablolama
├── kopru/             <- Laptop tarafı: Arduino'larla konuşan Python paketi
├── nano-dugum-b/      <- Düğüm B: Arduino NANO (aktüatörler)
└── uno-dugum-a/       <- Düğüm A: Arduino UNO (BU KLASÖR)
```

Bütün projenin ayrıntılı ağacı (her dosyanın tek satırlık açıklamasıyla) kökteki
[`README.md`, bölüm 3](../README.md#3-klasör-ağacı)'te. Projeye yeni başlıyorsan
önce [`REHBER.md`](../REHBER.md)'yi, parçaları takmaya başlarken de
[`DONANIM.md`](../DONANIM.md)'yi oku.

---

## 3. Bu klasörün iskeleti (ve sıfırdan nasıl kurulur)

```
uno-dugum-a/
├── platformio.ini            Derleme tarifi: hangi kart, hangi kütüphaneler, hangi env'ler
├── README.md                 Bu dosya
├── wokwi.toml                Wokwi simülatörü ayarı      (bkz. ../WOKWI.md)
├── diagram.json              Wokwi sanal devre şeması     (bkz. ../WOKWI.md)
│
├── include/
│   └── config.h              TÜM pinler, alarm eşikleri, süreler, özellik bayrakları
│
├── src/                      ANA PROGRAM (firmware)
│   ├── main.cpp              setup() ve loop(): her şeyin başladığı yer
│   ├── json_yazici.h/.cpp    Seri porta JSON mesajını parça parça yazan yardımcılar
│   ├── seri_protokol.h/.cpp  Komutları okuma/çalıştırma, ack, state, hello
│   ├── sensorler.h/.cpp      Sensör okuma, olaylar (motion, door, approach, clap, intrusion)
│   ├── alarm.h/.cpp          Yangın/gaz/su kuralları, buzzer ritimleri, siren, susturma
│   ├── ekran.h/.cpp          16x2 LCD: durum ekranı, alarm ekranı, geçici mesaj
│   ├── kilit_rfid.h/.cpp     Servo kilit göstergesi ve RFID okuyucu
│   │
│   └── testler/              PARÇA TESTLERİ (ana programa dahil DEĞİL)
│       ├── test_blink.cpp        kart ve yükleme çalışıyor mu (kablo yok)
│       ├── test_dht.cpp          sıcaklık-nem
│       ├── test_pir.cpp          hareket
│       ├── test_mesafe.cpp       HC-SR04
│       ├── test_buzzer.cpp       buzzer ve alarm ritimleri
│       ├── test_kapi.cpp         kapı düğmesi, INPUT_PULLUP, debounce
│       ├── test_mq2.cpp          gaz: ısınma + kalibrasyon
│       ├── test_su.cpp           su: kalibrasyon
│       ├── test_ldr.cpp          ışık: kalibrasyon
│       ├── test_ses.cpp          ses/alkış: kalibrasyon
│       ├── test_i2c_tarayici.cpp LCD'nin I2C adresini bulur
│       ├── test_lcd.cpp          LCD
│       ├── test_servo.cpp        servo
│       └── test_rfid.cpp         RFID, kart numaralarını yazdırır
│
└── .pio/                     PlatformIO'nun KENDİ oluşturduğu klasör (derleme çıktıları,
                              indirilen kütüphaneler). Elle düzenleme. Silersen bir sonraki
                              derlemede yeniden oluşur. Git kullanırsan bunu ekleme.
```

### Bu iskeleti ben sıfırdan nasıl kurardım?

1. **Klasörü oluştur ve PlatformIO projesi başlat.** VS Code'da PlatformIO simgesi → *New Project* → Board: *Arduino Uno*, Framework: *Arduino*. Ya da komut satırında:
   `pio project init --board uno`
   Bu komut standart iskeleti kurar: `platformio.ini`, `include/`, `src/`, `lib/`, `test/`.
2. **Standart klasörlerin anlamı:**
   - `src/` — programın `.cpp` dosyaları. PlatformIO buradaki her şeyi derler.
   - `include/` — `.h` (başlık) dosyaları. Buradakiler her yerden `#include "config.h"` diye bulunur. `config.h`'yi buraya koyduk çünkü **hem ana program hem testler** onu kullanıyor.
   - `lib/` — projeye özel kütüphaneler için. **Kullanmadık**, çünkü bütün kütüphaneleri `platformio.ini`'deki `lib_deps` ile internetten sabit sürümle indiriyoruz.
   - `test/` — PlatformIO'nun *otomatik birim testleri* (`pio test`) için. **Kullanmadık**, çünkü bizim testlerimiz otomatik değil: gerçek donanım ister ve sonucu sen gözünle/kulağınla kontrol edersin. Bu yüzden onları ayrı küçük programlar olarak `src/testler/` içine koyduk.
3. **`platformio.ini`'yi yaz** (ayrıntılı yorumlar dosyanın içinde): ortak ayarları `[uno_ortak]` bölümüne, her programı ayrı bir `[env:...]` bölümüne koy. `build_src_filter` satırı hangi env'in hangi dosyaları derleyeceğini seçer:
   - Ana program: `+<*> -<testler/>` → "src altındaki her şey, testler hariç".
   - Bir test: `-<*> +<testler/test_dht.cpp>` → "hiçbir şey, sadece bu dosya".
   Neden? Her test kendi `setup()`/`loop()`'una sahip; hepsi birlikte derlenirse "setup iki kez tanımlandı" hatası çıkar.
4. **`include/config.h`'yi yaz:** önce pin planı, sonra ayarlar. Ayarları `#ifndef ... #define ... #endif` kalıbıyla yaz ki `platformio.ini`'den `-D AYAR=deger` ile değiştirilebilsin.
5. **Her parça için önce bir test programı yaz ve donanımda dene.** Parçanın gerçekten çalıştığını görmeden ana programa ekleme. (Ana program bozuk çalıştığında "kod mu hatalı, kablo mu?" sorusunun cevabını testler verir.)
6. **Ana programı modüllere böl:** her konu bir `.h` + `.cpp` çifti. `.h` = "bu modülde hangi fonksiyonlar var" listesi; `.cpp` = asıl kod. `main.cpp` sadece bu modülleri sırayla çağırır.

---

## 4. Kodu okuma sırası

Dosyaların her birinin en başında "bu dosya ne yapar, hangi kavramları öğreteceğim" açıklaması var. Bu sırayla oku:

| # | Dosya | Ne anlatıyor | İlk kez açıklanan kavramlar |
|---|---|---|---|
| 1 | `include/config.h` | Pin planı, eşikler, bayraklar | `#include`, `#pragma once`, `uint8_t/int/long/unsigned long/bool/float`, `const` ile `#define` farkı, `#ifndef`, `UL` eki |
| 2 | `src/main.cpp` | Programın iskeleti | `setup()` / `loop()`, modüllerin çağrılma sırası |
| 3 | `src/json_yazici.h/.cpp` | JSON mesajını yazmak | JSON, `F()` makrosu ve RAM, `typedef`, işaretçi (`*`), `static` değişken, `Serial.print` |
| 4 | `src/seri_protokol.h/.cpp` | Komut okuma ve cevap | seri port / baud, satır tamponu, ArduinoJson, `enum`, referans (`&`), `nullptr`, `PSTR`/`strcmp_P`, `#if`/`#else`, `\|\|` (veya) ve `&&` (ve), `while` döngüsü, `++`, `continue` |
| 5 | `src/sensorler.h/.cpp` | Sensör okuma ve olaylar | `struct`, `extern`, **`millis()` ile engellemeyen kod**, `pinMode/digitalRead/analogRead`, `INPUT_PULLUP`, **debounce**, `pulseIn`, tepe değer takibi |
| 6 | `src/alarm.h/.cpp` | Acil durum kuralları | **durum makinesi** (alarmın KAPALI / AÇIK / BİTİŞ SAYIYOR hâlleri), histerezisin uygulanması (tanımı `config.h`'de), buzzer ritmi |
| 7 | `src/ekran.h/.cpp` | LCD | I2C, C metinleri (`char[]`, `'\0'`), `snprintf`, `dtostrf` |
| 8 | `src/kilit_rfid.h/.cpp` | Servo ve RFID | PWM, servo darbesi, `attach/detach`, SPI, onaltılık (hex) sayılar |
| 9 | `src/testler/*.cpp` | Parça testleri | her biri tek başına okunabilir, kısa programlar |

---

## 5. Kurulum (sıfırdan)

### Gerekenler

- **VS Code** ve içine **PlatformIO IDE** eklentisi (Extensions → "PlatformIO IDE" ara → Install). PlatformIO, derleyiciyi ve araçları kendisi indirir.
- Bir USB kablosu (UNO için A-B tipi "yazıcı kablosu").
- Ucuz klon UNO'larda USB çipi **CH340** olur; Windows sürücüyü genelde kendisi kurar. Kart "Aygıt Yöneticisi → Bağlantı noktaları (COM ve LPT)" altında `COM3` gibi görünmüyorsa CH340 sürücüsünü kur.

### VS Code ile

1. VS Code → *File → Open Folder* → `akilli-ev-iot\uno-dugum-a` klasörünü aç. (Proje kökünü değil, **bu klasörü** aç; PlatformIO `platformio.ini`'yi açılan klasörde arar.)
2. PlatformIO ilk açılışta kütüphaneleri indirir (biraz bekle).
3. Alttaki mavi durum çubuğunda env seçiciye tıkla (ör. `env:uno`) ve bir env seç.
4. **✓ (Build)**: derle. **→ (Upload)**: karta yükle. **Fiş simgesi (Serial Monitor)**: kartın yazdıklarını gör ve komut yaz.

### Komut satırı ile (PowerShell)

`pio` komutu PATH'te değilse tam yolunu kullan:

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\uno-dugum-a

# Derle (ana program)
& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" run -e uno

# Derle + karta yükle
& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" run -e uno -t upload

# Seri monitörü aç (çıkmak için Ctrl+C)
& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" device monitor -e uno

# Bir test programı: derle + yükle + monitör
& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" run -e test_dht -t upload
& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" device monitor -e test_dht
```

> **İpucu:** Yükleme (upload) yaparken **Serial Monitor açık olmasın**; aynı COM portunu iki program aynı anda kullanamaz ("Access is denied" / "port busy" hatası).
> Birden fazla kart takılıysa port belirt: `--upload-port COM5` / `--port COM5`.

---

## 6. Env'ler: derleme tarifleri

| Env | Ne yapar | Gereken donanım |
|---|---|---|
| `uno` | **Ana firmware** (gerçek kart için) | Hepsi (takılmayanların bayrağını 0 yap, [Bölüm 8](#8-özellik-bayrakları-henüz-takılmayan-parçalar)) |
| `uno_wokwi` | Ana firmware, Wokwi simülatörü için: `DHT22`, RFID kapalı, `LDR_TERS=1` | Yok (bkz. `../WOKWI.md`) |
| `test_blink` | Karttaki LED yanıp söner, "LED YANDI/SONDU" yazar | Sadece kart |
| `test_dht` | Sıcaklık/nem yazar | DHT11 → D2 |
| `test_pir` | 60 sn ısınma sayar, sonra "HAREKET VAR/BITTI" | PIR → D3 |
| `test_mesafe` | "Mesafe: 42 cm" | HC-SR04 → D4, D5 |
| `test_buzzer` | Siren, hızlı ve yavaş alarm ritimlerini sırayla çalar | Buzzer → D6 |
| `test_kapi` | "KAPI ACIK/KAPALI" + zıplama sayacı | Düğme → D7 |
| `test_mq2` | 10 sn'lik ortalama/en düşük/en yüksek gaz değeri | MQ-2 → A0 |
| `test_su` | Su ham değeri ve eşik üstü mü | Su sensörü → A1 |
| `test_ldr` | LDR ham değeri, 0-100 ışık ve çubuk grafik | LDR + 10K → A2 |
| `test_ses` | 250 ms'lik tepe değerleri, "ALKIS!" | Ses sensörü → A3 |
| `test_i2c_tarayici` | I2C'deki cihazların adreslerini listeler | LCD → A4, A5 |
| `test_lcd` | LCD'ye "Merhaba!" ve sayaç yazar | LCD → A4, A5 |
| `test_servo` | Servoyu 0° ↔ 90° götürür getirir | Servo → D8 + **harici 5V** |
| `test_rfid` | Okuyucu sürümünü ve okutulan kartların UID'sini yazar | RC522 → D9-D13 + **3.3V** |

Bütün env'ler `[uno_ortak]` bölümünden türer (`extends = uno_ortak`): kart, hız ve seri monitör ayarları tek yerdedir. Kütüphane sürümleri `[kutuphaneler]` bölümünde sabitlenmiştir; her env yalnızca ihtiyaç duyduğunu alır.

---

## 7. Donanımı adım adım kurma

### Önce güvenlik

- **Prototipte 220V KULLANILMAZ.** Röle bile olsa şebeke elektriğine bağlama.
- Kablo takıp çıkarırken **USB'yi ve harici güç kaynağını çıkar.**
- **RC522 RFID 3.3V ile beslenir.** 5V'a bağlarsan bozulur.
- **Servo harici 5V güç kaynağından beslenir** (USB'nin akımı yetmez; kart resetlenir). Harici kaynağın GND'si ile Arduino'nun GND'si **birleştirilir (ortak GND)**, yoksa servo sinyali anlamaz.
- **MQ-2 gerçek bir gaz güvenlik cihazı değildir.** Prototip/eğitim amaçlıdır.
- Bir sensörü VCC/GND ters takmak onu ısıtıp bozabilir. Takmadan önce iki kez bak.

### Pin planı (takım raporu — değiştirme)

| Parça | UNO pini | Not |
|---|---|---|
| DHT11 (DATA) | D2 | Modül değilse DATA–5V arasına 10K |
| HC-SR501 PIR (OUT) | D3 | |
| HC-SR04 Trig / Echo | D4 / D5 | |
| Aktif buzzer (+) | D6 | |
| Kapı/pencere düğmesi | D7 | diğer ucu GND; direnç gerekmez (INPUT_PULLUP) |
| SG90 servo (sinyal) | D8 | **harici 5V**, ortak GND |
| RC522 RST / SDA(SS) | D9 / D10 | **3.3V** |
| RC522 MOSI / MISO / SCK | D11 / D12 / D13 | SPI, sabit pinler |
| MQ-2 (AO) | A0 | ısınma ister |
| Su seviyesi (S) | A1 | |
| LDR + 10K gerilim bölücü | A2 | 5V–LDR–A2–10K–GND |
| Ses sensörü (AO) | A3 | |
| 16x2 LCD I2C SDA / SCL | A4 / A5 | adres genelde 0x27 veya 0x3F |
| — | D0 / D1 | **USB seri için ayrılmış, BOŞ bırak** |

UNO'da bu planla boş pin kalmıyor. Servo kütüphanesi Timer1'i kullandığı için D9/D10'da `analogWrite` (PWM) çalışmaz; orada zaten PWM kullanmıyoruz.

### Önerilen sıra

Her adımda: parçayı tak → testini yükle → Serial Monitor'da beklenen yazıyı gör → bir sonrakine geç. Her test dosyasının başında bağlantı şeması ve "ne görmelisin" yazar.

1. `test_blink` — kablo yok. Kart, kablo, sürücü, yükleme çalışıyor mu?
2. `test_buzzer` — ses var mı, ritimler doğru mu? Ters çalışıyorsa `BUZZER_OTEN_SEVIYE` → `LOW`.
3. `test_kapi` — düğme.
4. `test_pir` — 1 dk ısınmayı bekle.
5. `test_dht`
6. `test_mesafe`
7. `test_ldr`, `test_su`, `test_ses`, `test_mq2` — bu dördünde **kalibrasyon değerlerini not et** ([Bölüm 9](#9-kalibrasyon)).
8. `test_i2c_tarayici` → adresi `config.h`'deki `LCD_ADRES`'e yaz → `test_lcd`.
9. `test_servo` (harici 5V!)
10. `test_rfid` (3.3V!) — ev halkının kart UID'lerini not et (Modül 5'e vereceksin).
11. Ana program: `uno`.

---

## 8. Özellik bayrakları: henüz takılmayan parçalar

Bir parçayı henüz takmadıysan **bayrağını 0 yap**. Neden? Boşta kalan analog pin "havada" kalır ve rastgele değer okur; örneğin MQ-2 takılı değilken A0 bir an 500 okursa program bunu **gaz kaçağı sanıp sahte alarm** verir. Boşta kalan PIR pini de sahte hareket üretir.

Bayraklar (`include/config.h`, hepsi varsayılan `1`):

| Bayrak | Kapatınca ne olur |
|---|---|
| `OZELLIK_LCD` | LCD kullanılmaz; `lcd` komutu `disabled` döner |
| `OZELLIK_RFID` | RFID yoklanmaz, `rfid` olayı gelmez |
| `OZELLIK_SERVO` | `lock` komutu `disabled` döner; `lock_open` null |
| `OZELLIK_MQ2` | `gas` null; **gaz ve yangın alarmı kapanır** |
| `OZELLIK_SU` | `water` null; su baskını alarmı kapanır |
| `OZELLIK_SES` | `sound` null; `clap` olayı gelmez |
| `OZELLIK_LDR` | `light` null |
| `OZELLIK_MESAFE` | `dist_cm` null; `approach` olayı gelmez |
| `OZELLIK_PIR` | `motion` null; hareket ve hareketten `intrusion` gelmez |

İki yolu var:

1. `include/config.h`'de ilgili satırdaki `1`'i `0` yap, **ya da**
2. Kodu hiç açmadan `platformio.ini`'deki `[env:uno]` bölümünün `build_flags` listesine ekle:
   ```ini
   build_flags =
       -D SERIAL_RX_BUFFER_SIZE=256
       -D OZELLIK_RFID=0
       -D OZELLIK_SU=0
   ```

---

## 9. Kalibrasyon

Her sensör biraz farklıdır; eşikleri **kendi sensörüne göre** seçmelisin. Yöntem hep aynı: ilgili test programını yükle → "normal" ve "olay" durumundaki değeri not et → eşiği ikisinin arasına koy.

| Ayar (`config.h`) | Varsayılan | Nasıl seçilir | Test |
|---|---|---|---|
| `GAZ_ESIK` | 400 | Temiz havada 3 dk ısınmış sensörün **ortalaması + 150..250** | `test_mq2` |
| `SU_ESIK` | 300 | Kuru değer ile ucu suya batmış değerin arası, ıslağa yakın | `test_su` |
| `ALKIS_ESIK` | 600 | Sessizken tepe değeri ile alkış tepesinin arası, alkışa yakın | `test_ses` |
| `YAKLASMA_CM` | 30 | Kapının önünde "biri geldi" sayılacak mesafe | `test_mesafe` |
| `YANGIN_SICAKLIK` | 45 | En fazla **50** (DHT11 0..50 °C ölçer) | `test_dht` |
| `LDR_TERS` | 0 | Elle kapatınca değer **artıyorsa** 1 yap | `test_ldr` |
| `KAPI_BASILIYKEN_ACIK` | 1 | Düğme: 1. Reed switch (manyetik kapı sensörü): 0 | `test_kapi` |
| `BUZZER_OTEN_SEVIYE` | HIGH | "Sessiz olmalı" denen yerde ötüyorsa `LOW` | `test_buzzer` |
| `LCD_ADRES` | 0x27 | Tarayıcının bulduğu adres | `test_i2c_tarayici` |

**MQ-2 notu:** İçinde ısıtıcı var; açılışta değer yüksek başlar ve 1-3 dakikada oturur (yeni sensör ilk kullanımda birkaç saat çalıştırılınca daha kararlı olur). Ana program bu yüzden açılıştan sonraki **60 sn** gaz/yangın alarmı ve hareket olayı üretmez (`"warming":true`). Denemek için bir çakmağın gazını **yakmadan** 1-2 sn sensöre yaklaştır; **asla ateşle deneme**, sonra odayı havalandır.

**Çalışırken deneme (kodu yeniden yüklemeden):** Ana program çalışırken eşikleri `config` komutuyla geçici değiştirebilirsin:

```json
{"cmd":"config","gas":380,"water":320,"clap":650,"approach_cm":40,"fire_temp":45}
```

Bu ayar **kalıcı değildir**; kart yeniden başlayınca `config.h`'deki değerlere döner. Doğru değeri bulunca `config.h`'ye yaz ve yeniden yükle. İpucu: bulduğun değerleri tarih ve ortamla birlikte bir "kalibrasyon defteri"ne yaz (raporda işine yarar).

---

## 10. Ana programı çalıştırma ve elle komut gönderme

1. `uno` env'ini yükle, Serial Monitor'u aç.
2. Port açılınca kart yeniden başlar. İlk satır `hello`, sonra her 2 saniyede bir `state` gelir:
   ```
   {"type":"hello","node":"A","fw":"1.0.0","proto":1}
   {"type":"state","node":"A","temp":null,"hum":null,"motion":false,"door_open":false,"dist_cm":null,"gas":312,"water":20,"light":64,"sound":80,"armed":false,"alarms":[],"silenced":false,"siren":false,"lock_open":false,"warming":true}
   ```
   İlk 60 sn `"warming":true` olur. DHT'nin ilk okuması gelene kadar `temp`/`hum` `null`'dır.
3. **Komut yazmak:** Monitörün altına JSON'u yaz, **Enter**'a bas. (`platformio.ini`'deki ayarlar sayesinde Enter'a basınca satır tek seferde ve sonuna `\n` eklenerek gider; yazdığın da ekranda görünür.) Arada `state` satırları akmaya devam eder; bu yazmanı bozmaz.
   - Arduino IDE'nin Serial Monitor'unu kullanacaksan: hız **115200**, satır sonu **"Newline"** seç.
4. `id` alanı isteğe bağlıdır; elle denerken yazmana gerek yok (cevapta `"id":0` görürsün).

### Örnek komutlar ve beklenen cevaplar

| Yaz | Beklenen cevap |
|---|---|
| `{"cmd":"ping"}` | `{"type":"ack","id":0,"ok":true}` |
| `{"id":5,"cmd":"status"}` | `{"type":"ack","id":5,"ok":true}` ve hemen ardından bir `state` satırı |
| `{"cmd":"arm","on":true}` | ack + state (`"armed":true`). Şimdi kapı düğmesine bas: `door` olayı ve `{"type":"event","name":"intrusion","src":"door"}` gelir |
| `{"cmd":"arm","on":false}` | ack + state (`"armed":false`) |
| `{"cmd":"siren","on":true}` | ack + state; buzzer **sürekli** öter |
| `{"cmd":"silence"}` | ack + state (`"silenced":true`, `"siren":false`); buzzer susar |
| `{"cmd":"lock","open":true}` | ack + state (`"lock_open":true`); servo 90°'ye gider, 0,7 sn sonra bırakılır |
| `{"cmd":"lock","open":false}` | ack + state; servo 0°'ye döner |
| `{"cmd":"lcd","l1":"Merhaba","l2":"Dunya","sec":5}` | yalnızca ack; LCD 5 sn bu yazıyı gösterir |
| `{"cmd":"config","gas":380}` | yalnızca ack; gaz eşiği 380 oldu |

**Hata örnekleri** (her komuta mutlaka tek bir ack gelir):

| Yaz | Cevap | Neden |
|---|---|---|
| `merhaba` | `{"type":"ack","id":0,"ok":false,"err":"parse"}` | JSON değil |
| `{"id":7}` | `...,"id":7,"ok":false,"err":"no_cmd"}` | `cmd` yok |
| `{"cmd":"light","level":50}` | `...,"err":"unknown_cmd"}` | `light` NANO'nun komutu |
| `{"cmd":"arm"}` | `...,"err":"bad_arg"}` | `on` eksik |
| `{"cmd":"arm","on":1}` | `...,"err":"bad_arg"}` | `on` true/false olmalı, 1 değil |
| `{"cmd":"config","fire_temp":60}` | `...,"err":"bad_arg"}` | `fire_temp` en fazla 50 |
| 160 karakterden uzun satır | `...,"id":0,"ok":false,"err":"too_long"}` | Satır sınırı 160 bayt |
| `{"cmd":"lock","open":true}` (`OZELLIK_SERVO=0` iken) | `...,"err":"disabled"}` | Özellik derlemede kapalı |

### Alarmı elle deneme (sensörü kandırmadan)

Isınma bittikten sonra (`"warming":false`), eşiği o anki değerin altına çekersen alarm başlar:

```json
{"cmd":"config","gas":0}
```
→ `{"type":"event","name":"alarm","kind":"gas","on":true}` gelir, buzzer hızlı kesik öter, LCD'de `!! GAZ KACAGI !!` yazar.

```json
{"cmd":"silence"}
```
→ buzzer susar (`"silenced":true`). 5 dk sonra tehlike sürüyorsa yeniden öter.

```json
{"cmd":"config","gas":400}
```
→ değer `400-50 = 350`'nin altındaysa 5 sn sonra `{"type":"event","name":"alarm","kind":"gas","on":false}` gelir ve buzzer susar.

Aynısını su için `{"cmd":"config","water":0}` / `{"cmd":"config","water":300}` ile yapabilirsin (yavaş kesik ritim). Yangını denemek için DHT çalışırken `{"cmd":"config","gas":0,"fire_temp":0}`.

---

## 11. Kartın gönderdiği mesajlar

Tam liste ve kurallar [`PROTOKOL.md`](../PROTOKOL.md)'de. Özet:

| `type` | Ne zaman | Örnek |
|---|---|---|
| `hello` | Açılışta bir kez (en geç 2 sn içinde) | `{"type":"hello","node":"A","fw":"1.0.0","proto":1}` |
| `ack` | Her komuta tam olarak bir tane | `{"type":"ack","id":17,"ok":true}` |
| `state` | Her 2 sn'de bir + `status`, `arm`, `siren`, `silence`, `lock` sonrası | yukarıdaki örnek |
| `event` | Bir şey olunca | aşağıda |

Olaylar:

```json
{"type":"event","name":"motion","on":true}           PIR hareket gördü (on:false = bitti)
{"type":"event","name":"door","open":true}           kapı açıldı / kapandı
{"type":"event","name":"approach","dist_cm":25}      kapıya biri yaklaştı (2 ardışık ölçüm < eşik)
{"type":"event","name":"intrusion","src":"motion"}   güvenlik modu açıkken hareket / kapı
{"type":"event","name":"alarm","kind":"gas","on":true}  acil durum başladı / bitti
{"type":"event","name":"rfid","uid":"DEADBEEF"}      kart okutuldu (aynı kart 2 sn içinde tekrar gelmez)
{"type":"event","name":"clap"}                       yüksek ses (alkış), en sık 300 ms'de bir
```

Ayrıntılar: `approach` bir kez gönderilir; kişi `approach_cm + 15` cm'nin ötesine gidene kadar tekrar gönderilmez. `sound`, son 2 saniyedeki en yüksek ses değeridir: kart her loop turunda sesi ölçüp en yükseğini saklar, her periyodik `state` gönderildikten sonra bu tepeyi sıfırlar (en son ölçüme çeker). Yani her periyodik `state` tam olarak son 2 saniyeyi, bir komuttan sonra giden `state` ise son periyodik `state`'ten bu yana geçen süreyi kapsar. Derlemede kapatılmış parçaların alanları `null` gider.

---

## 12. Yerel acil durum alarmı (laptop olmadan)

**Neden kartın kendisi karar veriyor?** Python programı çökebilir, donabilir ya da hiç çalıştırılmamış olabilir. Gaz kaçağı tam o anda olursa kimse uyarılmamalı mı? Bu yüzden hayati alarmlar **Arduino'nun içinde**, laptoptaki programdan bağımsız çalışır. Laptop varsa ona da `alarm` olayı gider (bildirim vb. onun işi).

> **Dikkat:** UNO elektriğini laptopun USB'sinden alıyor. USB kablosu çıkarsa ya da laptop USB'ye güç vermeyi keserse UNO da kapanır ve alarm **çalmaz**. Laptoptan gerçekten bağımsız bir alarm için UNO'yu ayrıca besle (DC jakından 7–12V adaptör ya da USB kablosunu bir telefon şarj adaptörüne takmak). Ayrıntı: kökteki README.md ve REHBER.md Bölüm 1.5.

| Alarm | Başlar | Biter |
|---|---|---|
| `fire` (yangın) | gaz ≥ gaz eşiği **ve** sıcaklık ≥ `fire_temp` (ısınma bitmiş olmalı) | bu koşul 5 sn boyunca sağlanmazsa |
| `gas` (gaz kaçağı) | gaz ≥ gaz eşiği (ısınma bitmiş olmalı) | gaz < eşik − 50 durumu 5 sn sürerse |
| `water` (su baskını) | su ≥ su eşiği | su < eşik − 50 durumu 5 sn sürerse |

- **"− 50" (histerezis):** Değer eşiğin etrafında titreşirse alarm saniyede birkaç kez aç-kapa yapmasın diye.
- **5 sn bitiş:** Anlık düşüşler alarmı bitirmesin diye.
- **Yangın varken** `state` mesajındaki `alarms` listesinde gaz ayrıca yazılmaz, yalnızca `fire` görünür. (`gas` olayları kendi başlangıç/bitişinde yine gönderilir.)
- **Buzzer:** Yangın/gaz → 200 ms öt / 200 ms sus. Yalnızca su → 600/600. Acil durum yoksa ve `siren` açıksa sürekli. **Acil durum ritmi sirenden önceliklidir.**
- **Susturma (`silence`):** Buzzer 5 dk susar, siren kapanır. Süre bitince tehlike sürüyorsa tekrar öter. Bu sırada **yeni** bir alarm başlarsa (ör. gaz varken yangın) susturma hemen iptal olur.
- **LCD:** Alarm sürerken `!! YANGIN !!`, `!! GAZ KACAGI !!` veya `!! SU BASKINI !!` yazar; alarm ekranı her şeyin önüne geçer.

---

## 13. LCD ekranda ne görürsün?

Öncelik sırasıyla:

1. **Alarm ekranı** (alarm varken):
   ```
   !! GAZ KACAGI !!
   Gaz degeri: 812        (susturulduysa: "Susturuldu 5 dk")
   ```
2. **Geçici mesaj** (`lcd` komutuyla, `sec` saniye; varsayılan 10). 16 karakterden uzun satırlar kesilir; LCD'nin gösteremeyeceği karakterler `?` olur.
3. **Durum ekranı** (normalde, saniyede bir ve yalnızca metin değiştiyse güncellenir):
   ```
   Sic 24.0C Nem45%        (DHT okunamıyorsa: Sic --.-C Nem--%)
   Isiniyor 42 sn          (ilk 60 sn)
   Kapi:Kapali Koru        (sonrasında; "Koru" = güvenlik modu açık)
   ```

---

## 14. Zamanlama: neden hiç `delay()` yok?

`delay(2000)` yazınca kart 2 saniye boyunca **hiçbir şey yapamaz**: komut okuyamaz, alarm çalamaz, kapının açıldığını kaçırır. Bu yüzden her iş `millis()` ile "zamanı geldi mi?" diye bakar ve zamanı gelmediyse hemen geçer (**engellemeyen kod**; ayrıntı `src/sensorler.cpp`'nin başında). `loop()` saniyede yüzlerce kez döner.

Yine de bazı işler kısa süre "bekletir":

| İş | Ne sıklıkla | Ne kadar bekletir |
|---|---|---|
| DHT11 okuma | 2 sn'de bir | ~25 ms; bunun ~5 ms'inde **kesmeler kapalı** |
| HC-SR04 ölçüm | 150 ms'de bir | en fazla 25 ms (önde cisim yoksa) |
| RFID yoklama | 150 ms'de bir | ~25 ms (önde kart yokken) |
| LCD'ye bir satır yazma | yalnızca metin değişince | ~20 ms |
| `state` gönderme | 2 sn'de bir | ~25 ms (300 karakter, 115200 baud) |
| LCD başlatma | yalnızca açılışta | ~1,1 sn (`hello` bundan önce gönderilir) |

**Sonuç:** DHT okunurken kesmeler kapalı olduğu için o birkaç milisaniyede gelen seri baytlar **kaybolabilir**. Bu yüzden laptoptaki köprü, bir komuta `ack` gelmezse komutu tekrar gönderir. Bütün komutlar "şu değer olsun" dediği için (aç/kapa değiştir gibi komut yok) tekrar göndermek güvenlidir. Diğer beklemelerde kesmeler açıktır; gelen baytlar 256 baytlık seri tamponda bekler (`platformio.ini` → `SERIAL_RX_BUFFER_SIZE=256`).

---

## 15. Bellek (RAM / Flash)

UNO'da **2 KB RAM** ve **32 KB Flash** var (Flash'ın 0,5 KB'ı bootloader'a ayrılmış). Son derleme sonuçları:

| Env | RAM (statik) | Flash |
|---|---|---|
| `uno` | 1161 / 2048 bayt (%56,7) | 27038 / 32256 bayt (%83,8) |
| `uno_wokwi` | 1104 / 2048 bayt (%53,9) | 24336 / 32256 bayt (%75,4) |

"Statik RAM", değişkenlerin baştan ayırdığı yerdir. Geri kalan ~880 bayt **yığın (stack)** ve **heap** içindir: fonksiyon çağrıları, DHT kütüphanesinin okuma sırasında kullandığı 320 baytlık geçici dizi, ArduinoJson'un komut çözerken kullandığı alan. Simülatörde en kötü durum (160 baytlık komut) ölçüldüğünde bile ~170 bayt hiç dokunulmamış RAM kaldı. RAM dolarsa kart **rastgele yeniden başlar** — en zor bulunan hatadır. Bu yüzden:

- Bütün sabit metinler `F("...")` / `PSTR("...")` ile **Flash'ta** tutulur.
- `String` sınıfı **kullanılmaz** (RAM'i parçalar).
- JSON mesajları RAM'de kurulmaz, parça parça seri porta yazılır (`json_yazici.cpp`). ArduinoJson yalnızca gelen komutu çözerken kullanılır ve iş bitince belleği geri verir.
- Kullanmadığın parçanın bayrağını 0 yapmak RAM ve Flash kazandırır (ör. `OZELLIK_LCD=0` ~330 bayt RAM ve ~7 KB Flash).

Yeni özellik eklersen derleme çıktısındaki `RAM:` satırının **%75'in altında** kaldığından emin ol.

---

## 16. Sorun giderme

| Belirti | Olası neden / çözüm |
|---|---|
| Yükleme "not in sync" / "programmer is not responding" | Yanlış port; Serial Monitor açık; kablo sadece şarj kablosu; D0/D1'e bir şey takılı. |
| "Access is denied" / port meşgul | Serial Monitor'u (veya köprü programını) kapat, tekrar dene. |
| Monitörde anlamsız karakterler | Hız 115200 değil. |
| Komut yazıyorum, cevap yok | Satır sonu `\n` gitmiyor (Arduino IDE'de "Newline" seç); JSON'da tırnaklar düz `"` olmalı (Word'den kopyalanan “ ” tırnaklar olmaz). |
| `parse` hatası alıyorum ama JSON doğru | Türkçe karakter veya akıllı tırnak var; ya da DHT okuması sırasında bayt kaybı oldu → tekrar gönder. |
| Durduk yere gaz/su alarmı | Sensör takılı değil ve bayrağı 1 → 0 yap. Ya da eşik çok düşük → kalibre et. |
| Sürekli sahte hareket / intrusion | PIR takılı değil (`OZELLIK_PIR=0`) ya da PIR'in hassasiyet potu çok yüksek. |
| `temp` hep `null` | DHT kablosu (D2), besleme; ya da `DHT_TIP` yanlış (gerçek kartta DHT11). |
| `dist_cm` hep `null` | Trig/Echo yer değiştirmiş; sensör 5V almıyor; önde 4 m içinde cisim yok. |
| LCD boş / sadece kutucuklar | Arkadaki **kontrast vidasını** çevir. Adresi `test_i2c_tarayici` ile kontrol et. |
| Servo hareket edince kart resetleniyor | Servo USB'den besleniyor → harici 5V + ortak GND. |
| RFID okumuyor | 3.3V'a bağlı mı? `test_rfid` sürüm olarak 0x00/0xFF diyorsa kablo hatası. Kart 1-3 cm yakında mı? |
| Buzzer program açılınca sürekli ötüyor | Modülün ters tetiklemeli → `BUZZER_OTEN_SEVIYE LOW`. |
| Kart rastgele yeniden başlıyor | Güç yetersizliği (servo) veya RAM taşması (yeni eklenen kod). [Bölüm 15](#15-bellek-ram--flash). |

---

## 17. Küçük sözlük

| Terim | Anlamı |
|---|---|
| **Firmware** | Kartın içine yüklenen program. |
| **PlatformIO** | Derleme, kütüphane indirme, yükleme ve seri monitörü tek yerde toplayan araç. |
| **env** | `platformio.ini`'deki bir derleme tarifi (ana program ya da bir test). |
| **Derlemek** | C++ kodunu kartın anlayacağı makine koduna (`firmware.hex`) çevirmek. |
| **Seri port / baud** | USB üzerinden bit bit haberleşme / saniyedeki bit sayısı (115200). |
| **JSON** | Veriyi `{"anahtar":değer}` biçiminde metin olarak yazma standardı. |
| **ack** | "Komutunu aldım" cevabı (acknowledge). |
| **Olay (event)** | Kartın kendiliğinden gönderdiği "şu oldu" mesajı. |
| **Eşik** | Bir değerin "olay" sayıldığı sınır (ör. gaz ≥ 400). |
| **Histerezis** | Açma ve kapama eşiklerini farklı tutarak titreşimi önleme. |
| **Debounce** | Düğme kontaklarının titreşimini (zıplamasını) filtreleme. |
| **INPUT_PULLUP** | Pinin içindeki direnci açıp düğmeyi direnç kullanmadan bağlama. |
| **PWM** | Pini hızlı aç-kapa yaparak "ortalama" bir değer veya darbe genişliği ile bilgi taşıma. |
| **I2C / SPI** | Birkaç kabloyla birçok cihazla konuşmayı sağlayan haberleşme yolları (LCD: I2C, RFID: SPI). |
| **Kesme (interrupt)** | Donanımın, programı bir anlığına durdurup acil bir işi (ör. gelen seri bayt) yaptırması. |
| **Flash / RAM** | Programın durduğu kalıcı bellek / değişkenlerin durduğu küçük geçici bellek. |
| **millis()** | Kart açıldığından beri geçen milisaniye; zamanlamada `delay()` yerine kullanılır. |
