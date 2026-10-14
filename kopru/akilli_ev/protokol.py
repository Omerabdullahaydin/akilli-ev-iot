"""
protokol.py — PROTOKOL.md sözleşmesinin Python'daki karşılığı.

SİSTEMDEKİ GÖREVİ
    Laptop ile Arduino kartları "satır başına bir JSON mesajı" ile konuşur.
    Bu dosya o konuşmanın KURALLARINI içerir:
      * sabitler (baud hızı, 160 bayt sınırı, hata kodları...),
      * bir komutu karta gönderilecek bayt dizisine çevirmek (kodlama),
      * karttan gelen bir satırı Python sözlüğüne çevirmek (çözme),
      * her komutun alanlarını göndermeden ÖNCE kontrol etmek (doğrulama).

    Bu dosya hiçbir porta dokunmaz, iş parçacığı (thread) açmaz. Sadece
    "saf" fonksiyonlardır: girdi alır, çıktı verir. Bu yüzden test etmesi
    en kolay dosyadır.

KİMLER KULLANIYOR?
    dugum.py     -> komut göndermeden önce komut_kodla(), gelen satır için satir_coz()
    simulator.py -> KOMUTLAR tablosunu ve sabitleri (sahte kartlar da aynı kurala uyar)
    ev.py        -> ascii_yap() ve LCD_GENISLIK (LCD metnini kısaltmak için)
    tasima.py    -> BAUD ve satir_coz() (port ararken hello yakalamak için)

OKUMA SIRASI
    hatalar.py'den sonra bunu oku. Önce sabitlere, sonra KOMUTLAR tablosuna
    bak (PROTOKOL.md'deki tablolarla satır satır karşılaştır), en son
    fonksiyonlara geç.

KAVRAM: JSON NEDİR?
    JSON, veriyi düz metin olarak yazmanın standart bir yoludur:
        {"id": 17, "cmd": "light", "level": 80}
    Süslü parantez bir "nesne"dir (Python'da dict = sözlük), içinde
    "anahtar": değer çiftleri vardır. Metin olduğu için seri porttan
    rahatça gönderilir; hem Python hem Arduino (ArduinoJson kütüphanesi)
    okuyabilir. Python'da json.dumps(sozluk) sözlüğü metne, json.loads(metin)
    metni sözlüğe çevirir.

KAVRAM: MODÜL ve PAKET
    Her .py dosyası bir "modül"dür. İçinde __init__.py olan klasör ise bir
    "paket"tir (akilli_ev klasörü gibi). "from .hatalar import X" satırındaki
    nokta "bu paketin içindeki hatalar modülü" demektir.
"""

# --- import satırları -------------------------------------------------------
# "import json" Python'un hazır json modülünü bu dosyada kullanılabilir yapar.
import json
# unicodedata: harflerin Unicode bilgisini verir (aksanlı harfleri sadeleştirmek için).
import unicodedata
# dataclass: içinde sadece veri tutan sınıfları kısa yoldan yazmamızı sağlar (aşağıda anlatılıyor).
from dataclasses import dataclass

from .hatalar import BilinmeyenKomut, GecersizArguman, SatirCokUzun

# =============================================================================
# 1) SABİTLER
# =============================================================================
# Python'da "sabit" diye özel bir şey yoktur; BÜYÜK_HARFLE yazılan değişkenler
# geleneksel olarak "bunu değiştirme" anlamına gelir.

# Seri port hızı (baud): saniyede kaç bit gönderileceği. İki taraf AYNI hızı
# kullanmazsa birbirini anlamaz, ekranda anlamsız karakterler görünür.
# 115200 baud ≈ saniyede ~11.500 karakter; bizim kısa mesajlar için fazlasıyla yeterli.
BAUD = 115200

# Bu köprünün konuştuğu protokol sürümü (hello mesajındaki "proto" alanı).
PROTOKOL_SURUMU = 1

# Karta gönderilen bir satır (sondaki \n hariç) en fazla bu kadar bayt olabilir.
# Arduino'nun RAM'i çok küçük (UNO/NANO'da 2 KB) olduğu için satırı tutan
# tampon sabit boyutludur; daha uzun satırı kart "too_long" ile reddeder.
MAKS_SATIR_BAYT = 160

# Komut kimliği (id) aralığı. 0 kullanılmaz çünkü kart "id okunamadı"
# durumunda 0 döndürür; 0'ı kendimiz kullanırsak karışır.
EN_KUCUK_ID = 1
EN_BUYUK_ID = 65535

# Düğüm (kart) adları: hello ve state mesajlarındaki "node" alanı.
DUGUM_UNO = "A"   # sensörler + yerel alarm
DUGUM_NANO = "B"  # aktüatörler (ışık, fan, perde...)

# 16x2 LCD'nin bir satırına sığan karakter sayısı.
LCD_GENISLIK = 16

# Kartın ack içinde gönderebileceği hata kodları ve Türkçe açıklamaları.
# (Sözlük = dict: {anahtar: değer} çiftlerinden oluşan tablo.)
HATA_ACIKLAMALARI = {
    "parse": "Satir gecerli bir JSON nesnesi degil",
    "too_long": "Satir 160 bayti gecti",
    "no_cmd": "cmd alani yok veya metin degil",
    "unknown_cmd": "Bu kart bu komutu tanimiyor",
    "bad_arg": "Zorunlu alan eksik, turu yanlis veya aralik disinda",
    "disabled": "Ozellik derlemede kapatilmis",
}

# Acil durum alarm türleri (UNO state'indeki "alarms" dizisinde görünebilenler).
ALARM_TURLERI = ("fire", "gas", "water")

# =============================================================================
# 2) TÜRKÇE KARAKTER DÖNÜŞÜMÜ
# =============================================================================
# Kartlar yalnızca ASCII (İngilizce alfabedeki 128 temel karakter) anlar.
# LCD'nin yazı tipinde de "ş", "ğ" gibi harfler yoktur. Bu yüzden metinleri
# göndermeden önce Türkçe harfleri en yakın ASCII harfe çeviriyoruz.
#
# str.maketrans(...) bir "çeviri tablosu" üretir; metin.translate(tablo) ile
# metnin her harfi tabloda varsa karşılığıyla değiştirilir.
TURKCE_HARF_TABLOSU = str.maketrans({
    "ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c",
    "İ": "I", "Ş": "S", "Ğ": "G", "Ü": "U", "Ö": "O", "Ç": "C",
})


def ascii_yap(metin: str) -> str:
    """Metni karta gönderilebilecek saf ASCII metne çevirir.

    Örnek: ascii_yap("Işık açık") -> "Isik acik"

    "-> str" yazısı bir tür ipucudur (type hint): "bu fonksiyon metin döndürür".
    """
    # 1. adım: Türkçe harfleri tablodan çevir.
    metin = metin.translate(TURKCE_HARF_TABLOSU)

    # 2. adım: Başka aksanlı harfler (â, é, ñ ...) için. NFKD "ayrıştırma"
    # işlemi "â" harfini "a" + "^ işareti" diye iki parçaya böler. Biz
    # işaret parçalarını (combining = birleşen işaret) atıp harfi tutarız.
    ayrisik = unicodedata.normalize("NFKD", metin)

    # 3. adım: Geriye hâlâ ASCII olmayan bir şey kaldıysa (emoji, Çince...)
    # yerine "?" koy. ord(harf) harfin sayısal kodunu verir; ASCII 0-127 arasıdır.
    sonuc = []
    for harf in ayrisik:
        if unicodedata.combining(harf):
            continue                      # aksan işareti: atla
        if ord(harf) < 128:
            sonuc.append(harf)            # zaten ASCII: aynen al
        else:
            sonuc.append("?")             # çevrilemedi: soru işareti koy
    # "".join(liste) listedeki parçaları aralarına hiçbir şey koymadan birleştirir.
    return "".join(sonuc)


# =============================================================================
# 3) KOMUT TABLOSU (PROTOKOL.md bölüm 4, 5 ve 6'nın birebir karşılığı)
# =============================================================================
# KAVRAM: dataclass
#   Normalde bir sınıf yazarken __init__ fonksiyonunda self.tur = tur ...
#   diye her alanı tek tek atamak gerekir. @dataclass "dekoratörü" (sınıfın
#   üstüne yazılan @ işaretli etiket) bunu bizim yerimize otomatik yazar.
#   frozen=True: nesne oluşturulduktan sonra alanları değiştirilemez
#   (yanlışlıkla tabloyu bozmayalım diye).


@dataclass(frozen=True)
class Alan:
    """Bir komut alanının (örn. "level") kuralı."""

    tur: type                 # beklenen Python türü: int, bool veya str
    en_az: int | None = None  # sayılar için alt sınır (dahil)
    en_cok: int | None = None  # sayılar için üst sınır (dahil)
    zorunlu: bool = False     # True ise bu alan mutlaka verilmeli


@dataclass(frozen=True)
class KomutSemasi:
    """Bir komutun kuralları: hangi kart(lar) anlar, hangi alanları alır."""

    dugumler: tuple            # bu komutu tanıyan kartlar, örn. ("B",)
    alanlar: dict              # alan adı -> Alan kuralı
    en_az_biri: tuple = ()     # bu alanlardan EN AZ BİRİ verilmeli (örn. light)
    # Başarılı ack'ten hemen sonra kart "state" mesajı da gönderir mi?
    # (PROTOKOL.md: "durumu değiştiren her başarılı komuttan sonra" ve status.)
    # Simülatör bu bilgiyi kullanır; köprü buna güvenmez.
    ardindan_durum_gelir: bool = True


# Tablonun kendisi. Anahtar = komut adı (karta giden "cmd" değeri).
# Alan adları İngilizcedir çünkü PROTOKOL.md'de öyle tanımlı.
KOMUTLAR = {
    # --- ortak komutlar (iki kart da) ---------------------------------------
    "ping": KomutSemasi(dugumler=("A", "B"), alanlar={}, ardindan_durum_gelir=False),
    "status": KomutSemasi(dugumler=("A", "B"), alanlar={}),

    # --- Düğüm B: NANO (aktüatörler) -----------------------------------------
    "light": KomutSemasi(
        dugumler=("B",),
        alanlar={"level": Alan(int, 0, 100), "on": Alan(bool)},
        en_az_biri=("level", "on"),
    ),
    "rgb": KomutSemasi(
        dugumler=("B",),
        alanlar={
            "r": Alan(int, 0, 255, zorunlu=True),
            "g": Alan(int, 0, 255, zorunlu=True),
            "b": Alan(int, 0, 255, zorunlu=True),
        },
    ),
    "fan": KomutSemasi(dugumler=("B",), alanlar={"speed": Alan(int, 0, 100, zorunlu=True)}),
    "curtain": KomutSemasi(dugumler=("B",), alanlar={"pos": Alan(int, 0, 100, zorunlu=True)}),
    "curtain_zero": KomutSemasi(dugumler=("B",), alanlar={}),
    "relay": KomutSemasi(dugumler=("B",), alanlar={"on": Alan(bool, zorunlu=True)}),
    "all_off": KomutSemasi(dugumler=("B",), alanlar={}),

    # --- Düğüm A: UNO (sensörler, yerel alarm) ------------------------------
    "arm": KomutSemasi(dugumler=("A",), alanlar={"on": Alan(bool, zorunlu=True)}),
    "siren": KomutSemasi(dugumler=("A",), alanlar={"on": Alan(bool, zorunlu=True)}),
    "silence": KomutSemasi(dugumler=("A",), alanlar={}),
    "lock": KomutSemasi(dugumler=("A",), alanlar={"open": Alan(bool, zorunlu=True)}),
    # lcd: PROTOKOL.md l1/l2'nin zorunlu olup olmadığını açıkça söylemiyor.
    # UNO firmware'i "en az biri olsun, olmayan boş satır" diye yorumluyor;
    # biz de öyle yapıyoruz (köprü zaten ikisini de hep gönderir). LCD metni
    # state'te yer almadığı için lcd komutundan sonra state gönderilmez.
    "lcd": KomutSemasi(
        dugumler=("A",),
        alanlar={
            "l1": Alan(str),
            "l2": Alan(str),
            "sec": Alan(int, 1, 60),
        },
        en_az_biri=("l1", "l2"),
        ardindan_durum_gelir=False,
    ),
    "config": KomutSemasi(
        dugumler=("A",),
        alanlar={
            "gas": Alan(int, 0, 1023),
            "water": Alan(int, 0, 1023),
            "fire_temp": Alan(int, 0, 50),   # DHT11 en fazla 50 °C ölçebildiği için
            "approach_cm": Alan(int, 5, 200),
            "clap": Alan(int, 0, 1023),
        },
        en_az_biri=("gas", "water", "fire_temp", "approach_cm", "clap"),
        # Eşikler state'te görünmediği için config'ten sonra da state gelmez
        # (UNO firmware'i böyle yapıyor).
        ardindan_durum_gelir=False,
    ),
}

# Kart bilinmeyen alanları yok sayar (PROTOKOL.md 1. bölüm). Yine de köprü
# tarafında yazım hatalarını ("levle" gibi) yakalamak için yalnızca şu ek
# alana izin veriyoruz. Başka tanınmayan alan gelirse göndermeden hata veririz.
IZINLI_EK_ALANLAR = ("room",)


# =============================================================================
# 4) DOĞRULAMA
# =============================================================================
def deger_dogrula(cmd: str, ad: str, deger, alan: Alan) -> None:
    """Tek bir alanın türünü ve aralığını kontrol eder. Hatalıysa GecersizArguman fırlatır.

    "-> None" bu fonksiyonun bir şey döndürmediğini söyler; işi "sorun varsa
    hata fırlatmak"tır.
    """
    # Hata mesajlarındaki {deger!r}: "!r" değeri Python'da yazıldığı gibi
    # gösterir; metinse tırnaklarıyla ('80'), sayıysa düz (80). Böylece "80"
    # metni ile 80 sayısı mesajda karışmaz.
    if alan.tur is bool:
        # type(deger) is bool: değerin türü TAM OLARAK bool mu? (True/False)
        # 1 veya "true" gibi değerleri kabul etmiyoruz; kart da etmez.
        if type(deger) is not bool:
            raise GecersizArguman(f"{cmd}.{ad} True/False olmali, gelen: {deger!r}")
        return

    if alan.tur is int:
        # DİKKAT: Python'da bool, int'in bir alt türüdür (True == 1).
        # Bu yüzden isinstance(True, int) True döner! Bool'u ayrıca reddediyoruz,
        # yoksa fan_ayarla(True) "hız 1" diye sessizce kabul edilirdi.
        if isinstance(deger, bool) or not isinstance(deger, int):
            raise GecersizArguman(f"{cmd}.{ad} tam sayi olmali, gelen: {deger!r}")
        if alan.en_az is not None and deger < alan.en_az:
            raise GecersizArguman(f"{cmd}.{ad} en az {alan.en_az} olabilir, gelen: {deger}")
        if alan.en_cok is not None and deger > alan.en_cok:
            raise GecersizArguman(f"{cmd}.{ad} en fazla {alan.en_cok} olabilir, gelen: {deger}")
        return

    if alan.tur is str:
        if not isinstance(deger, str):
            raise GecersizArguman(f"{cmd}.{ad} metin olmali, gelen: {deger!r}")
        return

    # Buraya gelinirse tabloya bilmediğimiz bir tür yazılmış demektir (programcı hatası).
    raise GecersizArguman(f"{cmd}.{ad} icin tanimsiz tur: {alan.tur}")


def komut_dogrula(cmd: str, alanlar: dict) -> KomutSemasi:
    """Komut adını ve bütün alanlarını PROTOKOL.md'ye göre kontrol eder.

    Her şey doğruysa komutun şemasını döndürür; değilse BilinmeyenKomut
    veya GecersizArguman fırlatır. Böylece hatalı komut KARTA HİÇ GİTMEZ.
    """
    if not isinstance(cmd, str):
        raise GecersizArguman(f"Komut adi metin olmali, gelen: {cmd!r}")

    # sozluk.get(anahtar) -> anahtar varsa değeri, yoksa None döndürür (hata vermez).
    sema = KOMUTLAR.get(cmd)
    if sema is None:
        raise BilinmeyenKomut(f"Bilinmeyen komut: {cmd!r}")

    # Tanınmayan alan var mı? (yazım hatalarını erken yakalamak için)
    for ad in alanlar:
        if ad not in sema.alanlar and ad not in IZINLI_EK_ALANLAR:
            raise GecersizArguman(f"'{cmd}' komutunda tanimsiz alan: {ad!r}")

    # Her alanı kuralına göre kontrol et.
    # .items() sözlüğü (anahtar, değer) çiftleri olarak gezmemizi sağlar.
    for ad, alan in sema.alanlar.items():
        if ad in alanlar:
            deger_dogrula(cmd, ad, alanlar[ad], alan)
        elif alan.zorunlu:
            raise GecersizArguman(f"'{cmd}' komutunda zorunlu alan eksik: {ad!r}")

    # "En az biri" kuralı (light ve config için).
    if sema.en_az_biri:
        verilen_var_mi = False
        for ad in sema.en_az_biri:
            if ad in alanlar:
                verilen_var_mi = True
        if not verilen_var_mi:
            raise GecersizArguman(
                f"'{cmd}' komutunda su alanlardan en az biri olmali: {', '.join(sema.en_az_biri)}"
            )
    return sema


# =============================================================================
# 5) KODLAMA (laptop -> kart)
# =============================================================================
def mesaj_satiri_yap(mesaj: dict) -> bytes:
    """Bir sözlüğü tek satırlık JSON baytlarına çevirir (sonunda \\n ile).

    separators=(",", ":") boşlukları atar: {"a":1,"b":2}. Hem karta giden
    satır kısalır (160 bayt sınırı!) hem de Arduino'nun işi kolaylaşır.
    ensure_ascii=True: ASCII olmayan bir harf kalsa bile \\u00e7 gibi kaçış
    koduna çevrilir; böylece hatta asla ASCII dışı bayt gitmez.
    """
    metin = json.dumps(mesaj, separators=(",", ":"), ensure_ascii=True)
    # .encode("ascii") metni (str) bayt dizisine (bytes) çevirir. Seri port
    # metin değil bayt gönderir.
    return metin.encode("ascii") + b"\n"


def komut_kodla(cmd: str, alanlar: dict, komut_id: int | None = None) -> bytes:
    """Bir komutu doğrular ve karta gönderilecek baytlara çevirir.

    Örnek:
        komut_kodla("light", {"level": 80}, 17)
        -> b'{"id":17,"cmd":"light","level":80}\\n'

    Hatalar:
        BilinmeyenKomut / GecersizArguman: komut veya alanlar hatalı
        SatirCokUzun: sonuç 160 baytı aşıyor
    """
    komut_dogrula(cmd, alanlar)

    # Python'da sözlükler eklendiği SIRAYI korur. Okunaklı olsun diye önce
    # id, sonra cmd, sonra diğer alanları ekliyoruz.
    mesaj = {}
    if komut_id is not None:
        if isinstance(komut_id, bool) or not isinstance(komut_id, int):
            raise GecersizArguman(f"id tam sayi olmali, gelen: {komut_id!r}")
        if komut_id < EN_KUCUK_ID or komut_id > EN_BUYUK_ID:
            raise GecersizArguman(f"id {EN_KUCUK_ID}-{EN_BUYUK_ID} arasinda olmali, gelen: {komut_id}")
        mesaj["id"] = komut_id
    mesaj["cmd"] = cmd
    for ad, deger in alanlar.items():
        # Metin alanlarındaki (örn. LCD yazısı) Türkçe harfleri çevir.
        if isinstance(deger, str):
            deger = ascii_yap(deger)
        mesaj[ad] = deger

    veri = mesaj_satiri_yap(mesaj)
    # len(veri) - 1: sondaki \n'yi saymıyoruz; sınır satırın içeriği içindir.
    if len(veri) - 1 > MAKS_SATIR_BAYT:
        raise SatirCokUzun(
            f"Komut satiri {len(veri) - 1} bayt; en fazla {MAKS_SATIR_BAYT} olabilir"
        )
    return veri


# =============================================================================
# 6) ÇÖZME (kart -> laptop)
# =============================================================================
def satir_coz(satir) -> dict | None:
    """Karttan gelen bir satırı sözlüğe çevirir. Anlaşılamayan satırda None döner.

    Seri hatta her zaman temiz veri gelmez: kart açılırken (bootloader)
    anlamsız baytlar, kablo oynarken yarım satırlar gelebilir. Bu fonksiyon
    böyle durumlarda ÇÖKMEZ; sadece None döndürür ve çağıran o satırı atlar.

    Geçerli sayılan mesaj: bir JSON nesnesi ve içinde metin türünde "type" alanı.
    """
    # Gelen veri bytes ise metne çevir. errors="replace": çözülemeyen baytlar
    # hata fırlatmak yerine "?" benzeri bir işaretle değiştirilir.
    if isinstance(satir, bytes):
        satir = satir.decode("utf-8", errors="replace")
    if not isinstance(satir, str):
        return None

    # .strip() baştaki ve sondaki boşlukları, \r ve \n karakterlerini siler.
    satir = satir.strip()
    if not satir:
        return None

    # Kart resetlenirken hatta birkaç anlamsız bayt (çöp) oluşabilir ve bunlar
    # bir sonraki satırın, çoğu zaman da hello'nun, BAŞINA yapışır:
    #     "\x00?{"type":"hello",...}"
    # Hello'yu kaybetmek pahalıdır (kartın yeniden başladığını ancak hello'dan
    # anlıyoruz). Bu yüzden ilk "{" karakterinden önceki her şeyi atıyoruz.
    # metin.find("{"): "{" karakterinin kaçıncı sırada olduğunu verir; yoksa -1.
    bas = satir.find("{")
    if bas > 0:
        satir = satir[bas:]      # dilimleme: "bas" sırasından sonuna kadar olan kısım

    # try/except: "dene; şu hata olursa çökme, except bloğunu çalıştır".
    # json.loads bozuk metinde ValueError (JSONDecodeError) fırlatır.
    # RecursionError: aşırı iç içe [[[[...]]]] gibi saçma girdilere karşı.
    try:
        mesaj = json.loads(satir)
    except (ValueError, RecursionError):
        return None

    if not isinstance(mesaj, dict):
        return None            # örn. "42" veya "[1,2]" geçerli JSON ama mesaj değil
    if not isinstance(mesaj.get("type"), str):
        return None            # her mesajda type alanı bulunmalı
    return mesaj
