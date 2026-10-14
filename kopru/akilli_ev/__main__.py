"""
__main__.py — Türkçe etkileşimli komut satırı (deneme ve kalibrasyon aracı).

NASIL ÇALIŞTIRILIR? (kopru klasöründeyken, PowerShell'de)
    .venv\\Scripts\\python.exe -m akilli_ev --sim             # simülatörle (donanımsız)
    .venv\\Scripts\\python.exe -m akilli_ev                   # kartları otomatik bul
    .venv\\Scripts\\python.exe -m akilli_ev --nano COM5 --uno COM7

    "python -m paket_adi" yazınca Python o paketin __main__.py dosyasını
    çalıştırır. Bu dosyanın adı bu yüzden özeldir.

SİSTEMDEKİ GÖREVİ
    Yapay zekâ ve mobil uygulama hazır olmadan önce evi elle kontrol etmek,
    sensörleri izlemek ve eşikleri kalibre etmek için. Cihaz komutları
    komutlar.calistir() üzerinden (yani izin listesinden) çalıştırılır;
    böylece komut satırı da yapay zekâyla aynı yolu kullanır.

OKUMA SIRASI
    main() -> KomutKabugu.isle() -> ayristir() -> olay_metni() / durum_metni()

    ayristir() bilerek ayrı ve "saf" bir fonksiyon: metni alır, (komut adı,
    argümanlar) döndürür; hiçbir karta dokunmaz. Bu sayede testi çok kolaydır.
"""

import argparse
import logging
import math
import shlex
import sys
import time

from . import komutlar, protokol
from .ev import UNO_ACILIS_MESGUL_SN, Ev
from .hatalar import AkilliEvHatasi, BaglantiYok, GecersizArguman, KomutReddedildi, ZamanAsimi

YARDIM_METNI = """\
CİHAZ KOMUTLARI
  durum                     İki kartın son durumunu gösterir
  isik 80 | isik ac | isik kapat
  rgb 255 0 0               RGB LED rengi (kırmızı yeşil mavi, 0-255)
  fan 50                    Fan hızı (0-100)
  perde 100                 Perde konumu (0 kapalı - 100 açık)
  perde sifirla             Perdeyi elle kapattıktan sonra konumu 0 kabul et
  role ac | role kapat
  hepsini kapat             Işık, RGB, fan ve röleyi kapat
  guvenlik ac | guvenlik kapat
  siren ac | siren kapat
  sustur                    Acil durum alarmını 5 dk sustur
  kilit ac | kilit kapat
  lcd "merhaba" "dunya" [sn]   LCD'ye geçici mesaj (varsayılan 10 sn)
  esik gaz 450              Eşik değiştir: gaz, su, yangin, yaklasma, alkis
  yardim | cikis

SİMÜLASYON KOMUTLARI (yalnızca --sim ile)
  sim sicaklik 30 | sim nem 50 | sim gaz 700 | sim su 600
  sim isik 20 | sim mesafe 20 (veya: sim mesafe yok)
  sim ses 700               Kalıcı ses seviyesi (eşik üstünde kalırsa her 0,3 sn alkış)
  sim alkis                 Tek bir el çırpma (kısa, ani ses)
  sim hareket ac/kapat | sim kapi ac/kapat
  sim buton mod | sim buton sustur
  sim dokun (veya: sim dokun ac/kapat) | sim pot 40
  sim kart DEADBEEF         RFID kart okut
  sim reset nano | sim reset uno     Kartı yeniden başlat
  sim zaman 60              Simülasyon saatini 60 sn ileri sar
  sim ekran                 LCD'de ne yazıyor, buzzer ne yapıyor
"""

# "ac"/"kapat" gibi kelimeleri True/False'a çeviren tablo.
AC_KAPAT = {"ac": True, "acik": True, "on": True, "kapat": False, "kapali": False, "off": False}

# "esik gaz 450" -> Ev.esik_ayarla(gaz=450). Sol: yazılan kelime, sağ: argüman adı.
ESIK_ADLARI = {
    "gaz": "gaz",
    "su": "su",
    "yangin": "yangin_sicaklik",
    "yaklasma": "yaklasma_cm",
    "alkis": "alkis",
}

ALARM_ADLARI = {"fire": "YANGIN", "gas": "GAZ KAÇAĞI", "water": "SU BASKINI"}


# =============================================================================
# AYRIŞTIRMA (metin -> komut)
# =============================================================================
def _kelime(metin: str) -> str:
    """Kullanıcının yazdığı kelimeyi sadeleştirir: "Aç" -> "ac"."""
    return protokol.ascii_yap(metin).lower()


def _tam_sayi(metin: str, ne: str) -> int:
    try:
        return int(metin)
    except ValueError:
        # "from None": asıl ValueError'ı gizle; kullanıcıya sadece bizim mesajımız görünsün.
        raise GecersizArguman(f"{ne} bir tam sayı olmalı, yazılan: {metin!r}") from None


def _ondalik_sayi(metin: str, ne: str) -> float:
    try:
        # Türkçede ondalık ayıracı virgüldür ("30,5"); Python nokta bekler.
        deger = float(metin.replace(",", "."))
    except ValueError:
        raise GecersizArguman(f"{ne} bir sayı olmalı, yazılan: {metin!r}") from None
    # float("nan") ("sayı değil") ve float("inf") (sonsuz) Python'da HATA VERMEZ;
    # ama bunlar gerçek bir ölçü değildir. Örneğin "sim zaman nan" simülasyon
    # saatini kalıcı olarak bozardı. math.isfinite: sayı sonlu mu?
    if not math.isfinite(deger):
        raise GecersizArguman(f"{ne} sonlu bir sayı olmalı, yazılan: {metin!r}")
    return deger


def _ac_kapat(metin: str, ne: str) -> bool:
    kelime = _kelime(metin)
    if kelime not in AC_KAPAT:
        raise GecersizArguman(f"{ne} için 'ac' veya 'kapat' yaz, yazılan: {metin!r}")
    return AC_KAPAT[kelime]


def _adet_kontrol(parcalar: list, adet: int, kullanim: str) -> None:
    """Komuttan sonra tam 'adet' kelime yazılmış mı?"""
    if len(parcalar) != adet:
        raise GecersizArguman(f"Kullanım: {kullanim}")


def ayristir(satir: str) -> tuple:
    """Bir komut satırını (komut_adi, argumanlar) çiftine çevirir.

    Örnekler:
        "isik 80"            -> ("isik_ayarla", {"seviye": 80})
        'lcd "a b" "c"'      -> ("lcd_yaz", {"satir1": "a b", "satir2": "c"})
        "sim gaz 700"        -> ("sim_gaz", {"deger": 700})
        ""                   -> ("bos", {})
    Hatalı yazımda Türkçe mesajlı GecersizArguman fırlatır.
    """
    # Windows PowerShell, komutları borudan (|) gönderirken metnin başına
    # görünmez bir "BOM" işareti (\ufeff) koyabiliyor. Onu siliyoruz; yoksa ilk
    # komut "\ufeffyardim" olur ve tanınmaz.
    satir = satir.replace("\ufeff", "")
    # shlex.split: metni boşluklardan böler ama tırnak içini tek parça sayar.
    try:
        parcalar = shlex.split(satir)
    except ValueError:
        raise GecersizArguman("Tırnak işareti kapatılmamış") from None
    if not parcalar:
        return ("bos", {})

    komut = _kelime(parcalar[0])
    geri = parcalar[1:]          # komut adından sonraki kelimeler

    if komut in ("yardim", "help", "?"):
        return ("yardim", {})
    if komut in ("cikis", "exit", "quit", "q"):
        return ("cikis", {})
    if komut == "durum":
        return ("durum", {})

    if komut == "isik":
        _adet_kontrol(geri, 1, "isik 80 | isik ac | isik kapat")
        if _kelime(geri[0]) in AC_KAPAT:
            return ("isik_ayarla", {"acik": _ac_kapat(geri[0], "isik")})
        return ("isik_ayarla", {"seviye": _tam_sayi(geri[0], "Işık seviyesi")})

    if komut == "rgb":
        _adet_kontrol(geri, 3, "rgb 255 0 0")
        return ("rgb_ayarla", {"r": _tam_sayi(geri[0], "Kırmızı"),
                               "g": _tam_sayi(geri[1], "Yeşil"),
                               "b": _tam_sayi(geri[2], "Mavi")})

    if komut == "fan":
        _adet_kontrol(geri, 1, "fan 50")
        return ("fan_ayarla", {"hiz": _tam_sayi(geri[0], "Fan hızı")})

    if komut == "perde":
        _adet_kontrol(geri, 1, "perde 100 | perde sifirla")
        if _kelime(geri[0]) == "sifirla":
            return ("perde_sifirla", {})
        return ("perde_ayarla", {"konum": _tam_sayi(geri[0], "Perde konumu")})

    if komut == "role":
        _adet_kontrol(geri, 1, "role ac | role kapat")
        return ("role_ayarla", {"acik": _ac_kapat(geri[0], "role")})

    if komut == "hepsini":
        _adet_kontrol(geri, 1, "hepsini kapat")
        if _kelime(geri[0]) != "kapat":
            raise GecersizArguman("Kullanım: hepsini kapat")
        return ("hepsini_kapat", {})

    if komut == "guvenlik":
        _adet_kontrol(geri, 1, "guvenlik ac | guvenlik kapat")
        return ("guvenlik_modu", {"acik": _ac_kapat(geri[0], "guvenlik")})

    if komut == "siren":
        _adet_kontrol(geri, 1, "siren ac | siren kapat")
        return ("siren", {"acik": _ac_kapat(geri[0], "siren")})

    if komut == "sustur":
        _adet_kontrol(geri, 0, "sustur")
        return ("alarm_sustur", {})

    if komut == "kilit":
        _adet_kontrol(geri, 1, "kilit ac | kilit kapat")
        return ("kilit", {"acik": _ac_kapat(geri[0], "kilit")})

    if komut == "lcd":
        if len(geri) < 1 or len(geri) > 3:
            raise GecersizArguman('Kullanım: lcd "ust satir" "alt satir" [saniye]')
        argumanlar = {"satir1": geri[0]}
        if len(geri) >= 2:
            argumanlar["satir2"] = geri[1]
        if len(geri) == 3:
            argumanlar["sure"] = _tam_sayi(geri[2], "Süre")
        return ("lcd_yaz", argumanlar)

    if komut == "esik":
        _adet_kontrol(geri, 2, "esik gaz 450   (gaz, su, yangin, yaklasma, alkis)")
        ad = _kelime(geri[0])
        if ad not in ESIK_ADLARI:
            raise GecersizArguman(f"Bilinmeyen eşik: {geri[0]!r}. Seçenekler: {', '.join(ESIK_ADLARI)}")
        return ("esik_ayarla", {ESIK_ADLARI[ad]: _tam_sayi(geri[1], "Eşik değeri")})

    if komut == "sim":
        return _sim_ayristir(geri)

    raise GecersizArguman(f"Bilinmeyen komut: {parcalar[0]!r}")


def _sim_ayristir(geri: list) -> tuple:
    """'sim ...' komutlarını ayrıştırır."""
    if not geri:
        raise GecersizArguman("Kullanım: sim <ne> <değer>   ('yardim' ile listeye bak)")
    alt = _kelime(geri[0])
    degerler = geri[1:]

    if alt == "sicaklik":
        _adet_kontrol(degerler, 1, "sim sicaklik 30")
        return ("sim_sicaklik", {"deger": _ondalik_sayi(degerler[0], "Sıcaklık")})
    if alt in ("nem", "gaz", "su", "isik", "ses", "pot"):
        _adet_kontrol(degerler, 1, f"sim {alt} <sayı>")
        return ("sim_" + alt, {"deger": _tam_sayi(degerler[0], alt)})
    if alt == "mesafe":
        _adet_kontrol(degerler, 1, "sim mesafe 20 | sim mesafe yok")
        if _kelime(degerler[0]) == "yok":
            return ("sim_mesafe", {"deger": None})
        return ("sim_mesafe", {"deger": _tam_sayi(degerler[0], "Mesafe")})
    if alt in ("hareket", "kapi"):
        _adet_kontrol(degerler, 1, f"sim {alt} ac | sim {alt} kapat")
        return ("sim_" + alt, {"acik": _ac_kapat(degerler[0], alt)})
    if alt == "buton":
        _adet_kontrol(degerler, 1, "sim buton mod | sim buton sustur")
        hangisi = _kelime(degerler[0])
        if hangisi == "mod":
            return ("sim_buton", {"hangisi": "mode"})
        if hangisi == "sustur":
            return ("sim_buton", {"hangisi": "silence"})
        raise GecersizArguman("Kullanım: sim buton mod | sim buton sustur")
    if alt == "dokun":
        if not degerler:
            return ("sim_dokun", {"acik": None})       # kısa dokunuş
        _adet_kontrol(degerler, 1, "sim dokun | sim dokun ac | sim dokun kapat")
        return ("sim_dokun", {"acik": _ac_kapat(degerler[0], "dokun")})
    if alt == "alkis":
        _adet_kontrol(degerler, 0, "sim alkis")
        return ("sim_alkis", {})
    if alt == "kart":
        _adet_kontrol(degerler, 1, "sim kart DEADBEEF")
        return ("sim_kart", {"uid": degerler[0]})
    if alt == "reset":
        _adet_kontrol(degerler, 1, "sim reset nano | sim reset uno")
        kart = _kelime(degerler[0])
        if kart not in ("nano", "uno"):
            raise GecersizArguman("Kullanım: sim reset nano | sim reset uno")
        return ("sim_reset", {"kart": kart})
    if alt == "zaman":
        _adet_kontrol(degerler, 1, "sim zaman 60")
        saniye = _ondalik_sayi(degerler[0], "Süre")
        if saniye < 0:
            raise GecersizArguman("Zaman geri sarılamaz")
        return ("sim_zaman", {"saniye": saniye})
    if alt == "ekran":
        _adet_kontrol(degerler, 0, "sim ekran")
        return ("sim_ekran", {})
    raise GecersizArguman(f"Bilinmeyen simülasyon komutu: {geri[0]!r}")


# =============================================================================
# EKRANA YAZDIRMA
# =============================================================================
def _evet_hayir(deger, evet: str, hayir: str) -> str:
    if deger is None:
        return "--"
    if deger:
        return evet
    return hayir


def olay_metni(olay: dict) -> str:
    """Bir olay sözlüğünü Türkçe, okunabilir bir satıra çevirir."""
    if olay.get("dugum") == protokol.DUGUM_NANO:
        kaynak = "NANO"
    else:
        kaynak = "UNO"
    ad = olay.get("name")

    if olay.get("type") == "kopru":
        if ad == "baglanti":
            return f"[{kaynak}] Bağlantı {'kuruldu' if olay.get('bagli') else 'KOPTU (yeniden denenecek)'}"
        if ad == "yeniden_basladi":
            return f"[{kaynak}] Kart yeniden başladı; kayıtlı ayarlar geri gönderildi"
        return f"[{kaynak}] Köprü olayı: {olay}"

    if ad == "button":
        if olay.get("which") == "silence":
            metin = "'Alarmı sustur' butonuna basıldı (köprü UNO'ya susturma gönderiyor)"
        else:
            metin = "Mod butonuna basıldı"
    elif ad == "touch":
        metin = "Dokunmatik sensöre dokunuldu" if olay.get("on") else "Dokunmatik sensör bırakıldı"
    elif ad == "pot":
        metin = f"Potansiyometre: %{olay.get('value')}"
    elif ad == "curtain_done":
        metin = f"Perde hedefe ulaştı: %{olay.get('pos')}"
    elif ad == "motion":
        metin = "Hareket algılandı" if olay.get("on") else "Hareket bitti"
    elif ad == "door":
        metin = "Kapı/pencere AÇILDI" if olay.get("open") else "Kapı/pencere kapandı"
    elif ad == "approach":
        metin = f"Kapıya biri yaklaştı ({olay.get('dist_cm')} cm)"
    elif ad == "intrusion":
        kaynak_adi = {"motion": "hareket", "door": "kapı"}.get(olay.get("src"), olay.get("src"))
        metin = f"!!! İZİNSİZ GİRİŞ (kaynak: {kaynak_adi}) !!!"
    elif ad == "alarm":
        tur = ALARM_ADLARI.get(olay.get("kind"), olay.get("kind"))
        if olay.get("on"):
            metin = f"!!! ACİL DURUM BAŞLADI: {tur} !!!"
        else:
            metin = f"Acil durum bitti: {tur}"
    elif ad == "rfid":
        metin = f"RFID kart okutuldu: {olay.get('uid')}"
    elif ad == "clap":
        metin = "Alkış algılandı"
    else:
        metin = f"Bilinmeyen olay: {olay}"
    return f"[{kaynak}] {metin}"


def _baslik(ad: str, bilgi: dict) -> str:
    if not bilgi["bagli"]:
        durum = "BAĞLI DEĞİL"
    else:
        durum = "bağlı"
    satir = f"{ad}: {durum} | port: {bilgi['port']} | fw: {bilgi['fw']}"
    if bilgi["son_guncelleme"] is not None:
        once = time.time() - bilgi["son_guncelleme"]
        satir += f" | son güncelleme: {once:.1f} sn önce"
    return satir


def durum_metni(durum: dict) -> str:
    """Ev.durum() çıktısını okunabilir çok satırlı metne çevirir."""
    satirlar = [_baslik("NANO (aktüatörler)", durum["nano"])]
    d = durum["nano"]["durum"]
    if d:
        rgb = d.get("rgb") or ["-", "-", "-"]
        satirlar.append(f"  Işık: %{d.get('light')}   RGB: {rgb[0]},{rgb[1]},{rgb[2]}   "
                        f"Fan: %{d.get('fan')}   Röle: {_evet_hayir(d.get('relay'), 'açık', 'kapalı')}")
        satirlar.append(f"  Perde: %{d.get('curtain')} (hedef %{d.get('curtain_target')})   "
                        f"Dokunmatik: {_evet_hayir(d.get('touch'), 'dokunuluyor', 'yok')}   "
                        f"Pot: %{d.get('pot')}")
    else:
        satirlar.append("  (henüz durum bilgisi yok)")

    satirlar.append(_baslik("UNO (sensörler)", durum["uno"]))
    d = durum["uno"]["durum"]
    if d:
        sicaklik = "--" if d.get("temp") is None else f"{d.get('temp')} °C"
        nem = "--" if d.get("hum") is None else f"%{d.get('hum')}"
        mesafe = "ölçüm yok" if d.get("dist_cm") is None else f"{d.get('dist_cm')} cm"
        # Alarm kodlarını ("gas") Türkçe adlara ("GAZ KAÇAĞI") çevir.
        alarm_adlari = []
        for alarm in d.get("alarms") or []:
            alarm_adlari.append(ALARM_ADLARI.get(alarm, alarm))
        alarm_metni = ", ".join(alarm_adlari) if alarm_adlari else "yok"
        satirlar.append(f"  Sıcaklık: {sicaklik}   Nem: {nem}   Gaz: {d.get('gas')}   "
                        f"Su: {d.get('water')}   Ortam ışığı: %{d.get('light')}   Ses: {d.get('sound')}")
        satirlar.append(f"  Mesafe: {mesafe}   Hareket: {_evet_hayir(d.get('motion'), 'var', 'yok')}   "
                        f"Kapı: {_evet_hayir(d.get('door_open'), 'açık', 'kapalı')}   "
                        f"Kilit: {_evet_hayir(d.get('lock_open'), 'açık', 'kilitli')}")
        satirlar.append(f"  Güvenlik modu: {_evet_hayir(d.get('armed'), 'AÇIK', 'kapalı')}   "
                        f"Alarmlar: {alarm_metni}   "
                        f"Susturuldu: {_evet_hayir(d.get('silenced'), 'evet', 'hayır')}   "
                        f"Siren: {_evet_hayir(d.get('siren'), 'AÇIK', 'kapalı')}   "
                        f"Isınma: {_evet_hayir(d.get('warming'), 'sürüyor', 'bitti')}")
    else:
        satirlar.append("  (henüz durum bilgisi yok)")
    return "\n".join(satirlar)


# =============================================================================
# KOMUT KABUĞU
# =============================================================================
class KomutKabugu:
    """Kullanıcının yazdığı satırları çalıştıran nesne.

    yaz: çıktıyı nereye yazacağı (varsayılan print). Testler bunun yerine bir
         listeye ekleyen fonksiyon verir; böylece çıktıyı kontrol edebilirler.
    olay_bekleme: simülasyon komutlarından sonra, oluşan olaylar ekrana
         düşsün diye beklenecek süre (sn).
    """

    def __init__(self, ev: Ev, yaz=print, olay_bekleme: float = 0.3):
        self.ev = ev
        self.yaz = yaz
        self.olay_bekleme = olay_bekleme

    def olayi_yazdir(self, olay: dict) -> None:
        """Ev.olay_dinle'ye verilen geri çağırma (olay dağıtıcı thread'inde çalışır)."""
        self.yaz("  * " + olay_metni(olay))

    def isle(self, satir: str) -> bool:
        """Bir satırı çalıştırır. Programdan çıkılmalıysa False döndürür."""
        try:
            ad, argumanlar = ayristir(satir)
        except GecersizArguman as hata:
            self.yaz(f"Anlaşılmadı: {hata}   ('yardim' yazarak komutları görebilirsin)")
            return True

        if ad == "bos":
            return True
        if ad == "cikis":
            return False
        if ad == "yardim":
            self.yaz(YARDIM_METNI)
            return True
        if ad == "durum":
            self.yaz(durum_metni(self.ev.durum(tazele=True)))
            return True
        # str.startswith: metin şu ön ekle mi başlıyor?
        if ad.startswith("sim_"):
            self._sim_calistir(ad, argumanlar)
            return True

        self._cihaz_komutu(ad, argumanlar)
        return True

    def _cihaz_komutu(self, ad: str, argumanlar: dict) -> None:
        # Komut satırını kullanan kişi evin sahibi/geliştiricisidir ve komutu
        # kendi eliyle yazmıştır; bu yüzden kritik komutlarda onay verilmiş
        # sayıyoruz (onaylandi=True). Yapay zekâ ise onaylandi=False ile çağırır.
        try:
            komutlar.calistir(self.ev, ad, argumanlar, onaylandi=True)
        except KomutReddedildi as hata:
            aciklama = protokol.HATA_ACIKLAMALARI.get(hata.err, "")
            self.yaz(f"Kart komutu reddetti: {hata.err} ({aciklama})")
        except ZamanAsimi:
            self.yaz("Kart cevap vermedi (zaman aşımı). Kabloyu ve gücü kontrol et.")
        except BaglantiYok as hata:
            self.yaz(f"Kart bağlı değil: {hata}")
        except AkilliEvHatasi as hata:
            self.yaz(f"Hata: {hata}")
        else:
            # try bloğunda hata çıkmazsa "else" bloğu çalışır.
            self.yaz("Tamam.")

    def _sim_calistir(self, ad: str, argumanlar: dict) -> None:
        sim = self.ev.simulasyon
        if sim is None:
            self.yaz("'sim' komutları yalnızca --sim ile başlatınca çalışır.")
            return
        bekleme = self.olay_bekleme
        try:
            if ad == "sim_sicaklik":
                sim.uno.sicaklik_ayarla(argumanlar["deger"])
            elif ad == "sim_nem":
                sim.uno.nem_ayarla(argumanlar["deger"])
            elif ad == "sim_gaz":
                sim.uno.gaz_ayarla(argumanlar["deger"])
            elif ad == "sim_su":
                sim.uno.su_ayarla(argumanlar["deger"])
            elif ad == "sim_isik":
                sim.uno.ortam_isigi_ayarla(argumanlar["deger"])
            elif ad == "sim_ses":
                sim.uno.ses_ayarla(argumanlar["deger"])
            elif ad == "sim_alkis":
                sim.uno.alkis()
            elif ad == "sim_mesafe":
                sim.uno.mesafe_ayarla(argumanlar["deger"])
            elif ad == "sim_hareket":
                sim.uno.hareket_ayarla(argumanlar["acik"])
            elif ad == "sim_kapi":
                sim.uno.kapi_ayarla(argumanlar["acik"])
            elif ad == "sim_kart":
                sim.uno.kart_okut(argumanlar["uid"])
            elif ad == "sim_buton":
                sim.nano.buton_bas(argumanlar["hangisi"])
            elif ad == "sim_dokun":
                if argumanlar["acik"] is None:
                    sim.nano.dokun()
                else:
                    sim.nano.dokunma_ayarla(argumanlar["acik"])
            elif ad == "sim_pot":
                sim.nano.pot_ayarla(argumanlar["deger"])
            elif ad == "sim_reset":
                # Geri yükleme komutlarına ve "yeniden başladı" olayına zaman tanı
                # ki ekrana bir sonraki komuttan ÖNCE düşsünler. UNO, gerçek kart
                # gibi hello'dan sonra ~1,2 sn meşgul olduğu ve köprü bu süreyi
                # beklediği için UNO'da daha uzun bekliyoruz.
                if argumanlar["kart"] == "nano":
                    sim.nano.yeniden_baslat()
                    bekleme = max(bekleme, 0.5)
                else:
                    sim.uno.yeniden_baslat()
                    bekleme = max(bekleme, UNO_ACILIS_MESGUL_SN + 0.5)
            elif ad == "sim_zaman":
                sim.zamani_ilerlet(argumanlar["saniye"])
            elif ad == "sim_ekran":
                satir1, satir2 = sim.uno.lcd_ekrani()
                self.yaz(f"  LCD   : [{satir1:<16}]")
                self.yaz(f"          [{satir2:<16}]")
                self.yaz(f"  Buzzer: {sim.uno.buzzer_durumu()}")
                self.yaz(f"  UNO açılalı {sim.uno.calisma_suresi():.1f} sn; "
                         f"ısınma {'sürüyor' if sim.uno.isinmada_mi(sim.saat.simdi()) else 'bitti'}")
                return
        except ValueError as hata:
            self.yaz(f"Simülasyon hatası: {hata}")
            return
        self.yaz("Tamam (simülasyon).")
        # Olaylar başka bir thread'de ekrana yazılıyor; kısa bir bekleme, onların
        # bir sonraki komuttan önce görünmesini sağlar.
        if bekleme > 0:
            time.sleep(bekleme)


# =============================================================================
# GİRİŞ NOKTASI
# =============================================================================
def _konsolu_hazirla() -> None:
    """Türkçe karakterler yüzünden çökmeyi önler.

    Çıktı bir dosyaya/boruya yönlendirilince Windows bazen Türkçe harfleri
    kodlayamaz ve program UnicodeEncodeError ile çöker. errors="replace"
    kodlanamayan harfi "?" yapar; çökme olmaz.
    """
    for akis in (sys.stdout, sys.stderr, sys.stdin):
        try:
            akis.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    # line_buffering=True: her satır hemen ekrana gitsin. Çıktı bir boruya
    # yönlendirilince Python normalde satırları biriktirip toplu yazar; o zaman
    # log satırları (stderr) ile normal çıktı (stdout) karışık sırada görünür.
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass


def main(argv=None) -> int:
    """Programın başladığı yer. argv: komut satırı argümanları (testler için)."""
    # argparse: "--sim", "--nano COM5" gibi argümanları okuyan hazır modül.
    ayristirici = argparse.ArgumentParser(
        prog="python -m akilli_ev",
        description="Akıllı Ev köprüsü — etkileşimli komut satırı")
    ayristirici.add_argument("--sim", action="store_true",
                             help="Donanım olmadan simülatörle çalış")
    ayristirici.add_argument("--nano", help="NANO'nun portu, örn. COM5")
    ayristirici.add_argument("--uno", help="UNO'nun portu, örn. COM7")
    ayristirici.add_argument("-v", "--ayrintili", action="store_true",
                             help="Ayrıntılı log (bağlantı, tekrar deneme...)")
    argumanlar = ayristirici.parse_args(argv)

    _konsolu_hazirla()
    logging.basicConfig(
        level=logging.INFO if argumanlar.ayrintili else logging.WARNING,
        format="  [log %(levelname)s] %(message)s")

    try:
        if argumanlar.sim:
            ev = Ev.simulator_ile()
        else:
            print("Kartlara bağlanılıyor (otomatik arama birkaç saniye sürebilir)...")
            ev = Ev.seri_porttan(argumanlar.nano, argumanlar.uno)
    except AkilliEvHatasi as hata:
        print(f"Başlatılamadı: {hata}")
        return 1

    kabuk = KomutKabugu(ev)
    ev.olay_dinle(kabuk.olayi_yazdir)

    print("Akıllı Ev köprüsü hazır. Komutlar için 'yardim', çıkmak için 'cikis' yaz.")
    if argumanlar.sim:
        print("SİMÜLASYON MODU: Gerçek kart yok, sahte NANO ve UNO kullanılıyor.")
        print("Not: UNO açılıştan sonraki 60 sn 'ısınma'dadır; bu sürede gaz/yangın")
        print("alarmı ve hareket olayı üretmez. Beklemek istemezsen 'sim zaman 60' yaz.")

    # Girdi bir dosyadan/borudan geliyorsa (isatty False) istem işaretini
    # basmayıp komutu ekrana yazıyoruz; böylece çıktı okunaklı bir kayıt olur.
    etkilesimli = sys.stdin.isatty()
    try:
        while True:
            try:
                satir = input("akilli-ev> " if etkilesimli else "")
            except EOFError:          # girdi bitti (Ctrl+Z / boru sonu)
                break
            satir = satir.replace("\ufeff", "")   # PowerShell'in BOM işareti (ayristir'a bak)
            if not etkilesimli:
                print(f"> {satir}")
            if not kabuk.isle(satir):
                break
    except KeyboardInterrupt:         # Ctrl+C
        print()
    finally:
        ev.kapat()
    print("Görüşürüz.")
    return 0


# Bu dosya doğrudan çalıştırılırsa (python -m akilli_ev) main()'i çağır.
# Başka bir dosya "import" ederse çalıştırma (testler böyle import eder).
if __name__ == "__main__":
    sys.exit(main())
