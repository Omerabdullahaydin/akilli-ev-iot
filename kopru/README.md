# Köprü (`kopru/`) — Laptop ile Arduino kartları arasındaki Python köprüsü

Bu klasör, **Modül 2: Akıllı Ev ve IoT Kontrol**'ün laptopta çalışan kısmıdır.
Yapay zekâ (Modül 1), mobil uygulama API'si (Modül 4) ve senaryo motoru evdeki
cihazlara **sadece bu köprü üzerinden** ulaşır. Köprü de kartlarla USB seri port
üzerinden, `PROTOKOL.md`'deki kurallara göre konuşur.

Elinde henüz donanım yoksa sorun değil: köprünün içinde iki kartın
**simülatörü** var. Firmware'in protokol davranışını (ack/state/event, hata kodları,
alarm kuralları, DHT11'in 2 sn'de bir okunması, LCD'de yazan metin, UNO'nun açılışta
~1,2 sn meşgul olması) taklit eder; bilerek taklit etmediği birkaç küçük fark 13.
bölümde listelendi. Her şeyi şimdiden deneyebilir, testleri çalıştırabilirsin.
Donanım gelince tek değişen şey "simülatörle başlat" yerine "seri porttan başlat"
demek olacak.

---

## 1. Büyük resim

```
 ┌──────────────────────── LAPTOP (beyin) ───────────────────────────┐
 │                                                                   │
 │  Modül 1 (yapay zekâ)   Modül 4 (mobil API)   senaryo motoru      │
 │          │                     │                    │             │
 │          ▼                     ▼                    ▼             │
 │   komutlar.calistir()  ──►  Ev (ev.py)  ◄── olay_dinle()          │
 │   (izin listesi)              │      │                            │
 │                       Dugum "nano"  Dugum "uno"   (dugum.py)      │
 │                               │      │                            │
 │                     SeriTasima / SimTasima        (tasima.py)     │
 └───────────────────────────────┼──────┼────────────────────────────┘
                     USB kablosu │      │ USB kablosu
                                 ▼      ▼
                   Arduino NANO (B)    Arduino UNO (A)
                   ışık, RGB, fan,     sensörler, yerel alarm,
                   perde, röle,        LCD, servo kilit, RFID
                   butonlar
```

Simülasyonda USB kabloları ve kartlar yerine bellekteki `SimNano` ve `SimUno`
nesneleri vardır (`simulator.py`). Yukarıdaki diğer her katman aynen çalışır.

---

## 2. Hiç bilmeyen biri için kavramlar (kısa sözlük)

| Kavram | Kısaca |
|---|---|
| **Seri port / COM portu** | Arduino'yu USB ile takınca Windows ona `COM5` gibi bir ad verir. Baytlar bu hattan sırayla akar. |
| **Baud** | Seri hattın hızı. İki taraf aynı hızı kullanmalı: bizde `115200`. |
| **JSON** | Veriyi metin olarak yazma biçimi: `{"cmd":"light","level":80}`. Python'da `dict` (sözlük) olur. |
| **Satır** | Her mesaj tek satır JSON'dur ve `\n` (satır sonu) ile biter. |
| **Komut / ack** | Laptop karta komut gönderir; kart her komuta tam bir **ack** (alındı) yanıtı verir: `{"type":"ack","id":17,"ok":true}`. |
| **id** | Her komuta verilen numara. Gelen ack'in hangi komuta ait olduğunu bununla anlarız. |
| **state / event** | Kartın durum raporu (`state`) ve olay bildirimi (`event`: buton, hareket, alarm...). |
| **Modül / paket** | Her `.py` dosyası bir modüldür. İçinde `__init__.py` olan klasör (`akilli_ev/`) bir pakettir. |
| **Sınıf / nesne / self** | Sınıf bir kalıptır (`Ev`), nesne o kalıptan üretilen şeydir (`ev = Ev(...)`). Sınıfın fonksiyonlarında `self`, "bu nesnenin kendisi" demektir. |
| **Thread (iş parçacığı)** | Program içinde aynı anda çalışan ikinci bir akış. Köprü, kartları dinlemek için arka planda thread'ler çalıştırır. |
| **Lock / Queue / Event** | Thread'lerin birbirini bozmadan çalışması için araçlar: kilit, kuyruk, haber bayrağı. Kodda ilk geçtikleri yerde açıklandı. |
| **Sanal ortam (venv)** | Bu projeye özel, ayrı bir Python kütüphane klasörü (`.venv`). Bilgisayardaki diğer projeleri etkilemez. |
| **pytest** | Testleri otomatik çalıştıran araç. |

---

## 3. Klasör yapısı ve her dosyanın görevi

```
kopru/
├── README.md               ← bu dosya
├── requirements.txt        ← çalışmak için gereken kütüphaneler (pyserial)
├── requirements-dev.txt    ← geliştirme için ek kütüphaneler (pytest)
├── pytest.ini              ← pytest ayarları (testler nerede, paket nerede)
├── .gitignore              ← git kullanılırsa hangi dosyalar depoya girmesin
├── ornek_kullanim.py       ← diğer modüller için kısa, çalışan örnek
├── .venv/                  ← sanal ortam (kurulumda oluşturulur, elle değiştirme)
├── akilli_ev/              ← ASIL KOD (Python paketi)
│   ├── __init__.py         ← paketin girişi; "from akilli_ev import Ev" bunu sağlar
│   ├── hatalar.py          ← bütün hata türleri (ZamanAsimi, OnayGerekli, ...)
│   ├── protokol.py         ← PROTOKOL.md'nin Python hâli: sabitler, kodla/çöz/doğrula
│   ├── simulator.py        ← sahte NANO ve UNO (donanımsız deneme için)
│   ├── tasima.py           ← baytları taşıyan katman: SeriTasima, SimTasima, port bulma
│   ├── dugum.py            ← tek kartla konuşma: thread, id, ack, tekrar deneme, yeniden bağlanma
│   ├── ev.py               ← dış dünyaya açılan Ev sınıfı (cephe)
│   ├── komutlar.py         ← yapay zekâ/mobil için İZİN LİSTESİ
│   └── __main__.py         ← "python -m akilli_ev" ile açılan Türkçe komut satırı
└── tests/                  ← otomatik testler
    ├── conftest.py         ← ortak hazırlıklar (fixture'lar)
    ├── yardimcilar.py      ← testlerin ortak küçük fonksiyonları (bekle, olay_var_mi)
    ├── test_protokol.py    ← kodlama/çözme/doğrulama
    ├── test_simulator.py   ← sahte kartlar PROTOKOL.md'ye uyuyor mu (alarm, perde, ...)
    ├── test_dugum.py       ← id, ack, tekrar deneme, ret, kopma/yeniden bağlanma
    ├── test_ev.py          ← Ev + simülatör uçtan uca, geri yükleme, kilitlenme testi
    ├── test_komutlar.py    ← izin listesi (IzinYok, GecersizArguman, OnayGerekli)
    ├── test_tasima.py      ← seri port katmanı ve port bulma (sahte pyserial ile)
    └── test_cli.py         ← komut satırı (ayrıştırma + gerçek alt süreçte deneme)
```

**Katmanlar aşağıdan yukarı:** `protokol` (kurallar) → `tasima` (bayt taşıma) →
`dugum` (bir kartla konuşma) → `ev` (iki kart + akıllı işler) → `komutlar`
(güvenlik kapısı) → `__main__` / diğer modüller. Her katman yalnızca altındakini
kullanır; böylece bir katmanı değiştirince diğerleri etkilenmez.

---

## 4. Okuma sırası (kodu anlamak için)

1. `akilli_ev/hatalar.py` — en kısa dosya; istisna (exception) ve sınıf kavramı.
2. `akilli_ev/protokol.py` — `KOMUTLAR` tablosunu `PROTOKOL.md` ile yan yana oku.
3. `akilli_ev/simulator.py` — `Saat`, sonra `SimKart`, `SimNano`, `SimUno`.
4. `akilli_ev/tasima.py` — `Tasima` arayüzü ve iki uygulaması.
5. `akilli_ev/dugum.py` — önce `komut_gonder()`, sonra `_okuma_dongusu()`.
6. `akilli_ev/ev.py` — cihaz komutları, olay dağıtımı, geri yükleme.
7. `akilli_ev/komutlar.py` — izin listesi.
8. `akilli_ev/__main__.py` — komut satırı.
9. `ornek_kullanim.py`, sonra `tests/` (testler "bu kod ne yapmalı" sorusunun en net cevabıdır).

---

## 5. Bu iskeleti sıfırdan kendin kursaydın (neden böyle?)

Bu klasör tam olarak şu adımlarla kuruldu. Sıfırdan kendin yapsaydın sırayla şunları yapardın:

1. **Klasörü oluştur:** `kopru\`. Python kodu firmware klasörlerinden ayrı dursun.
2. **Sanal ortam:** `python -m venv .venv`. Böylece `pyserial`/`pytest` yalnızca bu
   projeye kurulur; bilgisayardaki başka Python projeleri etkilenmez.
3. **Bağımlılık listesi:** `requirements.txt` (çalışmak için) ve `requirements-dev.txt`
   (test için). Takım arkadaşın tek komutla aynı kütüphaneleri kurabilsin diye.
4. **Paket klasörü:** `akilli_ev\` ve içine boş da olsa `__init__.py`. Bu dosya,
   klasörü "import edilebilir paket" yapar. Kodu tek dev dosya yerine görevlerine
   göre dosyalara böldük (protokol, taşıma, düğüm, ev...).
5. **Önce kurallar:** `protokol.py` ilk yazılan dosyadır; çünkü herkes ona dayanır.
6. **Sonra simülatör:** Donanım yokken köprüyü test edebilmek için kartların
   sahtesini yazdık. Gerçek kart ile simülatörün aynı "arayüzü" (`Tasima`) kullanması,
   köprünün farkı hiç bilmemesini sağlar.
7. **Testler:** `tests\` klasörü + `pytest.ini`. `pytest.ini` içindeki
   `pythonpath = .` satırı, testlerin `import akilli_ev` diyebilmesini sağlar.
8. **Komut satırı:** `__main__.py`. Bu özel ad sayesinde `python -m akilli_ev` çalışır.

---

## 6. Kurulum (Windows PowerShell, adım adım)

PowerShell'i aç ve proje klasörüne geç:

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru
python --version            # 3.10 veya üstü olmalı (bizde 3.13)
```

Sanal ortamı oluştur ve kütüphaneleri kur (bir kez yapılır; `.venv` zaten varsa atla):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

> **Not (Activate.ps1):** İnternetteki rehberler `.venv\Scripts\Activate.ps1` ile
> ortamı "etkinleştirmeyi" söyler. PowerShell bu betiği güvenlik ayarı yüzünden
> engelleyebilir. Buna hiç gerek yok: Her komutta doğrudan
> `.venv\Scripts\python.exe` yazarsan her zaman doğru Python ve doğru kütüphaneler
> kullanılır. Bu README hep böyle yazıyor.

---

## 7. Testleri çalıştırma

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Beklenen çıktının sonu: `322 passed in ...s` (yaklaşık 25 saniye). Her nokta (`.`)
geçen bir testtir; `F` görürsen başarısız test vardır ve pytest ayrıntısını yazar.

Faydalı varyasyonlar:

```powershell
.venv\Scripts\python.exe -m pytest -q tests\test_simulator.py     # tek dosya
.venv\Scripts\python.exe -m pytest -q -k alarm                    # adında "alarm" geçen testler
.venv\Scripts\python.exe -m pytest -v                             # her testin adını göster
```

Testlerin çoğu **sahte saat** kullanır: "60 sn ısınma", "5 dk susturma" gibi süreler
gerçekten beklenmez, saat ileri sarılır. Bu yüzden hızlıdırlar. Yalnızca UNO'nun
açılış meşguliyetini (aşağıda 11. bölüm) deneyen birkaç test gerçek saatle çalışır
ve birkaç saniye sürer; çünkü orada "gerçekten 1,2 sn geçince ne oluyor?" sorusu
test ediliyor.

---

## 8. Simülatörle deneme (donanımsız)

```powershell
.venv\Scripts\python.exe -m akilli_ev --sim
```

`yardim` yazınca bütün komutlar listelenir. İki tür komut var:

* **Cihaz komutları** (gerçek kartla da aynen çalışır): `isik 80`, `rgb 255 0 0`,
  `fan 50`, `perde 100`, `role ac`, `guvenlik ac`, `sustur`, `kilit ac`,
  `lcd "merhaba" "dunya"`, `esik gaz 450`, `durum` ...
* **Simülasyon komutları** (`sim ...`, yalnızca `--sim` ile): sensörleri "elle"
  değiştirirsin: `sim gaz 700`, `sim hareket ac`, `sim kapi ac`, `sim mesafe 20`,
  `sim kart DEADBEEF`, `sim buton sustur`, `sim alkis`, `sim reset nano`,
  `sim zaman 60` (saati 60 sn ileri sar), `sim ekran` (LCD ve buzzer ne yapıyor).

> **Isınma:** Gerçek UNO gibi simüle UNO da açıldıktan sonraki 60 sn boyunca PIR ve
> MQ-2'ye güvenmez (hareket olayı ve gaz/yangın alarmı üretmez). Beklemek
> istemezsen `sim zaman 60` yaz.

> **`sim ekran`:** LCD satırları, UNO firmware'inin (`uno-dugum-a/src/ekran.cpp`)
> gerçek LCD'ye yazacağı metnin aynısıdır: durum ekranı `Sic 24.0C Nem45%` ve
> `Isiniyor 54 sn` / `Kapi:Kapali Koru`, alarm ekranı `!! GAZ KACAGI !!` ve
> `Gaz degeri: 700` / `Susturuldu 5 dk`. Tek fark: gerçek LCD en sık 1 sn'de bir
> yenilenir.

> **Sıcaklık:** Kart DHT11'i 2 sn'de bir okur. `sim sicaklik 46` yazınca yeni değer
> durum bilgisine ve yangın kararına en geç 2 sn sonra yansır.

### Örnek oturum (gerçek çıktıdan, birkaç satır kısaltılarak)

```
> isik 80
Tamam.
> rgb 255 120 0
Tamam.
> perde 100
Tamam.
> sim zaman 5
Tamam (simülasyon).
  * [NANO] Perde hedefe ulaştı: %100
> sim ekran
  LCD   : [Sic 24.0C Nem45%]
          [Isiniyor 54 sn  ]
  Buzzer: kapali
  UNO açılalı 6.8 sn; ısınma sürüyor
> sim hareket ac
Tamam (simülasyon).
> sim zaman 60
Tamam (simülasyon).
  * [UNO] Hareket algılandı
> guvenlik ac
Tamam.
> sim kapi ac
Tamam (simülasyon).
  * [UNO] Kapı/pencere AÇILDI
  * [UNO] !!! İZİNSİZ GİRİŞ (kaynak: kapı) !!!
> sim gaz 700
Tamam (simülasyon).
  * [UNO] !!! ACİL DURUM BAŞLADI: GAZ KAÇAĞI !!!
> sim ekran
  LCD   : [!! GAZ KACAGI !!]
          [Gaz degeri: 700 ]
  Buzzer: alarm_hizli
  UNO açılalı 68.0 sn; ısınma bitti
> sim buton sustur
Tamam (simülasyon).
  * [NANO] 'Alarmı sustur' butonuna basıldı (köprü UNO'ya susturma gönderiyor)
> sim ekran
  LCD   : [!! GAZ KACAGI !!]
          [Susturuldu 5 dk ]
  Buzzer: kapali
  UNO açılalı 68.3 sn; ısınma bitti
> sim mesafe 20
Tamam (simülasyon).
  * [UNO] Kapıya biri yaklaştı (20 cm)
> sim zaman 1
Tamam (simülasyon).
> sim kart DEADBEEF
Tamam (simülasyon).
  * [UNO] RFID kart okutuldu: DEADBEEF
> durum
NANO (aktüatörler): bağlı | port: SIM-B | fw: 1.0.0-sim | son güncelleme: 0.0 sn önce
  Işık: %80   RGB: 255,120,0   Fan: %0   Röle: kapalı
  Perde: %100 (hedef %100)   Dokunmatik: yok   Pot: %50
UNO (sensörler): bağlı | port: SIM-A | fw: 1.0.0-sim | son güncelleme: 0.0 sn önce
  Sıcaklık: 24.0 °C   Nem: %45   Gaz: 700   Su: 0   Ortam ışığı: %60   Ses: 50
  Mesafe: 20 cm   Hareket: var   Kapı: açık   Kilit: kilitli
  Güvenlik modu: AÇIK   Alarmlar: GAZ KAÇAĞI   Susturuldu: evet   Siren: kapalı   Isınma: bitti
> cikis
Görüşürüz.
```

Komutları bir dosyaya yazıp toplu da çalıştırabilirsin (otomatik deneme için):

```powershell
Get-Content deneme.txt | .venv\Scripts\python.exe -m akilli_ev --sim
```

Diğer modüllerin köprüyü nasıl kullanacağını gösteren örnek:

```powershell
.venv\Scripts\python.exe ornek_kullanim.py
```

---

## 9. Bir komutun yolculuğu (örnek: `ev.isik_ayarla(seviye=80)`)

1. **ev.py** — `isik_ayarla` odayı kontrol eder ("salon" mu?), `light` komutunu
   hazırlar ve `Dugum.komut_gonder("light", level=80)`'i çağırır.
2. **dugum.py** — `protokol.komut_dogrula` ile alanları kontrol eder (80, 0-100
   arasında mı?). Yeni bir id alır (örn. 17) ve "ack bekleniyor" kaydı açar.
3. **protokol.py** — `komut_kodla` metni üretir: `{"id":17,"cmd":"light","level":80}\n`
   (Türkçe harfler çevrilir, 160 bayt sınırı kontrol edilir).
4. **tasima.py** — `SeriTasima.yaz` baytları USB'ye yazar (simülasyonda `SimTasima`
   bunları `SimNano`'ya verir).
5. **Kart** — komutu uygular, önce `{"type":"ack","id":17,"ok":true}`, hemen
   ardından `{"type":"state",...,"light":80,...}` gönderir.
6. **dugum.py (okuma thread'i)** — ack satırını okur, id 17'nin kaydını bulur ve
   bekleyen thread'i uyandırır (`threading.Event`). State'i önbelleğe yazar.
7. **ev.py** — komut başarılı olduğu için "istenen ışık = 80" diye not eder (kart
   yeniden başlarsa geri yüklemek için) ve geri döner.

Ack 0,3 sn içinde gelmezse komut **aynı id ile** tekrar gönderilir (toplam 3 deneme).
Aynı id seçildi çünkü geç kalmış bir ack da eşleşebilsin; tekrar göndermek güvenlidir
çünkü bütün komutlar **mutlak değer** ayarlar ("ışık 80" iki kez çalışsa da sonuç 80).
Kart `ok:false` derse tekrar denenmez, `KomutReddedildi` hatası verilir.

**UNO'nun açılış meşguliyeti:** UNO, `hello`'yu `setup()`'ın başında gönderir
(PROTOKOL.md'deki "en geç 2 sn içinde hello" kuralını kaçırmamak için), sonra LCD'yi
(~1,05 sn) ve RFID'i başlatır. Bu ~1,2 sn boyunca gelen komutlar kartın alım
tamponunda bekler, ack gelmez. 0,3 sn x 3 = 0,9 sn'lik tekrar deneme bütçesi bundan
kısa olduğu için köprü, UNO'nun `hello`'sundan sonra `UNO_ACILIS_MESGUL_SN`
(1,5 sn, `ev.py`) dolana kadar komut göndermeyi **bekletir**. Bu yüzden köprü
açılırken ve UNO yeniden başladıktan hemen sonra gönderilen komutlar ~1,5 sn gecikir
ama zaman aşımına düşmez.

---

## 10. Thread yapısı ve "kilitlenme" (deadlock) neden olmaz?

```
 ana program / yapay zekâ / mobil API          (komut gönderir, ack'i bekler)
          │  komut_gonder()                           ▲
          ▼                                            │ Event.set()
 ┌─────────────────────────┐   satır    ┌─────────────────────────────┐
 │ okuma thread'i (her kart│ ◄───────── │  kart / simülatör           │
 │ için bir tane)          │            └─────────────────────────────┘
 │ ack → bekleyeni uyandır │
 │ state → önbellek        │
 │ event/hello → KUYRUĞA   │──► Queue ──► olay dağıtıcı thread'i
 └─────────────────────────┘                 │ sustur butonu → UNO'ya silence
                                             │ kart yeniden başladı → geri yükle
                                             └ senin olay_dinle() fonksiyonların
```

Okuma thread'i olayları **kendisi işlemez**, sadece kuyruğa bırakır. Neden? Olay
işlenirken bir komut gönderilirse (örn. "sustur butonu → UNO'ya silence" ya da
senin geri çağırmanın içinden `ev.isik_ayarla()`), o komutun ack'ini okuyacak olan
yine okuma thread'idir. Okuma thread'i olayı işlemekle meşgul olsaydı ack'i
okuyamaz, komut ack'i bekler, okuma thread'i komutu bekler: **kilitlenme**. Ayrı
dağıtıcı thread sayesinde bu olmaz (`tests/test_ev.py::test_geri_cagirma_icinden_komut_deadlock_olmaz`).

---

## 11. Gerçek donanımla çalıştırma

1. Kartlara firmware'i yükle (`uno-dugum-a/` ve `nano-dugum-b/` klasörlerinin README'leri).
2. **Arduino IDE / PlatformIO Serial Monitor'ü KAPAT.** Bir COM portunu aynı anda
   yalnızca bir program açabilir.
3. Hangi kartın hangi portta olduğunu bilmiyorsan otomatik arama yapılır:
   ```powershell
   .venv\Scripts\python.exe -m akilli_ev
   ```
   Köprü bütün COM portlarını (Bluetooth olanlar hariç) tek tek açar, kartın
   `hello` mesajındaki `node` alanına bakar ("A" = UNO, "B" = NANO). Her port ~3 sn sürer.
4. Portları biliyorsan (Aygıt Yöneticisi → Bağlantı noktaları (COM ve LPT)):
   ```powershell
   .venv\Scripts\python.exe -m akilli_ev --nano COM5 --uno COM7
   ```
   veya ortam değişkeniyle (her seferinde yazmamak için):
   ```powershell
   $env:AKILLI_EV_NANO_PORT = "COM5"
   $env:AKILLI_EV_UNO_PORT  = "COM7"
   .venv\Scripts\python.exe -m akilli_ev
   ```
5. Ne olup bittiğini görmek için `-v` ekle (bağlantı, tekrar deneme logları).
6. USB kablosu çıkarsa köprü çökmez: 2 sn'de bir yeniden bağlanmayı dener. Kart geri
   gelince ışık/RGB/fan/röle ve güvenlik modu/eşikler otomatik geri yüklenir.
   (Kartın yeniden başladığı, gönderdiği `hello` mesajından anlaşılır. Reset sırasında
   hatta oluşan çöp baytlar `hello`'nun önüne yapışsa bile köprü onları atar.)
7. Köprü açılırken UNO ~1,5 sn bekletilir (9. bölümdeki "açılış meşguliyeti"); bu normaldir.

---

## 12. Diğer modüller nasıl entegre olur?

### Modül 1 — Yapay zekâ

Yapay zekâ **asla** `Ev` metotlarını doğrudan çağırmaz; kararını izin listesinden geçirir:

```python
from akilli_ev import Ev, komutlar
from akilli_ev.hatalar import OnayGerekli, GecersizArguman, IzinYok

ev = Ev.seri_porttan()                       # veya Ev.simulator_ile()
araclar = komutlar.llm_arac_tanimlari()      # dil modeline verilecek araç listesi (JSON Schema)

# Dil modeli şunu üretti diyelim: {"ad": "kilit", "argumanlar": {"acik": True}}
try:
    komutlar.calistir(ev, "kilit", {"acik": True})
except OnayGerekli:
    # Kullanıcıya sor: "Kapı kilidini açayım mı?"  -> "evet" derse:
    komutlar.calistir(ev, "kilit", {"acik": True}, onaylandi=True)
except (IzinYok, GecersizArguman) as hata:
    print("Model hatalı bir komut üretti:", hata)
```

**Kritik komutlar** (kullanıcı onayı şart): `kilit`, `alarm_sustur`, `guvenlik_modu`,
`siren`, `esik_ayarla`. Okuma için `durum_oku` komutu var.

`onaylandi` **yalnızca gerçek `True`/`False`** olabilir. `"evet"`, `"false"`, `1` gibi
değerler `GecersizArguman` hatası verir. (Python'da boş olmayan her değer "doğru"
sayıldığı için gevşek bir kontrol, mobil uygulamadan gelen `{"onay": "false"}`
metniyle bile kilidi açardı.) Mobil API'den gelen değeri kendin `True`/`False`'a çevir.

### Modül 4 — Mobil uygulama API'si

```python
durum = ev.durum()                 # anında, önbellekten (UNO 2 sn'de bir kendini günceller)
durum = ev.durum(tazele=True)      # iki karta da status sorar (biraz yavaş)
# durum["nano"]["durum"]["light"], durum["uno"]["durum"]["temp"], durum["uno"]["durum"]["alarms"], ...
# durum["uno"]["bagli"], durum["uno"]["son_guncelleme"] (time.time() cinsinden)
```

`Ev` nesnesi **thread güvenlidir**: web sunucusunun farklı thread'leri aynı `ev`
nesnesini kullanabilir. Programda **tek bir** `Ev` oluştur ve paylaş (aynı COM
portunu iki kez açamazsın).

### Senaryo motoru / bildirimler — olayları dinlemek

```python
def olay_geldi(olay):
    if olay["name"] == "alarm" and olay["on"]:
        bildirim_gonder(f"ACİL DURUM: {olay['kind']}")
    elif olay["name"] == "approach":
        sesli_asistan_sifre_sor()        # uzun sürecek işi kendi thread'inde yap!

ev.olay_dinle(olay_geldi)
```

Gelen olaylar (`olay["dugum"]` = "A" UNO, "B" NANO):

| `name` | Alanlar | Anlamı / önerilen tepki |
|---|---|---|
| `motion` | `on` | Hareket başladı/bitti |
| `door` | `open` | Kapı/pencere açıldı/kapandı |
| `approach` | `dist_cm` | Kapıya biri yaklaştı → "şifre iste" |
| `intrusion` | `src` (`motion`/`door`) | Güvenlik modu açıkken giriş → bildirim, `siren(True)` |
| `alarm` | `kind` (`fire`/`gas`/`water`), `on` | Acil durum başladı/bitti (kart yerelde zaten öter) |
| `rfid` | `uid` | Kart okutuldu → Modül 5 doğrular |
| `clap` | — | Alkış |
| `button` | `which` (`mode`/`silence`) | `silence`'ı köprü zaten UNO'ya iletir |
| `touch` | `on` | Dokunmatik sensör |
| `pot` | `value` | Potansiyometre (0-100) |
| `curtain_done` | `pos` | Perde hedefe vardı |
| `baglanti` (type `kopru`) | `bagli` | USB bağlantısı koptu/geldi |
| `yeniden_basladi` (type `kopru`) | — | Kart yeniden başladı, ayarlar geri yüklendi |

### Hata türleri (hepsi `akilli_ev.hatalar` içinde, hepsinin atası `AkilliEvHatasi`)

| Hata | Ne zaman | Ne yapmalı |
|---|---|---|
| `GecersizArguman` (+`BilinmeyenKomut`, `BilinmeyenOda`, `SatirCokUzun`) | Değer yanlış; karta hiç gitmedi | Değeri düzelt |
| `IzinYok` | Komut izin listesinde yok | Yapay zekâ çıktısını reddet |
| `OnayGerekli` | Kritik komut, onay yok | Kullanıcıya sor |
| `BaglantiYok` | Kart bağlı değil | Kullanıcıya "cihaz bağlı değil" de |
| `ZamanAsimi` | Kart 3 denemede de cevap vermedi | Tekrar dene / bildir |
| `KomutReddedildi` (`.err`) | Kart `ok:false` dedi (örn. `disabled`) | `.err`'e göre karar ver |

---

## 13. Tasarım kararları ve `PROTOKOL.md` yorumları

* **Tekrar deneme aynı id ile** yapılır (yukarıda 9. bölüm).
* **Köprü tanımadığı alanları reddeder** (`"room"` hariç), kart ise yok sayar.
  Amaç `levle` gibi yazım hatalarını karta göndermeden yakalamak.
* **Perde konumu geri yüklenmez:** Kart açılınca perdenin yerini bilmez ve 0 kabul
  eder. "%70'e git" desek perde zaten açıkken motor uca dayanırdı. Gerekirse perdeyi
  elle kapatıp `perde_sifirla()` çağır.
* **Siren, kilit ve LCD mesajı geri yüklenmez:** Kilit açılışta güvenli tarafta
  (kilitli) kalsın; siren/LCD anlık kararlardır, senaryo motoru `yeniden_basladi`
  olayını görüp yeniden karar verebilir.
* **`esik_ayarla` kritik sayıldı:** Gaz eşiğini 1023 yapmak gaz alarmını fiilen kapatır.
* **Simülatör, UNO firmware'inin şu yorumlarına uyar:** `lcd` için `l1`/`l2`'den en az
  biri yeterli; `config` ve `lcd` sonrasında state gelmez; `silence` alarm yokken de
  `silenced:true` yapar ve sonradan başlayan **her** alarm (bitip yeniden başlayan aynı
  tür dahil) susturmayı iptal eder; alarm olayları tür başına gelir (yangın varken
  gaz `alarms` dizisinde görünmez ama `gas on` olayı yine gelir); ısınmada state'teki
  `motion` false'tur; ses eşiğin üstünde kalırsa her 300 ms'de bir `clap` gelir.
* **Port arama sıralıdır** (her port ~3 sn). Bluetooth portları atlanır.
* **UNO'nun açılış meşguliyeti** köprü tarafında beklenir (9. bölüm). Simülatör de
  gerçek saatte (komut satırı) UNO'yu hello'dan sonra 1,2 sn meşgul tutar; sahte
  saatli testlerde bu kapalıdır (zaman kendiliğinden akmadığı için hiç bitmezdi).
* **Geri yükleme**, "istenen durum"u komut kilidini aldıktan SONRA okur; böylece
  kart yeniden başladığı anda yolda olan bir kullanıcı komutunun yeni değerini ezmez.
* **Simülatörün gerçek karttan bilerek ayrıldığı yerler:** (1) Firmware'deki
  ArduinoJson kütüphanesi bazı bozuk satırları (`{"cmd":"ping"}xyz`, tek tırnak,
  tırnaksız anahtar) PROTOKOL.md'den daha hoşgörülü şekilde kabul eder; simülatör
  PROTOKOL.md'ye uyar ve bunlara `parse` der. Köprü her zaman kusursuz JSON gönderdiği
  için bu fark yalnızca elle yazılan satırlarda görünür. (2) LCD gerçek kartta en sık
  1 sn'de bir yenilenir; simülatörde anında günceldir. (3) Fan PWM ölçeklemesi ve
  kick-start gibi elektriksel ayrıntılar yoktur.

---

## 14. Sorun giderme

| Belirti | Olası sebep / çözüm |
|---|---|
| `Hicbir kart bulunamadi` | USB kablosu (şarj kablosu olabilir, veri taşımıyor), Serial Monitor açık, sürücü (CH340 klonlarda) eksik. Aygıt Yöneticisi'ne bak. |
| `nano (COM5) su an acilamadi (... PermissionError(13, ...)); arka planda ... denenecek` | Port başka bir programda açık (Serial Monitor, Arduino IDE, başka bir köprü). Onu kapat; köprü 2 sn'de bir yeniden dener. |
| `... su an acilamadi (... FileNotFoundError(2, ...)); ...` | Böyle bir COM portu yok: numara yanlış ya da kart takılı değil. Aygıt Yöneticisi'ne bak. |
| `ZamanAsimi` | Kart takılı ama cevap vermiyor: yanlış firmware, yanlış baud, kart donmuş. `-v` ile çalıştır. |
| `YANLIS KART!` logu | `--nano` ile `--uno` portları ters verilmiş. |
| Türkçe harfler `?` görünüyor | Konsol kodlaması. PowerShell'de `[Console]::OutputEncoding = [Text.Encoding]::UTF8`. |
| Gaz alarmı gelmiyor | İlk 60 sn ısınma; simülasyonda `sim zaman 60`. Gerçekte MQ-2'yi kalibre et (`esik gaz ...`). |
