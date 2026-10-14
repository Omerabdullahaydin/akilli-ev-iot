# Düğüm B — Arduino NANO (aktüatörler)

Bu klasör, "Yapay Zekâ Destekli Akıllı Ev Arkadaşı" projesinin **Modül 2: Akıllı Ev ve IoT Kontrol** kısmındaki **NANO kartının programını** içerir. Bu belge, kodu hiç görmemiş birinin klasörü baştan sona anlayıp kartı kendi başına kurabilmesi için yazıldı.

---

## 1. Bu kart sistemde ne yapıyor?

```
                 USB kablo (seri port, 115200 baud, satır başına bir JSON)
  ┌──────────┐  ─────────────────────────────►  ┌──────────────────────────┐
  │  LAPTOP  │   {"cmd":"light","level":50}     │   Düğüm B: Arduino NANO  │
  │ (beyin)  │                                  │                          │
  │ Python   │  ◄─────────────────────────────  │ ÇIKIŞLAR: beyaz LED,     │
  │ köprüsü  │   {"type":"ack","id":0,"ok":true}│  RGB LED, fan, perde     │
  └──────────┘   {"type":"event","name":...}    │  motoru, röle            │
       │                                        │ GİRİŞLER: 2 buton,       │
       │  (ayrı USB kablo)                      │  dokunmatik, pot         │
       ▼                                        └──────────────────────────┘
  ┌──────────────────────────┐
  │  Düğüm A: Arduino UNO    │  (sensörler + yerel alarm; ayrı klasör: uno-dugum-a/)
  └──────────────────────────┘
```

- **Laptop karar verir, NANO uygular.** NANO kendi başına bir şeye karar vermez. Örneğin "alarmı sustur" butonuna basılınca NANO sadece laptopa haber verir; alarmı susturma komutunu UNO'ya laptop gönderir.
- Bütün mesaj biçimlerinin tek doğru kaynağı proje kökündeki **[`PROTOKOL.md`](../PROTOKOL.md)** dosyasıdır (bölüm 1–5). Bu firmware o dosyaya birebir uyar.
- Wi‑Fi yok, internet yok; her şey USB seri port üzerinden.

---

## 2. Klasör yapısı (iskelet)

```
nano-dugum-b/
├── platformio.ini          ← Proje ayarları: kart tipi, kütüphaneler, env'ler (derleme tarifleri)
├── README.md               ← Bu belge
├── include/
│   └── config.h            ← TÜM pin numaraları ve ayarlar (ana program da testler de buradan okur)
└── src/                    ← Kaynak kodlar
    ├── main.cpp            ← Ana programın giriş kapısı: setup() ve loop()
    ├── aktuatorler.h/.cpp  ← Beyaz LED, RGB LED, fan (kick-start dahil), röle
    ├── perde.h/.cpp        ← Perde step motoru (arka planda, bekletmeden hareket)
    ├── girisler.h/.cpp     ← Butonlar (debounce), dokunmatik sensör, potansiyometre
    ├── mesajlar.h/.cpp     ← Laptopa giden JSON mesajları: hello, ack, state, event
    ├── seri_protokol.h/.cpp← Laptoptan gelen satırları okuma, JSON çözme, komutları uygulama
    └── testler/            ← Tek parçayı deneyen küçük, bağımsız programlar
        ├── test_blink.cpp      karttaki LED yanıp söner (kablo gerekmez)
        ├── test_led.cpp        beyaz LED yavaşça parlar/söner
        ├── test_rgb.cpp        RGB: kırmızı, yeşil, mavi, beyaz
        ├── test_fan.cpp        fan hızı artar/azalır (FAN_MIN_PWM'i bulmak için)
        ├── test_perde.cpp      step motor bir tur ileri, bir tur geri
        ├── test_role.cpp       röle 2 sn'de bir çeker/bırakır
        └── test_girisler.cpp   buton/dokunmatik/pot değerlerini ekrana yazar
```

Kendiliğinden oluşan klasörler (elle dokunma, silinse de sorun olmaz):

| Klasör | Ne? |
|---|---|
| `.pio/` | Derleme çıktıları ve indirilen kütüphaneler (ArduinoJson). Silersen bir sonraki derlemede yeniden oluşur. |
| `.vscode/` | VS Code'un PlatformIO için ürettiği ayarlar. Klasörü VS Code'da açınca oluşur. |

**Neden `include/` ve `src/` ayrı?** PlatformIO'nun alışkanlığı: `include/` içindeki başlık dosyaları her yerden görülebilir. `config.h` hem ana programa hem testlere lazım olduğu için orada. Modüllerin kendi `.h` dosyalarını, eşleri olan `.cpp` dosyalarının hemen yanına (`src/`) koyduk ki ikisini birlikte bulmak kolay olsun.

**`.h` ve `.cpp` farkı nedir?** `.h` (başlık) dosyası bir menü gibidir: "Hangi fonksiyonlar var, ne alırlar, ne döndürürler." `.cpp` dosyası mutfaktır: fonksiyonların gerçek kodu oradadır. Bir dosya başka bir modülü kullanmak isterse yalnızca onun `.h` dosyasını `#include` eder.

**Wokwi dosyaları:** Klasörde `wokwi.toml` ve `diagram.json` görürsen, onlar bilgisayarda devre simülasyonu (Wokwi) içindir ve ayrıca hazırlanır; bu belgenin konusu değildir.

---

## 3. Okuma sırası (kodu anlamak için)

Her dosyanın en üstünde "bu dosya nedir, kimle bağlantılı" açıklaması var. Şu sırayla oku:

1. **`include/config.h`** — Pinler ve ayarlar. `#include`, `#define`, PWM gibi temel kavramlar burada anlatılıyor.
2. **`src/main.cpp`** — `setup()` / `loop()` nedir, neden `delay()` kullanmıyoruz (engellemeyen kod).
3. **`src/aktuatorler.h` → `src/aktuatorler.cpp`** — `.h`/`.cpp` farkı, `uint8_t`, `static`, `millis()`, fan kick-start, rölenin tık sesi olmadan başlatılması.
4. **`src/perde.h` → `src/perde.cpp`** — Step motor nasıl döner, yarım adım deseni, `micros()`, `long` ve taşma.
5. **`src/girisler.h` → `src/girisler.cpp`** — `INPUT_PULLUP`, debounce, `analogRead`, `struct`, `&` (referans).
6. **`src/mesajlar.h` → `src/mesajlar.cpp`** — JSON nedir, `F()` makrosu ve RAM, laptopa giden mesajlar.
7. **`src/seri_protokol.h` → `src/seri_protokol.cpp`** — Satır okuma, ArduinoJson ile çözme, komutların uygulanması, hata kodları.
8. **`src/testler/`** — Her biri tek başına okunabilir, en basitleri.

İpucu: Kod okumaya yeni başlıyorsan önce `src/testler/test_blink.cpp` ve `test_led.cpp`'yi oku; bunlar en kısa programlar.

---

## 4. Env'ler (derleme tarifleri) — ne zaman hangisi?

Karta aynı anda **yalnızca bir program** yüklenebilir. Hangi env'i yüklersen kartta o çalışır.

| Env | Ne yapar | Ne zaman |
|---|---|---|
| `nano` | **Asıl program.** Laptoptan JSON komutu alır, uygular, olay gönderir. (varsayılan env) | Sistem çalışırken her zaman bu yüklü olmalı. |
| `test_blink` | Karttaki "L" LED'i yanıp söner. | Kartı ilk taktığında: sürücü/kablo/yükleme çalışıyor mu? |
| `test_led` | D11'deki beyaz LED yavaşça parlar ve söner. | Beyaz LED'i bağladıktan sonra. |
| `test_rgb` | RGB LED sırayla kırmızı, yeşil, mavi, beyaz, kapalı. | RGB LED'i bağladıktan sonra; ortak anot/katot anlamak için. |
| `test_role` | Röle 2 saniyede bir çeker/bırakır. | Röle modülünü bağladıktan sonra. |
| `test_girisler` | Butonları, dokunmatiği ve potu ekrana yazar. | Butonlar, TTP223 ve pot bağlandıktan sonra. |
| `test_fan` | Fan PWM'i kademeli artar/azalır. | Fan devresi kurulduktan sonra; `FAN_MIN_PWM`'i bulmak için. |
| `test_perde` | Step motor bir tur ileri, bir tur geri. | Step motor + ULN2003 bağlandıktan sonra. |

**Önerilen kurulum sırası:** `test_blink` → `test_led` → `test_rgb` → `test_role` → `test_girisler` → `test_fan` → `test_perde` → en sonda `nano`. Her parçayı bağlayınca önce kendi testiyle dene; çalışınca bir sonrakine geç. Bir sorun çıktığında hangi parçada olduğunu böylece hemen anlarsın.

Test programları da pinleri `include/config.h`'den okur. Yani bir pini değiştirirsen testler de otomatik olarak yeni pini kullanır.

---

## 5. VS Code + PlatformIO ile derleme ve yükleme

### İlk hazırlık
1. VS Code'a **PlatformIO IDE** eklentisini kur (Eklentiler/Extensions bölümünde "PlatformIO IDE" ara).
2. VS Code'da **Dosya → Klasör Aç** ile doğrudan **`nano-dugum-b`** klasörünü aç. (PlatformIO, içinde `platformio.ini` bulunan klasörü proje olarak tanır. Üst klasörü açarsan projeyi göremeyebilir.)
3. NANO'yu USB kablosuyla bağla. Klon kartlarda CH340 USB sürücüsü gerekebilir; bilgisayar kartı görmüyorsa önce bu sürücüyü kur.

### Env seçme
- VS Code'un **en altındaki mavi çubukta** proje/env seçici bulunur (üzerinde `Default (nano-dugum-b)` ya da `env:nano` gibi bir yazı olur). Ona tıkla ve listeden örneğin `env:test_led`'i seç.
- Alternatif: Sol kenardaki **PlatformIO (uzaylı başı) simgesi → PROJECT TASKS → env:test_led → General → Upload**.

### Düğmeler (alt mavi çubuk)
| Simge | İş |
|---|---|
| ✓ (tik) | **Build**: Sadece derle (hata var mı?). Kart gerekmez. |
| → (sağ ok) | **Upload**: Derle ve karta yükle. |
| 🔌 (fiş) | **Serial Monitor**: Kartın yazdıklarını gör, karta yazı gönder. |

**Önemli:** Serial Monitor açıkken yükleme yapılamayabilir ("port busy / access denied" hatası). Önce monitörü kapat (terminalde `Ctrl+C` ya da çöp kutusu simgesi), sonra yükle. Aynı şekilde Python köprüsü çalışırken Serial Monitor açılamaz: bir seri portu aynı anda yalnızca bir program kullanabilir.

### Komut satırından (isteğe bağlı)
PlatformIO terminalinde (`nano-dugum-b` klasöründeyken):
```
pio run -e nano                 # sadece derle
pio run -e test_led -t upload   # test_led'i derle ve yükle
pio device monitor              # Serial Monitor'u aç (ayarları platformio.ini'den alır)
```

### Yükleme "not in sync" hatası verirse
Bazı ucuz klon NANO'larda eski bootloader vardır. `platformio.ini` içindeki `[nano_ortak]` bölümünde
`board = nanoatmega328new` satırını `board = nanoatmega328` yap. Bütün env'ler bu ortak bölümü kullandığı için tek satırı değiştirmen yeter.

---

## 6. Serial Monitor'dan elle komut denemek

1. `nano` env'ini yükle, Serial Monitor'u aç. Kart yeniden başlar ve şunu yazar:
   ```
   {"type":"hello","node":"B","fw":"1.0.0","proto":1}
   ```
2. Monitöre bir komut yazıp **Enter**'a bas. `platformio.ini`'deki ayarlar sayesinde satır, Enter'a basınca tek seferde ve sonunda `\n` ile gönderilir; yazdığın da ekranda görünür.
3. `id` yazmak zorunda değilsin; yazmazsan cevaptaki `id` 0 olur.

| Yazdığın | Beklenen cevap / ne olur |
|---|---|
| `{"cmd":"ping"}` | `{"type":"ack","id":0,"ok":true}` |
| `{"cmd":"status"}` | ack + `{"type":"state","node":"B","light":0,"rgb":[0,0,0],"fan":0,"curtain":0,"curtain_target":0,"relay":false,"touch":false,"pot":..}` |
| `{"cmd":"light","level":50}` | Beyaz LED yarı parlak. ack + state (`"light":50`) |
| `{"cmd":"light","on":false}` | LED söner (`"light":0`) |
| `{"cmd":"light","on":true}` | LED son parlaklığıyla (50) yanar. İlk açılışta hiç ayarlanmadıysa 100. |
| `{"cmd":"rgb","r":255,"g":120,"b":0}` | RGB LED turuncu |
| `{"cmd":"fan","speed":60}` | Fan önce 150 ms tam güç ("kick-start"), sonra %60 hız |
| `{"cmd":"curtain","pos":100}` | ack + state (`"curtain":0,"curtain_target":100`). Motor döner; ~5 sn sonra `{"type":"event","name":"curtain_done","pos":100}` |
| `{"cmd":"curtain","pos":0}` | Perde kapanır, sonunda `curtain_done` ile `"pos":0` |
| `{"cmd":"curtain_zero"}` | Motor dönmez; "şu anki yer 0" kabul edilir (kalibrasyon) |
| `{"cmd":"relay","on":true}` | Röle çeker (tık) |
| `{"cmd":"all_off"}` | Işık, RGB, fan kapanır, röle bırakır. Perde yerinde kalır. |
| `{"id":7,"cmd":"light","level":80}` | `{"type":"ack","id":7,"ok":true}` + state |

**Hata örnekleri** (her komuta mutlaka tek bir `ack` gelir):

| Yazdığın | Cevap | Neden |
|---|---|---|
| `merhaba` | `"err":"parse"` | Geçerli JSON değil |
| `{"level":5}` | `"err":"no_cmd"` | `cmd` alanı yok |
| `{"cmd":"dans"}` | `"err":"unknown_cmd"` | NANO bu komutu tanımıyor |
| `{"cmd":"light"}` | `"err":"bad_arg"` | Ne `level` ne `on` var |
| `{"cmd":"fan","speed":150}` | `"err":"bad_arg"` | 0–100 dışında |
| `{"cmd":"rgb","r":255}` | `"err":"bad_arg"` | `g` ve `b` eksik |
| 160 karakterden uzun bir satır | `"err":"too_long"` | Satır sınırı 160 bayt |

**Kartın kendiliğinden gönderdiği olaylar:**
```
{"type":"event","name":"button","which":"mode"}      ← Buton 1 (A1) basıldı
{"type":"event","name":"button","which":"silence"}   ← Buton 2 (A5) basıldı
{"type":"event","name":"touch","on":true}            ← dokunmatiğe dokunuldu (bırakınca "on":false)
{"type":"event","name":"pot","value":57}             ← pot çevrildi (en az 3 değişim, en sık 150 ms'de bir)
```

**Dikkat:** JSON'da Türkçe karakter kullanma (yalnızca ASCII). Anahtarlar ve metinler çift tırnak (`"`) ister; tek tırnak (`'`) geçersizdir.

---

## 7. Ayarları değiştirmek

Bütün sayılar `include/config.h` içinde, her birinin yanında açıklaması var. En sık değişecekler:

| Ayar | Varsayılan | Ne zaman değiştirirsin |
|---|---|---|
| `FAN_MIN_PWM` | 80 | `test_fan` ile fanın durduğu PWM'i bulunca (biraz üstünü yaz) |
| `FAN_KICK_MS` | 150 | Fan düşük hızda kalkamıyorsa artır |
| `PERDE_TAM_ADIM` | 4096 | Perde tamamen açılmak için 1 turdan fazlası gerekiyorsa (tur sayısı × 4096) |
| `ADIM_ARALIGI_US` | 1200 | Motor adım kaçırıyor/titriyorsa büyüt (yavaşlar) |
| `PERDE_TERS_YON` | 0 | "aç" deyince perde kapanıyorsa 1 yap |
| `RGB_ORTAK_ANOT` | 0 | `test_rgb`'de renkler ters çıkıyorsa 1 yap |
| `DEBOUNCE_MS` | 30 | Bir basış iki olay üretiyorsa biraz artır |

İki yol var: (1) `config.h`'deki sayıyı değiştir, ya da (2) `config.h`'ye hiç dokunmadan `platformio.ini`'de ilgili env'e şunu ekle:
```ini
build_flags =
    -D FAN_MIN_PWM=100
```
Not: `[env:nano]` bölümünde zaten bir `build_flags` var; ekleyeceğin satırı onun altına yaz, ikinci bir `build_flags` satırı açma.

Değişiklikten sonra programı **yeniden yüklemen** gerekir.

---

## 8. Programın içinden kısa bir tur

- **Neden `delay()` yok?** Kart aynı anda perdeyi döndürmeli, butonları okumalı ve komut dinlemeli. `delay()` kartı tamamen durdurur. Bunun yerine her modül `millis()`/`micros()` ile "zamanı geldi mi?" diye bakar, gelmediyse hemen çıkar. `loop()` saniyede binlerce kez döner ve her turda her modüle kısa bir söz hakkı verir.
- **Perde konumu nasıl biliniyor?** Atılan adımlar sayılıyor. Kart kapanınca bu bilgi kaybolur; açılışta konum **0 (kapalı)** kabul edilir. İlk kullanımda perdeyi elle kapatıp kartı başlat ya da `curtain_zero` gönder.
- **Fan "kick-start":** Duran motor düşük güçle kalkamayabilir; bu yüzden durmaktayken çalıştırılınca 150 ms tam güç verilip sonra istenen hıza inilir (bekletmeden, `millis()` ile).
- **Röle neden açılışta tıklamıyor?** Pin önce HIGH yazılıp sonra çıkış yapılıyor (ayrıntı `aktuatorler.cpp`).
- **Bellek:** NANO'da yalnızca 2 KB RAM var. Metinler `F("...")` ile Flash'ta tutuluyor, Arduino'nun `String` sınıfı hiç kullanılmıyor. Son derlemede ana program: **RAM %38,1 (781 / 2048 bayt), Flash %44,8 (13756 / 30720 bayt)**. Kalan RAM, çalışma sırasında JSON çözme ve fonksiyon çağrıları için kullanılıyor.
- **Laptop tarafı için not:** Komutları birer birer gönderip her birinin `ack`'ini beklemek en sağlıklısıdır. Kart her turda yalnızca bir satır işler; gelen baytlar için 64 baytlık bir alım tamponu vardır.

---

## 9. Sorun giderme

| Belirti | Olası neden / çözüm |
|---|---|
| Yüklemede `not in sync` | Eski bootloader: `board = nanoatmega328` yap (bölüm 5). |
| Yüklemede `port busy` / `access denied` | Serial Monitor ya da Python köprüsü portu kullanıyor; kapat. |
| Kart bilgisayarda görünmüyor | USB kablo yalnızca şarj kablosu olabilir; CH340 sürücüsünü kur. |
| Monitörde anlamsız karakterler | Hız uyuşmuyor: 115200 olmalı (`monitor_speed`). |
| Her komuta `parse` hatası | Tırnaklar düz çift tırnak mı (`"`)? Türkçe karakter var mı? Süslü parantezler tam mı? |
| Kendiliğinden `touch` veya `pot` olayları geliyor | A0 veya A7'ye bir şey bağlı değil, pin "havada" ve gürültü okuyor. Modülü/potu bağla (ya da denerken o pini GND'ye bağla). |
| Fan vızıldıyor ama dönmüyor | `FAN_MIN_PWM` düşük; `test_fan` ile bul. Harici 5V ve ortak GND'yi kontrol et. |
| BC547 transistör çok ısınıyor | BC547 en fazla ~100 mA taşır; motor daha fazla çekiyor. Daha güçlü bir transistör (örn. TIP120) ya da "logic level" N-kanal MOSFET kullan. |
| Step motor titriyor, dönmüyor | IN1–IN4 sırası (D4, D7, D8, D12), harici 5V, ortak GND; `ADIM_ARALIGI_US`'i büyüt. |
| Perde ters yönde | `PERDE_TERS_YON` = 1. |
| RGB renkleri ters | `RGB_ORTAK_ANOT` = 1 (ve ortak ayak 5V'a). |
| Kart arada bir kendiliğinden resetleniyor | Motor/fan NANO'nun 5V'undan besleniyor olabilir; harici 5V kullan, GND'leri birleştir. |

**Güvenlik:** Bu prototipte röleye **220V bağlanmaz**. Step motor ve fan harici 5V kaynaktan beslenir; harici kaynağın GND'si ile NANO'nun GND'si birleştirilmelidir (ortak GND).
