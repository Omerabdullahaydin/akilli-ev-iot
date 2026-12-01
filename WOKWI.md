# Wokwi ile Donanımsız Deneme (Simülasyon Kılavuzu)

Bu kılavuz, elinde hiç Arduino, sensör ya da kablo yokken iki kartın programını
bilgisayarda **sanal bir devre** üzerinde çalıştırmanı anlatır. Baştan sona
sırayla okuman için yazıldı. Emin olunamayan adımların yanında **(doğrula)**
yazıyor: Bu adımlar Wokwi'nin resmi belgelerinde açıkça yazmıyor. İlk denemede
nasıl davrandığına bakıp bu dosyadaki notu düzeltebilirsin.

---

## 1. Wokwi nedir, neden kullanıyoruz?

**Wokwi** (https://wokwi.com), Arduino gibi mikrodenetleyicileri (küçük
bilgisayar çiplerini) bilgisayarda taklit eden bir **simülatördür**:

- Ekranda sanal bir Arduino UNO ve sanal parçalar (LED, buton, sensör,
  şerit LED, LCD) görürsün.
- Bizim derlediğimiz **gerçek programı** (firmware) çalıştırır. Yani simülasyonda
  çalışan kod, gerçek karta yükleyeceğin kodla aynıdır.
- Sensörleri fareyle "oynatabilirsin": sıcaklığı artırırsın, hareket
  tetiklersin, gaz potunu çevirirsin.
- Kartın seri portundan çıkan JSON mesajlarını görür, karta JSON komutu
  yazabilirsin.

**Neden işimize yarıyor?** Donanım gelmeden önce programın mantığını
(alarm kuralları, komutlar, olaylar) deneyip anlayabilirsin. Donanım gelince
geriye yalnızca "kabloları doğru takmak" ve "sensörleri kalibre etmek" kalır.

**Ne YAPAMAZ?** Elektriği gerçekten hesaplamaz (akım, voltaj düşümü, ısınma,
motorun gücünün yetip yetmemesi gibi). Simülasyonda çalışan bir devre, gerçek
hayatta yanlış beslemeyle yine de çalışmayabilir. Ayrıntı: Bölüm 11.

---

## 2. Klasör yapısı: Wokwi dosyaları nerede?

```
akilli-ev-iot/
├── PROTOKOL.md          <- Laptop ile UNO arasındaki JSON "sözleşmesi"
├── WOKWI.md             <- Bu dosya
├── kopru/               <- Laptop tarafı Python köprüsü (simülasyonla ilgisi isteğe bağlı)
└── uno-dugum-a/         <- Düğüm A: Arduino UNO (sensörler + yerel alarm + şerit LED)
    ├── platformio.ini   <- Derleme tarifi ("uno" ve "uno_wokwi" ortamları)
    ├── include/config.h
    ├── src/
    ├── wokwi.toml       <- WOKWI: firmware yolu (uno_wokwi)
    ├── diagram.json     <- WOKWI: sanal devre şeması
    └── .pio/build/uno_wokwi/firmware.hex   <- Derleyince OLUŞUR
```

UNO klasöründe Wokwi için **iki dosya** var. İkisi de o klasörün kökünde,
`platformio.ini` ile yan yana durmak zorunda:

| Dosya | Görevi | İçinde yorum var mı? |
|---|---|---|
| `wokwi.toml` | Wokwi'ye derlenmiş programın (`.hex`) ve hata ayıklama dosyasının (`.elf`) yolunu söyler. | Evet, satır satır açıklandı. |
| `diagram.json` | Sanal devreyi tarif eder: hangi parçalar var, ekranda nerede duruyor, hangi pin hangi pine bağlı. | **Hayır**, çünkü JSON biçimi yorum satırına izin vermez. Açıklaması aşağıda (Bölüm 3). |

> `.pio/` klasörünü sen oluşturmazsın; PlatformIO derleme yapınca kendisi
> oluşturur. Silersen bir sonraki derlemede yeniden oluşur.

---

## 3. diagram.json nasıl okunur?

### JSON nedir? (çok kısa)

JSON, verileri düz metin olarak yazmanın bir biçimidir. Projemizde iki yerde
kullanılıyor: kartlarla laptop arasındaki mesajlarda (PROTOKOL.md) ve Wokwi'nin
devre şemasında.

- `{ ... }` bir **nesne**dir: içinde `"anahtar": değer` çiftleri olur.
- `[ ... ]` bir **liste**dir: sıralı değerler.
- Metinler çift tırnak `"` içinde yazılır. Sayılar tırnaksız yazılır.
- **JSON'a yorum yazılamaz** (`//` ya da `#` koyarsan dosya bozulur). Bu yüzden
  diagram.json'daki her şey burada açıklanıyor.

### Dosyanın iskeleti

```json
{
  "version": 1,
  "author": "...",
  "editor": "wokwi",
  "parts": [ ...parçalar... ],
  "connections": [ ...kablolar... ],
  "serialMonitor": { "display": "auto", "newline": "lf" }
}
```

| Anahtar | Anlamı |
|---|---|
| `version` | Dosya biçiminin sürümü, hep `1`. |
| `author`, `editor` | Bilgi amaçlı; kim yazdı, hangi araçla. |
| `parts` | Devredeki parçaların listesi. |
| `connections` | Kabloların listesi. |
| `serialMonitor` | Seri monitörün ayarı. `"newline": "lf"`, wokwi.com'da yazdığın satırın sonuna `\n` eklenmesini sağlar (protokolümüz bunu istiyor). |

### Bir parça (part)

```json
{
  "type": "wokwi-led",
  "id": "isik_led",
  "top": 140,
  "left": 300,
  "attrs": { "color": "white", "label": "ISIK (D11)" }
}
```

- `type`: Parçanın türü (Wokwi'deki tam adı). Örn. `wokwi-led`, `wokwi-dht22`.
- `id`: Bu parçaya bizim verdiğimiz **benzersiz ad**. Kablolar parçayı bu adla bulur.
- `top`, `left`: Ekrandaki konumu (piksel). Yalnızca görünüş içindir, elektriği etkilemez.
- `rotate`: Döndürme açısı (derece). Dirençleri dik koymak için `90` kullandık.
- `attrs`: Parçanın ayarları. Değerler hep tırnak içinde metin olarak yazılır
  (`"220"` gibi). Örn. direncin değeri, LED'in rengi, sensörün başlangıç değeri.

### Bir kablo (connection)

```json
[ "uno:6", "r_buzzer:1", "gray", [] ]
```

Okunuşu: **"UNO'nun D4 pini ile `r_buzzer` direncinin 1 numaralı ayağı arasında gri bir kablo."**

1. Birinci uç: `parçaId:pinAdı`
2. İkinci uç: `parçaId:pinAdı`
3. Kablo rengi (yalnızca görünüş)
4. Kablonun nasıl kıvrılacağı. Boş liste `[]` = "Wokwi kendisi çizsin".

Pin adları hakkında:

- Arduino'nun dijital pinleri yalnızca numarayla yazılır: D2 için `"uno:2"`,
  D11 için `"uno:11"`. Analog pinler `A0`, `A1`... diye yazılır.
- Kartta birden fazla GND pini olduğu için adları `GND.1`, `GND.2`, `GND.3`
  şeklindedir. Hepsi kartın içinde birbirine bağlıdır.

### Kablo renk kuralımız

Projede **tek** bir renk kuralı var; DONANIM.md'deki "Kablo rengi kuralı" ile aynıdır.
İki diagram.json dosyası da bu kurala uyar:

| Renk | Anlamı |
|---|---|
| Kırmızı | Arduino'nun 5V'u |
| Turuncu | **Harici** 5V adaptör hattı (gerçek devrede şerit LED için). Simülasyonda harici adaptör olmadığı için şemalarda turuncu kablo **yok**. |
| Beyaz | 3.3V besleme (yalnızca RC522 RFID'nin besleme kablosu; 5V'la karışırsa RC522 bozulur) |
| Siyah / kahverengi | GND (toprak, 0 V). Şemalarda siyah kullanıldı. |
| Diğer renkler (sarı, yeşil, mavi, mor, gri, camgöbeği...) | Sinyal kabloları (her pin ayırt edilebilsin diye farklı renk) |

Gerçek devreyi kurarken de bu kurala uyarsan hata ayıklamak çok kolaylaşır. Not: Bu kural
**senin taktığın** jumper kablolar içindir. Bazı parçaların kablosu fabrikadan renkli gelir;
örneğin şerit LED'in kendi kabloları kendi renk düzenindedir (DONANIM.md, Adım A11). Onları değiştiremezsin, yalnızca doğru yere takarsın.

---

## 4. Kurulum (bir kez yapılır)

1. **VS Code** ve içindeki **PlatformIO IDE** eklentisi zaten kurulu olmalı
   (projeyi derlemek için). Komut satırındaki PlatformIO aracı bu bilgisayarda
   şurada: `C:\Users\reybe\.platformio\penv\Scripts\pio.exe`
2. VS Code'da sol taraftaki **Extensions** (Eklentiler) simgesine tıkla,
   **"Wokwi Simulator"** (yayıncı: Wokwi) eklentisini ara ve **Install** de.
3. **Lisans al:** `F1` tuşuna bas, açılan komut kutusuna
   `Wokwi: Request a new License` yaz ve seç.
   - VS Code tarayıcıyı açmak için izin ister, **Open** de.
   - Açılan Wokwi sayfasında **GET YOUR LICENSE** düğmesine tıkla, giriş yap
     (hesabın yoksa ücretsiz hesap açabilirsin).
   - Tarayıcıda ve gerekirse VS Code'da onayla. VS Code'da
     "License activated for ..." yazısını görünce tamamdır.
   - Wokwi'nin lisans sayfasına göre bu kişisel lisans **30 gün** geçerli; süre
     dolunca aynı komutla yenisini alırsın. Ücretsiz/ücretli kullanım koşulları
     değişebilir, güncel hâlini https://wokwi.com/license adresinden **(doğrula)**.

> **Bilgi:** VS Code'daki **görsel** devre düzenleyicisi (parçaları fareyle
> sürükleme) Wokwi belgelerine göre ücretli planlarda var. Ücretsiz planda devreyi
> **görürsün** ama sürükleyip değiştiremezsin; değişikliği `diagram.json`'u
> metin olarak düzenleyerek yaparsın. Simülasyonu çalıştırmak ve sensörlerle
> oynamak bundan etkilenmez.
>
> **Devreyi tarayıcıda görmek/düzenlemek için ücretsiz yol:** https://wokwi.com
> adresinde yeni bir "Arduino Uno" projesi aç, üstteki
> `diagram.json` sekmesine bizim dosyanın içeriğini yapıştır. Devre sağda çizilir;
> parçaları fareyle taşıyabilirsin. Bitince oradaki `diagram.json` metnini
> kopyalayıp bizim dosyanın yerine yapıştır. (Bu diagram.json dosyası bu
> yolla wokwi.com editöründe açılıp bütün parçaların hatasız çizildiği kontrol
> edildi.) Ama simülasyonu orada **başlatma**: Web sitesi kendi `sketch.ino`
> dosyasını derler, bizim PlatformIO projemizi değil. Simülasyonu VS Code'da çalıştır.

---

## 5. Önce derle (Wokwi kodu kendisi derlemez!)

Wokwi C++ kodunu derlemez; PlatformIO'nun ürettiği `.hex` dosyasını çalıştırır.
Bu yüzden **kodu her değiştirdiğinde önce derlemelisin.**

| Kart | Klasör | Derlenecek ortam (env) | Oluşan dosya |
|---|---|---|---|
| UNO (Düğüm A) | `uno-dugum-a` | **`uno_wokwi`** | `.pio/build/uno_wokwi/firmware.hex` |

**Neden UNO için `uno` değil de `uno_wokwi`?** Gerçek devrede DHT11 sensörü
var ama Wokwi'de DHT11 yok, yalnızca DHT22 var. Bu iki sensör veriyi farklı
biçimde gönderir; program hangisiyle konuştuğunu bilmek zorundadır.
`uno_wokwi` ortamı programı **DHT22'ye göre**, **RFID kapalı** ve **LDR okuması
ters çevrilmiş** olarak derler (`-D DHT_TIP=DHT22 -D OZELLIK_RFID=0 -D LDR_TERS=1`;
üçü de `uno-dugum-a/platformio.ini` dosyasının `[env:uno_wokwi]` bölümünde hazır,
senin bir şey eklemen gerekmez). LDR'nin neden ters çevrildiği Bölüm 9'da. Gerçek
karta ise her zaman `uno` ortamını yüklersin.

**Komut satırından derleme** (PowerShell'de):

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\uno-dugum-a
C:\Users\reybe\.platformio\penv\Scripts\pio.exe run -e uno_wokwi
```

`-e` = "environment (ortam) seç" demek. Sonunda `SUCCESS` yazıyorsa tamam.

**VS Code'dan derleme:** Alttaki mavi çubukta ortam seçiciden `env:uno_wokwi` seç, sonra tik (✓) simgesine (Build) bas.

> İlk derlemede PlatformIO kütüphaneleri (ArduinoJson, LCD, DHT...)
> internetten indirir; biraz uzun sürebilir.

---

## 6. Simülasyonu başlatma

**Önerilen yol: Kartı kendi VS Code penceresinde aç.**

1. VS Code'da **File > Open Folder...** ile `uno-dugum-a` klasörünü aç
   (PlatformIO da en rahat böyle çalışır, çünkü `platformio.ini` klasörün kökünde).
2. Bölüm 5'teki gibi derle.
3. `F1` tuşuna bas, `Wokwi: Start Simulator` komutunu seç.
   (Alternatif: Sol taraftan `diagram.json` dosyasına tıkla; devre şeması
   açılır. Sol üstteki yeşil "oynat" düğmesine bas.)
4. Yeni bir sekmede sanal devre açılır ve program çalışmaya başlar.
**Bütün projeyi (`akilli-ev-iot`) tek pencerede açtıysan:** Wokwi `wokwi.toml`
dosyasını çalışma alanının kökünde arar. `F1` > `Wokwi: Select Config File`
komutuyla `uno-dugum-a/wokwi.toml` dosyasını seç.

**Önemli:** Simülasyon sekmesini **görünür tut**. Wokwi belgelerine göre sekme
arka plana düşerse simülasyon duraklayabilir.

---

## 7. Seri monitör: mesajları görmek ve JSON komutu göndermek

### Seri port ve baud nedir? (hatırlatma)

Kart ile laptop USB kablosu üzerinden **seri port** ile konuşur: harfler tek
tek, sırayla gönderilir. **Baud** saniyede gönderilen bit sayısıdır; bizde
115200. Wokwi belgelerine göre UNO için baud ayarı yapmana gerek yok, simülatör hızı kendisi algılar.

Her mesaj tek satırlık bir JSON'dur ve `\n` (satır sonu, "LF") karakteriyle
biter. Kart, `\n` gelmeden satırı işlemez.

### Yol A: Wokwi'nin kendi terminali (en kolayı; davranışını doğrula)

Simülasyon başlayınca VS Code'un alt panelinde kartın seri çıktısını gösteren
bir terminal açılır **(doğrula)**. Kart açılır açılmaz şuna benzer bir satır
görmelisin:

```json
{"type":"hello","node":"B","fw":"1.0.0","proto":1}
```

Bu terminale tıklayıp komut yazıp **Enter**'a basabilirsin. **Dikkat:**
terminaller Enter tuşunda genelde `\r` (CR) gönderir; kartımız `\r`'yi yok sayıp
`\n` bekler. Komut yazıp Enter'a bastığında hiçbir yanıt (`ack`) gelmiyorsa
Enter yerine **Ctrl+J** dene (Ctrl+J, `\n` karakterini gönderir) **(doğrula)**.
O da olmazsa Yol B'yi kullan.

### Yol B: PlatformIO seri monitörü + RFC2217 (belgelerde yazan, güvenilir yol)

`wokwi.toml` dosyalarına `rfc2217ServerPort` satırı ekledik. Bu, simülasyondaki
kartın seri portunu bilgisayarın bir ağ portundan dışarı açar:
UNO -> `4001`. PlatformIO'nun seri monitörü bu adrese
bağlanabilir (PlatformIO belgeleri `rfc2217://` adreslerini destekliyor).

Simülasyon çalışırken, **UNO klasöründe** yeni bir terminal aç:

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\uno-dugum-a
C:\Users\reybe\.platformio\penv\Scripts\pio.exe device monitor -p rfc2217://localhost:4001
```

Klasörün `platformio.ini` dosyasındaki ayarlar (115200 baud, Enter'a basınca
satırı tek seferde ve `\n` ile gönder, yazdığını ekranda göster) burada da
geçerli olur. Çıkmak için **Ctrl+C**.

> Gerçek kartta seri port açılınca kart yeniden başlar ve `hello` gelir.
> Simülasyona sonradan bağlandığında `hello` çoktan gönderilmiş olabilir.
> Bu normal; durumu görmek için `{"cmd":"status"}` yaz.

### Komut yazarken dikkat

- JSON'da yalnızca düz çift tırnak `"` kullan (kelime işlemcilerin eğik
  tırnakları çalışmaz).
- Türkçe karakter yazma (ı, ş, ğ...). Protokol yalnızca ASCII ister.
- `id` yazmak zorunlu değil; yazmazsan yanıttaki `id` 0 olur.
- Her komuta tam olarak bir `ack` gelir. Durumu değiştiren komutlardan sonra
  hemen ardından bir `state` gelir.

---

## 8. Sanal parçalarla oynamak

Simülasyon **çalışırken** parçalara tıklayarak onları kontrol edersin.

| Parça | Nasıl oynanır? | Kaynak |
|---|---|---|
| DHT22 (sıcaklık) | Sensöre tıkla, açılan küçük pencerede sıcaklık kaydırıcısını oynat (nem kullanılmaz), "Hide" ile kapat. | Wokwi belgesi |
| PIR (hareket) | Sensöre tıkla, **"Simulate Motion"** düğmesine bas. Çıkış 5 saniye HIGH kalır (`delayTime` ayarı), sonra LOW olur. | Wokwi belgesi |
| Potansiyometre | Pota tıkla, sonra klavyeyle çevir: **Sol/Sağ ok** = ince ayar, **Page Up/Page Down** = büyük adım, **Home/End** = 0 / 1023. Fareyle sürükleyerek çevirmek de genelde çalışır **(doğrula)**. | Wokwi belgesi |
| Işık sensörü (LDR modülü) | Sensöre tıkla, "lux" (aydınlık) kaydırıcısını oynat **(doğrula: belgede yalnızca otomasyon yolu yazıyor, örnek projeler kaydırıcı kullanıyor)**. | Wokwi örnek projesi |
| Buton | Fareyle tıkla; **basılı tutarsan** basılı kalır. | Wokwi belgesi |
| RFID okuyucu | Tıklayınca "Tap" (kartı okut) düğmesi çıkar. Ama `uno_wokwi` ortamında RFID kapalı olduğu için **olay üretmez** (Bölüm 9). | Wokwi belgesi |
| LCD, şerit LED, LED'ler | Bunlarla oynanmaz; komut gönderince ne yaptıklarını izlersin. | |

**Buton "titreşimi" (bounce):** Wokwi butonları gerçek butonlar gibi basılınca
birkaç milisaniye "titrer" (çok hızlı açılıp kapanır). Kodumuzdaki debounce
(titreşim süzme) bu yüzden simülasyonda da gerçekten işe yarıyor; tek basışta
tek olay gelmeli.

---

## 9. Yerine geçen parçalar

Gerçek devredeki her parça Wokwi'de yok. Olmayanların yerine aynı **pine** aynı
**türde sinyal** veren başka bir parça koyduk. Pin planı gerçek devreyle
birebir aynı.

### UNO (Düğüm A)

| Gerçek parça | Pin | Wokwi'de ne var? | Fark / not |
|---|---|---|---|
| DHT11 sıcaklık | D2 | `wokwi-dht22` | Wokwi'de DHT11 yok. Bu yüzden `uno_wokwi` ortamı DHT22'ye göre derlenir. DHT22 ondalıklı ve daha geniş aralıkta ölçer; gerçek DHT11 yalnızca 0-50 °C ölçer. |
| HC-SR04 mesafe | D3 (Trig), D5 (Echo) | `wokwi-hc-sr04` | Sensöre tıklayıp mesafe kaydırıcısını 25 cm altına çek: "çok yakın" alarmı başlar. |
| Sustur butonu | D6 | `wokwi-pushbutton` | Alarm sırasında bas: buzzer susar. |
| HC-SR501 PIR | A1 | `wokwi-pir-motion-sensor` | Aynı mantık (hareket = HIGH). Gerçek sensörün süre ve hassasiyet ayarı üstündeki küçük vidalarladır. |
| Buzzer | D4 | `wokwi-buzzer` **+ kırmızı "ALARM" LED'i (220 Ω ile)** | Wokwi belgesi buzzer'ı `tone()` ile çalıştırıyor. Bizim kod da `tone()` kullanıyor, bu yüzden simülasyonda ses duyulabilir **(doğrula)**. Alarm ritmini görmek için aynı pine bir LED ekledik. **Gerçek devrede bu LED yok.** |
| Kapı/pencere butonu | D7 | `wokwi-pushbutton` | Aynı. Ayarımızda (`KAPI_BASILIYKEN_ACIK 1`) **basılı = kapı açık**. Kapıyı açık tutmak için butonu basılı tut. |
| WS2812B şerit LED | D8 | `wokwi-neopixel` (tek piksel) | Wokwi tek bir piksel gösterir (gerçek şeritte 30 LED var, kod hepsini aynı renge boyar). Simülasyonda UNO'nun 5V'undan beslendi; **gerçek devrede şerit HARİCİ 5V'tan beslenir**, GND'ler ortak olur, DIN'e 330–470 Ω direnç konur. |
| RC522 RFID | D9-D13 | `board-mfrc522` (bağlı) | Wokwi'de bu okuyucu varmış, pin planına göre bağladık. Ama `uno_wokwi` ortamı RFID kapalı derlendiği için kart okutmak `rfid` olayı **üretmez**. RFID'yi simülasyonda denemek için bu ortamın RFID açık derlenmesi gerekir **(doğrula)**. 3.3V'tan beslenir! |
| MQ-5 gaz sensörü | A0 | **Potansiyometre** | Wokwi'de bir gaz sensörü parçası var, ama "ppm" (gaz yoğunluğu) değerinin analog okumaya nasıl dönüştüğü belgelerde yazmıyor. Pot ile ham değeri (0-1023) doğrudan seçebiliyorsun, eşik (varsayılan 400) denemesi çok kolay. Başlangıç: 100 (güvenli). |
| LDR + 10K gerilim bölücü | A2 | `wokwi-photoresistor-sensor` | Bu modülün içinde de bir LDR ve 10K direnç var. **Fakat** Wokwi belgesine göre bu modülde ışık arttıkça okunan değer **azalır**. Gerçek devremizde (5V-LDR-A2-10K-GND bağlantısı) ise ışık arttıkça değer **artar**; `config.h`'deki varsayılan `LDR_TERS 0` buna göredir. Bu yüzden `uno_wokwi` ortamı zaten `-D LDR_TERS=1` ile derlenir (`platformio.ini`'de hazır); kod okunan değeri ters çevirir ve simülasyonda `light` değeri doğru yönde çıkar: aydınlattıkça artar. |
| 16x2 LCD (I2C) | A4 (SDA), A5 (SCL) | `wokwi-lcd1602`, I2C modunda, adres 0x27 | Aynı. Gerçek LCD'nin adresi 0x3F çıkarsa `config.h`'deki `LCD_ADRES` değiştirilir; simülasyon 0x27'de. |

## 10. Deneme senaryoları (adım adım)

Önce simülasyonu başlat ve seri monitörü aç (Bölüm 7).

### Şerit LED

| Ne yapıyorsun | Ne görmelisin |
|---|---|
| `{"cmd":"light","level":30}` | Şerit (tek piksel) sönük beyaz yanar. `ack` + `state` (`"lamp":30`). |
| `{"cmd":"light","on":false}` sonra `{"cmd":"light","on":true}` | Söner, sonra son parlaklıkla (30) tekrar yanar. |
| `{"cmd":"rgb","r":255,"g":0,"b":0}` | Kırmızı yanar. Sonra `"g":255` ile sarıyı dene. |
| `{"cmd":"all_off"}` | Şerit söner. |
| `{"cmd":"light","level":150}` | `{"type":"ack","id":0,"ok":false,"err":"bad_arg"}` (aralık dışı) |
| `merhaba` (JSON olmayan metin) | `err":"parse"` |

### UNO (Düğüm A)

> **Isınma süresi:** Kart açıldıktan sonraki ilk **60 saniye** `state` içinde
> `"warming":true` görürsün. Bu sürede **hareket olayları ve gaz/yangın
> alarmları üretilmez** (gerçek MQ-5 ve PIR'ın ısınmasını beklemek için). Su
> alarmı bu süreden etkilenmez. Gaz ve hareket denemelerinden önce
> `"warming":false` olmasını bekle. Simülasyon gerçek zamandan yavaş
> çalışıyorsa bu süre de uzun gelir.

| Ne yapıyorsun | Ne görmelisin |
|---|---|
| Açılış | `{"type":"hello","node":"A",...}`, sonra her 2 saniyede bir `state`. LCD'de durum ekranı. |
| (Isınma bittikten sonra) Gaz potunu 400'ün üstüne çevir | `gas` alarmı, LED hızlı (200/200 ms) yanıp söner, LCD'de `!! GAZ KACAGI !!`. |
| `{"cmd":"silence"}` | Buzzer/LED susar, `"silenced":true`. Varsayılan susturma 5 dakika. |
| Gaz yüksekken DHT22'ye tıklayıp sıcaklığı 45 °C veya üstüne çek | `fire` alarmı. `alarms` içinde yalnızca `"fire"` görünür. LCD'de `!! YANGIN !!`. |
| PIR'a tıkla > "Simulate Motion" | `{"type":"event","name":"motion","on":true}`, birkaç saniye sonra `on:false`. |
| `{"cmd":"arm","on":true}` sonra PIR'ı tetikle | Ek olarak `{"type":"event","name":"intrusion","src":"motion"}` |
| KAPI butonunu basılı tut, sonra bırak | `door` olayı `open:true`, sonra `open:false`. Güvenlik modu açıksa `intrusion` (`src:"door"`). |
| `{"cmd":"lcd","l1":"Merhaba","l2":"Wokwi","sec":5}` | LCD'de 5 saniye bu yazı, sonra durum ekranı. |
| `{"cmd":"siren","on":true}` | ALARM LED'i sürekli yanar. `{"cmd":"silence"}` ya da `"on":false` ile kapanır. |
| `{"cmd":"config","gas":300}` | Gaz eşiği geçici olarak 300 olur (kart yeniden başlayınca 400'e döner). |

---

## 11. Sınırlamalar: simülasyon gerçek değildir

- **Kalibrasyon:** Potansiyometreler istediğin değeri verir. Gerçek MQ-5 ve
  ışık sensörlerinin değerleri ortama, sensöre ve kabloya göre değişir. Gerçek
  donanımda eşikleri (gaz 400) **mutlaka yeniden ölçüp
  ayarlaman** gerekecek (`config.h` ve `config` komutu).
- **MQ-5 ısınması** simülasyonda yok; gerçekte sensör bir süre ısınmadan doğru
  ölçmez. Kodumuz yine de 60 saniye bekler.
- **Elektrik hesaplanmaz:** Wokwi belgelerine göre analog devre benzetimi çok
  basittir. Akım, güç yetmezliği, ısınma, gerilim düşümü simüle edilmez.
  Şerit LED'in **harici 5V** ile beslenmesi gerektiği,
  direncin ve kondansatörün görevi simülasyonda görünmez. Gerçek devrede bunlara
  uymazsan kart kendini yeniden başlatabilir ya da parça zarar görebilir.
- **DHT22 ≠ DHT11:** Simülasyondaki sensör farklı model. Gerçek DHT11 tam sayı
  ve yalnızca 0-50 °C ölçer.
- **Şerit LED:** Wokwi yalnızca tek piksel çizer; 30 LED'lik şeridin akım çekişi görülmez.
- **Buzzer sesi:** Aktif buzzer simülasyonda ses vermeyebilir (Bölüm 9); ALARM
  LED'ine bak.
- **RFID** simülasyonda kapalı (`uno_wokwi`).
- **Hız:** Simülasyon bazen gerçek zamandan yavaş çalışabilir; süreler (60 sn
  ısınma, 5 dk susturma) "simülasyon zamanı"na göre işler.
---

## 12. İsteğe bağlı: Python köprüsünü simülasyona bağlamak

`wokwi.toml` dosyalarındaki `rfc2217ServerPort` sayesinde simülasyondaki kart
bilgisayarda şu adresten ulaşılabilir:

| Kart | Adres |
|---|---|
| UNO (Düğüm A) | `rfc2217://localhost:4001` |

**Kısa cevap: köprü şu an bu adreslere bağlanamaz.** Nedeni şu: Köprü portu
`kopru/akilli_ev/tasima.py` içindeki `SeriTasima.ac()` fonksiyonunda
`serial.Serial(port=...)` ile açıyor. Bu sınıf yalnızca `COM5` gibi gerçek port
adlarını tanır; `rfc2217://...` yazınca adresi bir dosya yolu sanır ve "could not
open port" hatası verir (denendi). `--uno rfc2217://localhost:4001` gibi bir
deneme bu yüzden çalışmaz.

Python'un `pyserial` kütüphanesinde bu tür adresleri açabilen ayrı bir fonksiyon
var: `serial.serial_for_url(...)`. Bu fonksiyon hem `COM5`'i hem
`rfc2217://...` adreslerini açabilir. Köprüyü buna geçirmek ve testleri uydurmak
bir alıştırma olarak bırakıldı: **REHBER.md, Bölüm 9, Alıştırma 7**. O değişiklik
yapılırsa laptop tarafının tamamını donanım olmadan, gerçek firmware'le
deneyebilirsin. Bu durumda da aynı anda yalnızca bir program bir adrese bağlansın
(örneğin seri monitör açıkken köprüyü bağlama).

Şimdilik laptop tarafını donanımsız denemenin yolu köprünün kendi Python
simülatörüdür: `kopru` klasöründe `.venv\Scripts\python.exe -m akilli_ev --sim`.

---

## 13. Sorun giderme

| Belirti | Olası neden ve çözüm |
|---|---|
| Wokwi "firmware bulunamadı" gibi bir hata veriyor | Önce derlemedin ya da yanlış ortamı derledin. `uno_wokwi` ortamını derle (Bölüm 5). Doğru klasörde olduğundan emin ol. |
| Kodu değiştirdim ama simülasyonda eski davranış var | Yeniden derle. Wokwi yeni `.hex`'i kendisi yükler; olmazsa simülasyonu durdurup yeniden başlat. |
| Lisans hatası | 30 günlük lisansın dolmuş olabilir: `F1` > `Wokwi: Request a new License`. |
| Komut yazıyorum, `ack` gelmiyor | Satır sonu sorunu. Ctrl+J dene ya da Bölüm 7 Yol B'yi kullan. |
| `err":"parse"` geliyor | JSON bozuk: tırnaklar düz `"` mi, süslü parantezler kapalı mı, Türkçe karakter var mı? |
| Gaz/hareket denemesine kart tepki vermiyor | Isınma süresi (60 sn) bitmemiş olabilir: `state` içinde `"warming"` alanına bak. |
| `light` değeri ters (aydınlattıkça düşüyor) | Normalde olmamalı: `uno_wokwi` ortamı `-D LDR_TERS=1` ile derlenir ve değer doğru yönde çıkar (Bölüm 9). Olursa büyük ihtimalle yanlış ortamı çalıştırıyorsun: `wokwi.toml`'daki yol `uno_wokwi` mi (bir test env'ine çevirip geri almayı unutmuş olabilirsin), en son `uno_wokwi`'yi derledin mi? `platformio.ini`'de `-D LDR_TERS=1` satırının silinmediğini de kontrol et. (Bilerek `test_ldr`'yi simüle ediyorsan ters çıkması normaldir: o env bu bayrak olmadan, gerçek devreye göre derlenir.) |
| Simülasyon duruyor / yavaşlıyor | Simülasyon sekmesi görünür olmalı. Çok fazla program açıksa kapat. |
| `pio device monitor -p rfc2217://...` bağlanamıyor | Simülasyon çalışıyor mu? Port numarası doğru mu (UNO 4001)? Başka bir program aynı porta bağlı mı? |
| diagram.json'u değiştirdim, simülasyon açılmıyor | JSON bozulmuş olabilir (eksik virgül, fazladan virgül, yorum satırı). Dosyayı VS Code'da açınca kırmızı altı çizili yerlere bak. |

---

## 14. Bu dosyada kullanılan resmi kaynaklar

- Wokwi belgeleri: https://docs.wokwi.com (proje ayarı `wokwi.toml`,
  `diagram.json` biçimi, seri monitör, her parçanın "Reference" sayfası)
- VS Code eklentisi: https://docs.wokwi.com/vscode/getting-started
- PlatformIO seri monitör (`rfc2217://` desteği):
  https://docs.platformio.org/en/latest/core/userguide/device/cmd_monitor.html
