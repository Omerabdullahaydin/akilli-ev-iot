# uno-onun-kodu — donanım ekibinin kodu + köprü protokolü

`uno-onun-kodu.ino`, donanım ekibinin test edilmiş Arduino kodudur. Üstüne yalnızca laptoptaki Python köprüsüyle konuşmak için seri JSON protokolü eklendi. Pinler, eşikler, alarm mantığı ve buzzer sesi onun kodundaki gibidir.

## Yükleme (Arduino IDE)
1. Kütüphane Yöneticisi'nden **Adafruit NeoPixel** kur.
2. Kart: Arduino Uno. `uno-onun-kodu.ino` dosyasını aç, yükle.
3. Serial Monitor'ü **115200** baud'a ayarla. Açılışta bir `hello` satırı, sonra 2 sn'de bir `state` satırı görmelisin.
4. Elle komut denemek için monitöre örneğin `{"id":1,"cmd":"rgb","r":255,"g":0,"b":0}` yazıp Enter'a bas. Şerit kırmızı olmalı.

## Onun kodundan farklar
| Ne | Neden |
|---|---|
| Seri hız 9600 → 115200 | Köprü 115200 konuşur |
| Düz metin satırı kapalı (`METIN_CIKTISI 0`) | Köprü her satırı JSON bekler. 1 yaparsan geri gelir ama köprüyle karışır. |
| Şerit rengi değişmedikçe yeniden yazılmıyor | NeoPixel yazarken kesmeler kapanır; seri komut baytları kaçabilir |
| Eşikler değişken (`gazEsikDegeri`, `esikMesafeCm`) | `config` komutu değiştirebilsin; varsayılanlar aynı (400 gaz, 25 cm) |
| Nem modülü (NEM_PIN, D2) koddan çıkarıldı | Donanımdan kalktı; D2 boş |
| Buton kodu `sustur()` fonksiyonuna alındı | Laptop `silence` komutu da kullansın |

## Bu kartta olmayanlar
Sıcaklık, PIR, kapı, LCD, RFID yok. `state`'te `temp: null`, `motion: false`, `door_open: false` gider; `lcd` komutu `disabled` döner. **Termostat sıcaklık sensörü olmadan çalışmaz.**

## Davranış notları
- Laptop şerit komutu (`light`, `rgb`, `all_off`) gelince onun yeşil/mavi ışık otomatiği kapanır; kart yeniden başlayana kadar şerit laptoptan yönetilir. Alarmda şerit her zaman kırmızıdır.
- `silence` onun mantığıyla çalışır: tehlike bitip 2,5 sn geçince alarm yeniden kurulur. PROTOKOL.md'deki "5 dk" süresi uygulanmaz.
- `fire_temp` kabul edilir ama kullanılmaz (sıcaklık sensörü yok). `fire` alarmı üretilmez, yalnızca `gas` ve `near`.
