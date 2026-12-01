# Seri Haberleşme Protokolü (sürüm 1)

Laptop (beyin) ile Arduino UNO arasındaki ortak sözleşme. (Projede tek kart var: UNO, düğüm `"A"`. Eski NANO kartı donanım listesinde olmadığı için kaldırıldı; ışık ve RGB artık UNO'ya bağlı şerit LED ile yapılır.) Firmware, Python köprüsü ve simülatör **bu dosyaya birebir uyar**. Bir şeyi değiştirirsen önce burayı güncelle.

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
| `state` | `status` komutundan sonra, durumu değiştiren her başarılı komuttan sonra ve her 2 saniyede bir. |
| `event` | Bir olay olduğunda (buton, hareket, alarm…). |

### hello
```json
{"type":"hello","node":"A","fw":"1.0.0","proto":1}
```
`node` değeri UNO için `"A"`dır.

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

## 4. Ortak komutlar

| Komut | Alanlar | Etki |
|---|---|---|
| `ping` | — | Yalnızca `ack` döner. |
| `status` | — | `ack` + `state` döner. |

## 5. Düğüm A: UNO (sensörler, yerel alarm, şerit LED)

### Komutlar

| Komut | Alanlar | Etki |
|---|---|---|
| `arm` | `on` bool | Güvenlik modunu açar/kapatır. Açıkken hareket veya kapı açılması `intrusion` olayı üretir. |
| `siren` | `on` bool | Laptop'un istediği siren (örn. izinsiz giriş). Sürekli öter. |
| `silence` | — | Acil durum alarmını `SUSTURMA_MS` (varsayılan 5 dk) boyunca susturur ve sireni kapatır. Süre bitince tehlike hâlâ sürüyorsa buzzer tekrar öter. |
| `light` | `level` 0–100 (isteğe bağlı), `on` bool (isteğe bağlı) | Şerit LED'i beyaz ışık yapar. `level` varsa o kullanılır (0 = kapalı). `level` yoksa ve `on:true` ise son sıfır olmayan parlaklık kullanılır (ilk açılışta 100). `on:false` ise 0 olur. İkisi de yoksa `bad_arg`. Üç renk kanalı da aynı değeri alır. |
| `rgb` | `r`, `g`, `b` 0–255 (üçü de zorunlu) | Şerit LED'in ruh hâli rengi. Şerit tek olduğu için `light` ile `rgb` aynı şeridi sürer; en son gelen komut geçerlidir. |
| `all_off` | — | Şerit LED'i kapatır (0,0,0). "Son sıfır olmayan parlaklık" unutulmaz. |
| `lcd` | `l1`, `l2` metin (en fazla 16 karakter, fazlası kesilir), `sec` 1–60 (isteğe bağlı, varsayılan 10) | LCD'de geçici mesaj gösterir, sonra durum ekranına döner. Alarm varsa alarm ekranı her zaman önceliklidir. `OZELLIK_LCD=0` ise `disabled`. |
| `config` | `gas` 0–1023, `fire_temp` 0–50, `near_cm` 5–200 (hepsi isteğe bağlı, en az biri olmalı) | Eşikleri çalışırken değiştirir (kalibrasyon için). Kalıcı değildir; kart yeniden başlayınca `config.h` değerlerine döner. |

### state (her 2 saniyede bir ve komutlardan sonra)
```json
{"type":"state","node":"A","temp":24.0,"dist_cm":120,"motion":false,"door_open":false,"gas":312,"light":64,"armed":false,"alarms":[],"silenced":false,"siren":false,"lamp":0,"rgb":[0,0,0],"warming":false}
```
- `temp` (°C, ondalıklı). DHT11 art arda 3 kez okunamazsa `null` olur. Nem ölçülmez.
- `dist_cm`: HC-SR04 mesafesi (cm, tam sayı). Yankı gelmezse (önde cisim yok) `null`.
- `gas`: MQ-5 ham analog değeri (0–1023).
- `light`: LDR'den gelen ortam ışığı (0–100). Şerit LED'in kendi durumu `lamp` ve `rgb` alanlarındadır.
- `lamp`: şeridin beyaz ışık seviyesi (0–100). En parlak renk kanalından hesaplanır. `rgb`: şeridin şu anki `[r,g,b]` rengi.
- `alarms`: aktif acil durumlar. `"fire"`, `"gas"`, `"near"` değerlerini alabilir, boş da olabilir.
- `warming`: Açılıştan sonraki ilk `ISINMA_MS` (60 sn) boyunca `true` olur. Bu sürede PIR ve MQ-5 güvenilmez kabul edilir: hareket olayları ve gaz/yangın alarmları üretilmez.
- Derlemede kapatılmış sensörlerin alanları `null` gönderilir.

### Olaylar
```json
{"type":"event","name":"motion","on":true}
{"type":"event","name":"door","open":true}
{"type":"event","name":"intrusion","src":"motion"}
{"type":"event","name":"alarm","kind":"gas","on":true}
{"type":"event","name":"rfid","uid":"DEADBEEF"}
```
- `intrusion`: Yalnızca `armed` açıkken gelir. `src` değeri `"motion"` veya `"door"` olur.
- `alarm`: Acil durum başladığında `on:true`, bittiğinde `on:false`.
- `rfid`: Kart okutulunca gelir. Aynı kart 2 saniye içinde tekrar okutulursa yeniden gönderilmez. UID'yi doğrulamak laptopun (Modül 5) işidir.

### Yerel acil durum kuralları (laptop olmadan da çalışır)

| Alarm | Koşul | Bitiş |
|---|---|---|
| `fire` | `gas ≥ gas eşiği` **ve** `temp ≥ fire_temp` (ısınma bitmiş olmalı) | Koşul 5 sn boyunca sağlanmazsa |
| `gas` | `gas ≥ gas eşiği` (ısınma bitmiş olmalı) | `gas < eşik − 50` durumu 5 sn sürerse |
| `near` | `dist_cm ≤ near_cm` (varsayılan 25; ısınma beklenmez) | `dist_cm > near_cm + 5` ya da yankı yok durumu 5 sn sürerse |

- Yangın varken gaz alarmı ayrıca listelenmez; `alarms` dizisinde yalnızca `fire` görünür.
- **Buzzer:** Bastırılmamış (susturulmamış) bir acil durum varsa alarm sesiyle öter (`fire`, `gas`, `near` için 1800 Hz / 1200 Hz, 180 ms'de bir değişir). `siren` açıksa sürekli öter. Acil durum ritmi sirenden önceliklidir.
- **LCD:** Alarm sürerken `!! YANGIN !!`, `!! GAZ KACAGI !!` veya `!! COK YAKIN !!` yazısı gösterilir.
- **Susturma:** `sustur` komutu ya da D6'daki fiziksel buton. Yeni bir acil durum türü başlarsa susturma iptal olur ve buzzer yeniden öter.
- DHT11 yalnızca 0–50 °C ölçebildiği için `fire_temp` en fazla 50 olabilir (varsayılan 45).

## 6. Kaldırılan komutlar (sürüm notu)

Donanım listesinde NANO, röle, fan, step motor ve servo olmadığı için şu komutlar protokolden çıkarıldı: `fan`, `curtain`, `curtain_zero`, `relay`, `lock`. Ayrıca butonlar, dokunmatik sensör ve potansiyometre olayları (`button`, `touch`, `pot`, `curtain_done`) artık yoktur. Alarmı susturmak için `silence` komutu laptoptan gönderilir.

MQ-5 sensörü LPG ve doğal gaza duyarlıdır (duman için ayrıca ayarlanmamıştır); `gas` eşiği gerçek ölçüme göre `config` komutuyla kalibre edilmelidir.
