"""
termostat.py — Laptopta çalışan basit sıcaklık takipçisi ("termostat").

SİSTEMDEKİ GÖREVİ
    Modül görevindeki örnek: "Kullanıcı sıcaklığın artırılmasını istediğinde sistem
    mevcut sıcaklığı kontrol eder ve uygun cihazı çalıştırır."

    Elimizde ısıtıcı, röle ve fan YOK (tek UNO + sensörler + şerit LED). Bu yüzden
    termostat gerçek bir cihazı çalıştırmaz; sıcaklığı hedefle karşılaştırır ve
    şerit LED ile GÖRSEL UYARI verir:
      * Oda hedefin epey altındaysa (ısıtma gerekir)  -> şerit MAVİ yanar,
      * Oda hedefin epey üstündeyse (soğutma gerekir) -> şerit KIRMIZI yanar,
      * Hedefe yakınsa                                 -> uyarı söner.
    Sıcaklık, UNO'daki DHT11 sensöründen okunur (ev.durum()).

    Kartlar karar VERMEZ (README, "Kim neye karar verir?"): "soğuk / sıcak" kararı
    burada, laptopta verilir; UNO yalnızca "rgb 0 80 255" komutunu uygular.

ŞERİT KİMİN? (çakışmayı önleme)
    Şerit aynı zamanda oda ışığımız. Termostat şeride YALNIZCA şu kuralla dokunur:
      * Şerit KAPALIYSA uyarı için yakar; uyarı bitince tekrar KAPATIR.
      * Şerit zaten AÇIKSA (kullanıcı ışığı ya da rengi ayarlamışsa) ona dokunmaz.
      * Uyarıyı biz yaktıktan sonra kullanıcı şeridi değiştirirse şeridi BIRAKIR,
        yani artık sönmesini ya da rengini değiştirmeyiz.
    serit_uyarisi=False verilirse şeride hiç dokunulmaz (yalnızca takip + olay).

KİMLER KULLANIYOR?
    ev_arkadasi_backend.py -> Modül 1'in (sesli asistan) "termostat" cihazı bu sınıfa bağlanır
    __main__.py            -> (isteğe bağlı) komut satırı
    tests/test_termostat.py

OKUMA SIRASI
    1) karar_ver()     -> saf karar fonksiyonu; dosyanın kalbi, kısa
    2) sicaklik_oku()  -> sıcaklığı Ev'den GÜVENLE okumak
    3) Termostat sınıfı: hedef_ayarla() -> adim() -> _serit_uyarisi()
       sonra baslat() / durdur() (arka plan thread'i)

KAVRAM: HİSTEREZİS (neden tek bir eşik yetmez?)
    "Sıcaklık 22'nin altındaysa MAVİ yak, üstündeyse söndür" desek ne olur? Oda
    21,9 °C iken mavi yanar, 22,0 olunca söner, 0,1 °C düşünce yine yanar... Şerit
    sürekli yanıp söner. Çözüm: iki eşik. Mavi "hedef - 0,5"te yanar; ancak hedefe
    ulaşınca söner. Arası "bant"tır: o sırada önceki durum korunur.
"""

import logging
import math
import threading
import time

from .hatalar import AkilliEvHatasi, GecersizArguman

log = logging.getLogger(__name__)

# Hedef sıcaklığın kabul edilen aralığı (°C). Yalnızca saçma değerleri (örn. 300)
# engeller. DHT11 zaten 0-50 °C ölçebiliyor.
EN_DUSUK_HEDEF_C = 5.0
EN_YUKSEK_HEDEF_C = 35.0

# UNO normalde 2 sn'de bir durum (state) gönderir. Son sıcaklık bundan daha
# ESKİYSE (örn. UNO dondu ama USB bağlantısı kopmadı) o değere güvenmeyiz.
# 10 sn = 5 kaçırılmış ölçüm.
VARSAYILAN_AZAMI_VERI_YASI_SN = 10.0

# Uyarı renkleri (r, g, b; her kanal 0-255).
SOGUK_RENGI = (0, 80, 255)    # mavi: oda soğuk
SICAK_RENGI = (255, 40, 0)    # kırmızı: oda sıcak


def _sayi_mi(deger) -> bool:
    """Gerçek ve sonlu bir sayı mı? (bool, None, metin, NaN ve sonsuz DEĞİL)

    Neden bool'u ayrıca eliyoruz? Python'da True aslında 1'e eşit bir tam sayıdır
    (isinstance(True, int) -> True). "Sıcaklık = True" ise bir hatadır, 1 °C değil.
    math.isfinite: NaN ("sayı değil") ve sonsuz değerleri reddeder.
    """
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        return False
    return math.isfinite(deger)


def _pozitif_sayi(ad: str, deger) -> float:
    """Parametre 0'dan büyük, sonlu bir sayı mı? Değilse GecersizArguman."""
    if not _sayi_mi(deger) or deger <= 0:
        raise GecersizArguman(f"{ad} 0'dan büyük bir sayı olmalı, gelen: {deger!r}")
    return float(deger)


# =============================================================================
# 1) SAF KARAR FONKSİYONU
# =============================================================================
def karar_ver(sicaklik_c, hedef_c, soguk_muydu, sicak_miydi,
              histerezis_c: float = 0.5, sicak_payi_c: float = 1.0) -> tuple:
    """Oda soğuk mu, sıcak mı? (soguk, sicak) ikilisini döndürür.

    sicaklik_c: ölçülen sıcaklık; bilinmiyorsa None
    hedef_c:    istenen sıcaklık
    soguk_muydu, sicak_miydi: bir önceki kararda ne idi (histerezis bandında
                önceki durumu korumak için gerekli)
    histerezis_c: "soğuk" kararı "hedef - histerezis" değerine inince başlar
    sicak_payi_c: "sıcak" kararı "hedef + pay" değerine çıkınca başlar

    Kurallar (hedef 22, histerezis 0,5, pay 1,0 için):
        sıcaklık         soğuk                 sıcak
        <= 21,5          EVET                  hayır
        21,5 - 22 arası  önceki durumu koru    hayır
        tam 22           hayır                 hayır
        22 - 23 arası    hayır                 önceki durumu koru
        >= 23            hayır                 EVET
        bilinmiyor       hayır                 hayır   (emin değilsek uyarı vermeyiz)
    """
    if not _sayi_mi(hedef_c):
        raise GecersizArguman(f"hedef_c bir sayı olmalı, gelen: {hedef_c!r}")
    _pozitif_sayi("histerezis_c", histerezis_c)
    _pozitif_sayi("sicak_payi_c", sicak_payi_c)

    # Sıcaklığı bilmiyorsak uyarı verme.
    if not _sayi_mi(sicaklik_c):
        return (False, False)

    if sicaklik_c <= hedef_c - histerezis_c:
        soguk = True
    elif sicaklik_c >= hedef_c:
        soguk = False
    else:
        soguk = bool(soguk_muydu)       # histerezis bandı: önceki durumu koru

    if sicaklik_c >= hedef_c + sicak_payi_c:
        sicak = True
    elif sicaklik_c <= hedef_c:
        sicak = False
    else:
        sicak = bool(sicak_miydi)       # bant: önceki durumu koru

    # İkisi aynı anda True OLAMAZ (soğuk hedefin altında, sıcak üstünde). Yine de
    # "emniyet kemeri": kural ileride bozulursa ikisi birden yanmasın.
    if soguk and sicak:
        return (False, False)
    return (soguk, sicak)


# =============================================================================
# 2) SICAKLIĞI GÜVENLE OKUMAK
# =============================================================================
def sicaklik_oku(ev, azami_veri_yasi_sn: float | None = VARSAYILAN_AZAMI_VERI_YASI_SN):
    """UNO'nun son bildirdiği sıcaklığı döndürür; güvenilir değilse None.

    None döndüğü durumlar (hepsi "bilmiyoruz" demektir):
      * UNO yok ya da bağlı değil (kablo çıkmış),
      * UNO henüz ölçmedi (DHT11 açılıştan ~2 sn sonra ilk kez okunur) ya da
        sensör bozuk (UNO o zaman "temp": null gönderir),
      * son ölçüm azami_veri_yasi_sn'den eski (UNO donmuş olabilir).
    ev.durum() önbellekten okur; karta soru sormaz, anında döner.
    """
    uno = ev.durum()["uno"]
    if not uno["bagli"] or not uno["durum"]:
        return None
    sicaklik = uno["durum"].get("temp")
    if not _sayi_mi(sicaklik):
        return None
    if azami_veri_yasi_sn is not None:
        zaman = uno["son_guncelleme"]          # time.time() cinsinden geliş anı
        if zaman is None or time.time() - zaman > azami_veri_yasi_sn:
            return None
    return float(sicaklik)


# =============================================================================
# 3) TERMOSTAT
# =============================================================================
class Termostat:
    """Bir Ev'in sıcaklığını hedefle karşılaştıran, şeritle uyaran nesne.

    Kullanım:
        termostat = Termostat(ev)
        termostat.baslat()             # arka planda 2 sn'de bir kontrol
        termostat.hedef_ayarla(24)     # etkinleşir; hemen bir kontrol yapılır
        print(termostat.durum())
        termostat.durdur()             # program biterken (uyarı şeridini söndürür)

    Termostat yalnızca hedef İLK KEZ ayarlanınca etkinleşir; o zamana kadar
    şeride hiç dokunmaz.
    """

    def __init__(self, ev, *, histerezis_c: float = 0.5, sogutma_payi_c: float = 1.0,
                 aralik_sn: float = 2.0, serit_uyarisi: bool = True,
                 azami_veri_yasi_sn: float | None = VARSAYILAN_AZAMI_VERI_YASI_SN):
        """Parametreler ('*'dan sonrakiler yalnızca ad=değer ile verilir):
            ev: akilli_ev.Ev nesnesi (rgb_ayarla, hepsini_kapat, durum kullanılır)
            histerezis_c: "soğuk" eşiği (hedef - histerezis), °C, > 0
            sogutma_payi_c: "sıcak" eşiği (hedef + pay), °C, > 0
            aralik_sn: arka plan thread'i kaç saniyede bir kontrol etsin
            serit_uyarisi: False ise şeride hiç dokunulmaz
            azami_veri_yasi_sn: sıcaklık bundan eskiyse "bilinmiyor" sayılır (None = sınırsız)
        """
        self.ev = ev
        self.histerezis_c = _pozitif_sayi("histerezis_c", histerezis_c)
        self.sogutma_payi_c = _pozitif_sayi("sogutma_payi_c", sogutma_payi_c)
        self.aralik_sn = _pozitif_sayi("aralik_sn", aralik_sn)
        self.serit_uyarisi = bool(serit_uyarisi)
        if azami_veri_yasi_sn is not None:
            azami_veri_yasi_sn = _pozitif_sayi("azami_veri_yasi_sn", azami_veri_yasi_sn)
        self.azami_veri_yasi_sn = azami_veri_yasi_sn

        # RLock: aynı thread kilidi iç içe alabilsin (adim -> _serit_uyarisi).
        self._kilit = threading.RLock()

        self._aktif = False
        self._hedef_c = None
        self._son_sicaklik = None      # son kararın dayandığı sıcaklık
        self._soguk = False
        self._sicak = False

        self._serit_bizde = None       # uyarıyı biz yaktıysak yaktığımız renk (r, g, b), yoksa None
        self._son_serit_komutu = 0.0   # time.time()

        self.son_hata = None

        self._thread = None
        self._dur = threading.Event()       # durdur() çağrıldı
        self._uyandir = threading.Event()   # "beklemeyi bırak, hemen kontrol et"

    @property
    def aktif(self) -> bool:
        """Termostat şu an sıcaklığı takip ediyor mu?"""
        return self._aktif

    def hedef_ayarla(self, hedef_c) -> None:
        """Hedef sıcaklığı ayarlar ve termostatı etkinleştirir.

        Bu metot karta komut GÖNDERMEZ; arka plan thread'ini uyandırır. Hemen
        sonuç görmek isteyen (Modül 1 backend'i) ardından adim() çağırır.
        """
        if not _sayi_mi(hedef_c):
            raise GecersizArguman(f"Hedef sıcaklık bir sayı olmalı, gelen: {hedef_c!r}")
        if not EN_DUSUK_HEDEF_C <= hedef_c <= EN_YUKSEK_HEDEF_C:
            raise GecersizArguman(
                f"Hedef sıcaklık {EN_DUSUK_HEDEF_C:g}-{EN_YUKSEK_HEDEF_C:g} °C arasında olmalı, gelen: {hedef_c}")
        with self._kilit:
            self._hedef_c = float(hedef_c)
            self._aktif = True
        self._uyandir.set()

    def devre_disi_birak(self) -> dict:
        """Termostatı kapatır; uyarıyı biz yaktıysak şeridi söndürür. Güncel durumu döndürür."""
        with self._kilit:
            self._aktif = False
            self._soguk = self._sicak = False
            self._serit_uyarisini_birak()
            return self._durum()

    def durum(self) -> dict:
        """{"aktif", "hedef_c", "sicaklik_c", "durum", "serit_uyarisi"} sözlüğü.

        durum: "soguk" | "normal" | "sicak" | None (termostat kapalıyken ya da
        sıcaklık bilinmiyorsa). serit_uyarisi: şerit şu an bizim uyarımızı mı gösteriyor.
        """
        with self._kilit:
            return self._durum()

    def adim(self) -> dict:
        """TEK bir kontrol adımı: sıcaklığı oku, karar ver, gerekirse şeridi güncelle.

        Komut YALNIZCA durum değişince gönderilir; her adımda aynı rengi karta
        boşuna yollamayız. Kart hatalarını (AkilliEvHatasi) kendisi yakalar,
        loglar ve son_hata'ya yazar; dışarıya fırlatmaz. Güncel durumu döndürür.
        """
        with self._kilit:
            if not self._aktif:
                self._serit_uyarisini_birak()
                return self._durum()

            sicaklik = sicaklik_oku(self.ev, self.azami_veri_yasi_sn)
            self._son_sicaklik = sicaklik
            self._soguk, self._sicak = karar_ver(
                sicaklik, self._hedef_c, self._soguk, self._sicak,
                self.histerezis_c, self.sogutma_payi_c)
            self._serit_uyarisi_uygula()
            return self._durum()

    def baslat(self) -> None:
        """aralik_sn'de bir adim() çağıran arka plan thread'ini başlatır.

        daemon=True: ana program bitince bu thread programın kapanmasını
        engellemesin. (Yine de kapanırken durdur() çağırmak doğrusudur.)
        """
        with self._kilit:
            if self._thread is not None and self._thread.is_alive():
                return
            self._dur.clear()
            self._thread = threading.Thread(target=self._dongu, name="akilli-ev-termostat",
                                            daemon=True)
            self._thread.start()

    def durdur(self) -> None:
        """Thread'i durdurur ve uyarı şeridini (biz yaktıysak) söndürür."""
        self._dur.set()
        self._uyandir.set()          # bekleyen thread hemen uyansın
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=5.0)
        self._thread = None
        try:
            self.devre_disi_birak()
        except Exception:
            log.exception("Termostat durdurulurken hata")

    # ------------------------------------------------------------------ iç işler
    def _dongu(self) -> None:
        """Arka plan thread'inin gövdesi."""
        while not self._dur.is_set():
            self._uyandir.wait(self.aralik_sn)
            self._uyandir.clear()
            if self._dur.is_set():
                break
            try:
                self.adim()
            except Exception:
                log.exception("Termostat adımında beklenmeyen hata; termostat çalışmaya devam ediyor")

    def _durum(self) -> dict:
        if not self._aktif or not _sayi_mi(self._son_sicaklik):
            etiket = None
        elif self._soguk:
            etiket = "soguk"
        elif self._sicak:
            etiket = "sicak"
        else:
            etiket = "normal"
        return {
            "aktif": self._aktif,
            "hedef_c": self._hedef_c,
            "sicaklik_c": self._son_sicaklik,
            "durum": etiket,
            "serit_uyarisi": self._serit_bizde is not None,
        }

    def _hatayi_bildir(self, metin: str) -> None:
        """Komut hatasını son_hata'ya yazar; AYNI hata tekrarlanıyorsa ekrana yazmaz."""
        if metin != self.son_hata:
            log.warning("Termostat: %s", metin)
        else:
            log.debug("Termostat (tekrar): %s", metin)
        self.son_hata = metin

    def _hata_duzeldi(self) -> None:
        if self.son_hata is not None:
            log.info("Termostat: komutlar yeniden çalışıyor (önceki hata: %s)", self.son_hata)
        self.son_hata = None

    def _serit_durumu(self):
        """Şeridin UNO'dan bilinen son durumu: (rgb listesi, lamp, güncelleme zamanı) ya da None."""
        uno = self.ev.durum()["uno"]
        durum, zaman = uno["durum"], uno["son_guncelleme"]
        if not uno["bagli"] or not durum or zaman is None:
            return None
        return durum.get("rgb"), durum.get("lamp"), zaman

    def _serit_uyarisi_uygula(self) -> None:
        """Karara göre şerit uyarısını yakar, değiştirir ya da söndürür."""
        if not self.serit_uyarisi:
            return
        istenen = SOGUK_RENGI if self._soguk else SICAK_RENGI if self._sicak else None

        # Uyarıyı biz yakmıştık ama kullanıcı şeridi değiştirdi mi? O zaman bırak.
        if self._serit_bizde is not None:
            bilinen = self._serit_durumu()
            if bilinen is not None:
                rgb, _lamp, zaman = bilinen
                if zaman > self._son_serit_komutu and rgb is not None \
                        and tuple(rgb) != tuple(self._serit_bizde):
                    log.info("Termostat: şerit kullanıcı tarafından değiştirildi; uyarı bırakıldı")
                    self._serit_bizde = None

        if istenen is None:
            self._serit_uyarisini_birak()
            return
        if self._serit_bizde == istenen:
            return                                   # zaten istenen renkte
        if self._serit_bizde is None:
            # Şerit boş mu? Yalnızca KAPALIYSA uyarı için yakarız.
            bilinen = self._serit_durumu()
            if bilinen is None:
                return                               # UNO'dan durum yok: dokunma
            _rgb, lamp, _zaman = bilinen
            if lamp != 0:
                return                               # kullanıcının ışığı açık: dokunma
        self._son_serit_komutu = time.time()
        try:
            self.ev.rgb_ayarla(*istenen)
        except AkilliEvHatasi as hata:
            self._hatayi_bildir(f"Şerit uyarısı gönderilemedi: {hata}")
            return
        self._serit_bizde = istenen
        self._hata_duzeldi()
        log.info("Termostat: şerit uyarısı %s", "MAVİ (soğuk)" if self._soguk else "KIRMIZI (sıcak)")

    def _serit_uyarisini_birak(self) -> None:
        """Uyarıyı biz yaktıysak ve kullanıcı değiştirmediyse şeridi söndürür."""
        if self._serit_bizde is None:
            return
        bilinen = self._serit_durumu()
        degismis = bilinen is not None and bilinen[0] is not None \
            and tuple(bilinen[0]) != tuple(self._serit_bizde) \
            and bilinen[2] > self._son_serit_komutu
        if degismis:
            self._serit_bizde = None                 # kullanıcının şeridi: dokunma
            return
        self._son_serit_komutu = time.time()
        try:
            self.ev.hepsini_kapat()
        except AkilliEvHatasi as hata:
            self._hatayi_bildir(f"Şerit uyarısı söndürülemedi: {hata}")
            return                                   # _serit_bizde kalır; sonraki adım yeniden dener
        self._serit_bizde = None
        self._hata_duzeldi()
        log.info("Termostat: şerit uyarısı söndü")
