"""
simulator.py — Donanım yokken iki Arduino kartını taklit eden "sahte kartlar".

SİSTEMDEKİ GÖREVİ
    Elinde henüz Arduino yok; ama köprüyü, yapay zekâyı ve mobil uygulamayı
    şimdiden denemek istiyorsun. Bu dosyadaki SimNano ve SimUno sınıfları,
    gerçek firmware'in (uno-dugum-a/ ve nano-dugum-b/ klasörlerindeki C++
    kodunun) PROTOKOL.md'ye göre yaptığı işleri bellekte taklit eder:
      * Kendisine gelen JSON satırlarını okur, ack/state/event satırları üretir.
      * Hata kodları (parse, too_long, no_cmd, unknown_cmd, bad_arg, disabled).
      * NANO: ışık kuralları, RGB, fan, röle, perdenin ZAMANLA ilerlemesi,
        butonlar, dokunmatik, potansiyometre.
      * UNO: sensörler (DHT11'in 2 sn'de bir okunması dahil), yerel acil durum
        alarmları (yangın/gaz/su, histerezis, 5 sn bitiş, 60 sn ısınma),
        susturma, siren, yaklaşma, izinsiz giriş, RFID, alkış, LCD'de yazan
        metin (firmware'deki ekran.cpp ile aynı kalıplar) ve buzzer'ın ritmi.
      * UNO açılışta hello'yu gönderdikten sonra ~1,2 sn LCD'yi ve RFID'i
        başlatır; bu sürede komut işlemez (aşağıda "AÇILIŞ MEŞGULİYETİ").

    Köprü (dugum.py), karşısında gerçek kart mı simülatör mü olduğunu BİLMEZ.
    Aradaki farkı tasima.py'deki SimTasima gizler. Gerçek donanım gelince
    sadece SimTasima yerine SeriTasima kullanılır; geri kalan kod aynen çalışır.

GERÇEK KARTTAN BİLİNEN FARKLAR (simülatör bunları BİLEREK taklit etmez)
    * Fan PWM ölçeklemesi ve "kick-start", röle tık sesi gibi elektriksel
      ayrıntılar protokolde görünmediği için yok.
    * LCD gerçek kartta en sık 1 sn'de bir yenilenir; simülatörde her an günceldir.
    * Firmware'in kullandığı ArduinoJson kütüphanesi bazı BOZUK satırlara karşı
      PROTOKOL.md'den daha hoşgörülüdür: nesneden sonra gelen fazlalığı
      ('{"cmd":"ping"}xyz'), tek tırnağı ve tırnaksız anahtarları kabul eder.
      Simülatör ise PROTOKOL.md'ye uyar ve bunlara "parse" der. Köprü her zaman
      kusursuz JSON gönderdiği için bu fark yalnızca elle yazılan satırlarda görünür.

KİMLER KULLANIYOR?
    tasima.py (SimTasima) -> satir_al(), cikis_satiri_al(), guncelle()
    ev.py (Ev.simulator_ile) -> SimNano ve SimUno nesneleri oluşturur
    __main__.py -> "sim gaz 700" gibi komutlarla sensör değerlerini değiştirir
    tests/ -> davranışları sahte saatle (Saat(gercek=False)) adım adım test eder

OKUMA SIRASI
    1) Saat sınıfı (zaman nasıl taklit ediliyor)
    2) SimKart (iki kartın ortak işleri: satır okuma, ack, hata kodları)
    3) SimNano, 4) SimUno

ZAMAN NASIL İŞLİYOR? (önemli)
    Gerçek kart loop() içinde sürekli döner ve millis() ile zamana bakar.
    Simülatörde bunun karşılığı guncelle() fonksiyonudur: "şimdiye kadar
    geçen süreyi işle" demektir. Saat ileri sarıldıysa (örn. 60 sn), guncelle()
    aradaki süreyi 0,05 sn'lik küçük adımlarla tek tek işler; böylece "gaz 5 sn
    boyunca eşiğin altında kaldı" gibi kurallar, gerçek kartta olduğu gibi çalışır.

KAVRAM: THREAD (iş parçacığı) ve KİLİT (Lock)
    Bir program aynı anda birden çok işi "iş parçacıkları" ile yapabilir.
    Burada köprünün okuma thread'i guncelle()'yi çağırırken, ana program da
    satir_al() ile komut gönderebilir. İkisi aynı anda aynı değişkeni
    değiştirirse veri bozulabilir. Kilit (Lock), "aynı anda yalnızca bir
    thread bu bloğa girebilir" demektir:
        with self._kilit:
            ...   # buraya aynı anda tek thread girer, diğeri kapıda bekler
    RLock (yeniden girilebilir kilit): kilidi tutan thread aynı kilidi
    TEKRAR alabilir. Bizde satir_al() kilidi alıp içinden guncelle()'yi
    çağırıyor; guncelle() de kilidi alıyor. Normal Lock olsaydı thread kendi
    kendini bekleyip sonsuza dek kilitlenirdi.

AÇILIŞ MEŞGULİYETİ (yalnızca UNO)
    Gerçek UNO'nun setup() fonksiyonu sırayla şunu yapar: hello gönder, sonra
    LCD'yi başlat (kütüphanenin içinde ~1,05 sn bekleme var) ve RFID'i başlat.
    loop() ancak bunlar bitince başlar; yani hello'dan sonraki ~1,2 sn boyunca
    kart gelen komutları OKUMAZ. Baytlar kaybolmaz: Arduino'nun seri alım
    tamponunda (UNO'da 256 bayt, platformio.ini'ye bak) bekler ve loop()
    başlayınca işlenir. Simülatör de aynısını yapar: acilis_mesgul_sn süresince
    gelen baytları bir tamponda biriktirir, süre bitince işler. Bu sürede
    sensörler de okunmaz, olay ve state gönderilmez (loop() çalışmıyor).
    Köprü (dugum.py) bu yüzden UNO'nun hello'sundan sonra ~1,5 sn bekleyip
    ondan sonra komut gönderir.
"""

import json
# math: matematik fonksiyonları. Burada math.isfinite() kullanılıyor: sayı
# "sonlu" mu? (NaN = "sayı değil" ve inf = sonsuz değerlerini reddetmek için).
import math
import queue
import random
import threading
import time

from . import protokol
from .hatalar import GecersizArguman

# =============================================================================
# FIRMWARE AYARLARININ KOPYASI
# =============================================================================
# Gerçek kartta bu değerler config.h dosyasındadır. Simülatörün kartla aynı
# davranması için aynı değerleri burada tutuyoruz. config.h'de bir değeri
# değiştirirsen buradakini de değiştir.

ISINMA_SN = 60.0              # açılıştan sonra PIR ve MQ-2 güvenilmez (ISINMA_MS)
SUSTURMA_SN = 300.0           # silence komutunun etkisi 5 dk sürer (SUSTURMA_MS)
ALARM_BITIS_SN = 5.0          # alarmın bitmesi için koşulun 5 sn sağlanmaması gerekir
ALARM_HISTEREZIS = 50         # gaz/su alarmı "eşik - 50"nin altına inince bitmeye başlar
PERIYODIK_DURUM_SN = 2.0      # UNO her 2 sn'de bir state gönderir
MESAFE_OLCUM_ARALIGI_SN = 0.15  # HC-SR04 ölçüm sıklığı (MESAFE_ARALIK_MS)
YAKLASMA_ART_ARDA_OLCUM = 2   # approach için eşiğin altında art arda 2 ölçüm
YAKLASMA_HISTEREZIS_CM = 15   # tekrar approach için approach_cm + 15'in ötesine geçmeli
RFID_TEKRAR_SN = 2.0          # aynı kart 2 sn içinde tekrar bildirilmez
ALKIS_BEKLEME_SN = 0.3        # iki "clap" olayı arasında en az 300 ms (ALKIS_BEKLEME_MS)
POT_ESIK = 3                  # pot olayı için en az 3 birim değişim
POT_EN_SIK_SN = 0.15          # pot olayı en sık 150 ms'de bir
# Perde: NANO config.h'de PERDE_TAM_ADIM = 4096 adım, adımlar arası 1200 µs
# -> tam açılma 4096 * 0,0012 ≈ 4,9 sn.
PERDE_TAM_SURE_SN = 4.9
HCSR04_MAKS_CM = 400          # HC-SR04 bundan uzağı ölçemez (yankı gelmez -> null)
DHT_OKUMA_ARALIGI_SN = 2.0    # DHT11 2 sn'de bir okunur (DHT_ARALIK_MS); ilk okuma açılıştan 2 sn sonra
DHT_HATA_LIMITI = 3           # art arda 3 okuma hatasından sonra temp/hum null olur
SUSTURMA_DK_SN = 60.0         # LCD'deki "Susturuldu 5 dk" yazısı için: 1 dakika = 60 sn

# UNO açılışta hello'dan sonra bu kadar süre komut işlemez (LCD ~1,05 sn +
# RFID ~0,1 sn). Yukarıdaki "AÇILIŞ MEŞGULİYETİ" açıklamasına bak.
UNO_ACILIS_MESGUL_SN = 1.2
# UNO'nun seri ALIM tamponu (platformio.ini: SERIAL_RX_BUFFER_SIZE=256).
# Kart meşgulken gelen baytlar burada bekler; tampon dolarsa fazlası kaybolur.
UNO_ALIM_TAMPONU_BAYT = 256
# Açılışta LCD'de "Akilli Ev / Dugum A basladi" yazısı en fazla bu kadar kalır
# (ilk yenilemeye kadar: LCD_YENILEME_MS = 1000).
LCD_ACILIS_YAZISI_SN = 1.0

# UNO'nun açılıştaki eşikleri (config.h'deki varsayılanlar). config komutu
# bunları geçici olarak değiştirir; kart yeniden başlayınca buraya döner.
VARSAYILAN_ESIKLER = {
    "gas": 400,          # GAZ_ESIK: MQ-2 ham değeri (0-1023)
    "water": 300,        # SU_ESIK: su sensörü ham değeri (0-1023)
    "fire_temp": 45,     # YANGIN_SICAKLIK: °C (DHT11 en fazla 50 ölçer)
    "approach_cm": 30,   # YAKLASMA_CM: bu mesafenin altına girilince "yaklaşma"
    "clap": 600,         # ALKIS_ESIK: ses sensörü ham değeri; bunu geçen ses = alkış
}

# guncelle() saati bu büyüklükte adımlarla ilerletir.
ADIM_SN = 0.05
# Çok büyük bir ileri sarmada (örn. 1 saat) adım sayısı bu sınırı aşmasın diye
# adım otomatik büyütülür; aksi hâlde program uzun süre meşgul kalırdı.
EN_FAZLA_ADIM_SAYISI = 4000

# LCD'de alarm ekranı yazıları (PROTOKOL.md 6. bölüm). Öncelik sırası: yangın > gaz > su.
LCD_ALARM_YAZILARI = {"fire": "!! YANGIN !!", "gas": "!! GAZ KACAGI !!", "water": "!! SU BASKINI !!"}


# =============================================================================
# SAAT
# =============================================================================
class Saat:
    """Simülatörün zamanı. İki çalışma şekli var:

    Saat()             -> gerçek zamanla ilerler (komut satırı için). ilerlet(60)
                          ile ek olarak 60 sn ileri sarılabilir.
    Saat(gercek=False) -> SAHTE saat (testler için). Zaman, ilerlet() çağrılmadıkça
                          HİÇ ilerlemez. Böylece "60 sn ısınma" gibi şeyleri test
                          ederken gerçekten 60 sn beklememiz gerekmez.

    Zamanı neden "enjekte edilebilir" (dışarıdan verilebilir) yaptık? Kartları
    oluştururken hangi saati kullanacaklarını biz söylüyoruz: testte sahte,
    komut satırında gerçek. Kartların kodu iki durumda da aynı kalıyor.
    """

    def __init__(self, gercek: bool = True):
        self._gercek = gercek
        self._kayma = 0.0
        # time.monotonic(): bilgisayar saati değiştirilse bile geri gitmeyen,
        # sadece süre ölçmek için kullanılan saat (saniye cinsinden).
        self._baslangic = time.monotonic()
        self._kilit = threading.Lock()

    @property
    def gercek(self) -> bool:
        """Saat kendiliğinden (gerçek zamanla) akıyor mu? Sahte saatte False.

        @property: saat.gercek diye parantezsiz okunur ama dışarıdan
        değiştirilemez (atama yapılırsa hata verir).
        """
        return self._gercek

    def simdi(self) -> float:
        """Simülasyon başladığından beri geçen süre (saniye)."""
        with self._kilit:
            if self._gercek:
                return time.monotonic() - self._baslangic + self._kayma
            return self._kayma

    def ilerlet(self, saniye: float) -> None:
        """Saati verilen saniye kadar ileri sarar (geri sarmak yasak).

        NaN ("sayı değil") ve sonsuz değerler de yasak: saat bir kez NaN olursa
        NaN ile yapılan her karşılaştırma False döndüğü için (NaN < 5 de,
        NaN >= 5 de False) alarm bitişi, susturma süresi, periyodik state gibi
        zamana bağlı hiçbir kural bir daha çalışmazdı.
        """
        if not math.isfinite(saniye) or saniye < 0:
            raise ValueError("Saat geri sarilamaz; sure sonlu ve 0 veya daha buyuk olmali")
        with self._kilit:
            self._kayma += saniye


# =============================================================================
# ORTAK KART (SimNano ve SimUno'nun atası)
# =============================================================================
class SimKart:
    """İki kartın ortak davranışı: satır okuma, komut ayıklama, ack, hello.

    KALITIM: SimNano ve SimUno bu sınıftan türer ("class SimNano(SimKart)").
    Ortak işler burada BİR KEZ yazılır. Karta özel işler için alt sınıflar şu
    fonksiyonları kendi bildikleri gibi yazar (buna "ezmek/override" denir):
        _ortami_kur, _karti_sifirla, _komutu_uygula, _adim, _durum_mesaji
    """

    # Sınıf değişkeni: bütün nesneler için ortak. Alt sınıflar "A" veya "B" yapar.
    DUGUM = "?"
    FW_SURUMU = "1.0.0-sim"
    # Kart meşgulken gelen baytların bekleyebileceği alım tamponu (bayt).
    # Arduino'nun varsayılanı 64; UNO bunu 256 yapar (SimUno ezer).
    ALIM_TAMPONU_BAYT = 64

    def __init__(self, saat: Saat | None = None, kayip_orani: float = 0.0,
                 rastgele_tohum: int | None = None, acilis_mesgul_sn: float = 0.0):
        # "saat if saat is not None else Saat()": saat verildiyse onu, verilmediyse
        # yeni bir gerçek saat kullan.
        self.saat = saat if saat is not None else Saat()
        self._kilit = threading.RLock()

        # Açılıştan (hello'dan) sonra kartın komut işleyemediği süre (sn).
        # 0 = hiç beklemez (NANO). UNO'da gerçek kart ~1,2 sn meşguldür.
        # DİKKAT: Sahte saatte (Saat(gercek=False)) zaman kendiliğinden akmaz;
        # orada 0'dan büyük verirsen komutlar ancak saat.ilerlet() ile işlenir.
        self.acilis_mesgul_sn = acilis_mesgul_sn
        # Kart meşgulken gelen baytlar (gerçek kartta: donanımın alım tamponu).
        self._mesgulken_gelenler = b""

        # queue.Queue: thread'ler arasında güvenle veri aktaran bir kuyruk.
        # Kartın "gönderdiği" satırlar buraya girer; SimTasima buradan okur.
        # (Gerçek kartta bunun karşılığı USB kablosundan giden baytlardır.)
        self._cikis = queue.Queue()

        # Henüz \n ile bitmemiş yarım satır burada birikir.
        self._girdi_tamponu = b""
        self._tampon_tasti = False

        # --- Hat kaybı taklidi (tekrar deneme testleri için) ---
        # kayip_orani: 0.0 = hiç kayıp yok, 0.2 = gelen her komut satırının ve
        # giden her ack'in %20 ihtimalle "kablodan kaybolması".
        self.kayip_orani = kayip_orani
        # random.Random(tohum): aynı tohumla hep aynı "rastgele" sayılar gelir;
        # böylece testler her çalıştırmada aynı sonucu verir.
        self._rastgele = random.Random(rastgele_tohum)
        self._dusurulecek_komut_sayisi = 0
        self._dusurulecek_ack_sayisi = 0

        # Test kolaylığı: kartın işlediği her komut buraya eklenir.
        self.alinan_komutlar = []

        # Zaman takibi
        self._son_zaman = None   # guncelle()'nin en son işlediği an
        self._an = 0.0           # şu an işlenen adımın zamanı
        self._acilis_zamani = 0.0

        # Fiziksel dünyayı kur (sıcaklık, butonlar...). Bunlar kart yeniden
        # başlasa da değişmez; çünkü odanın sıcaklığı kartın resetinden etkilenmez.
        self._ortami_kur()
        # Kartı "açılmış" hâle getir (hello gönderir).
        self.yeniden_baslat()

    # ------------------------------------------------------------------
    # Alt sınıfların dolduracağı fonksiyonlar
    # ------------------------------------------------------------------
    def _ortami_kur(self) -> None:
        """Fiziksel dünyanın başlangıç değerleri (alt sınıf yazar)."""

    def _karti_sifirla(self) -> None:
        """Kartın RAM'indeki her şeyi açılış değerlerine döndürür (alt sınıf yazar)."""

    def _ozellik_kapali_mi(self, cmd: str) -> bool:
        """Bu komutun özelliği derlemede kapatılmış mı? (UNO ezer)"""
        return False

    def _komutu_uygula(self, cmd: str, mesaj: dict) -> str | None:
        """Doğrulanmış komutu uygular. Hata kodu (str) veya None döndürür."""
        return None

    def _adim(self, simdi: float) -> None:
        """Zamanın bir adımını işler (gerçek karttaki loop()'un bir turu)."""

    def _durum_mesaji(self) -> dict:
        """Kartın state mesajını üretir (alt sınıf yazar)."""
        return {"type": "state", "node": self.DUGUM}

    # ------------------------------------------------------------------
    # Açılış
    # ------------------------------------------------------------------
    def yeniden_baslat(self) -> None:
        """Kartı yeniden başlatır: RAM'deki her şey silinir, hello gönderilir.

        Gerçekte iki durumda olur: seri port açılınca (Arduino otomatik resetlenir)
        ve elektrik gidip gelince. "sim reset nano" komutu da bunu çağırır.
        """
        with self._kilit:
            simdi = self.saat.simdi()
            self._acilis_zamani = simdi
            self._son_zaman = simdi
            self._an = simdi
            self._girdi_tamponu = b""
            self._tampon_tasti = False
            self._mesgulken_gelenler = b""   # reset, alım tamponunu da boşaltır
            self._karti_sifirla()
            self._gonder({"type": "hello", "node": self.DUGUM,
                          "fw": self.FW_SURUMU, "proto": protokol.PROTOKOL_SURUMU})

    def acilista_mesgul_mu(self) -> bool:
        """Kart açılış işleriyle (setup()) hâlâ meşgul mü? Meşgulse komut okumaz."""
        return self._an < self._acilis_zamani + self.acilis_mesgul_sn

    # ------------------------------------------------------------------
    # Zaman
    # ------------------------------------------------------------------
    def guncelle(self) -> None:
        """Son çağrıdan bu yana geçen simülasyon zamanını işler.

        Gerçek kart, loop() içinde saniyede binlerce kez sensörlere bakar.
        Simülatör ise ancak biri guncelle()'yi çağırınca "uyanır". Aradaki süre
        uzunsa (saat ileri sarıldıysa) o süreyi küçük adımlara bölüp her adımı
        sırayla işleriz; böylece 5 sn'lik alarm bitiş süresi gibi kurallar
        doğru sırayla çalışır.
        """
        with self._kilit:
            simdi = self.saat.simdi()
            if self._son_zaman is None or simdi < self._son_zaman:
                self._son_zaman = simdi
            fark = simdi - self._son_zaman

            # Adım büyüklüğü: normalde 0,05 sn; çok uzun ileri sarmada daha büyük.
            adim = max(ADIM_SN, fark / EN_FAZLA_ADIM_SAYISI)
            t = self._son_zaman
            while t + adim < simdi:
                t = t + adim
                self._an = t
                self._adim_calistir(t)

            # Son olarak tam "şimdi" anını işle. (fark 0 olsa bile bir kez
            # çalışır; örn. az önce basılan butonun olayı hemen gönderilsin.)
            self._son_zaman = simdi
            self._an = simdi
            self._adim_calistir(simdi)

            # Açılış meşguliyeti bittiyse, o sırada tamponda bekleyen baytları
            # şimdi işle (gerçek kartta: loop() başladı, Serial'dan okumaya başladı).
            if self._mesgulken_gelenler and not self.acilista_mesgul_mu():
                bekleyenler = self._mesgulken_gelenler
                self._mesgulken_gelenler = b""
                self._baytlari_isle(bekleyenler)

    def _adim_calistir(self, t: float) -> None:
        """Bir zaman adımını işler; kart açılışta meşgulse (loop() henüz
        başlamadıysa) hiçbir şey yapmaz: sensör okunmaz, olay üretilmez."""
        if self.acilista_mesgul_mu():
            return
        self._adim(t)

    def calisma_suresi(self) -> float:
        """Kart açıldığından beri geçen süre (saniye)."""
        return self.saat.simdi() - self._acilis_zamani

    # ------------------------------------------------------------------
    # Laptop -> kart
    # ------------------------------------------------------------------
    def satir_al(self, veri: bytes) -> None:
        """Laptoptan gelen baytları alır (gerçekte: USB'den gelen baytlar).

        Gelen veri yarım satır da olabilir, birden çok satır da. \\n görene
        kadar biriktirir; her tam satırı ayrı ayrı işler.
        """
        with self._kilit:
            # Önce dünyayı "şimdi"ye getir; komut, doğru anda işlensin.
            # (Açılış meşguliyeti az önce bittiyse, bekleyen eski baytlar da
            # burada, yeni baytlardan ÖNCE işlenir; sıra korunur.)
            self.guncelle()
            if self.acilista_mesgul_mu():
                # Kart setup() içinde meşgul: baytlar alım tamponunda bekler.
                # Tampon dolarsa sığmayan baytlar kaybolur (gerçek kartta da).
                bos_yer = self.ALIM_TAMPONU_BAYT - len(self._mesgulken_gelenler)
                if bos_yer > 0:
                    self._mesgulken_gelenler += veri[:bos_yer]
                return
            self._baytlari_isle(veri)

    def _baytlari_isle(self, veri: bytes) -> None:
        """Gelen baytları satırlara böler ve her tam satırı işler.

        Firmware gibi, '\\r' karakterleri satırın NERESİNDE olursa olsun atılır
        ve 160 bayt sınırına sayılmaz (PROTOKOL.md 1. bölüm: kart \\r'yi yok sayar).
        """
        # bytes.replace(eski, yeni): bütün '\r' baytlarını sil.
        self._girdi_tamponu += veri.replace(b"\r", b"")
        # b"\n" in tampon: tamponda en az bir tam satır var mı?
        while b"\n" in self._girdi_tamponu:
            # partition: ilk \n'den böler -> (önceki kısım, "\n", kalan kısım)
            satir, _, kalan = self._girdi_tamponu.partition(b"\n")
            self._girdi_tamponu = kalan
            tasti = self._tampon_tasti
            self._tampon_tasti = False
            self._satiri_isle(satir, tasti)
        # Hiç \n gelmeden tampon çok büyüdüyse (çöp veri), belleği korumak
        # için tamponu boşalt ama "taştı" diye işaretle. Gerçek kart da
        # 160 baytı geçen satırı satır sonuna kadar atar.
        if len(self._girdi_tamponu) > protokol.MAKS_SATIR_BAYT:
            self._girdi_tamponu = b""
            self._tampon_tasti = True

    def _satiri_isle(self, satir: bytes, tasti: bool) -> None:
        """Tek bir satırı (\\n hariç, \\r'leri zaten atılmış) işler ve tam olarak bir ack üretir."""
        # Hat kaybı taklidi: bu satır karta hiç ulaşmamış gibi davran.
        if self._komut_kaybolsun_mu():
            return

        if tasti or len(satir) > protokol.MAKS_SATIR_BAYT:
            self._ack_gonder(0, False, "too_long")
            return

        # Tamamen boş satır (örn. Serial Monitor'dan yalnızca Enter): yok sayılır.
        # DİKKAT: Yalnızca boşluklardan oluşan satır ("   ") boş SAYILMAZ;
        # firmware onu JSON olarak çözmeye çalışır ve "parse" hatası döner.
        # Aşağıdaki json.loads da aynı satıra hata verir.
        if not satir:
            return

        # JSON'a çevirmeyi dene; olmazsa "parse" hatası (id okunamadığı için 0).
        try:
            mesaj = json.loads(satir.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            self._ack_gonder(0, False, "parse")
            return
        if not isinstance(mesaj, dict):
            self._ack_gonder(0, False, "parse")
            return

        # Değeri null olan alanları "hiç yok" say. Firmware'deki ArduinoJson
        # kütüphanesi de null ile eksik alanı aynı görür (isNull()).
        dolu_alanlar = {}
        for anahtar, deger in mesaj.items():
            if deger is not None:
                dolu_alanlar[anahtar] = deger
        mesaj = dolu_alanlar

        # id: 1-65535 arası tam sayı değilse "yok" sayılır ve yanıtta 0 olur.
        komut_id = mesaj.get("id", 0)
        if isinstance(komut_id, bool) or not isinstance(komut_id, int):
            komut_id = 0
        elif komut_id < protokol.EN_KUCUK_ID or komut_id > protokol.EN_BUYUK_ID:
            komut_id = 0

        self.alinan_komutlar.append(mesaj)

        cmd = mesaj.get("cmd")
        if not isinstance(cmd, str):
            self._ack_gonder(komut_id, False, "no_cmd")
            return

        sema = protokol.KOMUTLAR.get(cmd)
        if sema is None or self.DUGUM not in sema.dugumler:
            self._ack_gonder(komut_id, False, "unknown_cmd")
            return

        if self._ozellik_kapali_mi(cmd):
            self._ack_gonder(komut_id, False, "disabled")
            return

        if not self._alanlar_gecerli_mi(cmd, mesaj, sema):
            self._ack_gonder(komut_id, False, "bad_arg")
            return

        hata = self._komutu_uygula(cmd, mesaj)
        if hata is not None:
            self._ack_gonder(komut_id, False, hata)
            return

        # Başarılı: önce ack, hemen ardından (gerekiyorsa) state.
        self._ack_gonder(komut_id, True)
        if sema.ardindan_durum_gelir:
            self._gonder(self._durum_mesaji())

    def _alanlar_gecerli_mi(self, cmd: str, mesaj: dict, sema) -> bool:
        """Kartın yaptığı alan kontrolü. Köprüden farkı: tanımadığı alanları yok sayar."""
        for ad, alan in sema.alanlar.items():
            # light'ın özel kuralı (PROTOKOL.md 5. bölüm, NANO firmware'i):
            # "level" varsa yalnızca o kullanılır ve "on"a HİÇ bakılmaz. Yani
            # {"cmd":"light","level":50,"on":5} kartta geçerlidir (ışık 50 olur).
            # (Köprünün kendi kontrolü protokol.komut_dogrula ise bilerek daha
            #  katıdır; laptop karta hiç hatalı alan göndermez.)
            if cmd == "light" and ad == "on" and "level" in mesaj:
                continue
            if ad in mesaj:
                try:
                    protokol.deger_dogrula(cmd, ad, mesaj[ad], alan)
                except GecersizArguman:
                    return False
            elif alan.zorunlu:
                return False
        if sema.en_az_biri:
            for ad in sema.en_az_biri:
                if ad in mesaj:
                    return True
            return False
        return True

    # ------------------------------------------------------------------
    # Kart -> laptop
    # ------------------------------------------------------------------
    def _gonder(self, mesaj: dict) -> None:
        """Bir mesajı JSON satırı olarak çıkış kuyruğuna koyar."""
        self._cikis.put(protokol.mesaj_satiri_yap(mesaj))

    def _olay(self, ad: str, **alanlar) -> None:
        """Kısa yol: event mesajı gönderir. **alanlar: istenen sayıda ad=değer alır."""
        mesaj = {"type": "event", "name": ad}
        mesaj.update(alanlar)   # alanlar sözlüğünü mesaja ekle
        self._gonder(mesaj)

    def _ack_gonder(self, komut_id: int, ok: bool, err: str | None = None) -> None:
        mesaj = {"type": "ack", "id": komut_id, "ok": ok}
        if err is not None:
            mesaj["err"] = err
        if self._ack_kaybolsun_mu():
            return
        self._gonder(mesaj)

    def cikis_satiri_al(self, zaman_asimi: float) -> bytes | None:
        """Kartın gönderdiği sıradaki satırı verir; zaman_asimi sn içinde yoksa None."""
        try:
            return self._cikis.get(timeout=zaman_asimi)
        except queue.Empty:
            return None

    def cikisi_temizle(self) -> None:
        """Henüz okunmamış çıkış satırlarını siler (port yeniden açılırken)."""
        while True:
            try:
                self._cikis.get_nowait()
            except queue.Empty:
                return

    def cikanlari_al(self) -> list:
        """TEST İÇİN: Bekleyen bütün çıkış mesajlarını sözlük listesi olarak verir."""
        mesajlar = []
        while True:
            try:
                satir = self._cikis.get_nowait()
            except queue.Empty:
                return mesajlar
            mesajlar.append(json.loads(satir.decode("ascii")))

    def komut_isle(self, mesaj: dict) -> list:
        """TEST İÇİN kısa yol: sözlüğü satır olarak gönderir, çıkan mesajları döndürür."""
        self.satir_al(protokol.mesaj_satiri_yap(mesaj))
        return self.cikanlari_al()

    # ------------------------------------------------------------------
    # Hat kaybı taklidi
    # ------------------------------------------------------------------
    def sonraki_komutlari_dusur(self, adet: int) -> None:
        """Sıradaki 'adet' komut satırı karta hiç ulaşmamış gibi davranılır."""
        with self._kilit:
            self._dusurulecek_komut_sayisi = adet

    def sonraki_acklari_dusur(self, adet: int) -> None:
        """Sıradaki 'adet' ack yolda kaybolur (komut YİNE DE uygulanır)."""
        with self._kilit:
            self._dusurulecek_ack_sayisi = adet

    def _komut_kaybolsun_mu(self) -> bool:
        if self._dusurulecek_komut_sayisi > 0:
            self._dusurulecek_komut_sayisi -= 1
            return True
        return self.kayip_orani > 0 and self._rastgele.random() < self.kayip_orani

    def _ack_kaybolsun_mu(self) -> bool:
        if self._dusurulecek_ack_sayisi > 0:
            self._dusurulecek_ack_sayisi -= 1
            return True
        return self.kayip_orani > 0 and self._rastgele.random() < self.kayip_orani


# =============================================================================
# DÜĞÜM B: NANO (aktüatörler)
# =============================================================================
class SimNano(SimKart):
    """Arduino NANO'nun (ışık, RGB, fan, perde, röle + butonlar) taklidi."""

    DUGUM = protokol.DUGUM_NANO

    def _ortami_kur(self) -> None:
        # Fiziksel girişler: insanın dokunduğu/çevirdiği şeyler.
        self.dokunma = False      # TTP223 dokunmatik sensöre dokunuluyor mu
        self.pot = 50             # potansiyometre 0-100
        self._bekleyen_butonlar = []

    def _karti_sifirla(self) -> None:
        # Açılışta her şey kapalı (firmware'in setup() fonksiyonundaki gibi).
        self.isik = 0
        self._isik_son_sifir_olmayan = 100   # "ilk açılışta 100" kuralı
        self.rgb = [0, 0, 0]
        self.fan = 0
        self.role = False
        # Kart perdenin gerçekte nerede olduğunu bilemez; açılışta 0 kabul eder.
        self.perde_konum = 0.0
        self.perde_hedef = 0
        self._perde_bildirimi_bekliyor = False
        self._son_perde_zamani = None
        # Girişlerin "son bildirilen" hâli: açılıştaki değer başlangıç kabul edilir,
        # böylece kart açılır açılmaz gereksiz olay gönderilmez.
        self._bildirilen_dokunma = self.dokunma
        self._bildirilen_pot = self.pot
        self._son_pot_olay_zamani = -1000.0
        self._bekleyen_butonlar = []

    # ---------------------------------------------------------------- komutlar
    def _isik_yap(self, seviye: int) -> None:
        self.isik = seviye
        if seviye > 0:
            self._isik_son_sifir_olmayan = seviye

    def _komutu_uygula(self, cmd: str, mesaj: dict) -> str | None:
        if cmd == "light":
            # Kural (PROTOKOL.md): level varsa o; yoksa on:true -> son sıfır
            # olmayan parlaklık; on:false -> 0.
            if "level" in mesaj:
                self._isik_yap(mesaj["level"])
            elif mesaj["on"]:
                self._isik_yap(self._isik_son_sifir_olmayan)
            else:
                self._isik_yap(0)
        elif cmd == "rgb":
            self.rgb = [mesaj["r"], mesaj["g"], mesaj["b"]]
        elif cmd == "fan":
            # Gerçek kartta 0 dışındaki hızlar FAN_MIN_PWM-255 aralığına ölçeklenir
            # ve duran fan 150 ms tam güçle "kick-start" yapılır. Bunlar protokolde
            # görünmediği için simülatör yalnızca yüzdeyi saklar.
            self.fan = mesaj["speed"]
        elif cmd == "curtain":
            self.perde_hedef = mesaj["pos"]
            # Hedefe varınca (zaten oradaysak hemen) curtain_done gönderilecek.
            self._perde_bildirimi_bekliyor = True
        elif cmd == "curtain_zero":
            # Motoru oynatmadan "burası 0" kabul et; hareket varsa iptal et.
            self.perde_konum = 0.0
            self.perde_hedef = 0
            self._perde_bildirimi_bekliyor = False
        elif cmd == "relay":
            self.role = mesaj["on"]
        elif cmd == "all_off":
            # Perdeye dokunmaz (PROTOKOL.md).
            self.isik = 0
            self.rgb = [0, 0, 0]
            self.fan = 0
            self.role = False
        # ping ve status için yapılacak bir şey yok; ack/state'i SimKart halleder.
        return None

    # ---------------------------------------------------------------- zaman
    def _adim(self, simdi: float) -> None:
        # 1) Perde: hedefe doğru, geçen süreyle orantılı ilerle.
        if self._son_perde_zamani is None:
            self._son_perde_zamani = simdi
        gecen = simdi - self._son_perde_zamani
        self._son_perde_zamani = simdi
        if self.perde_konum != self.perde_hedef:
            yol = gecen * 100.0 / PERDE_TAM_SURE_SN   # bu adımda gidilecek yüzde
            if self.perde_konum < self.perde_hedef:
                self.perde_konum = min(float(self.perde_hedef), self.perde_konum + yol)
            else:
                self.perde_konum = max(float(self.perde_hedef), self.perde_konum - yol)
        if self._perde_bildirimi_bekliyor and self.perde_konum == self.perde_hedef:
            self._perde_bildirimi_bekliyor = False
            self._olay("curtain_done", pos=self.perde_hedef)

        # 2) Butonlar: basılan her buton için bir olay.
        for hangisi in self._bekleyen_butonlar:
            self._olay("button", which=hangisi)
        self._bekleyen_butonlar = []

        # 3) Dokunmatik: değiştiyse bildir.
        if self.dokunma != self._bildirilen_dokunma:
            self._bildirilen_dokunma = self.dokunma
            self._olay("touch", on=self.dokunma)

        # 4) Pot: en az 3 değiştiyse VE son olaydan beri 150 ms geçtiyse bildir.
        if abs(self.pot - self._bildirilen_pot) >= POT_ESIK:
            if simdi - self._son_pot_olay_zamani >= POT_EN_SIK_SN:
                self._bildirilen_pot = self.pot
                self._son_pot_olay_zamani = simdi
                self._olay("pot", value=self.pot)

    def _durum_mesaji(self) -> dict:
        return {
            "type": "state", "node": self.DUGUM,
            "light": self.isik,
            "rgb": list(self.rgb),
            "fan": self.fan,
            # int(x + 0.5): en yakın tam sayıya yuvarlama (pozitif sayılar için).
            "curtain": int(self.perde_konum + 0.5),
            "curtain_target": self.perde_hedef,
            "relay": self.role,
            "touch": self.dokunma,
            "pot": self.pot,
        }

    # ------------------------------------------------- simülasyon kontrolleri
    # Bu fonksiyonlar "fiziksel dünyayı" değiştirir: insan butona basar,
    # pota dokunur... Hepsinde aynı kalıp var:
    #   1) guncelle(): değişiklikten ÖNCEKİ süreyi eski değerle işle,
    #   2) değeri değiştir,
    #   3) guncelle(): değişikliğin etkisini (olayı) hemen üret.
    def buton_bas(self, hangisi: str) -> None:
        """hangisi: "mode" (Buton 1, A1) veya "silence" (Buton 2, A5)."""
        if hangisi not in ("mode", "silence"):
            raise ValueError("Buton 'mode' veya 'silence' olmali")
        with self._kilit:
            self.guncelle()
            self._bekleyen_butonlar.append(hangisi)
            self.guncelle()

    def dokunma_ayarla(self, dokunuluyor: bool) -> None:
        with self._kilit:
            self.guncelle()
            self.dokunma = bool(dokunuluyor)
            self.guncelle()

    def dokun(self) -> None:
        """Kısa bir dokunuş: önce dokun, sonra bırak (iki olay üretir)."""
        self.dokunma_ayarla(True)
        self.dokunma_ayarla(False)

    def pot_ayarla(self, deger: int) -> None:
        if deger < 0 or deger > 100:
            raise ValueError("Pot degeri 0-100 olmali")
        with self._kilit:
            self.guncelle()
            self.pot = int(deger)
            self.guncelle()


# =============================================================================
# DÜĞÜM A: UNO (sensörler + yerel alarm)
# =============================================================================
class SimUno(SimKart):
    """Arduino UNO'nun (sensörler, yerel acil durum alarmı, LCD, servo, RFID) taklidi.

    Parametreler (derlemede özellik kapatmayı taklit eder):
        servo=False -> lock komutu "disabled", state'te lock_open null
        lcd=False   -> lcd komutu "disabled", LCD boş
        rfid=False  -> kart okutulunca olay gelmez
    acilis_mesgul_sn: hello'dan sonra komut işlenmeyen süre. Varsayılan 0
        (testlerdeki sahte saat için). Gerçek karta benzesin istersen
        UNO_ACILIS_MESGUL_SN (1,2 sn) ver; Ev.simulator_ile() gerçek saatte bunu yapar.
    """

    DUGUM = protokol.DUGUM_UNO
    ALIM_TAMPONU_BAYT = UNO_ALIM_TAMPONU_BAYT

    def __init__(self, saat: Saat | None = None, kayip_orani: float = 0.0,
                 rastgele_tohum: int | None = None,
                 servo: bool = True, lcd: bool = True, rfid: bool = True,
                 acilis_mesgul_sn: float = 0.0):
        # Özellik bayraklarını, atanın kurucusu çalışmadan ÖNCE ayarlıyoruz;
        # çünkü atanın kurucusu yeniden_baslat()'ı çağırıyor ve o da bunlara bakıyor.
        self.ozellik_servo = servo
        self.ozellik_lcd = lcd
        self.ozellik_rfid = rfid
        super().__init__(saat, kayip_orani, rastgele_tohum, acilis_mesgul_sn)

    def _ortami_kur(self) -> None:
        # Odanın fiziksel durumu (kart resetlense de değişmez).
        self.sicaklik = 24.0      # °C (gerçek oda sıcaklığı)
        self.nem = 45             # %
        self.dht_arizali = False  # True ise DHT11 okunamıyor (art arda 3 hatadan sonra temp/hum null)
        self.hareket = False      # PIR bir şey görüyor mu
        self.kapi_acik = False    # kapı/pencere butonu
        self.mesafe_cm = 150      # HC-SR04 önündeki engelin uzaklığı (None = yankı yok)
        self.gaz = 150            # MQ-2 ham değeri (temiz hava ~100-300)
        self.su = 0               # su sensörü ham değeri (kuru)
        self.ortam_isigi = 60     # LDR, 0-100
        self.ses = 50             # ses sensörü ham değeri (ortamın sürekli ses seviyesi)
        self._ani_ses = None      # alkis() ile verilen tek ölçümlük ani ses

    def _karti_sifirla(self) -> None:
        simdi = self._acilis_zamani
        self.armed = False
        self.siren = False
        self.kilit_acik = False
        # dict(...) kopya oluşturur; VARSAYILAN_ESIKLER'in kendisi değişmesin.
        self.esikler = dict(VARSAYILAN_ESIKLER)
        # Her alarm türü için: aktif mi, bitiş koşulu ne zamandan beri sağlanıyor.
        self._alarm_aktif = {"fire": False, "gas": False, "water": False}
        self._bitis_baslangici = {"fire": None, "gas": None, "water": None}
        self.susturuldu = False
        self._susturma_baslangici = 0.0
        # Olay üretmek için "son bildirilen" değerler.
        self._bildirilen_hareket = False
        self._bildirilen_kapi = self.kapi_acik
        self._yaklasma_sayaci = 0
        self._yaklasma_bildirildi = False
        self._son_mesafe_olcumu = simdi
        self._son_alkis_zamani = -1000.0
        self._ses_tepe = self.ses
        self._son_periyodik_durum = simdi
        self._son_rfid_uid = None
        self._son_rfid_zamani = -1000.0
        self._lcd_mesaji = None   # (satir1, satir2) veya None
        self._lcd_bitis = 0.0
        # DHT11'in KARTIN HAFIZASINDAKİ son okuması. Firmware gibi: açılışta
        # "geçersiz" (null gönderilir), ilk okuma açılıştan 2 sn sonra yapılır.
        self._dht_gecerli = False
        self._dht_sicaklik = 0.0
        self._dht_nem = 0
        self._dht_hata_sayaci = 0
        self._son_dht_okuma = simdi

    def _ozellik_kapali_mi(self, cmd: str) -> bool:
        if cmd == "lock" and not self.ozellik_servo:
            return True
        if cmd == "lcd" and not self.ozellik_lcd:
            return True
        return False

    # ---------------------------------------------------------------- komutlar
    def _komutu_uygula(self, cmd: str, mesaj: dict) -> str | None:
        if cmd == "arm":
            self.armed = mesaj["on"]
        elif cmd == "siren":
            self.siren = mesaj["on"]
        elif cmd == "silence":
            self._sustur()
        elif cmd == "lock":
            self.kilit_acik = mesaj["open"]
        elif cmd == "lcd":
            # Verilmeyen satır boş kalır. mesaj.get("sec", 10): "sec" yoksa 10 sn.
            satir1 = _lcd_metni(mesaj.get("l1", ""))
            satir2 = _lcd_metni(mesaj.get("l2", ""))
            self._lcd_mesaji = (satir1, satir2)
            self._lcd_bitis = self._an + mesaj.get("sec", 10)
        elif cmd == "config":
            for anahtar in VARSAYILAN_ESIKLER:
                if anahtar in mesaj:
                    self.esikler[anahtar] = mesaj[anahtar]
        return None

    def _sustur(self) -> None:
        """silence komutu: siren kapanır; acil durum buzzer'ı SUSTURMA_SN boyunca susar.

        UNO firmware'i gibi, o an alarm olmasa bile susturma başlar ("silenced":
        true görünür). Zararı yok: sonradan başlayan HER alarm susturmayı iptal eder.
        """
        self.siren = False
        self.susturuldu = True
        self._susturma_baslangici = self._an

    # ---------------------------------------------------------------- zaman
    def isinmada_mi(self, simdi: float | None = None) -> bool:
        """Açılıştan sonraki ilk 60 sn içinde miyiz?"""
        if simdi is None:
            simdi = self._an
        return (simdi - self._acilis_zamani) < ISINMA_SN

    def _adim(self, simdi: float) -> None:
        isinma = self.isinmada_mi(simdi)

        # 0) DHT11: 2 sn'de bir oku (firmware'deki dhtGuncelle gibi). Alarm
        #    kararı ve state, sensörün o anki gerçek değerini değil, kartın
        #    hafızasındaki SON OKUMAYI kullanır; bu yüzden sıcaklık değişimi
        #    alarma en geç 2 sn gecikmeyle yansır.
        if simdi - self._son_dht_okuma >= DHT_OKUMA_ARALIGI_SN:
            self._son_dht_okuma = simdi
            self._dht_oku()

        # 1) Hareket (PIR). Isınmada PIR güvenilmez: olay üretme.
        if not isinma and self.hareket != self._bildirilen_hareket:
            self._bildirilen_hareket = self.hareket
            self._olay("motion", on=self.hareket)
            if self.hareket and self.armed:
                self._olay("intrusion", src="motion")

        # 2) Kapı/pencere (ısınmadan etkilenmez).
        if self.kapi_acik != self._bildirilen_kapi:
            self._bildirilen_kapi = self.kapi_acik
            self._olay("door", open=self.kapi_acik)
            if self.kapi_acik and self.armed:
                self._olay("intrusion", src="door")

        # 3) Mesafe: belirli aralıklarla ölç.
        if simdi - self._son_mesafe_olcumu >= MESAFE_OLCUM_ARALIGI_SN:
            self._son_mesafe_olcumu = simdi
            self._mesafe_olcumunu_isle()

        # 4) Ses ve alkış. Firmware gibi: ölçülen ses eşiğin üstündeyse ve son
        #    alkıştan beri 300 ms geçtiyse "clap". (Ses eşiğin üstünde KALIRSA her
        #    300 ms'de bir alkış sayılır; gerçek sensör de böyle davranır.)
        ses = self.ses
        if self._ani_ses is not None:
            ses = self._ani_ses           # alkis() ile verilen tek ölçümlük ani ses
            self._ani_ses = None
        if ses > self._ses_tepe:
            self._ses_tepe = ses
        if ses >= self.esikler["clap"] and simdi - self._son_alkis_zamani >= ALKIS_BEKLEME_SN:
            self._son_alkis_zamani = simdi
            self._olay("clap")

        # 5) Acil durum alarmları.
        self._alarmlari_degerlendir(simdi, isinma)

        # 6) Susturma süresi doldu mu?
        if self.susturuldu and simdi - self._susturma_baslangici >= SUSTURMA_SN:
            self.susturuldu = False

        # 7) LCD geçici mesajının süresi doldu mu?
        if self._lcd_mesaji is not None and simdi >= self._lcd_bitis:
            self._lcd_mesaji = None

        # 8) Her 2 sn'de bir state.
        if simdi - self._son_periyodik_durum >= PERIYODIK_DURUM_SN:
            self._son_periyodik_durum = simdi
            self._gonder(self._durum_mesaji())
            self._ses_tepe = self.ses   # "son 2 sn'nin tepesi" yeniden başlar

    def _mesafe_olcumunu_isle(self) -> None:
        mesafe = self._olculen_mesafe()
        esik = self.esikler["approach_cm"]
        if mesafe is not None and mesafe < esik:
            self._yaklasma_sayaci += 1
        else:
            self._yaklasma_sayaci = 0

        if self._yaklasma_sayaci >= YAKLASMA_ART_ARDA_OLCUM and not self._yaklasma_bildirildi:
            self._yaklasma_bildirildi = True
            self._olay("approach", dist_cm=mesafe)
        elif self._yaklasma_bildirildi:
            # Histerezis: kişi eşik + 15 cm'nin ötesine geçmeden yeni olay yok.
            # Yankı gelmemesi (None) "önünde kimse yok" demektir.
            if mesafe is None or mesafe > esik + YAKLASMA_HISTEREZIS_CM:
                self._yaklasma_bildirildi = False

    def _alarmlari_degerlendir(self, simdi: float, isinma: bool) -> None:
        # Sıcaklık: kartın hafızasındaki SON GEÇERLİ DHT okuması (odanın o anki
        # gerçek sıcaklığı değil). Geçerli okuma yoksa None -> yangın alarmı olmaz.
        sicaklik = self._olculen_sicaklik()
        gaz_esigi = self.esikler["gas"]
        su_esigi = self.esikler["water"]

        # Başlama ve bitiş koşulları (PROTOKOL.md "Yerel acil durum kuralları").
        gaz_basla = (not isinma) and self.gaz >= gaz_esigi
        gaz_bitis = self.gaz < gaz_esigi - ALARM_HISTEREZIS
        yangin_kosulu = (not isinma) and sicaklik is not None \
            and self.gaz >= gaz_esigi and sicaklik >= self.esikler["fire_temp"]
        su_basla = self.su >= su_esigi
        su_bitis = self.su < su_esigi - ALARM_HISTEREZIS

        # Sıra firmware'deki gibi: yangın, gaz, su. (İkisi aynı anda başlarsa
        # önce "fire on", sonra "gas on" olayı gelir.)
        self._alarm_adimi("fire", yangin_kosulu, not yangin_kosulu, simdi)
        self._alarm_adimi("gas", gaz_basla, gaz_bitis, simdi)
        self._alarm_adimi("water", su_basla, su_bitis, simdi)

    def _alarm_adimi(self, tur: str, basla: bool, bitis: bool, simdi: float) -> None:
        """Tek bir alarm türünün başlama/bitiş mantığı."""
        if not self._alarm_aktif[tur]:
            if basla:
                self._alarm_aktif[tur] = True
                self._bitis_baslangici[tur] = None
                # Yeni bir acil durum başladı: susturma iptal, buzzer yeniden öter.
                # (PROTOKOL.md "yeni bir tür" diyor; firmware, bitip yeniden başlayan
                #  aynı türü de "yeni" sayıyor. Simülatör firmware'e uyar.)
                self.susturuldu = False
                self._olay("alarm", kind=tur, on=True)
            return

        # Alarm aktif: bitiş koşulu 5 sn kesintisiz sürerse biter.
        if bitis:
            if self._bitis_baslangici[tur] is None:
                self._bitis_baslangici[tur] = simdi
            elif simdi - self._bitis_baslangici[tur] >= ALARM_BITIS_SN:
                self._alarm_aktif[tur] = False
                self._bitis_baslangici[tur] = None
                self._olay("alarm", kind=tur, on=False)
        else:
            # Koşul bir an bile bozulursa 5 sn sayacı baştan başlar.
            self._bitis_baslangici[tur] = None

    # ---------------------------------------------------------------- ölçümler
    def _dht_oku(self) -> None:
        """DHT11'i bir kez "okur" ve sonucu kartın hafızasına yazar.

        Firmware'deki kural: Tek bir hatalı okuma normaldir (kablo gürültüsü);
        hemen null demek yerine son iyi değer korunur. Art arda 3 hata olursa
        sensör gerçekten yok/bozuk sayılır ve temp/hum null olur.
        """
        if self.dht_arizali:
            self._dht_hata_sayaci = min(255, self._dht_hata_sayaci + 1)
            if self._dht_hata_sayaci >= DHT_HATA_LIMITI:
                self._dht_gecerli = False
            return
        # DHT11 yalnızca 0-50 °C ölçebilir; dışını kırpıyoruz.
        self._dht_sicaklik = round(min(50.0, max(0.0, float(self.sicaklik))), 1)
        self._dht_nem = int(min(100, max(0, self.nem)))
        self._dht_gecerli = True
        self._dht_hata_sayaci = 0

    def _olculen_sicaklik(self) -> float | None:
        """Kartın bildiği son sıcaklık (geçerli okuma yoksa None)."""
        if not self._dht_gecerli:
            return None
        return self._dht_sicaklik

    def _olculen_nem(self) -> int | None:
        """Kartın bildiği son nem (geçerli okuma yoksa None)."""
        if not self._dht_gecerli:
            return None
        return self._dht_nem

    def _olculen_mesafe(self) -> int | None:
        if self.mesafe_cm is None or self.mesafe_cm > HCSR04_MAKS_CM:
            return None
        return int(self.mesafe_cm)

    def listelenen_alarmlar(self) -> list:
        """state'teki "alarms" dizisi. Yangın varken gaz ayrıca listelenmez."""
        liste = []
        if self._alarm_aktif["fire"]:
            liste.append("fire")
        elif self._alarm_aktif["gas"]:
            liste.append("gas")
        if self._alarm_aktif["water"]:
            liste.append("water")
        return liste

    def _durum_mesaji(self) -> dict:
        lock_open = self.kilit_acik if self.ozellik_servo else None
        return {
            "type": "state", "node": self.DUGUM,
            "temp": self._olculen_sicaklik(),
            "hum": self._olculen_nem(),
            # Isınmada PIR'a güvenilmez; firmware de bu sürede false gösterir.
            "motion": self._bildirilen_hareket,
            "door_open": self.kapi_acik,
            "dist_cm": self._olculen_mesafe(),
            "gas": self.gaz,
            "water": self.su,
            "light": self.ortam_isigi,
            "sound": max(self._ses_tepe, self.ses),
            "armed": self.armed,
            "alarms": self.listelenen_alarmlar(),
            "silenced": self.susturuldu,
            "siren": self.siren,
            "lock_open": lock_open,
            "warming": self.isinmada_mi(),
        }

    # ------------------------------------------------- donanım çıktıları (bilgi)
    def buzzer_durumu(self) -> str:
        """Buzzer şu an ne yapıyor? "kapali", "alarm_hizli" (200/200 ms),
        "alarm_yavas" (600/600 ms) veya "siren" (sürekli)."""
        with self._kilit:
            alarmlar = self.listelenen_alarmlar()
            # Acil durum ritmi sirenden önceliklidir.
            if alarmlar and not self.susturuldu:
                if "fire" in alarmlar or "gas" in alarmlar:
                    return "alarm_hizli"
                return "alarm_yavas"
            if self.siren:
                return "siren"
            return "kapali"

    def lcd_ekrani(self) -> tuple:
        """LCD'de şu an yazan iki satır: (üst satır, alt satır).

        uno-dugum-a/src/ekran.cpp'deki mantığın kopyasıdır; aynı öncelik
        sırası ve aynı metin kalıpları. (Tek fark: gerçek LCD en sık 1 sn'de
        bir yenilenir, burada her an günceldir.) Öncelik:
          1) Alarm ekranı (yangın > gaz > su), alt satırda ölçülen değer
             veya susturulduysa "Susturuldu N dk"
          2) lcd komutuyla gelen geçici mesaj
          3) Durum ekranı: "Sic 24.0C Nem45%" ve ısınmada "Isiniyor 42 sn",
             sonra "Kapi:Kapali " (+ güvenlik modu açıksa "Koru")
        Her satır en fazla 16 karakterdir (firmware'deki snprintf de keser).
        """
        with self._kilit:
            if not self.ozellik_lcd:
                return ("", "")                      # LCD derlemede kapalı
            calisma = self._an - self._acilis_zamani
            if calisma < self.acilis_mesgul_sn:
                return ("", "")                      # LCD henüz başlatılıyor: ekran boş

            alarmlar = self.listelenen_alarmlar()
            if alarmlar:
                return self._alarm_ekrani(alarmlar[0])
            if self._lcd_mesaji is not None:
                return self._lcd_mesaji
            # Açılış yazısı, firmware'in ilk ekran yenilemesine (en geç 1 sn)
            # kadar kalır. Alarm ve lcd komutu ekranı hemen yeniler (yukarıda).
            if calisma < self.acilis_mesgul_sn + LCD_ACILIS_YAZISI_SN:
                return ("Akilli Ev", "Dugum A basladi")
            return self._durum_ekrani()

    def _alarm_ekrani(self, tur: str) -> tuple:
        """Alarm ekranı (ekran.cpp: alarmEkraniHazirla)."""
        if tur == "fire":
            # f"{x:4.1f}": en az 4 karakter genişlik, virgülden sonra 1 basamak
            # (firmware'deki dtostrf(sicaklik, 4, 1) ile aynı: 46.0 veya " 5.0").
            satir2 = f"Gaz:{self.gaz}  {self._dht_sicaklik:4.1f}C"
        elif tur == "gas":
            satir2 = f"Gaz degeri: {self.gaz}"
        else:
            satir2 = f"Su degeri: {self.su}"
        if self.susturuldu:
            satir2 = f"Susturuldu {self._susturma_kalan_dakika()} dk"
        return (LCD_ALARM_YAZILARI[tur], satir2[:protokol.LCD_GENISLIK])

    def _durum_ekrani(self) -> tuple:
        """Normal durum ekranı (ekran.cpp: durumEkraniHazirla)."""
        if self._dht_gecerli:
            satir1 = f"Sic {self._dht_sicaklik:4.1f}C Nem{self._dht_nem}%"
        else:
            satir1 = "Sic --.-C Nem--%"
        if self.isinmada_mi():
            satir2 = f"Isiniyor {self._isinma_kalan_saniye()} sn"
        else:
            # Firmware iki metni de 12 karaktere boşlukla tamamlıyor ki "Koru"
            # hep aynı sütunda başlasın.
            if self.kapi_acik:
                satir2 = "Kapi:Acik   "
            else:
                satir2 = "Kapi:Kapali "
            if self.armed:
                satir2 = satir2 + "Koru"         # güvenlik modu açık
        return (satir1[:protokol.LCD_GENISLIK], satir2[:protokol.LCD_GENISLIK])

    def _isinma_kalan_saniye(self) -> int:
        """Isınmanın bitmesine kalan süre, YUKARI yuvarlanmış (59,2 sn -> 60).

        Firmware tam sayı milisaniyelerle hesaplıyor: (60000 - gecen + 999) / 1000.
        Burada da aynısını yapıyoruz ki ekrandaki sayı birebir aynı çıksın.
        Python'daki "//" işareti tam sayı bölmesidir (küsuratı atar); C'de iki
        tam sayıyı "/" ile bölmek de aynı sonucu verir.
        """
        gecen_ms = int((self._an - self._acilis_zamani) * 1000)
        toplam_ms = int(ISINMA_SN * 1000)
        if gecen_ms >= toplam_ms:
            return 0
        return (toplam_ms - gecen_ms + 999) // 1000

    def _susturma_kalan_dakika(self) -> int:
        """Susturmanın bitmesine kalan süre, dakika olarak YUKARI yuvarlanmış
        (4 dk 10 sn kaldıysa 5). Firmware: (SUSTURMA_MS - gecen + 59999) / 60000."""
        gecen_ms = int((self._an - self._susturma_baslangici) * 1000)
        toplam_ms = int(SUSTURMA_SN * 1000)
        if gecen_ms >= toplam_ms:
            return 0
        dakika_ms = int(SUSTURMA_DK_SN * 1000)
        return (toplam_ms - gecen_ms + dakika_ms - 1) // dakika_ms

    # ------------------------------------------------- simülasyon kontrolleri
    # Hepsi aynı kalıbı izler (SimNano'daki açıklamaya bak): guncelle, değiştir, guncelle.
    def sicaklik_ayarla(self, derece: float) -> None:
        """Odanın gerçek sıcaklığını değiştirir. Kart DHT11'i 2 sn'de bir
        okuduğu için yeni değer state'e ve alarm kararına en geç 2 sn sonra
        yansır (nem_ayarla ve dht_arizasi_ayarla için de aynı)."""
        with self._kilit:
            self.guncelle()
            self.sicaklik = float(derece)
            self.guncelle()

    def nem_ayarla(self, yuzde: int) -> None:
        with self._kilit:
            self.guncelle()
            self.nem = int(yuzde)
            self.guncelle()

    def dht_arizasi_ayarla(self, arizali: bool) -> None:
        with self._kilit:
            self.guncelle()
            self.dht_arizali = bool(arizali)
            self.guncelle()

    def gaz_ayarla(self, deger: int) -> None:
        _analog_kontrol(deger)
        with self._kilit:
            self.guncelle()
            self.gaz = int(deger)
            self.guncelle()

    def su_ayarla(self, deger: int) -> None:
        _analog_kontrol(deger)
        with self._kilit:
            self.guncelle()
            self.su = int(deger)
            self.guncelle()

    def ortam_isigi_ayarla(self, yuzde: int) -> None:
        if yuzde < 0 or yuzde > 100:
            raise ValueError("Isik 0-100 olmali")
        with self._kilit:
            self.guncelle()
            self.ortam_isigi = int(yuzde)
            self.guncelle()

    def ses_ayarla(self, deger: int) -> None:
        _analog_kontrol(deger)
        with self._kilit:
            self.guncelle()
            self.ses = int(deger)
            self.guncelle()

    def alkis(self, deger: int = 900) -> None:
        """Tek bir el çırpma: ses yalnızca BİR ölçüm boyunca 'deger' olur, sonra
        ortam sesine (self.ses) döner. ses_ayarla() ise kalıcı seviye ayarlar."""
        _analog_kontrol(deger)
        with self._kilit:
            self.guncelle()
            self._ani_ses = int(deger)
            self.guncelle()

    def mesafe_ayarla(self, cm: int | None) -> None:
        """cm=None: önünde hiçbir şey yok (yankı gelmiyor)."""
        with self._kilit:
            self.guncelle()
            self.mesafe_cm = cm
            self.guncelle()

    def hareket_ayarla(self, var: bool) -> None:
        with self._kilit:
            self.guncelle()
            self.hareket = bool(var)
            self.guncelle()

    def kapi_ayarla(self, acik: bool) -> None:
        with self._kilit:
            self.guncelle()
            self.kapi_acik = bool(acik)
            self.guncelle()

    def kart_okut(self, uid: str) -> None:
        """RC522'ye bir RFID kart okutur. uid: onaltılık (hex) metin, örn. "DEADBEEF"."""
        uid = uid.strip().upper()
        # Onaltılık sayı yalnızca 0-9 ve A-F içerir.
        for harf in uid:
            if harf not in "0123456789ABCDEF":
                raise ValueError("UID yalnizca 0-9 ve A-F icermeli")
        if not uid:
            raise ValueError("UID bos olamaz")
        with self._kilit:
            self.guncelle()
            # RFID derlemede kapalıysa ya da kart henüz açılış işleriyle meşgulse
            # (loop() çalışmıyor, RFID yoklanmıyor) okutulan kart fark edilmez.
            if not self.ozellik_rfid or self.acilista_mesgul_mu():
                return
            simdi = self.saat.simdi()
            # Aynı kart, son bildirimden sonraki 2 sn içinde tekrar bildirilmez.
            if uid == self._son_rfid_uid and simdi - self._son_rfid_zamani < RFID_TEKRAR_SN:
                return
            self._son_rfid_uid = uid
            self._son_rfid_zamani = simdi
            self._olay("rfid", uid=uid)


def _analog_kontrol(deger: int) -> None:
    """Arduino'nun analogRead() değeri 0-1023 arasındadır (10 bit)."""
    if deger < 0 or deger > 1023:
        raise ValueError("Analog deger 0-1023 olmali")


def _lcd_metni(metin: str) -> str:
    """lcd komutundaki metni, UNO firmware'inin yaptığı gibi LCD'ye hazırlar.

    Firmware (ekran.cpp: guvenliKopyala) metne KARAKTER değil BAYT olarak
    bakar: ilk 16 baytı alır ve yazdırılabilir ASCII (32-126) olmayan her
    baytı '?' yapar. Türkçe "ç" UTF-8'de 2 bayt olduğu için ekranda "??" olur.
    (Köprü Türkçe harfleri göndermeden önce zaten çevirir; bu durum yalnızca
    karta elle JSON yazınca görülür.)
    """
    baytlar = metin.encode("utf-8")[:protokol.LCD_GENISLIK]
    sonuc = []
    for bayt in baytlar:          # bytes üzerinde gezince her öğe bir sayıdır (0-255)
        if 32 <= bayt <= 126:
            sonuc.append(chr(bayt))   # chr(65) -> "A"
        else:
            sonuc.append("?")
    return "".join(sonuc)
