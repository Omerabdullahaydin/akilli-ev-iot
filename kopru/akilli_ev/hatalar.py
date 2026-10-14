"""
hatalar.py — Köprünün fırlatabileceği bütün hata (istisna) türleri tek yerde.

SİSTEMDEKİ GÖREVİ
    Diğer dosyalar (protokol.py, dugum.py, ev.py, komutlar.py) bir şey ters
    gittiğinde buradaki hatalardan birini "fırlatır" (raise). Köprüyü kullanan
    diğer modüller (yapay zekâ, mobil API) bu hataları "yakalayıp" (except)
    kullanıcıya anlamlı bir cevap verir: "Kart cevap vermedi", "Bu komut için
    onay gerekiyor" gibi.

OKUMA SIRASI
    Bu dosya en kısa ve en bağımsız dosyadır; paketi okumaya buradan başlamak
    iyidir. Sonra protokol.py'ye geç.

KAVRAM: İSTİSNA (exception) NEDİR?
    Python'da bir fonksiyon işini yapamazsa "raise HataTuru('mesaj')" ile bir
    istisna fırlatır. O anda fonksiyon durur; istisna, onu çağıran koda doğru
    yukarı "kabarcık gibi" çıkar. Çağıran kod şöyle yakalayabilir:

        try:
            ev.isik_ayarla(seviye=80)        # denenecek iş
        except ZamanAsimi:
            print("Kart cevap vermedi")      # hata olursa yapılacak iş

    Yakalanmazsa program durur ve ekrana hata yazdırılır.

KAVRAM: SINIF ve KALITIM (inheritance)
    "class A(B):" yazınca A, B'nin bütün özelliklerini devralır; A, B'nin
    "özel bir çeşidi" olur. Hata sınıflarında bunun faydası şudur:
    "except AkilliEvHatasi:" yazan biri, ondan türeyen BÜTÜN hataları
    (ZamanAsimi, KomutReddedildi, ...) tek seferde yakalar.

    Hiyerarşi (kim kimden türüyor):

        Exception                      (Python'un kendi temel hata sınıfı)
        └── AkilliEvHatasi             (bu paketin bütün hatalarının atası)
            ├── GecersizArguman        (+ ValueError) yanlış tür / aralık dışı değer
            │   ├── BilinmeyenKomut    protokolde olmayan komut adı
            │   ├── BilinmeyenOda      oda kayıt defterinde olmayan oda
            │   └── SatirCokUzun       kodlanan satır 160 baytı geçti
            ├── BaglantiYok            kart bağlı değil / bağlantı koptu
            ├── ZamanAsimi             kart, denemelere rağmen ack göndermedi
            ├── KomutReddedildi        kart ack gönderdi ama ok:false dedi
            ├── IzinYok                komut izin listesinde yok (komutlar.py)
            ├── OnayGerekli            kritik komut, kullanıcı onayı gerekli
            └── BaglantiKoptu          (paket içi) port okunamadı/yazılamadı
"""


class AkilliEvHatasi(Exception):
    """Bu paketteki bütün hataların ortak atası.

    İçi boş (yalnızca bu açıklama var) çünkü yeni bir davranış eklemiyoruz;
    sadece "bu hata bizim paketten geldi" diye bir etiket oluşturuyoruz.
    """


class GecersizArguman(AkilliEvHatasi, ValueError):
    """Bir komuta verilen değer yanlış: türü hatalı, aralık dışında ya da eksik.

    İki atası var (çoklu kalıtım): hem AkilliEvHatasi hem de Python'un kendi
    ValueError'ı. Böylece "except ValueError" yazan biri de bunu yakalayabilir.
    Bu hata komut KARTA GİTMEDEN, laptopta fırlatılır; yani kart hiç rahatsız
    edilmez.
    """


class BilinmeyenKomut(GecersizArguman):
    """PROTOKOL.md'de olmayan bir komut adı kullanıldı (örn. "lihgt")."""


class BilinmeyenOda(GecersizArguman):
    """Oda kayıt defterinde olmayan bir oda istendi (şimdilik yalnızca "salon")."""


class SatirCokUzun(GecersizArguman):
    """Kodlanan JSON satırı karta gönderilebilecek en büyük boyutu (160 bayt) aştı."""


class BaglantiYok(AkilliEvHatasi):
    """İlgili kart şu an bağlı değil (USB çıkmış, port bulunamamış...)."""


class ZamanAsimi(AkilliEvHatasi):
    """Komut gönderildi ama kart, bütün denemelere rağmen ack (yanıt) göndermedi."""


class KomutReddedildi(AkilliEvHatasi):
    """Kart komutu aldı ama "ok": false ile reddetti.

    Kartın gönderdiği hata kodunu (örn. "bad_arg", "disabled") .err alanında
    saklarız ki çağıran kod hangi sebeple reddedildiğini öğrenebilsin.
    """

    # __init__: Bir sınıftan nesne oluşturulurken otomatik çalışan "kurucu"
    # fonksiyondur. "self", oluşturulan nesnenin kendisidir; self.err = ...
    # dediğimizde nesnenin üzerine "err" adlı bir bilgi yapıştırırız.
    def __init__(self, cmd: str, err: str | None):
        # Type hint (tür ipucu): "cmd: str" demek "cmd bir metin olmalı" demektir.
        # "str | None" ise "ya metin ya da None (hiçbir şey)" demektir.
        # Python bunları ZORLAMAZ; okuyan insan ve editör için bilgidir.
        self.cmd = cmd
        self.err = err
        # super().__init__(...) atanın (Exception) kurucusunu çağırır; böylece
        # hata ekrana yazdırıldığında bu mesaj görünür.
        # f"..." (f-string): Metnin içine {} ile değişken yerleştirir.
        # cmd = "lock" ise f"Kart '{cmd}'" -> "Kart 'lock'" olur.
        super().__init__(f"Kart '{cmd}' komutunu reddetti (hata kodu: {err})")


class IzinYok(AkilliEvHatasi):
    """İstenen komut izin listesinde (komutlar.IZINLI_KOMUTLAR) yok."""


class OnayGerekli(AkilliEvHatasi):
    """Komut kritik (kilit, alarm susturma...) ve kullanıcı onayı verilmeden çağrıldı."""


class BaglantiKoptu(AkilliEvHatasi):
    """Taşıma katmanı (seri port / simülatör) okunamadı ya da yazılamadı.

    Bu hata genellikle paketin İÇİNDE kalır: dugum.py onu yakalar, bağlantıyı
    "kopuk" diye işaretler ve arka planda yeniden bağlanmayı dener. Dışarıya
    çoğunlukla BaglantiYok olarak yansır.
    """
