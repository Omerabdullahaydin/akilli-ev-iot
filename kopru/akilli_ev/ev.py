"""
ev.py — Dış dünyaya açılan tek kapı: Ev sınıfı.

SİSTEMDEKİ GÖREVİ
    Diğer modüller (yapay zekâ, mobil uygulama API'si, senaryo motoru)
    kartların, portların, JSON'un, id'lerin ayrıntısını bilmek zorunda
    değil. Sadece şunu yazarlar:

        ev = Ev.seri_porttan()          # veya Ev.simulator_ile()
        ev.isik_ayarla(seviye=80)
        ev.olay_dinle(benim_fonksiyonum)
        print(ev.durum())

    Bu tasarım kalıbına "cephe" (facade) denir: karmaşık bir sistemin önüne
    basit bir ön yüz koymak.

    Ev ayrıca şu "akıllı" işleri kendiliğinden yapar:
      * Kart yeniden başlarsa şerit LED'in (ışık/RGB) ayarını ve UNO'nun
        güvenlik modu/eşik ayarlarını geri yükler.
      * Olayları AYRI bir thread'de dinleyicilere dağıtır (kilitlenmeyi önlemek için).

KİMLER KULLANIYOR?
    komutlar.py  -> yapay zekâ/mobil için izin listesi; Ev metotlarını çağırır
    __main__.py  -> komut satırı arayüzü
    ornek_kullanim.py, tests/

OKUMA SIRASI
    1) Ev.simulator_ile ve Ev.seri_porttan (Ev nasıl oluşturulur)
    2) "Cihaz komutları" bölümü (isik_ayarla, rgb_ayarla, ...)
    3) "Olay dağıtımı" bölümü (thread + Queue; neden gerekli)
    4) "Kart yeniden başlayınca geri yükleme" bölümü

KAVRAM: Queue (kuyruk)
    queue.Queue, thread'ler arasında güvenle veri aktaran bir "sıra"dır.
    Bir thread .put(x) ile sona ekler, başka bir thread .get() ile baştan
    alır. Kuyruk boşsa .get() bir şey gelene kadar bekler. Kilit işini
    kendisi halleder; ayrıca Lock kullanmaya gerek kalmaz.
"""

import logging
import os
import queue
import threading
from dataclasses import dataclass

from . import protokol, simulator
from .dugum import Dugum
from .hatalar import AkilliEvHatasi, BaglantiYok, BilinmeyenOda, GecersizArguman
from .simulator import Saat, SimUno
from .tasima import SeriTasima, SimTasima, kartlari_bul

log = logging.getLogger(__name__)

# UNO'NUN AÇILIŞ MEŞGULİYETİ
# UNO firmware'i hello'yu setup()'ın BAŞINDA gönderir (PROTOKOL.md "en geç
# 2 sn içinde hello" kuralını kaçırmamak için), sonra LCD'yi (~1,05 sn) ve
# RFID'i (~0,1 sn) başlatır. Bu ~1,2 sn boyunca loop() çalışmadığı için gelen
# komutlar kartın tamponunda bekler, ack gelmez. Köprü bu yüzden UNO'nun
# hello'sundan sonra bu kadar saniye bekleyip ancak ondan sonra komut gönderir.
# 1,5 = ölçülen ~1,2 sn + güvenlik payı.
UNO_ACILIS_MESGUL_SN = 1.5

# Oda kayıt defteri: hangi odada hangi cihaz var. Şimdilik prototipte tek oda
# (salon) ve tek ışık var. İleride oda eklenirse buraya yazılır; bilinmeyen
# oda istenirse BilinmeyenOda hatası verilir (yapay zekâ "mutfak ışığını aç"
# derse sessizce salonu açmasın diye).
ODALAR = {
    "salon": {"isik": True},
}

# Port adını elle vermek için ortam değişkeni (PowerShell'de:
#   $env:AKILLI_EV_UNO_PORT = "COM7"  ). Ortam değişkeni, program dışından
# programa ayar geçirmenin bir yoludur.
ORTAM_UNO_PORT = "AKILLI_EV_UNO_PORT"


@dataclass
class Simulasyon:
    """Ev.simulator_ile() ile oluşturulan sahte dünyaya erişim (sadece simülasyonda dolu)."""

    uno: SimUno
    saat: Saat
    uno_tasima: SimTasima

    def zamani_ilerlet(self, saniye: float) -> None:
        """Simülasyon saatini ileri sarar ve kartın bu süreyi işlemesini sağlar."""
        self.saat.ilerlet(saniye)
        self.uno.guncelle()


class Ev:
    """Akıllı evin tamamı: tek Arduino UNO (sensörler, alarm, şerit LED).

    Doğrudan Ev(...) ile de oluşturulabilir ama genelde şu iki kısa yol kullanılır:
        Ev.simulator_ile()   -> donanımsız deneme
        Ev.seri_porttan()    -> gerçek kartlar

    'with' ile kullanılabilir; blok bitince kapat() otomatik çağrılır:
        with Ev.simulator_ile() as ev:
            ev.isik_ayarla(seviye=50)
    """

    def __init__(self, uno_tasima=None, *,
                 hello_bekleme: float = 3.0,
                 komut_zaman_asimi: float = 0.3,
                 komut_deneme: int = 3,
                 yeniden_baglanma_araligi: float = 2.0,
                 uno_acilis_bekleme: float = UNO_ACILIS_MESGUL_SN):
        """Parametreler (hepsi isteğe bağlı; '*' işaretinden sonrakiler yalnızca ad=değer ile verilir):
            hello_bekleme: açılışta kartın hello'su için en fazla kaç sn beklenir
            komut_zaman_asimi, komut_deneme: bir komutun ack'i için bekleme (sn)
                ve toplam gönderim sayısı (0,3 sn x 3)
            yeniden_baglanma_araligi: kablo çıkınca kaç sn'de bir yeniden denenir
            uno_acilis_bekleme: UNO'nun hello'sundan sonra komut göndermeden
                önce beklenecek süre (yukarıdaki UNO_ACILIS_MESGUL_SN açıklaması)
        """
        self._zaman_asimi = komut_zaman_asimi
        self._deneme = komut_deneme
        self.simulasyon = None     # simulator_ile() doldurur

        # --- Kilitler ---
        # _kilit: istenen durum sözlükleri ve dinleyici listesi için (kısa süreli).
        # _komut_kilidi: Ev üzerinden giden komutları SIRAYA sokar. Böylece
        #   "geri yükleme" ile aynı anda gelen bir kullanıcı komutu karışmaz.
        #   Geri yükleme, "istenen durum"u bu kilidi ALDIKTAN SONRA okur
        #   (_geri_yukle'ye bak); böylece kullanıcının o sırada yoldaki komutu
        #   önce biter, geri yükleme onun yeni değerini görür ve eski bir
        #   değeri kartın üstüne yazmaz. RLock: aynı thread iç içe alabilsin diye.
        # Kilit alma SIRASI her yerde aynı: önce _komut_kilidi, sonra _kilit.
        # (İki thread iki kilidi ters sırayla alsaydı birbirini sonsuza dek
        #  bekleyebilirdi: kilitlenme / deadlock.)
        self._kilit = threading.Lock()
        self._komut_kilidi = threading.RLock()

        # --- Kart yeniden başlarsa geri yüklenecek "istenen durum" ---
        # "serit": şeride EN SON verilen komut, örn. ("light", 80) veya ("rgb", (255,0,0)).
        # İkisi de aynı şeridi sürdüğü için yalnızca sonuncusu geri yüklenir.
        self._istenen_uno = {"config": {}}  # örn. {"armed": True, "config": {"gas": 450}, "serit": ("light", 80)}
        # Kartın "son sıfır olmayan parlaklık" kuralının laptoptaki kopyası
        # (isik_ayarla(acik=True) hangi seviyeye çıkacak, bilmek için).
        self._isik_son_seviye = 100

        # --- Olay dağıtımı ---
        self._dinleyiciler = []
        self._olay_kuyrugu = queue.Queue()
        self._kapandi = False

        # --- Düğümler ---
        self.uno = None
        if uno_tasima is not None:
            self.uno = Dugum(uno_tasima, "uno", protokol.DUGUM_UNO,
                             self._dugumden_haber, yeniden_baglanma_araligi,
                             acilis_mesgul_suresi=uno_acilis_bekleme)

        # Olay dağıtıcı thread'i, düğümler başlamadan ÖNCE çalışsın ki ilk
        # olaylar kaybolmasın.
        self._dagitici = threading.Thread(target=self._dagitim_dongusu,
                                          name="akilli-ev-olay-dagitici", daemon=True)
        self._dagitici.start()

        # Kartı başlat, sonra hello'sunu bekle.
        for dugum in self._dugumler():
            dugum.baslat()
        for dugum in self._dugumler():
            if not dugum.hazir_bekle(hello_bekleme):
                log.warning("%s (%s) kendini tanitmadi (hello yok)", dugum.ad, dugum.tasima.ad)
        # İlk durum bilgisini al ki durum() hemen dolu dönsün. (UNO hello'dan
        # sonra ~1,2 sn meşgul; komut_gonder o süre bitene kadar kendisi bekler.)
        for dugum in self._dugumler():
            if dugum.bagli:
                try:
                    dugum.durum_al(zaman_asimi=self._zaman_asimi)
                except AkilliEvHatasi as hata:
                    log.warning("%s ilk durumu alinamadi: %s", dugum.ad, hata)

    # =========================================================================
    # Oluşturma kısa yolları
    # =========================================================================
    # @classmethod: nesne yerine SINIF üzerinden çağrılan fonksiyon. İlk
    # parametresi (cls) sınıfın kendisidir; cls(...) yeni bir Ev oluşturur.
    @classmethod
    def simulator_ile(cls, saat: Saat | None = None, kayip_orani: float = 0.0,
                      rastgele_tohum: int | None = None, **ayarlar) -> "Ev":
        """Donanım olmadan, sahte bir UNO ile çalışan bir Ev oluşturur.

        saat: Saat(gercek=False) verilirse zaman sadece ilerlet() ile akar (testler).
        kayip_orani: satırların yüzde kaçı "kablodan kaybolsun" (tekrar deneme testi).
        **ayarlar: Ev(...)'in diğer parametreleri (komut_zaman_asimi vb.).

        UNO'nun açılış meşguliyeti (hello'dan sonra ~1,2 sn komut işlememesi):
          * Gerçek saatte (komut satırı, ornek_kullanim.py) simüle UNO da gerçek
            kart gibi meşgul olur; köprü de UNO_ACILIS_MESGUL_SN kadar bekler.
          * Sahte saatte zaman kendiliğinden akmadığı için meşguliyet hiç
            bitmezdi; orada kapalıdır ve köprü de beklemez (testler hızlı kalır).
        """
        if saat is None:
            saat = Saat()
        if saat.gercek:
            uno_mesgul = simulator.UNO_ACILIS_MESGUL_SN
        else:
            uno_mesgul = 0.0
            # setdefault: anahtar sözlükte YOKSA ekler; çağıran kendisi bir
            # değer verdiyse ona dokunmaz.
            ayarlar.setdefault("uno_acilis_bekleme", 0.0)
        sim_uno = SimUno(saat, kayip_orani, rastgele_tohum, acilis_mesgul_sn=uno_mesgul)
        uno_tasima = SimTasima(sim_uno)
        ev = cls(uno_tasima, **ayarlar)
        ev.simulasyon = Simulasyon(sim_uno, saat, uno_tasima)
        return ev

    @classmethod
    def seri_porttan(cls, uno_port: str | None = None, **ayarlar) -> "Ev":
        """Gerçek karta bağlanır.

        Port seçme sırası:
            1) Fonksiyona verilen port (örn. uno_port="COM7")
            2) Ortam değişkeni (AKILLI_EV_UNO_PORT)
            3) Otomatik arama: bütün COM portlarını açıp hello'ya bakmak
        """
        # "a or b": a boş/None ise b'yi kullan.
        uno_port = uno_port or os.environ.get(ORTAM_UNO_PORT) or None

        if uno_port is None:
            log.info("Kart araniyor (her port ~3 sn)...")
            bulunan = kartlari_bul()
            uno_port = bulunan.get(protokol.DUGUM_UNO)

        if uno_port is None:
            raise BaglantiYok(
                "UNO bulunamadi. USB kablosunu, Aygit Yoneticisi'ndeki COM "
                "numarasini ve Serial Monitor'un kapali oldugunu kontrol et.")

        return cls(SeriTasima(uno_port), **ayarlar)

    # 'with' desteği: __enter__ bloğa girerken, __exit__ çıkarken çağrılır.
    def __enter__(self) -> "Ev":
        return self

    def __exit__(self, hata_turu, hata, iz) -> None:
        self.kapat()

    def kapat(self) -> None:
        """Bağlantıları ve thread'leri kapatır. Program biterken çağır."""
        if self._kapandi:
            return
        self._kapandi = True
        for dugum in self._dugumler():
            dugum.kapat()
        # None, dağıtıcı thread'e "dur" işaretidir (kuyruktaki işler bitince).
        self._olay_kuyrugu.put(None)
        if self._dagitici is not threading.current_thread():
            self._dagitici.join(timeout=2.0)

    # =========================================================================
    # Yardımcılar
    # =========================================================================
    def _dugumler(self) -> list:
        """Var olan (None olmayan) düğümlerin listesi."""
        liste = []
        if self.uno is not None:
            liste.append(self.uno)
        return liste

    def _gonder(self, dugum_harfi: str, cmd: str, **alanlar) -> dict:
        """İlgili karta komut gönderir (Ev'in bütün komutları buradan geçer)."""
        dugum = self.uno
        if dugum is None:
            raise BaglantiYok(f"Dugum {dugum_harfi} icin port yok (kart bulunamadi)")
        return dugum.komut_gonder(cmd, zaman_asimi=self._zaman_asimi,
                                  deneme=self._deneme, **alanlar)

    @staticmethod
    def _oda_kontrol(oda: str) -> None:
        """@staticmethod: self'e ihtiyaç duymayan, sınıfa ait düz fonksiyon."""
        if oda not in ODALAR:
            raise BilinmeyenOda(f"Bilinmeyen oda: {oda!r}. Bilinen odalar: {', '.join(ODALAR)}")

    # =========================================================================
    # Cihaz komutları — şerit LED (ışık ve ruh hâli rengi, UNO'ya bağlı)
    # =========================================================================
    # Ortak kalıp: (1) kontrol et, (2) komut kilidini al, (3) karta gönder,
    # (4) BAŞARILI olursa "istenen durum"a yaz. Gönderme hata verirse (4)'e
    # hiç gelinmez; böylece istenen durum, kartın gerçekten kabul ettiği şeydir.

    def isik_ayarla(self, seviye: int | None = None, acik: bool | None = None,
                    oda: str = "salon") -> None:
        """Şerit LED'i beyaz ışık olarak ayarlar (oda ışığı).

        seviye: 0-100 parlaklık (0 = kapalı). Verilirse 'acik'a bakılmaz.
        acik:   True -> son kullanılan parlaklık (ilk seferde 100), False -> kapalı.
        """
        self._oda_kontrol(oda)
        alanlar = {}
        if seviye is not None:
            alanlar["level"] = seviye
        if acik is not None:
            alanlar["on"] = acik
        if not alanlar:
            raise GecersizArguman("isik_ayarla: 'seviye' veya 'acik' verilmeli")

        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "light", **alanlar)
            # Kartın kuralının aynısıyla, ışığın şimdi kaç olduğunu hesapla.
            if seviye is not None:
                yeni_seviye = seviye
            elif acik:
                yeni_seviye = self._isik_son_seviye
            else:
                yeni_seviye = 0
            if yeni_seviye > 0:
                self._isik_son_seviye = yeni_seviye
            with self._kilit:
                self._istenen_uno["serit"] = ("light", yeni_seviye)

    def rgb_ayarla(self, r: int, g: int, b: int) -> None:
        """Şerit LED'in ruh hâli rengini ayarlar (her kanal 0-255)."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "rgb", r=r, g=g, b=b)
            with self._kilit:
                self._istenen_uno["serit"] = ("rgb", (r, g, b))

    def hepsini_kapat(self) -> None:
        """Şerit LED'i (ışık ve RGB) kapatır."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "all_off")
            with self._kilit:
                self._istenen_uno["serit"] = ("light", 0)

    # =========================================================================
    # Cihaz komutları — UNO: güvenlik, alarm, LCD
    # =========================================================================
    def guvenlik_modu(self, acik: bool) -> None:
        """Güvenlik modunu açar/kapatır. Açıkken hareket/kapı 'intrusion' olayı üretir."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "arm", on=acik)
            with self._kilit:
                self._istenen_uno["armed"] = acik

    def siren(self, acik: bool) -> None:
        """Sireni (sürekli öten buzzer) açar/kapatır. Örn. izinsiz girişte."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "siren", on=acik)

    def alarm_sustur(self) -> None:
        """Acil durum alarmını 5 dk susturur ve sireni kapatır.
        Tehlike sürerse süre bitince buzzer yeniden öter."""
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "silence")

    def lcd_yaz(self, satir1: str, satir2: str = "", sure: int = 10) -> None:
        """LCD'de 'sure' saniye (1-60) geçici mesaj gösterir.

        Türkçe harfler çevrilir (ş -> s) ve her satır 16 karaktere kısaltılır.
        Kısaltmayı burada yapıyoruz ki ekranda ne çıkacağı belli olsun.
        """
        if not isinstance(satir1, str) or not isinstance(satir2, str):
            raise GecersizArguman("lcd_yaz: satirlar metin olmali")
        l1 = protokol.ascii_yap(satir1)[:protokol.LCD_GENISLIK]
        l2 = protokol.ascii_yap(satir2)[:protokol.LCD_GENISLIK]
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "lcd", l1=l1, l2=l2, sec=sure)

    def esik_ayarla(self, gaz: int | None = None,
                    yangin_sicaklik: int | None = None,
                    yakin_cm: int | None = None) -> None:
        """UNO'nun alarm/olay eşiklerini çalışırken değiştirir (kalibrasyon).

        Verilmeyen (None kalan) eşikler değişmez. Kart yeniden başlarsa Ev bu
        ayarları otomatik geri gönderir.
        """
        alanlar = {}
        if gaz is not None:
            alanlar["gas"] = gaz
        if yangin_sicaklik is not None:
            alanlar["fire_temp"] = yangin_sicaklik
        if yakin_cm is not None:
            alanlar["near_cm"] = yakin_cm
        if not alanlar:
            raise GecersizArguman("esik_ayarla: en az bir esik verilmeli")
        with self._komut_kilidi:
            self._gonder(protokol.DUGUM_UNO, "config", **alanlar)
            with self._kilit:
                self._istenen_uno["config"].update(alanlar)

    # =========================================================================
    # Durum
    # =========================================================================
    def durum(self, tazele: bool = False) -> dict:
        """Kartın son durumu.

        tazele=True ise önce karta "status" sorulur (biraz yavaş);
        False ise önbellekteki son bilgi döner (anında). UNO zaten 2 sn'de
        bir kendiliğinden durum gönderir.

        Dönen sözlük örneği:
            {
              "uno": {"bagli": True, "port": "COM7", "fw": "1.0.0",
                      "son_guncelleme": 1760000000.5,
                      "durum": {"temp": 24.0, "alarms": [], "lamp": 80,
                                "rgb": [255, 255, 255], "light": 64, ...}},
            }
        "light" ortam ışığıdır (LDR sensörü); şerit LED'in beyaz seviyesi "lamp",
        rengi "rgb" alanındadır.
        """
        sonuc = {}
        for anahtar, dugum in (("uno", self.uno),):
            if dugum is None:
                sonuc[anahtar] = {"bagli": False, "port": None, "fw": None,
                                  "son_guncelleme": None, "durum": None}
                continue
            if tazele and dugum.bagli:
                try:
                    dugum.durum_al(zaman_asimi=self._zaman_asimi)
                except AkilliEvHatasi as hata:
                    log.warning("%s durumu tazelenemedi: %s", dugum.ad, hata)
            durum, zaman = dugum.son_durum_kopyasi()
            if durum is not None:
                # "type" ve "node" protokol ayrıntısı; dışarıya gerek yok.
                durum.pop("type", None)
                durum.pop("node", None)
            sonuc[anahtar] = {
                "bagli": dugum.bagli,
                "port": dugum.tasima.ad,
                "fw": dugum.fw,
                "son_guncelleme": zaman,
                "durum": durum,
            }
        return sonuc

    # =========================================================================
    # Olay dağıtımı
    # =========================================================================
    def olay_dinle(self, geri_cagirma) -> None:
        """Her olayda çağrılacak bir fonksiyon kaydeder: geri_cagirma(olay: dict).

        "Geri çağırma" (callback): Bir fonksiyonu başka bir koda verirsin; o kod
        uygun zamanda senin fonksiyonunu çağırır. Burada: "bir olay olunca beni ara".

        Gelen 'olay' sözlükleri:
          * Kart olayları: kartın gönderdiği event + "dugum" alanı, örn.
              {"type": "event", "name": "motion", "on": True, "dugum": "A"}
          * Köprü olayları ("type": "kopru"):
              {"type": "kopru", "name": "baglanti", "dugum": "A", "bagli": False}
              {"type": "kopru", "name": "yeniden_basladi", "dugum": "A"}

        Geri çağırma, OLAY DAĞITICI thread'inde çalışır. İçinden ev.isik_ayarla()
        gibi komutlar güvenle çağrılabilir. Ama uzun sürecek işler (ör. yapay
        zekâya soru sormak) yapacaksan kendi thread'ine aktar; yoksa sonraki
        olaylar o iş bitene kadar bekler.
        """
        with self._kilit:
            self._dinleyiciler.append(geri_cagirma)

    def olay_dinlemeyi_birak(self, geri_cagirma) -> None:
        with self._kilit:
            if geri_cagirma in self._dinleyiciler:
                self._dinleyiciler.remove(geri_cagirma)

    def _dugumden_haber(self, dugum: Dugum, tur: str, mesaj: dict) -> None:
        """Dugum'ün dinleyicisi. DİKKAT: Bu fonksiyon OKUMA THREAD'İNDE çalışır.

        NEDEN BURADA HİÇBİR İŞ YAPMIYOR, SADECE KUYRUĞA KOYUYORUZ?
        Her kartın tek bir okuma thread'i var ve ack'leri de O okuyor.
        Olayı burada işleseydik ve işlerken bir komut gönderseydik (örn.
        "silence butonu -> UNO'ya silence" ya da kullanıcının geri çağırması
        içinden ev.isik_ayarla()), komut ack'ini beklerdi; ama ack'i okuyacak
        thread şu an BURADA, komutun bitmesini bekliyor olurdu. İki taraf
        birbirini bekler -> kilitlenme (deadlock). Sonuç: her komut zaman
        aşımına düşer, olaylar birikir.
        Çözüm: okuma thread'i olayı sadece kuyruğa bırakıp hemen okumaya döner;
        olayı ayrı bir "dağıtıcı" thread kuyruktan alıp işler.
        """
        self._olay_kuyrugu.put((dugum, tur, mesaj))

    def _dagitim_dongusu(self) -> None:
        """Olay dağıtıcı thread'in gövdesi: kuyruktan al, işle, tekrarla."""
        while True:
            oge = self._olay_kuyrugu.get()   # boşsa bir şey gelene kadar bekler
            if oge is None:
                return                        # kapat() "dur" dedi
            # Kuyruktaki öğe 3 elemanlı bir demet (tuple); tek satırda üçe ayırıyoruz.
            dugum, tur, mesaj = oge
            try:
                self._haberi_isle(dugum, tur, mesaj)
            except Exception:
                log.exception("Olay islenirken hata (%s, %s)", tur, mesaj)

    def _haberi_isle(self, dugum: Dugum, tur: str, mesaj: dict) -> None:
        harf = protokol.DUGUM_UNO

        if tur == "olay":
            olay = dict(mesaj)
            olay["dugum"] = harf
            self._dinleyicilere_ilet(olay)
        elif tur == "yeniden_basladi":
            self._geri_yukle(dugum)
            self._dinleyicilere_ilet({"type": "kopru", "name": "yeniden_basladi", "dugum": harf})
        elif tur == "baglanti":
            self._dinleyicilere_ilet({"type": "kopru", "name": "baglanti",
                                      "dugum": harf, "bagli": mesaj["bagli"]})

    def _dinleyicilere_ilet(self, olay: dict) -> None:
        with self._kilit:
            dinleyiciler = list(self._dinleyiciler)   # kopya: gezerken liste değişmesin
        for geri_cagirma in dinleyiciler:
            try:
                geri_cagirma(olay)
            except Exception:
                # Bir dinleyicideki hata ne diğer dinleyicileri ne de dağıtıcıyı durdursun.
                log.exception("Olay dinleyicisi hata verdi")

    # =========================================================================
    # Kart yeniden başlayınca geri yükleme
    # =========================================================================
    def _geri_yukle(self, dugum: Dugum) -> None:
        """Yeniden başlayan kartın RAM'i silinmiştir; bilinen istenen durumu geri gönder.

        Dağıtıcı thread'de çalışır (okuma thread'inde DEĞİL; yukarıdaki
        deadlock açıklamasına bak).

        SIRA ÖNEMLİ:
          1) Önce kartın açılış işlerinin bitmesini bekle (UNO ~1,2 sn). Bunu
             komut kilidini almadan yapıyoruz ki bu sırada diğer
             komutlar boşuna beklemesin.
          2) Komut kilidini al.
          3) "İstenen durum"un kopyasını kilidin İÇİNDE al. Neden? Kullanıcının
             bir komutu tam o sırada yoldaysa (kilit onda), kopyayı kilitten
             önce alsaydık ESKİ değeri (örn. ışık 80) kopyalar, kilidin
             boşalmasını bekler, sonra kullanıcının yeni değerinin (30) üstüne
             80'i yazardık. Kart ile Ev'in bildiği değer de birbirini tutmazdı.
          4) Komutları gönder.
        """
        dugum.acilis_bitene_kadar_bekle()
        with self._komut_kilidi:
            with self._kilit:
                armed = self._istenen_uno.get("armed")
                config = dict(self._istenen_uno["config"])
                serit = self._istenen_uno.get("serit")
            log.info("UNO yeniden basladi; ayarlar geri yukleniyor: armed=%s config=%s serit=%s",
                     armed, config, serit)
            if serit is not None:
                tur, deger = serit
                if tur == "light":
                    self._geri_yukleme_komutu(protokol.DUGUM_UNO, "light", level=deger)
                    if deger == 0:
                        # Kart "son sıfır olmayan parlaklığı" unuttu (açılışta 100).
                        # Laptoptaki kopyayı da ona uyduruyoruz.
                        self._isik_son_seviye = 100
                else:
                    r, g, b = deger
                    self._geri_yukleme_komutu(protokol.DUGUM_UNO, "rgb", r=r, g=g, b=b)
            if armed is not None:
                self._geri_yukleme_komutu(protokol.DUGUM_UNO, "arm", on=armed)
            if config:
                self._geri_yukleme_komutu(protokol.DUGUM_UNO, "config", **config)
        # Siren ve LCD mesajı bilerek geri yüklenmez: anlık kararlardır, gerekirse
        # senaryo motoru "yeniden_basladi" olayını görüp yeniden karar verir.

    def _geri_yukleme_komutu(self, dugum_harfi: str, cmd: str, **alanlar) -> None:
        """Geri yükleme komutunu gönderir; hata olursa loglar ama durmaz
        (bir komutun başarısızlığı diğerlerini engellemesin)."""
        try:
            self._gonder(dugum_harfi, cmd, **alanlar)
        except AkilliEvHatasi as hata:
            log.error("Geri yukleme komutu basarisiz (%s %s): %s", cmd, alanlar, hata)
