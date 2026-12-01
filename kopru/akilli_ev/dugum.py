"""
dugum.py — Tek bir kartla (düğümle) konuşmanın bütün ayrıntıları.

SİSTEMDEKİ GÖREVİ
    Ev'de iki kart var; her biri için bir Dugum nesnesi oluşturulur.
    Dugum şunları yapar:
      1) Arka planda sürekli karttan satır okuyan bir İŞ PARÇACIĞI (thread) çalıştırır.
      2) Komut gönderir, her komuta bir kimlik (id) verir ve o id'li ack'i bekler.
      3) Ack gelmezse komutu tekrar gönderir; hiç gelmezse ZamanAsimi fırlatır.
         Kart "ok": false derse KomutReddedildi fırlatır (tekrar denemez).
      4) Kartın son "state" mesajını ve geliş zamanını saklar (önbellek).
      5) "hello" ile kartın kim olduğunu (A/B) öğrenir. Bağlıyken yeni bir
         hello gelirse "kart yeniden başladı" diye haber verir.
      6) Bağlantı koparsa arka planda 2 sn'de bir yeniden bağlanmayı dener.
      7) Kart hello'dan sonra bir süre meşgulse (UNO: LCD/RFID başlatma,
         ~1,2 sn) o süre bitene kadar komut göndermeyi bekletir.

    Olayları ve haberleri kendisi işlemez; kendisine verilen "dinleyici"
    fonksiyonuna iletir (ev.py'deki Ev bu dinleyiciyi verir).

KİMLER KULLANIYOR?
    ev.py -> Ev, UNO için bir Dugum oluşturur.
    Dugum de protokol.py (kodla/çöz) ve tasima.py (bayt taşıma) kullanır.

OKUMA SIRASI
    Önce Dugum.komut_gonder()'i oku (dışarıdan en çok kullanılan), sonra
    _okuma_dongusu() ve _mesaj_isle()'yi (arka planda olanlar).

KAVRAMLAR
    Thread (iş parçacığı): Programın içinde aynı anda çalışan ikinci bir akış.
        Okuma thread'i sonsuz bir döngüde karttan satır okur. Ana program ise
        bu sırada komut gönderebilir. threading.Thread(target=fonksiyon) ile
        oluşturulur, .start() ile başlatılır.
        daemon=True: "ana program bitince bu thread'i bekleme, onu da kapat".
    Lock (kilit): Birden çok thread'in aynı veriyi aynı anda değiştirmesini
        engeller (simulator.py'nin başındaki açıklamaya bak).
    Event (olay bayrağı): Thread'ler arası basit bir "haber verme" aracı.
        Bir thread .wait(sure) ile bayrağın kalkmasını bekler; başka bir
        thread .set() ile bayrağı kaldırınca bekleyen hemen uyanır.
        Burada: komut gönderen thread ack'i bekler, okuma thread'i ack gelince
        bayrağı kaldırır.
"""

import logging
import threading
import time

from . import protokol
from .hatalar import (AkilliEvHatasi, BaglantiKoptu, BaglantiYok, GecersizArguman,
                      KomutReddedildi, ZamanAsimi)

log = logging.getLogger(__name__)


class _BekleyenKomut:
    """Gönderilmiş ama ack'i henüz gelmemiş bir komutun kaydı.

    Adının başındaki alt çizgi (_) "bu sınıf sadece bu dosyanın içinde
    kullanılır" anlamına gelen bir gelenektir.
    """

    def __init__(self, komut_id: int, cmd: str):
        self.komut_id = komut_id
        self.cmd = cmd
        self.olay = threading.Event()   # ack gelince (veya bağlantı kopunca) kaldırılır
        self.ack = None                 # gelen ack sözlüğü
        self.hata = None                # bağlantı koptuysa buraya bir hata konur


class Dugum:
    """Tek bir Arduino kartıyla konuşan nesne.

    Parametreler:
        tasima: SeriTasima veya SimTasima nesnesi
        ad: loglarda görünen ad ("uno")
        beklenen_dugum: "A" veya "B". Verilirse yanlış kart takılınca uyarır ve
            o kartın tanımadığı komutları göndermeden reddeder.
        dinleyici: fonksiyon(dugum, tur, mesaj). tur şunlardan biri:
            "olay"            -> karttan event geldi (mesaj = event sözlüğü)
            "yeniden_basladi" -> bağlıyken yeni hello geldi (mesaj = hello)
            "baglanti"        -> bağlantı durumu değişti (mesaj = {"bagli": True/False})
            UYARI: dinleyici OKUMA THREAD'İNDE çağrılır. İçinden komut
            gönderilirse o komutun ack'ini okuyacak kimse kalmaz (okuma thread'i
            dinleyicinin bitmesini bekliyordur) ve komut zaman aşımına düşer.
            Bu yüzden Ev, dinleyicide sadece kuyruğa ekleme yapar (ev.py'ye bak).
        yeniden_baglanma_araligi: bağlantı koptuğunda denemeler arası süre (sn).
        acilis_mesgul_suresi: kart hello'yu gönderdikten sonra bu kadar saniye
            komut İŞLEYEMEZ. Örneğin UNO hello'dan hemen sonra LCD'yi başlatır
            (~1,1 sn) ve bu sırada loop() çalışmaz. Bu süre içinde gönderilen
            bir komut kartın tamponunda bekler; ack ancak süre bitince gelir.
            Bizim 0,3 sn x 3 deneme = 0,9 sn'lik beklememiz bundan kısa olduğu
            için komut boşuna "zaman aşımı" alırdı (üstelik kart onu sonradan
            yine de uygulardı). Bu yüzden hello'dan sonra bu süre dolana kadar
            komut göndermeyi bekletiyoruz. 0 = bekleme yok.
    """

    def __init__(self, tasima, ad: str, beklenen_dugum: str | None = None,
                 dinleyici=None, yeniden_baglanma_araligi: float = 2.0,
                 acilis_mesgul_suresi: float = 0.0):
        self.tasima = tasima
        self.ad = ad
        self.beklenen_dugum = beklenen_dugum
        self._dinleyici = dinleyici
        self._yeniden_baglanma_araligi = yeniden_baglanma_araligi
        self._acilis_mesgul_suresi = acilis_mesgul_suresi
        # Kartın açılış işlerinin biteceği an (time.monotonic() cinsinden).
        # time.monotonic(): yalnızca süre ölçmeye yarayan, geri gitmeyen saat.
        # 0.0 = "şu an meşgul değil" (monotonic() her zaman bundan büyüktür).
        self._mesgul_bitis = 0.0
        # Port en son neden açılamadı? (baslat() bunu kullanıcıya gösterir.)
        self._son_baglanti_hatasi = None

        # hello'dan öğrenilenler
        self.dugum_adi = None    # "A" veya "B"
        self.fw = None           # firmware sürümü
        self.proto = None        # protokol sürümü
        self.yeniden_baslama_sayisi = 0

        # Son state önbelleği
        self.son_durum = None          # en son gelen state sözlüğü
        self.son_durum_zamani = None   # time.time() cinsinden geliş anı

        # Kilitler: _kilit -> bekleyenler sözlüğü, id sayacı, önbellek için.
        # _tasima_kilidi -> aynı anda tek thread porta yazsın/portu açıp kapasın.
        self._kilit = threading.Lock()
        self._tasima_kilidi = threading.Lock()

        self._bekleyenler = {}   # id -> _BekleyenKomut
        self._son_id = 0         # son kullanılan id (ilk komut 1 alır)
        self._bagli = False

        self._kimlik_ogrenildi = threading.Event()  # hello/state ile A/B öğrenildi
        self._durum_geldi = threading.Event()       # yeni bir state geldi
        self._durdur = threading.Event()            # kapat() çağrıldı
        self._thread = None

    # =========================================================================
    # Başlatma / kapatma
    # =========================================================================
    @property
    def bagli(self) -> bool:
        """Şu an bağlı mı? @property sayesinde dugum.bagli diye (parantezsiz) okunur."""
        return self._bagli

    @property
    def son_baglanti_hatasi(self):
        """Port en son NEDEN açılamadı? (hata nesnesi; hiç hata olmadıysa None)

        Salt okunur. Örneğin metninde "PermissionError" geçiyorsa port başka bir
        programda açıktır. ev_arkadasi_backend.py bunu kullanıcıya anlaşılır bir
        mesajla anlatmak için okur.
        """
        return self._son_baglanti_hatasi

    def baslat(self) -> None:
        """Bağlantıyı açmayı dener ve okuma thread'ini başlatır.

        Port açılamazsa hata FIRLATMAZ; okuma thread'i arka planda
        yeniden bağlanmayı denemeye devam eder. Ama ilk açılamamanın SEBEBİNİ
        (örn. "PermissionError" = port başka programda açık, "FileNotFoundError"
        = böyle bir COM portu yok) uyarıyla birlikte ekrana yazar; yoksa
        kullanıcı ikisini ayırt edemezdi. (Arka plandaki sonraki denemelerin
        hataları ekranı doldurmasın diye yalnızca DEBUG seviyesinde yazılır.)
        """
        if not self._baglanmayi_dene():
            log.warning("%s (%s) su an acilamadi (%s); arka planda %s sn'de bir denenecek",
                        self.ad, self.tasima.ad, self._son_baglanti_hatasi,
                        self._yeniden_baglanma_araligi)
        self._thread = threading.Thread(
            target=self._okuma_dongusu,
            name=f"akilli-ev-okuyucu-{self.ad}",
            daemon=True,
        )
        self._thread.start()

    def hazir_bekle(self, sure: float = 3.0) -> bool:
        """Kartın kim olduğu öğrenilene kadar en fazla 'sure' sn bekler.

        Normalde port açılınca kart resetlenir ve ~2 sn içinde hello gelir.
        Gelmezse (bazı klon kartlar resetlenmez) "status" sorarız; gelen
        state'teki "node" alanı da kim olduğunu söyler.
        """
        if self._kimlik_ogrenildi.wait(sure):
            return True
        if not self._bagli:
            return False
        try:
            self.komut_gonder("status")
        except AkilliEvHatasi:
            return False
        return self._kimlik_ogrenildi.wait(0.5)

    def acilis_bitene_kadar_bekle(self) -> None:
        """Kart hello'dan sonraki açılış işleriyle meşgulse, bitene kadar bekler.

        Meşgul değilse hemen döner. komut_gonder() bunu her gönderimden önce
        kendisi çağırır; ev.py ise geri yüklemeye başlamadan önce çağırır.
        Beklerken kapat() çağrılırsa hemen uyanır (_durdur.wait sayesinde).
        """
        with self._kilit:
            kalan = self._mesgul_bitis - time.monotonic()
        if kalan > 0:
            log.debug("%s: kart acilis islerini bitiriyor, %.2f sn bekleniyor", self.ad, kalan)
            self._durdur.wait(kalan)

    def kapat(self) -> None:
        """Okuma thread'ini durdurur ve bağlantıyı kapatır."""
        self._durdur.set()
        with self._tasima_kilidi:
            self._bagli = False
            try:
                self.tasima.kapat()
            except Exception:
                pass
        self._bekleyenleri_iptal_et(BaglantiYok(f"{self.ad} kapatildi"))
        # join: thread'in bitmesini bekle (en fazla 2 sn).
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=2.0)

    # =========================================================================
    # Komut gönderme (dışarıdan çağrılan ana fonksiyon)
    # =========================================================================
    def komut_gonder(self, cmd: str, *, zaman_asimi: float = 0.3, deneme: int = 3,
                     **alanlar) -> dict:
        """Karta bir komut gönderir ve ack'ini bekler. Başarılıysa ack sözlüğünü döndürür.

        Örnek:  dugum.komut_gonder("light", level=80)

        Parametre sözdizimi:
            *        -> bundan sonraki parametreler yalnızca ad=değer ile verilebilir
            **alanlar -> verilen bütün diğer ad=değer çiftlerini bir sözlükte toplar
                         (yukarıdaki örnekte alanlar = {"level": 80})

        TEKRAR DENEME ve ID SEÇİMİ
            Ack 'zaman_asimi' sn içinde gelmezse komut, toplam 'deneme' kez
            gönderilir. Tekrar gönderirken AYNI id'yi kullanıyoruz. Neden?
              * İlk ack kaybolmamış da sadece GEÇ kalmış olabilir. Aynı id ile
                o geç ack da bu komuta eşleşir ve boşa beklemeyiz.
              * Kayıt tutmak basitleşir: bir komut = bir id = bir bekleme kaydı.
              * Kart komutu iki kez çalıştırsa bile sorun olmaz, çünkü
                PROTOKOL.md gereği bütün komutlar MUTLAK değer ayarlar
                ("ışık 80" iki kez çalışsa da sonuç 80'dir; "değiştir/toggle"
                komutu yoktur).
            İkinci gelen fazladan ack, kayıt silinmiş olacağı için yok sayılır.

        Hatalar:
            GecersizArguman / BilinmeyenKomut -> komut hiç gönderilmeden
            BaglantiYok      -> kart bağlı değil veya gönderirken bağlantı koptu
            ZamanAsimi       -> bütün denemelerde ack gelmedi
            KomutReddedildi  -> kart ok:false dedi (TEKRAR DENENMEZ; çünkü aynı
                                komut aynı sebeple yine reddedilir)
        """
        if deneme < 1:
            raise ValueError("deneme en az 1 olmali")

        # 1) Göndermeden önce doğrula. Hatalı komut karta hiç gitmez.
        sema = protokol.komut_dogrula(cmd, alanlar)
        if self.beklenen_dugum is not None and self.beklenen_dugum not in sema.dugumler:
            raise GecersizArguman(f"'{cmd}' komutu {self.ad} kartinda yok")

        # 2) Yeni bir id al ve "bekleyenler" listesine kaydol. Bunu göndermeden
        #    ÖNCE yapıyoruz; yoksa kart çok hızlı cevap verirse ack, kaydımız
        #    oluşmadan gelir ve kaybolurdu.
        with self._kilit:
            komut_id = self._yeni_id()
            bekleyen = _BekleyenKomut(komut_id, cmd)
            self._bekleyenler[komut_id] = bekleyen

        try:
            satir = protokol.komut_kodla(cmd, alanlar, komut_id)
            ack_geldi = False
            for deneme_no in range(1, deneme + 1):
                # Kart az önce açıldıysa (hello geldiyse) ve hâlâ açılış işleriyle
                # meşgulse önce onun bitmesini bekle; yoksa bu deneme boşa gider.
                # Her denemeden önce bakıyoruz, çünkü kart komutun ortasında da
                # yeniden başlamış olabilir.
                self.acilis_bitene_kadar_bekle()
                self._yaz(satir)
                # wait(sure): bayrak kalkarsa True, süre dolarsa False döner.
                if bekleyen.olay.wait(zaman_asimi):
                    ack_geldi = True
                    break
                if deneme_no < deneme:
                    log.warning("%s: '%s' (id=%d) icin ack gelmedi, tekrar gonderiliyor (%d/%d)",
                                self.ad, cmd, komut_id, deneme_no + 1, deneme)
            if not ack_geldi:
                raise ZamanAsimi(
                    f"{self.ad}: '{cmd}' komutuna {deneme} denemede yanit gelmedi")
        finally:
            # Ne olursa olsun kaydı sil (başarı, hata, zaman aşımı...).
            # .pop(anahtar, None): varsa sil, yoksa hata verme.
            with self._kilit:
                self._bekleyenler.pop(komut_id, None)

        # 3) Sonucu değerlendir.
        if bekleyen.hata is not None:
            raise bekleyen.hata           # beklerken bağlantı koptu
        ack = bekleyen.ack
        if ack.get("ok") is not True:
            raise KomutReddedildi(cmd, ack.get("err"))
        return ack

    def durum_al(self, zaman_asimi: float = 0.5) -> dict | None:
        """"status" gönderir ve gelen taze state'i döndürür (gelmezse son bilinen)."""
        self._durum_geldi.clear()
        self.komut_gonder("status", zaman_asimi=zaman_asimi)
        # Kart ack'ten hemen sonra state gönderir; onun da gelmesini bekle.
        self._durum_geldi.wait(zaman_asimi)
        durum, _ = self.son_durum_kopyasi()
        return durum

    def son_durum_kopyasi(self) -> tuple:
        """(son state sözlüğünün kopyası, geliş zamanı) döndürür.

        Kopya veriyoruz ki çağıran kişi sözlüğü değiştirse bile bizim
        önbelleğimiz bozulmasın.
        """
        with self._kilit:
            if self.son_durum is None:
                return None, None
            return dict(self.son_durum), self.son_durum_zamani

    def _yeni_id(self) -> int:
        """Sıradaki boş id'yi verir (1, 2, ..., 65535, sonra yine 1: "sarma").

        Bu fonksiyon self._kilit TUTULURKEN çağrılmalı (komut_gonder öyle yapar).
        0 hiç kullanılmaz, çünkü kart "id okunamadı" hatalarında 0 döndürür.
        """
        for _ in range(protokol.EN_BUYUK_ID):
            self._son_id = self._son_id + 1
            if self._son_id > protokol.EN_BUYUK_ID:
                self._son_id = protokol.EN_KUCUK_ID
            # Hâlâ cevap bekleyen eski bir komut bu id'yi kullanıyorsa atla.
            if self._son_id not in self._bekleyenler:
                return self._son_id
        raise AkilliEvHatasi("Bos komut id'si kalmadi")

    def _yaz(self, veri: bytes) -> None:
        """Baytları porta yazar. Bağlı değilse veya yazarken koparsa BaglantiYok."""
        yazma_hatasi = None
        with self._tasima_kilidi:
            if not self._bagli:
                raise BaglantiYok(f"{self.ad} bagli degil")
            try:
                self.tasima.yaz(veri)
                return
            except BaglantiKoptu as hata:
                yazma_hatasi = hata
        # Kilidi bıraktıktan sonra bağlantıyı "kopuk" işaretle
        # (_baglanti_koptu kilidi kendisi alıyor).
        self._baglanti_koptu(yazma_hatasi)
        raise BaglantiYok(f"{self.ad}: yazarken baglanti koptu ({yazma_hatasi})")

    # =========================================================================
    # Okuma thread'i
    # =========================================================================
    def _okuma_dongusu(self) -> None:
        """Arka planda sonsuza dek çalışır (kapat() çağrılana kadar)."""
        while not self._durdur.is_set():
            try:
                self._okuma_turu()
            except Exception:
                # Beklenmedik bir hata (programlama hatası) thread'i öldürmesin;
                # logla, kısa bekle, devam et. log.exception hatanın ayrıntısını da yazar.
                log.exception("%s okuma dongusunde beklenmeyen hata", self.ad)
                self._durdur.wait(0.1)

    def _okuma_turu(self) -> None:
        """Okuma döngüsünün tek bir turu."""
        if not self._bagli:
            # Bağlı değiliz: yeniden bağlanmayı dene; olmazsa biraz bekle.
            # _durdur.wait(sure) hem "bekle" hem de "kapat() gelirse hemen uyan" demektir.
            if not self._baglanmayi_dene():
                self._durdur.wait(self._yeniden_baglanma_araligi)
            return

        try:
            satir = self.tasima.satir_oku()
        except BaglantiKoptu as hata:
            if not self._durdur.is_set():
                self._baglanti_koptu(hata)
            return

        if satir is None:
            return    # bu turda bir şey gelmedi
        mesaj = protokol.satir_coz(satir)
        if mesaj is None:
            # Açılıştaki çöp baytlar, yarım satırlar... Çökmeden atlıyoruz.
            log.debug("%s: anlasilamayan satir atlandi: %r", self.ad, satir[:80])
            return
        self._mesaj_isle(mesaj)

    def _mesaj_isle(self, mesaj: dict) -> None:
        """Gelen mesajı türüne göre ilgili fonksiyona yönlendirir."""
        tur = mesaj["type"]
        if tur == "ack":
            self._ack_isle(mesaj)
        elif tur == "state":
            self._durum_isle(mesaj)
        elif tur == "event":
            self._bildir("olay", mesaj)
        elif tur == "hello":
            self._hello_isle(mesaj)
        else:
            log.debug("%s: bilinmeyen mesaj turu atlandi: %r", self.ad, tur)

    def _ack_isle(self, mesaj: dict) -> None:
        komut_id = mesaj.get("id")
        with self._kilit:
            bekleyen = self._bekleyenler.get(komut_id)
        if bekleyen is None:
            if komut_id == 0:
                # id'siz hata (parse / too_long): hangi komuta ait olduğunu
                # bilemeyiz. İlgili komut zaten zaman aşımıyla tekrar gönderilecek.
                log.warning("%s: id'siz hata yaniti geldi: %s", self.ad, mesaj.get("err"))
            else:
                # Tekrar denemeden doğan fazladan ack veya çok geç kalmış ack.
                log.debug("%s: beklenmeyen ack (id=%r) yok sayildi", self.ad, komut_id)
            return
        if not bekleyen.olay.is_set():
            bekleyen.ack = mesaj
            bekleyen.olay.set()     # komut_gonder()'de bekleyen thread'i uyandır

    def _durum_isle(self, mesaj: dict) -> None:
        with self._kilit:
            self.son_durum = mesaj
            # time.time(): 1 Ocak 1970'ten beri geçen saniye ("epoch").
            # Diğer modüller (örn. mobil uygulama) bunu tarih/saate çevirebilir.
            self.son_durum_zamani = time.time()
        # hello'yu kaçırdıysak kim olduğumuzu state'ten de öğrenebiliriz.
        if self.dugum_adi is None and mesaj.get("node") == protokol.DUGUM_UNO:
            self.dugum_adi = mesaj["node"]
            self._kimlik_ogrenildi.set()
        self._durum_geldi.set()

    def _hello_isle(self, mesaj: dict) -> None:
        dugum = mesaj.get("node")
        proto = mesaj.get("proto")
        if proto != protokol.PROTOKOL_SURUMU:
            log.warning("%s: kart protokol surumu %r, kopru %d bekliyor",
                        self.ad, proto, protokol.PROTOKOL_SURUMU)
        if self.beklenen_dugum is not None and dugum != self.beklenen_dugum:
            log.error("%s: YANLIS KART! %s portunda dugum %r var, %r bekleniyordu",
                      self.ad, self.tasima.ad, dugum, self.beklenen_dugum)

        # Daha önce bu kartı tanıyor muyduk? Tanıyorsak bu hello, kartın
        # YENİDEN BAŞLADIĞI anlamına gelir (elektrik kesintisi, reset butonu,
        # kablo çıkıp takılınca port yeniden açılması...).
        onceden_taniniyordu = self.dugum_adi is not None

        # Kart hello'yu setup()'ın başında gönderir; ardından bir süre (UNO'da
        # LCD/RFID başlatma) komut işleyemez. O sürenin ne zaman biteceğini not
        # al. Bunu aşağıdaki haberlerden ÖNCE yapıyoruz ki hello'yu bekleyenler
        # uyandığında bekleme süresi zaten belli olsun.
        with self._kilit:
            self._mesgul_bitis = time.monotonic() + self._acilis_mesgul_suresi

        self.dugum_adi = dugum
        self.fw = mesaj.get("fw")
        self.proto = proto
        self._kimlik_ogrenildi.set()

        if onceden_taniniyordu:
            self.yeniden_baslama_sayisi += 1
            # Kartın RAM'i silindi; eski state artık geçerli değil.
            with self._kilit:
                self.son_durum = None
                self.son_durum_zamani = None
            log.warning("%s: kart yeniden basladi (hello alindi)", self.ad)
            self._bildir("yeniden_basladi", mesaj)
        else:
            log.info("%s: hello alindi (dugum %s, fw %s)", self.ad, dugum, self.fw)

    def _bildir(self, tur: str, mesaj: dict) -> None:
        """Dinleyiciye haber verir. Dinleyicideki hata okuma thread'ini öldürmesin."""
        if self._dinleyici is None:
            return
        try:
            self._dinleyici(self, tur, mesaj)
        except Exception:
            log.exception("%s: dinleyici hata verdi", self.ad)

    # =========================================================================
    # Bağlantı yönetimi
    # =========================================================================
    def _baglanmayi_dene(self) -> bool:
        """Portu açmayı bir kez dener. Açıldıysa True döndürür."""
        if self._durdur.is_set():
            return False
        with self._tasima_kilidi:
            # _durdur'a kilidin İÇİNDE bir kez daha bakıyoruz. Neden? Okuma
            # thread'i yukarıdaki kontrolü geçtikten hemen sonra başka bir
            # thread kapat() çağırmış olabilir: kapat() bayrağı kaldırır, portu
            # kapatır, kilidi bırakır. Burada tekrar bakmasaydık kilidi alır
            # almaz portu YENİDEN açardık ve kapat()'tan sonra port açık kalırdı.
            # (kapat() bayrağı kilidi almadan ÖNCE kaldırdığı için bu kontrol
            # yarışı tamamen kapatır. Bu tür hatalara "yarış durumu" denir:
            # sonuç, iki thread'in hangisinin önce davrandığına bağlıdır.)
            if self._durdur.is_set():
                return False
            try:
                self.tasima.ac()
            except BaglantiKoptu as hata:
                self._son_baglanti_hatasi = hata
                log.debug("%s: baglanilamadi: %s", self.ad, hata)
                return False
            self._bagli = True
        log.info("%s: %s baglandi", self.ad, self.tasima.ad)
        self._bildir("baglanti", {"bagli": True})
        return True

    def _baglanti_koptu(self, hata) -> None:
        with self._tasima_kilidi:
            if not self._bagli:
                return            # zaten kopuk olarak işaretlenmiş
            self._bagli = False
            try:
                self.tasima.kapat()
            except Exception:
                pass
        log.warning("%s: baglanti koptu (%s); %s sn'de bir yeniden denenecek",
                    self.ad, hata, self._yeniden_baglanma_araligi)
        # Ack bekleyen komutlar boşuna zaman aşımını beklemesin, hemen hata alsın.
        self._bekleyenleri_iptal_et(BaglantiYok(f"{self.ad}: baglanti koptu"))
        self._bildir("baglanti", {"bagli": False})

    def _bekleyenleri_iptal_et(self, hata: AkilliEvHatasi) -> None:
        with self._kilit:
            # list(...) ile kopya alıyoruz; sözlüğü gezerken değişmesin.
            bekleyenler = list(self._bekleyenler.values())
        for bekleyen in bekleyenler:
            if not bekleyen.olay.is_set():
                bekleyen.hata = hata
                bekleyen.olay.set()
