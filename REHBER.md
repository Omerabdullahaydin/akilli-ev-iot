# Öğrenme Rehberi: Modül 2'yi Sıfırdan Kendim Kuruyormuşum Gibi

> ⚠️ **Güncelleme (donanım sadeleştirmesi):** Bu rehber ilk tasarım (UNO + NANO) için yazıldı ve
> öğrenme amaçlı olarak olduğu gibi bırakıldı. **Proje artık yalnızca Arduino UNO kullanıyor.**
> NANO (`nano-dugum-b/`), röle, fan, perde (step motor), servo kilit, butonlar, dokunmatik sensör,
> potansiyometre ve 5 mm RGB LED koddan kaldırıldı; ışık/RGB için D8'e bağlı **WS2812B şerit LED**
> eklendi ve gaz sensörü **MQ-5** oldu. Rehberde NANO / fan / perde / röle / servo / MQ-2 geçen
> bölümler artık **geçerli değildir**; güncel bilgi için [README.md](README.md), [PROTOKOL.md](PROTOKOL.md),
> [DONANIM.md](DONANIM.md) ve [uno-dugum-a/README.md](uno-dugum-a/README.md) dosyalarına bak.
> Kavramsal bölümler (protokol, thread, simülatör, test mantığı) hâlâ geçerlidir.


Bu rehber, **"Yapay Zekâ Destekli Akıllı Ev Arkadaşı"** projesinin **Modül 2: Akıllı Ev ve IoT
Kontrol** kısmını, hiç Arduino ya da elektronikle uğraşmamış biri için baştan sona anlatır.
Amaç şu: Bu belgeyi bitirdiğinde klasörlerin neden böyle olduğunu, her dosyanın ne işe
yaradığını ve bir şeyi değiştirmek istediğinde nereye dokunacağını **kimseye sormadan**
bilebilmen. Sanki projeyi sen kurmuşsun gibi.

Rehberdeki bütün dosya, fonksiyon, env ve komut adları projedeki gerçek adlardır. Kod
parçaları gerçek dosyalardan alındı (bazı yerlerde kısaltıldı; kısaltılan yerlerde `...`
yazar). Örnek çıktılar, komutlar gerçekten çalıştırılarak alındı.

---

## İçindekiler

0. [Bu rehberi nasıl okumalısın](#0-bu-rehberi-nasıl-okumalısın)
1. [Büyük resim](#1-büyük-resim): mikrodenetleyici nedir, neden iki kart ve bir laptop, verinin yolculuğu
2. [Temel kavramlar sözlüğü](#2-temel-kavramlar-sözlüğü): pin, PWM, seri port, JSON, debounce, histerezis...
3. [Araçlar](#3-araçlar): VS Code, PlatformIO, `platformio.ini` satır satır, env, Python, venv, pytest
4. [Proje iskeletini adım adım kurmak](#4-proje-iskeletini-adım-adım-kurmak): klasörler nasıl ve neden böyle kuruldu
5. [Kodları okuma sırası](#5-kodları-okuma-sırası): hangi dosya önce, bir komutu baştan sona birlikte izleme
6. [Bir şeyi değiştirmek](#6-bir-şeyi-değiştirmek): pin, eşik, yeni bir komut
7. [Donanım olmadan deneme](#7-donanım-olmadan-deneme): Python simülatörü ve Wokwi
8. [Sık hatalar ve çözümleri](#8-sık-hatalar-ve-çözümleri)
9. [Kendi kendine alıştırmalar](#9-kendi-kendine-alıştırmalar)
10. [Sonraki adımlar](#10-sonraki-adımlar)

---

## 0. Bu rehberi nasıl okumalısın

- **Bölüm 1 ve 2'yi bilgisayarsız okuyabilirsin.** Kavramları anlamak için yeterli.
- **Bölüm 3 ve 4'ü bilgisayar başında oku.** Araçları ve klasör yapısını ekranda görerek takip et.
- **Bölüm 5'te VS Code'da dosyaları yan yana aç.** Rehber "şu dosyanın şu fonksiyonuna bak"
  dedikçe gerçekten bak. Her dosyanın en üstünde "bu dosya nedir, kimle bağlantılı, nereden
  okumaya başlamalı" yazan bir açıklama var; önce onu oku.
- **Bölüm 6, 7 ve 9 uygulamadır.** Elinde donanım olmasa da hepsini yapabilirsin.
- **Bölüm 8 başvuru tablosudur.** Bir hata görünce oraya bak.

Rehberde geçen yollar bu bilgisayara göredir: proje kökü
`C:\Users\reybe\Desktop\akilli-ev-iot`. Komutlar **PowerShell** içindir.

Diğer belgelerle ilişkisi:

| Belge | Ne zaman |
|---|---|
| [README.md](README.md) | Projenin giriş kapısı: klasör ağacı ve hızlı komutlar. |
| [PROTOKOL.md](PROTOKOL.md) | Mesaj biçimlerinin TEK doğru kaynağı. Bu rehberden sonra mutlaka oku. |
| [WOKWI.md](WOKWI.md) | Firmware'i bilgisayarda sanal devrede çalıştırmak. |
| [DONANIM.md](DONANIM.md) | Parçalar gelince kablolama, güç ve güvenlik. |
| `nano-dugum-b/README.md`, `uno-dugum-a/README.md`, `kopru/README.md` | Her parçanın ayrıntılı kılavuzu. |

---

## 1. Büyük resim

### 1.1 Mikrodenetleyici (Arduino) nedir, laptoptan farkı ne?

Arduino UNO ve Arduino NANO, üzerinde bir **mikrodenetleyici** bulunan küçük kartlardır.
Mikrodenetleyici, tek bir çipin içine sıkıştırılmış minicik bir bilgisayardır: işlemcisi,
belleği ve dış dünyayla konuştuğu bacakları (pinleri) aynı çipin içindedir. UNO ve NANO
**aynı çipi** kullanır: **ATmega328P**.

| | Arduino UNO / NANO | Laptop |
|---|---|---|
| İşlemci | ATmega328P, 16 MHz, 8 bitlik | Çok çekirdekli, GHz düzeyinde, 64 bitlik |
| RAM (değişkenlerin durduğu yer) | **2 KB** (2048 bayt) | Birkaç GB (milyonlarca kat fazla) |
| Program belleği | 32 KB Flash (bir kısmı bootloader'a ayrılmış) | Yüzlerce GB disk |
| İşletim sistemi | **Yok.** Kartta tek bir program vardır ve sonsuza kadar döner | Windows |
| Programlama dili | C++ (Arduino çatısıyla) | Python (bizim köprü) |
| Güçlü yanı | Pinlerinden elektrik sinyali okur ve yazar; anında açılır; ucuz, sade, güvenilir | Hesap gücü, yapay zekâ, internet, ekran, ses |

Bir benzetme: **Laptop beyindir, Arduino'lar refleksler ve ellerdir.** Beyin "ışığı aç" diye
karar verir; el, LED'e giden pini 5 volta çeker. Ama sıcak bir şeye dokununca elini çekmen
için beynin düşünmesini beklemezsin; bu bir reflekstir. Bizim projede UNO'nun yangın, gaz ve
su alarmı tam olarak böyle bir reflekstir (aşağıda).

**2 KB ne kadar az?** UNO'nun laptopa gönderdiği tek bir `state` mesajı yaklaşık 280
karakterdir; yani RAM'in yedide biri kadar. Bu yüzden kodda metinler `F("...")` ile program
belleğinde tutulur, Arduino'nun `String` sınıfı hiç kullanılmaz ve mesajlar RAM'de
biriktirilmeden parça parça gönderilir. Bunları Bölüm 2'de ve kod yorumlarında göreceksin.

### 1.2 Neden iki kart ve bir laptop?

1. **Yapay zekâ Arduino'da çalışmaz.** Takım raporunda da yazdığı gibi UNO ve NANO, yapay
   zekâ, ses tanıma ya da mobil uygulama sunucusu çalıştıramaz. Bunlar laptopta (Python'da)
   çalışır. Kartlar yalnızca sensör okur ve cihaz sürer.
2. **Pinler yetmez.** Takım raporundaki pin planında UNO'nun bütün pinleri sensörlere,
   LCD'ye, servoya ve RFID'ye gidiyor; boş pin kalmıyor. Işık, RGB LED, fan, perde motoru ve
   röle için ikinci bir karta (NANO) ihtiyaç var.
3. **Görev ayrımı.** Alarm kartı (UNO) ile motor süren kart (NANO) ayrı olunca biri
   takıldığında öteki etkilenmez. Hayati alarm kararı motorlardan ve laptoptaki programdan
   bağımsızdır; yalnız kartın elektriğe ihtiyacı vardır (ayrıntı: Bölüm 1.5).
4. **USB yeter.** Her kart laptopa bir USB kablosuyla bağlanır. Aynı kablo hem kartı besler
   hem de veriyi taşır. Wi‑Fi, MQTT, internet yok; kurulum basit.

```
            ┌────────────── LAPTOP (beyin) ──────────────┐
            │  yapay zekâ, ses, mobil API, senaryo motoru│  <- diğer modüller
            │                 │                          │
            │        kopru/ (Python köprüsü)             │  <- Modül 2
            └────────┬───────────────────────┬───────────┘
              USB    │                       │    USB
                     ▼                       ▼
           ┌──────────────────┐    ┌──────────────────┐
           │ Düğüm A: UNO     │    │ Düğüm B: NANO    │       <- Modül 2
           │ sensörler + alarm│    │ aktüatörler      │
           └──────────────────┘    └──────────────────┘
```

Kartlar birbirleriyle **doğrudan konuşmaz**; her şey laptop üzerinden geçer.

### 1.3 Bir "ışığı aç" komutunun yolculuğu

Kullanıcı yapay zekâya "Salonun ışığını aç" diyor. LED yanana kadar neler oluyor?
Her kutunun yanında o işi yapan **dosya ve fonksiyon** yazıyor; Bölüm 5'te bunları tek tek
açıp okuyacağız.

```
 Kullanıcı: "Salonun ışığını aç"
     │
     ▼
 [Modül 1: yapay zekâ]  karar üretir: ad = "isik_ayarla", argumanlar = {"acik": True}
     │   komutlar.calistir(ev, "isik_ayarla", {"acik": True})
     ▼
 [kopru/akilli_ev/komutlar.py]  izin listesinde var mı? argüman doğru türde mi? kritik mi?
     │   Ev.isik_ayarla(ev, acik=True)
     ▼
 [kopru/akilli_ev/ev.py]        oda "salon" mu? -> self._gonder("B", "light", on=True)
     │   Dugum.komut_gonder("light", on=True)
     ▼
 [kopru/akilli_ev/dugum.py]     yeni bir id alır (örn. 17), "ack bekleniyor" kaydı açar
     │   protokol.komut_kodla("light", {"on": True}, 17)
     ▼
 [kopru/akilli_ev/protokol.py]  b'{"id":17,"cmd":"light","on":true}\n'
     │   SeriTasima.yaz(...)
     ▼
 [kopru/akilli_ev/tasima.py] ====== USB kablosu, 115200 baud (35 bayt ~ 3 ms) ======>
     ▼
 [NANO] Arduino gelen baytları 64 baytlık bir alım tamponunda biriktirir
     │   loop() -> seriProtokolGuncelle(): baytları tek tek toplar, '\n' gelince satır tamam
     ▼
 [nano-dugum-b/src/seri_protokol.cpp]  satiriIsle(): JSON'u çözer, cmd = "light"
     │   komutIsik(): "level" yok, "on" true -> isikAc()
     ▼
 [nano-dugum-b/src/aktuatorler.cpp]    isikAyarla(100) -> analogWrite(11, 255)  ==> LED YANAR
     │
     ▼
 [nano-dugum-b/src/mesajlar.cpp]  mesajAckBasarili(17): {"type":"ack","id":17,"ok":true}
     │                            mesajDurum():         {"type":"state","node":"B","light":100,...}
     │ <====== USB ======
     ▼
 [kopru/akilli_ev/dugum.py]  okuma thread'i satırı okur -> _ack_isle(): id 17'yi bekleyeni uyandırır
     ▼
 komut_gonder() geri döner -> Ev "istenen ışık = 100" diye not alır -> calistir() hatasız biter
     ▼
 Yapay zekâ: "Salonun ışığını açtım."
```

Dikkat edilecek noktalar:

- **Her katman yalnızca bir altındakini tanır.** Yapay zekâ JSON'u, id'yi, COM portunu hiç
  bilmez; sadece `komutlar.calistir()` çağırır. Böylece bir katmanı değiştirince diğerleri
  etkilenmez.
- **Hatalı komut karta hiç gitmez.** "Işık 150 olsun" gibi bir değer daha laptopta
  `GecersizArguman` hatasıyla durdurulur.
- **"on": true neden 100 yaptı?** NANO, "son sıfır olmayan parlaklığı" hatırlar; kart yeni
  açıldıysa bu değer 100'dür (PROTOKOL.md, `light` komutu).
- **Ack gelmezse** köprü aynı komutu aynı id ile en fazla 3 kez gönderir. Bu güvenlidir,
  çünkü bütün komutlar "şu değer olsun" der; "aç/kapa değiştir" gibi bir komut yoktur.

### 1.4 Bir sensör değerinin yolculuğu

Şimdi ters yön: mutfakta gaz kaçağı var. UNO'nun MQ-2 sensöründen mobil uygulamaya kadar:

```
 MQ-2 gaz sensörü ──(0-5 V arası gerilim)──> UNO'nun A0 pini
     │
     ▼  her 100 ms'de bir:
 [uno-dugum-a/src/sensorler.cpp]  analogSensorleriGuncelle(): sensor.gaz = analogRead(PIN_MQ2)  -> örn. 612
     │
     ▼  her loop() turunda:
 [uno-dugum-a/src/alarm.cpp]  alarmGuncelle(): ısınma bitti mi? 612 >= esik.gaz (400) mü?  -> EVET
     ├──> buzzer 200 ms öt / 200 ms sus  (buzzerGuncelle)     <- LAPTOP OLMASA BİLE
     ├──> LCD'de "!! GAZ KACAGI !!"      (ekran.cpp)          <- LAPTOP OLMASA BİLE
     └──> alarmOlayiGonder(): {"type":"event","name":"alarm","kind":"gas","on":true}
              ====== USB ======>
 [kopru/akilli_ev/dugum.py]  okuma thread'i: satir_coz() -> type "event" -> dinleyiciye haber ver
     ▼
 [kopru/akilli_ev/ev.py]  _dugumden_haber(): olayı KUYRUĞA koyar (okuma thread'i hemen işine döner)
     │   dağıtıcı thread: _dagitim_dongusu() -> _haberi_isle() -> olaya "dugum": "A" ekler
     ▼
 ev.olay_dinle(...) ile kaydolmuş fonksiyonlar çağrılır: mobil bildirim, sesli uyarı (diğer modüller)
```

Bunun yanında UNO **her 2 saniyede bir** bütün durumunu gönderir
(`periyodikDurumGonder()` -> `durumGonder()`):

```json
{"type":"state","node":"A","temp":24.0,"hum":45,"motion":false,"door_open":false,"dist_cm":123,"gas":612,"water":20,"light":64,"sound":80,"armed":false,"alarms":["gas"],"silenced":false,"siren":false,"lock_open":false,"warming":false}
```

Köprü bunu `Dugum._durum_isle()` ile önbelleğe yazar. Mobil uygulama `ev.durum()` dediğinde
kartı beklemeden bu son bilgiyi alır: `ev.durum()["uno"]["durum"]["gas"]` -> `612`.

### 1.5 Kim neye karar verir?

| Karar | Kim verir | Neden |
|---|---|---|
| Yangın / gaz kaçağı / su baskını alarmı, buzzer, LCD uyarısı | **UNO** (kendi başına) | Hayati. Laptoptaki program çökse, donsa ya da veri bağlantısı kopsa bile, kart güç aldığı sürece çalışmalı. (Güç notu tablonun altında.) |
| "Bu RFID kartı ev halkından mı?", "Kapıyı aç" | Laptop (Modül 5, güvenlik) | UNO yalnızca kart numarasını bildirir (`rfid` olayı). |
| "Güvenlik modu açıkken hareket var, sireni çal" | Laptop | UNO yalnızca `intrusion` olayı gönderir; siren için `{"cmd":"siren","on":true}` gelmelidir. |
| "Alarmı sustur" butonuna basıldı | Laptop (köprü) | NANO yalnızca `button` olayı gönderir; köprü UNO'ya `silence` yollar. |
| Işık, fan, perde, RGB, röle | Laptop | NANO yalnızca söyleneni yapar. |

> **Güç notu (önemli, yanlış anlaşılmasın):** Kartın kendi başına karar vermesi, laptop
> olmadan **elektrik bulabileceği** anlamına gelmez. Bizim kurulumda UNO gücünü laptopun
> USB'sinden alır; harici 5V adaptör yalnızca servo ve motorları besler ve iki kaynağın
> yalnızca GND'leri birleşir. Bu yüzden USB kablosu çıkarsa ya da laptop kapanıp USB'ye güç
> vermeyi keserse (bazı laptoplar uykuda da keser) UNO tamamen kapanır, alarm da çalmaz.
> Laptoptan gerçekten bağımsız bir alarm isteniyorsa UNO'yu ayrıca besle: yuvarlak DC
> girişine 7–12 V bir adaptör tak. UNO, bu giriş ile USB arasında hangisini kullanacağını
> kendisi seçer ve USB'den veri akışı sürer. Laptopsuz deneme için: DONANIM.md, test T23.

---

## 2. Temel kavramlar sözlüğü

Her kavramın yanında projede nerede geçtiği yazıyor. İlk okumada hepsini ezberlemen gerekmez;
kodda bir kavramla karşılaşınca buraya dön.

### Elektrik ve donanım

**Pin** — Kartın kenarındaki, kablo bağladığımız metal uçlar. Dijital pinler `D0`–`D13`,
analog pinler `A0`–`A5` (NANO'da `A0`–`A7`) diye adlandırılır. Kodda dijital pin yalnızca
numarasıyla yazılır: D11 için `11`. Örnek: NANO'da beyaz LED D11'e bağlı
(`nano-dugum-b/include/config.h` içinde `#define PIN_ISIK 11`). `D0` ve `D1` USB haberleşmesi
için ayrılmıştır; onlara hiçbir şey bağlanmaz.

**Dijital / analog** — Dijital sinyalin yalnızca iki durumu vardır: `HIGH` (yaklaşık 5 V) ve
`LOW` (0 V). `digitalRead(pin)` okur, `digitalWrite(pin, HIGH)` yazar. Analog sinyal ise
aradaki her değeri alabilir. Arduino, analog pindeki 0–5 V gerilimi `analogRead(pin)` ile
**0–1023** arasında bir sayıya çevirir (0 V -> 0, 5 V -> 1023). Örnek: kapı düğmesi dijitaldir
(UNO D7), gaz sensörü analogdur (UNO A0). NANO'nun A6 ve A7 pinleri **yalnızca** analog
okuyabilir; potansiyometre bu yüzden A7'de.

**Giriş / çıkış** — Bir pin ya okunur (giriş, `INPUT`) ya da yazılır (çıkış, `OUTPUT`). Bunu
programın başında `pinMode(pin, OUTPUT)` ile seçeriz. Sensörler girişe, LED ve motorlar
çıkışa bağlanır.

**PWM (darbe genişlik modülasyonu)** — Arduino gerçek bir "2,5 volt" üretemez; pin ya 0 V ya
5 V'tur. PWM, pini saniyede yüzlerce kez çok hızlı açıp kapatır. `analogWrite(pin, 0..255)`
ile pinin ne kadar süre açık kalacağını seçeriz: `0` = hep kapalı, `255` = hep açık, `128` =
yarı yarıya. LED bunu "yarı parlak", motor "yarı hız" olarak algılar. Yalnızca bazı pinler
PWM verebilir: **D3, D5, D6, D9, D10, D11**. Bu yüzden NANO'da beyaz LED D11'de, RGB LED
D3/D5/D6'da, fan D10'da. (UNO'da Servo kütüphanesi Timer1'i kullandığı için D9 ve D10'un
PWM'i kapanır; orada PWM kullanmıyoruz.)

**Pull-up direnci ve `INPUT_PULLUP`** — Bir düğmenin bir ucu pine, öbür ucu GND'ye (0 V)
bağlıysa, düğmeye basılmadığında pin hiçbir yere bağlı değildir; "havada" kalır ve gürültü
yüzünden rastgele HIGH/LOW okur. Pull-up direnci pini hafifçe 5 V'a çeker. `INPUT_PULLUP`,
işlemcinin içindeki bu direnci (yaklaşık 20-50 kiloohm) açar; dışarıdan direnç takmaya
gerek kalmaz. Sonuç: **düğme serbest = HIGH, düğme basılı = LOW** (mantık terstir). Örnek:
UNO kapı düğmesi D7, NANO butonları A1 ve A5. Tersine, pini GND'ye çeken dirence
**pull-down** denir; Wokwi devresinde dokunmatik sensörün yerine konan butonda 10K
pull-down kullanıldı.

**Sensör / aktüatör** — Sensör ölçer (DHT11 sıcaklık-nem, PIR hareket, HC-SR04 mesafe, MQ-2
gaz...). Aktüatör bir şeyi hareket ettirir ya da değiştirir (LED, fan motoru, step motor,
servo, buzzer, röle). Düğüm A (UNO) çoğunlukla sensörleri, Düğüm B (NANO) aktüatörleri yönetir.

### Haberleşme

**Seri port** — Kart ile laptop USB kablosu üzerinden **seri** haberleşir: baytlar tek tek,
sırayla gider. Windows karta `COM5` gibi bir ad verir (Aygıt Yöneticisi -> Bağlantı
noktaları). Kart tarafında bu hat `Serial` nesnesidir: `Serial.begin(115200)` başlatır,
`Serial.print(...)` laptopa yazar, `Serial.read()` laptoptan geleni okur. İki önemli kural:
(1) **Port açıldığı anda Arduino kendini yeniden başlatır**; bu yüzden her bağlantıda önce
`hello` mesajı gelir. (2) **Bir COM portunu aynı anda yalnızca bir program açabilir**
(Serial Monitor açıkken yükleme yapılamaz, köprü bağlanamaz).

**Baud** — Seri hattın hızı, saniyede gönderilen bit sayısı. Bizde **115200**; yaklaşık
saniyede 11.500 karakter. İki taraf **aynı** hızı kullanmak zorundadır; kullanmazsa ekranda
anlamsız karakterler görürsün. Kartta `SERI_HIZ` (config.h), Serial Monitor'da
`monitor_speed` (platformio.ini), köprüde `BAUD` (protokol.py).

**JSON** — Veriyi düz metin olarak yazmanın standart bir yolu. `{ }` bir **nesne**dir, içinde
`"anahtar": değer` çiftleri vardır. Değer bir metin (`"salon"`), sayı (`80`, `24.5`),
`true`/`false`, `null` (yok) ya da liste (`[255,120,0]`) olabilir. Metinler **düz çift
tırnak** (`"`) ister. Örnek: `{"id":17,"cmd":"light","level":80}`. Python'da JSON bir
sözlüğe (`dict`) dönüşür; Arduino tarafında ArduinoJson kütüphanesi çözer.

**Protokol** — İki tarafın önceden anlaştığı konuşma kuralları: hangi mesaj hangi alanları
taşır, hata olunca ne olur, satır en fazla kaç bayt olabilir. Bizim protokolümüz
**[PROTOKOL.md](PROTOKOL.md)** dosyasıdır. Bir sözleşme gibidir: firmware, köprü ve
simülatör ona uyar. Bir şey değişecekse **önce PROTOKOL.md** değişir (takımla konuşarak).

**ack** — "Acknowledge", yani "aldım" cevabı. Kart **her komuta tam olarak bir** ack gönderir:
`{"type":"ack","id":17,"ok":true}` ya da hata varsa `{"type":"ack","id":17,"ok":false,"err":"bad_arg"}`.
`id` sayesinde laptop hangi cevabın hangi komuta ait olduğunu bilir. Hata kodları: `parse`,
`too_long`, `no_cmd`, `unknown_cmd`, `bad_arg`, `disabled`.

**state ve event** — `state` kartın o anki bütün durumudur ("ışık 80, fan 0, perde %40...").
`event` ise "şu oldu" bildirimidir ("kapı açıldı", "butona basıldı"). `hello` kart açılınca
bir kez gelir.

### Yazılım teknikleri

**`millis()` ve engellemeyen kod** — Projenin en önemli fikri. `millis()`, kart açıldığından
beri geçen milisaniyeyi verir. `delay(2000)` yazsaydık kart 2 saniye boyunca hiçbir şey
yapamazdı: komut okuyamaz, alarm çalamaz, perde motoru adım atamazdı. Bunun yerine her iş
"zamanı geldi mi?" diye bakar, gelmediyse hemen çıkar:

```cpp
if (millis() - sonOkuma >= 2000) {   // son okumadan 2 sn geçti mi?
    sonOkuma = millis();
    // sensörü oku
}
```

`loop()` saniyede binlerce kez döner ve her turda her modüle kısa bir söz hakkı verir. Neden
`millis() - son >= süre` biçiminde yazıyoruz? `millis()` yaklaşık 49,7 günde bir sıfırlanır;
çıkarma biçimi bu anda bile doğru çalışır (`aktuatorler.cpp` ve `sensorler.cpp`'nin
başındaki açıklamalar). `delay()` yalnızca test programlarında kullanıldı, çünkü orada kart
tek bir iş yapıyor.

**Debounce (titreşim süzme)** — Mekanik bir düğmeye basınca içindeki metal parçalar birkaç
milisaniye "seker"; Arduino tek basışı 5-10 basış sanabilir. Çözüm: okunan değer belli bir
süre hiç değişmeden aynı kalırsa ona inan. NANO butonlarında 30 ms (`DEBOUNCE_MS`), UNO kapı
düğmesinde 50 ms (`KAPI_DEBOUNCE_MS`).

**Histerezis** — Açma ve kapama eşiklerini farklı tutmak. Gaz alarmı `gas >= 400` olunca
başlar ama ancak `gas < 350` durumu 5 saniye sürünce biter. Neden? Değer tam 400 civarında
titreşirse (399, 401, 398...) alarm saniyede birkaç kez açılıp kapanmasın. Ev termostatları
da böyle çalışır. Projede başka bir örnek: `approach` olayı mesafe eşiğin altına inince
gelir, ama tekrar gelmesi için kişinin `eşik + 15 cm`'den uzağa gitmesi gerekir.

**Isınma süresi** — MQ-2 gaz sensörünün içinde bir ısıtıcı vardır; açılışta değeri yüksek
başlar ve dakikalar içinde oturur. PIR hareket sensörü de açılışta rastgele tetiklenir. Bu
yüzden UNO açıldıktan sonraki ilk **60 saniye** (`ISINMA_MS`) boyunca hareket olayı ve
gaz/yangın alarmı üretmez; `state` içinde `"warming":true` görünür. Su alarmı bundan
etkilenmez.

**Kalibrasyon** — Kodu kendi parçalarına göre ayarlamak. Her sensör biraz farklıdır: senin
MQ-2'n temiz havada 180 okurken bir başkası 300 okuyabilir. Yöntem hep aynı: ilgili test
programını yükle, "normal" ve "olay" durumundaki değerleri not et, eşiği ikisinin arasına
koy. Örnekler: `test_mq2` ile `GAZ_ESIK`, `test_fan` ile `FAN_MIN_PWM`, `test_i2c_tarayici`
ile `LCD_ADRES`. Perdeyi elle kapatıp `curtain_zero` göndermek de bir kalibrasyondur.

### Araç zinciri

**Kütüphane** — Başkasının yazdığı hazır kod paketi. LCD'nin, DHT sensörünün ya da RFID
okuyucunun karmaşık zamanlamalarını biz yazmayız. Projede: ArduinoJson, DHT sensor library,
LiquidCrystal_I2C, Servo, MFRC522 (Wire ve SPI Arduino ile birlikte gelir). PlatformIO
bunları `platformio.ini`'deki `lib_deps` satırına bakarak internetten indirir. Python
tarafında: pyserial (seri port) ve pytest (testler).

**Derleme / yükleme** — Derleme (Build): Senin yazdığın C++ kodunu işlemcinin anladığı makine
koduna çevirmek. Laptopta olur, **kart gerekmez**; sonuç `.pio/build/<env>/firmware.hex`
dosyasıdır. Yükleme (Upload): Bu dosyayı USB üzerinden kartın Flash belleğine yazmak.
PlatformIO derleme için `avr-g++`, yükleme için `avrdude` adlı araçları kendisi indirir.

**Firmware** — Kartın Flash belleğine yüklenen program. Kartta aynı anda **tek** bir firmware
olur: test programı yüklersen ana programın yerini alır. Test bitince ana programı (`nano`
ya da `uno` env'i) tekrar yüklemeyi unutma.

**Bootloader** — Kartta fabrikadan hazır gelen küçük program. Kart her açıldığında bir an
"yeni program geliyor mu?" diye bekler; geliyorsa onu Flash'a yazar. Ucuz klon NANO'larda
eski bir bootloader olabilir; o zaman yüklemede "not in sync" hatası alırsın (Bölüm 8).

**RAM / Flash ve `F()`** — Flash (32 KB) programın durduğu kalıcı bellek, RAM (2 KB)
değişkenlerin durduğu küçük geçici bellek. Kodda `"metin"` yazınca metin açılışta RAM'e de
kopyalanır; `F("metin")` yazınca yalnızca Flash'ta kalır. RAM dolarsa kart rastgele yeniden
başlar; en zor bulunan hatalardandır. Derleme çıktısındaki `RAM:` satırına her zaman bak.

---

## 3. Araçlar

### 3.1 Genel bakış

| Araç | Ne işe yarar | Nerede |
|---|---|---|
| **VS Code** | Kod düzenleyici. Bütün dosyaları burada açıp okursun. | Bilgisayarda kurulu |
| **PlatformIO IDE** (VS Code eklentisi) | Arduino kodunu derler, karta yükler, Serial Monitor açar, kütüphaneleri indirir. Arduino IDE'nin daha düzenli hâli. | VS Code -> Extensions |
| **PlatformIO Core** (`pio`) | Aynı işleri komut satırından yapan program. | `C:\Users\reybe\.platformio\penv\Scripts\pio.exe` |
| **Python 3.13** | Köprünün dili. | `python --version` |
| **venv** | Projeye özel Python kütüphane klasörü. | `kopru\.venv\` |
| **pip** | Python kütüphanelerini kuran araç. | venv'in içinde |
| **pytest** | Python testlerini otomatik çalıştırır. | venv'in içinde |
| **Wokwi Simulator** (VS Code eklentisi) | Firmware'i sanal devrede çalıştırır. | [WOKWI.md](WOKWI.md) |

### 3.2 VS Code ve PlatformIO ile çalışmak

1. VS Code'da **File -> Open Folder** ile doğrudan bir kart klasörünü aç: `nano-dugum-b`
   ya da `uno-dugum-a`. PlatformIO, içinde `platformio.ini` bulunan klasörü proje olarak
   tanır; üst klasörü (`akilli-ev-iot`) açarsan projeyi göremeyebilir.
2. En alttaki mavi çubukta şu düğmeler çıkar:

   | Simge | İş |
   |---|---|
   | env seçici (`Default (nano-dugum-b)` ya da `env:nano` yazar) | Hangi derleme tarifinin kullanılacağını seçer |
   | ✓ (tik) | **Build**: sadece derle (kart gerekmez) |
   | → (sağ ok) | **Upload**: derle ve karta yükle |
   | Fiş simgesi | **Serial Monitor**: kartın yazdıklarını gör, karta yazı gönder |
   | Çöp kutusu | **Clean**: derleme çıktılarını sil |

3. Sol kenardaki PlatformIO (uzaylı başı) simgesinde **PROJECT TASKS** altında her env için
   aynı işler listelenir; bir de **New Terminal** vardır. O terminalde `pio` komutu doğrudan
   çalışır.

Komut satırından aynı işler (PowerShell, proje kökünde):

```powershell
$pio = "C:\Users\reybe\.platformio\penv\Scripts\pio.exe"
cd C:\Users\reybe\Desktop\akilli-ev-iot
& $pio run -d nano-dugum-b -e nano                 # Build
& $pio run -d nano-dugum-b -e nano -t upload       # Upload
& $pio device monitor -d nano-dugum-b -e nano      # Serial Monitor (çıkış: Ctrl+C)
```

`&` işareti PowerShell'e "bu değişkendeki programı çalıştır" der. `-d` proje klasörünü,
`-e` env'i, `-t` hedefi (target) seçer. Başarılı bir derlemenin sonu şöyle görünür:

```
RAM:   [====      ]  38.1% (used 781 bytes from 2048 bytes)
Flash: [====      ]  44.8% (used 13756 bytes from 30720 bytes)
========================= [SUCCESS] Took 1.11 seconds =========================
```

### 3.3 `platformio.ini` satır satır

`platformio.ini`, PlatformIO'ya "hangi kart, hangi çatı, hangi kütüphaneler, hangi dosyalar"
sorularının cevabını veren ayar dosyasıdır. Arduino IDE'de menülerden seçtiğin her şey
burada yazılıdır; projeyi başka bilgisayara kopyalayan herkes aynı ayarlarla derler. Biçimi
**INI**'dir: `[bölüm]` yeni bölüm başlatır, `anahtar = değer` bir ayardır, `;` ile başlayan
satır yorumdur.

Aşağıda `nano-dugum-b/platformio.ini` dosyasının **yorumları çıkarılmış** hâli var (gerçek
dosyada her satırın üstünde Türkçe açıklama yazar; `test_blink` dışındaki test env'leri
burada kısaltıldı):

```ini
[platformio]
default_envs = nano

[nano_ortak]
platform = atmelavr
board = nanoatmega328new
framework = arduino
monitor_speed = 115200
monitor_filters = send_on_enter
monitor_eol = LF
monitor_echo = yes

[env:nano]
extends = nano_ortak
build_src_filter = +<*> -<testler/>
lib_deps =
    bblanchon/ArduinoJson@^7.4.3
build_flags =
    -D SERIAL_TX_BUFFER_SIZE=256

[env:test_blink]
extends = nano_ortak
build_src_filter = -<*> +<testler/test_blink.cpp>
```

| Satır | Anlamı | Neden böyle? |
|---|---|---|
| `[platformio]` | PlatformIO'nun genel ayarlar bölümü. | |
| `default_envs = nano` | Env seçmeden Build/Upload dersen `nano` kullanılır. | Varsayılan olarak hep ana program yüklensin. |
| `[nano_ortak]` | Bizim verdiğimiz bir ad. Kendisi bir env **değil**, ortak ayarların durduğu bir depo. | Aynı satırları 8 env'de tekrar yazmamak için. |
| `platform = atmelavr` | AVR işlemci ailesinin araçlarını (derleyici, yükleyici) kullan. | ATmega328P bir AVR işlemcisidir. |
| `board = nanoatmega328new` | Kart modeli: yeni bootloader'lı NANO. | Eski bootloader'lı klon kartta yükleme "not in sync" hatası verirse burası `nanoatmega328` yapılır. Tek satır, bütün env'leri etkiler. |
| `framework = arduino` | Arduino çatısı: `setup()`, `loop()`, `digitalWrite()`, `Serial`... | Bu fonksiyonlar buradan gelir. |
| `monitor_speed = 115200` | Serial Monitor'un hızı. | Koddaki `Serial.begin(SERI_HIZ)` ile **aynı** olmalı. |
| `monitor_filters = send_on_enter` | Yazdığın satırı Enter'a basınca tek seferde gönderir. | Yoksa her tuş anında karta gider. |
| `monitor_eol = LF` | Enter'a basınca satır sonu olarak yalnızca `\n` gider. | PROTOKOL.md satırların `\n` ile bitmesini ister. |
| `monitor_echo = yes` | Yazdığın metni ekranda da görürsün. | Yoksa ne yazdığını göremezsin. |
| `[env:nano]` | Ana programın derleme tarifi. | |
| `extends = nano_ortak` | `[nano_ortak]`'taki her şeyi miras al (kopyala). | |
| `build_src_filter = +<*> -<testler/>` | `src/` altındaki her şeyi derle, `src/testler/` klasörü hariç. | Aşağıda 3.5. |
| `lib_deps = bblanchon/ArduinoJson@^7.4.3` | ArduinoJson kütüphanesini indir ve kullan. | Aşağıda 3.6. |
| `build_flags = -D SERIAL_TX_BUFFER_SIZE=256` | Derleyiciye bir `#define` verir. | Arduino'nun seri **gönderme** tamponu varsayılan 64 bayt. `ack + state + curtain_done` yaklaşık 230 bayt tuttuğu için tampon dolup `Serial.print()` beklemesin (o sırada perde motoru adım atamazdı) diye 256 yaptık. Bedeli 192 bayt RAM. |
| `[env:test_blink]` ve `-<*> +<testler/test_blink.cpp>` | Önce her şeyi çıkar, sonra yalnızca `test_blink.cpp`'yi ekle. | Her test kendi başına bir programdır. |

`uno-dugum-a/platformio.ini` aynı fikri kullanır, birkaç ek özellikle:

```ini
[kutuphaneler]
json = bblanchon/ArduinoJson@^7.4.2
dht =
    adafruit/DHT sensor library@^1.4.6
    adafruit/Adafruit Unified Sensor@^1.1.14
lcd = marcoschwartz/LiquidCrystal_I2C@^1.1.4
servo = arduino-libraries/Servo@^1.2.2
rfid = miguelbalboa/MFRC522@^1.4.11

[env:uno]
extends = uno_ortak
build_src_filter = +<*> -<testler/>
lib_deps =
    ${kutuphaneler.json}
    ${kutuphaneler.dht}
    ...
build_flags =
    -D SERIAL_RX_BUFFER_SIZE=256

[env:uno_wokwi]
extends = env:uno
build_flags =
    ${env:uno.build_flags}
    -D DHT_TIP=DHT22
    -D OZELLIK_RFID=0
    -D LDR_TERS=1

[env:test_dht]
extends = uno_ortak
build_src_filter = -<*> +<testler/test_dht.cpp>
lib_deps = ${kutuphaneler.dht}
```

- `[kutuphaneler]` bir not defteridir; `${kutuphaneler.dht}` yazımı "oradaki `dht` değerini
  buraya kopyala" demektir. Böylece kütüphane sürümleri tek yerde durur ve her env yalnızca
  ihtiyaç duyduğunu alır (`test_dht` yalnızca DHT kütüphanesini indirir).
- UNO'da **alım** tamponu (`SERIAL_RX_BUFFER_SIZE`) büyütüldü: UNO bazen ~25 ms başka işle
  meşgul olur (DHT okuma, mesafe ölçme, RFID yoklama); bu sırada laptoptan gelen en uzun
  komut (160 bayt) tamponda beklesin, kaybolmasın diye.
- `uno_wokwi`, `env:uno`'dan türer ve simülatör için üç ayar ekler: Wokwi'de DHT11 olmadığı
  için DHT22, RFID kapalı, ışık sensörü ters (WOKWI.md, bölüm 9).

### 3.4 env (ortam) kavramı: neden her test için ayrı env?

Bir **env**, `platformio.ini`'deki `[env:ad]` bölümüdür: "bu dosyalarla, bu kütüphanelerle,
bu ayarlarla bir program üret" diyen bir **derleme tarifi**. Aynı klasörden birden çok
farklı program üretebilmemizi sağlar.

| Proje | Env'ler |
|---|---|
| `nano-dugum-b` (8 env) | `nano` (ana program), `test_blink`, `test_led`, `test_rgb`, `test_fan`, `test_perde`, `test_role`, `test_girisler` |
| `uno-dugum-a` (16 env) | `uno` (ana program), `uno_wokwi` (simülatör için ana program), `test_blink`, `test_dht`, `test_pir`, `test_mesafe`, `test_buzzer`, `test_kapi`, `test_mq2`, `test_su`, `test_ldr`, `test_ses`, `test_i2c_tarayici`, `test_lcd`, `test_servo`, `test_rfid` |

Neden her parça için ayrı bir test programı ve ayrı bir env?

1. **Hata ayıklamayı bölmek.** Ana program çalışmadığında "kod mu hatalı, kablo mu, sensör mü
   bozuk?" sorusunu cevaplamak zordur. Tek parçalık bir test bu soruyu saniyeler içinde
   cevaplar: `test_led` çalışıyorsa LED ve kablosu sağlamdır.
2. **Her programda tam olarak bir `setup()` ve bir `loop()` olabilir.** Her test kendi
   `setup()`/`loop()`'una sahip olduğu için birlikte derlenemezler; her biri ayrı bir env olmalı.
3. **Sade ve küçük.** `test_dht` yalnızca DHT kütüphanesini kullanır; ana programın JSON,
   alarm, LCD karmaşası yoktur. Okuması da kolaydır.
4. **Pinler ortak.** Testler de pinleri `include/config.h`'den okur; kabloyu bir kez takarsın,
   hem test hem ana program aynı pini kullanır.

### 3.5 `build_src_filter`: hangi dosyalar derlenecek?

PlatformIO normalde `src/` altındaki **bütün** `.cpp` dosyalarını derler. Bizde `src/main.cpp`
ve `src/testler/test_led.cpp` gibi dosyaların her birinde `setup()` var; hepsi birlikte
derlenirse "multiple definition of `setup`" (setup iki kez tanımlandı) hatası çıkar.
`build_src_filter` bunu çözer:

| Filtre | Anlamı | Kim kullanıyor |
|---|---|---|
| `+<*> -<testler/>` | src altındaki her şeyi ekle, `testler/` klasörünü çıkar | `nano`, `uno`, `uno_wokwi` |
| `-<*> +<testler/test_led.cpp>` | önce her şeyi çıkar, yalnızca bu dosyayı ekle | her test env'i |

### 3.6 `lib_deps`: kütüphaneler nereden geliyor?

`lib_deps = bblanchon/ArduinoJson@^7.4.3` satırı şunu der: "PlatformIO kayıt defterindeki
`bblanchon` adlı yazarın `ArduinoJson` kütüphanesini indir." `@^7.4.3` sürüm kuralıdır:
"7.4.3 ya da daha yeni bir **7.x** sürümü; **8.x olmasın**." Büyük sürüm değişince
kütüphanenin kullanımı değişebilir; `^` işareti kodun bozulmasını önler. Kütüphaneler ilk
derlemede internetten indirilir ve `.pio/libdeps/<env>/` klasörüne konur. Bu klasöre elle
dokunmazsın; silersen bir sonraki derlemede yeniden indirilir.

### 3.7 Python tarafı: Python, venv, pip, pytest

**Python** köprünün dilidir. Bu bilgisayarda Python 3.13 kurulu (`python --version`).

**Sanal ortam (venv)**, bir projeye özel kütüphane klasörüdür. `kopru\.venv\` içindeki
kütüphaneler yalnızca bu projeyi etkiler; bilgisayardaki başka Python projeleri bozulmaz.
Bir kez kurulur:

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru
python -m venv .venv                                            # .venv klasörünü oluşturur
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt  # pyserial + pytest kurar
```

İnternetteki rehberler ortamı `.venv\Scripts\Activate.ps1` ile "etkinleştirmeyi" söyler;
PowerShell bunu güvenlik ayarı yüzünden engelleyebilir. **Buna gerek yok:** her komutta
doğrudan `.venv\Scripts\python.exe` yazarsan her zaman doğru Python ve doğru kütüphaneler
kullanılır. Bu rehber hep böyle yazar.

**pip**, Python kütüphanelerini kurar. `-r requirements-dev.txt` "bu dosyadaki listeyi kur"
demektir:

| Dosya | İçinde | Ne için |
|---|---|---|
| `requirements.txt` | `pyserial>=3.5` | Köprünün **çalışması** için (seri port). Kodda `import serial` diye kullanılır. |
| `requirements-dev.txt` | `-r requirements.txt` ve `pytest>=8` | **Geliştirme** için: önce çalışma kütüphaneleri, sonra pytest. |

**pytest**, `tests\` klasöründeki `test_` ile başlayan dosyalarda `test_` ile başlayan
fonksiyonları bulup çalıştırır. Fonksiyonun içinde `assert koşul` yazılır; koşul yanlışsa
test başarısız olur.

```powershell
.venv\Scripts\python.exe -m pytest -q                          # hepsi: "287 passed"
.venv\Scripts\python.exe -m pytest -q tests\test_simulator.py  # tek dosya
.venv\Scripts\python.exe -m pytest -q -k pot                   # adında "pot" geçen testler
.venv\Scripts\python.exe -m pytest -v                          # her testin adını göster
```

`pytest.ini` dosyası iki ayar içerir: `testpaths = tests` (testleri yalnızca orada ara) ve
`pythonpath = .` (testler `import akilli_ev` diyebilsin diye `kopru\` klasörünü Python'un
arama yoluna ekle). `tests\conftest.py` içindeki **fixture**'lar ortak hazırlıklardır:
bir test fonksiyonunun parametresine `ev` yazarsan pytest ona simülatörlü hazır bir `Ev`
verir.

---

## 4. Proje iskeletini adım adım kurmak

> **Önemli:** Bu adımlar bu bilgisayarda zaten yapıldı. Buradaki amaç **nasıl ve neden**
> yapıldığını anlamak. Kendin denemek istersen komutları **gerçek projede değil, boş bir
> deneme klasöründe** çalıştır. Gerçek proje klasöründe `pio project init` çalıştırırsan
> PlatformIO var olan projeyi "günceller": `platformio.ini`'ye fazladan bir env bölümü
> ekleyebilir ve kullanmadığımız `lib/`, `test/` klasörlerini oluşturur. Proje bozulmaz
> ama karışır.

**Deneme klasörünü bir değişkene koy.** Yeni bir PowerShell penceresi aç ve önce şu iki
satırı yaz. Bu bölümdeki bütün komutlar bu iki değişkeni kullanır; böylece kopyalayıp
yapıştırdığın hiçbir komut gerçek projeye (`C:\Users\reybe\Desktop\akilli-ev-iot`)
dokunmaz:

```powershell
# PowerShell'de $ ile başlayan adlar DEĞİŞKENDİR: bir değeri bir ada bağlarsın, sonra
# o adı yazınca değer kullanılır. Pencere kapanınca silinirler; yeni pencerede tekrar yaz.
$pio    = "C:\Users\reybe\.platformio\penv\Scripts\pio.exe"   # PlatformIO programının tam yolu
$deneme = "C:\Users\reybe\Documents\deneme"                    # deneme yapacağın BOŞ klasör
```

Gerçek projede `$deneme` yerine `C:\Users\reybe\Desktop\akilli-ev-iot` vardı; aşağıda
"gerçek projede" diye geçen yerler hep onu kasteder. İşin bitince deneme klasörünü Dosya
Gezgini'nden silebilirsin; gerçek proje bundan etkilenmez.

### 4.0 Önce plan: hangi sırayla?

Proje şu sırayla kuruldu; sen de sıfırdan yapsan bu sırayı izlerdin:

1. **Sözleşme:** `PROTOKOL.md` (kod yazmadan önce mesajlar konuşulup yazıya döküldü).
2. **NANO ve UNO projeleri:** PlatformIO iskeleti, `config.h`, her parça için bir test
   programı, sonra ana program modülleri.
3. **Köprü:** Python paketi, simülatör, testler.
4. **Wokwi dosyaları** ve belgeler.

Neden önce PROTOKOL.md? Çünkü üç ayrı program (NANO firmware'i, UNO firmware'i, Python
köprüsü) birbirleriyle konuşacak. Önce "nasıl konuşacağız" yazılmazsa her biri farklı bir
dil uydurur.

### 4.1 Ana klasör ve PROTOKOL.md

```powershell
New-Item -ItemType Directory -Path $deneme     # deneme klasörünü oluştur
cd $deneme                                     # içine gir (cd = "change directory", klasör değiştir)
New-Item -ItemType File -Path PROTOKOL.md      # boş bir PROTOKOL.md dosyası oluştur
```

(`mkdir klasor` yazmak da PowerShell'de aynı işi yapar.) Gerçek projede ilk iki satır
`C:\Users\reybe\Desktop\akilli-ev-iot` klasörünü oluşturmuştu.

Gerçek projedeki (dolu olan) PROTOKOL.md'nin bölümleri: genel kurallar (baud, satır sonu, ASCII, 160 bayt), komut biçimi,
kartın gönderdiği mesajlar (`hello`, `ack`, `state`, `event`), hata kodları, her kartın
komutları ve olayları, UNO'nun yerel alarm kuralları. Bu dosyayı şimdi açıp göz gezdir.

### 4.2 NANO projesi (PlatformIO ile)

**Komut satırıyla:**

```powershell
cd $deneme                                     # her ihtimale karşı: deneme klasöründen başla
New-Item -ItemType Directory nano-dugum-b      # NANO projesinin klasörü
cd nano-dugum-b                                # artık $deneme\nano-dugum-b içindesin
& $pio project init --board nanoatmega328new   # & = "bu değişkendeki programı çalıştır"
```

`pio project init` şunları oluşturur:

```
nano-dugum-b/
├── platformio.ini    içinde [env:nanoatmega328new] bölümü (platform, board, framework)
├── include/          (içinde açıklama amaçlı bir README dosyası)
├── lib/              (README)
├── src/
├── test/             (README)
└── .gitignore
```

`--board` verildiği için PlatformIO gerekirse AVR araçlarını da internetten indirir.

**VS Code ile (aynı sonuç):** PlatformIO simgesi -> **PIO Home** -> **+ New Project** ->
Name: `nano-dugum-b`, Board: **Arduino Nano ATmega328 (New Bootloader)**, Framework:
**Arduino**. "Use default location" işaretini kaldırıp konum olarak deneme klasörünü
(`C:\Users\reybe\Documents\deneme`; gerçek projede `akilli-ev-iot` seçilmişti) seç -> **Finish**. (Menü adları PlatformIO sürümüne göre biraz değişebilir.)

Sonra elle yapılanlar:

1. `platformio.ini`'deki `[env:nanoatmega328new]` bölümü ikiye ayrıldı: ortak ayarlar
   `[nano_ortak]` bölümüne taşındı, ana program `[env:nano]` adını aldı (Bölüm 3.3).
   Neden ad değişti? `nano` kısa ve anlamlı; Wokwi'nin `wokwi.toml` dosyası da derlenmiş
   programı `.pio/build/nano/` klasöründe arıyor.
2. `lib/` ve `test/` klasörleri kullanılmadığı için projede yok (aşağıda neden).
3. Ana program ve test dosyaları oluşturuldu (bu komutlar hâlâ `$deneme\nano-dugum-b`
   içindeyken çalışır; yollar o klasöre göredir):

```powershell
New-Item -ItemType Directory src\testler
New-Item -ItemType File -Path include\config.h, src\main.cpp
New-Item -ItemType File -Path src\aktuatorler.h, src\aktuatorler.cpp
# ... perde, girisler, mesajlar, seri_protokol için de .h ve .cpp
New-Item -ItemType File -Path src\testler\test_blink.cpp
```

### 4.3 `include/`, `src/`, `src/testler/` neden böyle?

| Klasör | İçinde | Neden |
|---|---|---|
| `include/` | yalnızca `config.h` | PlatformIO bu klasörü **her** dosyanın arama yoluna ekler. `config.h` hem ana programa hem bütün testlere lazım; ortak dosyanın yeri burası. |
| `src/` | ana programın `.cpp` dosyaları ve modüllerin kendi `.h` dosyaları | Her modülün `.h` (menü) ve `.cpp` (mutfak) dosyası yan yana dursun, birlikte bulunsun diye. `#include "perde.h"` gibi tırnaklı include önce aynı klasöre bakar. |
| `src/testler/` | `test_*.cpp` dosyaları | Her biri tek başına bir program. `build_src_filter` ile ana programdan ayrılır. |
| `lib/` (yok) | | Projeye özel kütüphaneler içindir. Kütüphanelerimizi `lib_deps` ile sabit sürümlü indirdiğimiz için gerekmedi. |
| `test/` (yok) | | PlatformIO'nun **otomatik** birim testleri (`pio test`) içindir. Bizim testlerimiz otomatik değil: gerçek donanım ister ve sonucu sen gözünle/kulağınla kontrol edersin ("LED yavaşça parlamalı"). Ayrıca bu bilgisayarda kodu laptopta çalıştıracak bir C++ derleyicisi yok. Bu yüzden testler `src/testler/` altında ayrı programlar. |

### 4.4 `config.h` neden ayrı ve neden `#ifndef`?

`config.h` projenin **ayar panelidir**. Hangi parça hangi pine bağlı, fan en az hangi güçte
döner, gaz eşiği kaç... hepsi burada. Kodun geri kalanı bu sayıları asla kendisi yazmaz;
buradaki adları kullanır. Faydası:

- Bir pini değiştirmek için **tek bir dosyaya** dokunursun; ana program da testler de yeni
  pini kullanır.
- Sayıların anlamı yanlarındaki yorumla birlikte tek yerde durur.

İki projede iki farklı yazım göreceksin; ikisi de bilinçli:

```cpp
// nano-dugum-b/include/config.h — pinler de #define + #ifndef ile:
#ifndef PIN_FAN
#define PIN_FAN 10
#endif
```

```cpp
// uno-dugum-a/include/config.h — pinler const, ayarlar #define + #ifndef ile:
const uint8_t PIN_DHT       = 2;   // DHT11 sıcaklık-nem sensörünün DATA ucu
...
#ifndef GAZ_ESIK
#define GAZ_ESIK 400
#endif
```

- `#define AD DEGER`: derlemeden **önce** çalışan bir "bul-değiştir"dir; RAM harcamaz.
- `#ifndef AD ... #endif`: "AD daha önce tanımlanMAMIŞSA aşağıdakini yap". Böylece bir değer
  `config.h`'yi açmadan `platformio.ini`'den ezilebilir: `build_flags = -D GAZ_ESIK=350`.
- `const uint8_t`: "değiştirilemez, 0-255 arası bir sayı". Türü belli olduğu için derleyici
  yanlış kullanımı yakalar. UNO'da pinler böyle yazıldı, çünkü UNO'da hiç boş pin yok ve pin
  planı değişmeyecek. **Sonuç:** NANO'nun pinlerini `-D PIN_FAN=9` ile değiştirebilirsin,
  UNO'nunkileri yalnızca `config.h`'den.

### 4.5 Programı modüllere bölmek: Başlat + Güncelle kalıbı

Bütün kodu `main.cpp`'ye yazmak mümkündü ama 1000 satırlık tek dosyayı kimse okuyamaz.
Bunun yerine her konu bir `.h` + `.cpp` çiftine ayrıldı. **Bütün projeyi okumanın anahtarı şu
kalıptır:** her modülün bir `...Baslat()` fonksiyonu vardır (`setup()` içinde bir kez
çağrılır) ve bir `...Guncelle()` fonksiyonu vardır (`loop()` içinde her turda çağrılır ve
hiç beklemez).

`nano-dugum-b/src/main.cpp` (yorumlar kısaltıldı):

```cpp
void setup() {
  Serial.begin(SERI_HIZ);   // laptopla konuşma hattını aç (115200 baud)
  aktuatorlerBaslat();      // ışık, RGB, fan kapalı; röle bırakılmış
  perdeBaslat();            // motor pinleri; konum 0 kabul edilir
  girislerBaslat();         // butonlar, dokunmatik, pot
  mesajHello();             // {"type":"hello","node":"B","fw":"1.0.0","proto":1}
}

void loop() {
  seriProtokolGuncelle();   // laptoptan satır geldiyse komutu işle
  aktuatorlerGuncelle();    // fanın kick-start süresi dolduysa hıza in
  perdeGuncelle();          // sırası geldiyse motoru bir adım ilerlet
  girislerGuncelle();       // buton/dokunmatik/pot değiştiyse olay gönder
}
```

UNO'da aynı kalıp: `alarmBaslat()` / `alarmGuncelle()`, `sensorleriBaslat()` /
`sensorleriGuncelle()`, `ekranBaslat()` / `ekranGuncelle()`, `kilitRfidBaslat()` /
`kilitRfidGuncelle()`, ayrıca `komutlariOku()` ve `periyodikDurumGonder()`.

`.h` ve `.cpp` farkı: `.h` (başlık) dosyası bir restoran menüsüdür: "hangi fonksiyonlar var,
ne alırlar, ne döndürürler". `.cpp` mutfaktır: gerçek kod. Başka bir dosya bir modülü
kullanmak isterse yalnızca onun `.h` dosyasını `#include` eder. Modülün iç değişkenleri
`static` yazılır; böylece yalnızca o dosyadan görülür ve başka bir dosya onları yanlışlıkla
değiştiremez (UNO'da `sensor` ve `esik` değişkenleri bilerek `extern` ile paylaşıldı;
nedeni `sensorler.h`'de yazıyor).

### 4.6 Test env'lerini eklemek

Her parça için `src/testler/` altına küçük bir program yazıldı. En basiti
`nano-dugum-b/src/testler/test_blink.cpp`:

```cpp
#include <Arduino.h>
#include "config.h"   // SERI_HIZ için

const int DAHILI_LED = LED_BUILTIN;

void setup() {
  pinMode(DAHILI_LED, OUTPUT);
  Serial.begin(SERI_HIZ);
  Serial.println(F("=== test_blink: NANO hazir! ==="));
  ...
}

void loop() {
  digitalWrite(DAHILI_LED, HIGH);
  Serial.println(F("LED yandi"));
  delay(500);
  digitalWrite(DAHILI_LED, LOW);
  Serial.println(F("LED sondu"));
  delay(500);
}
```

Sonra `platformio.ini`'ye bir env eklendi:

```ini
[env:test_blink]
extends = nano_ortak
build_src_filter = -<*> +<testler/test_blink.cpp>
```

Test programları Serial Monitor'a **ne görmen gerektiğini** yazar ("Simdi KIRMIZI yanmali"
gibi). Bu metinler bilerek Türkçe karakter içermez (yalnızca ASCII), çünkü Serial Monitor ve
LCD Türkçe harfleri bozuk gösterebilir.

### 4.7 UNO projesi

Aynı adımlar, kart adı farklı:

```powershell
cd $deneme                                     # NANO klasöründen çıkıp deneme klasörüne dön
New-Item -ItemType Directory uno-dugum-a
cd uno-dugum-a
& $pio project init --board uno
```

Bu sefer env'in adı zaten `[env:uno]` olur. Ek olarak `[kutuphaneler]` ve `[uno_ortak]`
bölümleri, 14 test env'i ve Wokwi için `uno_wokwi` eklendi. Modüller: `json_yazici`,
`seri_protokol`, `sensorler`, `alarm`, `ekran`, `kilit_rfid`.

### 4.8 Python köprüsü (paket yapısı)

```powershell
cd $deneme                                     # yine deneme klasörüne dön
New-Item -ItemType Directory kopru, kopru\akilli_ev, kopru\tests
cd kopru
python -m venv .venv                           # bu klasöre özel sanal ortam (Bölüm 3.7)
New-Item -ItemType File -Path requirements.txt, requirements-dev.txt, pytest.ini, .gitignore
New-Item -ItemType File -Path akilli_ev\__init__.py, akilli_ev\__main__.py
New-Item -ItemType File -Path tests\conftest.py
```

Ortaya çıkan yapı ve her parçanın nedeni:

```
kopru/
├── .venv/                 sanal ortam (python -m venv .venv)
├── requirements.txt       pyserial
├── requirements-dev.txt   + pytest
├── pytest.ini             testler nerede, paket nerede
├── .gitignore             git kullanılırsa .venv ve __pycache__ depoya girmesin
├── ornek_kullanim.py      diğer modüller için örnek
├── akilli_ev/             PAKET
│   ├── __init__.py
│   ├── __main__.py
│   └── hatalar.py, protokol.py, simulator.py, tasima.py, dugum.py, ev.py, komutlar.py
└── tests/
    ├── conftest.py
    ├── yardimcilar.py
    └── test_*.py
```

- **Modül ve paket:** Her `.py` dosyası bir **modül**dür. İçinde `__init__.py` bulunan klasör
  bir **paket**tir. `__init__.py` "import akilli_ev" denince ilk çalışan dosyadır; bizimki en
  çok kullanılan parçaları öne çıkarır ki diğer modüller kısaca
  `from akilli_ev import Ev, komutlar` yazabilsin.
- **`__main__.py`:** Bu özel ad sayesinde `python -m akilli_ev` komutu çalışır (Türkçe komut
  satırı).
- **Katmanlar:** Dosyalar alttan üste şu sırayla yazıldı ve her biri yalnızca altındakini
  kullanır: `hatalar` -> `protokol` (kurallar) -> `simulator` (sahte kartlar) -> `tasima`
  (bayt taşıma) -> `dugum` (tek kartla konuşma) -> `ev` (iki kart + akıllı işler) ->
  `komutlar` (yapay zekâ için güvenlik kapısı) -> `__main__` (komut satırı).
- **Neden simülatör?** Donanım yokken köprüyü, yapay zekâyı ve mobil uygulamayı şimdiden
  deneyebilmek için. Köprü, karşısında gerçek kart mı simülatör mü olduğunu bilmez; farkı
  `tasima.py` içindeki `SeriTasima` ve `SimTasima` sınıfları gizler. Donanım gelince tek
  değişen şey `Ev.simulator_ile()` yerine `Ev.seri_porttan()` demek olur.
- **`tests/`:** 287 otomatik test. Testler **sahte saat** kullanır; "60 sn ısınma" gerçekten
  beklenmez, saat ileri sarılır. Bu yüzden hepsi ~12 saniyede biter.

### 4.9 Wokwi dosyaları ve kök belgeler

Her kart klasörüne, `platformio.ini`'nin yanına iki dosya eklendi:

- `wokwi.toml`: Wokwi'ye hangi derlenmiş programı çalıştıracağını söyler
  (`.pio/build/nano/firmware.hex` ya da `.pio/build/uno_wokwi/firmware.hex`).
- `diagram.json`: sanal devre (parçalar ve kablolar). JSON yorum kabul etmediği için
  açıklaması WOKWI.md'de.

Kökte: `README.md` (giriş kapısı), `REHBER.md` (bu dosya), `PROTOKOL.md`, `WOKWI.md`,
`DONANIM.md`.

### 4.10 Kontrol listesi: iskelet tamam mı?

Bu liste **gerçek proje** içindir. Deneme klasöründeki dosyalar boş olduğu için orada derleme
başarılı olmaz (boş `main.cpp`'de `setup()` ve `loop()` yok). Aşağıdaki komutlar dosyaları
değiştirmez, yalnızca derler ve test eder; önce gerçek projeye geç:
`cd C:\Users\reybe\Desktop\akilli-ev-iot`.

- [ ] `nano-dugum-b` ve `uno-dugum-a` klasörlerinin her birinde `platformio.ini`, `include/config.h`, `src/main.cpp`, `src/testler/` var.
- [ ] `& $pio run -d nano-dugum-b -e nano` ve `& $pio run -d uno-dugum-a -e uno` `SUCCESS` diyor.
- [ ] `kopru\.venv\Scripts\python.exe -m pytest -q` `287 passed` diyor.
- [ ] `kopru\.venv\Scripts\python.exe -m akilli_ev --sim` açılıyor ve `durum` iki kartı "bağlı" gösteriyor.

---

## 5. Kodları okuma sırası

### 5.1 Yol haritası

1. **PROTOKOL.md** (15 dk): mesajların biçimini bilmeden kodu anlamak zordur.
2. **NANO** (önce bu, çünkü daha küçük ve sade): `include/config.h` -> `src/main.cpp` ->
   `src/testler/test_blink.cpp` ve `test_led.cpp` (en kısa programlar) ->
   `aktuatorler.h/.cpp` -> `perde.h/.cpp` -> `girisler.h/.cpp` -> `mesajlar.h/.cpp` ->
   `seri_protokol.h/.cpp`.
3. **UNO:** `include/config.h` -> `src/main.cpp` -> `json_yazici` -> `seri_protokol` ->
   `sensorler` -> `alarm` -> `ekran` -> `kilit_rfid` -> `src/testler/`.
4. **Köprü:** `hatalar.py` -> `protokol.py` -> `simulator.py` -> `tasima.py` -> `dugum.py` ->
   `ev.py` -> `komutlar.py` -> `__main__.py` -> `ornek_kullanim.py` -> `tests/`.

Her `.h` dosyasını `.cpp`'sinden **önce** oku: önce menü, sonra mutfak.

### 5.2 NANO dosyaları (Düğüm B)

| Dosya | Özet |
|---|---|
| `include/config.h` | Bütün pinler ve ayarlar (`FAN_MIN_PWM`, `PERDE_TAM_ADIM`, `RGB_ORTAK_ANOT`, `DEBOUNCE_MS`...). `#include`, `#define`, `#ifndef` ve PWM burada anlatılıyor. |
| `src/main.cpp` | `setup()` ve `loop()`. Kendisi iş yapmaz; işleri modüllere dağıtan bir orkestra şefidir. Neden `delay()` kullanılmadığını anlatır. |
| `src/aktuatorler.h/.cpp` | Beyaz LED (`isikAyarla`, son parlaklığı hatırlayan `isikAc`), RGB (`rgbAyarla`, ortak anot desteği), fan (`fanAyarla`; duran fanı 150 ms tam güçle "kick-start" eder, bunu `millis()` ile beklemeden yapar), röle (`roleAyarla`; açılışta tık sesi olmadan başlatma püf noktası). |
| `src/perde.h/.cpp` | 28BYJ-48 step motoru. Komut gelince yalnızca hedef ayarlanır (`perdeHedefAyarla`), motor `perdeGuncelle()` her çağrıldığında `micros()` ile zamanı gelmişse **bir** yarım adım atar. Hedefe varınca bobinleri kapatır ve `curtain_done` gönderir. |
| `src/girisler.h/.cpp` | İki buton, TTP223 dokunmatik ve potansiyometre. `struct DijitalGiris` ile her giriş için debounce; pot için "en az 3 değişim ve en az 150 ms ara" kuralı. `INPUT_PULLUP` ve `&` (referans) burada anlatılıyor. |
| `src/mesajlar.h/.cpp` | Laptopa giden bütün mesajlar: `mesajHello`, `mesajAckBasarili`, `mesajAckHata`, `mesajDurum`, `mesajOlay...`. JSON'u `F("...")` parçalarıyla elle yazar; her satırı yalnızca `\n` ile bitirir. |
| `src/seri_protokol.h/.cpp` | Laptoptan gelen karakterleri toplar (160 bayt sınırı), satırı ArduinoJson ile çözer, `id` ve `cmd`'yi okur, ilgili modülü çağırır, her komuta tek `ack` ve gerekirse `state` gönderir. |
| `src/testler/*.cpp` | Her biri tek parçayı dener; bağlantı şeması ve "ne görmelisin" dosyanın başında. |

### 5.3 UNO dosyaları (Düğüm A)

| Dosya | Özet |
|---|---|
| `include/config.h` | Pin planı (`const uint8_t`), özellik bayrakları (`OZELLIK_LCD`, `OZELLIK_MQ2`... takılı olmayan parçayı 0 yap), eşikler (`GAZ_ESIK`, `SU_ESIK`...), süreler (`ISINMA_MS`, `SUSTURMA_MS`...). Veri tipleri (`uint8_t`, `int`, `long`, `unsigned long`, `bool`, `float`) burada anlatılıyor. |
| `src/main.cpp` | `setup()` ve `loop()`. `hello`'nun neden yavaş LCD başlatmasından **önce** gönderildiğini anlatır (2 saniye kuralı). |
| `src/json_yazici.h/.cpp` | `jsonBasla`, `olayBasla`, `jsonSayi`, `jsonMantik`, `jsonBos`, `jsonBitir` gibi küçük fonksiyonlar. Mesajı RAM'de kurmadan parça parça yazar. `F()` ve `typedef FlashMetin` burada. |
| `src/seri_protokol.h/.cpp` | `komutlariOku()` satırı toplar, `komutuIsle()` çözer ve çalıştırır (`ping, status, arm, siren, silence, lock, lcd, config`). Her komut yalnızca bir hata değişkeni doldurur; ack fonksiyonun sonunda **tek** yerden gider. `durumGonder()` 2 saniyede bir `state` yazar. |
| `src/sensorler.h/.cpp` | Bütün sensörler, her biri kendi zamanında (DHT 2 sn, mesafe 150 ms, analog 100 ms, ses her turda). `motion`, `door`, `approach`, `clap`, `intrusion` olaylarını üretir. `millis()` ile engellemeyen kodun en ayrıntılı açıklaması bu dosyanın başında. |
| `src/alarm.h/.cpp` | Yangın/gaz/su kuralları (histerezis, 5 sn bitiş, ısınma), buzzer ritimleri (200/200, 600/600, sürekli siren), susturma. Üç alarm için tek ortak fonksiyon: `acilDurumuGuncelle()`. |
| `src/ekran.h/.cpp` | 16x2 LCD. Öncelik: alarm ekranı > geçici `lcd` mesajı > durum ekranı. Yalnızca değişen satırı yazar. |
| `src/kilit_rfid.h/.cpp` | Servo kilit göstergesi (açıyı yazar, 700 ms sonra bırakır) ve RC522 RFID (150 ms'de bir yoklar, UID'yi büyük harf hex gönderir, aynı kartı 2 sn içinde tekrar göndermez). |
| `src/testler/*.cpp` | 14 parça testi; kalibrasyon testleri (`test_mq2`, `test_su`, `test_ldr`, `test_ses`) ham değerleri gösterir. |

### 5.4 Köprü dosyaları (`kopru/akilli_ev/`)

| Dosya | Özet |
|---|---|
| `hatalar.py` | Bütün hata türleri tek yerde; hepsinin atası `AkilliEvHatasi`. İstisna (exception), sınıf ve kalıtım burada anlatılıyor. En kısa dosya, okumaya buradan başla. |
| `protokol.py` | PROTOKOL.md'nin Python hâli. `KOMUTLAR` tablosu her komutun hangi kartta olduğunu ve alanlarının kurallarını tutar; `komut_kodla()` komutu baytlara çevirir, `satir_coz()` karttan gelen satırı sözlüğe çevirir (bozuksa `None`). `dataclass` burada anlatılıyor. |
| `simulator.py` | `Saat` (gerçek ya da sahte zaman), `SimKart` (iki kartın ortak işleri: satır okuma, ack, hata kodları), `SimNano`, `SimUno`. Gerçek firmware'in yapacağı her şeyi bellekte yapar. Thread ve Lock burada anlatılıyor. |
| `tasima.py` | `Tasima` arayüzü (`ac`, `kapat`, `yaz`, `satir_oku`) ve iki uygulaması: `SeriTasima` (pyserial ile gerçek COM portu), `SimTasima` (simülatör). `kartlari_bul()` portları tek tek açıp `hello`'ya bakarak hangisinin UNO, hangisinin NANO olduğunu bulur. |
| `dugum.py` | `Dugum` sınıfı: tek bir kartla konuşur. Arka planda bir okuma thread'i çalıştırır, her komuta id verir, ack'i bekler (`threading.Event`), gelmezse aynı id ile tekrar gönderir, son `state`'i saklar, kopan bağlantıyı 2 sn'de bir yeniden dener. |
| `ev.py` | `Ev` sınıfı: dış dünyaya açılan kapı. Türkçe metotlar (`isik_ayarla`, `perde_ayarla`, `guvenlik_modu`, `lcd_yaz`, `esik_ayarla`, `durum`, `olay_dinle`...). Olayları ayrı bir thread ve `Queue` ile dağıtır; kart yeniden başlarsa ayarları geri yükler; NANO'nun sustur butonunu UNO'ya iletir. |
| `komutlar.py` | Yapay zekâ ve mobil için **izin listesi** (`IZINLI_KOMUTLAR`). `calistir()` komutu listede mi, argümanlar doğru mu, kritikse onay var mı diye bakar. `llm_arac_tanimlari()` listeyi dil modeline verilecek "araç tanımı" biçiminde verir. |
| `__main__.py` | `python -m akilli_ev` ile açılan Türkçe komut satırı. `ayristir()` yazdığın metni komuta çevirir; cihaz komutları da `komutlar.calistir()` üzerinden geçer. |

### 5.5 Birlikte izleyelim: bir satırın NANO'nun içindeki yolculuğu

Serial Monitor'a `{"cmd":"light","level":50}` yazıp Enter'a bastın. Kartın içinde ne oluyor?
`nano-dugum-b/src/seri_protokol.cpp` dosyasını aç ve **en alttan** başla.

**Adım 1: karakterleri toplamak.** `loop()` her turda `seriProtokolGuncelle()`'yi çağırır:

```cpp
void seriProtokolGuncelle() {
  while (Serial.available() > 0) {
    char karakter = (char)Serial.read();

    if (karakter == '\r') {
      continue;   // "continue" = döngünün bu turunu bitir, sıradaki karaktere geç
    }

    if (karakter == '\n') {
      satirBitti();
      return;
    }

    if (satirTasti) {
      continue;
    }

    if (satirUzunlugu < SATIR_MAKS_UZUNLUK) {
      satirTamponu[satirUzunlugu] = karakter;
      satirUzunlugu = satirUzunlugu + 1;
    } else {
      satirTasti = true;
    }
  }
}
```

- `Serial.available()` "okunmayı bekleyen kaç karakter var?" sorusudur. Hiç yoksa `while`
  döngüsüne girilmez, fonksiyon **hemen** biter. İşte engellemeyen kod: satırın tamamı
  gelene kadar beklemiyoruz; ne geldiyse alıp çıkıyoruz, kalanı bir sonraki turda.
- `\r` yok sayılır, çünkü Windows bazen satır sonunu `\r\n` gönderir.
- Karakterler `satirTamponu` dizisinde birikir. Dizi `SATIR_MAKS_UZUNLUK + 1` (161) baytlıktır:
  160 karakter + metnin sonunu gösteren görünmez `'\0'`.
- 160'ı aşan satırın fazlası atılır ve `satirTasti` işaretlenir; satır bitince `too_long`
  hatası gönderilir. Neden sınır? RAM 2 KB; sınırsız uzun bir satır belleği bitirirdi.
- `\n` gelince `satirBitti()` çağrılır ve fonksiyondan **çıkılır**: bir turda yalnızca bir
  satır işlenir ki perde motoru ve butonlar da sıra bulsun.

**Adım 2: satır bitti.**

```cpp
static void satirBitti() {
  if (satirTasti) {
    mesajAckHata(0, F("too_long"));
  } else if (satirUzunlugu > 0) {
    satirTamponu[satirUzunlugu] = '\0';
    satiriIsle(satirTamponu);
  }
  satirUzunlugu = 0;
  satirTasti = false;
}
```

Boş satır (Serial Monitor'da boşken Enter) hiçbir cevap almaz; komut değildir.

**Adım 3: satırı işlemek** (`satiriIsle`, kısaltıldı):

```cpp
static void satiriIsle(const char* satir) {
  JsonDocument belge;
  DeserializationError hata = deserializeJson(belge, satir);
  if (hata) {
    mesajAckHata(0, F("parse"));      // JSON değil; id okunamadı -> 0
    return;
  }
  ...
  JsonObject komut = belge.as<JsonObject>();

  uint16_t id = 0;
  long idDegeri;
  if (tamSayiAlaniOku(komut, "id", 1, 65535, idDegeri)) {
    id = (uint16_t)idDegeri;
  }

  if (!komut["cmd"].is<const char*>()) {
    mesajAckHata(id, F("no_cmd"));
    return;
  }
  const char* ad = komut["cmd"].as<const char*>();
  ...
  bool tanindi = true;
  bool basarili = false;

  if (strcmp(ad, "light") == 0) {
    basarili = komutIsik(komut);
  } else if (strcmp(ad, "rgb") == 0) {
    basarili = komutRgb(komut);
  ...
  } else {
    tanindi = false;
  }

  if (!tanindi) {
    mesajAckHata(id, F("unknown_cmd"));
    return;
  }
  if (!basarili) {
    mesajAckHata(id, F("bad_arg"));
    return;
  }
  mesajAckBasarili(id);
  mesajDurum();
}
```

- `JsonDocument belge;` fonksiyonun içinde tanımlandığı için fonksiyon bitince kendiliğinden
  silinir ve kullandığı RAM'i geri verir.
- `deserializeJson` metni çözer. Hata sırasına dikkat et: önce JSON mu (`parse`), sonra
  `cmd` var mı (`no_cmd`), sonra komut tanınıyor mu (`unknown_cmd`), sonra alanlar doğru mu
  (`bad_arg`). Her durumda **tam olarak bir** ack gider.
- `strcmp(a, b)` iki metin **aynıysa 0** döndürür (dikkat: 0 "aynı" demek).
- Bizim satırımızda `id` yok, bu yüzden cevaptaki `id` 0 olur.

**Adım 4: komutu uygulamak.** `komutIsik` PROTOKOL.md'deki kuralın birebir kodudur:

```cpp
static bool komutIsik(JsonObject komut) {
  // Kural 1: "level" varsa o kullanılır ("on" o zaman dikkate alınmaz).
  if (!komut["level"].isNull()) {
    long seviye;
    if (!tamSayiAlaniOku(komut, "level", 0, 100, seviye)) {
      return false;
    }
    isikAyarla((uint8_t)seviye);
    return true;
  }

  // Kural 2: "level" yoksa "on" bakılır.
  if (!komut["on"].isNull()) {
    if (!komut["on"].is<bool>()) {
      return false;               // "on" var ama true/false değil
    }
    if (komut["on"].as<bool>()) {
      isikAc();                   // son sıfır olmayan parlaklık (ilk açılışta 100)
    } else {
      isikAyarla(0);
    }
    return true;
  }

  // Kural 3: ikisi de yoksa hata.
  return false;
}
```

Alanı okuyan yardımcı, tür ve aralık kontrolünü tek yerde yapar:

```cpp
static bool tamSayiAlaniOku(JsonObject komut, const char* anahtar,
                            long enAz, long enCok, long& sonuc) {
  if (!komut[anahtar].is<long>()) {
    return false;
  }
  long deger = komut[anahtar].as<long>();
  if (deger < enAz || deger > enCok) {
    return false;
  }
  sonuc = deger;
  return true;
}
```

`long& sonuc` içindeki `&` "referans" demektir: fonksiyon kopyayı değil asıl değişkeni alır
ve okuduğu sayıyı oraya yazar. Böylece fonksiyon hem "başarılı mı" (`true/false`) hem de
"okunan sayı" bilgisini geri verebilir. `50.5` ya da `"50"` gelirse `is<long>()` yanlış
döner ve `bad_arg` gider.

**Adım 5: pine yazmak** (`aktuatorler.cpp`, kısaltıldı):

```cpp
void isikAyarla(uint8_t seviye) {
  if (seviye > 100) {
    seviye = 100;
  }
  isikSeviye = seviye;
  if (seviye > 0) {
    isikSonSifirOlmayan = seviye;
  }
  int pwm = seviye * 255 / 100;
  analogWrite(PIN_ISIK, pwm);
}
```

`50 * 255 / 100 = 127`: LED yarı parlak. Önce çarpıp sonra bölüyoruz; önce bölseydik
`50 / 100` tam sayı bölmesinde `0` olurdu.

**Adım 6: cevap vermek** (`mesajlar.cpp`):

```cpp
void mesajAckBasarili(uint16_t id) {
  // Çıktı: {"type":"ack","id":17,"ok":true}
  Serial.print(F("{\"type\":\"ack\",\"id\":"));
  Serial.print(id);
  Serial.print(F(",\"ok\":true}"));
  mesajiBitir();
}
```

`\"` metnin içine çift tırnak koymanın yoludur. `mesajiBitir()` yalnızca `'\n'` yazar
(`println` olsaydı `\r\n` yazardı). Hemen ardından `mesajDurum()` bütün durumu tek satırda
gönderir. Serial Monitor'da gördüğün:

```
{"type":"ack","id":0,"ok":true}
{"type":"state","node":"B","light":50,"rgb":[0,0,0],"fan":0,"curtain":0,"curtain_target":0,"relay":false,"touch":false,"pot":57}
```

**UNO'da farklı olan ne?** Yapı aynı (`komutlariOku()` -> `komutuIsle()`), iki fark var:
(1) Alan okuyucu üç sonuç döndürür: `ALAN_YOK`, `ALAN_GECERLI`, `ALAN_HATALI` (`enum
AlanSonucu`); (2) her komut yalnızca `sonuc` değişkenini doldurur ve ack fonksiyonun
sonunda tek yerden gider: `ackGonder(id, sonuc);`. İki dosyayı yan yana açıp karşılaştırmak
çok öğreticidir.

### 5.6 Aynı komut laptop tarafında

Köprüde `ev.isik_ayarla(seviye=50)` dediğinde `kopru/akilli_ev/dugum.py` içindeki
`komut_gonder()` çalışır (kısaltıldı):

```python
        sema = protokol.komut_dogrula(cmd, alanlar)
        ...
        with self._kilit:
            komut_id = self._yeni_id()
            bekleyen = _BekleyenKomut(komut_id, cmd)
            self._bekleyenler[komut_id] = bekleyen

        try:
            satir = protokol.komut_kodla(cmd, alanlar, komut_id)
            ack_geldi = False
            for deneme_no in range(1, deneme + 1):
                self._yaz(satir)
                if bekleyen.olay.wait(zaman_asimi):
                    ack_geldi = True
                    break
                ...
            if not ack_geldi:
                raise ZamanAsimi(...)
        finally:
            with self._kilit:
                self._bekleyenler.pop(komut_id, None)
```

- Önce doğrulama: hatalı komut karta hiç gitmez.
- **Kayıt göndermeden önce** açılır; kart çok hızlı cevap verirse ack kaybolmasın.
- `with self._kilit:` bir **Lock** (kilit) kullanır: aynı anda iki thread `_bekleyenler`
  sözlüğünü değiştirmesin.
- `bekleyen.olay.wait(0.3)` bir **Event** (haber bayrağı) bekler: ack gelirse `True`, 0,3 sn
  dolarsa `False`. Gelmezse aynı satır (aynı id ile) tekrar gönderilir.
- `try/finally`: ne olursa olsun (başarı, hata) kayıt silinir.

Ack'i ise arka plandaki **okuma thread'i** okur ve bekleyeni uyandırır:

```python
    def _ack_isle(self, mesaj: dict) -> None:
        komut_id = mesaj.get("id")
        with self._kilit:
            bekleyen = self._bekleyenler.get(komut_id)
        if bekleyen is None:
            ...
            return
        if not bekleyen.olay.is_set():
            bekleyen.ack = mesaj
            bekleyen.olay.set()     # komut_gonder()'de bekleyen thread'i uyandır
```

İki thread var: biri komutu gönderip bekliyor, öteki karttan gelen her satırı okuyor. Olaylar
ise üçüncü bir thread'de (dağıtıcı) işlenir; nedeni (kilitlenmeyi önlemek)
`kopru/README.md` bölüm 10'da ve `ev.py`'deki `_dugumden_haber` açıklamasında.

---

## 6. Bir şeyi değiştirmek

### 6.1 Altın kural: değişiklik zinciri

Bir özellik birden çok yerde yaşar. Bir şeyi değiştirdiğinde bu sırayı izle:

```
PROTOKOL.md  ->  firmware (config.h, .cpp)  ->  köprü (protokol.py, ev.py, komutlar.py)
             ->  simülatör (simulator.py)    ->  testler (tests/)  ->  belgeler (README, WOKWI.md)
```

Her değişiklikten sonra: firmware'i **derle** (`& $pio run -d ... -e ...`), köprü testlerini
**çalıştır** (`pytest -q`). PROTOKOL.md ve pin planı takımın ortak kararıdır; onları
değiştirmeden önce takımla konuş.

### 6.2 Pin değiştirme

**Örnek: NANO'da fanı D10'dan D9'a almak.** D9 NANO'da boş ve PWM verebilen bir pin.

Yol 1, `nano-dugum-b/include/config.h`:

```cpp
#ifndef PIN_FAN
#define PIN_FAN 9        // eskiden 10
#endif
```

Yol 2, `config.h`'ye hiç dokunmadan `nano-dugum-b/platformio.ini`'de `[env:nano]` bölümünün
**mevcut** `build_flags` listesine bir satır eklemek (ikinci bir `build_flags =` satırı açma):

```ini
build_flags =
    -D SERIAL_TX_BUFFER_SIZE=256
    -D PIN_FAN=9
```

Yol 2 yalnızca o env'i etkiler; `test_fan` da yeni pini kullansın istiyorsan `[env:test_fan]`
bölümüne de eklemen gerekir. Bu yüzden kalıcı değişiklik için Yol 1 daha güvenlidir.

Sonra: kabloyu D9'a tak, `test_fan` ile dene, `nano`'yu yükle. Wokwi kullanıyorsan
`nano-dugum-b/diagram.json`'da `[ "nano:10", "r_fan:1", "purple", [] ]` satırındaki
`"nano:10"`'u `"nano:9"` yap. Takıma ve DONANIM.md'ye haber ver.

**UNO'da** pinler `const uint8_t` olduğu için yalnızca `uno-dugum-a/include/config.h`'den
değiştirilir (`-D` ile değil). Ama UNO'da boş pin yok ve D9/D10, Servo kütüphanesi yüzünden
PWM veremez; değiştirmeden önce dikkatli düşün.

### 6.3 Eşik değiştirme

**Örnek: gaz eşiğini 400'den 350'ye indirmek.** Üç yol var:

| Yol | Nasıl | Kalıcı mı? |
|---|---|---|
| Kodda | `uno-dugum-a/include/config.h`: `#define GAZ_ESIK 350`, sonra yeniden yükle | Evet |
| Derleme bayrağıyla | `uno-dugum-a/platformio.ini`, `[env:uno]` -> `build_flags` altına `-D GAZ_ESIK=350` | Evet |
| Çalışırken | Serial Monitor'dan `{"cmd":"config","gas":350}`, köprü komut satırından `esik gaz 350`, Python'dan `ev.esik_ayarla(gaz=350)` | **Hayır**; kart yeniden başlayınca config.h değerine döner. (Eşiği köprü üzerinden ayarladıysan, kart yeniden başlayınca köprü aynı değeri kendisi tekrar gönderir.) |

Kalibrasyon yaparken önce "çalışırken" yoluyla dene; doğru değeri bulunca config.h'ye yaz.

Simülatörü de güncellemeyi unutma: `kopru/akilli_ev/simulator.py` içindeki
`VARSAYILAN_ESIKLER` sözlüğü config.h'nin kopyasıdır (`"gas": 400`). Firmware ile
simülatör aynı davranmalı. Sonra `pytest -q` çalıştır; bir test eski değere dayanıyorsa
başarısız olur ve sana nereye bakman gerektiğini söyler.

### 6.4 Yeni bir komut eklemek: `board_led`

Küçük ama eksiksiz bir örnek: NANO'nun üstündeki küçük dahili LED'i (D13, NANO'da boş pin)
laptoptan yakıp söndüren bir komut. `{"cmd":"board_led","on":true}`.

> Bu örnek, rehber yazılırken projenin **bir kopyasında** baştan sona uygulandı: NANO
> derlemesi başarılı (RAM 781 -> 792 bayt) ve 2 yeni testle birlikte 289 Python testi geçti.
> Gerçek projeye uygulamadan önce takımla konuş; denemek için Bölüm 9, Alıştırma 6'ya bak.

**Adım 1: PROTOKOL.md.** "Düğüm B: NANO" bölümündeki komut tablosuna bir satır ekle:

```
| `board_led` | `on` bool | Karttaki dahili LED (D13). |
```

`state` örneğine de `"board_led":false` alanını ekle (laptop LED'in durumunu görebilsin).

**Adım 2: firmware.** `nano-dugum-b/include/config.h` (pinler bölümüne):

```cpp
// Karttaki küçük dahili LED (D13). "board_led" komutu bunu yakar/söndürür.
#ifndef PIN_DAHILI_LED
#define PIN_DAHILI_LED 13
#endif
```

`src/aktuatorler.h` (menüye iki satır):

```cpp
// Karttaki dahili LED (D13): true = yanar, false = söner.
void dahiliLedAyarla(bool acik);

bool dahiliLedAcikMi();   // true = dahili LED yanıyor
```

`src/aktuatorler.cpp` (durum değişkeni, başlatma, fonksiyonlar):

```cpp
// ---- Dahili LED ----   (diğer durum değişkenlerinin yanına)
static bool dahiliLedDurumu = false;     // true = yanıyor

// aktuatorlerBaslat() fonksiyonunun sonuna:
  pinMode(PIN_DAHILI_LED, OUTPUT);
  dahiliLedAyarla(false);

// Yeni fonksiyonlar:
void dahiliLedAyarla(bool acik) {
  dahiliLedDurumu = acik;
  if (acik) {
    digitalWrite(PIN_DAHILI_LED, HIGH);
  } else {
    digitalWrite(PIN_DAHILI_LED, LOW);
  }
}

bool dahiliLedAcikMi() {
  return dahiliLedDurumu;
}
```

`src/seri_protokol.cpp` (komut fonksiyonu `komutRole`'ün hemen altına, ve `satiriIsle`'deki
`else if` zincirine):

```cpp
// {"cmd":"board_led","on":true/false}
static bool komutDahiliLed(JsonObject komut) {
  if (!komut["on"].is<bool>()) {
    return false;                 // "on" yok ya da true/false değil
  }
  dahiliLedAyarla(komut["on"].as<bool>());
  return true;
}

  // satiriIsle() içinde, "all_off" dalından sonra:
  } else if (strcmp(ad, "board_led") == 0) {
    basarili = komutDahiliLed(komut);
  } else {
```

Durumu değiştiren komutlar bloğunda olduğu için ack'ten sonra `state` otomatik gider.
`src/mesajlar.cpp`, `mesajDurum()` içinde `relay` alanının hemen ardına:

```cpp
  Serial.print(F(",\"board_led\":"));
  boolYaz(dahiliLedAcikMi());
```

Not: `state` uzadıkça gönderme tamponu da önemli olur; `platformio.ini`'deki
`SERIAL_TX_BUFFER_SIZE=256` bu örnek için hâlâ yeterli (ack + state + curtain_done yaklaşık
246 bayt).

Derle: `& $pio run -d nano-dugum-b -e nano`. Serial Monitor'dan dene:
`{"cmd":"board_led","on":true}` -> karttaki "L" LED'i yanar.

**Adım 3: köprü.** `kopru/akilli_ev/protokol.py`, `KOMUTLAR` tablosunun NANO kısmına:

```python
    "board_led": KomutSemasi(dugumler=("B",), alanlar={"on": Alan(bool, zorunlu=True)}),
```

`kopru/akilli_ev/ev.py`, `hepsini_kapat`'ın üstüne yeni bir metot:

```python
    def dahili_led_ayarla(self, acik: bool) -> None:
        """NANO'nun üstündeki küçük LED'i (D13) yakar (True) / söndürür (False)."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_NANO, "board_led", on=acik)
```

Yapay zekâ da kullanabilsin istiyorsan `kopru/akilli_ev/komutlar.py`, `IZINLI_KOMUTLAR`'a:

```python
    "dahili_led_ayarla": KomutTanimi(
        fonksiyon=Ev.dahili_led_ayarla,
        aciklama="Karttaki kucuk LED'i acar/kapatir.",
        argumanlar={"acik": Arguman(bool, "true: ac, false: kapat", zorunlu=True)},
    ),
```

İsteğe bağlı, komut satırı (`__main__.py`, `ayristir()` içinde `"hepsini"` dalının üstüne;
`YARDIM_METNI`'ne de bir satır ekle):

```python
    if komut == "led":
        _adet_kontrol(geri, 1, "led ac | led kapat")
        return ("dahili_led_ayarla", {"acik": _ac_kapat(geri[0], "led")})
```

**Adım 4: simülatör.** `kopru/akilli_ev/simulator.py`, `SimNano` sınıfında üç yer:

```python
    # _karti_sifirla() içinde, self.role = False satırının altına:
        self.dahili_led = False

    # _komutu_uygula() içinde, "relay" dalının altına:
        elif cmd == "board_led":
            self.dahili_led = mesaj["on"]

    # _durum_mesaji() içinde, "relay" satırının altına:
            "board_led": self.dahili_led,
```

Simülatör alanları `protokol.KOMUTLAR` tablosuna göre kendisi kontrol eder; `"on": 1` gibi
hatalı bir değere `bad_arg` döner, bunun için ayrıca kod yazmana gerek yok.

**Adım 5: testler.** `kopru/tests/test_simulator.py` dosyasının sonuna:

```python
def test_dahili_led(nano):
    mesajlar = nano.komut_isle({"id": 1, "cmd": "board_led", "on": True})
    assert mesajlar[0] == {"type": "ack", "id": 1, "ok": True}
    assert mesajlar[1]["board_led"] is True
    assert nano.dahili_led is True
    mesajlar = nano.komut_isle({"id": 2, "cmd": "board_led", "on": 1})
    assert mesajlar == [{"type": "ack", "id": 2, "ok": False, "err": "bad_arg"}]
```

`kopru/tests/test_ev.py` dosyasının sonuna (uçtan uca):

```python
def test_dahili_led_ev(ev):
    ev.dahili_led_ayarla(True)
    assert ev.simulasyon.nano.dahili_led is True
    ev.dahili_led_ayarla(False)
    assert ev.simulasyon.nano.dahili_led is False
```

Çalıştır: `.venv\Scripts\python.exe -m pytest -q` -> `289 passed`.

**Adım 6: belgeler.** `nano-dugum-b/README.md`'deki elle komut tablosuna ve
`kopru/README.md`'ye kısa birer satır ekle.

---

## 7. Donanım olmadan deneme

### 7.1 Python simülatörü: örnek oturum

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru
.venv\Scripts\python.exe -m akilli_ev --sim
```

Aşağıdaki çıktı gerçek bir oturumdan alındı. `akilli-ev>` istemden sonrası senin yazdığın
komut, `*` ile başlayan satırlar kartlardan gelen olaylardır:

```
Akıllı Ev köprüsü hazır. Komutlar için 'yardim', çıkmak için 'cikis' yaz.
SİMÜLASYON MODU: Gerçek kart yok, sahte NANO ve UNO kullanılıyor.
Not: UNO açılıştan sonraki 60 sn 'ısınma'dadır; bu sürede gaz/yangın
alarmı ve hareket olayı üretmez. Beklemek istemezsen 'sim zaman 60' yaz.
akilli-ev> durum
NANO (aktüatörler): bağlı | port: SIM-B | fw: 1.0.0-sim | son güncelleme: 0.0 sn önce
  Işık: %0   RGB: 0,0,0   Fan: %0   Röle: kapalı
  Perde: %0 (hedef %0)   Dokunmatik: yok   Pot: %50
UNO (sensörler): bağlı | port: SIM-A | fw: 1.0.0-sim | son güncelleme: 0.0 sn önce
  Sıcaklık: 24.0 °C   Nem: %45   Gaz: 150   Su: 0   Ortam ışığı: %60   Ses: 50
  Mesafe: 150 cm   Hareket: yok   Kapı: kapalı   Kilit: kilitli
  Güvenlik modu: kapalı   Alarmlar: yok   Susturuldu: hayır   Siren: kapalı   Isınma: sürüyor
akilli-ev> isik 80
Tamam.
akilli-ev> fan 150
Hata: fan_ayarla.hiz en fazla 100, gelen: 150
akilli-ev> rgb 255 120 0
Tamam.
akilli-ev> perde 100
Tamam.
akilli-ev> sim zaman 5
Tamam (simülasyon).
  * [NANO] Perde hedefe ulaştı: %100
akilli-ev> sim gaz 700
Tamam (simülasyon).
akilli-ev> sim zaman 60
Tamam (simülasyon).
  * [UNO] !!! ACİL DURUM BAŞLADI: GAZ KAÇAĞI !!!
akilli-ev> sim ekran
  LCD   : [!! GAZ KACAGI !!]
          [Gaz degeri: 700 ]
  Buzzer: alarm_hizli
  UNO açılalı 65.9 sn; ısınma bitti
akilli-ev> sim buton sustur
Tamam (simülasyon).
  * [NANO] 'Alarmı sustur' butonuna basıldı (köprü UNO'ya susturma gönderiyor)
akilli-ev> sim ekran
  LCD   : [!! GAZ KACAGI !!]
          [Susturuldu 5 dk ]
  Buzzer: kapali
  UNO açılalı 66.2 sn; ısınma bitti
akilli-ev> sim gaz 300
Tamam (simülasyon).
akilli-ev> sim zaman 6
Tamam (simülasyon).
  * [UNO] Acil durum bitti: GAZ KAÇAĞI
akilli-ev> guvenlik ac
Tamam.
akilli-ev> sim kapi ac
Tamam (simülasyon).
  * [UNO] Kapı/pencere AÇILDI
  * [UNO] !!! İZİNSİZ GİRİŞ (kaynak: kapı) !!!
akilli-ev> sim mesafe 20
Tamam (simülasyon).
  * [UNO] Kapıya biri yaklaştı (20 cm)
akilli-ev> sim kart DEADBEEF
Tamam (simülasyon).
  * [UNO] RFID kart okutuldu: DEADBEEF
akilli-ev> lcd "Hoş geldin" "Ayşe" 5
Tamam.
akilli-ev> sim ekran
  LCD   : [Hos geldin      ]
          [Ayse            ]
  Buzzer: kapali
  UNO açılalı 73.7 sn; ısınma bitti
akilli-ev> cikis
Görüşürüz.
```

Bu oturumda gördüklerin:

- Programı açar açmaz `durum` yazarsan Sıcaklık ve Nem `--` görünebilir. Bu hata değil: UNO,
  DHT11'i ilk kez açılıştan 2 sn sonra okur (gerçek kartta da aynı). Birkaç saniye sonra
  tekrar `durum` yaz.

- `fan 150` karta hiç gitmedi; köprü izin listesinde yakaladı (Bölüm 1.3).
- `sim gaz 700` hemen alarm üretmedi; UNO henüz **ısınmadaydı**. `sim zaman 60` ile saat
  ileri sarılınca alarm başladı.
- NANO'daki sustur butonu UNO'daki buzzer'ı susturdu: NANO yalnızca haber verdi, köprü
  UNO'ya `silence` gönderdi (Bölüm 1.5).
- `sim gaz 300` sonrası alarm hemen bitmedi; **5 saniye** boyunca `gaz < 350` kalması gerekti
  (histerezis ve bitiş süresi). Susturma ise 5 dakika boyunca sürmeye devam eder.
- Güvenlik modu açıkken kapı açılınca `intrusion` geldi ama **siren çalmadı**; o karar
  laptopundur.
- LCD'ye "Hoş geldin" yazdık, ekranda "Hos geldin" çıktı: köprü Türkçe harfleri ASCII'ye
  çeviriyor (`protokol.ascii_yap`).

`yardim` yazınca bütün komutları görürsün. Komutları bir dosyaya yazıp toplu da
çalıştırabilirsin: `Get-Content deneme.txt | .venv\Scripts\python.exe -m akilli_ev --sim`.

### 7.2 Simülatörle Python içinden doğrudan konuşmak

Köprüyü hiç kullanmadan, sahte bir NANO'ya ham JSON gönderip cevabını görebilirsin.
`kopru` klasöründe `.venv\Scripts\python.exe` yazıp Python'u aç, sonra:

```python
>>> from akilli_ev.simulator import SimNano, Saat
>>> saat = Saat(gercek=False)        # sahte saat: zaman yalnızca biz ilerletince akar
>>> nano = SimNano(saat)
>>> nano.cikanlari_al()              # açılışta gelen hello
[{'type': 'hello', 'node': 'B', 'fw': '1.0.0-sim', 'proto': 1}]
>>> nano.komut_isle({"id": 1, "cmd": "fan", "speed": 40})
[{'type': 'ack', 'id': 1, 'ok': True}, {'type': 'state', 'node': 'B', 'light': 0, 'rgb': [0, 0, 0], 'fan': 40, 'curtain': 0, 'curtain_target': 0, 'relay': False, 'touch': False, 'pot': 50}]
>>> nano.komut_isle({"cmd": "fan", "speed": 150})
[{'type': 'ack', 'id': 0, 'ok': False, 'err': 'bad_arg'}]
>>> nano.komut_isle({"cmd": "dans"})
[{'type': 'ack', 'id': 0, 'ok': False, 'err': 'unknown_cmd'}]
```

Bu, PROTOKOL.md'yi öğrenmenin en hızlı yoludur: bir komut yaz, cevabını önce tahmin et,
sonra kontrol et. Çıkmak için `exit()`.

### 7.3 Wokwi: gerçek firmware'i sanal devrede çalıştırmak

Python simülatörü kartların **davranışını** taklit eder; Wokwi ise senin derlediğin
**gerçek firmware'i** sanal bir Arduino'da çalıştırır. Kısaca:

1. VS Code'a **Wokwi Simulator** eklentisini kur ve ücretsiz lisans al (`F1` -> `Wokwi: Request a new License`).
2. Firmware'i derle: NANO için `nano`, UNO için **`uno_wokwi`** env'i:
   ```powershell
   & $pio run -d nano-dugum-b -e nano
   & $pio run -d uno-dugum-a -e uno_wokwi
   ```
3. VS Code'da kart klasörünü aç, `F1` -> `Wokwi: Start Simulator`.
4. Seri monitörde `hello`'yu gör, JSON komutu yaz; sanal sensörlere tıklayıp değerlerini değiştir.

Wokwi'de bazı parçalar yok; yerlerine aynı pine aynı tür sinyal veren parçalar kondu (gaz,
su ve ses sensörü yerine potansiyometre, fan yerine mavi LED, DHT11 yerine DHT22...).
`uno_wokwi` bu yüzden `-D DHT_TIP=DHT22 -D OZELLIK_RFID=0 -D LDR_TERS=1` ile derlenir.
Bütün ayrıntılar, deneme senaryoları ve sınırlamalar: **[WOKWI.md](WOKWI.md)**.

Not: Wokwi sanal kartların seri portunu `rfc2217://localhost:4000` (NANO) ve `:4001` (UNO)
adreslerinden dışarı açar; `pio device monitor -p rfc2217://localhost:4000` ile
bağlanılabilir. Köprü ise portu şu an `serial.Serial` ile açıyor ve bu sınıf `rfc2217://`
adreslerini tanımaz; köprüyü Wokwi'ye bağlamak bir alıştırmadır (Bölüm 9, Alıştırma 7).

### 7.4 Hangisi ne işe yarar?

| | Python simülatörü | Wokwi | Gerçek donanım |
|---|---|---|---|
| Neyi dener? | Köprüyü, protokolü, diğer modüllerin entegrasyonunu | Gerçek firmware'in mantığını | Her şeyi: kablolar, güç, sensörler |
| Kurulum | Yok (venv yeterli) | Eklenti + lisans | Parçalar |
| Hız | Saat ileri sarılabilir (`sim zaman 60`) | Gerçek zamanlı (bazen daha yavaş) | Gerçek zamanlı |
| Göremediği | Firmware'deki hatalar | Elektrik (akım, güç yetersizliği), kalibrasyon | — |

---

## 8. Sık hatalar ve çözümleri

| Belirti | Olası neden | Çözüm |
|---|---|---|
| Kart bilgisayarda görünmüyor; port listesi boş | Kablo yalnızca şarj kablosu (veri taşımıyor); klon kartın USB çipi (CH340) için sürücü yok | Başka kablo dene. Aygıt Yöneticisi -> **Bağlantı noktaları (COM ve LPT)** altında `USB-SERIAL CH340 (COM5)` gibi bir satır görünmeli; görünmüyorsa CH340 sürücüsünü kur. Portları listele: `& $pio device list --serial`. |
| Yüklemede `avrdude: stk500_getsync() ... not in sync` ya da `programmer is not responding` | NANO'da eski bootloader; yanlış port; D0/D1'e bir şey takılı; Serial Monitor açık | NANO için `nano-dugum-b/platformio.ini`'de `[nano_ortak]` -> `board = nanoatmega328`. Port belirt: `-t upload --upload-port COM5`. D0/D1'i boşalt. Monitörü kapat. |
| `Access is denied`, `could not open port`, `port busy` | Port başka bir programda açık (Serial Monitor, köprü, Arduino IDE) | Bir COM portunu aynı anda tek program kullanabilir. Monitörü kapat (monitör terminalinde `Ctrl+C` ya da terminal panelinin sağ üstündeki çöp kutusu simgesi), köprüyü kapat (`cikis`), sonra tekrar dene. |
| Serial Monitor'da anlamsız karakterler (`⸮⸮�x`) | Hız (baud) uyuşmuyor | `monitor_speed = 115200` olmalı ve kartta `Serial.begin(SERI_HIZ)`. Arduino IDE kullanıyorsan sağ alttan 115200 seç. |
| Komut yazıyorum, hiç cevap gelmiyor | Satır sonu `\n` gitmiyor; yanlış env yüklü (test programı) | PlatformIO monitörü ayarlı (`monitor_eol = LF`). Arduino IDE'de "Newline" seç. Wokwi terminalinde Ctrl+J dene (WOKWI.md). Kartta ana programın (`nano`/`uno`) yüklü olduğundan emin ol; açılışta `hello` görmelisin. |
| Her komuta `"err":"parse"` | Bozuk JSON | Tırnaklar düz `"` olmalı (Word'den kopyalanan “ ” olmaz), süslü parantezler kapalı mı, Türkçe karakter var mı? |
| `fatal error: ArduinoJson.h: No such file or directory` (ya da `DHT.h`, `Servo.h`...) | O env'in `lib_deps` satırında kütüphane yok; ilk derlemede internet yoktu | `platformio.ini`'de ilgili env'e `lib_deps` ekle (UNO'da `${kutuphaneler.x}`). İnternete bağlanıp yeniden derle. Sorun sürerse o projenin `.pio\libdeps` klasörünü silip yeniden derle. |
| `multiple definition of 'setup'` | Bir env hem ana programı hem bir testi derliyor | O env'in `build_src_filter` satırını kontrol et (Bölüm 3.5). |
| `'PIN_FAN' was not declared in this scope` | Dosyanın başında `#include "config.h"` yok ya da ad yanlış yazılmış | Include'u ekle; adı config.h'den kopyala. |
| `pio : The term 'pio' is not recognized ...` | `pio` PATH'te değil | Tam yolu kullan: `& "C:\Users\reybe\.platformio\penv\Scripts\pio.exe" ...` ya da VS Code'daki PlatformIO terminalini aç. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell betik engeli | Etkinleştirmeye gerek yok: `.venv\Scripts\python.exe` ile çalıştır (Bölüm 3.7). |
| `ModuleNotFoundError: No module named 'serial'` | pyserial kurulu olmayan bir Python kullanılıyor | `python` yerine `.venv\Scripts\python.exe` yaz; gerekirse `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`. |
| `No module named akilli_ev` | Komut yanlış klasörden çalıştırıldı | Önce `cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru`. |
| Köprü: `Hicbir kart bulunamadi` | Kartlar takılı değil, Serial Monitor açık ya da sürücü yok | Yukarıdaki port satırlarına bak; `-v` ile ayrıntılı log al. Portları elle ver: `--nano COM5 --uno COM7`. |
| Köprü: `Kart cevap vermedi (zaman aşımı)` | Kartta yanlış firmware (test programı), yanlış baud, kart donmuş | Ana programı yükle; Serial Monitor'da `hello` ve `{"cmd":"ping"}` ile dene. |
| Kendiliğinden `touch`/`pot` olayları ya da sahte gaz/hareket alarmı | Takılı olmayan bir parçanın pini "havada" | NANO: A0/A7'ye modülü bağla (ya da denerken pini GND'ye). UNO: takılı olmayan parçanın `OZELLIK_x` bayrağını 0 yap. |
| Kart arada bir kendiliğinden yeniden başlıyor (`hello` tekrar geliyor) | Motor/servo/fan kartın 5V'undan besleniyor; ya da RAM taşması | Harici 5V kaynak kullan, GND'leri birleştir. Yeni kod eklediysen derleme çıktısındaki `RAM:` yüzdesine bak (UNO README'si %75'in altını öneriyor). |
| Wokwi: firmware bulunamadı | O env henüz derlenmedi | NANO için `nano`, UNO için `uno_wokwi` derle (WOKWI.md, bölüm 5). |
| Gaz/hareket denemesine kart tepki vermiyor | Isınma süresi (60 sn) bitmedi | `state` içinde `"warming"` alanına bak. Simülatörde `sim zaman 60`. |

---

## 9. Kendi kendine alıştırmalar

Kolaydan zora sıralı. Hiçbiri donanım gerektirmez. Her alıştırmanın altında, kendin denedikten
sonra açman için bir ipucu ya da cevap var.

### Alıştırma 1 (kolay): ışığın hafızası

Simülatörü aç (`.venv\Scripts\python.exe -m akilli_ev --sim`). Sırayla `isik 30`,
`isik kapat`, `isik ac`, `durum` yaz. Işık kaç oldu? Neden 100 değil?

<details>
<summary>Cevap</summary>

Işık %30 olur. NANO "son sıfır olmayan parlaklığı" hatırlar: `aktuatorler.cpp` içinde
`isikSonSifirOlmayan` değişkeni, `isikAyarla()` sıfırdan büyük her değerde güncellenir ve
`isikAc()` onu kullanır. `isik kapat` (`isikAyarla(0)`) bu değeri değiştirmez. Köprüde de
aynı kuralın kopyası var: `ev.py` içinde `_isik_son_seviye`. 100 yalnızca kart yeni
açıldıysa kullanılır.
</details>

### Alıştırma 2 (kolay): protokolü tahmin et

Bölüm 7.2'deki gibi Python'u aç ve sahte bir NANO oluştur. Göndermeden **önce** cevabı
kağıda yaz, sonra kontrol et:

1. `{"cmd":"rgb","r":255,"g":0}`
2. `{"cmd":"curtain","pos":50}`
3. Ardından `saat.ilerlet(3)`, `nano.guncelle()`, `nano.cikanlari_al()`

<details>
<summary>Cevap</summary>

1. `[{'type': 'ack', 'id': 0, 'ok': False, 'err': 'bad_arg'}]`: `b` eksik, üç kanal da zorunlu. `id` yazmadığın için 0.
2. Önce ack (`ok: True`), hemen ardından `state` (`'curtain': 0, 'curtain_target': 50`). Perde arka planda hareket eder; ack beklemeden döner.
3. `[{'type': 'event', 'name': 'curtain_done', 'pos': 50}]`. Tam açılma 4,9 sn sürdüğü için %50'ye yaklaşık 2,5 sn'de varır.
</details>

### Alıştırma 3 (kolay-orta): ilk firmware değişikliğin

`nano-dugum-b/src/testler/test_blink.cpp` içinde iki `delay(500)` satırını `delay(100)` yap
ve `Serial.println(F("LED yandi"));` metnini kendi cümlenle değiştir (yalnızca ASCII).
Kart olmadan derle:

```powershell
& $pio run -d nano-dugum-b -e test_blink
```

`SUCCESS` gördün mü? `RAM:` ve `Flash:` satırları ne diyor? Sonra metne bilerek bir Türkçe
karakter (`ş`) koy; derleme yine geçer mi, neden yine de kaçınıyoruz? Bitince dosyayı eski
hâline getir.

<details>
<summary>İpucu</summary>

Derleyici Türkçe karakteri kabul eder; sorun ekranda çıkar: Serial Monitor ve LCD bu harfleri
bozuk gösterebilir, ve protokol yalnızca ASCII ister. Ayrıca `ş` UTF-8'de 2 bayttır. Flash
kullanımı metin uzadıkça birkaç bayt artar, RAM değişmez (çünkü `F()`).
</details>

### Alıştırma 4 (orta): histerezisi kendi gözünle gör

Simülatörde sırayla: `esik gaz 500`, `sim zaman 61`, `sim gaz 480`, `sim gaz 520`,
`sim gaz 470`, `sim zaman 6`, `sim gaz 440`, `sim zaman 6`. Hangi adımda alarm başladı,
hangi adımda bitti? `sim gaz 470` sonrasında 6 saniye beklemek neden yetmedi?

<details>
<summary>Cevap</summary>

480'de alarm yok (eşiğin altında). 520'de başlar. 470'te bitmez: bitiş koşulu
`gaz < eşik - 50`, yani `< 450`; 470 bu koşulu sağlamaz, bekleme süresi hiç başlamaz.
440'a inince koşul sağlanır ve 5 saniye sonra "Acil durum bitti" gelir. Kod:
`uno-dugum-a/src/alarm.cpp`, `alarmGuncelle()` içindeki `gazDustu` ve
`acilDurumuGuncelle()`; simülatörde `ALARM_HISTEREZIS` ve `ALARM_BITIS_SN`.
</details>

### Alıştırma 5 (orta): kendi testini yaz

`kopru/tests/test_simulator.py` dosyasının sonuna, PROTOKOL.md'deki pot kuralını ("bir önceki
gönderilenden en az 3 farklıysa") deneyen bir test yaz: pot 50'den 52'ye çıkınca olay
gelmemeli, 53'e çıkınca gelmeli. Dosyadaki `nano` fixture'ını, `ilerlet()` yardımcısını ve
`olaylari_suz()` fonksiyonunu kullan. Sadece kendi testini çalıştır:

```powershell
.venv\Scripts\python.exe -m pytest -q -k benim_pot
```

(Benzer bir test `test_pot_esigi_ve_hiz_siniri` adıyla zaten var; önce ona bakmadan yaz,
sonra karşılaştır.)

<details>
<summary>Bir çözüm</summary>

```python
def test_benim_pot_testim(saat, nano):
    nano.pot_ayarla(52)                       # 50 -> 52: fark 2, olay yok
    mesajlar = ilerlet(saat, nano, 0.2)
    assert olaylari_suz(mesajlar, "pot") == []
    nano.pot_ayarla(53)                       # 50 -> 53: fark 3, olay var
    mesajlar = ilerlet(saat, nano, 0.2)
    assert olaylari_suz(mesajlar, "pot") == [{"type": "event", "name": "pot", "value": 53}]
```

Neden 50'den sayıyoruz? Kural "bir önceki **gönderilen** değerden" farkı ölçer; 52 hiç
gönderilmedi. Firmware'deki karşılığı: `girisler.cpp`, `potGuncelle()` ve `potSonGonderilen`.
</details>

### Alıştırma 6 (zor): `board_led` komutunu baştan sona ekle

Bölüm 6.4'teki adımları **projenin bir kopyasında** uygula; gerçek proje hiç değişmesin.
Önce kopyayı hazırla ve **kopyaya geç** (yeni bir PowerShell penceresinde, sırayla):

```powershell
$pio = "C:\Users\reybe\.platformio\penv\Scripts\pio.exe"

# 1) Bütün projeyi yeni bir klasöre kopyala. -Recurse = "içindeki her şeyle birlikte".
#    (.pio ve .venv klasörleri de kopyalandığı için biraz sürebilir.)
#    DİKKAT: akilli-ev-iot-deneme klasörü zaten varsa (alıştırmayı ikinci kez yapıyorsan)
#    PowerShell kopyayı onun İÇİNE alt klasör olarak koyar. O zaman önce eskisini sil
#    ya da başka bir ad seç.
Copy-Item -Recurse C:\Users\reybe\Desktop\akilli-ev-iot C:\Users\reybe\Desktop\akilli-ev-iot-deneme

# 2) Kopyaya geç. Bundan sonraki BÜTÜN komutlar kopyada çalışır.
cd C:\Users\reybe\Desktop\akilli-ev-iot-deneme
pwd                                   # nerede olduğunu yazar: ...\akilli-ev-iot-deneme olmalı

# 3) Kopyadaki sanal ortamı sil ve yeniden kur. Neden? .venv içindeki bazı dosyalar
#    (ör. pip.exe, pytest.exe) eski klasörün yolunu içlerinde saklar; kopyada karışıklık
#    çıkmasın diye temiz bir tane kuruyoruz. Remove-Item kalıcı siler (Geri Dönüşüm
#    Kutusu'na gitmez): bir üstteki pwd çıktısının "-deneme" ile bittiğinden emin ol.
Remove-Item -Recurse -Force kopru\.venv
cd kopru
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
cd ..                                 # kopyanın kök klasörüne geri dön
```

Sonra Bölüm 6.4'teki değişiklikleri **kopyadaki** dosyalarda yap (VS Code'da
`File > Open Folder...` ile `akilli-ev-iot-deneme` klasörünü aç). Başarı ölçütleri (komutları
kopyanın kök klasöründeyken çalıştır):

- `& $pio run -d nano-dugum-b -e nano` `SUCCESS` diyor; RAM biraz arttı (neden?).
- `cd kopru` ve ardından `.venv\Scripts\python.exe -m pytest -q`: iki yeni testle birlikte
  hepsi geçiyor (`289 passed`).
- Simülatörde (`__main__.py`'ye `led` komutunu eklediysen) `led ac` -> `Tamam.`; `durum`'da
  NANO state'inde `board_led` görünüyor mu? (İpucu: `durum_metni()` bu alanı yazdırmıyor;
  yazdırmak da ayrı bir küçük alıştırma.)

<details>
<summary>İpucu</summary>

RAM'in 781'den 792 bayta çıkması: 1 bayt `dahiliLedDurumu` değişkeni, 10 bayt da
`strcmp(ad, "board_led")` içindeki `"board_led"` metni. `seri_protokol.cpp`'deki not, komut
adlarının bilerek RAM'de tutulduğunu söyler (`F()` ile `strcmp` doğrudan çalışmaz).
Testlerden biri başarısız olursa hata mesajındaki dosya ve satıra bak; çoğu zaman bir yeri
(ör. `_karti_sifirla`) unutmuşsundur.
</details>

### Alıştırma 7 (ileri, isteğe bağlı): köprüyü Wokwi'ye bağla

Wokwi sanal kartın seri portunu `rfc2217://localhost:4000` adresinden açıyor. Köprünün
`SeriTasima.ac()` fonksiyonu (`kopru/akilli_ev/tasima.py`) portu `serial.Serial(...)` ile
açıyor; bu sınıf yalnızca `COM5` gibi gerçek port adlarını tanır. pyserial'ın
`serial.serial_for_url(...)` fonksiyonu ise hem `COM5`'i hem `rfc2217://...` adreslerini
açabilir. Bu değişikliği bir kopyada yap (kopyayı hazırlamak ve kopyaya geçmek için
Alıştırma 6'daki komutlar), Wokwi'de NANO simülasyonunu başlat ve kopyanın `kopru`
klasöründeyken
`.venv\Scripts\python.exe -m akilli_ev --nano rfc2217://localhost:4000 --uno rfc2217://localhost:4001`
ile bağlanmayı dene.

<details>
<summary>İpucu</summary>

`serial.serial_for_url(url, baudrate=..., timeout=..., write_timeout=...)` biçiminde çağrılır.
Dikkat: `tests/test_tasima.py`, `monkeypatch` ile `serial.Serial` sınıfını sahtesiyle
değiştiriyor. `serial_for_url` ise sınıfı farklı kullanır: önce portsuz oluşturur
(`Serial(None, ...)`), sonra `.port` değerini verip `.open()` çağırır. Bu yüzden testlerdeki
sahte sınıfı da buna uydurman gerekecek; değişiklikten sonra bütün testlerin geçtiğinden emin
ol. Wokwi'de port ancak simülasyon çalışırken açıktır. Sonucu takımla paylaş. Değişikliği
gerçek projeye de taşırsanız WOKWI.md'nin 12. bölümünü ve iki `wokwi.toml` dosyasındaki
"köprü bu adrese şu an bağlanamaz" notunu da güncelleyin.
</details>

---

## 10. Sonraki adımlar

1. **PROTOKOL.md'yi baştan sona oku.** Artık her satırını anlayabilmelisin.
2. **Simülatörle oyna**, diğer modüllerin köprüyü nasıl kullanacağını gör:
   `kopru/README.md` bölüm 12 ve `ornek_kullanim.py`.
3. **Wokwi ile** iki firmware'i sanal devrede çalıştır (WOKWI.md, bölüm 10'daki senaryolar).
4. **Donanım gelince:** [DONANIM.md](DONANIM.md) dosyasını izle: önce malzeme ve güvenlik
   (bölüm 1-2), sonra sürücü ve ilk yükleme (bölüm 3), sonra parça parça kurulum (bölüm 4).
   Her parçayı önce kendi test programıyla dene (NANO sırası: `test_blink` -> `test_led` ->
   `test_rgb` -> `test_role` -> `test_girisler` -> `test_fan` -> `test_perde` -> `nano`;
   UNO sırası DONANIM.md bölüm 4'te ve `uno-dugum-a/README.md` bölüm 7'de). Kalibrasyon
   değerlerini bir deftere yaz (raporda işine yarar).
5. **Güvenlik:** 220V yok; servo, step motor ve fan harici 5V'tan, GND'ler ortak; RC522 3.3V;
   MQ-2 gerçek bir gaz güvenlik cihazı değildir.

Takıldığında sıra şu olsun: hatayı Bölüm 8'de ara -> ilgili dosyanın başındaki açıklamayı oku ->
ilgili kartın README'sindeki "Sorun giderme" tablosuna bak -> parçayı kendi test programıyla
tek başına dene.
