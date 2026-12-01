# Akıllı Ev Arkadaşı — Modül 2: Akıllı Ev ve IoT Kontrol

> ⚠️ **Bu proje takım deposuna taşındı. Güncel sürüm orada:**
> [HanRagel/Akilli_Ev_Arkadasi → `iot/` klasörü](https://github.com/HanRagel/Akilli_Ev_Arkadasi/tree/ozellik/modul2-iot/iot)
> (`ozellik/modul2-iot` dalı; takım onaylayıp birleştirince `main` dalında olacak).
> Bu depo yalnızca yedek olarak duruyor; yeni değişiklikler burada **yapılmıyor**.

Bu klasör, takım bitirme projesi **"Yapay Zekâ Destekli Akıllı Ev Arkadaşı"**nın
**Modül 2** kısmıdır. Evdeki "eller ve gözler" buradadır: sensörleri okuyan, alarmı çalan ve
şerit LED ışığı süren Arduino UNO'nun programı ile laptopun bu kartla konuşmasını
sağlayan Python köprüsü.

> **Donanım notu:** Proje, elimizdeki malzemeye göre sadeleştirildi: tek kart **Arduino UNO**.
> NANO, röle, fan, perde (step motor) ve servo kilit kaldırıldı; ışık/RGB için **WS2812B şerit LED** eklendi.
> Gaz sensörü **MQ-5**'tir. Pin düzeni ve alışveriş listesi: [DONANIM.md](DONANIM.md).

> **İlk kez mi açıyorsun?** Önce bu sayfayı baştan sona oku (5 dakika), sonra
> **[REHBER.md](REHBER.md)** dosyasına geç. Rehber, projeyi sıfırdan kendin kuruyormuşsun
> gibi adım adım anlatır.

---

## İçindekiler

1. [Modül 2 nedir?](#1-modül-2-nedir)
2. [Sistemdeki yeri: diğer modüllerle ilişkisi](#2-sistemdeki-yeri-diğer-modüllerle-ilişkisi)
3. [Klasör ağacı](#3-klasör-ağacı)
4. [Nereden başlamalıyım?](#4-nereden-başlamalıyım)
5. [Hızlı komutlar](#5-hızlı-komutlar)
6. [Şu anki durum](#6-şu-anki-durum)
7. [Güvenlik notları](#7-güvenlik-notları)

---

## 1. Modül 2 nedir?

Modül 2, akıllı evin **fiziksel dünyayla temas eden** kısmıdır. İki parçadan oluşur:

| Parça | Nerede çalışır | Görevi | Klasör |
|---|---|---|---|
| **Düğüm A** | Arduino **UNO** | Sensörleri okur (sıcaklık, mesafe, hareket, kapı, gaz, ışık, RFID). Yangın ve gaz kaçağında, **laptoptaki program çalışmasa bile** (kart güç aldığı sürece) buzzer'ı öttürür. LCD ekranı ve **WS2812B şerit LED**'i (oda ışığı + ruh hâli rengi) sürer. | `uno-dugum-a/` |
| **Köprü** | Laptop (Python) | UNO ile USB üzerinden konuşur. Diğer modüllere `Ev` adında basit bir Python sınıfı ve yapay zekâ için bir **izin listesi** sunar. İçinde UNO'nun **simülatörü** de vardır (donanımsız deneme). | `kopru/` |

> **İki UNO var ama kodda tek düğüm (A) çalışır.** Bütün sensörler UNO-A'dadır; ikinci UNO (UNO-B) yedektir. MCP23017 kullanılmaz. HC-SR04, su ve ses sensörü projeden çıkarıldı (D4, D5, A1, A3 boş).

Kartlar ile laptop **USB seri port** üzerinden, **her satırı tek bir JSON mesajı** olan basit
bir dille konuşur. Wi‑Fi ya da MQTT yoktur. Bu dilin bütün kuralları
**[PROTOKOL.md](PROTOKOL.md)** dosyasındadır; firmware, köprü ve simülatör o dosyaya
birebir uyar.

Örnek bir konuşma:

```
laptop -> UNO :  {"id":17,"cmd":"light","level":80}
UNO -> laptop :  {"type":"ack","id":17,"ok":true}
UNO -> laptop :  {"type":"state","node":"A","lamp":80,"rgb":[204,204,204],...}
UNO -> laptop :  {"type":"event","name":"door","open":true}
```

---

## 2. Sistemdeki yeri: diğer modüllerle ilişkisi

Takım raporundaki mimari: **laptop beyindir**, Arduino kartları yalnızca eller ve gözlerdir.
UNO yapay zekâ çalıştıramaz (2 KB RAM'i var); bu yüzden bütün "akıllı" kararlar
laptopta verilir.

```
 ┌───────────────────────────── LAPTOP (beyin, Python) ─────────────────────────────┐
 │                                                                                  │
 │   Modül 1            Modül 4               Modül 5          ses, senaryo         │
 │   yapay zekâ         mobil uygulama API'si  güvenlik         motoru               │
 │       │                    │                   │                │                │
 │       └────────────────────┴─────────┬─────────┴────────────────┘                │
 │                                      │                                           │
 │                  from akilli_ev import Ev, komutlar     <── MODÜL 2 (kopru/)      │
 │                  komutlar.calistir(...)   ev.durum()   ev.olay_dinle(...)        │
 │                                      │                                           │
 └──────────────────────────────┬───────────────────────────────────────────────────┘
                     USB kablosu│ (115200 baud, satır başına bir JSON)
                                ▼
                ┌───────────────────────────────┐
                │ Düğüm A: Arduino UNO          │   <── MODÜL 2
                │ sensörler, yerel alarm, LCD,  │
                │ RFID, şerit LED (ışık + RGB)  │
                └───────────────────────────────┘
```

**İş bölümü (kim neye karar verir?):**

- **Diğer modüller** evdeki cihazlara **yalnızca köprü üzerinden** ulaşır. Yapay zekâ
  kararlarını `komutlar.calistir()` ile gönderir; bu fonksiyon izin listesini, argümanları ve
  kritik komutlarda (alarm susturma, güvenlik modu, siren, eşik ayarı) kullanıcı
  onayını kontrol eder.
- **UNO yalnızca hayati alarmlara (yangın, gaz, su) kendisi karar verir.** Laptoptaki Python
  programı çökse, donsa ya da USB üzerinden hiç veri gelmese bile, **kart güç aldığı sürece**
  buzzer öter. Geri kalan her şey (RFID kartı tanımak, "eve biri geldi, şifre sor", "izinsiz
  giriş, sireni çal") laptoptaki modüllerin (özellikle Modül 5'in) işidir.
- **Dikkat, güç meselesi:** Bu kurulumda UNO elektriğini **laptopun USB'sinden** alır (harici
  5V adaptör yalnızca şerit LED'i besler; iki kaynağın GND'leri birleşir).
  Yani USB kablosu çıkarsa ya da laptop kapanıp USB'ye güç vermeyi keserse (bazı laptoplar
  uykuda da keser) UNO da kapanır ve **alarm çalmaz**. Laptoptan gerçekten bağımsız çalışması
  isteniyorsa UNO'yu ayrıca beslemek gerekir: yuvarlak DC girişine **7–12 V adaptör** tak (UNO
  bu kaynakla USB arasında hangisini kullanacağını kendisi seçer; USB'den veri akışı yine
  sürer) ya da laptopsuz denemede USB kablosunu bir telefon şarj adaptörüne tak
  ([DONANIM.md](DONANIM.md), test T23).

Diğer modüllerin köprüyü nasıl kullanacağı (kod örnekleriyle):
[kopru/README.md, bölüm 12](kopru/README.md#12-diğer-modüller-nasıl-entegre-olur) ve
`kopru/ornek_kullanim.py`.

---

## 3. Klasör ağacı

```
akilli-ev-iot/
├── README.md              ← Bu dosya: projenin giriş kapısı
├── REHBER.md              ← Öğrenme rehberi: "sıfırdan kendim kuruyormuşum gibi"
├── PROTOKOL.md            ← SÖZLEŞME: laptop ile kartlar arasındaki bütün mesaj biçimleri
├── WOKWI.md               ← Kartsız deneme: bilgisayarda sanal devre (Wokwi) kılavuzu
├── DONANIM.md             ← Donanım kurulum rehberi: malzemeler, güvenlik, adım adım kablolama
├── donanim.json           ← Modül 1 (sesli asistan) cihazlarının UNO'ya eşlemesi
├── arduino_ile_baslat.bat ← Sesli asistanı UNO (ya da simülatör) ile tek tıkla başlatır
│
├── uno-dugum-a/           ← DÜĞÜM A: Arduino UNO firmware'i (sensörler + yerel alarm + şerit LED)
│   ├── platformio.ini         derleme tarifi; uno, uno_wokwi ve parça testleri
│   ├── README.md              UNO'nun ayrıntılı kılavuzu (kurulum, kalibrasyon, komutlar)
│   ├── include/config.h       TÜM pinler, alarm eşikleri, süreler, özellik bayrakları
│   ├── src/main.cpp           setup() ve loop(): UNO programı buradan başlar
│   ├── src/json_yazici.h/.cpp laptopa giden JSON mesajını parça parça yazar
│   ├── src/seri_protokol.h/.cpp komutları okur, ack/state/hello gönderir
│   ├── src/sensorler.h/.cpp   sensör okuma; motion, door, intrusion olayları
│   ├── src/alarm.h/.cpp       yangın/gaz/su kuralları, buzzer ritimleri, siren, susturma
│   ├── src/ekran.h/.cpp       16x2 LCD: durum ekranı, alarm ekranı, geçici mesaj
│   ├── src/serit.h/.cpp       WS2812B şerit LED: beyaz ışık seviyesi ve RGB renk
│   ├── src/rfid.h/.cpp        RFID okuyucu (RC522)
│   ├── src/testler/           parça testleri (test_dht.cpp, test_serit.cpp ...), her biri ayrı program
│   ├── wokwi.toml             Wokwi: hangi derlenmiş programı çalıştıracağı
│   └── diagram.json           Wokwi: sanal devre şeması (parçalar ve kablolar)
│
└── kopru/                 ← LAPTOP TARAFI: Python köprüsü (paket adı: akilli_ev)
    ├── README.md              köprünün ayrıntılı kılavuzu ve diğer modüller için kullanım
    ├── requirements.txt       çalışmak için gereken kütüphane (pyserial)
    ├── requirements-dev.txt   geliştirme için ek kütüphane (pytest)
    ├── pytest.ini             pytest ayarları
    ├── ornek_kullanim.py      diğer modüller için kısa, çalışan örnek
    ├── arduino_ile_baslat.py  Modül 1'i (sesli asistan) dosyalarına dokunmadan UNO ile başlatır
    ├── akilli_ev/             ASIL KOD
    │   ├── __init__.py            paketin girişi ("from akilli_ev import Ev")
    │   ├── hatalar.py             bütün hata türleri (ZamanAsimi, OnayGerekli ...)
    │   ├── protokol.py            PROTOKOL.md'nin Python hâli: kodla / çöz / doğrula
    │   ├── simulator.py           sahte UNO (donanımsız deneme)
    │   ├── tasima.py              baytları taşıyan katman: gerçek seri port veya simülatör
    │   ├── dugum.py               tek kartla konuşma: thread, id, ack, tekrar deneme
    │   ├── ev.py                  dış dünyaya açılan Ev sınıfı
    │   ├── komutlar.py            yapay zekâ ve mobil için İZİN LİSTESİ
    │   ├── termostat.py           sıcaklık takibi + şerit uyarısı (soğuk mavi, sıcak kırmızı)
    │   ├── ev_arkadasi_backend.py Modül 1'in cihazlarını UNO'ya bağlayan adaptör
    │   └── __main__.py            "python -m akilli_ev" ile açılan Türkçe komut satırı
    └── tests/                 366 otomatik test (pytest)
```

Kendiliğinden oluşan klasörler (elle düzenleme; silinirse yeniden oluşur):

| Klasör | Ne? |
|---|---|
| `*/.pio/` | PlatformIO'nun derleme çıktıları (`firmware.hex`) ve indirdiği kütüphaneler. |
| `*/.vscode/` | Klasörü VS Code'da açınca PlatformIO'nun ürettiği ayarlar. |
| `kopru/.venv/` | Python sanal ortamı (pyserial ve pytest buraya kurulu). |
| `__pycache__/`, `.pytest_cache/` | Python'un ve pytest'in ara dosyaları. |

---

## 4. Nereden başlamalıyım?

Önerilen okuma sırası:

| Sıra | Belge | Ne öğrenirsin | Süre |
|---|---|---|---|
| 1 | **[REHBER.md](REHBER.md)** | Büyük resim, temel kavramlar, araçlar, iskeletin nasıl kurulduğu, kodu okuma sırası, bir şeyi değiştirme, sık hatalar, alıştırmalar | 2-3 saat (parça parça) |
| 2 | **[PROTOKOL.md](PROTOKOL.md)** | Laptop ile kartların konuştuğu dilin tam kuralları | 15 dk |
| 3 | **[kopru/README.md](kopru/README.md)** | Simülatörle hemen deneme, köprünün katmanları, diğer modüller için kullanım | 30 dk |
| 4 | **[WOKWI.md](WOKWI.md)** | Firmware'i bilgisayarda sanal devrede çalıştırmak | 30 dk |
| 5 | **[DONANIM.md](DONANIM.md)** | Parçalar gelince: malzeme listesi, güvenlik, CH340 sürücüsü ve ilk yükleme, pin düzeni, alışveriş listesi, kablolama, kalibrasyon, uçtan uca test, sunum günü | donanım gelince |
| 6 | [uno-dugum-a/README.md](uno-dugum-a/README.md) | Kartın env'leri, test sırası, kalibrasyon, elle komut örnekleri, sorun giderme | kartı kurarken |

**Elinde donanım yoksa** (şu anki durum): REHBER.md'yi oku, sonra köprünün simülatörüyle
oyna (aşağıdaki "Hızlı komutlar"), sonra WOKWI.md ile firmware'i sanal devrede çalıştır.
Donanım gelince her parçayı önce kendi test programıyla dene, en son ana programı yükle.

---

## 5. Hızlı komutlar

Bütün komutlar **PowerShell** içindir. `pio` komutu bu bilgisayarda PATH'te olmayabilir;
bu yüzden önce tam yolunu bir değişkene koyuyoruz (bu değişken yalnızca o PowerShell
penceresi açık kaldığı sürece geçerlidir):

```powershell
$pio = "C:\Users\reybe\.platformio\penv\Scripts\pio.exe"
cd C:\Users\reybe\Desktop\akilli-ev-iot
```

> VS Code'daki **PlatformIO terminali**nde (PlatformIO simgesi → "New Terminal") `pio`
> doğrudan çalışır; orada `& $pio` yerine `pio` yazabilirsin.

### Firmware: derleme, yükleme, Serial Monitor

```powershell
# UNO (Düğüm A)
& $pio run -d uno-dugum-a -e uno
& $pio run -d uno-dugum-a -e uno -t upload
& $pio device monitor -d uno-dugum-a -e uno

# Tek bir parça testi (örnek: şerit LED, mesafe)
& $pio run -d uno-dugum-a -e test_serit -t upload
& $pio run -d uno-dugum-a -e test_dht -t upload

# Bilgisayara takılı kartların COM portlarını listele
& $pio device list --serial
```

- `-d klasör` = "bu PlatformIO projesini kullan", `-e ad` = "bu env'i (derleme tarifini) kullan",
  `-t upload` = "derledikten sonra karta yükle".
- Birden fazla kart takılıyken yükleme yaparken port belirt: `--upload-port COM7`.
- **Yüklerken Serial Monitor ve köprü kapalı olmalı** (bir COM portunu aynı anda tek program kullanabilir).
- Env listesi (UNO): `uno, uno_wokwi, test_blink, test_dht, test_pir, test_buzzer, test_kapi, test_mq5, test_ldr, test_i2c_tarayici, test_lcd, test_serit, test_rfid`.

### Köprü (Python): kurulum, testler, simülatör

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru

# Bir kez: sanal ortam ve kütüphaneler (.venv zaten kurulu; yeni bilgisayarda gerekir)
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

.venv\Scripts\python.exe -m pytest -q                      # 366 otomatik test (~20 sn)
.venv\Scripts\python.exe -m akilli_ev --sim                # DONANIMSIZ: simülatörle komut satırı
.venv\Scripts\python.exe -m akilli_ev                      # gerçek kart, portu kendisi bulur
.venv\Scripts\python.exe -m akilli_ev --uno COM7   # portu elle ver
.venv\Scripts\python.exe ornek_kullanim.py                 # diğer modüller için örnek
```

Simülatörde `yardim` yazınca bütün komutlar listelenir (`isik 80`, `rgb 255 0 0`,
`sim gaz 700`, `sim zaman 60`, `durum` ...).

### Wokwi simülatörü (firmware'i sanal devrede çalıştırmak)

```powershell
& $pio run -d uno-dugum-a -e uno_wokwi    # UNO için "uno" değil "uno_wokwi" derlenir
```

Sonra VS Code'da ilgili kart klasörünü aç, `F1` → **Wokwi: Start Simulator**.
Kurulum ve lisans adımları: [WOKWI.md](WOKWI.md).

---

## 6. Şu anki durum

| Konu | Durum |
|---|---|
| UNO firmware | **Bu ortamda derlenemedi** (PlatformIO paketleri indirilemedi); değişiklikler elle gözden geçirildi. İlk iş: `& $pio run -d uno-dugum-a -e uno` ile derleyip RAM/Flash değerlerine bakmak (önceki durum: RAM %56,7, Flash %83,8; servo kütüphanesi çıkıp NeoPixel eklendi). |
| Köprü | 366 otomatik testin hepsi geçiyor. |
| Gerçek donanım | **Henüz denenmedi.** `SERIT_LED_SAYISI`, `SERIT_MAX_PARLAKLIK`, MQ-5 gaz eşiği ve `LCD_ADRES` donanım gelince test programlarıyla ayarlanacak. |

---

## 7. Güvenlik notları

- Prototipte **220V KULLANILMAZ**.
- **Şerit LED harici 5V** adaptörden beslenir (30 LED için en az 2 A); adaptörün GND'si UNO'nun GND'sine **ortak** bağlanır. Besleme uçlarına 1000 µF kondansatör, DIN hattına ~470 Ω direnç konur.
- **RC522 RFID 3.3V** ile beslenir; 5V'a bağlarsan bozulur.
- **MQ-5 gerçek bir gaz güvenlik cihazı değildir**; LPG/doğal gaza duyarlıdır, ısınma ister, kalibre edilmelidir.
- DHT11 yalnızca 0–50 °C ölçer; yangın sıcaklık eşiği bu yüzden en fazla 50'dir.
