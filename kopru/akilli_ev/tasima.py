"""
tasima.py — Baytları karta götüren ve karttan getiren "taşıma" katmanı.

SİSTEMDEKİ GÖREVİ
    dugum.py'nin tek bilmek istediği şey şu: "Bir satır gönder" ve "bir satır
    oku". O satırın USB kablosundan mı gittiği yoksa bellekteki bir
    simülatöre mi gittiği onu ilgilendirmez. Bu dosya o farkı gizler:

        Tasima       (ortak arayüz: ac / kapat / yaz / satir_oku)
        ├── SeriTasima  -> gerçek Arduino; pyserial ile COM portu üzerinden
        └── SimTasima   -> simulator.py'deki sahte kart; her şey bellekte

    Bu tasarıma "soyutlama" (abstraction) denir: üst katman (dugum.py) bir
    arayüze göre yazılır, alttaki gerçek uygulama değiştirilebilir. Donanım
    gelince tek değişen şey SimTasima yerine SeriTasima kullanmak olacak.

    Ayrıca kartlari_bul(): bilgisayardaki COM portlarını tek tek açıp
    "hello" mesajına bakarak hangi portta UNO, hangisinde NANO olduğunu bulur.

KİMLER KULLANIYOR?
    dugum.py -> her Dugum bir Tasima nesnesi kullanır
    ev.py    -> Ev.seri_porttan() SeriTasima ve kartlari_bul(),
                Ev.simulator_ile() SimTasima oluşturur

KAVRAM: SERİ PORT
    Arduino'yu USB ile bağlayınca Windows ona "COM5" gibi bir ad verir
    (Aygıt Yöneticisi > Bağlantı noktaları). Bu, baytların tek tek, sırayla
    aktığı bir "seri" hattır. İki tarafın aynı hızda (baud) konuşması gerekir;
    bizde 115200. Önemli bir Arduino davranışı: Port AÇILDIĞI anda kart
    kendini yeniden başlatır (DTR sinyali yüzünden). Bu yüzden portu açtıktan
    sonra kartın "hello" demesini (~2 sn) bekleriz.
"""

import logging
import time

from . import protokol
from .hatalar import BaglantiKoptu

# pyserial kütüphanesini yüklemeyi dene. Yüklü değilse program yine de
# çalışsın (simülatör için pyserial gerekmez); sadece SeriTasima hata versin.
try:
    import serial
    from serial.tools import list_ports
except ImportError:          # pyserial kurulmamış
    serial = None
    list_ports = None

# logging: print()'in gelişmiş hâli. Mesajlara önem derecesi verilir
# (debug < info < warning < error) ve programın başında hangilerinin
# ekrana yazılacağı seçilir. __name__ bu modülün adıdır: "akilli_ev.tasima".
log = logging.getLogger(__name__)


# =============================================================================
# ORTAK ARAYÜZ
# =============================================================================
class Tasima:
    """Bütün taşıma türlerinin uyması gereken arayüz.

    Bu sınıf tek başına kullanılmaz; sadece "bir taşıma şu 4 fonksiyona sahip
    olmalı" diye bir sözleşme koyar. Alt sınıflar bunları gerçekten yazar.
    NotImplementedError: "bunu alt sınıf yazmalıydı ama yazmamış" hatası.
    """

    ad = "?"   # loglarda görünen ad, örn. "COM5" veya "SIM-B"

    def ac(self) -> None:
        """Bağlantıyı açar. Açılamazsa BaglantiKoptu fırlatır."""
        raise NotImplementedError

    def kapat(self) -> None:
        """Bağlantıyı kapatır. Zaten kapalıysa sessizce geçer."""
        raise NotImplementedError

    def yaz(self, veri: bytes) -> None:
        """Baytları karta gönderir. Bağlantı yoksa BaglantiKoptu fırlatır."""
        raise NotImplementedError

    def satir_oku(self) -> bytes | None:
        """Kısa bir süre (~50 ms) bekler. Tam bir satır geldiyse onu döndürür
        (sonundaki \\n dahil), gelmediyse None. Bağlantı koptuysa BaglantiKoptu."""
        raise NotImplementedError


# =============================================================================
# GERÇEK DONANIM: SERİ PORT
# =============================================================================
class SeriTasima(Tasima):
    """pyserial ile gerçek bir COM portu üzerinden konuşur."""

    # Bir satır okurken en fazla bu kadar beklenir (saniye). Kısa tutuyoruz ki
    # okuma thread'i sık sık "durmam gerekiyor mu?" diye kontrol edebilsin.
    OKUMA_BEKLEMESI = 0.05

    def __init__(self, port: str, baud: int = protokol.BAUD):
        self.port = port
        self.ad = port
        self.baud = baud
        self._seri = None          # açılınca serial.Serial nesnesi olacak
        self._tampon = b""         # henüz \n'si gelmemiş yarım satır

    def ac(self) -> None:
        if serial is None:
            raise BaglantiKoptu("pyserial kurulu degil: pip install -r requirements.txt")
        try:
            # timeout: okuma en fazla bu kadar bekler. write_timeout: yazma
            # 1 sn'de bitmezse hata (kart takılı ama cevap vermiyorsa sonsuza
            # dek beklememek için).
            self._seri = serial.Serial(
                port=self.port,
                baudrate=self.baud,
                timeout=self.OKUMA_BEKLEMESI,
                write_timeout=1.0,
            )
        except (serial.SerialException, OSError, ValueError) as hata:
            # "raise ... from hata": yeni hatayı fırlat ama asıl sebebi de sakla.
            raise BaglantiKoptu(f"{self.port} acilamadi: {hata}") from hata
        self._tampon = b""

    def kapat(self) -> None:
        if self._seri is not None:
            try:
                self._seri.close()
            except Exception:      # kapanırken olan hatanın önemi yok
                pass
        self._seri = None

    def yaz(self, veri: bytes) -> None:
        if self._seri is None:
            raise BaglantiKoptu(f"{self.port} acik degil")
        try:
            self._seri.write(veri)
        except Exception as hata:
            # USB çekilince Windows'ta SerialException veya OSError gelir.
            # Hangisi gelirse gelsin "bağlantı koptu" diye tek türe çeviriyoruz.
            raise BaglantiKoptu(f"{self.port} yazilamadi: {hata}") from hata

    def satir_oku(self) -> bytes | None:
        seri = self._seri
        if seri is None:
            raise BaglantiKoptu(f"{self.port} acik degil")
        try:
            # readline(): \n gelene kadar ya da timeout dolana kadar okur.
            # Timeout dolarsa YARIM satır dönebilir; onu tamponda biriktiririz.
            parca = seri.readline()
        except Exception as hata:
            raise BaglantiKoptu(f"{self.port} okunamadi: {hata}") from hata
        if not parca:
            return None
        self._tampon += parca
        if not self._tampon.endswith(b"\n"):
            # Henüz satır bitmedi. Çok uzadıysa çöp veridir; at.
            if len(self._tampon) > 4096:
                self._tampon = b""
            return None
        satir = self._tampon
        self._tampon = b""
        return satir


# =============================================================================
# SİMÜLATÖR
# =============================================================================
class SimTasima(Tasima):
    """Bellekteki bir SimNano/SimUno'ya bağlanır. USB kablosunun taklidi.

    Testler için "kabloyu çek / tak" fonksiyonları da vardır; böylece
    bağlantı kopması ve yeniden bağlanma da donanımsız denenebilir.
    """

    OKUMA_BEKLEMESI = 0.05

    def __init__(self, simulator):
        self.simulator = simulator
        self.ad = f"SIM-{simulator.DUGUM}"
        self.takili = True      # USB kablosu takılı mı?
        self._acik = False      # port açık mı?

    def ac(self) -> None:
        if not self.takili:
            raise BaglantiKoptu(f"{self.ad}: kablo takili degil")
        # Gerçek Arduino gibi: port açılınca kart yeniden başlar ve hello der.
        # Eski, okunmamış çıktıyı atıyoruz (yeni açılan port boş başlar).
        self.simulator.cikisi_temizle()
        self.simulator.yeniden_baslat()
        self._acik = True

    def kapat(self) -> None:
        self._acik = False

    def _kontrol(self) -> None:
        if not self._acik:
            raise BaglantiKoptu(f"{self.ad} acik degil")
        if not self.takili:
            raise BaglantiKoptu(f"{self.ad}: kablo cekildi")

    def yaz(self, veri: bytes) -> None:
        self._kontrol()
        self.simulator.satir_al(veri)

    def satir_oku(self) -> bytes | None:
        self._kontrol()
        # Gerçek kartın loop()'u kendi kendine döner; simülatör ise ancak biz
        # sorunca zamanı işler. Okuma thread'i bunu ~50 ms'de bir çağırdığı
        # için simülatör de ~50 ms'de bir "uyanmış" olur.
        self.simulator.guncelle()
        return self.simulator.cikis_satiri_al(self.OKUMA_BEKLEMESI)

    # --- test yardımcıları ---
    def kabloyu_cek(self) -> None:
        """USB kablosu çekilmiş gibi: okuma/yazma BaglantiKoptu fırlatır."""
        self.takili = False

    def kabloyu_tak(self) -> None:
        """Kablo geri takıldı; bir sonraki ac() başarılı olur."""
        self.takili = True


# =============================================================================
# PORT BULMA
# =============================================================================
def seri_portlari_listele() -> list:
    """Bilgisayardaki COM portlarını (port adı, açıklama) listesi olarak verir.

    Açıklamasında "Bluetooth" geçen portları atlar: Windows'ta eşleşmiş her
    Bluetooth cihazı sanal bir COM portu oluşturur ve bunları açmaya çalışmak
    uzun süre takılabilir. Arduino'larımız zaten USB ile bağlı.
    """
    if list_ports is None:
        log.error("pyserial kurulu degil; portlar listelenemiyor")
        return []
    sonuc = []
    for port in list_ports.comports():
        aciklama = port.description or ""
        if "bluetooth" in aciklama.lower():
            log.debug("Bluetooth portu atlandi: %s (%s)", port.device, aciklama)
            continue
        sonuc.append((port.device, aciklama))
    return sonuc


def _dugum_adi_bekle(tasima: Tasima, sure: float) -> str | None:
    """'sure' saniye boyunca gelen satırlara bakar; hello veya state içindeki
    "node" alanını bulursa "A"/"B" döndürür."""
    bitis = time.monotonic() + sure
    while time.monotonic() < bitis:
        satir = tasima.satir_oku()
        if satir is None:
            continue
        mesaj = protokol.satir_coz(satir)
        if mesaj is None:
            continue           # açılıştaki çöp baytlar vs.
        if mesaj["type"] in ("hello", "state"):
            dugum = mesaj.get("node")
            if dugum in (protokol.DUGUM_UNO, protokol.DUGUM_NANO):
                return dugum
    return None


def portu_yokla(port: str, bekleme: float = 3.0) -> str | None:
    """Bir portu açar, kim olduğunu öğrenir ("A", "B" veya None), kapatır."""
    tasima = SeriTasima(port)
    try:
        tasima.ac()
    except BaglantiKoptu as hata:
        log.info("%s acilamadi (baska program kullaniyor olabilir): %s", port, hata)
        return None
    try:
        dugum = _dugum_adi_bekle(tasima, bekleme)
        if dugum is None:
            # hello gelmedi. Bazı kartlar port açılınca resetlenmez; o yüzden
            # "status" sorup state'teki node alanına bakalım.
            tasima.yaz(protokol.komut_kodla("status", {}))
            dugum = _dugum_adi_bekle(tasima, 1.0)
        return dugum
    except BaglantiKoptu:
        return None
    finally:
        # finally bloğu, try içinde ne olursa olsun (return dahil) EN SONDA çalışır.
        tasima.kapat()


def kartlari_bul(bekleme: float = 3.0, atla=()) -> dict:
    """Bütün COM portlarını tarar. Sonuç örneği: {"A": "COM7", "B": "COM5"}.

    atla: zaten bilinen (elle verilmiş) portlar; bunlar açılmaz.
    Portlar SIRAYLA yoklanır (her biri en fazla ~4 sn). Paralel yapmak daha
    hızlı olurdu ama kodu karmaşıklaştırırdı; 2-3 port için bu yeterli.
    """
    bulunan = {}
    for port, aciklama in seri_portlari_listele():
        if port in atla:
            continue
        log.info("Port yoklaniyor: %s (%s)", port, aciklama)
        dugum = portu_yokla(port, bekleme)
        if dugum is not None and dugum not in bulunan:
            log.info("%s portunda dugum %s bulundu", port, dugum)
            bulunan[dugum] = port
        if protokol.DUGUM_UNO in bulunan and protokol.DUGUM_NANO in bulunan:
            break   # ikisi de bulundu; kalan portlara bakmaya gerek yok
    return bulunan
