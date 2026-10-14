# Donanım Kurulum Rehberi — Malzemeler Gelince Sırayla Yapılacaklar

Bu belge, **Modül 2: Akıllı Ev ve IoT Kontrol** için malzemeler eline geçtiği gün
açıp **baştan sona sırayla** uygulaman için yazıldı. Hiç elektronik bilmediğini
varsayar. Kodlar zaten yazıldı. Senin işin parçaları doğru bağlamak, her birini
kendi test programıyla denemek, sensörleri ayarlamak (kalibrasyon) ve en sonda
iki kartı laptopla birlikte çalıştırmak.

**Nasıl kullanılır?**

- Her satırın başındaki `[ ]` bir onay kutusudur. Bir işi bitirince bu dosyada
  `[ ]` yazan yeri `[x]` yap. VS Code'da Markdown önizlemesinde (`Ctrl+Shift+V`)
  kutular işaretli görünür. Böylece nerede kaldığını hep bilirsin.
- Bölümleri **sırayla** yap. Her adım bir öncekinin çalıştığını varsayar.
- Bir adım çalışmazsa bir sonrakine geçme. O adımın **"(d) Çalışmazsa"**
  listesine bak.
- Pin numaraları iki kartın `include/config.h` dosyasıyla **birebir aynıdır**.
  Hepsi tek tabloda: [Ek A](#ek-a-tek-bakışta-pin-tablosu).

**İlgili dosyalar:**

| Dosya | Ne zaman bakarsın |
|---|---|
| `nano-dugum-b/README.md` | NANO programının ayrıntıları, Serial Monitor'dan elle komut denemek |
| `uno-dugum-a/README.md` | UNO programının ayrıntıları, alarm kuralları, sorun giderme |
| `nano-dugum-b/include/config.h`, `uno-dugum-a/include/config.h` | Pinler ve ayarlar (kalibrasyonda değiştireceğin sayılar burada) |
| `kopru/README.md` | Laptoptaki Python köprüsü |
| `PROTOKOL.md` | Laptop ile kartlar arasındaki mesaj kuralları |
| `WOKWI.md` | Donanım gelmeden önce bilgisayarda simülasyonla prova |

---

## İçindekiler

0. [Başlamadan önce: temel kavramlar](#0-başlamadan-önce-temel-kavramlar)
1. [Malzeme kontrol listesi](#1-malzeme-kontrol-listesi)
2. [Güvenlik kuralları](#2-güvenlik-kuralları)
3. [Hazırlık: sürücü, kartı tanıtma, ilk yükleme](#3-hazırlık-sürücü-kartı-tanıtma-ilk-yükleme)
4. [Adım adım kurulum (önce NANO, sonra UNO)](#4-adım-adım-kurulum)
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
| **Polarite (kutup)** | Bazı parçaların hangi bacağının + olduğu önemlidir. LED, diyot, elektrolitik kondansatör, buzzer ve transistör bunlardandır. Ters takarsan parça çalışmaz ya da yanar. Direnç, buton ve LDR'nin yönü yoktur. |
| **Anot / katot** | Diyot ve LED'de anot = + bacak, katot = − bacak. |
| **Kısa devre** | 5V'un dirençsiz, doğrudan GND'ye değmesi. Kablolar ısınır, kart ya da USB portu zarar görebilir. |
| **Pin** | Kartın kenarındaki bağlantı noktası. `D7` dijital pin 7, `A0` analog pin 0 demektir. |
| **Env (ortam)** | `platformio.ini` içindeki bir "derleme tarifi". `test_led` gibi her test ayrı bir env'dir, `nano` ve `uno` ise ana programlardır. Karta aynı anda yalnızca **bir** program yüklenir. |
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
> **Dikkat 2:** NANO'yu breadboard'a **orta oluğun iki yanına** gelecek şekilde
> tak. Bir yarıya takarsan karşılıklı pinler aynı sütuna düşer ve birbirine kısa
> devre olur.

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
SG90 servonun kendi kablosunda turuncu (ya da sarı) **sinyal**dir (Adım A11). Onu harici
5V sanma; parçanın kendi tablosuna bak.

---

## 1. Malzeme kontrol listesi

Paket gelince her şeyi masaya dök ve tek tek işaretle. Eksik varsa kurulumdan
önce tamamla.

### 1.1 Zorunlu — Düğüm B (Arduino NANO, aktüatörler)

- [ ] Arduino NANO × 1 (pinleri lehimli mi? Bazı klonlar pin başlıkları lehimsiz gelir.)
- [ ] NANO için USB kablo × 1. Çoğu NANO'da **mini-USB**, bazı yeni klonlarda micro-USB ya da USB-C olur. Kartındaki girişe bak. Kablo **veri** taşımalı; yalnızca şarj kablosu olmaz.
- [ ] Beyaz LED × 1 + **330 Ω** direnç × 1 (oda ışığı, D11)
- [ ] RGB LED × 1 + **220 Ω** direnç × 3 (her renk kanalına bir tane; D3, D5, D6)
- [ ] Röle modülü × 1: 5V bobinli, 1 kanal, **"low level trigger"** (D2). Üstündeki rölede `SRD-05VDC-...` gibi **05VDC** yazmalı.
- [ ] Pervaneli küçük DC motor × 1 (fan, D10)
- [ ] BC547 NPN transistör × 1 (fan sürücüsü)
- [ ] 1N4007 diyot × 1 (motor koruma diyotu)
- [ ] 100 µF elektrolitik kondansatör × 1 (gerilim değeri **en az 10V**; 16V ya da 25V yaygın)
- [ ] **1 kΩ** direnç × 1 (BC547 tabanı için)
- [ ] 28BYJ-48 step motor × 1 (**5V** sürümü; motor etiketinde "5V" yazmalı, 12V sürümü de satılıyor) + ULN2003 sürücü kartı × 1 (perde)
- [ ] TTP223 kapasitif dokunmatik sensör modülü × 1 (A0)
- [ ] 12×12 mm push buton × 2 (Buton 1 "mod" A1, Buton 2 "alarmı sustur" A5)
- [ ] 10 kΩ potansiyometre × 1 (A7)

### 1.2 Zorunlu — Düğüm A (Arduino UNO, sensörler ve yerel alarm)

- [ ] Arduino UNO × 1
- [ ] UNO için **USB A-B** kablo × 1 (kare uçlu, "yazıcı kablosu")
- [ ] DHT11 sıcaklık-nem sensörü × 1 (D2). Modül değil de 4 bacaklı çıplak sensörse ek olarak **10 kΩ** × 1.
- [ ] HC-SR501 PIR hareket sensörü × 1 (D3)
- [ ] HC-SR04 ultrasonik mesafe sensörü × 1 (D4, D5)
- [ ] **Aktif** buzzer × 1 (D6). Pasif buzzer olmaz, açıklaması Adım A1'de.
- [ ] 12×12 mm push buton × 1 (kapı/pencere, D7)
- [ ] MQ-2 gaz sensörü modülü × 1 (A0)
- [ ] Su seviyesi / yağmur sensör kartı × 1 (A1)
- [ ] LDR (ışığa duyarlı direnç) × 1 + **10 kΩ** direnç × 1 (A2)
- [ ] Ses sensörü modülü × 1 (KY-038 benzeri, analog çıkışlı; A3)
- [ ] 16×2 LCD × 1 + I2C adaptör kartı × 1 (A4, A5). Adaptör LCD'ye **lehimli değilse** 16 pinin lehimlenmesi gerekir; lehim bilmiyorsan lehimli olanı al ya da laboratuvardan yardım iste.

### 1.3 Modül 5'e (Güvenlik) ait, ama aynı UNO'ya takılan parçalar

Bu iki parçanın **sürücüsü** (okuma ve döndürme kodu) bizim UNO programında
hazır. "Bu kart ev halkından mı, kapıyı açayım mı?" kararını ise Modül 5 verir.
Kim alacak, maket kapıya nasıl yerleşecek, kart numaraları (UID) kime verilecek,
bunları **takım arkadaşınla konuş**.

- [ ] RC522 RFID okuyucu × 1 + kart/anahtarlık (en az 2 tane: biri "ev halkı", biri "yabancı" denemesi için) (D9–D13, **3.3V**). RC522'nin pin başlıkları çoğunlukla **lehimsiz** gelir.
- [ ] SG90 servo × 1 (kilit göstergesi, D8, **harici 5V**)
- [ ] Koordinasyon: Modül 5 sorumlusuyla parçaların kimde olduğu ve maket kapı tasarımı konuşuldu.

### 1.4 Raporda yazmayan ama MUTLAKA gereken sarf malzemeleri ve araçlar

- [ ] Breadboard × 2 (tam boy, 830 delik). Biri NANO, biri UNO sensörleri için.
- [ ] Erkek-erkek jumper kablo, yaklaşık 40 adet (breadboard içi bağlantılar)
- [ ] Erkek-dişi jumper kablo, yaklaşık 30 adet (modüllerin iğneli pinlerinden breadboard'a ya da karta)
- [ ] Dişi-dişi jumper kablo, birkaç adet (isteğe bağlı)
- [ ] Direnç takımı. En azından: 220 Ω × 3, 330 Ω × 2, 1 kΩ × 2, 10 kΩ × 2 (yedekli). Karışık bir set almak en kolayı.
- [ ] **Harici 5V güç kaynağı, en az 2A** (fan, step motor ve servo için) + onu breadboard'a bağlamak için **DC dişi jak – klemens adaptörü** (adaptörün yuvarlak fişini iki vidalı uca çevirir).
  - Breadboard güç modülü (MB102 gibi) kullanacaksan bilmen gerekenler: Bu modülün yuvarlak girişi genelde **6,5–12V** ister. Oraya 5V adaptör takarsan çıkış 5V'un altına düşer. Modülün verebildiği akım da sınırlıdır (genelde ~700 mA civarı yazılır). Servo, step motor ve fan aynı anda çalışınca yetmeyebilir. Bu yüzden önerimiz: **5V 2A adaptör + jak-klemens adaptörü**.
- [ ] Multimetre (çok önerilir: kısa devre kontrolü, direnç ve gerilim ölçümü)
- [ ] Küçük düz/yıldız tornavida (PIR potları, LCD kontrast vidası, ses sensörü potu ayarı için)
- [ ] Laptopta **iki boş USB portu**. Yoksa **harici adaptörlü (güçlü)** USB hub kullan. Adaptörsüz hub, iki kartın toplam akımını tek porttan çekmeye çalışır; UNO tarafı yaklaşık 350 mA'e kadar çekebilir.
- [ ] Bant, kâğıt etiket, kablo bağı (kabloları etiketlemek için)
- [ ] Deneme malzemesi: küçük bir bardak su + peçete (su sensörü), çakmak (yalnızca **yakmadan** gaz denemesi için)

### 1.5 İsteğe bağlı / önerilen ekler (takım raporundaki öneriler)

- [ ] Reed switch + mıknatıs (buton yerine gerçek kapı sensörü; Adım A2'de anlatıldı)
- [ ] TIP120 (ya da 2N2222) transistör: fan motoru BC547 için fazla akım çekerse (Adım B6 ve Bölüm 8)
- [ ] Yedek BC547 + 1 kΩ: buzzer'ı transistörle sürmek gerekirse (Adım A1)
- [ ] Adaptörlü USB hub
- [ ] Perfboard (delikli pertinaks): sunumdan önce breadboard devresini kalıcı hâle getirmek için (lehim gerekir)
- [ ] Alev sensörü: pin planında yeri yok, kod desteği yok (Bölüm 8)
- [ ] Yedek LED + 330 Ω: röleye "yük" olarak bağlayıp çektiğini göstermek için (Adım B3)

### 1.6 Raporda olup pin planında yeri olmayan parçalar

Bunlar şimdilik **kurulmayacak**. Neden ve seçenekler [Bölüm 8](#8-bilinen-sınırlamalar)'de.

- [ ] Kırmızı LED (alarm göstergesi): UNO'da boş pin yok. Seçenekler Bölüm 8'de.
- [ ] LM35DZ sıcaklık sensörü: pin planında yeri yok.
- [ ] İvmeölçer (modeli belirsiz): hangi modül kullanacak, takımla netleştir.
- [ ] Maket kutular (Bölüm 7)

### 1.7 Laptop tarafı (diğer modüllerin işi, bilgi için)

- [ ] Laptop (Python köprüsü burada çalışır; şarj aleti de yanında olsun)
- [ ] Mikrofon ve hoparlör: sesli asistan modülüne aittir, Arduino'lara **bağlanmaz**.

---

## 2. Güvenlik kuralları

Bunları ilk gün bir kez oku, her kurulum öncesinde göz gezdir.

- [ ] **220V (şebeke elektriği) bu projede YOK.** Röleye bile prizden gelen bir şey bağlanmaz. Rölenin kontaklarına yalnızca 5V'luk bir LED gibi küçük bir yük bağlanır.
- [ ] **Kablo değiştirmeden önce** kartın USB kablosunu ve harici 5V adaptörünü çıkar. Elektrik varken kablo takarken yanlış deliğe bir an değmek bile kısa devre yapabilir.
- [ ] **Kısa devre kontrolü:** Her yeni bağlantıdan sonra, güç vermeden önce multimetreyi "bip" (süreklilik) ayarına al. 5V rayı ile GND rayı arasını ölç. **Bip ÇALMAMALI.** Çalıyorsa bir yerde 5V GND'ye değiyor; bulmadan güç verme.
- [ ] **Yönü olan parçalar:** LED (uzun bacak +), diyot (çizgili uç katot), elektrolitik kondansatör (çizgili taraf −, uzun bacak +), buzzer (+ işaretli/uzun bacak), transistör (bacak sırası). Elektrolitik kondansatör ters takılırsa şişebilir, patlayabilir. Diyot fan devresinde ters takılırsa transistör yanabilir.
- [ ] **LED'i asla dirençsiz bağlama.** Direnç akımı sınırlar; dirençsiz LED de Arduino pini de zarar görür.
- [ ] **RC522 RFID yalnızca 3.3V ile beslenir.** UNO'nun **3.3V** pinine bağla, 5V'a bağlarsan bozulur.
- [ ] **Motorları ve servoyu Arduino'nun 5V pininden besleme.** Fan, step motor ve servo harici 5V adaptörden beslenir. Bunlar ani akım çeker; Arduino'nun 5V'u (USB) yetmez, kart kendiliğinden yeniden başlar ve laptopla bağlantı kopar.
- [ ] **Harici 5V'un + ucunu Arduino'nun 5V pinine bağlama.** İki kaynağın + uçları birleşirse birbirine akım basabilir. **Yalnızca GND'ler birleştirilir (ortak GND).**
- [ ] **Bir Arduino pininden en fazla ~20 mA çek.** (Mutlak sınır 40 mA ama orada çalışma.) LED'ler dirençle bu sınırın altında kalır. Buzzer için Adım A1'deki nota bak.
- [ ] **D0 ve D1'e hiçbir şey bağlama.** Bu iki pin USB haberleşmesi içindir; bir şey takılıysa program yüklenmez.
- [ ] **MQ-2 ısınır.** İçinde ısıtıcı var; çalışırken üstüne dokunma. Karton ya da plastiğe doğrudan yaslama, etrafında hava boşluğu bırak.
- [ ] **Gaz denemesi:** Çakmağın gazını **yakmadan** 1-2 saniye sensöre yaklaştır. **Asla ateşle deneme.** Sonra odayı havalandır. MQ-2 sertifikalı bir gaz alarm cihazı **değildir**.
- [ ] **Su denemesi:** Bardağı kartlardan uzakta, bir tepside tut. Islak elle devreye dokunma.
- [ ] **Fan pervanesi** dönerken parmağını uzak tut. Step motor uzun süre çalışırsa ılınabilir; bu normaldir.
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

Ucuz klon UNO/NANO kartlarda USB çipi genelde **CH340**'tır. Windows 10/11 bunun
sürücüsünü çoğunlukla kendisi kurar.

- [ ] Kartı USB ile tak. **Aygıt Yöneticisi**'ni aç (Başlat menüsüne sağ tık → Aygıt Yöneticisi) → **Bağlantı noktaları (COM ve LPT)**. Orada `USB-SERIAL CH340 (COM5)` gibi bir satır görmelisin. Orijinal UNO ise `Arduino Uno (COM3)` yazar.
- [ ] Görünmüyorsa, "Diğer aygıtlar" altında sarı ünlemli `USB2.0-Serial` varsa sürücü eksiktir. Sürücüyü yalnızca CH340 çipinin üreticisi **WCH**'nin resmi sitesinden indir (`CH341SER` adlı kurulum). Kurduktan sonra kartı çıkarıp tekrar tak.
- [ ] Hiçbir şey görünmüyorsa (ne COM ne bilinmeyen aygıt): kablo büyük ihtimalle **yalnızca şarj kablosu**. Başka bir kablo dene.

### 3.3 Kartı tanıtma: hangi kart hangi COM portunda?

- [ ] **Kartları tek tek tak.** Önce yalnızca NANO'yu tak, COM numarasını not et. Çıkar, yalnızca UNO'yu tak, onu da not et. Komut satırından da bakabilirsin:

  ```powershell
  & $pio device list
  ```

- [ ] Not al: NANO = `COM__` , UNO = `COM__` (Windows aynı kartı aynı USB girişine takınca genelde aynı numarayı verir.)
- [ ] USB kablolarının uçlarına bant ile "NANO" ve "UNO" yazarak etiketle.

> **Kural:** Parça testlerinde (Bölüm 4) **yalnızca üzerinde çalıştığın kart takılı
> olsun.** Böylece PlatformIO yanlış karta yükleme yapmaz. İki kartı birlikte
> kullanmak Bölüm 6'da.

### 3.4 İlk yükleme: `test_blink` (kablo gerekmez)

Bu test "kart, kablo, sürücü ve yükleme çalışıyor mu?" sorusunun cevabıdır.

**NANO:**

- [ ] Yalnızca NANO takılı. Yükle ve Serial Monitor'u aç:

  ```powershell
  & $pio run -d nano-dugum-b -e test_blink -t upload
  & $pio device monitor -d nano-dugum-b -e test_blink
  ```

  `-d nano-dugum-b` = "proje klasörü bu", `-e test_blink` = "bu env'i kullan",
  `-t upload` = "derle ve karta yükle". Monitörden çıkmak için `Ctrl+C`.
- [ ] Karttaki küçük **L** LED'i yarım saniyede bir yanıp sönüyor.
- [ ] Monitörde `=== test_blink: NANO hazir! ===`, sonra sırayla `LED yandi` / `LED sondu` yazıyor.
- [ ] Yüklemede `not in sync` hatası aldıysan: kartında eski bootloader var. `nano-dugum-b/platformio.ini` içindeki `[nano_ortak]` bölümünde `board = nanoatmega328new` satırını `board = nanoatmega328` yap ve tekrar dene. (Bootloader: kartta hazır duran, USB'den program almayı sağlayan küçük program. Klonlarda iki farklı sürümü olabilir.)

**UNO:**

- [ ] NANO'yu çıkar, yalnızca UNO'yu tak:

  ```powershell
  & $pio run -d uno-dugum-a -e test_blink -t upload
  & $pio device monitor -d uno-dugum-a -e test_blink
  ```

- [ ] L LED'i yanıp sönüyor. Monitörde `=== TEST: BLINK (kart calisiyor mu?) ===`, sonra `LED YANDI` / `LED SONDU` yazıyor.

**VS Code ile aynı iş:** `nano-dugum-b` (ya da `uno-dugum-a`) klasörünü **tek başına**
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

Sıra: **önce NANO** (çıkışlar, sonuçlarını gözle görmesi kolay), **sonra UNO**
(sensörler). Bu sıra `nano-dugum-b/README.md` ve `uno-dugum-a/README.md`'deki
önerilen sırayla aynıdır.

### Bacakları tanıma (bütün adımlar için)

| Parça | Nasıl tanırsın? |
|---|---|
| **LED** | **Uzun bacak = + (anot)**, kısa bacak = − (katot). LED'in alt kenarında düzleştirilmiş taraf − bacaktır. Bacaklar kesilmişse bu düz kenara bak. |
| **RGB LED** (4 bacak) | **En uzun bacak = ortak bacak.** Çoğu 5 mm RGB LED'de sıra: Kırmızı – ORTAK (en uzun) – Yeşil – Mavi. En uzun bacağın tek başına kalan tarafındaki bacak genelde kırmızıdır. Kesin cevabı `test_rgb` verir. |
| **Diyot (1N4007)** | Siyah gövde üzerindeki **gri/beyaz çizgi = katot (−)**. |
| **Elektrolitik kondansatör** | Gövdedeki "−" işaretli **şerit = − bacak**. Uzun bacak +. |
| **BC547 transistör** | Yazılı **düz yüz sana baksın, bacaklar aşağıda**: soldan sağa **C – B – E** (kollektör, taban, emiter). Dikkat: başka transistörlerde sıra farklıdır (örneğin PN2222A'da E-B-C). Emin olmak için parçanın datasheet'ine bak ya da multimetrenin hFE soketiyle dene. |
| **Direnç** | Yönü yok. Renk kodu (4 bantlı, son bant altın): 220 Ω = kırmızı-kırmızı-kahverengi, 330 Ω = turuncu-turuncu-kahverengi, 1 kΩ = kahverengi-siyah-kırmızı, 10 kΩ = kahverengi-siyah-turuncu. 5 bantlı mavi dirençlerde: 220 Ω = kırmızı-kırmızı-siyah-siyah, 330 Ω = turuncu-turuncu-siyah-siyah, 1 kΩ = kahverengi-siyah-siyah-kahverengi, 10 kΩ = kahverengi-siyah-siyah-kırmızı (5. bant tolerans). **En garantisi multimetreyle ölçmek.** |
| **4 bacaklı push buton** | İçeride bacaklar ikişer ikişer bağlıdır. **Çapraz köşedeki iki bacağı** kullanırsan hep doğru olur. |
| **Modüller** (sensör kartları) | Pin adları kartın üstünde yazar (VCC/+, GND/−, OUT/S/AO...). **Sıra modelden modele değişir, hep yazıya bak.** |

---

### 4.0 NANO breadboard'unu hazırla

```
 ┌──────────────────────── BREADBOARD 1 (NANO) ────────────────────────┐
 │ (+) ÜST ray = NANO 5V     <- kırmızı kablo, NANO'nun "5V" pininden   │
 │ (-) ÜST ray = GND         <- siyah kablo, NANO'nun "GND" pininden    │
 │                                                                      │
 │     [====== NANO, orta oluğun İKİ YANINA basılı (USB ucu dışa) ======]│
 │      LED, RGB, butonlar, pot, TTP223, röle bu bölgeye                │
 │                                                                      │
 │ (+) ALT ray = HARİCİ 5V   <- Adım B5'te eklenecek (turuncu kablo)    │
 │ (-) ALT ray = GND         <- Adım B5'te eklenecek                    │
 └──────────────────────────────────────────────────────────────────────┘
   ÜST (-) ile ALT (-) bir kabloyla birleşir  = ORTAK GND   (EVET)
   ÜST (+) ile ALT (+) birleştirilmez                       (ASLA)
```

- [ ] NANO'yu breadboard'un bir ucuna, orta oluğun iki yanına gelecek şekilde, pinler tam oturana kadar bastır.
- [ ] NANO `5V` pini → üst **+** ray (kırmızı kablo).
- [ ] NANO `GND` pini → üst **−** ray (siyah kablo).
- [ ] Ray bölünmüşse iki yarıyı birleştir (Bölüm 0, Dikkat 1).
- [ ] USB takmadan önce: üst + ile üst − arası **bip çalmıyor**.

> NANO'nun pin adları kartın üstünde yazar: `D2`…`D12`, `A0`…`A7`, `5V`, `3V3`, `GND`.
> Kodda `D11` sadece `11` diye geçer.

---

### Adım B1 — Beyaz LED (oda ışığı) → D11

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| NANO `D11` | 330 Ω direncin bir ucu | Direnç akımı ~6 mA'e sınırlar. |
| 330 Ω direncin öbür ucu | Beyaz LED'in **uzun** bacağı (+) | |
| Beyaz LED'in **kısa** bacağı (−) | GND rayı | |

- [ ] Bağlantılar tamam, LED yönü kontrol edildi.

**(b) Yükle:** env `test_led`

```powershell
& $pio run -d nano-dugum-b -e test_led -t upload
& $pio device monitor -d nano-dugum-b -e test_led
```

**(c) Ne görmelisin**

- [ ] Monitörde `=== test_led: Beyaz LED (D11) testi ===`.
- [ ] `Simdi LED yavasca PARLAMALI...` yazınca LED ~2,5 saniyede yavaşça parlıyor. `Simdi LED yavasca SONMELI...` yazınca yavaşça sönüyor. Bu sonsuza kadar tekrar eder.

Yavaş parlama **PWM** sayesindedir: pin saniyede yüzlerce kez açılıp kapanır;
açık kalma oranı arttıkça LED daha parlak görünür.

**(d) Çalışmazsa**

- [ ] Hiç yanmıyor: LED ters mi? (Uzun bacak direnç tarafında olmalı.)
- [ ] Kablo gerçekten `D11`'de mi? (`D10` ya da `D12` ile karıştırmak kolay.)
- [ ] LED'in kısa bacağı GND rayına gidiyor mu? NANO GND'si raya bağlı mı?
- [ ] Direnç ve LED bacakları breadboard'da **aynı sütunda** mı? (Bölüm 0'daki çizim.)
- [ ] Yanıyor ama parlaklık değişmiyor: kablo PWM olmayan bir pine takılı olabilir.

---

### Adım B2 — RGB LED (ruh hâli ışığı) → D3, D5, D6

**Önce ortak anot mu ortak katot mu, onu öğren.** RGB LED'lerin iki türü var:

- **Ortak katot:** en uzun bacak **GND**'ye gider. `config.h`'de `RGB_ORTAK_ANOT 0` (varsayılan).
- **Ortak anot:** en uzun bacak **5V**'a gider. `config.h`'de `RGB_ORTAK_ANOT 1` yapılır.

Nasıl anlarsın? Üç yol var:

1. Ürün sayfasında/paketinde yazıyordur ("common cathode" = ortak katot, "common anode" = ortak anot).
2. **Multimetre (en güvenlisi):** Multimetreyi diyot (▷|) ayarına al. **Kırmızı** probu en uzun bacağa koy, **siyah** probu sırayla diğer üç bacağa değdir. Herhangi birinde LED hafifçe yanıyor ya da ekran "OL" (veya "1") dışında bir sayı gösteriyorsa en uzun bacak + taraftır, yani **ortak anot**. Hiçbirinde olmuyorsa probları ters çevir (siyah en uzun bacakta, kırmızı diğerlerinde). O zaman yanıyorsa **ortak katot**. (Bazı multimetrelerin gerilimi mavi/yeşil rengi yakmaya yetmez; kırmızı renk bacağı genelde yine de tepki verir.)
3. `test_rgb` ile: önce ortak katot varsayıp kur. Hiçbir renk yanmıyorsa ortak anottur (aşağıda (d)'ye bak).

- [ ] LED türü belirlendi: ortak ____ (katot / anot)

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| NANO `D3` | 220 Ω → RGB **kırmızı** (R) bacağı | |
| NANO `D5` | 220 Ω → RGB **yeşil** (G) bacağı | |
| NANO `D6` | 220 Ω → RGB **mavi** (B) bacağı | Her renge **ayrı** direnç. |
| RGB **en uzun** bacak (ortak) | Ortak katotsa → GND rayı. Ortak anotsa → üst **+** ray (NANO 5V). | |

- [ ] Ortak anotsa: `nano-dugum-b/include/config.h` içinde `#define RGB_ORTAK_ANOT 0` satırını `#define RGB_ORTAK_ANOT 1` yap ve kaydet. (Kod bu ayara göre sinyali kendisi ters çevirir.)

**(b) Yükle:** env `test_rgb`

```powershell
& $pio run -d nano-dugum-b -e test_rgb -t upload
& $pio device monitor -d nano-dugum-b -e test_rgb
```

**(c) Ne görmelisin.** Monitör önce ayarı yazar (`Ayar: RGB_ORTAK_ANOT = 0 ...`), sonra 2'şer saniye arayla:

- [ ] `Simdi KIRMIZI yanmali.` → kırmızı
- [ ] `Simdi YESIL yanmali.` → yeşil
- [ ] `Simdi MAVI yanmali.` → mavi
- [ ] `Simdi BEYAZ yanmali.` → beyaza yakın (hafif pembe/mavimsi olması normal)
- [ ] `Simdi KAPALI olmali.` → sönük

**(d) Çalışmazsa**

- [ ] **Hiçbir renk yanmıyor:** LED ortak anot olabilir. USB'yi çıkar, en uzun bacağı GND yerine 5V rayına al, `RGB_ORTAK_ANOT`'u 1 yap, tekrar yükle.
- [ ] **Renkler "ters"** (kırmızı yerine camgöbeği, "KAPALI" adımında beyaz): ortak bacak doğru yerde ama `RGB_ORTAK_ANOT` ayarı yanlış. Ayarı değiştir, tekrar yükle.
- [ ] **Yanlış renk** (KIRMIZI derken mavi yanıyor): renk bacakları karışık. Monitördeki ipucuna bak: KIRMIZI adımında yanlış renk varsa D3 kablosu yanlış bacakta demektir. Kabloları yer değiştir.
- [ ] Bir renk hiç yanmıyor: o kanalın direnci ya da kablosu oturmamış.

---

### Adım B3 — Röle modülü → D2

Röle, küçük bir sinyalle **ayrı bir devreyi** açıp kapatan elektrikli bir
anahtardır. Çekince içinden "tık" sesi gelir. Bizim modül **low level
tetiklidir**: IN pini **LOW (0V) olunca çeker**, HIGH olunca bırakır.

Modülde iki taraf var: **giriş tarafı** (VCC, GND, IN pinleri) ve **kontak
tarafı** (üç vidalı klemens: **NO**, **COM**, **NC**; adlar kartın üstünde
yazar).

- **COM:** ortak uç.
- **NO** (normally open, normalde açık): röle çekince COM'a bağlanır.
- **NC** (normally closed, normalde kapalı): röle bırakınca COM'a bağlanır.

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| Röle `VCC` (ya da `DC+`) | Üst **+** ray (NANO 5V) | Röle bobini ~70–90 mA çeker; USB bunu karşılar. |
| Röle `GND` (ya da `DC-`) | GND rayı | |
| Röle `IN` | NANO `D2` | |
| **Gösterim yükü (isteğe bağlı):** üst + ray (5V) | Röle **COM** vidası | Röle burada yalnızca bir anahtar. |
| Röle **NO** vidası | 330 Ω → LED uzun bacak (+) | |
| LED kısa bacak (−) | GND rayı | |
| Röle **NC** | boş | |

- [ ] Modülde **H/L** yazan bir jumper (atlama teli) varsa **L** konumunda.
- [ ] Modülde **JD-VCC / VCC** jumper'ı varsa yerinde (takılı) kalsın.
- [ ] **220V yok.** Kontak tarafına yalnızca yukarıdaki 5V LED devresi.

**(b) Yükle:** env `test_role`

```powershell
& $pio run -d nano-dugum-b -e test_role -t upload
& $pio device monitor -d nano-dugum-b -e test_role
```

**(c) Ne görmelisin.** 2 saniyede bir:

- [ ] `Role CEKTI (pin LOW): 'tik' sesi + modul uzerindeki LED YANMALI.` → tık sesi, modülün LED'i yanar, yük LED'i yanar.
- [ ] `Role BIRAKTI (pin HIGH): 'tik' sesi + modul uzerindeki LED SONMELI.` → tık sesi, LED'ler söner.
- [ ] Kart açılırken röle kendiliğinden tıklamadı. (Kod pini önce HIGH yapıp sonra çıkış yapıyor.)

**(d) Çalışmazsa**

- [ ] Hiç ses yok: VCC/GND/IN kabloları. Rölenin üstünde **05VDC** yazıyor mu? (12V bobinli röle 5V ile çekmez.)
- [ ] Durumlar ters ("BIRAKTI" yazarken LED yanıyor): modül high-level tetikli olabilir. H/L jumper'ını **L**'ye al. Jumper yoksa modül low-level değildir; takım raporundaki gibi low-level bir modül bul.
- [ ] Röle tıklıyor ama yük LED'i yanmıyor: LED ters mi? NO yerine NC'ye mi bağladın?

---

### Adım B4 — Butonlar, dokunmatik sensör, potansiyometre → A1, A5, A0, A7

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| Buton 1 "mod": bir bacak | NANO `A1` | **Direnç gerekmez.** Kod pinin içindeki direnci (INPUT_PULLUP) açar. |
| Buton 1: **çapraz** köşedeki bacak | GND rayı | |
| Buton 2 "alarmı sustur": bir bacak | NANO `A5` | |
| Buton 2: **çapraz** köşedeki bacak | GND rayı | |
| TTP223 `VCC` | Üst + ray (5V) | |
| TTP223 `GND` | GND rayı | |
| TTP223 `I/O` (ya da `SIG`/`OUT`) | NANO `A0` | Dokununca HIGH verir. |
| Pot kenar bacak 1 | Üst + ray (5V) | |
| Pot kenar bacak 2 | GND rayı | |
| Pot **orta** bacak | NANO `A7` | A7 yalnızca analog okur. |

- [ ] TTP223'ün üstündeki **A** ve **B** lehim noktalarına dokunma, **açık** kalsınlar. (Varsayılan: dokununca HIGH, bırakınca LOW. A kısa devre edilirse çıkış ters döner, B kısa devre edilirse "bas-aç/bas-kapa" moduna geçer; ikisini de istemiyoruz.)

**(b) Yükle:** env `test_girisler`

```powershell
& $pio run -d nano-dugum-b -e test_girisler -t upload
& $pio device monitor -d nano-dugum-b -e test_girisler
```

**(c) Ne görmelisin.** Saniyede 5 satır, örneğin:

```
Mod: serbest | Sustur: serbest | Dokunmatik: yok         | Pot: 512 -> %50
```

- [ ] Buton 1'e basınca `Mod: BASILI`.
- [ ] Buton 2'ye basınca `Sustur: BASILI`.
- [ ] Sensöre dokununca `Dokunmatik: DOKUNULUYOR`.
- [ ] Potu bir uçtan öbür uca çevirince sayı 0'dan 1023'e (`%0`'dan `%100`'e) gidiyor.

**(d) Çalışmazsa**

- [ ] Buton hep `BASILI`: aynı tarafta içeriden bağlı iki bacağı kullanmışsın. Butonu 90° çevir ya da çapraz bacakları kullan.
- [ ] Buton hiç `BASILI` olmuyor: bacağı A1/A5'e mi, öbürü GND'ye mi gidiyor?
- [ ] Dokunmatik kendi kendine değişiyor: TTP223 bağlı değilse A0 "havada" kalır ve gürültü okur. Bağlayınca düzelir.
- [ ] Dokunmatik hiç tepki vermiyor: TTP223 açılışta kendini ayarlar. **Kart açılırken sensöre dokunma**, USB'yi çıkarıp tak ve tekrar dene. A/B lehim noktaları açık mı?
- [ ] Pot ters yönde artıyor: iki **kenar** bacağın kablolarını yer değiştir.
- [ ] Pot değeri ±1-2 oynuyor: normal. Ana program yalnızca en az 3 birimlik değişimde olay gönderir.

---

### Adım B5 — Harici 5V güç hattını kur (fan ve step motordan önce)

Fan, step motor ve servo **harici 5V adaptörden** beslenir.

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| 5V 2A adaptör | DC dişi jak – klemens adaptörüne tak | Klemenste **+** ve **−** yazar. |
| Klemens **+** | NANO breadboard'u **ALT + ray** | Turuncu kablo kullan (Arduino 5V'uyla karışmasın). |
| Klemens **−** | NANO breadboard'u **ALT − ray** | |
| ALT − ray | ÜST − ray (NANO GND) | **Ortak GND.** |
| ALT + ray | **HİÇBİR YERE (üst + raya ASLA)** | |

**(b) Kontrol (multimetreyle, kartın USB'si takılı değilken)**

- [ ] Adaptörü prize tak. Multimetre DC gerilim (V⎓) ayarında: kırmızı prob ALT +, siyah prob ALT −: yaklaşık **+5,0 V** okunuyor. **−5 V** okunuyorsa klemens kabloları ters; düzelt.
- [ ] Adaptörü çıkar. Süreklilik (bip) ayarında: ALT − ile ÜST − arası **bip ÇALIYOR** (ortak GND tamam).
- [ ] ALT + ile ÜST + arası **bip ÇALMIYOR** (+ uçlar ayrı, doğru).
- [ ] ALT + ile ALT − arası **bip ÇALMIYOR** (kısa devre yok).

> **Breadboard güç modülü kullanıyorsan:** Modülün ilgili raya giden jumper'ı
> **5V** konumunda olmalı (3.3V değil). Girişine 6,5–12V adaptör tak. Verebildiği
> akımın sınırlı olduğunu unutma (Bölüm 1.4).

---

### Adım B6 — Fan (DC motor + BC547 + 1N4007 + 100 µF) → D10

**Bu devre neden böyle?**

- Arduino pini en fazla ~20 mA verebilir. Motor ise çok daha fazla akım ister.
  Bu yüzden pin motoru **doğrudan değil**, bir **transistör** üzerinden sürer.
  Transistör burada elektronik bir anahtardır: tabanına (B) giren küçük bir akım
  (~4 mA) kollektör (C) ile emiter (E) arasındaki büyük akımı açar.
- **1 kΩ taban direnci**, pinden transistöre giden akımı sınırlar:
  (5V − 0,7V) / 1000 Ω ≈ 4,3 mA.
- **1N4007 diyot:** Motor bir bobindir. Akımı aniden kesilince (PWM her
  kapandığında) bobin ters yönde bir gerilim sıçraması üretir. Bu sıçrama
  transistörü yakabilir. Motora **ters paralel** bağlanan diyot bu akıma motorun
  içinde dolaşacağı bir yol açar. Normal çalışmada diyottan akım geçmez.
- **100 µF kondansatör:** Motor kalkarken anlık çok akım çeker ve harici 5V hattı
  kısa süre düşebilir. Kondansatör küçük bir "yedek depo" gibi bu düşüşü
  yumuşatır. **Motorun uçlarına DEĞİL, harici +5V ile GND arasına takılır.**

**Şema:**

```
 HARİCİ +5V ●──────┬───────────────────────┬──────────────────────┐
  (ALT + ray)      │                       │                      │
              motor ucu 1          1N4007 çizgili uç       100µF (+) uzun bacak
                   │                  (katot)                     │
                ( M )  DC motor            │               100µF (-) çizgili taraf
                   │               1N4007 çizgisiz uç             │
              motor ucu 2               (anot)                    │
                   │                       │                      │
                   ●───────────────────────┘                      │
                   │                                              │
                   C  kollektör ┐                                 │
 NANO D10 ●─[1K]── B  taban     ├  BC547                          │
                   E  emiter    ┘                                 │
                   │                                              │
 GND (ortak) ●─────┴──────────────────────────────────────────────┘
  (ALT - ray = ÜST - ray = NANO GND)
```

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| Motor ucu 1 | **Harici +5V** (ALT + ray) | Motorun "+" ucu yoksa herhangi biri olur. |
| Motor ucu 2 | BC547 **C** (kollektör) | |
| 1N4007 **çizgili** uç (katot) | Harici +5V (motor ucu 1 ile aynı nokta) | **Çizgi her zaman +5V tarafında.** |
| 1N4007 **çizgisiz** uç (anot) | Motor ucu 2 / BC547 C ile aynı nokta | |
| BC547 **B** (taban, orta bacak) | 1 kΩ direnç → NANO `D10` | |
| BC547 **E** (emiter) | GND rayı | |
| 100 µF **+** (uzun bacak) | Harici +5V (ALT + ray) | Motorun yakınına. |
| 100 µF **−** (çizgili, kısa bacak) | GND rayı | |

- [ ] BC547 bacakları: düz yüz bana bakarken soldan sağa C – B – E. Doğru takıldı.
- [ ] Diyotun çizgisi +5V tarafında. **Diyot ters takılırsa** +5V diyot ve transistör üzerinden doğrudan GND'ye akar ve transistör yanabilir.
- [ ] Kondansatörün çizgili tarafı GND'de.
- [ ] Bip testi: ALT + ile GND arası bip **çalmıyor**.
- [ ] Önce USB'yi tak (NANO), sonra adaptörü.

**(b) Yükle:** env `test_fan`

```powershell
& $pio run -d nano-dugum-b -e test_fan -t upload
& $pio device monitor -d nano-dugum-b -e test_fan
```

**(c) Ne görmelisin**

- [ ] `>>> Hiz ARTIYOR` sonrası `PWM = 0`, `PWM = 15`, … `PWM = 255` satırları saniyede bir geliyor ve fan giderek hızlanıyor.
- [ ] `<<< Hiz AZALIYOR - fanin durdugu PWM'i not et` sonrası fan yavaşlıyor. **Durduğu PWM değerini not et:** ______
- [ ] Bu sayının biraz üstünü (örneğin durduğu 60 ise 75) `nano-dugum-b/include/config.h` içindeki `#define FAN_MIN_PWM 80` satırına yaz. (Bölüm 5.2)
- [ ] Düşük hızda hafif bir vızıltı normaldir: PWM motoru saniyede ~490 kez açıp kapatır.

**(d) Çalışmazsa**

- [ ] **Hiç dönmüyor:** Harici adaptör takılı mı, ALT + rayda 5V var mı? ALT − ile NANO GND birleşik mi (ortak GND)? Transistör bacakları C-B-E doğru mu? Taban direnci gerçekten 1 kΩ mı (10 kΩ ile karıştırmak kolay: 10 kΩ = kahverengi-siyah-**turuncu**)?
- [ ] **Hep tam hızda dönüyor, durmuyor:** C ile E kısa devre olmuş ya da transistör bozulmuş olabilir. Motor ucu 2 yanlışlıkla GND'ye mi gidiyor?
- [ ] **BC547 parmakla dokunulamayacak kadar ısınıyor:** Motor BC547'nin taşıyabileceğinden (~100 mA) fazla akım çekiyor. **Hemen durdur.** TIP120 ile değiştir (Bölüm 8). Aynı devre, yalnızca transistör değişir. TIP120'nin bacakları: yazılı yüz sana bakarken soldan sağa **B – C – E**.
- [ ] **Fan çalışınca NANO resetleniyor** (monitörde başlık yazısı tekrar geliyor): motor yanlışlıkla NANO'nun 5V'una (ÜST + raya) bağlı olabilir ya da adaptör zayıf. Motor ucu 1 **ALT** + rayda olmalı.
- [ ] **Fan ters yöne üflüyor:** Motorun iki kablosunu yer değiştir. **Diyotun yönünü değiştirme**, çizgi hep +5V'ta kalır.
- [ ] (İsteğe bağlı) Fan kart açılırken bir an kıpırdıyorsa: `D10` ile GND arasına 10 kΩ direnç ekleyebilirsin. Kart açılırken pin kısa süre boşta kalır; bu direnç transistörü kapalı tutar.

---

### Adım B7 — Perde step motoru (28BYJ-48 + ULN2003) → D4, D7, D8, D12

**(a) Bağlantı**

| Parça ucu | Nereye | Not |
|---|---|---|
| Motorun beyaz 5 kablolu fişi | ULN2003 kartındaki beyaz yuva | Tek yönde girer, zorlama. |
| ULN2003 `IN1` | NANO `D4` | |
| ULN2003 `IN2` | NANO `D7` | |
| ULN2003 `IN3` | NANO `D8` | |
| ULN2003 `IN4` | NANO `D12` | Sıra önemli! |
| ULN2003 `+` (5–12V yazar) | **Harici +5V** (ALT + ray) | Motor bobin başına ~100 mA, iki bobin birden ~200 mA çekebilir. NANO 5V'una bağlama. |
| ULN2003 `−` | GND rayı | |

- [ ] ULN2003 kartında güç jumper'ı (ON/OFF) varsa takılı.
- [ ] Motorun üstünde **5V** yazıyor.

**(b) Yükle:** env `test_perde`

```powershell
& $pio run -d nano-dugum-b -e test_perde -t upload
& $pio device monitor -d nano-dugum-b -e test_perde
```

**(c) Ne görmelisin**

- [ ] `Simdi ILERI (perde ACILMA yonu) bir tam tur donmeli...` → ULN2003 üstündeki 4 küçük LED (A, B, C, D) hızla sırayla yanıyor, mil ~5 saniyede bir tam tur dönüyor.
- [ ] `Simdi GERI (perde KAPANMA yonu) bir tam tur donmeli...` → ters yönde bir tur dönüyor ve başlangıç noktasına geliyor.
- [ ] Hareket bitince LED'ler sönüyor (bobinlerin elektriği kesiliyor, motor ısınmıyor).

**(d) Çalışmazsa**

- [ ] Motor dönmüyor, sadece titriyor: IN1–IN4 sırası (D4, D7, D8, D12). `config.h`'de `ADIM_ARALIGI_US`'i büyüt (ör. 1200 → 2000; motor yavaşlar ama daha güçlü olur).
- [ ] LED'ler hiç yanmıyor: ULN2003'ün + ve − uçlarına harici 5V geliyor mu? Ortak GND?
- [ ] Perde mekanizmasına takınca "aç" deyince kapanıyor: `config.h`'de `PERDE_TERS_YON`'u 1 yap (kablo sökmeden yönü çevirir).
- [ ] Perdeyi tamamen açmak için bir tur yetmiyor: `PERDE_TAM_ADIM` = gereken tur sayısı × 4096 (Bölüm 5.2).

> **Perdeyi mekanik olarak bağlama fikri:** Milin ucuna küçük bir makara (kalın
> kâğıt rulo, şişe kapağı) yapıştır, perde ipini sar. Kart açıldığında perde
> konumunu **bilmez** ve "kapalı (0)" kabul eder. Bu yüzden kartı başlatmadan önce
> perdeyi elle kapat ya da sonradan `curtain_zero` komutu gönder.

---

### Adım B8 — NANO ana programını yükle ve elle dene (`nano`)

Bütün NANO parçaları takılı. Artık test programları yerine asıl programı yükle.

```powershell
& $pio run -d nano-dugum-b -e nano -t upload
& $pio device monitor -d nano-dugum-b -e nano
```

- [ ] Monitörde ilk satır: `{"type":"hello","node":"B","fw":"1.0.0","proto":1}`
- [ ] Şunları tek tek yaz, her birinden sonra **Enter**. Her komuta önce bir `ack`, durum değişiyorsa hemen ardından bir `state` satırı gelir:

| Yaz | Ne olmalı |
|---|---|
| `{"cmd":"ping"}` | `{"type":"ack","id":0,"ok":true}` |
| `{"cmd":"light","level":50}` | Beyaz LED yarı parlak; state'te `"light":50` |
| `{"cmd":"rgb","r":255,"g":120,"b":0}` | RGB turuncu |
| `{"cmd":"fan","speed":60}` | Fan önce bir an tam güç ("kick-start"), sonra orta hız |
| `{"cmd":"relay","on":true}` | Röle tık, yük LED'i yanar |
| `{"cmd":"curtain","pos":100}` | Motor döner, ~5 sn sonra `{"type":"event","name":"curtain_done","pos":100}` |
| `{"cmd":"curtain","pos":0}` | Perde geri kapanır |
| `{"cmd":"all_off"}` | Işık, RGB, fan kapanır, röle bırakır (perde yerinde kalır) |

- [ ] Butona bas: `{"type":"event","name":"button","which":"mode"}` (ya da `"silence"`).
- [ ] Dokunmatiğe dokun: `{"type":"event","name":"touch","on":true}`.
- [ ] Potu çevir: `{"type":"event","name":"pot","value":57}` gibi satırlar.
- [ ] Monitörü kapat (`Ctrl+C`). **NANO bitti.** Daha fazla komut ve hata örneği: `nano-dugum-b/README.md` bölüm 6.

> JSON'u yazarken düz çift tırnak (`"`) kullan, Türkçe karakter kullanma. Word'den
> kopyalanan eğik tırnaklar `parse` hatası verir.

---

### 4.9 UNO breadboard'unu hazırla

UNO kendi tahtasının yanında durur. Sensörlerin hepsi 5V ve GND ister, ama UNO'da
yalnızca **bir** tane 5V pini var. Bu yüzden 5V ve GND'yi breadboard raylarına
taşıyıp sensörleri raydan besleriz.

```
 ┌────────────── BREADBOARD 2 (UNO sensörleri) ──────────────┐
 │ (+) ÜST ray = UNO 5V     <- UNO "5V" pini (kırmızı)        │
 │ (-) ÜST ray = GND        <- UNO "GND" pini (siyah)         │
 │      sensör modülleri, buzzer, LDR, butonlar, LCD          │
 │ (+) ALT ray = HARİCİ 5V  <- yalnızca servo için (turuncu)  │
 │ (-) ALT ray = GND        <- harici adaptörün GND'si        │
 └────────────────────────────────────────────────────────────┘
   ALT (-) ile ÜST (-) birleşir (ortak GND). + raylar birleşmez.
   RC522 için 3.3V raya değil, doğrudan UNO'nun "3.3V" pinine.
```

- [ ] UNO `5V` → üst + ray. UNO `GND` → üst − ray.
- [ ] Bip testi: üst + ile üst − arası bip **çalmıyor**.
- [ ] (Servo adımına gelince) Harici 5V hattını NANO breadboard'unun ALT raylarından iki kabloyla buraya taşı: ALT + → bu tahtanın ALT +'sı, ALT − → bu tahtanın ALT −'si. Bu tahtanın ALT −'sini ÜST −'ye bağla.

> UNO'nun 5V hattından bütün sensörler birlikte yaklaşık **300–350 mA** çeker.
> En büyük tüketici ~150 mA ile MQ-2'nin ısıtıcısıdır. Bu, USB'nin 500 mA sınırının
> altında kalır. Servo bu yüzden UNO'ya değil harici kaynağa bağlanır.

---

### Adım A1 — Aktif buzzer → D6

**Aktif mi pasif mi?** Aktif buzzer'ın içinde kendi ses devresi vardır: 5V
verince kendisi "biiip" der. Altı genelde siyah dolgu ile kapalıdır, üstünde
çoğu zaman "+" ve bir koruma etiketi olur. Pasif buzzer'ın altında yeşil devre
kartı görünür ve 5V verince yalnızca "tık" der. **Bu proje aktif buzzer ister.**

**Pin akımı notu:** Çıplak aktif buzzer'ların çoğu 5V'ta ~30 mA'e kadar çeker.
Bir Arduino pininden önerilen en fazla akım 20 mA'dir (mutlak sınır 40 mA).

- 3 bacaklı bir buzzer **modülü** (VCC, GND, I/O) kullanıyorsan sorun yok: modülün üstünde zaten bir transistör vardır.
- Çıplak buzzer'ın etiketinde/ürün sayfasında akım 20 mA'den fazla yazıyorsa (ya da bilmiyorsan) aşağıdaki **transistörlü** bağlantıyı kullan. Bu bağlantıda kod değişmez: pin HIGH olunca buzzer öter.

**(a) Bağlantı — seçenek 1: çıplak buzzer, doğrudan (akımı ≤ 20 mA ise)**

| Parça ucu | Nereye |
|---|---|
| Buzzer **+** (uzun bacak / + işaretli) | UNO `D6` |
| Buzzer **−** | GND rayı |

**(a) Bağlantı — seçenek 2: buzzer modülü**

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `GND` | GND rayı |
| `I/O` (ya da `S`/`SIG`) | UNO `D6` |

**(a) Bağlantı — seçenek 3: çıplak buzzer + transistör (yedek BC547 + 1 kΩ)**

```
 Üst + ray (5V) ── buzzer (+)
                   buzzer (-) ── C  (BC547 kollektör)
 UNO D6 ──[1K]──────────────────  B  (taban)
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
- [ ] 4 sn **hızlı kesik**: 200 ms öt / 200 ms sus (yangın/gaz ritmi)
- [ ] 2 sn sessiz
- [ ] 5 sn **yavaş kesik**: 600 / 600 (su baskını ritmi)
- [ ] 3 sn sessiz, sonra baştan

**(d) Çalışmazsa**

- [ ] "Sessiz olmali" yazarken ötüyor, "öt" yazarken susuyor: modülün LOW ile tetikleniyor. `uno-dugum-a/include/config.h`'de `#define BUZZER_OTEN_SEVIYE HIGH` satırını `LOW` yap.
- [ ] Yalnızca "tık" sesi: pasif buzzer takılı. Aktif buzzer ile değiştir.
- [ ] Hiç ses yok: + ve − ters mi? Kablo D6'da mı?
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

### Adım A3 — HC-SR501 PIR hareket sensörü → D3

**(a) Bağlantı.** Beyaz kubbeyi (lens) nazikçe çekip çıkarınca pin adları görünür. Sıra modelden modele değişir, **yazıya bak**. Sonra kubbeyi geri tak.

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `OUT` | UNO `D3` |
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

- [ ] Sürekli `HAREKET VAR`: Sx'i azalt. Sensörü ısıtıcı, güneş alan pencere, klima/fan hava akımından uzak tut. Isınma bitti mi?
- [ ] Hiç tetiklenmiyor: OUT gerçekten D3'te mi? Jumper H'de mi? `HAREKET BITTI`'den sonraki ~3 sn boyunca sensör "kör"dür; bu normaldir.

---

### Adım A4 — DHT11 sıcaklık-nem → D2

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

- [ ] 2 saniyede bir: `Sicaklik: 24.0 C   Nem: %45   (basarili: 3, hata: 0)`.
- [ ] Sensörü avucuna alınca ya da hafifçe nefes verince nem yükseliyor, sıcaklık yavaşça artıyor.

**(d) Çalışmazsa**

- [ ] `OKUNAMADI! Kablolari kontrol et.`: DATA D2'de mi? 5V/GND doğru mu? Çıplak sensörse 10 kΩ var mı?
- [ ] Arada bir `OKUNAMADI` gelip sonra düzeliyorsa sorun değil; ana program art arda 3 hatadan sonra değeri `null` yapar.

---

### Adım A5 — HC-SR04 mesafe sensörü → D4 (Trig), D5 (Echo)

**(a) Bağlantı**

| Modül ucu | Nereye |
|---|---|
| `VCC` | Üst + ray (5V) |
| `Trig` | UNO `D4` |
| `Echo` | UNO `D5` |
| `GND` | GND rayı |

**(b) Yükle:** env `test_mesafe`

```powershell
& $pio run -d uno-dugum-a -e test_mesafe -t upload
& $pio device monitor -d uno-dugum-a -e test_mesafe
```

**(c) Ne görmelisin**

- [ ] Saniyede ~5 satır: `Mesafe: 42 cm   (yanki suresi 2436 us)`.
- [ ] Elini yaklaştır/uzaklaştır, sayı değişiyor. Cetvelle ölç: ±1-2 cm tutuyor.
- [ ] 30 cm'den yakında `<< YAKIN` yazıyor (eşik `YAKLASMA_CM` = 30).
- [ ] Önde 4 m içinde bir şey yoksa `olcum yok (yanki gelmedi...)` yazması normal.

**(d) Çalışmazsa**

- [ ] Hep `olcum yok`: Trig ile Echo yer değiştirmiş olabilir. VCC 5V'ta mı?
- [ ] Değerler zıplıyor: sensör sallanmasın, sabitle. Kumaş gibi yumuşak ya da eğik yüzeyler sesi yutar; kapıya **dik** baksın. Sensör 2 cm'den yakını ölçemez.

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

### Adım A7 — Su seviyesi sensörü → A1

**(a) Bağlantı**

| Modül ucu | Nereye |
|---|---|
| `+` | Üst + ray (5V) |
| `−` | GND rayı |
| `S` | UNO `A1` |

**(b) Yükle:** env `test_su`

```powershell
& $pio run -d uno-dugum-a -e test_su -t upload
& $pio device monitor -d uno-dugum-a -e test_su
```

**(c) Ne görmelisin**

- [ ] Kuru: `Su ham degeri: 12   -> kuru`. **Not et:** ____
- [ ] Bardağa yalnızca **alt ucu** (~1 cm) daldırınca değer yükseliyor (genelde 300–500). **Not et:** ____ Eşik üstündeyse `-> ESIK USTU (ana programda SU BASKINI alarmi)`.
- [ ] Çıkarıp peçeteyle kurulayınca değer düşüyor.

**(d) Çalışmazsa**

- [ ] Hiç değişmiyor: S ucu A1'de mi? `+` 5V'ta mı?
- [ ] Kuruyken bile yüksek: sensör ıslak kalmış; iyice kurula.
- [ ] Not: Bu ucuz sensörler sürekli elektrik altında zamanla paslanır. Prototip için sorun değil. Değerler haftalar içinde kayarsa yeniden kalibre et.

---

### Adım A8 — Ses sensörü → A3

**(a) Bağlantı** (KY-038 benzeri modül; `DO`/`D0` ucu **kullanılmaz**)

| Modül ucu | Nereye |
|---|---|
| `+` / `VCC` | Üst + ray (5V) |
| `G` / `GND` | GND rayı |
| `A0` / `AO` (analog) | UNO `A3` |

**(b) Yükle:** env `test_ses`

```powershell
& $pio run -d uno-dugum-a -e test_ses -t upload
& $pio device monitor -d uno-dugum-a -e test_ses
```

**(c) Ne görmelisin**

- [ ] Her 250 ms'de bir `tepe: 527` gibi bir sayı. Sessizken neredeyse sabit. **Not et:** ____
- [ ] Bir kez alkışla: tepe değeri yükseliyor ve eşiği (600) geçerse `>>> ALKIS! <<<  (deger 712)`. **Alkış tepesini not et:** ____

**(d) Çalışmazsa**

- [ ] Sayı hiç değişmiyor ya da sessizken bile eşiğe çok yakın: modülün üstündeki mavi pot (vida) ile ayar gerekebilir. Ayrıntı `src/testler/test_ses.cpp` dosyasının başındaki açıklamada.
- [ ] Buzzer, fan ve step motor sesleri de "alkış" sayılabilir. Ses sensörünü bunlardan uzağa yerleştir (Bölüm 7).

---

### Adım A9 — MQ-2 gaz sensörü → A0

**İlk kullanım uyarısı:** MQ-2'nin içinde bir ısıtıcı var (~150 mA). Yeni bir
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

**(b) Yükle:** env `test_mq2`

```powershell
& $pio run -d uno-dugum-a -e test_mq2 -t upload
& $pio device monitor -d uno-dugum-a -e test_mq2
```

**(c) Ne görmelisin**

- [ ] 10 saniyede bir: `[30 sn] son 10 sn ortalama: 245  (en dusuk 240, en yuksek 251)  <- henuz isiniyor`.
- [ ] İlk dakikalarda değer yüksek başlayıp yavaşça düşüyor ve oturuyor. Sensör ılık; bu normal.
- [ ] Temiz havada en az 3 dakika sonra ortalama: ____ (Kalibrasyon: Bölüm 5.1)
- [ ] Çakmağın gazını **yakmadan** 1-2 sn yaklaştırınca değer hızla yükseliyor, sonra yavaşça iniyor. Eşiği geçerse `!! ESIK USTU !!`. Sonra odayı havalandır.

**(d) Çalışmazsa**

- [ ] Hep ~0: AO A0'da mı? VCC bağlı mı? Modülün güç LED'i yanıyor mu? Sensör ısınmıyorsa beslemesi yok.
- [ ] Hep çok yüksek (1023'e yakın): sensör yeni ve hiç ısınmamış (uzun süre çalıştır) ya da kablolar karışık (AO yerine VCC'yi okuyor olabilirsin).
- [ ] **Hatırlatma:** MQ-2 alkol, duman, LPG gibi birçok gaza tepki verir, nem ve sıcaklıktan etkilenir. Bu bir **eğitim prototipidir**, gerçek gaz alarmının yerini tutmaz.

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

### Adım A11 — SG90 servo (kilit göstergesi, **Modül 5**) → D8

Servo hareket ederken bir anda birkaç yüz mA çekebilir. Bu yüzden **harici 5V**'tan
beslenir. Önce Bölüm 4.9'daki son maddeyi yap (harici 5V'u UNO breadboard'unun
ALT raylarına taşı, ALT −'yi ÜST −'ye bağla).

**(a) Bağlantı**

| Servo kablosu | Nereye |
|---|---|
| **Kahverengi** (GND) | GND (ortak; harici adaptörün GND'si ile UNO GND'si birleşik) |
| **Kırmızı** (+5V) | **Harici +5V** (UNO breadboard'u ALT + ray) |
| **Turuncu / sarı** (sinyal) | UNO `D8` |

- [ ] Servo kırmızısı **UNO'nun 5V'una değil**, harici 5V'a gidiyor.

**(b) Yükle:** env `test_servo`

```powershell
& $pio run -d uno-dugum-a -e test_servo -t upload
& $pio device monitor -d uno-dugum-a -e test_servo
```

**(c) Ne görmelisin**

- [ ] `Simdi KAPALI konuma gitmeli.` Ardından 3 sn arayla `Simdi ACIK konuma gitmeli: 90 derece` / `Simdi KAPALI konuma gitmeli: 0 derece`.
- [ ] Her hareketten 0,7 sn sonra `(detach: sinyal kesildi, servo artik zorlamiyor)`. Servo artık titremez ve zorlamaz.
- [ ] **Mekanik ipucu:** Servo 0°'deyken (KAPALI) kolu (plastik kanat) "kilitli" konumda olacak şekilde tak. Ana program kart açılırken servoyu bir kez 0°'ye götürür.

**(d) Çalışmazsa**

- [ ] Titriyor, ya da hareket edince UNO resetleniyor: servo UNO'nun 5V'una bağlı ya da ortak GND eksik.
- [ ] Hiç hareket yok: harici adaptör takılı mı? Sinyal D8'de mi?
- [ ] Açılar maket kilidine uymuyor: `config.h`'de `KILIT_KAPALI_ACI` (0) ve `KILIT_ACIK_ACI` (90) değerlerini değiştir.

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

- [ ] Bütün UNO parçaları takılı, **ya da** eksik olanların bayrakları `uno-dugum-a/include/config.h` içinde 0 yapıldı (`OZELLIK_LCD`, `OZELLIK_RFID`, `OZELLIK_SERVO`, `OZELLIK_MQ2`, `OZELLIK_SU`, `OZELLIK_SES`, `OZELLIK_LDR`, `OZELLIK_MESAFE`, `OZELLIK_PIR`).

```powershell
& $pio run -d uno-dugum-a -e uno -t upload
& $pio device monitor -d uno-dugum-a -e uno
```

**Ne görmelisin**

- [ ] İlk satır: `{"type":"hello","node":"A","fw":"1.0.0","proto":1}`.
- [ ] LCD önce `Akilli Ev` / `Dugum A basladi`, sonra durum ekranı: üst satır `Sic 24.0C Nem45%` (DHT'nin ilk okumasına kadar `Sic --.-C Nem--%`), alt satır `Isiniyor 59 sn` (geri sayım). 60 sn sonra `Kapi:Kapali ` (güvenlik modu açıkken sonunda `Koru` yazar).
- [ ] Her 2 saniyede bir `{"type":"state","node":"A",...,"warming":true}` satırı. 60 sn sonra `"warming":false`.
- [ ] Servo kart açılırken bir kez kapalı konuma (0°) gitti.
- [ ] Elini salla (ısınma bittikten sonra): `{"type":"event","name":"motion","on":true}`.
- [ ] Kapı butonuna bas: `{"type":"event","name":"door","open":true}`.
- [ ] HC-SR04'ün önüne 30 cm'den yakına gel: `{"type":"event","name":"approach","dist_cm":25}`.
- [ ] Alkışla: `{"type":"event","name":"clap"}`.
- [ ] Komutlar (yaz + Enter):

| Yaz | Ne olmalı |
|---|---|
| `{"cmd":"ping"}` | `{"type":"ack","id":0,"ok":true}` |
| `{"cmd":"arm","on":true}` | ack + state (`"armed":true`). Şimdi kapı butonuna bas: `{"type":"event","name":"intrusion","src":"door"}` |
| `{"cmd":"siren","on":true}` | Buzzer **sürekli** öter |
| `{"cmd":"silence"}` | Buzzer susar (`"silenced":true`, `"siren":false`) |
| `{"cmd":"arm","on":false}` | Güvenlik modu kapanır |
| `{"cmd":"lcd","l1":"Merhaba","l2":"Dunya","sec":5}` | LCD 5 sn bu yazıyı gösterir |
| `{"cmd":"lock","open":true}` | Servo 90°'ye gider (Modül 5) |

- [ ] Monitörü kapat. **UNO bitti.** Daha fazlası: `uno-dugum-a/README.md` bölüm 10.

---

## 5. Kalibrasyon

Her sensör biraz farklıdır. Eşikleri **kendi sensörüne** ve **sunum yapılacak
odaya** göre seçmelisin. Yöntem hep aynı:

1. Sensörün **normal** durumdaki değerini ölç (temiz hava, kuru, sessiz…).
2. **Olay** durumundaki değerini ölç (gaz, ıslak, alkış…).
3. Eşiği ikisinin **arasına**, olaya yakın bir yere koy.
4. Değeri yaz: ya **kalıcı** olarak `config.h`'ye ya da denemek için **geçici** olarak çalışırken `config` komutuyla.

Bulduğun değerleri [Ek B](#ek-b-kalibrasyon-defteri)'deki tabloya yaz. Raporda da işine yarar.

### 5.1 UNO eşikleri

| Ayar (`uno-dugum-a/include/config.h`) | Varsayılan | Nasıl seçilir | Ölçmek için | Çalışırken değiştirme |
|---|---|---|---|---|
| `GAZ_ESIK` | 400 | Temiz havada en az 3 dk ısınmış sensörün ortalaması **+ 150..250** | `test_mq2` | `{"cmd":"config","gas":380}` / köprüde `esik gaz 380` |
| `SU_ESIK` | 300 | Kuru değer ile ucu ıslak değer arası, ıslağa yakın | `test_su` | `{"cmd":"config","water":320}` / `esik su 320` |
| `ALKIS_ESIK` | 600 | Sessizken tepe ile alkış tepesi arası, alkışa yakın | `test_ses` | `{"cmd":"config","clap":650}` / `esik alkis 650` |
| `YAKLASMA_CM` | 30 | Maket kapının önünde "biri geldi" sayılacak mesafe (5–200) | `test_mesafe` | `{"cmd":"config","approach_cm":40}` / `esik yaklasma 40` |
| `YANGIN_SICAKLIK` | 45 | En fazla **50** (DHT11 0–50 °C ölçer) | `test_dht` | `{"cmd":"config","fire_temp":45}` / `esik yangin 45` |
| `LDR_TERS` | 0 | Elle kapatınca değer **artıyorsa** 1 | `test_ldr` | (yalnızca `config.h`) |

**LDR için eşik yok:** UNO, ışığı yalnızca 0–100 arası `light` değeri olarak
gönderir. "Hava karardı, ışığı aç" kararını laptop verir. Senin işin, odanın
karanlık/aydınlık değerlerini not edip takıma (senaryo motoruna) vermek.

**Ana program çalışırken değerleri görmek:** `uno` yüklüyken Serial Monitor'da 2
saniyede bir gelen `state` satırında `"gas"`, `"water"`, `"light"`, `"sound"`,
`"dist_cm"` değerleri var. Köprü çalışırken `durum` komutu da aynı değerleri
Türkçe gösterir (Bölüm 6).

### 5.2 NANO ayarları

| Ayar (`nano-dugum-b/include/config.h`) | Varsayılan | Ne zaman değiştirirsin | Ölçmek için |
|---|---|---|---|
| `FAN_MIN_PWM` | 80 | Fanın durduğu PWM'in biraz üstü | `test_fan` |
| `FAN_KICK_MS` | 150 | Fan düşük hızda kalkamıyorsa artır | ana program, `{"cmd":"fan","speed":1}` |
| `PERDE_TAM_ADIM` | 4096 | Perde tamamen açılmak için kaç tur gerekiyorsa: tur × 4096 | `test_perde` ile tur say |
| `ADIM_ARALIGI_US` | 1200 | Motor adım kaçırıyor/titriyorsa büyüt | `test_perde` |
| `PERDE_TERS_YON` | 0 | "Aç" deyince perde kapanıyorsa 1 | `test_perde` |
| `RGB_ORTAK_ANOT` | 0 | LED ortak anotsa 1 | `test_rgb` |
| `DEBOUNCE_MS` | 30 | Bir basış iki olay üretiyorsa biraz artır | ana program |

### 5.3 Değeri nereye yazarsın? (iki yol)

**Kalıcı (önerilen, son değerler için):**

- [ ] İlgili `config.h` dosyasını aç, satırı bul, sayıyı değiştir, kaydet:

  ```cpp
  #define GAZ_ESIK 380
  ```

- [ ] Ana programı yeniden yükle (`uno` ya da `nano` env'i). **Yüklemeden değişiklik karta gitmez.**

**Geçici (deneme için, yeniden yüklemeden):**

- UNO'ya Serial Monitor'dan: `{"cmd":"config","gas":380}`. Birden fazlası tek satırda da olur: `{"cmd":"config","gas":380,"water":320,"clap":650}`.
- Köprü çalışırken: `esik gaz 380` (adlar: `gaz`, `su`, `yangin`, `yaklasma`, `alkis`).
- **Bu değişiklik kalıcı değildir:** Kart yeniden başlayınca `config.h`'deki değerlere döner. (Köprü açıkken köprü son `esik` değerlerini hatırlar ve kart yeniden başlayınca geri gönderir. Bu yüzden denemeden sonra eşikleri **mutlaka eski hâline getir**, Bölüm 6.4.)
- Seri port her açıldığında Arduino yeniden başlar. Yani Serial Monitor'u kapatıp açtığında da geçici ayarlar silinir.

---

## 6. Birleştirme ve uçtan uca test

### 6.1 İki kartı laptopa tak ve ana programları yükle

- [ ] İki karta da ana programlar yüklü mü? (Adım B8'de `nano`, Adım A13'te `uno`.) Kalibrasyonda `config.h` değiştiysen ilgili kartı **yeniden yükle**. İki kart takılıyken yüklerken port belirt:

  ```powershell
  & $pio run -d nano-dugum-b -e nano -t upload --upload-port COM5
  & $pio run -d uno-dugum-a  -e uno  -t upload --upload-port COM7
  ```

  (`COM5`/`COM7` yerine Bölüm 3.3'te not ettiğin numaraları yaz.)
- [ ] İki kartı laptopa tak (iki ayrı USB portu ya da adaptörlü hub).
- [ ] Harici 5V adaptör takılı. Ortak GND: NANO GND, UNO GND ve adaptörün GND'si birbirine bağlı.
- [ ] **Bütün Serial Monitor pencereleri kapalı.** (Köprü portu açamazsa `PermissionError` verir.)
- [ ] Perde elle **kapalı** konuma getirildi. Köprü portu açınca kart yeniden başlar ve perdeyi 0 kabul eder.

### 6.2 Python köprüsünü gerçek portlarla çalıştır

```powershell
cd C:\Users\reybe\Desktop\akilli-ev-iot\kopru
.venv\Scripts\python.exe -m akilli_ev --nano COM5 --uno COM7
```

- Portları yazmazsan (`.venv\Scripts\python.exe -m akilli_ev`) köprü bütün COM portlarını kendisi dener ve kartları `hello` mesajından tanır (port başına ~3 sn).
- Ne olup bittiğini (bağlantı, tekrar deneme) görmek için sona `-v` ekle.
- Yalnızca bir kart takılıysa da çalışır; öbürü için uyarı verir.

- [ ] `Akıllı Ev köprüsü hazır. Komutlar için 'yardim', çıkmak için 'cikis' yaz.` yazısını gördün.
- [ ] `yardim` yazınca komut listesi çıktı.

> **Bilmen gereken:** Köprü her başladığında portları açar ve **iki kart da yeniden
> başlar**. UNO'nun 60 saniyelik ısınması da baştan başlar. İlk dakika gaz/yangın
> alarmı ve hareket olayı gelmez; bu normal.

### 6.3 Uçtan uca test listesi

Köprünün komut satırına yazılacak komutlar. Olaylar `  * [UNO] ...` / `  * [NANO] ...`
diye kendiliğinden ekrana düşer.

**Bağlantı ve aktüatörler (NANO)**

- [ ] **T1 Bağlantı:** `durum` → iki kart için de `bağlı`, `fw: 1.0.0`.
- [ ] **T2 Işık komutu:** `isik 80` → `Tamam.`, beyaz LED parlak. `isik kapat` → söner. `isik ac` → yine %80 yanar (son seviyeyi hatırlar).
- [ ] **T3 RGB:** `rgb 255 0 0` → kırmızı. `rgb 0 0 255` → mavi.
- [ ] **T4 Fan:** `fan 50` → fan döner. `fan 0` → durur.
- [ ] **T5 Perde:** `perde 100` → motor döner, birkaç saniye sonra `* [NANO] Perde hedefe ulaştı: %100`. `perde 0` → geri kapanır.
- [ ] **T6 Röle:** `role ac` → tık, yük LED'i yanar. `role kapat`.
- [ ] **T7 Hepsini kapat:** `hepsini kapat` → ışık, RGB, fan, röle kapanır; perde yerinde kalır.
- [ ] **T8 NANO girişleri:** Mod butonuna bas → `* [NANO] Mod butonuna basıldı`. Dokunmatiğe dokun → `Dokunmatik sensöre dokunuldu`. Potu çevir → `Potansiyometre: %57`.

**Sensörler (UNO)**

- [ ] **T9 Isınma:** Başlangıçta `durum` → `Isınma: sürüyor`. 60 sn sonra `bitti`.
- [ ] **T10 Hareket:** (ısınmadan sonra) elini salla → `* [UNO] Hareket algılandı`.
- [ ] **T11 Kapı:** Kapı butonuna bas → `Kapı/pencere AÇILDI`, bırak → `Kapı/pencere kapandı`.
- [ ] **T12 Güvenlik modu:** `guvenlik ac` → kapı butonuna bas → `!!! İZİNSİZ GİRİŞ (kaynak: kapı) !!!`. `siren ac` → buzzer sürekli öter. `sustur` → susar. `guvenlik kapat`.
- [ ] **T13 Yaklaşma:** Elini HC-SR04'e 30 cm'den yakın tut → `Kapıya biri yaklaştı (25 cm)`. Uzaklaşmadan tekrar gelmez (45 cm'nin ötesine gidip dön).
- [ ] **T14 Alkış:** Alkışla → `Alkış algılandı`.
- [ ] **T15 LCD:** `lcd "merhaba" "dunya" 5` → LCD 5 sn bu yazıyı gösterir, sonra durum ekranına döner.
- [ ] **T16 Kilit (Modül 5):** `kilit ac` → servo 90°. `kilit kapat` → 0°.
- [ ] **T17 RFID (Modül 5):** Kartı okut → `RFID kart okutuldu: DEADBEEF`.

**Acil durum alarmları (kart kendi karar verir)**

- [ ] **T18 Gaz eşiği üstü → alarm:** Isınma bittikten sonra çakmak gazını (**yakmadan**) MQ-2'ye yaklaştır. Ya da gerçek gaz kullanmadan dene: `esik gaz 0`. Beklenen: `!!! ACİL DURUM BAŞLADI: GAZ KAÇAĞI !!!`, buzzer **hızlı kesik** (200/200), LCD `!! GAZ KACAGI !!` ve alt satırda gaz değeri.
- [ ] **T19 Sustur butonu:** Alarm öterken NANO'daki **Buton 2 (sustur)**'a bas → `'Alarmı sustur' butonuna basıldı (köprü UNO'ya susturma gönderiyor)`, buzzer susar, LCD alt satırı `Susturuldu 5 dk`. (Komutla da olur: `sustur`.)
- [ ] **T20 Alarmın bitmesi:** Eşiği kalibre ettiğin değere geri al (`esik gaz 380` gibi) ya da gazı dağıt. Değer `eşik − 50`'nin altında 5 sn kalınca `Acil durum bitti: GAZ KAÇAĞI`, buzzer susar, LCD durum ekranına döner.
- [ ] **T21 Su baskını:** Su sensörünün ucunu suya daldır → `ACİL DURUM BAŞLADI: SU BASKINI`, buzzer **yavaş kesik** (600/600), LCD `!! SU BASKINI !!`. Çıkar, kurula → 5 sn sonra biter.
- [ ] **T22 Yangın (isteğe bağlı, ateşsiz):** `esik gaz 0` ve `esik yangin 20` (oda 20 °C'nin üstündeyse) → `ACİL DURUM BAŞLADI: YANGIN`, LCD `!! YANGIN !!`. Sonra **ikisini de geri al**: `esik yangin 45`, `esik gaz 380` (senin değerin).
- [ ] **T23 Laptopsuz alarm:** `cikis` ile köprüyü kapat. UNO'nun USB kablosunu laptoptan çıkar ve UNO'yu bir **telefon şarj adaptörüne** (USB 5V) ya da powerbank'e tak. (UNO'nun yuvarlak girişine 7–12V adaptör de olur.) 60 sn ısınmayı bekle. Su sensörünü suya daldır → buzzer öter, LCD `!! SU BASKINI !!`. **Laptop olmadan da alarm çalışıyor.** (Not: Burada `config.h`'deki eşikler geçerlidir; geçici `esik` değerleri kart yeniden başlayınca silinmiştir. Bazı powerbank'ler az akım çekilince kendiliğinden kapanır; öyle olursa adaptör kullan.)
- [ ] **T24 İnternetsiz çalışma:** Laptopun Wi-Fi'ını kapat, köprüyü yeniden başlat, T2 ve T18'i tekrarla. Modül 2 internet kullanmaz; her şey çalışmalı.
- [ ] **T25 Kablo kopması:** Köprü çalışırken NANO'nun USB'sini çek → `* [NANO] Bağlantı KOPTU (yeniden denenecek)`. Geri tak → `Bağlantı kuruldu` ve `Kart yeniden başladı; kayıtlı ayarlar geri gönderildi`. Işık/RGB/fan/röle eski değerlerine döndü mü bak. Perde geri yüklenmez; bu bilerek böyle yapıldı (`kopru/README.md` bölüm 13).

### 6.4 Testten sonra temizlik

- [ ] Geçici eşikleri geri aldın (`esik gaz ...`, `esik yangin ...`). Ya da köprüyü kapatıp açtın (kartlar `config.h` değerlerine döner).
- [ ] `hepsini kapat`, `guvenlik kapat`, `cikis`.
- [ ] Önce harici adaptörü, sonra USB kablolarını çıkar.

---

## 7. Maket kutuya yerleştirme ve sunum günü

### 7.1 Yerleştirme ipuçları

- [ ] **Önce breadboard'da her şey çalışsın**, sonra kutuya taşı. Taşırken kabloları birer birer sök-tak yapma; mümkünse breadboard'u olduğu gibi kutuya sabitle (çift taraflı bant).
- [ ] **Her kabloyu etiketle:** iki ucuna bant sar, üstüne pin adını yaz (`D10 FAN`, `A0 MQ2`). Sunum günü gevşeyen bir kabloyu 10 saniyede bulursun.
- [ ] **Gevşek kablo kontrolü:** Her kabloyu hafifçe çek. Oynuyorsa tam oturt. Jumper'lar zamanla gevşer; kablo bağı ya da bantla toparla. Uzun süre kalacaksa perfboard'a lehimlemeyi düşün.
- [ ] **Gerilme payı:** USB kablolarını kutuya bantla ya da bağla ki biri kabloya takılınca kart kutudan fırlamasın veya bağlantı kopmasın.
- [ ] **Sensör yerleri:**
  - PIR: Odaya bakan, önü açık bir yerde. Fan ya da ısıtıcıya doğru bakmasın.
  - HC-SR04: Maket kapının önüne **dik** baksın, iki "göz" de açıkta kalsın.
  - LDR: Dış ışığı görsün ama **beyaz LED'in (oda ışığı) ışığını görmesin**. Yoksa "ışık açılınca hava aydınlandı, ışığı kapat" gibi bir döngü oluşabilir.
  - Ses sensörü: Buzzer, fan ve step motordan uzakta. Yoksa bunların sesi "alkış" sayılır.
  - MQ-2: Havalandırma deliği olan bir köşede. Kartona, plastiğe değmesin, çünkü ısınır.
  - Su sensörü: Kutunun "zemini"nde, küçük bir kabın içinde. **Kartlar ve breadboard sudan uzakta ve yüksekte** olsun.
  - DHT11: MQ-2'nin ve motorların yanında değil (onların ısısı ölçümü bozar).
  - Fan: Pervanenin çevresinde boşluk olsun, kablolara çarpmasın. Parmak girmeyecek bir yere koy.
  - Perde: Step motor mili sabit dursun, ip makarada kaymasın.
  - Servo/RFID (Modül 5): Maket kapıda; RFID okuyucu ince bir kartonun arkasına konabilir (1–3 cm okur).
- [ ] UNO ve NANO'nun altına iletken olmayan bir zemin koy (karton olur). Kartın altındaki lehim noktaları metal bir yüzeye değerse kısa devre olur.

### 7.2 Sunum günü kontrol listesi

**Yanına al:**

- [ ] Laptop + şarj aleti
- [ ] 2 USB kablo + **yedek** USB kablo (her türden)
- [ ] Harici 5V adaptör + jak-klemens adaptörü
- [ ] Adaptörlü USB hub (laptopta iki port yoksa)
- [ ] Yedek jumper kablolar, yedek LED/direnç, bant, tornavida, multimetre
- [ ] Su bardağı + peçete (su demosu), çakmak (yalnızca **yakmadan** gaz demosu için; sunum yerinin kurallarına uy)
- [ ] Telefon şarj adaptörü (laptopsuz alarm demosu için)

**Sunumdan önce (en az 15–20 dk erken git):**

- [ ] Kartlara son `nano` ve `uno` programları yüklü (`test_*` değil!).
- [ ] Laptopun uyku modu kapalı. Uyku moduna geçerse USB bağlantısı kopar.
- [ ] Devreyi kur, ortak GND ve harici 5V'u kontrol et.
- [ ] MQ-2'yi **sunum odasında** en az 10 dk ısıt. Gerekirse o odanın havasına göre `esik gaz ...` ile eşiği ayarla.
- [ ] Köprüyü başlat, `durum` ile iki kartın bağlı olduğunu gör.
- [ ] Kısa prova: T2 (ışık), T5 (perde), T12 (güvenlik), T18–T20 (gaz alarmı + sustur), T23 (laptopsuz alarm).
- [ ] Perde başlangıçta kapalı.

**Yedek plan:** Donanımda bir parça çalışmazsa önce o parçanın test env'ini yükleyip
dene. Hiç zaman yoksa, o parçanın bayrağını 0 yapıp (UNO) devam et. Her şey
çökerse `kopru` simülatörü ile (`.venv\Scripts\python.exe -m akilli_ev --sim`)
ya da Wokwi ile (`WOKWI.md`) yazılımı göster.

---

## 8. Bilinen sınırlamalar

- **UNO'da boş pin yok.** D0/D1 USB için ayrılmış, geri kalan her pin dolu. Raporda geçen **kırmızı alarm LED'i** için seçenekler:
  - **Seçenek A (kod değişmez, laptopsuz da çalışır):** Buzzer'ı **modül** ya da **transistör** üzerinden sürüyorsan (Adım A1, seçenek 2 veya 3), `D6`'ya ek olarak `D6 → 1 kΩ → kırmızı LED (+) → LED (−) → GND` bağla. LED buzzer'la birlikte yanıp söner. Çıplak buzzer doğrudan D6'dan besleniyorsa **yapma**, pin akımı sınırı aşılır.
  - **Seçenek B:** NANO'nun boş `D9` pinine bağlamak. NANO programına ve `PROTOKOL.md`'ye yeni bir komut eklemek gerekir (takım kararı). Laptop yoksa çalışmaz.
  - **Seçenek C (kod değişmez):** RGB LED'i alarm anında kırmızı yapmak (`rgb 255 0 0`). Bu kararı laptoptaki senaryo motoru verir; laptop yoksa çalışmaz.
- **LM35DZ için pin planında yer yok.** Kullanılmak istenirse en uygun yer NANO'nun boş `A2` pini. Ama NANO programına ve protokole ekleme gerekir. Ayrıca UNO'daki **yerel** (laptopsuz) yangın kuralı bu sensörü göremez, çünkü sensör başka kartta olur. Avantajı: LM35, DHT11'in ölçemediği 50 °C üstünü ölçebilir.
- **İvmeölçer (model belirsiz):** Kod desteği yok, hangi modülün kullanacağı belli değil. I2C modelse (ör. MPU6050, ADXL345) UNO'nun A4/A5 hattını LCD ile paylaşabilir (adresleri farklı), ama UNO'nun program belleği zaten ~%84 dolu. Analog modelse (ör. ADXL335) NANO'nun boş `A2`, `A3`, `A6` pinleri kullanılabilir. Takımla netleştir.
- **Alev sensörü:** Pin planında yeri ve kod desteği yok. Eklenirse NANO'nun boş analog pinine gider; o zaman da yerel alarmın parçası olmaz.
- **BC547 en fazla ~100 mA taşır.** Küçük DC motorların çoğu, özellikle kalkışta, bundan fazla çeker. Transistör ısınırsa **TIP120** kullan (aynı bağlantı, 1 kΩ taban direnci uygun; bacak sırası B-C-E). TIP120 üzerinde ~1V'tan fazla gerilim düşer, fan biraz daha yavaş döner. **2N2222** de olur ama bacak sırası üreticiye göre değişir (çoğu E-B-C), datasheet'e bak. Daha fazla akım için taban direncini küçültmek gerekebilir. Diğer seçenek "logic level" N-kanal MOSFET'tir.
- **DHT11 yalnızca 0–50 °C ölçer** (±2 °C). Bu yüzden `fire_temp` en fazla 50. Yangın tespiti "gaz yüksek **ve** sıcaklık yüksek" kuralıyla yapılan kaba bir tahmindir.
- **MQ-2 sertifikalı bir gaz dedektörü değildir.** Isınma ister, birçok gaza, neme ve sıcaklığa tepki verir. Eğitim prototipidir.
- **Yerel alarm, UNO'nun elektriğine bağlıdır.** Alarm kararını UNO kendisi verir; laptoptaki program çökse ya da veri bağlantısı kopsa bile buzzer öter. Ama bu kurulumda UNO gücünü **laptopun USB'sinden** alır (harici 5V yalnızca servo ve motorlar içindir, + uçlar birleşmez). USB kablosu çıkarsa ya da laptop kapanıp USB gücünü keserse (bazı laptoplar uykuda da keser) UNO kapanır ve alarm **çalmaz**. Laptoptan bağımsız çalışması gerekiyorsa UNO'nun yuvarlak DC girişine ayrıca **7–12 V adaptör** tak; UNO bu girişle USB arasında kendisi seçim yapar, USB'den veri akışı sürer. (Test T23 bu durumu dener.)
- **Sustur butonu yalnızca laptop açıkken çalışır.** NANO ile UNO doğrudan konuşmaz; butonun mesajını köprü UNO'ya iletir. Laptop yoksa alarm, tehlike bitince kendiliğinden susar.
- **Geçici eşikler ve perde konumu yeniden başlatmada kaybolur.** `config`/`esik` değerleri `config.h`'ye döner; perde konumu 0 kabul edilir.
- **Seri port açılınca kartlar yeniden başlar.** Köprü her başladığında UNO'nun 60 sn'lik ısınması da baştan başlar.
- **HC-SR04** 2 cm'den yakını ve ~4 m'den uzağı ölçemez. Yumuşak/eğik yüzeylerde yanılır.
- **PIR** ısı hareketini görür. Güneş, ısıtıcı ve hava akımı sahte tetikleme yapabilir. Bir hareket bittikten sonra ~3 sn "kör"dür.
- **Su sensörü** zamanla paslanır, değerleri kayabilir.
- **RC522** 3.3V çipidir; UNO'nun 5V sinyalleri resmi olarak sınırın üstündedir (Adım A12 notu).
- **USB güç bütçesi:** UNO tarafı ~350 mA'e kadar çekebilir. Adaptörsüz bir hub'dan iki kartı birlikte beslemek sorun çıkarabilir.

---

## Ek A: Tek bakışta pin tablosu

İki kartın `include/config.h` dosyasıyla birebir aynıdır.

### Düğüm B — Arduino NANO

| Parça | NANO pini | `config.h` adı | Besleme / not |
|---|---|---|---|
| Röle modülü IN | D2 | `PIN_ROLE` | VCC → NANO 5V; low level tetik |
| RGB kırmızı | D3 | `PIN_RGB_KIRMIZI` | 220 Ω |
| Step IN1 | D4 | `PIN_STEP_IN1` | ULN2003 + → harici 5V |
| RGB yeşil | D5 | `PIN_RGB_YESIL` | 220 Ω |
| RGB mavi | D6 | `PIN_RGB_MAVI` | 220 Ω |
| Step IN2 | D7 | `PIN_STEP_IN2` | |
| Step IN3 | D8 | `PIN_STEP_IN3` | |
| Fan (BC547 tabanı, 1 kΩ) | D10 | `PIN_FAN` | Motor → harici 5V; 1N4007 + 100 µF |
| Beyaz LED | D11 | `PIN_ISIK` | 330 Ω |
| Step IN4 | D12 | `PIN_STEP_IN4` | |
| TTP223 I/O | A0 | `PIN_DOKUNMATIK` | VCC → NANO 5V |
| Buton 1 "mod" | A1 | `PIN_BUTON_MOD` | Öbür bacak GND, direnç yok |
| Buton 2 "sustur" | A5 | `PIN_BUTON_SUSTUR` | Öbür bacak GND, direnç yok |
| 10K pot orta bacak | A7 | `PIN_POT` | Kenarlar 5V ve GND |
| **Boş** | D9, D13, A2, A3, A4, A6 | | D0/D1 USB için ayrılmış |

### Düğüm A — Arduino UNO

| Parça | UNO pini | `config.h` adı | Besleme / not |
|---|---|---|---|
| DHT11 DATA | D2 | `PIN_DHT` | 5V |
| HC-SR501 OUT | D3 | `PIN_PIR` | 5V |
| HC-SR04 Trig | D4 | `PIN_TRIG` | 5V |
| HC-SR04 Echo | D5 | `PIN_ECHO` | |
| Aktif buzzer + | D6 | `PIN_BUZZER` | Pin akımı notu: Adım A1 |
| Kapı/pencere butonu | D7 | `PIN_KAPI` | Öbür bacak GND (INPUT_PULLUP) |
| SG90 sinyal | D8 | `PIN_SERVO` | **Harici 5V**, ortak GND |
| RC522 RST | D9 | `PIN_RFID_RST` | **3.3V** |
| RC522 SDA (SS) | D10 | `PIN_RFID_SS` | |
| RC522 MOSI | D11 | (SPI, sabit) | |
| RC522 MISO | D12 | (SPI, sabit) | |
| RC522 SCK | D13 | (SPI, sabit) | |
| MQ-2 AO | A0 | `PIN_MQ2` | 5V, ~150 mA ısıtıcı |
| Su sensörü S | A1 | `PIN_SU` | 5V |
| LDR + 10K orta nokta | A2 | `PIN_LDR` | 5V–LDR–A2–10K–GND |
| Ses sensörü AO | A3 | `PIN_SES` | 5V |
| LCD SDA | A4 | (I2C, sabit) | 5V; adres `LCD_ADRES` |
| LCD SCL | A5 | (I2C, sabit) | |
| **Boş** | yok | | D0/D1 USB için ayrılmış |

---

## Ek B: Kalibrasyon defteri

Bu tabloyu doldur (dosyayı düzenleyerek). Tarih ve ortamı da yaz; sunum odası
farklıysa orada tekrar ölç.

| Sensör | Normal durumdaki değer | Olay durumundaki değer | Seçilen eşik | `config.h`'ye yazıldı mı? | Tarih / ortam |
|---|---|---|---|---|---|
| MQ-2 (temiz hava ortalaması / çakmak gazı) | | | `GAZ_ESIK` = | [ ] | |
| Su (kuru / ucu ıslak) | | | `SU_ESIK` = | [ ] | |
| Ses (sessiz tepe / alkış tepesi) | | | `ALKIS_ESIK` = | [ ] | |
| Mesafe (kapı önü, cm) | | | `YAKLASMA_CM` = | [ ] | |
| LDR `light` (karanlık / gündüz / lamba) | | | (laptopa bildir) | — | |
| DHT11 (oda sıcaklığı) | | | `YANGIN_SICAKLIK` = | [ ] | |
| Fan (durduğu PWM) | | | `FAN_MIN_PWM` = | [ ] | |
| Perde (tam açılma için tur) | | | `PERDE_TAM_ADIM` = | [ ] | |
| RGB türü | | | `RGB_ORTAK_ANOT` = | [ ] | |
| LCD adresi | | | `LCD_ADRES` = | [ ] | |

**Modül 5'e verilecek RFID kart UID'leri:**

| Kart / anahtarlık | UID | Kimin |
|---|---|---|
| 1 | | |
| 2 | | |

**COM portları:** NANO = `COM__`, UNO = `COM__`
