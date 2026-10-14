"""
komutlar.py — Yapay zekâ ve mobil uygulama için İZİN LİSTESİ.

SİSTEMDEKİ GÖREVİ
    Takım raporundaki kural: "Yapay zekâ cihazlara doğrudan değil, izin
    listesindeki fonksiyonlar üzerinden erişir." Bu dosya o listedir.

    Yapay zekâ (Modül 1) bir cümleyi anladıktan sonra şöyle bir karar üretir:
        {"ad": "isik_ayarla", "argumanlar": {"seviye": 80}}
    Bu karar DOĞRUDAN çalıştırılmaz; önce calistir() fonksiyonundan geçer:
      1) Komut listede mi?                  değilse -> IzinYok
      2) Argümanlar doğru tür ve aralıkta mı? değilse -> GecersizArguman
      3) Komut kritik mi (kilit, alarm...)?  onay yoksa -> OnayGerekli
      4) Hepsi tamamsa Ev'deki ilgili metodu çağırır.

    Neden bu kadar dikkat? Dil modelleri bazen "uydurur" (hallucination):
    olmayan bir komut adı, 150'lik parlaklık, ya da kullanıcının istemediği
    bir anda "kapıyı aç" kararı üretebilir. İzin listesi bu hataların
    evdeki cihazlara ulaşmasını engelleyen güvenlik katmanıdır.

KİMLER KULLANIYOR?
    Modül 1 (yapay zekâ), Modül 4 (mobil API) -> calistir()
    Modül 1 ayrıca llm_arac_tanimlari() ile komut listesini dil modeline
    "araç (tool) tanımı" olarak verebilir.
    __main__.py -> komut satırı da komutları buradan çalıştırır.

OKUMA SIRASI
    IZINLI_KOMUTLAR tablosu -> calistir() -> argumanlari_dogrula()
"""

from dataclasses import dataclass

from .ev import ODALAR, Ev
from .hatalar import GecersizArguman, IzinYok, OnayGerekli


@dataclass(frozen=True)
class Arguman:
    """Bir argümanın kuralı (protokol.Alan'a benzer ama Türkçe adlar ve açıklama içerir)."""

    tur: type                     # int, bool veya str
    aciklama: str                 # insana / dil modeline gösterilecek açıklama
    en_az: int | None = None      # sayılar için alt sınır
    en_cok: int | None = None     # sayılar için üst sınır
    zorunlu: bool = False
    secenekler: tuple = ()        # metinler için izin verilen değerler (boşsa serbest)
    en_uzun: int | None = None    # metinler için en fazla karakter


@dataclass(frozen=True)
class KomutTanimi:
    """İzin listesindeki bir komut."""

    fonksiyon: object             # çağrılacak Ev metodu (örn. Ev.isik_ayarla)
    aciklama: str
    argumanlar: dict              # argüman adı -> Arguman
    kritik: bool = False          # True ise kullanıcı onayı şart
    en_az_biri: tuple = ()        # bu argümanlardan en az biri verilmeli


# NOT: "fonksiyon=Ev.isik_ayarla" yazarken parantez YOK; fonksiyonu çağırmıyor,
# fonksiyonun kendisini tabloya koyuyoruz. Sonra şöyle çağrılır:
#     Ev.isik_ayarla(ev, seviye=80)   ki bu,   ev.isik_ayarla(seviye=80)   ile aynıdır.
IZINLI_KOMUTLAR = {
    # ---------------------------------------------------------------- NANO
    "isik_ayarla": KomutTanimi(
        fonksiyon=Ev.isik_ayarla,
        aciklama="Odanin isigini ayarlar. 'seviye' 0-100 parlaklik (0 kapali) "
                 "veya 'acik' true/false (true: son parlaklik).",
        argumanlar={
            "seviye": Arguman(int, "Parlaklik yuzdesi, 0-100", 0, 100),
            "acik": Arguman(bool, "true: ac (son parlaklik), false: kapat"),
            "oda": Arguman(str, "Oda adi", secenekler=tuple(ODALAR)),
        },
        en_az_biri=("seviye", "acik"),
    ),
    "rgb_ayarla": KomutTanimi(
        fonksiyon=Ev.rgb_ayarla,
        aciklama="Ruh hali RGB isiginin rengini ayarlar (her kanal 0-255).",
        argumanlar={
            "r": Arguman(int, "Kirmizi 0-255", 0, 255, zorunlu=True),
            "g": Arguman(int, "Yesil 0-255", 0, 255, zorunlu=True),
            "b": Arguman(int, "Mavi 0-255", 0, 255, zorunlu=True),
        },
    ),
    "fan_ayarla": KomutTanimi(
        fonksiyon=Ev.fan_ayarla,
        aciklama="Fan hizini ayarlar (0 dur, 100 tam hiz).",
        argumanlar={"hiz": Arguman(int, "Hiz yuzdesi 0-100", 0, 100, zorunlu=True)},
    ),
    "perde_ayarla": KomutTanimi(
        fonksiyon=Ev.perde_ayarla,
        aciklama="Perdeyi hedef konuma goturur (0 kapali, 100 acik).",
        argumanlar={"konum": Arguman(int, "Konum yuzdesi 0-100", 0, 100, zorunlu=True)},
    ),
    "perde_sifirla": KomutTanimi(
        fonksiyon=Ev.perde_sifirla,
        aciklama="Kalibrasyon: perde elle kapatildiktan sonra mevcut konumu 0 kabul eder.",
        argumanlar={},
    ),
    "role_ayarla": KomutTanimi(
        fonksiyon=Ev.role_ayarla,
        aciklama="Roleye bagli cihazi acar/kapatir.",
        argumanlar={"acik": Arguman(bool, "true: ac, false: kapat", zorunlu=True)},
    ),
    "hepsini_kapat": KomutTanimi(
        fonksiyon=Ev.hepsini_kapat,
        aciklama="Isik, RGB, fan ve roleyi kapatir (perdeye dokunmaz).",
        argumanlar={},
    ),
    # ---------------------------------------------------------------- UNO
    "guvenlik_modu": KomutTanimi(
        fonksiyon=Ev.guvenlik_modu,
        aciklama="Guvenlik modunu acar/kapatir (acikken hareket/kapi izinsiz giris sayilir).",
        argumanlar={"acik": Arguman(bool, "true: kur, false: kapat", zorunlu=True)},
        kritik=True,
    ),
    "siren": KomutTanimi(
        fonksiyon=Ev.siren,
        aciklama="Sireni acar/kapatir.",
        argumanlar={"acik": Arguman(bool, "true: ac, false: kapat", zorunlu=True)},
        kritik=True,
    ),
    "alarm_sustur": KomutTanimi(
        fonksiyon=Ev.alarm_sustur,
        aciklama="Acil durum alarmini 5 dakika susturur ve sireni kapatir.",
        argumanlar={},
        kritik=True,
    ),
    "kilit": KomutTanimi(
        fonksiyon=Ev.kilit,
        aciklama="Kapi kilidini acar (true) veya kilitler (false).",
        argumanlar={"acik": Arguman(bool, "true: kilidi ac, false: kilitle", zorunlu=True)},
        kritik=True,
    ),
    "lcd_yaz": KomutTanimi(
        fonksiyon=Ev.lcd_yaz,
        aciklama="LCD ekranda gecici mesaj gosterir (satir basina en fazla 16 karakter).",
        argumanlar={
            "satir1": Arguman(str, "Ust satir", zorunlu=True, en_uzun=64),
            "satir2": Arguman(str, "Alt satir", en_uzun=64),
            "sure": Arguman(int, "Gosterim suresi (saniye) 1-60", 1, 60),
        },
    ),
    # esik_ayarla: Görev tanımındaki kritik listesinde yok; ama gaz eşiğini
    # 1023 yapmak gaz alarmını fiilen KAPATIR. Bu yüzden güvenlik için kritik saydık.
    "esik_ayarla": KomutTanimi(
        fonksiyon=Ev.esik_ayarla,
        aciklama="Sensor esiklerini degistirir (kalibrasyon).",
        argumanlar={
            "gaz": Arguman(int, "Gaz alarm esigi 0-1023", 0, 1023),
            "su": Arguman(int, "Su alarm esigi 0-1023", 0, 1023),
            "yangin_sicaklik": Arguman(int, "Yangin sicaklik esigi 0-50 C", 0, 50),
            "yaklasma_cm": Arguman(int, "Yaklasma mesafesi 5-200 cm", 5, 200),
            "alkis": Arguman(int, "Alkis ses esigi 0-1023", 0, 1023),
        },
        en_az_biri=("gaz", "su", "yangin_sicaklik", "yaklasma_cm", "alkis"),
        kritik=True,
    ),
    # ---------------------------------------------------------------- okuma
    "durum_oku": KomutTanimi(
        fonksiyon=Ev.durum,
        aciklama="Evin son durumunu (sensorler, cihazlar, alarmlar) dondurur.",
        argumanlar={},
    ),
}


def argumanlari_dogrula(ad: str, tanim: KomutTanimi, argumanlar: dict) -> None:
    """Argümanları tanıma göre kontrol eder; hatalıysa GecersizArguman fırlatır."""
    # Tanımsız argüman var mı? (dil modeli "parlaklik" gibi uydurma ad verebilir)
    for arg_adi in argumanlar:
        if arg_adi not in tanim.argumanlar:
            raise GecersizArguman(f"{ad}: tanimsiz arguman {arg_adi!r}")

    for arg_adi, kural in tanim.argumanlar.items():
        if arg_adi not in argumanlar:
            if kural.zorunlu:
                raise GecersizArguman(f"{ad}: zorunlu arguman eksik: {arg_adi!r}")
            continue
        deger = argumanlar[arg_adi]

        if kural.tur is bool:
            if type(deger) is not bool:
                raise GecersizArguman(f"{ad}.{arg_adi} true/false olmali, gelen: {deger!r}")
        elif kural.tur is int:
            # bool, int'in alt türüdür; True'yu 1 diye kabul etmemek için ayrıca kontrol.
            if isinstance(deger, bool) or not isinstance(deger, int):
                raise GecersizArguman(f"{ad}.{arg_adi} tam sayi olmali, gelen: {deger!r}")
            if kural.en_az is not None and deger < kural.en_az:
                raise GecersizArguman(f"{ad}.{arg_adi} en az {kural.en_az}, gelen: {deger}")
            if kural.en_cok is not None and deger > kural.en_cok:
                raise GecersizArguman(f"{ad}.{arg_adi} en fazla {kural.en_cok}, gelen: {deger}")
        elif kural.tur is str:
            if not isinstance(deger, str):
                raise GecersizArguman(f"{ad}.{arg_adi} metin olmali, gelen: {deger!r}")
            if kural.secenekler and deger not in kural.secenekler:
                raise GecersizArguman(
                    f"{ad}.{arg_adi} su degerlerden biri olmali: {', '.join(kural.secenekler)}")
            if kural.en_uzun is not None and len(deger) > kural.en_uzun:
                raise GecersizArguman(f"{ad}.{arg_adi} en fazla {kural.en_uzun} karakter olabilir")

    if tanim.en_az_biri:
        verilen_var_mi = False
        for arg_adi in tanim.en_az_biri:
            if arg_adi in argumanlar:
                verilen_var_mi = True
        if not verilen_var_mi:
            raise GecersizArguman(
                f"{ad}: su argumanlardan en az biri verilmeli: {', '.join(tanim.en_az_biri)}")


def calistir(ev: Ev, ad: str, argumanlar: dict | None = None, onaylandi: bool = False):
    """İzin listesindeki bir komutu güvenle çalıştırır. Modül 1 ve 4'ün giriş noktası.

    ev: çalışan Ev nesnesi
    ad: komut adı, örn. "isik_ayarla"
    argumanlar: örn. {"seviye": 80}
    onaylandi: kritik komutlarda kullanıcı "evet" dediyse True ver. Yalnızca
        gerçek True/False kabul edilir (aşağıdaki açıklamaya bak).

    Döndürdüğü: Ev metodunun döndürdüğü (çoğunlukla None; durum_oku için sözlük).

    Hatalar (hepsi hatalar.py'de):
        IzinYok, GecersizArguman, OnayGerekli  -> karta hiçbir şey GİTMEDEN
        BaglantiYok, ZamanAsimi, KomutReddedildi -> karta gönderilirken
    """
    if argumanlar is None:
        argumanlar = {}

    tanim = IZINLI_KOMUTLAR.get(ad)
    if tanim is None:
        raise IzinYok(f"{ad!r} izin listesinde yok")
    if not isinstance(argumanlar, dict):
        raise GecersizArguman("argumanlar bir sozluk (dict) olmali")

    # ONAY NEDEN TAM OLARAK True OLMALI?
    # Python'da "if not onaylandi" yazsaydık, boş olmayan HER değer "doğru"
    # sayılırdı (buna "truthiness" denir): "false" metni, "hayir", 1, [0]...
    # Mobil uygulamadan {"onay": "false"} gibi bir JSON gelse kapı kilidi
    # ONAYSIZ açılırdı! Güvenlik kapısında bu kadar gevşek olamayız; bu
    # yüzden yalnızca gerçek bool değer (True/False) kabul ediyoruz.
    # type(x) is bool: türü TAM OLARAK bool mu? (1 veya "true" değil)
    if type(onaylandi) is not bool:
        raise GecersizArguman(f"onaylandi True/False olmali, gelen: {onaylandi!r}")

    # Önce argümanları kontrol ediyoruz, SONRA onayı. Böylece yapay zekâ
    # kullanıcıya hatalı bir komut için boşuna onay sormamış olur.
    argumanlari_dogrula(ad, tanim, argumanlar)

    # "is not True": değer True nesnesinin KENDİSİ değilse. Yukarıdaki tür
    # kontrolüyle birlikte "onay ancak açıkça True verildiyse var" demektir.
    if tanim.kritik and onaylandi is not True:
        raise OnayGerekli(f"{ad!r} kritik bir komut; kullanicidan onay alinmali")

    # **argumanlar: sözlüğü "ad=değer" parametrelerine açar.
    # {"seviye": 80} -> Ev.isik_ayarla(ev, seviye=80)
    return tanim.fonksiyon(ev, **argumanlar)


def llm_arac_tanimlari() -> list:
    """İzin listesini, dil modellerinin anladığı "araç (tool) tanımı" biçiminde verir.

    Çıktıdaki "parameters" kısmı JSON Schema biçimindedir (dil modeli API'lerinin
    çoğu bu biçimi kabul eder). Modül 1 bunu modele verip "hangi aracı hangi
    argümanla çağırmalıyım?" sorusunun cevabını calistir()'a iletebilir.
    """
    tur_adlari = {int: "integer", bool: "boolean", str: "string"}
    araclar = []
    for ad, tanim in IZINLI_KOMUTLAR.items():
        ozellikler = {}
        zorunlular = []
        for arg_adi, kural in tanim.argumanlar.items():
            sema = {"type": tur_adlari[kural.tur], "description": kural.aciklama}
            if kural.en_az is not None:
                sema["minimum"] = kural.en_az
            if kural.en_cok is not None:
                sema["maximum"] = kural.en_cok
            if kural.secenekler:
                sema["enum"] = list(kural.secenekler)
            if kural.en_uzun is not None:
                sema["maxLength"] = kural.en_uzun
            ozellikler[arg_adi] = sema
            if kural.zorunlu:
                zorunlular.append(arg_adi)
        aciklama = tanim.aciklama
        if tanim.kritik:
            aciklama = aciklama + " KRITIK: kullanicidan acik onay alinmadan cagirma."
        araclar.append({
            "name": ad,
            "description": aciklama,
            "parameters": {"type": "object", "properties": ozellikler, "required": zorunlular},
        })
    return araclar
