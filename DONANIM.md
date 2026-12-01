# Donanım Kurulum Rehberi — Malzemeler Gelince Sırayla Yapılacaklar

Bu belge, **Modül 2: Akıllı Ev ve IoT Kontrol** için malzemeler eline geçtiği gün
açıp **baştan sona sırayla** uygulaman için yazıldı. Hiç elektronik bilmediğini
varsayar. Kodlar zaten yazıldı. Senin işin parçaları doğru bağlamak, her birini
kendi test programıyla denemek, sensörleri ayarlamak (kalibrasyon) ve en sonda
UNO'yu laptopla birlikte çalıştırmak.

> **Sürüm notu (sadeleştirme):** Bu rehber, elimizdeki malzemeye göre yeniden düzenlendi.
> **Tek kart: Arduino UNO.** NANO, röle, fan, perde (step motor), servo kilit, 5 mm RGB LED,
> butonlar, dokunmatik sensör ve potansiyometre **yoktur / kurulmayacaktır**. Işık ve renk için
> **WS2812B şerit LED** (D8) kullanılır. Gaz sensörü **MQ-5**'tir. Şerit hem beyaz ışığı hem rengi verir.
> Pin planı, donanım ekibinin Arduino kodundaki bağlantılara göre güncellendi (buzzer D4, HC-SR04 D3/D5,
> sustur butonu D6, PIR A1). **Nem ölçülmez**, DHT11'den yalnızca sıcaklık okunur.

**Nasıl kullanılır?**

- Her satırın başındaki `[ ]` bir onay kutusudur. Bir işi bitirince bu dosyada
  `[ ]` yazan yeri `[x]` yap. VS Code'da Markdown önizlemesinde (`Ctrl+Shift+V`)
  kutular işaretli görünür. Böylece nerede kaldığını hep bilirsin.
- Bölümleri **sırayla** yap. Her adım bir öncekinin çalıştığını varsayar.
- Bir adım çalışmazsa bir sonrakine geçme. O adımın **"(d) Çalışmazsa"**
  listesine bak.
- Pin numaraları UNO'nun `include/config.h` dosyasıyla **birebir aynıdır**.
  Hepsi tek tabloda: [Ek A](#ek-a-tek-bakışta-pin-tablosu).

**İlgili dosyalar:**

| Dosya | Ne zaman bakarsın |
|---|---|
| `uno-dugum-a/README.md` | UNO programının ayrıntıları, alarm kuralları, sorun giderme |
| `uno-dugum-a/include/config.h` | Pinler ve ayarlar (kalibrasyonda değiştireceğin sayılar burada) |
| `kopru/README.md` | Laptoptaki Python köprüsü |
| `PROTOKOL.md` | Laptop ile UNO arasındaki mesaj kuralları |
| `WOKWI.md` | Donanım gelmeden önce bilgisayarda simülasyonla prova |

---

## İçindekiler

0. [Başlamadan önce: temel kavramlar](#0-başlamadan-önce-temel-kavramlar)
1. [Malzeme kontrol listesi](#1-malzeme-kontrol-listesi)
2. [Güvenlik kuralları](#2-güvenlik-kuralları)
3. [Hazırlık: sürücü, kartı tanıtma, ilk yükleme](#3-hazırlık-sürücü-kartı-tanıtma-ilk-yükleme)
4. [Adım adım kurulum](#4-adım-adım-kurulum)
5. [Kalibrasyon](#5-kalibrasyon)
6. [Birleştirme ve uçtan uca test](#6-birleştirme-ve-uçtan-uca-test)
7. [Maket kutuya yerleştirme ve sunum günü](#7-maket-kutuya-yerleştirme-ve-sunum-günü)
8. [Bilinen sınırlamalar](#8-bilinen-sınırlamalar)
- [Ek A: Tek bakışta pin tablosu](#ek-a-tek-bakışta-pin-tablosu)
- [Ek B: Kalibrasyon defteri](#ek-b-kalibrasyon-defteri)

---

## 0. Başlamadan önce: temel kavramlar

Bu belgede sık geçen kelimeler:

| Kavram | Kısaca |
|---|---|
| **Breadboard** | Lehim yapmadan devre kurduğun delikli plastik tahta. Deliklerin altında metal şeritler vardır. Aynı şeride takılan bacaklar birbirine bağlanmış olur. |
| **Ray (rail)** | Breadboard'un kenarlarındaki uzun **+** (kırmızı çizgi) ve **−** (mavi çizgi) sıraları. Bir ray boydan boya tek bir iletkendir. 5V'u ve GND'yi bütün parçalara buradan dağıtırız. |
| **Jumper kablo** | Ucu iğneli (erkek) ya da delikli (dişi) bağlantı kablosu. "Erkek-dişi" demek, bir ucu iğne, öbür ucu delik demektir. |
| **5V / VCC / "+"** | Besleme gerilimi. Parçanın "yemeği". |
| **GND / "−"** | Toprak, 0 volt. Elektriğin geri döndüğü yol. Her devrede vardır. |
| **Ortak GND** | Birden fazla güç kaynağı kullanıyorsan (USB + harici adaptör) bütün GND'ler birbirine bağlanır. Yoksa sinyallerin "0 volt"u farklı yerlerde olur ve parçalar sinyali yanlış anlar. **Yalnızca GND'ler birleşir. + uçlar ASLA birleşmez.** |
| **Polarite (kutup)** | Bazı parçaların hangi bacağının + olduğu önemlidir. LED, elektrolitik kondansatör ve buzzer bunlardandır. Ters takarsan parça çalışmaz ya da yanar. Direnç, buton ve LDR'nin yönü yoktur. |
| **Anot / katot** | Diyot ve LED'de anot = + bacak, katot = − bacak. |
| **Kısa devre** | 5V'un dirençsiz, doğrudan GND'ye değmesi. Kablolar ısınır, kart ya da USB portu zarar görebilir. |
| **Pin** | Kartın kenarındaki bağlantı noktası. `D7` dijital pin 7, `A0` analog pin 0 demektir. |
| **Env (ortam)** | `platformio.ini` içindeki bir "derleme tarifi". `test_serit` gibi her test ayrı bir env'dir, `uno` ise ana programdır. Karta aynı anda yalnızca **bir** program yüklenir. |
| **Serial Monitor** | Kartın USB üzerinden yazdığı yazıları gördüğün ve karta yazı gönderdiğin pencere. Hız 115200 baud olmalı. |
| **Multimetre** | Gerilim ölçen, kısa devreyi "bip" sesiyle bulan ölçü aleti. Çok önerilir. |

### Breadboard'un içi nasıl bağlı?

```
        1   2   3   4   5   6   7  ...  (numaralı sütunlar)
 (+)    o---o---o---o---o---o---o---   <- kırmızı ray: boydan boya TEK iletken
 (-)    o---o---o---o---o---o---o---   <- mavi ray:   boydan boya TEK iletken

  a     o   o   o   o   o   o   o
  b     o   o   o   o   o   o   o      Aynı numaralı sütundaki a-b-c-d-e
  c     o   o   o   o   o   o   o      beşlisi birbirine bağlı (dikey).
  d     o   o   o   o   o   o   o      Sütun 1 ile sütun 2 birbirine BAĞLI DEĞİL.
  e     o   o   o   o   o   o   o
       ======== orta oluk: iki yarı arasında bağlantı YOK ========
  f     o   o   o   o   o   o   o      f-g-h-i-j beşlisi de kendi içinde bağlı.
  ...
```

> **Dikkat 1:** Bazı uzun breadboard'larda raylar **ortadan ikiye bölünmüştür**.
> Kırmızı/mavi çizgide bir boşluk görürsen iki yarıyı kısa bir kabloyla birleştir.
> Emin değilsen multimetrenin "bip" (süreklilik) ayarıyla rayın iki ucunu ölç.
>
> **Dikkat 2:** Çok bacaklı parçaları (örn. LCD adaptörü, modüller) **orta oluğun iki yanına**
> gelecek şekilde takarsan karşılıklı pinler birbirinden ayrı sütunlara düşer; bir yarıya
> takarsan aynı sütuna düşüp kısa devre olabilir. Modüllerin bacak yönüne dikkat et.

### Kablo rengi kuralı (önerilir)

Projenin **tek** renk kuralı budur; WOKWI.md'deki sanal devre şemaları da aynı kurala uyar.

| Renk | Anlamı |
|---|---|
| Kırmızı | Arduino'nun 5V'u |
| Turuncu | **Harici** 5V adaptör hattı. Arduino 5V'uyla karışmasın diye farklı renk. |
| Beyaz | 3.3V besleme. Projede yalnızca RC522 RFID'nin besleme kablosu (Adım A12). 5V ile karışırsa RC522 bozulur; bu yüzden kendine ait bir rengi var. |
| Siyah / kahverengi | GND |
| Diğer renkler (sarı, yeşil, mavi, mor, gri...) | Sinyal kabloları |

Elindeki kablo setinde bu renklerden biri yoksa başka bir renk seçebilirsin; önemli olan
**bir rengi tek bir anlama ayırmak** ve onu baştan sona değiştirmemek. Bu kural yalnızca
**senin taktığın** jumper kablolar içindir. Bazı parçaların kablosu fabrikadan renkli gelir:
Bazı modüllerin (ör. şerit LED'in) kendi kablosu farklı renk olabilir (Adım A11). Onu harici
5V sanma; parçanın kendi tablosuna bak.

---

## 1. Malzeme kontrol listesi

Paket gelince her şeyi masaya dök ve tek tek işaretle. Eksik varsa kurulumdan
önce tamamla.

### 1.1 Zorunlu — Arduino UNO, sensörler, yerel alarm ve şerit LED

- [ ] Arduino UNO × 1
- [ ] UNO için **USB A-B** kablo × 1 (kare uçlu, "yazıcı kablosu")
- [ ] DHT11 sensörü × 1 (D2, yalnızca sıcaklık okunur). Modül değil de 4 bacaklı çıplak sensörse ek olarak **10 kΩ** × 1.
- [ ] HC-SR501 PIR hareket sensörü × 1 (A1)
- [ ] HC-SR04 ultrasonik mesafe sensörü × 1 (Trig D3, Echo D5)
- [ ] Buzzer × 1 (D4). `tone()` ile çalındığı için aktif de pasif de olur, açıklaması Adım A1'de.
- [ ] Alarm susturma butonu × 1 (D6, öbür bacak GND)
- [ ] 12×12 mm push buton × 1 (kapı/pencere, D7)
- [ ] MQ-5 gaz sensörü modülü × 1 (A0). LPG/doğal gaza duyarlıdır.
- [ ] LDR (ışığa duyarlı direnç) × 1 + **10 kΩ** direnç × 1 (A2)
- [ ] WS2812B adreslenebilir RGB şerit LED × 1 (D8). Kodda **30 LED** varsayılır (`SERIT_LED_SAYISI`); 5V sürümü olmalı.
- [ ] **1000 µF / 10V+** elektrolitik kondansatör × 1 (şeridin besleme uçlarına) ve **330–470 Ω** direnç × 1 (D8 ile şeridin DIN ucu arası)
- [ ] 16×2 LCD × 1 + I2C adaptör kartı × 1 (A4, A5). Adaptör LCD'ye **lehimli değilse** 16 pinin lehimlenmesi gerekir; lehim bilmiyorsan lehimli olanı al ya da laboratuvardan yardım iste.

### 1.2 Modül 5'e (Güvenlik) ait, ama aynı UNO'ya takılan parça

Bu parçanın **sürücüsü** (okuma kodu) bizim UNO programında
hazır. "Bu kart ev halkından mı, kapıyı açayım mı?" kararını ise Modül 5 verir.
Kim alacak, kart numaraları (UID) kime verilecek,
bunları **takım arkadaşınla konuş**.

- [ ] RC522 RFID okuyucu × 1 + kart/anahtarlık (en az 2 tane: biri "ev halkı", biri "yabancı" denemesi için) (D9–D13, **3.3V**). RC522'nin pin başlıkları çoğunlukla **lehimsiz** gelir.
- [ ] Koordinasyon: Modül 5 sorumlusuyla parçaların kimde olduğu ve maket kapı tasarımı konuşuldu.

### 1.3 Raporda yazmayan ama MUTLAKA gereken sarf malzemeleri ve araçlar

- [ ] Breadboard × 1–2 (tam boy, 830 delik)
- [ ] Erkek-erkek jumper kablo, yaklaşık 40 adet (breadboard içi bağlantılar)
- [ ] Erkek-dişi jumper kablo, yaklaşık 30 adet (modüllerin iğneli pinlerinden breadboard'a ya da karta)
- [ ] Dişi-dişi jumper kablo, birkaç adet (isteğe bağlı)
- [ ] Direnç takımı. En azından: 330 Ω × 2, 470 Ω × 1, 1 kΩ × 2, 10 kΩ × 2 (yedekli). Karışık bir set almak en kolayı.
- [ ] **Harici 5V güç kaynağı, en az 2A** (yalnızca şerit LED için) + onu breadboard'a bağlamak için **DC dişi jak – klemens adaptörü** (adaptörün yuvarlak fişini iki vidalı uca çevirir).
  - Breadboard güç modülü (MB102 gibi) kullanacaksan: yuvarlak girişi genelde **6,5–12V** ister; 5V adaptör takarsan çıkış 5V'un altına düşer ve akımı sınırlıdır. Önerimiz: **5V 2A adaptör + jak-klemens adaptörü**.
- [ ] Multimetre (çok önerilir: kısa devre kontrolü, direnç ve gerilim ölçümü)
- [ ] Küçük düz/yıldız tornavida (PIR potları, LCD kontrast vidası için)
- [ ] Laptopta **bir boş USB portu** (UNO tarafı yaklaşık 350 mA'e kadar çekebilir).
- [ ] Bant, kâğıt etiket, kablo bağı (kabloları etiketlemek için)
- [ ] Deneme malzemesi: çakmak (yalnızca **yakmadan** gaz denemesi için)

### 1.4 İsteğe bağlı / önerilen ekler (takım raporundaki öneriler)

- [ ] Reed switch + mıknatıs (buton yerine gerçek kapı sensörü; Adım A2'de anlatıldı)
- [ ] Yedek BC547 + 1 kΩ: buzzer'ı transistörle sürmek gerekirse (Adım A1)
- [ ] Perfboard (delikli pertinaks): sunumdan önce breadboard devresini kalıcı hâle getirmek için (lehim gerekir)
- [ ] Alev sensörü: pin planında yeri yok, kod desteği yok (Bölüm 8)

### 1.5 Raporda olup pin planında yeri olmayan parçalar

Bunlar şimdilik **kurulmayacak**. Neden ve seçenekler [Bölüm 8](#8-bilinen-sınırlamalar)'de.

- [ ] Kırmızı LED (alarm göstergesi) ve 5 mm RGB LED: pin planında yeri yok (şerit LED aynı işi görür). Seçenekler Bölüm 8'de.
- [ ] LM35DZ sıcaklık sensörü: pin planında yeri yok.
- [ ] İvmeölçer (modeli belirsiz): hangi modül kullanacak, takımla netleştir.
- [ ] Maket kutular (Bölüm 7)

### 1.6 Laptop tarafı (diğer modüllerin işi, bilgi için)

- [ ] Laptop (Python köprüsü burada çalışır; şarj aleti de yanında olsun)
- [ ] Mikrofon ve hoparlör: sesli asistan modülüne aittir, Arduino'lara **bağlanmaz**.

---

## 2. Güvenlik kuralları

Bunları ilk gün bir kez oku, her kurulum öncesinde göz gezdir.

- [ ] **220V (şebeke elektriği) bu projede YOK.**
- [ ] **Kablo değiştirmeden önce** UNO'nun USB kablosunu ve harici 5V adaptörünü çıkar. Elektrik varken kablo takarken yanlış deliğe bir an değmek bile kısa devre yapabilir.
- [ ] **Kısa devre kontrolü:** Her yeni bağlantıdan sonra, güç vermeden önce multimetreyi "bip" (süreklilik) ayarına al. 5V rayı ile GND rayı arasını ölç. **Bip ÇALMAMALI.** Çalıyorsa bir yerde 5V GND'ye değiyor; bulmadan güç verme.
- [ ] **Yönü olan parçalar:** LED (uzun bacak +), elektrolitik kondansatör (çizgili taraf −, uzun bacak +), buzzer (+ işaretli/uzun bacak). Elektrolitik kondansatör ters takılırsa şişebilir, patlayabilir.
- [ ] **Şerit LED güvenliği:** Önce şeridin GND'sini (adaptörün GND'si UNO GND'siyle ortak), **en son** +5V'u bağla. D8 ile DIN arasına 330–470 Ω direnç, besleme uçlarına 1000 µF kondansatör koy. Adaptör takılıyken DIN'i sökme-takma.
- [ ] **RC522 RFID yalnızca 3.3V ile beslenir.** UNO'nun **3.3V** pinine bağla, 5V'a bağlarsan bozulur.
- [ ] **Şeridi Arduino'nun 5V pininden besleme.** 30 LED tam beyazda 1,8 A çekebilir (kodda `SERIT_MAX_PARLAKLIK` bunu yaklaşık yarıya indirir); USB bunu veremez, kart kendiliğinden yeniden başlar ve laptopla bağlantı kopar. Şerit harici 5V adaptörden beslenir.
- [ ] **Harici 5V'un + ucunu Arduino'nun 5V pinine bağlama.** İki kaynağın + uçları birleşirse birbirine akım basabilir. **Yalnızca GND'ler birleştirilir (ortak GND).**
- [ ] **Bir Arduino pininden en fazla ~20 mA çek.** (Mutlak sınır 40 mA ama orada çalışma.) Buzzer için Adım A1'deki nota bak.
- [ ] **D0 ve D1'e hiçbir şey bağlama.** Bu iki pin USB haberleşmesi içindir; bir şey takılıysa program yüklenmez.
- [ ] **MQ-5 ısınır.** İçinde ısıtıcı var; çalışırken üstüne dokunma. Karton ya da plastiğe doğrudan yaslama, etrafında hava boşluğu bırak.
- [ ] **Gaz denemesi:** Çakmağın gazını **yakmadan** 1-2 saniye sensöre yaklaştır. **Asla ateşle deneme.** Sonra odayı havalandır. MQ-5 sertifikalı bir gaz alarm cihazı **değildir**.
- [ ] Bir parça **aşırı ısınırsa, koku ya da duman çıkarsa** hemen USB'yi ve adaptörü çek. Sonra bağlantıları kontrol et.

---

## 3. Hazırlık: sürücü, kartı tanıtma, ilk yükleme

### 3.1 Yazılım

- [ ] VS Code'a **PlatformIO IDE** eklentisi kurulu. (Ya da yalnızca komut satırı: PlatformIO bu bilgisayarda zaten kurulu, yolu aşağıda.)
- [ ] Python köprüsünün sanal ortamı hazır: `kopru\.venv\` klasörü var. (Yoksa `kopru/README.md` bölüm 6.)

Bu belgedeki komutlar **PowerShell** içindir. Her yeni PowerShell penceresinde
önce şu iki satırı yaz:

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot
$pio = "C:\Users\reybe\.platformio\penv\Scripts\pio.exe"
```

`$pio` bir PowerShell **değişkenidir**: uzun yolu her seferinde yazmamak için
kısa bir ad verdik. Değişken yalnızca o pencere açıkken yaşar. Kullanırken başına
`&` koyarsın (`& $pio ...`), bu PowerShell'e "bu yoldaki programı çalıştır" der.

### 3.2 USB sürücüsü (CH340)

Ucuz klon UNO kartlarında USB çipi genelde **CH340**'tır. Windows 10/11 bunun
sürücüsünü çoğunlukla kendisi kurar.

- [ ] Kartı USB ile tak. **Aygıt Yöneticisi**'ni aç (Başlat menüsüne sağ tık → Aygıt Yöneticisi) → **Bağlantı noktaları (COM ve LPT)**. Orada `USB-SERIAL CH340 (COM5)` gibi bir satır görmelisin. Orijinal UNO ise `Arduino Uno (COM3)` yazar.
- [ ] Görünmüyorsa, "Diğer aygıtlar" altında sarı ünlemli `USB2.0-Serial` varsa sürücü eksiktir. Sürücüyü yalnızca CH340 çipinin üreticisi **WCH**'nin resmi sitesinden indir (`CH341SER` adlı kurulum). Kurduktan sonra kartı çıkarıp tekrar tak.
- [ ] Hiçbir şey görünmüyorsa (ne COM ne bilinmeyen aygıt): kablo büyük ihtimalle **yalnızca şarj kablosu**. Başka bir kablo dene.

### 3.3 Kartı tanıtma: hangi kart hangi COM portunda?

- [ ] **UNO'yu tak**, COM numarasını not et. Komut satırından da bakabilirsin:

  ```powershell
  & $pio device list
  ```

- [ ] Not al: UNO = `COM__` (Windows aynı kartı aynı USB girişine takınca genelde aynı numarayı verir.)

> **Kural:** Parça testlerinde (Bölüm 4) laptopa başka Arduino takılı olmasın; PlatformIO yanlış karta yükleme yapmasın.

### 3.4 İlk yükleme: `test_blink` (kablo gerekmez)

Bu test "kart, kablo, sürücü ve yükleme çalışıyor mu?" sorusunun cevabıdır.

- [ ] UNO takılı. Yükle ve Serial Monitor'u aç:

  ```powershell
  & $pio run -d uno-dugum-a -e test_blink -t upload
  & $pio device monitor -d uno-dugum-a -e test_blink
  ```

  `-d uno-dugum-a` = "proje klasörü bu", `-e test_blink` = "bu env'i kullan",
  `-t upload` = "derle ve karta yükle". Monitörden çıkmak için `Ctrl+C`.
- [ ] Karttaki küçük **L** LED'i yanıp sönüyor. Monitörde `=== TEST: BLINK (kart calisiyor mu?) ===`, sonra `LED YANDI` / `LED SONDU` yazıyor.

**VS Code ile aynı iş:** `uno-dugum-a` klasörünü **tek başına**
aç (Dosya → Klasör Aç). Alttaki mavi çubukta env seçiciden `env:test_blink`'i
seç. **→ (Upload)** ile yükle, **fiş simgesi** ile Serial Monitor'u aç.

**Yükleme hataları:**

- [ ] `Access is denied` / `port busy`: Serial Monitor (ya da Python köprüsü) açık. Kapat, tekrar dene. Bir COM portunu aynı anda yalnızca **bir** program kullanabilir.
- [ ] Monitörde anlamsız karakterler: hız 115200 değil. (Komut satırında `-e` verdiğin için hız `platformio.ini`'den otomatik gelir.)

### 3.5 Bundan sonraki her adımın döngüsü

Bölüm 4'teki her parça için hep aynı döngüyü uygula:

1. USB'yi (ve takılıysa harici adaptörü) **çıkar**.
2. Adımın **(a) bağlantı tablosuna** göre kabloları tak.
3. Kontrol et: 5V–GND arası bip çalmıyor mu? Yönü olan parçalar doğru mu?
4. USB'yi tak. Adım istiyorsa harici adaptörü de tak.
5. Adımın **(b)** satırındaki test env'ini yükle, Serial Monitor'u aç.
6. **(c)**'deki gibi görüyor musun? Görmüyorsan **(d)** listesine bak.
7. Monitörü kapat (`Ctrl+C`). **Parçayı sökme**; bir sonraki parça onun yanına eklenir.

Test programları pinleri `config.h`'den okur. Yani test ile ana program **aynı
kablolamayı** kullanır. Testte çalışan bağlantıyı ana program için değiştirmen
gerekmez.

---

## 4. Adım adım kurulum

Sıra, `uno-dugum-a/README.md`'deki önerilen sırayla aynıdır: önce kolay parçalar (buzzer, buton),
sonra sensörler, en son LCD, şerit LED, RFID ve ana program.

### Bacakları tanıma (bütün adımlar için)

| Parça | Nasıl tanırsın? |
|---|---|
| **LED** | **Uzun bacak = + (anot)**, kısa bacak = − (katot). LED'in alt kenarında düzleştirilmiş taraf − bacaktır. Bacaklar kesilmişse bu düz kenara bak. |
| **WS2812B şerit** | Şeridin ucunda 3 pad/kablo vardır: **+5V, DIN (veri girişi), GND**. Oklar **DIN → DOUT** yönünü gösterir; veriyi **DIN** ucundan ver. |
| **Elektrolitik kondansatör** | Gövdedeki "−" işaretli **şerit = − bacak**. Uzun bacak +. |
| **Direnç** | Yönü yok. Renk kodu (4 bantlı, son bant altın): 220 Ω = kırmızı-kırmızı-kahverengi, 330 Ω = turuncu-turuncu-kahverengi, 1 kΩ = kahverengi-siyah-kırmızı, 10 kΩ = kahverengi-siyah-turuncu. 5 bantlı mavi dirençlerde: 220 Ω = kırmızı-kırmızı-siyah-siyah, 330 Ω = turuncu-turuncu-siyah-siyah, 1 kΩ = kahverengi-siyah-siyah-kahverengi, 10 kΩ = kahverengi-siyah-siyah-kırmızı (5. bant tolerans). **En garantisi multimetreyle ölçmek.** |
| **4 bacaklı push buton** | İçeride bacaklar ikişer ikişer bağlıdır. **Çapraz köşedeki iki bacağı** kullanırsan hep doğru olur. |
| **Modüller** (sensör kartları) | Pin adları kartın üstünde yazar (VCC/+, GND/−, OUT/S/AO...). **Sıra modelden modele değişir, hep yazıya bak.** |

---

### 4.1 UNO breadboard'unu hazırla

UNO kendi tahtasının yanında durur. Sensörlerin hepsi 5V ve GND ister, ama UNO'da
yalnızca **bir** tane 5V pini var. Bu yüzden 5V ve GND'yi breadboard raylarına
taşıyıp sensörleri raydan besleriz.

```
 ┌────────────── BREADBOARD 2 (UNO sensörleri) ──────────────┐
 │ (+) ÜST ray = UNO 5V     <- UNO "5V" pini (kırmızı)        │
 │ (-) ÜST ray = GND        <- UNO "GND" pini (siyah)         │
 │      sensör modülleri, buzzer, LDR, butonlar, LCD          │
 │ (+) ALT ray = HARİCİ 5V  <- yalnızca şerit LED (turuncu)   │
 │ (-) ALT ray = GND        <- harici adaptörün GND'si        │
 └────────────────────────────────────────────────────────────┘
   ALT (-) ile ÜST (-) birleşir (ortak GND). + raylar birleşmez.
   RC522 için 3.3V raya değil, doğrudan UNO'nun "3.3V" pinine.
```

- [ ] UNO `5V` → üst + ray. UNO `GND` → üst − ray.
- [ ] Bip testi: üst + ile üst − arası bip **çalmıyor**.
- [ ] (Şerit adımına gelince) Harici 5V adaptörün + ucunu ALT + raya, − ucunu ALT − raya bağla. ALT −'yi ÜST −'ye bağla (ortak GND).

> UNO'nun 5V hattından bütün sensörler birlikte yaklaşık **300–350 mA** çeker.
> En büyük tüketici ~150 mA ile MQ-5'in ısıtıcısıdır. Bu, USB'nin 500 mA sınırının
> altında kalır. Şerit LED bu yüzden UNO'ya değil harici kaynağa bağlanır.

---

### Adım A1 — Buzzer → D4

**Aktif mi pasif mi?** Fark etmez. Kod, donanım ekibinin kodundaki gibi `tone()` ile
1800 Hz ve 1200 Hz'lik sesleri sırayla çalar. Pasif buzzer bu frekansları çalar; aktif buzzer
kendi sesini çıkarır ve ritim yine duyulur (ses tonu değişmeyebilir).

**Pin akımı notu:** Çıplak aktif buzzer'ların çoğu 5V'ta ~30 mA'e kadar çeker.
Bir Arduino pininden önerilen en fazla akım 20 mA'dir (mutlak sınır 40 mA).

- 3 bacaklı bir buzzer **modülü** (VCC, GND, I/O) kullanıyorsan sorun yok: modülün üstünde zaten bir transistör vardır.
- Çıplak buzzer'ın etiketinde/ürün sayfasında akım 20 mA'den fazla yazıyorsa (ya da bilmiyorsan) aşağıdaki **transistörlü** bağlantıyı kullan. Bu bağlantıda kod değişmez: pin sinyal verince buzzer öter.

**(a) Bağlantı — seçenek 1: çıplak buzzer, doğrudan (akımı ≤ 20 mA ise)**

| Parça ucu | Nereye |
|---|---|
| Buzzer **+** (uzun bacak / + işaretli) | UNO `D4` |
| Buzzer **−** | GND rayı |

**(a) Bağlantı — seçenek 2: buzzer modülü**

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `GND` | GND rayı |
| `I/O` (ya da `S`/`SIG`) | UNO `D4` |

**(a) Bağlantı — seçenek 3: çıplak buzzer + transistör (yedek BC547 + 1 kΩ)**

```
 Üst + ray (5V) ── buzzer (+)
                   buzzer (-) ── C  (BC547 kollektör)
 UNO D4 ──[1K]──────────────────  B  (taban)
                                  E  (emiter) ── GND rayı
```

- [ ] Bir seçenek kuruldu: ____

**(b) Yükle:** env `test_buzzer`

```powershell
& $pio run -d uno-dugum-a -e test_buzzer -t upload
& $pio device monitor -d uno-dugum-a -e test_buzzer
```

**(c) Ne duymalısın** (monitör her adımı `Simdi: ...` diye yazar):

- [ ] 1 sn **sürekli** öter (siren)
- [ ] 2 sn sessiz
- [ ] 4 sn **alarm sesi**: 1800 Hz / 1200 Hz, 180 ms'de bir değişir (yangın, gaz, çok yakın)
- [ ] 3 sn sessiz, sonra baştan

**(d) Çalışmazsa**

- [ ] "Sessiz olmali" yazarken ötüyor: buzzer modülü ters tetiklemeli olabilir; satıcı bilgisine bak ya da donanım ekibine sor.
- [ ] Hiç ses yok: + ve − ters mi? Kablo D4'te mi?
- [ ] Ses kısık: üstünde koruma etiketi varsa çıkarınca ses artar.

---

### Adım A2 — Kapı/pencere butonu → D7

**(a) Bağlantı (direnç gerekmez, kod INPUT_PULLUP kullanır)**

| Parça ucu | Nereye |
|---|---|
| Butonun bir bacağı | UNO `D7` |
| **Çapraz** köşedeki bacak | GND rayı |

**(b) Yükle:** env `test_kapi`

```powershell
& $pio run -d uno-dugum-a -e test_kapi -t upload
& $pio device monitor -d uno-dugum-a -e test_kapi
```

**(c) Ne görmelisin**

- [ ] Başta `Ayar: KAPI_BASILIYKEN_ACIK = 1 -> basiliyken kapi ACIK sayilir.`
- [ ] Butona basınca `KAPI ACIK   (dugme basili, ...)`, bırakınca `KAPI KAPALI (dugme birakildi, ...)`.
- [ ] Satırın sonundaki "ham degisim sayisi" bir basışta bazen 2'den fazla artıyor. Bu, kontak titreşimidir (sıçrama). Kod 50 ms kuralıyla bunu süzer (**debounce**).

**(d) Çalışmazsa**

- [ ] Hep "ACIK": aynı tarafta içeriden bağlı bacakları kullanmışsın, butonu 90° çevir.
- [ ] Hiç değişmiyor: bacaklardan biri D7'ye, çaprazı GND'ye mi gidiyor?

**İsteğe bağlı — reed switch (manyetik kapı sensörü) ile:**

- [ ] Reed switch'in iki kablosundan biri `D7`'ye, öbürü GND'ye (yönü yok).
- [ ] Mıknatıs yakındayken (kapı kapalı) kontak kapanır, yani "basılı buton" gibi davranır. Mantık ters döndüğü için `config.h`'de `KAPI_BASILIYKEN_ACIK`'ı **0** yap.
- [ ] `test_kapi` ile dene: mıknatısı uzaklaştırınca `KAPI ACIK` yazmalı.

---

### Adım A3 — HC-SR501 PIR hareket sensörü → A1

**(a) Bağlantı.** Beyaz kubbeyi (lens) nazikçe çekip çıkarınca pin adları görünür. Sıra modelden modele değişir, **yazıya bak**. Sonra kubbeyi geri tak.

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `OUT` | UNO `A1` (analog pin, dijital okunur) |
| `GND` | GND rayı |

**Ayarlar (modülün üstündeki iki turuncu vida ve bir jumper):**

| Ayar | Ne yapar | Önerilen |
|---|---|---|
| **Sx** (sensitivity, hassasiyet) | Algılama mesafesi (~3–7 m) | Ortada başla. Maket küçükse azalt. |
| **Tx** (time, süre) | Hareket bitince OUT'un HIGH kalma süresi (~3 sn – birkaç dk) | **En kısa** konum. Çoğu kartta saat yönünün tersine sonuna kadar, emin olmak için deneyerek bak. |
| **Jumper H/L** | H = hareket sürdükçe süre uzar. L = tek tetik. | **H** |

- [ ] Vidalar ayarlandı, jumper H'de.

**(b) Yükle:** env `test_pir`

```powershell
& $pio run -d uno-dugum-a -e test_pir -t upload
& $pio device monitor -d uno-dugum-a -e test_pir
```

**(c) Ne görmelisin**

- [ ] İlk 60 sn: `Isiniyor... kalan: 55 sn (bu sirada gelen hareketler guvenilmez)`. Bu sürede rastgele tetiklenmesi **normaldir**.
- [ ] `>>> Isinma bitti. Simdi elini salla!`
- [ ] Elini salla: `HAREKET VAR   (OUT = HIGH)`. Hareketsiz kal: birkaç saniye sonra `HAREKET BITTI (OUT = LOW)`.

**(d) Çalışmazsa**

- [ ] Sürekli `HAREKET VAR`: Sx'i azalt. Sensörü ısıtıcı, güneş alan pencere, klima hava akımından uzak tut. Isınma bitti mi?
- [ ] Hiç tetiklenmiyor: OUT gerçekten A1'de mi? Jumper H'de mi? `HAREKET BITTI`'den sonraki ~3 sn boyunca sensör "kör"dür; bu normaldir.

---

### Adım A4 — DHT11 sıcaklık → D2

**(a) Bağlantı**

3 bacaklı **modül** (pin adları kartta yazar, sıra modele göre değişir):

| Modül ucu | Nereye |
|---|---|
| `+` / `VCC` | Üst + ray (5V) |
| `−` / `GND` | GND rayı |
| `S` / `DATA` / `OUT` | UNO `D2` |

4 bacaklı **çıplak** DHT11 (ızgaralı yüz sana bakarken soldan sağa):

| Bacak | Nereye |
|---|---|
| 1 | 5V |
| 2 (DATA) | UNO `D2` **ve** 10 kΩ üzerinden 5V'a |
| 3 | boş |
| 4 | GND |

- [ ] VCC/GND ters değil. (Ters takmak sensörü ısıtıp bozar.)

**(b) Yükle:** env `test_dht`

```powershell
& $pio run -d uno-dugum-a -e test_dht -t upload
& $pio device monitor -d uno-dugum-a -e test_dht
```

**(c) Ne görmelisin**

- [ ] 2 saniyede bir: `Sicaklik: 24.0 C   (basarili: 3, hata: 0)`.
- [ ] Sensörü avucuna alınca sıcaklık yavaşça artıyor. (Nem bu projede okunmaz.)

**(d) Çalışmazsa**

- [ ] `OKUNAMADI! Kablolari kontrol et.`: DATA D2'de mi? 5V/GND doğru mu? Çıplak sensörse 10 kΩ var mı?
- [ ] Arada bir `OKUNAMADI` gelip sonra düzeliyorsa sorun değil; ana program art arda 3 hatadan sonra değeri `null` yapar.

---

### Adım A5 — HC-SR04 ultrasonik mesafe sensörü → D3 (Trig), D5 (Echo)

Kapıya ya da maketin önüne biri yaklaşınca "çok yakın" alarmı verir (varsayılan **25 cm**).

**(a) Bağlantı**

| Sensör ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `Trig` | UNO `D3` |
| `Echo` | UNO `D5` |
| `GND` | GND rayı |

- [ ] Trig ve Echo yer değiştirmedi. (Yer değişirse hiç ölçüm gelmez, sensör bozulmaz.)

**(b) Yükle:** env `test_mesafe`

```powershell
& $pio run -d uno-dugum-a -e test_mesafe -t upload
& $pio device monitor -d uno-dugum-a -e test_mesafe
```

**(c) Ne görmelisin**

- [ ] Her 300 ms'de `Mesafe: 42 cm` (önde cisim yoksa `Mesafe: yok`).
- [ ] Elini yaklaştırınca sayı küçülüyor; 25 cm ve altında `<<< COK YAKIN (alarm esigi) >>>` yazıyor.

**(d) Çalışmazsa**

- [ ] Hep `yok`: Trig/Echo yer değiştirmiş olabilir, VCC 5V'a bağlı mı, önde 4 m içinde cisim var mı?
- [ ] Değerler çok zıplıyor: yumuşak yüzeyler (kumaş) sesi yutar; sert bir yüzeye tut.

---

### Adım A6 — LDR (ışık sensörü) → A2

**(a) Bağlantı (gerilim bölücü)**

```
 Üst + ray (5V) ──[ LDR ]──●──[ 10K ]── GND rayı
                           │
                        UNO A2
```

| Parça ucu | Nereye |
|---|---|
| LDR bacak 1 (yönü yok) | Üst + ray (5V) |
| LDR bacak 2 | 10 kΩ'un bir ucu **ve** UNO `A2` (aynı breadboard sütunu) |
| 10 kΩ'un öbür ucu | GND rayı |

**(b) Yükle:** env `test_ldr`

```powershell
& $pio run -d uno-dugum-a -e test_ldr -t upload
& $pio device monitor -d uno-dugum-a -e test_ldr
```

**(c) Ne görmelisin**

- [ ] Yarım saniyede bir: `LDR ham: 655   light: 64 / 100   ############`.
- [ ] Elinle kapatınca değer **düşüyor**, telefon feneri tutunca **yükseliyor**.
- [ ] Kalibrasyon defterine yaz (Ek B): oda karanlıkken ____, gündüz ____, lamba açıkken ____.

**(d) Çalışmazsa**

- [ ] Ters (kapatınca yükseliyor): LDR ile 10 kΩ yer değiştirmiş. Ya kabloları düzelt ya da `config.h`'de `LDR_TERS`'i 1 yap.
- [ ] Hep 0 ya da hep 1023: A2'ye giden kablo orta noktada değil. Direnç 10 kΩ mı?

---

### Adım A7 — Alarm susturma butonu → D6

Buton alarmı (yangın, gaz, çok yakın) susturur. `sustur` komutuyla aynı etkisi vardır (5 dk).

**(a) Bağlantı:** Butonun bir bacağı UNO `D6`, öbür bacağı GND rayı. (Dahili pull-up kullanılır, direnç gerekmez.)

**(b) Yükle:** env `test_sustur`

```powershell
& $pio run -d uno-dugum-a -e test_sustur -t upload
& $pio device monitor -d uno-dugum-a -e test_sustur
```

**(c) Ne görmelisin**

- [ ] Her basışta `BASILDI (sayi: N)`, bırakınca `birakildi`.

**(d) Çalışmazsa**

- [ ] Hiç tepki yok: bacaklar buton gövdesinin aynı tarafında olabilir; butonu 90° çevir.

> **Not:** Eski Adım A8 (ses sensörü) ve su seviyesi sensörü projede yoktur. A8 numarası bilerek atlandı.

---

### Adım A9 — MQ-5 gaz sensörü → A0

**İlk kullanım uyarısı:** MQ-5'in içinde bir ısıtıcı var (~150 mA). Yeni bir
sensör **ilk kullanımda uzun süre ısınmak** ister. Üretici 24–48 saat çalıştırmayı
öneriyor; o zamana kadar değerleri kayabilir. Ondan sonra da her açılışta 1–3
dakika ısınma gerekir. Pratik öneri: Sensörü bağladığın ilk gün test programı
açıkken laptopu saatlerce takılı bırak (ya da UNO'yu bir telefon şarj
adaptörüyle besle).

**(a) Bağlantı** (`DO` ucu **kullanılmaz**; o, modülün kendi potuyla ayarlanan basit bir eşik çıkışıdır)

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `GND` | GND rayı |
| `AO` | UNO `A0` |

- [ ] Sensörün etrafında hava boşluğu var, karton/plastiğe yaslanmıyor.

**(b) Yükle:** env `test_mq5`

```powershell
& $pio run -d uno-dugum-a -e test_mq5 -t upload
& $pio device monitor -d uno-dugum-a -e test_mq5
```

**(c) Ne görmelisin**

- [ ] 10 saniyede bir: `[30 sn] son 10 sn ortalama: 245  (en dusuk 240, en yuksek 251)  <- henuz isiniyor`.
- [ ] İlk dakikalarda değer yüksek başlayıp yavaşça düşüyor ve oturuyor. Sensör ılık; bu normal.
- [ ] Temiz havada en az 3 dakika sonra ortalama: ____ (Kalibrasyon: Bölüm 5.1)
- [ ] Çakmağın gazını **yakmadan** 1-2 sn yaklaştırınca değer hızla yükseliyor, sonra yavaşça iniyor. Eşiği geçerse `!! ESIK USTU !!`. Sonra odayı havalandır.

**(d) Çalışmazsa**

- [ ] Hep ~0: AO A0'da mı? VCC bağlı mı? Modülün güç LED'i yanıyor mu? Sensör ısınmıyorsa beslemesi yok.
- [ ] Hep çok yüksek (1023'e yakın): sensör yeni ve hiç ısınmamış (uzun süre çalıştır) ya da kablolar karışık (AO yerine VCC'yi okuyor olabilirsin).
- [ ] **Hatırlatma:** MQ-5 esas olarak LPG ve doğal gaza (metan) duyarlıdır, alkol/duman gibi gazlara da biraz tepki verir, nem ve sıcaklıktan etkilenir. Bu bir **eğitim prototipidir**, gerçek gaz alarmının yerini tutmaz.

---

### Adım A10 — 16×2 LCD (I2C) → A4 (SDA), A5 (SCL)

**(a) Bağlantı** (LCD'nin arkasındaki 4 pinli I2C kartından)

| Adaptör ucu | Nereye |
|---|---|
| `GND` | GND rayı |
| `VCC` | Üst + ray (5V) |
| `SDA` | UNO `A4` |
| `SCL` | UNO `A5` |

> UNO R3'te AREF'in yanındaki `SDA`/`SCL` adlı pinler de içeride A4/A5'e bağlıdır.
> İkisinden birini kullanman yeterli.

**(b-1) Önce adresi bul:** env `test_i2c_tarayici`

```powershell
& $pio run -d uno-dugum-a -e test_i2c_tarayici -t upload
& $pio device monitor -d uno-dugum-a -e test_i2c_tarayici
```

- [ ] 5 sn'de bir tarama: `Cihaz bulundu: 0x27   <- buyuk ihtimalle LCD (config.h LCD_ADRES)` (ya da `0x3F`).
- [ ] Bulunan adres: `0x____`
- [ ] Adres `0x27` değilse: `uno-dugum-a/include/config.h` içinde `#define LCD_ADRES 0x27` satırını bulduğun adresle değiştir (örn. `0x3F`) ve kaydet.
- [ ] `Hic cihaz bulunamadi`: SDA/SCL yer değiştirmiş olabilir. 5V/GND bağlı mı? Adaptör LCD'ye düzgün lehimli mi?

**(b-2) Sonra LCD'yi dene:** env `test_lcd`

```powershell
& $pio run -d uno-dugum-a -e test_lcd -t upload
& $pio device monitor -d uno-dugum-a -e test_lcd
```

**(c) Ne görmelisin**

- [ ] Monitörde `Kullanilan adres (config.h LCD_ADRES): 0x27` (ya da senin adresin).
- [ ] LCD üst satır: `Merhaba!`. Alt satır: `Sayac: 0`, 1, 2… saniyede bir artıyor.
- [ ] 5 saniyede bir arka ışık 0,5 sn sönüp yanıyor.

**(d) Çalışmazsa**

- [ ] **Ekran yanıyor ama yazı yok ya da sadece dolu kutucuklar var (en sık sorun):** Adaptörün üstündeki mavi kutudaki küçük vidayı (kontrast) tornavidayla yavaşça çevir. Yazı bir noktada belirir.
- [ ] Arka ışık hiç yanmıyor: adaptördeki `LED` jumper'ı takılı mı?
- [ ] Monitörde `LCD BULUNAMADI!`: adres yanlış (`test_i2c_tarayici`'ya dön) ya da kablo.

---

### Adım A11 — WS2812B şerit LED (oda ışığı + ruh hâli rengi) → D8

Şerit, ışık (`isik 80`) ve renk (`rgb 255 0 0`) komutlarının tek çıkışıdır. Çok akım çektiği için
**harici 5V**'tan beslenir. Önce Bölüm 4.1'deki son maddeyi yap (harici 5V'u ALT raylara bağla, ALT −'yi ÜST −'ye bağla).

**(a) Bağlantı**

| Şerit ucu | Nereye |
|---|---|
| **GND** | Ortak GND (harici adaptörün − ucu ve UNO GND'si birleşik) |
| **+5V** | **Harici +5V** (ALT + ray). Besleme uçları arasına **1000 µF** kondansatör (çizgili taraf −) |
| **DIN** | UNO `D8`, arada **330–470 Ω** direnç |

- [ ] Önce GND, **en son** +5V bağlandı. Adaptör takılıyken DIN'e dokunulmadı.
- [ ] Şerit **UNO'nun 5V'una bağlı değil**.
- [ ] Şeridin DIN ucunu kullandın (oklar DIN'den DOUT'a doğru gidiyor).

**(b) Yükle:** env `test_serit`

```powershell
& $pio run -d uno-dugum-a -e test_serit -t upload
& $pio device monitor -d uno-dugum-a -e test_serit
```

**(c) Ne görmelisin**

- [ ] Sırayla 1,5 sn kırmızı, yeşil, mavi, beyaz, kapalı. Döngü tekrarlanır.
- [ ] Renkler karışıksa (kırmızı isteyince yeşil yanıyorsa) şeridin renk sırası farklıdır: `src/serit.cpp`'de `NEO_GRB` yerine `NEO_RGB` dene.

**(d) Çalışmazsa**

- [ ] Hiç yanmıyor: adaptör takılı mı? GND ortak mı? DIN doğru uçta mı? D8'e giden direnç düzgün mü?
- [ ] Rastgele renk/titreme: ortak GND eksik, ya da DIN kablosu uzun/gevşek. Direnç ve kondansatör şart.
- [ ] Kart yeniden başlıyor: şerit UNO'nun 5V'una bağlı ya da adaptör zayıf. `config.h`'de `SERIT_MAX_PARLAKLIK` (varsayılan 128, en fazla 255) değerini küçült.
- [ ] LED sayın farklı: `config.h`'de `SERIT_LED_SAYISI` değerini düzelt.

---

### Adım A12 — RC522 RFID okuyucu (**Modül 5**) → D9–D13, 3.3V

**(a) Bağlantı** (pin adları modülün üstünde yazar)

| RC522 ucu | Nereye |
|---|---|
| `SDA` | UNO `D10` |
| `SCK` | UNO `D13` |
| `MOSI` | UNO `D11` |
| `MISO` | UNO `D12` |
| `IRQ` | boş |
| `GND` | GND rayı |
| `RST` | UNO `D9` |
| `3.3V` | **UNO'nun `3.3V` pini** (5V'A ASLA). **Beyaz** kablo kullan (kablo rengi kuralı, Bölüm 0). |

- [ ] 3.3V doğrudan UNO'nun `3.3V` pininde.
- [ ] Pin başlıkları lehimli, oynamıyor.

> **Gerilim notu:** RC522 bir 3.3V çipidir. UNO ise sinyal hatlarına (SCK, MOSI,
> SDA, RST) 5V yollar. Çoğu öğretici bu hatları doğrudan bağlar ve genelde çalışır.
> Ama resmi olarak çipin girişleri 3.3V içindir. Uzun süreli/kalıcı kullanımda
> araya bir **seviye dönüştürücü** (level shifter) koymak daha doğrudur. Bunu Modül
> 5 sorumlusuyla konuş.

**(b) Yükle:** env `test_rfid`

```powershell
& $pio run -d uno-dugum-a -e test_rfid -t upload
& $pio device monitor -d uno-dugum-a -e test_rfid
```

**(c) Ne görmelisin**

- [ ] Açılışta `RC522 bulundu, surum: 0x92` (0x91, 0x92, 0x88, 0x12 gibi).
- [ ] Kartı 1–3 cm yaklaştırınca `Kart okundu, UID: DEADBEEF  (4 bayt)`.
- [ ] Her kartın UID'sini not et ve **Modül 5'e ver** (Ek B'nin sonunda yer var).

**(d) Çalışmazsa**

- [ ] `RC522 CEVAP VERMIYOR (okunan: 0x0)` ya da `0xFF`: SDA→D10, RST→D9, 3.3V ve SPI kablolarını (D11, D12, D13) kontrol et. Lehimler sağlam mı?
- [ ] Sürüm doğru ama kart okunmuyor: kartı daha yakın tut (okuyucunun ortasına). Kart 13,56 MHz (MIFARE) olmalı; 125 kHz kartlar bu okuyucuyla okunmaz.

---

### Adım A13 — UNO ana programını yükle ve elle dene (`uno`)

**Önce:** Takmadığın bir parça varsa onun özellik bayrağını 0 yap. Yoksa boşta
kalan pin rastgele değer okur ve örneğin **sahte gaz alarmı** verir.

- [ ] Bütün UNO parçaları takılı, **ya da** eksik olanların bayrakları `uno-dugum-a/include/config.h` içinde 0 yapıldı (`OZELLIK_LCD`, `OZELLIK_RFID`, `OZELLIK_SERIT`, `OZELLIK_MQ5`, `OZELLIK_LDR`, `OZELLIK_PIR`).

```powershell
& $pio run -d uno-dugum-a -e uno -t upload
& $pio device monitor -d uno-dugum-a -e uno
```

**Ne görmelisin**

- [ ] İlk satır: `{"type":"hello","node":"A","fw":"1.0.0","proto":1}`.
- [ ] LCD önce `Akilli Ev` / `Dugum A basladi`, sonra durum ekranı: üst satır `Sicaklik 24.0C` (DHT'nin ilk okumasına kadar `Sicaklik --.-C`), alt satır `Isiniyor 59 sn` (geri sayım). 60 sn sonra `Kapi:Kapali ` (güvenlik modu açıkken sonunda `Koru` yazar).
- [ ] Her 2 saniyede bir `{"type":"state","node":"A",...,"warming":true}` satırı. 60 sn sonra `"warming":false`.
- [ ] Şerit LED açılışta kapalı (sönük) kalıyor.
- [ ] Elini salla (ısınma bittikten sonra): `{"type":"event","name":"motion","on":true}`.
- [ ] Kapı butonuna bas: `{"type":"event","name":"door","open":true}`.
- [ ] Komutlar (yaz + Enter):

| Yaz | Ne olmalı |
|---|---|
| `{"cmd":"ping"}` | `{"type":"ack","id":0,"ok":true}` |
| `{"cmd":"arm","on":true}` | ack + state (`"armed":true`). Şimdi kapı butonuna bas: `{"type":"event","name":"intrusion","src":"door"}` |
| `{"cmd":"siren","on":true}` | Buzzer **sürekli** öter |
| `{"cmd":"silence"}` | Buzzer susar (`"silenced":true`, `"siren":false`) |
| `{"cmd":"arm","on":false}` | Güvenlik modu kapanır |
| `{"cmd":"lcd","l1":"Merhaba","l2":"Dunya","sec":5}` | LCD 5 sn bu yazıyı gösterir |
| `{"cmd":"light","level":80}` | Şerit beyaz ışıkla yanar; ack + state (`"lamp":80`) |
| `{"cmd":"rgb","r":255,"g":0,"b":0}` | Şerit kırmızı olur (`"rgb":[255,0,0]`) |
| `{"cmd":"all_off"}` | Şerit söner |

- [ ] Monitörü kapat. **UNO bitti.** Daha fazlası: `uno-dugum-a/README.md` bölüm 10.

---

## 5. Kalibrasyon

Her sensör biraz farklıdır. Eşikleri **kendi sensörüne** ve **sunum yapılacak
odaya** göre seçmelisin. Yöntem hep aynı:

1. Sensörün **normal** durumdaki değerini ölç (temiz hava, kuru, sessiz…).
2. **Olay** durumundaki değerini ölç (gaz, ışık…).
3. Eşiği ikisinin **arasına**, olaya yakın bir yere koy.
4. Değeri yaz: ya **kalıcı** olarak `config.h`'ye ya da denemek için **geçici** olarak çalışırken `config` komutuyla.

Bulduğun değerleri [Ek B](#ek-b-kalibrasyon-defteri)'deki tabloya yaz. Raporda da işine yarar.

### 5.1 UNO eşikleri

| Ayar (`uno-dugum-a/include/config.h`) | Varsayılan | Nasıl seçilir | Ölçmek için | Çalışırken değiştirme |
|---|---|---|---|---|
| `GAZ_ESIK` | 400 | Temiz havada en az 3 dk ısınmış sensörün ortalaması **+ 150..250** | `test_mq5` | `{"cmd":"config","gas":380}` / köprüde `esik gaz 380` |
| `YANGIN_SICAKLIK` | 45 | En fazla **50** (DHT11 0–50 °C ölçer) | `test_dht` | `{"cmd":"config","fire_temp":45}` / `esik yangin 45` |
| `LDR_TERS` | 0 | Elle kapatınca değer **artıyorsa** 1 | `test_ldr` | (yalnızca `config.h`) |

**LDR için eşik yok:** UNO, ışığı yalnızca 0–100 arası `light` değeri olarak
gönderir. "Hava karardı, ışığı aç" kararını laptop verir. Senin işin, odanın
karanlık/aydınlık değerlerini not edip takıma (senaryo motoruna) vermek.

**Ana program çalışırken değerleri görmek:** `uno` yüklüyken Serial Monitor'da 2
saniyede bir gelen `state` satırında `"gas"` ve `"light"` değerleri var. Köprü çalışırken `durum` komutu da aynı değerleri
Türkçe gösterir (Bölüm 6).

### 5.2 Şerit LED ayarları

| Ayar (`uno-dugum-a/include/config.h`) | Varsayılan | Ne zaman değiştirirsin | Ölçmek için |
|---|---|---|---|
| `SERIT_LED_SAYISI` | 30 | Şeridinde farklı sayıda LED varsa | `test_serit` |
| `SERIT_MAX_PARLAKLIK` | 128 | Adaptör zayıfsa küçült (en fazla 255) | `test_serit` |

### 5.3 Değeri nereye yazarsın? (iki yol)

**Kalıcı (önerilen, son değerler için):**

- [ ] `config.h` dosyasını aç, satırı bul, sayıyı değiştir, kaydet:

  ```cpp
  #define GAZ_ESIK 380
  ```

- [ ] Ana programı yeniden yükle (`uno` env'i). **Yüklemeden değişiklik karta gitmez.**

**Geçici (deneme için, yeniden yüklemeden):**

- UNO'ya Serial Monitor'dan: `{"cmd":"config","gas":380}`. Birden fazlası tek satırda da olur: `{"cmd":"config","gas":380,"fire_temp":45}`.
- Köprü çalışırken: `esik gaz 380` (adlar: `gaz`, `yangin`).
- **Bu değişiklik kalıcı değildir:** Kart yeniden başlayınca `config.h`'deki değerlere döner. (Köprü açıkken köprü son `esik` değerlerini hatırlar ve kart yeniden başlayınca geri gönderir. Bu yüzden denemeden sonra eşikleri **mutlaka eski hâline getir**, Bölüm 6.4.)
- Seri port her açıldığında Arduino yeniden başlar. Yani Serial Monitor'u kapatıp açtığında da geçici ayarlar silinir.

---

## 6. Birleştirme ve uçtan uca test

### 6.1 UNO'yu laptopa tak ve ana programı yükle

- [ ] UNO'da ana program yüklü mü? (Adım A13'te `uno`.) Kalibrasyonda `config.h` değiştiysen **yeniden yükle**:

  ```powershell
  & $pio run -d uno-dugum-a -e uno -t upload --upload-port COM7
  ```

  (`COM7` yerine Bölüm 3.3'te not ettiğin numarayı yaz.)
- [ ] Harici 5V adaptör takılı. Ortak GND: UNO GND ve adaptörün GND'si birbirine bağlı.
- [ ] **Bütün Serial Monitor pencereleri kapalı.** (Köprü portu açamazsa `PermissionError` verir.)

### 6.2 Python köprüsünü gerçek portlarla çalıştır

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru
.venv\Scripts\python.exe -m akilli_ev --uno COM7
```

- Portu yazmazsan (`.venv\Scripts\python.exe -m akilli_ev`) köprü bütün COM portlarını kendisi dener ve kartı `hello` mesajından tanır (port başına ~3 sn).
- Ne olup bittiğini (bağlantı, tekrar deneme) görmek için sona `-v` ekle.

- [ ] `Akıllı Ev köprüsü hazır. Komutlar için 'yardim', çıkmak için 'cikis' yaz.` yazısını gördün.
- [ ] `yardim` yazınca komut listesi çıktı.

> **Bilmen gereken:** Köprü her başladığında portu açar ve **UNO yeniden
> başlar**. UNO'nun 60 saniyelik ısınması da baştan başlar. İlk dakika gaz/yangın
> alarmı ve hareket olayı gelmez; bu normal.

### 6.3 Uçtan uca test listesi

Köprünün komut satırına yazılacak komutlar. Olaylar `  * [UNO] ...` diye kendiliğinden ekrana düşer.

**Bağlantı ve şerit LED**

- [ ] **T1 Bağlantı:** `durum` → UNO `bağlı`, `fw: 1.0.0`.
- [ ] **T2 Işık komutu:** `isik 80` → `Tamam.`, şerit beyaz ve parlak. `isik kapat` → söner. `isik ac` → yine %80 yanar (son seviyeyi hatırlar).
- [ ] **T3 RGB:** `rgb 255 0 0` → kırmızı. `rgb 0 0 255` → mavi.
- [ ] **T4 Hepsini kapat:** `hepsini kapat` → şerit söner.

**Sensörler (UNO)**

- [ ] **T9 Isınma:** Başlangıçta `durum` → `Isınma: sürüyor`. 60 sn sonra `bitti`.
- [ ] **T10 Hareket:** (ısınmadan sonra) elini salla → `* [UNO] Hareket algılandı`.
- [ ] **T11 Kapı:** Kapı butonuna bas → `Kapı/pencere AÇILDI`, bırak → `Kapı/pencere kapandı`.
- [ ] **T12 Güvenlik modu:** `guvenlik ac` → kapı butonuna bas → `!!! İZİNSİZ GİRİŞ (kaynak: kapı) !!!`. `siren ac` → buzzer sürekli öter. `sustur` → susar. `guvenlik kapat`.
- [ ] **T15 LCD:** `lcd "merhaba" "dunya" 5` → LCD 5 sn bu yazıyı gösterir, sonra durum ekranına döner.
- [ ] **T17 RFID (Modül 5):** Kartı okut → `RFID kart okutuldu: DEADBEEF`.

**Acil durum alarmları (kart kendi karar verir)**

- [ ] **T18 Gaz eşiği üstü → alarm:** Isınma bittikten sonra çakmak gazını (**yakmadan**) MQ-5'e yaklaştır. Ya da gerçek gaz kullanmadan dene: `esik gaz 0`. Beklenen: `!!! ACİL DURUM BAŞLADI: GAZ KAÇAĞI !!!`, buzzer **hızlı kesik** (200/200), LCD `!! GAZ KACAGI !!` ve alt satırda gaz değeri.
- [ ] **T19 Susturma:** Alarm öterken `sustur` yaz → buzzer susar, LCD alt satırı `Susturuldu 5 dk`.
- [ ] **T20 Alarmın bitmesi:** Eşiği kalibre ettiğin değere geri al (`esik gaz 380` gibi) ya da gazı dağıt. Değer `eşik − 50`'nin altında 5 sn kalınca `Acil durum bitti: GAZ KAÇAĞI`, buzzer susar, LCD durum ekranına döner.
- [ ] **T22 Yangın (isteğe bağlı, ateşsiz):** `esik gaz 0` ve `esik yangin 20` (oda 20 °C'nin üstündeyse) → `ACİL DURUM BAŞLADI: YANGIN`, LCD `!! YANGIN !!`. Sonra **ikisini de geri al**: `esik yangin 45`, `esik gaz 380` (senin değerin).
- [ ] **T23 Laptopsuz alarm:** `cikis` ile köprüyü kapat. UNO'nun USB kablosunu laptoptan çıkar ve UNO'yu bir **telefon şarj adaptörüne** (USB 5V) ya da powerbank'e tak. (UNO'nun yuvarlak girişine 7–12V adaptör de olur.) 60 sn ısınmayı bekle. Çakmak gazını (yakmadan) MQ-5'e yaklaştır → buzzer öter, LCD `!! GAZ KACAGI !!`. **Laptop olmadan da alarm çalışıyor.** (Not: Burada `config.h`'deki eşikler geçerlidir; geçici `esik` değerleri kart yeniden başlayınca silinmiştir. Bazı powerbank'ler az akım çekilince kendiliğinden kapanır; öyle olursa adaptör kullan.)
- [ ] **T24 İnternetsiz çalışma:** Laptopun Wi-Fi'ını kapat, köprüyü yeniden başlat, T2 ve T18'i tekrarla. Modül 2 internet kullanmaz; her şey çalışmalı.
- [ ] **T25 Kablo kopması:** Köprü çalışırken UNO'nun USB'sini çek → `* [UNO] Bağlantı KOPTU (yeniden denenecek)`. Geri tak → `Bağlantı kuruldu` ve `Kart yeniden başladı; kayıtlı ayarlar geri gönderildi`. Şeridin son ışık/renk ayarı ve güvenlik modu geri geldi mi bak.

### 6.4 Testten sonra temizlik

- [ ] Geçici eşikleri geri aldın (`esik gaz ...`, `esik yangin ...`). Ya da köprüyü kapatıp açtın (kartlar `config.h` değerlerine döner).
- [ ] `hepsini kapat`, `guvenlik kapat`, `cikis`.
- [ ] Önce harici adaptörü, sonra USB kablosunu çıkar.

---

## 7. Maket kutuya yerleştirme ve sunum günü

### 7.1 Yerleştirme ipuçları

- [ ] **Önce breadboard'da her şey çalışsın**, sonra kutuya taşı. Taşırken kabloları birer birer sök-tak yapma; mümkünse breadboard'u olduğu gibi kutuya sabitle (çift taraflı bant).
- [ ] **Her kabloyu etiketle:** iki ucuna bant sar, üstüne pin adını yaz (`D8 SERIT`, `A0 MQ5`). Sunum günü gevşeyen bir kabloyu 10 saniyede bulursun.
- [ ] **Gevşek kablo kontrolü:** Her kabloyu hafifçe çek. Oynuyorsa tam oturt. Jumper'lar zamanla gevşer; kablo bağı ya da bantla toparla. Uzun süre kalacaksa perfboard'a lehimlemeyi düşün.
- [ ] **Gerilme payı:** USB kablolarını kutuya bantla ya da bağla ki biri kabloya takılınca kart kutudan fırlamasın veya bağlantı kopmasın.
- [ ] **Sensör yerleri:**
  - PIR: Odaya bakan, önü açık bir yerde. Isıtıcıya doğru bakmasın.
  - LDR: Dış ışığı görsün ama **şerit LED'in (oda ışığı) ışığını görmesin**. Yoksa "ışık açılınca hava aydınlandı, ışığı kapat" gibi bir döngü oluşabilir.
  - MQ-5: Havalandırma deliği olan bir köşede. Kartona, plastiğe değmesin, çünkü ısınır.
  - DHT11: MQ-5'in yanında değil (ısısı ölçümü bozar).
  - Şerit LED: Yapışkanlı şeridi düz bir yüzeye yapıştır; şeridi çok keskin bükme.
  - RFID (Modül 5): Maket kapıda; RFID okuyucu ince bir kartonun arkasına konabilir (1–3 cm okur).
- [ ] UNO'nun altına iletken olmayan bir zemin koy (karton olur). Kartın altındaki lehim noktaları metal bir yüzeye değerse kısa devre olur.

### 7.2 Sunum günü kontrol listesi

**Yanına al:**

- [ ] Laptop + şarj aleti
- [ ] USB kablo + **yedek** USB kablo
- [ ] Harici 5V adaptör + jak-klemens adaptörü
- [ ] Yedek jumper kablolar, yedek LED/direnç, bant, tornavida, multimetre
- [ ] Çakmak (yalnızca **yakmadan** gaz demosu için; sunum yerinin kurallarına uy)
- [ ] Telefon şarj adaptörü (laptopsuz alarm demosu için)

**Sunumdan önce (en az 15–20 dk erken git):**

- [ ] UNO'ya son `uno` programı yüklü (`test_*` değil!).
- [ ] Laptopun uyku modu kapalı. Uyku moduna geçerse USB bağlantısı kopar.
- [ ] Devreyi kur, ortak GND ve harici 5V'u kontrol et.
- [ ] MQ-5'i **sunum odasında** en az 10 dk ısıt. Gerekirse o odanın havasına göre `esik gaz ...` ile eşiği ayarla.
- [ ] Köprüyü başlat, `durum` ile UNO'nun bağlı olduğunu gör.
- [ ] Kısa prova: T2 (ışık), T3 (renk), T12 (güvenlik), T18–T20 (gaz alarmı + sustur), T23 (laptopsuz alarm).

**Yedek plan:** Donanımda bir parça çalışmazsa önce o parçanın test env'ini yükleyip
dene. Hiç zaman yoksa, o parçanın bayrağını 0 yapıp (UNO) devam et. Her şey
çökerse `kopru` simülatörü ile (`.venv\Scripts\python.exe -m akilli_ev --sim`)
ya da Wokwi ile (`WOKWI.md`) yazılımı göster.

---

## 8. Bilinen sınırlamalar

- **UNO'da yalnızca A3 boş.** D0/D1 USB için ayrılmış. 5 mm RGB LED, mod butonları, dokunmatik sensör ve potansiyometre kaldırıldı; şerit LED ışık ve rengi tek pinden (D8) verir. Raporda geçen **kırmızı alarm LED'i** için seçenekler:
  - **Seçenek A (kod değişmez, laptopsuz da çalışır):** Buzzer'ı **modül** ya da **transistör** üzerinden sürüyorsan (Adım A1, seçenek 2 veya 3), `D4`'e ek olarak `D4 → 1 kΩ → kırmızı LED (+) → LED (−) → GND` bağla. Çıplak buzzer doğrudan D4'ten besleniyorsa **yapma**, pin akımı sınırı aşılır.
  - **Seçenek B (kod değişmez):** Alarm anında şeridi kırmızı yapmak (`rgb 255 0 0`). Bu kararı laptoptaki senaryo motoru verir; laptop yoksa çalışmaz.
- **LM35DZ için pin planında yer yok** (A3 boş ama kodda desteği yok; DHT11 sıcaklığı veriyor).
- **İvmeölçer (model belirsiz):** Kod desteği yok, hangi modülün kullanacağı belli değil. I2C modelse (ör. MPU6050, ADXL345) UNO'nun A4/A5 hattını LCD ile paylaşabilir (adresleri farklı), ama UNO'nun program belleği zaten ~%84 dolu. Analog modelse boş pin olmadığı için eklenemez. Takımla netleştir.
- **Alev sensörü:** Pin planında yeri ve kod desteği yok. Boş pin yalnızca A3; kod desteği yok.
- **DHT11 yalnızca 0–50 °C ölçer** (±2 °C). Bu yüzden `fire_temp` en fazla 50. Yangın tespiti "gaz yüksek **ve** sıcaklık yüksek" kuralıyla yapılan kaba bir tahmindir.
- **MQ-5 sertifikalı bir gaz dedektörü değildir.** LPG ve doğal gaza duyarlıdır, dumana özel ayarlı değildir (yangın alarmı "gaz yüksek **ve** sıcaklık yüksek" kuralıyla çalışır). Isınma ister, birçok gaza, neme ve sıcaklığa tepki verir. Eğitim prototipidir.
- **Yerel alarm, UNO'nun elektriğine bağlıdır.** Alarm kararını UNO kendisi verir; laptoptaki program çökse ya da veri bağlantısı kopsa bile buzzer öter. Ama bu kurulumda UNO gücünü **laptopun USB'sinden** alır (harici 5V yalnızca şerit LED içindir, + uçlar birleşmez). USB kablosu çıkarsa ya da laptop kapanıp USB gücünü keserse (bazı laptoplar uykuda da keser) UNO kapanır ve alarm **çalmaz**. Laptoptan bağımsız çalışması gerekiyorsa UNO'nun yuvarlak DC girişine ayrıca **7–12 V adaptör** tak; UNO bu girişle USB arasında kendisi seçim yapar, USB'den veri akışı sürer. (Test T23 bu durumu dener.)
- **Alarm susturma:** D6'daki fiziksel buton ya da köprüden `sustur` komutu. Susturma 5 dk sürer; laptop ve buton yoksa alarm, tehlike bitince kendiliğinden susar.
- **Geçici eşikler yeniden başlatmada kaybolur.** `config`/`esik` değerleri `config.h`'ye döner; şerit LED kapanır (köprü açıksa son ayarı geri yükler).
- **Seri port açılınca kart yeniden başlar.** Köprü her başladığında UNO'nun 60 sn'lik ısınması da baştan başlar.
- **PIR** ısı hareketini görür. Güneş, ısıtıcı ve hava akımı sahte tetikleme yapabilir. Bir hareket bittikten sonra ~3 sn "kör"dür.
- **RC522** 3.3V çipidir; UNO'nun 5V sinyalleri resmi olarak sınırın üstündedir (Adım A12 notu).
- **USB güç bütçesi:** UNO tarafı ~350 mA'e kadar çekebilir; şerit LED USB'den değil harici 5V'tan beslenir.
- **Buzzer türü:** PicoBricks buzzer modülü kullanılacaksa **aktif** mi **pasif** mi olduğunu doğrula (kod `tone()` kullanır, ikisiyle de çalışır).

---

## Ek A: Tek bakışta pin tablosu

UNO'nun `include/config.h` dosyasıyla birebir aynıdır.

### Arduino UNO (tek kart)

| Parça | UNO pini | `config.h` adı | Besleme / not |
|---|---|---|---|
| DHT11 DATA | D2 | `PIN_DHT` | 5V |
| HC-SR04 Trig | D3 | `PIN_TRIG` | 5V |
| Buzzer + | D4 | `PIN_BUZZER` | `tone()`; pin akımı notu: Adım A1 |
| HC-SR04 Echo | D5 | `PIN_ECHO` | |
| Sustur butonu | D6 | `PIN_SUSTUR` | Öbür bacak GND (INPUT_PULLUP) |
| Kapı/pencere butonu | D7 | `PIN_KAPI` | Öbür bacak GND (INPUT_PULLUP) |
| WS2812B şerit DIN | D8 | `PIN_SERIT` | 330–470 Ω üzerinden; şerit **harici 5V** + 1000 µF, ortak GND |
| RC522 RST | D9 | `PIN_RFID_RST` | **3.3V** |
| RC522 SDA (SS) | D10 | `PIN_RFID_SS` | |
| RC522 MOSI | D11 | (SPI, sabit) | |
| RC522 MISO | D12 | (SPI, sabit) | |
| RC522 SCK | D13 | (SPI, sabit) | |
| MQ-5 AO | A0 | `PIN_MQ5` | 5V, ~150 mA ısıtıcı |
| HC-SR501 OUT | A1 | `PIN_PIR` | 5V (analog pin dijital okunur) |
| LDR + 10K orta nokta | A2 | `PIN_LDR` | 5V–LDR–A2–10K–GND |
| LCD SDA | A4 | (I2C, sabit) | 5V; adres `LCD_ADRES` |
| LCD SCL | A5 | (I2C, sabit) | |
| **Boş** | A3 | | D0/D1 USB için ayrılmış |

---

## Ek B: Kalibrasyon defteri

Bu tabloyu doldur (dosyayı düzenleyerek). Tarih ve ortamı da yaz; sunum odası
farklıysa orada tekrar ölç.

| Sensör | Normal durumdaki değer | Olay durumundaki değer | Seçilen eşik | `config.h`'ye yazıldı mı? | Tarih / ortam |
|---|---|---|---|---|---|
| MQ-5 (temiz hava ortalaması / çakmak gazı) | | | `GAZ_ESIK` = | [ ] | |
| LDR `light` (karanlık / gündüz / lamba) | | | (laptopa bildir) | — | |
| DHT11 (oda sıcaklığı) | | | `YANGIN_SICAKLIK` = | [ ] | |
| Şerit LED (LED sayısı / parlaklık) | | | `SERIT_LED_SAYISI`, `SERIT_MAX_PARLAKLIK` | [ ] | |
| LCD adresi | | | `LCD_ADRES` = | [ ] | |

**Modül 5'e verilecek RFID kart UID'leri:**

| Kart / anahtarlık | UID | Kimin |
|---|---|---|
| 1 | | |
| 2 | | |

**COM portu:** UNO = `COM__`
