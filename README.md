# Akıllı Ev Arkadaşı — Modül 2: Akıllı Ev ve IoT Kontrol

> ⚠️ **Bu proje takım deposuna taşındı. Güncel sürüm orada:**
> [HanRagel/Akilli_Ev_Arkadasi → `iot/` klasörü](https://github.com/HanRagel/Akilli_Ev_Arkadasi/tree/ozellik/modul2-iot/iot)
> (`ozellik/modul2-iot` dalı; takım onaylayıp birleştirince `main` dalında olacak).
> Bu depo yalnızca yedek olarak duruyor; yeni değişiklikler burada **yapılmıyor**.

Bu klasör, takım bitirme projesi **"Yapay Zekâ Destekli Akıllı Ev Arkadaşı"**nın
**Modül 2** kısmıdır. Evdeki "eller ve gözler" buradadır: sensörleri okuyan, ışığı, fanı
ve perdeyi süren iki Arduino kartının programları ile laptopun bu kartlarla konuşmasını
sağlayan Python köprüsü.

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

Modül 2, akıllı evin **fiziksel dünyayla temas eden** kısmıdır. Üç parçadan oluşur:

| Parça | Nerede çalışır | Görevi | Klasör |
|---|---|---|---|
| **Düğüm A** | Arduino **UNO** | Sensörleri okur (sıcaklık-nem, hareket, kapı, mesafe, gaz, su, ışık, ses, RFID). Yangın, gaz kaçağı ve su baskınında, **laptoptaki program çalışmasa bile** (kart güç aldığı sürece) buzzer'ı öttürür. LCD ekranı ve servo kilit göstergesini sürer. | `uno-dugum-a/` |
| **Düğüm B** | Arduino **NANO** | Aktüatörleri sürer: beyaz LED (oda ışığı), RGB LED, fan, perde (step motor), röle. Butonları, dokunmatik sensörü ve potansiyometreyi okuyup laptopa bildirir. | `nano-dugum-b/` |
| **Köprü** | Laptop (Python) | İki kartla USB üzerinden konuşur. Diğer modüllere `Ev` adında basit bir Python sınıfı ve yapay zekâ için bir **izin listesi** sunar. İçinde iki kartın **simülatörü** de vardır (donanımsız deneme). | `kopru/` |

Kartlar ile laptop **USB seri port** üzerinden, **her satırı tek bir JSON mesajı** olan basit
bir dille konuşur. Wi‑Fi ya da MQTT yoktur. Bu dilin bütün kuralları
**[PROTOKOL.md](PROTOKOL.md)** dosyasındadır; firmware, köprü ve simülatör o dosyaya
birebir uyar.

Örnek bir konuşma:

```
laptop -> NANO :  {"id":17,"cmd":"light","level":80}
NANO -> laptop :  {"type":"ack","id":17,"ok":true}
NANO -> laptop :  {"type":"state","node":"B","light":80,"rgb":[0,0,0],"fan":0,...}
UNO  -> laptop :  {"type":"event","name":"door","open":true}
```

---

## 2. Sistemdeki yeri: diğer modüllerle ilişkisi

Takım raporundaki mimari: **laptop beyindir**, Arduino kartları yalnızca eller ve gözlerdir.
UNO ve NANO yapay zekâ çalıştıramaz (2 KB RAM'leri var); bu yüzden bütün "akıllı" kararlar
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
 └──────────────────────────────┬───────┴────────┬──────────────────────────────────┘
                     USB kablosu│                │USB kablosu
             (115200 baud, satır başına bir JSON) │
                                ▼                ▼
                ┌───────────────────────┐  ┌───────────────────────┐
                │ Düğüm A: Arduino UNO  │  │ Düğüm B: Arduino NANO │   <── MODÜL 2
                │ sensörler, yerel      │  │ ışık, RGB, fan, perde,│
                │ alarm, LCD, servo,    │  │ röle, butonlar,       │
                │ RFID                  │  │ dokunmatik, pot       │
                └───────────────────────┘  └───────────────────────┘
```

**İş bölümü (kim neye karar verir?):**

- **Diğer modüller** evdeki cihazlara **yalnızca köprü üzerinden** ulaşır. Yapay zekâ
  kararlarını `komutlar.calistir()` ile gönderir; bu fonksiyon izin listesini, argümanları ve
  kritik komutlarda (kilit, alarm susturma, güvenlik modu, siren, eşik ayarı) kullanıcı
  onayını kontrol eder.
- **NANO hiçbir şeye karar vermez.** Söyleneni yapar, gördüğünü bildirir. Örneğin "alarmı
  sustur" butonuna basılınca yalnızca laptopa haber verir; susturma komutunu UNO'ya köprü
  gönderir.
- **UNO yalnızca hayati alarmlara (yangın, gaz, su) kendisi karar verir.** Laptoptaki Python
  programı çökse, donsa ya da USB üzerinden hiç veri gelmese bile, **kart güç aldığı sürece**
  buzzer öter. Geri kalan her şey (RFID kartı tanımak, "eve biri geldi, şifre sor", "izinsiz
  giriş, sireni çal") laptoptaki modüllerin (özellikle Modül 5'in) işidir.
- **Dikkat, güç meselesi:** Bu kurulumda UNO elektriğini **laptopun USB'sinden** alır (harici
  5V adaptör yalnızca servo ve motorları besler; iki kaynağın yalnızca GND'leri birleşir).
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
│
├── uno-dugum-a/           ← DÜĞÜM A: Arduino UNO firmware'i (sensörler + yerel alarm)
│   ├── platformio.ini         derleme tarifi; 16 env: uno, uno_wokwi ve 14 test
│   ├── README.md              UNO'nun ayrıntılı kılavuzu (kurulum, kalibrasyon, komutlar)
│   ├── include/config.h       TÜM pinler, alarm eşikleri, süreler, özellik bayrakları
│   ├── src/main.cpp           setup() ve loop(): UNO programı buradan başlar
│   ├── src/json_yazici.h/.cpp laptopa giden JSON mesajını parça parça yazar
│   ├── src/seri_protokol.h/.cpp komutları okur, ack/state/hello gönderir
│   ├── src/sensorler.h/.cpp   sensör okuma; motion, door, approach, clap, intrusion olayları
│   ├── src/alarm.h/.cpp       yangın/gaz/su kuralları, buzzer ritimleri, siren, susturma
│   ├── src/ekran.h/.cpp       16x2 LCD: durum ekranı, alarm ekranı, geçici mesaj
│   ├── src/kilit_rfid.h/.cpp  servo kilit göstergesi ve RFID okuyucu
│   ├── src/testler/           14 parça testi (test_dht.cpp, test_lcd.cpp ...), her biri ayrı program
│   ├── wokwi.toml             Wokwi: hangi derlenmiş programı çalıştıracağı
│   └── diagram.json           Wokwi: sanal devre şeması (parçalar ve kablolar)
│
├── nano-dugum-b/          ← DÜĞÜM B: Arduino NANO firmware'i (aktüatörler)
│   ├── platformio.ini         derleme tarifi; 8 env: nano ve 7 test
│   ├── README.md              NANO'nun ayrıntılı kılavuzu
│   ├── include/config.h       TÜM pinler ve ayarlar (FAN_MIN_PWM, PERDE_TAM_ADIM ...)
│   ├── src/main.cpp           setup() ve loop(): NANO programı buradan başlar
│   ├── src/aktuatorler.h/.cpp ışık, RGB LED, fan (kick-start), röle
│   ├── src/perde.h/.cpp       perde step motoru, beklemeden (arka planda) hareket
│   ├── src/girisler.h/.cpp    butonlar (debounce), dokunmatik sensör, potansiyometre
│   ├── src/mesajlar.h/.cpp    laptopa giden hello / ack / state / event mesajları
│   ├── src/seri_protokol.h/.cpp gelen satırı okur, JSON'u çözer, komutu uygular
│   ├── src/testler/           7 parça testi (test_led.cpp, test_perde.cpp ...)
│   ├── wokwi.toml
│   └── diagram.json
│
└── kopru/                 ← LAPTOP TARAFI: Python köprüsü (paket adı: akilli_ev)
    ├── README.md              köprünün ayrıntılı kılavuzu ve diğer modüller için kullanım
    ├── requirements.txt       çalışmak için gereken kütüphane (pyserial)
    ├── requirements-dev.txt   geliştirme için ek kütüphane (pytest)
    ├── pytest.ini             pytest ayarları
    ├── ornek_kullanim.py      diğer modüller için kısa, çalışan örnek
    ├── akilli_ev/             ASIL KOD
    │   ├── __init__.py            paketin girişi ("from akilli_ev import Ev")
    │   ├── hatalar.py             bütün hata türleri (ZamanAsimi, OnayGerekli ...)
    │   ├── protokol.py            PROTOKOL.md'nin Python hâli: kodla / çöz / doğrula
    │   ├── simulator.py           sahte NANO ve UNO (donanımsız deneme)
    │   ├── tasima.py              baytları taşıyan katman: gerçek seri port veya simülatör
    │   ├── dugum.py               tek kartla konuşma: thread, id, ack, tekrar deneme
    │   ├── ev.py                  dış dünyaya açılan Ev sınıfı
    │   ├── komutlar.py            yapay zekâ ve mobil için İZİN LİSTESİ
    │   └── __main__.py            "python -m akilli_ev" ile açılan Türkçe komut satırı
    └── tests/                 287 otomatik test (pytest)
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
| 5 | **[DONANIM.md](DONANIM.md)** | Parçalar gelince: malzeme listesi, güvenlik, CH340 sürücüsü ve ilk yükleme, parça parça kablolama (NANO B1–B8, UNO A1–A13), kalibrasyon, uçtan uca test, sunum günü | donanım gelince |
| 6 | [nano-dugum-b/README.md](nano-dugum-b/README.md), [uno-dugum-a/README.md](uno-dugum-a/README.md) | Her kartın env'leri, test sırası, kalibrasyon, elle komut örnekleri, sorun giderme | kartı kurarken |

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
# NANO (Düğüm B)
& $pio run -d nano-dugum-b -e nano                 # sadece derle (kart gerekmez)
& $pio run -d nano-dugum-b -e nano -t upload       # derle ve karta yükle
& $pio device monitor -d nano-dugum-b -e nano      # kartın yazdıklarını gör (çıkış: Ctrl+C)

# UNO (Düğüm A)
& $pio run -d uno-dugum-a -e uno
& $pio run -d uno-dugum-a -e uno -t upload
& $pio device monitor -d uno-dugum-a -e uno

# Tek bir parça testi (örnek: NANO beyaz LED, UNO sıcaklık-nem)
& $pio run -d nano-dugum-b -e test_led -t upload
& $pio run -d uno-dugum-a -e test_dht -t upload

# Bilgisayara takılı kartların COM portlarını listele
& $pio device list --serial
```

- `-d klasör` = "bu PlatformIO projesini kullan", `-e ad` = "bu env'i (derleme tarifini) kullan",
  `-t upload` = "derledikten sonra karta yükle".
- İki kart takılıyken yükleme yaparken port belirt: `--upload-port COM5`.
- **Yüklerken Serial Monitor ve köprü kapalı olmalı** (bir COM portunu aynı anda tek program kullanabilir).
- Env listeleri: NANO `nano, test_blink, test_led, test_rgb, test_fan, test_perde, test_role, test_girisler`;
  UNO `uno, uno_wokwi, test_blink, test_dht, test_pir, test_mesafe, test_buzzer, test_kapi, test_mq2, test_su, test_ldr, test_ses, test_i2c_tarayici, test_lcd, test_servo, test_rfid`.

### Köprü (Python): kurulum, testler, simülatör

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru

# Bir kez: sanal ortam ve kütüphaneler (.venv zaten kurulu; yeni bilgisayarda gerekir)
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

.venv\Scripts\python.exe -m pytest -q                      # 287 otomatik test (~12 sn)
.venv\Scripts\python.exe -m akilli_ev --sim                # DONANIMSIZ: simülatörle komut satırı
.venv\Scripts\python.exe -m akilli_ev                      # gerçek kartlar, portları kendisi bulur
.venv\Scripts\python.exe -m akilli_ev --nano COM5 --uno COM7   # portları elle ver
.venv\Scripts\python.exe ornek_kullanim.py                 # diğer modüller için örnek
```

Simülatörde `yardim` yazınca bütün komutlar listelenir (`isik 80`, `perde 100`,
`sim gaz 700`, `sim zaman 60`, `durum` ...).

### Wokwi simülatörü (firmware'i sanal devrede çalıştırmak)

```powershell
& $pio run -d nano-dugum-b -e nano        # NANO için Wokwi bu dosyayı çalıştırır
& $pio run -d uno-dugum-a -e uno_wokwi    # UNO için "uno" değil "uno_wokwi" derlenir
```

Sonra VS Code'da ilgili kart klasörünü aç, `F1` → **Wokwi: Start Simulator**.
Kurulum ve lisans adımları: [WOKWI.md](WOKWI.md).

---

## 6. Şu anki durum

| Konu | Durum |
|---|---|
| NANO firmware | 8 env'in hepsi derleniyor. Ana program: RAM 781 / 2048 bayt (%38,1), Flash 13756 / 30720 bayt (%44,8). |
| UNO firmware | 16 env'in hepsi derleniyor. `uno`: RAM 1161 / 2048 bayt (%56,7), Flash 27038 / 32256 bayt (%83,8). `uno_wokwi`: RAM 1104, Flash 24336 bayt. |
| Köprü | 287 otomatik testin hepsi geçiyor. |
| Gerçek donanım | **Henüz denenmedi.** `FAN_MIN_PWM`, `PERDE_TAM_ADIM`, `RGB_ORTAK_ANOT`, gaz/su/alkış eşikleri ve `LCD_ADRES` donanım gelince test programlarıyla ayarlanacak. |

---

## 7. Güvenlik notları

- Prototipte **220V KULLANILMAZ**; röle yalnızca küçük, düşük voltajlı bir yükü (LED, küçük lamba) anahtarlar.
- **Servo, step motor ve fan harici 5V** güç kaynağından beslenir; bütün GND'ler **ortak** bağlanır.
- **RC522 RFID 3.3V** ile beslenir; 5V'a bağlarsan bozulur.
- **MQ-2 gerçek bir gaz güvenlik cihazı değildir**; ısınma ister, kalibre edilmelidir.
- DHT11 yalnızca 0–50 °C ölçer; yangın sıcaklık eşiği bu yüzden en fazla 50'dir.
- BC547 transistör yaklaşık 100 mA taşıyabilir; fan motoru fazla akım çekip transistörü
  ısıtırsa daha güçlü bir transistör (örn. TIP120) ya da "logic level" N-kanal MOSFET gerekir.
