# Seri Haberleşme Protokolü (sürüm 1)

Laptop (beyin) ile iki Arduino kartı arasındaki ortak sözleşme. Firmware, Python köprüsü ve simülatör **bu dosyaya birebir uyar**. Bir şeyi değiştirirsen önce burayı güncelle.

## 1. Genel kurallar

- **Bağlantı:** USB seri, `115200` baud, 8N1.
- **Çerçeve:** Her mesaj tek satırlık bir JSON nesnesidir ve `\n` ile biter. Kart `\r\n` gelirse `\r`'yi yok sayar.
- **Karakterler:** Yalnızca ASCII. Türkçe karakterleri köprü göndermeden önce çevirir (ı→i, ş→s, ğ→g, ü→u, ö→o, ç→c, İ→I …).
- **Uzunluk:** Karta gelen bir satır en fazla **160 bayt** olabilir. Daha uzunsa kart satırın sonuna kadar her şeyi atar ve `err:"too_long"` döner.
- **Anahtar adları:** JSON anahtarları İngilizcedir (raporda geçen `{"cmd":"light",...}` örneğiyle uyumlu).
- **Bilinmeyen alanlar:** Kart, tanımadığı alanları yok sayar. Örneğin `"room":"salon"` gönderilebilir.
- **Açılış:** Seri port açıldığında Arduino yeniden başlar. Kart en geç 2 saniye içinde `hello` gönderir.
- **Hazır olma:** `hello` geldikten sonra kart **en fazla ~1,5 saniye** daha komut işlemeyebilir (UNO bu sırada LCD ve RFID'yi başlatır, yaklaşık 1,2 sn sürer). Köprü bu süre boyunca bekler, ilk komutun ack'i gecikse bile tekrar dener.
- **Hoşgörülü ayrıştırma:** Firmware JSON'u ArduinoJson kütüphanesiyle çözer. Bu kütüphane bazı bozuk satırları da kabul eder: nesneden sonra gelen fazla karakterler (`{"cmd":"ping"}xyz`), tek tırnak, tırnaksız anahtar. Köprü her zaman geçerli JSON gönderdiği için bu bir sorun yaratmaz. Simülatör ise kurala sıkı uyar ve bunlara `parse` döner.

## 2. Komutlar (laptop → kart)

```json
{"id": 17, "cmd": "light", "level": 80}
```

- `cmd` (zorunlu): komut adı.
- `id` (isteğe bağlı): 1–65535 arası tam sayı. Yoksa yanıttaki `id` 0 olur. Serial Monitor'dan elle denerken `id` yazmak gerekmez.
- **Bütün komutlar mutlak değer ayarlar.** "Aç/kapa değiştir" gibi toggle komutu yoktur. Bu sayede yanıt gelmezse aynı komut güvenle tekrar gönderilebilir.

## 3. Kartın gönderdiği mesajlar (kart → laptop)

Her mesajda `type` alanı bulunur.

| `type` | Ne zaman |
|---|---|
| `hello` | Kart açıldığında bir kez gönderilir. |
| `ack` | Her komuta **tam olarak bir** yanıt. |
| `state` | `status` komutundan sonra, durumu değiştiren her başarılı komuttan sonra ve (yalnızca UNO) her 2 saniyede bir. |
| `event` | Bir olay olduğunda (buton, hareket, alarm…). |

### hello
```json
{"type":"hello","node":"B","fw":"1.0.0","proto":1}
```
`node` değeri UNO için `"A"`, NANO için `"B"`.

### ack
```json
{"type":"ack","id":17,"ok":true}
{"type":"ack","id":17,"ok":false,"err":"bad_arg"}
```

| `err` | Anlamı |
|---|---|
| `parse` | Satır geçerli bir JSON nesnesi değil. `id` okunamadığı için `0` döner. |
| `too_long` | Satır 160 baytı geçti. `id` = 0. |
| `no_cmd` | `cmd` alanı yok veya metin değil. |
| `unknown_cmd` | Bu kart bu komutu tanımıyor. |
| `bad_arg` | Zorunlu alan eksik, türü yanlış veya aralık dışında. |
| `disabled` | Özellik derlemede kapatılmış (örn. `OZELLIK_RFID=0`). |

**Sıra:** Komut durumu değiştiriyorsa kart önce `ack`, hemen ardından `state` gönderir.

## 4. Ortak komutlar (iki kart da)

| Komut | Alanlar | Etki |
|---|---|---|
| `ping` | — | Yalnızca `ack` döner. |
| `status` | — | `ack` + `state` döner. |

## 5. Düğüm B: NANO (aktüatörler)

### Komutlar

| Komut | Alanlar | Etki |
|---|---|---|
| `light` | `level` 0–100 (isteğe bağlı), `on` bool (isteğe bağlı) | Beyaz LED parlaklığı. `level` varsa o kullanılır (0 = kapalı). `level` yoksa ve `on:true` ise son sıfır olmayan parlaklık kullanılır (ilk açılışta 100). `on:false` ise 0 olur. İkisi de yoksa `bad_arg`. |
| `rgb` | `r`, `g`, `b` 0–255 (üçü de zorunlu) | Ruh hâli RGB LED'i. |
| `fan` | `speed` 0–100 | Fan hızı. 0 dışındaki değerler `FAN_MIN_PWM`–255 aralığına ölçeklenir. Fan dururken çalıştırılırsa 150 ms tam güçle "kick-start" yapılır. |
| `curtain` | `pos` 0–100 | Perdeyi hedef konuma götürür (0 = kapalı, 100 = açık). Hareket arka planda sürer, `ack` hemen döner. Hedefe varınca `curtain_done` olayı gelir. |
| `curtain_zero` | — | Motoru hareket ettirmeden mevcut konumu 0 (kapalı) kabul eder. Kalibrasyon için kullanılır. |
| `relay` | `on` bool | Röle. Modül "low level" tetiklemelidir: LOW = çekili. |
| `all_off` | — | Işık 0, RGB 0,0,0, fan 0, röle kapalı. Perdeye dokunmaz. |

### state
```json
{"type":"state","node":"B","light":80,"rgb":[255,120,0],"fan":60,"curtain":40,"curtain_target":100,"relay":false,"touch":false,"pot":57}
```
- `curtain`: o anki konum (0–100), `curtain_target`: hedef.
- `pot`: potansiyometre 0–100. `touch`: dokunmatik sensöre dokunuluyor mu.

### Olaylar
```json
{"type":"event","name":"button","which":"mode"}
{"type":"event","name":"button","which":"silence"}
{"type":"event","name":"touch","on":true}
{"type":"event","name":"pot","value":57}
{"type":"event","name":"curtain_done","pos":100}
```
- `button`: Butonlara basıldığı an bir kez gönderilir (debounce 30 ms). `mode` = Buton 1 (A1), `silence` = Buton 2 (A5).
- `pot`: Değer bir önceki gönderilenden en az 3 farklıysa gönderilir, en sık 150 ms'de bir.
- **Not:** NANO bu olaylara kendisi tepki vermez, kararı laptop verir. Örneğin `silence` butonuna basılınca köprü UNO'ya `silence` komutunu yollar.

## 6. Düğüm A: UNO (sensörler, yerel alarm)

### Komutlar

| Komut | Alanlar | Etki |
|---|---|---|
| `arm` | `on` bool | Güvenlik modunu açar/kapatır. Açıkken hareket veya kapı açılması `intrusion` olayı üretir. |
| `siren` | `on` bool | Laptop'un istediği siren (örn. izinsiz giriş). Sürekli öter. |
| `silence` | — | Acil durum alarmını `SUSTURMA_MS` (varsayılan 5 dk) boyunca susturur ve sireni kapatır. Süre bitince tehlike hâlâ sürüyorsa buzzer tekrar öter. |
| `lock` | `open` bool | Servo kilit göstergesi. `OZELLIK_SERVO=0` ise `disabled`. |
| `lcd` | `l1`, `l2` metin (en fazla 16 karakter, fazlası kesilir), `sec` 1–60 (isteğe bağlı, varsayılan 10) | LCD'de geçici mesaj gösterir, sonra durum ekranına döner. Alarm varsa alarm ekranı her zaman önceliklidir. `OZELLIK_LCD=0` ise `disabled`. |
| `config` | `gas` 0–1023, `water` 0–1023, `fire_temp` 0–50, `approach_cm` 5–200, `clap` 0–1023 (hepsi isteğe bağlı, en az biri olmalı) | Eşikleri çalışırken değiştirir (kalibrasyon için). Kalıcı değildir; kart yeniden başlayınca `config.h` değerlerine döner. |

### state (her 2 saniyede bir ve komutlardan sonra)
```json
{"type":"state","node":"A","temp":24.0,"hum":45,"motion":false,"door_open":false,"dist_cm":123,"gas":312,"water":20,"light":64,"sound":80,"armed":false,"alarms":[],"silenced":false,"siren":false,"lock_open":false,"warming":false}
```
- `temp` (°C, ondalıklı), `hum` (%, tam sayı). DHT11 art arda 3 kez okunamazsa ikisi de `null` olur.
- `dist_cm`: HC-SR04 ölçümü yoksa (zaman aşımı) `null`.
- `gas`, `water`, `sound`: ham analog değer (0–1023). `sound`, son 2 saniyedeki en yüksek değerdir.
- `light`: LDR'den gelen ortam ışığı (0–100).
- `alarms`: aktif acil durumlar. `"fire"`, `"gas"`, `"water"` değerlerini alabilir, boş da olabilir.
- `warming`: Açılıştan sonraki ilk `ISINMA_MS` (60 sn) boyunca `true` olur. Bu sürede PIR ve MQ-2 güvenilmez kabul edilir: hareket olayları ve gaz/yangın alarmları üretilmez.
- Derlemede kapatılmış sensörlerin alanları `null` gönderilir.

### Olaylar
```json
{"type":"event","name":"motion","on":true}
{"type":"event","name":"door","open":true}
{"type":"event","name":"approach","dist_cm":25}
{"type":"event","name":"intrusion","src":"motion"}
{"type":"event","name":"alarm","kind":"gas","on":true}
{"type":"event","name":"rfid","uid":"DEADBEEF"}
{"type":"event","name":"clap"}
```
- `approach`: Mesafe `approach_cm` eşiğinin altına art arda 2 ölçüm düşünce bir kez gönderilir. Kişi `approach_cm + 15` cm'nin ötesine geçmeden tekrar gönderilmez. Laptop bu olayı "eve biri geldi, şifre iste" diye yorumlar.
- `intrusion`: Yalnızca `armed` açıkken gelir. `src` değeri `"motion"` veya `"door"` olur.
- `alarm`: Acil durum başladığında `on:true`, bittiğinde `on:false`.
- `rfid`: Kart okutulunca gelir. Aynı kart 2 saniye içinde tekrar okutulursa yeniden gönderilmez. UID'yi doğrulamak laptopun (Modül 5) işidir.

### Yerel acil durum kuralları (laptop olmadan da çalışır)

| Alarm | Koşul | Bitiş |
|---|---|---|
| `fire` | `gas ≥ gas eşiği` **ve** `temp ≥ fire_temp` (ısınma bitmiş olmalı) | Koşul 5 sn boyunca sağlanmazsa |
| `gas` | `gas ≥ gas eşiği` (ısınma bitmiş olmalı) | `gas < eşik − 50` durumu 5 sn sürerse |
| `water` | `water ≥ water eşiği` | `water < eşik − 50` durumu 5 sn sürerse |

- Yangın varken gaz alarmı ayrıca listelenmez; `alarms` dizisinde yalnızca `fire` görünür.
- **Buzzer:** Bastırılmamış (susturulmamış) bir acil durum varsa kesik kesik öter: `fire` ve `gas` için 200 ms aç / 200 ms kapa, `water` için 600/600. `siren` açıksa sürekli öter. Acil durum ritmi sirenden önceliklidir.
- **LCD:** Alarm sürerken `!! YANGIN !!`, `!! GAZ KACAGI !!` veya `!! SU BASKINI !!` yazısı gösterilir.
- **Susturma:** Yeni bir acil durum türü başlarsa susturma iptal olur ve buzzer yeniden öter.
- DHT11 yalnızca 0–50 °C ölçebildiği için `fire_temp` en fazla 50 olabilir (varsayılan 45).
