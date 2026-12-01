"""
ev_arkadasi_backend.py — Modül 1'in (sesli asistan) cihazlarını Arduino UNO'muza
bağlayan ADAPTÖR.

SİSTEMDEKİ GÖREVİ
    Modül 1'de (depo kökündeki ev_arkadasi/devices.py) DeviceController adında bir
    sınıf var. Yapay zekâ "salon ışığını aç" deyince DeviceController isteği doğrular
    (cihaz var mı, değer aralıkta mı) ve bir "backend"e iletir. Backend'in yalnızca
    İKİ metodu olması yeterlidir (buna "arayüz" ya da "sözleşme" denir):

        send(device_id, changes)   -> değişikliği cihaza uygula, ör. {"on": True, "brightness": 30}
        read_state(device_id)      -> cihazın şu anki durumunu sözlük olarak ver

    DeviceController değişikliği gönderdikten sonra read_state ile durumu GERİ OKUR
    ve gönderdiği değerlerle karşılaştırır ("verified"). Böylece yapay zekâ, işlem
    gerçekten olmadan "açtım" diyemez.

    Modül 1 bugün SimulatedBackend kullanıyor (cihazlar bellekte taklit ediliyor).
    Buradaki ArduinoBackend AYNI iki metodu, Modül 2'nin Ev sınıfı üzerinden GERÇEK
    UNO ile (ya da donanımsız denemede bizim protokol simülatörümüzle) yapar.

KAVRAM: ADAPTÖR (adapter)
    İki parçanın "fişi" birbirine uymuyorsa araya bir dönüştürücü koyarsın. Modül 1
    İngilizce adlarla ve {"on", "brightness"} sözlükleriyle konuşur; Modül 2 Türkçe
    adlarla ve ev.isik_ayarla(seviye=30) gibi metotlarla. ArduinoBackend aradaki
    çevirmendir. İki modülün kodu birbirini değiştirmek zorunda kalmaz.

HANGİ CİHAZ NEREYE GİDER? (iot/donanim.json içindeki "eslemeler")
    Modül 1 türü   donanim.json "tur"   Modül 2 karşılığı
    light          isik                 UNO şerit LED (beyaz) -> ev.isik_ayarla(seviye=...)
    temp_sensor    sicaklik             UNO DHT11             -> ev.durum()["uno"]["durum"]["temp"]
    thermostat     termostat            termostat.py          -> sıcaklık takibi + şerit uyarısı

    Elimizde fan, röle ve perde donanımı YOK. Modül 1'deki fan ve benzeri cihazlar
    ile eşlenmeyen ışıklar (ör. yatak odası ve mutfak ışığı) Modül 1'in kendi
    SimulatedBackend'ine gider. Buna "hibrit" çalışma diyoruz: devices.json'daki
    her cihaz ve her senaryo yine çalışır.

HATA KURALI (çok önemli)
    Modül 1'in tools.py dosyası yalnızca DeviceError, TypeError, ValueError ve
    KeyError hatalarını yakalar. Başka bir hata (örneğin bizim ZamanAsimi'miz ya da
    seri port hatası) dışarı sızarsa SESLİ ASİSTAN ÇÖKER. Bu yüzden buradaki her
    kart işlemi _hatalari_cevir() içinde yapılır ve her hata Türkçe mesajlı bir
    DeviceError'a çevrilir. read_state ise bağlantı sorunlarında hata FIRLATMAZ;
    bilinmeyen değerleri None yapar ve "hata" alanına açıklama yazar.

KİMLER KULLANIYOR?
    iot/kopru/arduino_ile_baslat.py -> Modül 1'i bu backend'le başlatır (backend_olustur)
    tests/test_ev_arkadasi_backend.py

OKUMA SIRASI
    1) Ayar dosyası: donanim_ayarlarini_yukle(), eslemeleri_dogrula()
    2) ArduinoBackend: send() / read_state() ve tür başına _isik_*, _termostat_*, ...
    3) ArduinoBaglantisi ve ortak_baglanti(): süreç başına TEK bağlantı
    4) backend_olustur(): hepsini birleştiren kısa yol
"""

import atexit
import contextlib
import copy
import json
import logging
import os
import threading
import time
from pathlib import Path

from . import protokol
from .ev import Ev
from .hatalar import (AkilliEvHatasi, BaglantiYok, GecersizArguman, KomutReddedildi,
                      ZamanAsimi)
from .termostat import Termostat, sicaklik_oku

log = logging.getLogger(__name__)

# iot/kopru/akilli_ev/bu_dosya.py -> parent: akilli_ev, parent.parent: kopru, bir üstü: iot
IOT_KLASORU = Path(__file__).resolve().parent.parent.parent
VARSAYILAN_DONANIM_DOSYASI = IOT_KLASORU / "donanim.json"

# Ortam değişkeni, dosyadaki "backend" seçimini ezer (PowerShell'de:
#   $env:EV_ARKADASI_BACKEND = "arduino"  ). Dosyayı değiştirmeden denemek için.
ORTAM_BACKEND = "EV_ARKADASI_BACKEND"

# "arduino_sim": bizim protokol simülatörümüz (donanımsız; sahte UNO)
# "arduino":     gerçek kart (USB seri port)
GECERLI_BACKENDLER = ("arduino_sim", "arduino")

VARSAYILAN_BAGLANTI_BEKLEME_SN = 20.0

# donanim.json "tur" -> devices.json "type" (hangi tür hangisiyle eşlenebilir)
TUR_UYUMU = {"isik": "light", "sicaklik": "temp_sensor", "termostat": "thermostat"}
TUR_ACIKLAMALARI = {"isik": "ışık (UNO şerit LED)",
                    "sicaklik": "sıcaklık sensörü (UNO DHT11)", "termostat": "termostat"}
IZINLI_ALANLAR = {
    "isik": {"tur"},
    "sicaklik": {"tur"},
    "termostat": {"tur", "sensor", "histerezis_c", "sogutma_payi_c", "serit_uyarisi"},
}
# Eski (NANO'lu) donanim.json dosyalarında bulunan, artık olmayan alanlar için ipucu.
ESKI_ALAN_IPUCU = ("Isıtıcı (röle), soğutucu (fan) ve perde donanımımız yok; termostat artık "
                   "yalnızca sıcaklığı takip eder ve şerit LED ile uyarır. Bu alanı sil.")

# read_state, ışık durumunu UNO'ya sorarak öğrenir (status komutu); bu kadar bekler.
DURUM_ZAMAN_ASIMI_SN = 0.3

# Modül 1'deki SimulatedBackend'in başlangıç termostat hedefi (aynısını kullanıyoruz).
BASLANGIC_HEDEF_C = 21.0


# =============================================================================
# DeviceError: Modül 1'in hata sınıfı (TEMBEL içe aktarma)
# =============================================================================
class CihazHatasi(Exception):
    """ev_arkadasi bulunamazsa (örn. iot klasörü depodan ayrı, tek başına kopyalandıysa) kullanılan yedek hata."""


def device_error_sinifi() -> type:
    """Modül 1'in DeviceError sınıfını döndürür.

    NEDEN "TEMBEL" (lazy) İÇE AKTARMA?
        Bu dosyanın en üstünde "from ev_arkadasi.devices import DeviceError"
        yazsaydık, ev_arkadasi'nin olmadığı yerde (iot'un tek başına bir kopyası, testler)
        bu dosya hiç import edilemezdi. İçe aktarmayı fonksiyonun içine, ihtiyaç
        anına bırakıyoruz. ev_arkadasi yoksa yedek CihazHatasi kullanılır.
    """
    try:
        from ev_arkadasi.devices import DeviceError
    except ImportError:
        return CihazHatasi
    return DeviceError


def _cihaz_hatasi(mesaj: str) -> Exception:
    return device_error_sinifi()(mesaj)


class DonanimAyarHatasi(ValueError):
    """iot/donanim.json yanlış yazılmış (geçersiz JSON, olmayan cihaz, tür uyuşmazlığı...)."""


# =============================================================================
# 1) AYAR DOSYASI: iot/donanim.json
# =============================================================================
def _yorum_mu(anahtar) -> bool:
    """'_' ile başlayan anahtarlar açıklama/yorumdur (JSON'da yorum satırı yok)."""
    return isinstance(anahtar, str) and anahtar.startswith("_")


def _backend_dogrula(deger, kaynak: str) -> str:
    if deger not in GECERLI_BACKENDLER:
        raise DonanimAyarHatasi(
            f"{kaynak}: backend {deger!r} olamaz. Seçenekler: 'arduino_sim' (donanımsız "
            f"simülatör) veya 'arduino' (gerçek kart).")
    return deger


def _ayar_yapisini_dogrula(ham, yol) -> dict:
    """donanim.json'un genel yapısını kontrol eder (devices.json'a bakmadan)."""
    if not isinstance(ham, dict):
        raise DonanimAyarHatasi(f"{yol}: dosyanın en dışı bir JSON nesnesi {{...}} olmalı.")
    bilinen = {"backend", "portlar", "baglanti_bekleme_sn", "eslemeler"}
    for anahtar in ham:
        if not _yorum_mu(anahtar) and anahtar not in bilinen:
            raise DonanimAyarHatasi(
                f"{yol}: tanınmayan alan {anahtar!r}. Geçerli alanlar: {', '.join(sorted(bilinen))} "
                f"(açıklama için '_' ile başlayan bir ad kullan).")

    ayarlar = {"backend": _backend_dogrula(ham.get("backend", "arduino_sim"), f"{yol} > backend")}

    portlar = ham.get("portlar", {})
    if portlar is None:
        portlar = {}
    if not isinstance(portlar, dict):
        raise DonanimAyarHatasi(f'{yol} > portlar: {{"uno": null}} biçiminde olmalı.')
    temiz_portlar = {"uno": None}
    for kart, port in portlar.items():
        if _yorum_mu(kart):
            continue
        if kart not in temiz_portlar:
            hint = " (NANO kartımız yok; satırı sil)" if kart == "nano" else ""
            raise DonanimAyarHatasi(f"{yol} > portlar: {kart!r} tanınmıyor; yalnızca 'uno'{hint}.")
        if port is not None and (not isinstance(port, str) or not port.strip()):
            raise DonanimAyarHatasi(
                f'{yol} > portlar > {kart}: "COM7" gibi bir metin ya da null (otomatik bul) olmalı.')
        temiz_portlar[kart] = port.strip() if port else None
    ayarlar["portlar"] = temiz_portlar

    bekleme = ham.get("baglanti_bekleme_sn", VARSAYILAN_BAGLANTI_BEKLEME_SN)
    if isinstance(bekleme, bool) or not isinstance(bekleme, (int, float)) or not 0 <= bekleme <= 600:
        raise DonanimAyarHatasi(f"{yol} > baglanti_bekleme_sn: 0-600 arası bir sayı (saniye) olmalı.")
    ayarlar["baglanti_bekleme_sn"] = float(bekleme)

    eslemeler = ham.get("eslemeler", {})
    if not isinstance(eslemeler, dict):
        raise DonanimAyarHatasi(f"{yol} > eslemeler: {{\"cihaz_id\": {{\"tur\": ...}}}} biçiminde olmalı.")
    ayarlar["eslemeler"] = copy.deepcopy(eslemeler)
    return ayarlar


def donanim_ayarlarini_yukle(yol=None, *, backend: str | None = None,
                             uno_port: str | None = None) -> dict:
    """iot/donanim.json'u okur, yapısını doğrular ve ezmeleri (override) uygular.

    Öncelik sırası (sonraki öncekini ezer):
        dosyadaki "backend"  <  EV_ARKADASI_BACKEND ortam değişkeni  <  backend parametresi
    uno_port verilirse dosyadaki "portlar"ı ezer.

    Döndürdüğü sözlük: {"backend", "portlar", "baglanti_bekleme_sn", "eslemeler", "dosya"}.
    Cihazların devices.json ile uyumu ayrıca eslemeleri_dogrula() ile kontrol edilir.
    Her hatada açık Türkçe mesajlı DonanimAyarHatasi fırlatır.
    """
    yol = Path(yol) if yol else VARSAYILAN_DONANIM_DOSYASI
    try:
        # "utf-8-sig": Windows Not Defteri dosyanın başına görünmez bir BOM işareti
        # koyabilir; düz "utf-8" ile json.loads o zaman hata verirdi.
        metin = yol.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise DonanimAyarHatasi(f"Donanım ayar dosyası bulunamadı: {yol}") from None
    except (OSError, UnicodeDecodeError) as hata:
        raise DonanimAyarHatasi(f"Donanım ayar dosyası okunamadı ({yol}): {hata}") from None
    try:
        ham = json.loads(metin)
    except json.JSONDecodeError as hata:
        raise DonanimAyarHatasi(
            f"{yol} geçerli bir JSON değil (satır {hata.lineno}, sütun {hata.colno}: {hata.msg}). "
            f"Eksik/fazla virgül ya da tırnak olabilir.") from None

    ayarlar = _ayar_yapisini_dogrula(ham, yol)

    ortam = os.environ.get(ORTAM_BACKEND, "").strip()
    if ortam:
        ayarlar["backend"] = _backend_dogrula(ortam, f"{ORTAM_BACKEND} ortam değişkeni")
    if backend:
        ayarlar["backend"] = _backend_dogrula(backend, "--backend")
    if uno_port:
        ayarlar["portlar"]["uno"] = uno_port
    ayarlar["dosya"] = str(yol)
    return ayarlar


def eslemeleri_dogrula(eslemeler: dict, devices: dict) -> dict:
    """Eşlemeleri Modül 1'in cihaz listesine (devices.json) göre kontrol eder.

    devices: DeviceController.devices sözlüğü ({"salon_isik": {"id", "type", ...}, ...})
    Döndürdüğü: temizlenmiş eşlemeler (yorum alanları atılmış, varsayılanlar doldurulmuş).

    Kontroller: cihaz devices.json'da var mı; tür uyumlu mu (light <-> isik ...);
    her türden en fazla bir cihaz (kartta her birinden bir tane var); termostatın
    sensörü de eşlenmiş mi.
    """
    if not isinstance(eslemeler, dict):
        raise DonanimAyarHatasi("donanim.json > eslemeler bir JSON nesnesi {...} olmalı.")
    temiz = {}
    turdeki_cihaz = {}       # "isik" -> "salon_isik"
    for cihaz_id, esleme in eslemeler.items():
        if _yorum_mu(cihaz_id):
            continue
        konum = f"donanim.json > eslemeler > {cihaz_id}"
        if cihaz_id not in devices:
            raise DonanimAyarHatasi(
                f"{konum}: '{cihaz_id}' adında bir cihaz config/devices.json içinde yok. "
                f"Var olanlar: {', '.join(devices)}")
        if not isinstance(esleme, dict):
            raise DonanimAyarHatasi(f'{konum}: {{"tur": "..."}} biçiminde olmalı.')
        tur = esleme.get("tur")
        if tur not in TUR_UYUMU:
            ipucu = " Fan, röle ve perde donanımımız yok; o cihazları eşlemeden çıkar." \
                if tur in ("fan", "role", "perde") else ""
            raise DonanimAyarHatasi(
                f"{konum}: 'tur' şunlardan biri olmalı: {', '.join(TUR_UYUMU)} (yazılan: {tur!r}).{ipucu}")
        cihaz_turu = devices[cihaz_id].get("type")
        if TUR_UYUMU[tur] != cihaz_turu:
            dogrusu = [t for t, k in TUR_UYUMU.items() if k == cihaz_turu]
            ipucu = f" '{cihaz_turu}' türü için 'tur' = '{dogrusu[0]}' olmalı." if dogrusu else \
                f" '{cihaz_turu}' türündeki cihazlar karta eşlenemez; eşlemeyi sil."
            raise DonanimAyarHatasi(
                f"{konum}: tür uyuşmuyor. '{cihaz_id}' devices.json'da '{cihaz_turu}' türünde, "
                f"ama '{tur}' olarak eşlenmiş.{ipucu}")
        if tur in turdeki_cihaz:
            raise DonanimAyarHatasi(
                f"{konum}: kartta tek bir {TUR_ACIKLAMALARI[tur]} var; '{turdeki_cihaz[tur]}' "
                f"ve '{cihaz_id}' ikisi birden '{tur}' olarak eşlenemez.")
        for alan in esleme:
            if not _yorum_mu(alan) and alan not in IZINLI_ALANLAR[tur]:
                ek = f" {ESKI_ALAN_IPUCU}" if alan in ("isitici", "sogutucu", "hiz_yuzdeleri") else ""
                raise DonanimAyarHatasi(
                    f"{konum}: tanınmayan alan {alan!r}. '{tur}' için geçerli alanlar: "
                    f"{', '.join(sorted(IZINLI_ALANLAR[tur]))}.{ek}")
        turdeki_cihaz[tur] = cihaz_id
        temiz_esleme = {"tur": tur}
        if tur == "termostat":
            # Ayrıntılar aşağıda, bütün eşlemeler okunduktan sonra (sensör eşlemesi
            # termostattan SONRA yazılmış olabilir).
            temiz_esleme.update({k: v for k, v in esleme.items() if not _yorum_mu(k)})
        temiz[cihaz_id] = temiz_esleme

    if "termostat" in turdeki_cihaz:
        cihaz_id = turdeki_cihaz["termostat"]
        temiz[cihaz_id] = _termostat_eslemesi_dogrula(cihaz_id, temiz[cihaz_id], turdeki_cihaz)
    return temiz


def _termostat_eslemesi_dogrula(cihaz_id: str, esleme: dict, turdeki_cihaz: dict) -> dict:
    konum = f"donanim.json > eslemeler > {cihaz_id}"
    sensor = esleme.get("sensor", turdeki_cihaz.get("sicaklik"))
    if sensor is None or turdeki_cihaz.get("sicaklik") != sensor:
        raise DonanimAyarHatasi(
            f"{konum} > sensor: termostat sıcaklığı UNO'nun DHT11'inden okur; bu yüzden 'sensor' "
            f"olarak verilen cihaz ({sensor!r}) da 'sicaklik' türünde eşlenmiş olmalı.")
    serit = esleme.get("serit_uyarisi", True)
    if not isinstance(serit, bool):
        raise DonanimAyarHatasi(f"{konum} > serit_uyarisi: true ya da false olmalı.")
    temiz = {"tur": "termostat", "sensor": sensor, "serit_uyarisi": serit}
    for alan, varsayilan in (("histerezis_c", 0.5), ("sogutma_payi_c", 1.0)):
        deger = esleme.get(alan, varsayilan)
        if isinstance(deger, bool) or not isinstance(deger, (int, float)) or not 0 < deger <= 10:
            raise DonanimAyarHatasi(f"{konum} > {alan}: 0'dan büyük, en fazla 10 olan bir sayı (°C) olmalı.")
        temiz[alan] = float(deger)
    return temiz


def termostat_ayarlari(eslemeler: dict) -> dict | None:
    """Temiz eşlemelerden Termostat(...)'a verilecek ayarları çıkarır (termostat yoksa None)."""
    for esleme in eslemeler.values():
        if esleme.get("tur") == "termostat":
            return {"histerezis_c": esleme.get("histerezis_c", 0.5),
                    "sogutma_payi_c": esleme.get("sogutma_payi_c", 1.0),
                    "serit_uyarisi": esleme.get("serit_uyarisi", True)}
    return None


# =============================================================================
# 2) BACKEND
# =============================================================================
class _HazirEv:
    """Zaten oluşturulmuş bir Ev'i ArduinoBaglantisi ile aynı arayüzle sunar.

    ArduinoBackend, Ev'e her zaman kaynak.ev_al() ile ulaşır. Ev hazırsa (testler,
    elle kurulum) bu küçük sınıf onu hemen verir; arka planda bağlanıyorsak
    ArduinoBaglantisi "henüz hazır değil" diye DeviceError fırlatır.
    """

    def __init__(self, ev, termostat):
        self._ev = ev
        self._termostat = termostat

    def ev_al(self):
        return self._ev

    def termostat_al(self, ayar=None):
        return self._termostat


class ArduinoBackend:
    """Modül 1'in backend arayüzünü (send / read_state) Arduino UNO ile uygular.

    Parametreler:
        devices: DeviceController.devices (cihaz_id -> cihaz sözlüğü)
        esleme: donanim.json'daki "eslemeler" sözlüğü (burada yeniden doğrulanır)
        ev: akilli_ev.Ev nesnesi YA DA ArduinoBaglantisi (arka planda bağlanan,
            ev_al()/termostat_al() metotlu nesne). backend_olustur() ikincisini verir.
        yedek_backend: eşlenmeyen cihazlar için Modül 1'in ORİJİNAL SimulatedBackend örneği
        termostat: (isteğe bağlı) kullanılacak Termostat. ev bir Ev ise ve eşlemede
            termostat varsa, verilmezse burada oluşturulur ama arka plan thread'i
            BAŞLATILMAZ (hedef değişince yine hemen bir kontrol yapılır; düzenli
            kontrol için backend.termostat.baslat() çağır). backend_olustur()
            yolunda termostatı ortak bağlantı oluşturur ve başlatır.

    Aynı Ev için tek Termostat olmalı (ikisi aynı şerit için yarışmasın); süreç
    başına tek bağlantıyı ortak_baglanti() sağlar.
    """

    def __init__(self, devices: dict, esleme: dict, ev, yedek_backend, *, termostat=None):
        self.devices = devices
        self._eslemeler = eslemeleri_dogrula(esleme, devices)
        self._yedek = yedek_backend
        # Termostat(...)'a verilecek ayarlar (eşlemede termostat yoksa None).
        self._termostat_ayari = termostat_ayarlari(self._eslemeler)
        if hasattr(ev, "ev_al"):
            self._kaynak = ev                       # ArduinoBaglantisi (tembel)
        else:
            if termostat is None and self._termostat_ayari is not None:
                termostat = Termostat(ev, **self._termostat_ayari)
            self._kaynak = _HazirEv(ev, termostat)
        self._kilit = threading.RLock()

        # Kartın bilmediği, Modül 1'e özgü "hafıza": ışık kapalıyken parlaklık.
        # Başlangıç değerleri SimulatedBackend ile AYNI.
        self._hafiza = {}
        for cihaz_id, esl in self._eslemeler.items():
            dev = devices[cihaz_id]
            if esl["tur"] == "isik":
                self._hafiza[cihaz_id] = {"brightness": 100 if dev.get("dimmable") else None}
            elif esl["tur"] == "termostat":
                self._hafiza[cihaz_id] = {"target_c": BASLANGIC_HEDEF_C}

    # ------------------------------------------------------------------ özellikler
    @property
    def ev(self):
        """Kullanılan Ev (bağlantı hazır değilse DeviceError)."""
        return self._kaynak.ev_al()

    @property
    def termostat(self):
        """Kullanılan Termostat (eşlemede yoksa None; bağlantı hazır değilse DeviceError)."""
        return self._kaynak.termostat_al(self._termostat_ayari)

    @property
    def eslemeler(self) -> dict:
        return copy.deepcopy(self._eslemeler)

    # ------------------------------------------------------------------ arayüz
    def send(self, device_id: str, changes: dict) -> None:
        """Değişikliği karta gönderir. Kart onaylamazsa (ack yok/ok:false) DeviceError."""
        esleme = self._eslemeler.get(device_id)
        if esleme is None:
            self._yedek.send(device_id, changes)     # eşlenmemiş: Modül 1'in simülasyonu
            return
        dev = self.devices[device_id]
        if not isinstance(changes, dict):
            raise _cihaz_hatasi(f"{dev['name']}: değişiklikler bir sözlük olmalı.")
        with self._kilit, self._hatalari_cevir(dev, esleme["tur"]):
            if esleme["tur"] == "isik":
                self._isik_gonder(dev, changes)
            elif esleme["tur"] == "termostat":
                self._termostat_gonder(dev, changes)
            else:
                raise _cihaz_hatasi(f"{dev['name']} bir sensördür; ayarlanamaz.")

    def read_state(self, device_id: str) -> dict:
        """Cihazın durumunu KARTTAN okur.

        Gönderilen değerler ancak kart onayladıysa durumda görünür. Bağlantı
        yoksa hata FIRLATMAZ: bilinmeyen değerler None olur ve "hata" alanı
        sebebini anlatır (Modül 1'in /durum komutu da çökmesin diye).
        """
        esleme = self._eslemeler.get(device_id)
        if esleme is None:
            return self._yedek.read_state(device_id)
        dev = self.devices[device_id]
        with self._kilit, self._hatalari_cevir(dev, esleme["tur"]):
            if esleme["tur"] == "isik":
                return self._isik_durumu(dev)
            if esleme["tur"] == "termostat":
                return self._termostat_durumu(dev)
            return self._sicaklik_durumu(dev)

    # ------------------------------------------------------------------ ışık
    def _isik_gonder(self, dev: dict, changes: dict) -> None:
        _alanlari_kontrol_et(dev, changes, {"on", "brightness"})
        acik = changes.get("on")
        if not isinstance(acik, bool):
            raise _cihaz_hatasi(f"{dev['name']}: 'on' alanı true/false olmalı.")
        parlaklik = changes.get("brightness")
        if parlaklik is not None:
            if not dev.get("dimmable"):
                raise _cihaz_hatasi(f"{dev['name']} kısılabilir değil, yalnızca açılıp kapatılabilir.")
            if isinstance(parlaklik, bool) or not isinstance(parlaklik, int) or not 1 <= parlaklik <= 100:
                raise _cihaz_hatasi("Parlaklık 1 ile 100 arasında olmalı.")
        hafiza = self._hafiza[dev["id"]]
        ev = self._kaynak.ev_al()
        if acik:
            # Parlaklık verilmediyse son parlaklık (ilk seferde 100). Kısılamayan
            # lamba her zaman %100. Kartın kendi "son parlaklık" kuralına güvenmek
            # yerine seviyeyi açıkça gönderiyoruz; sonuç her zaman belli olsun.
            if not dev.get("dimmable"):
                seviye = 100
            elif parlaklik is not None:
                seviye = parlaklik
            else:
                seviye = hafiza["brightness"]
            ev.isik_ayarla(seviye=seviye)
        else:
            ev.isik_ayarla(seviye=0)
        # Buraya ancak kart komutu onayladıysa (hata fırlamadıysa) gelinir.
        if parlaklik is not None:
            hafiza["brightness"] = parlaklik

    def _isik_durumu(self, dev: dict) -> dict:
        hafiza = self._hafiza[dev["id"]]
        uno, hata = self._uno_durumu()
        seviye = uno.get("lamp") if uno else None      # şeridin seviyesi (0-100)
        if isinstance(seviye, bool) or not isinstance(seviye, int):
            return {"on": None, "brightness": hafiza["brightness"],
                    "hata": hata or "UNO ışık (şerit) durumunu bildirmedi."}
        acik = seviye > 0
        if not dev.get("dimmable"):
            parlaklik = None
        elif acik:
            parlaklik = seviye                   # kartın gerçekten uyguladığı seviye
        else:
            parlaklik = hafiza["brightness"]     # kapalıyken: tekrar açılınca kullanılacak
        return {"on": acik, "brightness": parlaklik}

    # ------------------------------------------------------------------ termostat
    def _termostat_gonder(self, dev: dict, changes: dict) -> None:
        _alanlari_kontrol_et(dev, changes, {"target_c"})
        if "target_c" not in changes:
            raise _cihaz_hatasi(f"{dev['name']}: 'target_c' alanı gerekli.")
        hedef = changes["target_c"]
        termostat = self._kaynak.termostat_al(self._termostat_ayari)
        if termostat is None:
            raise _cihaz_hatasi(f"{dev['name']}: termostat kurulmamış (donanim.json'a bak).")
        termostat.hedef_ayarla(hedef)
        # "Kullanıcı sıcaklığın artırılmasını istediğinde sistem mevcut sıcaklığı
        # kontrol eder": kontrolü beklemeden ŞİMDİ yap.
        termostat.adim()
        self._hafiza[dev["id"]]["target_c"] = float(hedef)

    def _termostat_durumu(self, dev: dict) -> dict:
        hafiza = self._hafiza[dev["id"]]
        try:
            termostat = self._kaynak.termostat_al(self._termostat_ayari)
        except device_error_sinifi() as hata:
            return {"target_c": hafiza["target_c"], "aktif": False, "sicaklik_c": None,
                    "durum": None, "hata": str(hata)}
        if termostat is None:
            return {"target_c": hafiza["target_c"], "aktif": False, "sicaklik_c": None,
                    "durum": None, "hata": "Termostat kurulmamış."}
        d = termostat.durum()
        # Doğrulama YALNIZCA target_c ile yapılır; diğerleri bilgi alanıdır
        # (yapay zekâ "oda soğuk mu?" sorusunu bunlarla cevaplayabilir).
        durum = {"target_c": d["hedef_c"] if d["hedef_c"] is not None else hafiza["target_c"],
                 "aktif": d["aktif"], "sicaklik_c": d["sicaklik_c"],
                 "durum": d["durum"], "serit_uyarisi": d["serit_uyarisi"]}
        if termostat.son_hata:
            durum["hata"] = termostat.son_hata
        elif d["aktif"] and d["sicaklik_c"] is None:
            durum["not"] = "Sıcaklık okunamıyor; emin olmadığım için şerit uyarısı verilmiyor."
        return durum

    # ------------------------------------------------------------------ sıcaklık
    def _sicaklik_durumu(self, dev: dict) -> dict:
        try:
            ev = self._kaynak.ev_al()
        except device_error_sinifi() as hata:
            return {"temperature_c": None, "hata": str(hata)}
        deger = sicaklik_oku(ev)
        if deger is not None:
            return {"temperature_c": deger}
        if ev.uno is None or not ev.uno.bagli:
            sebep = _kart_baglanti_metni(ev, "uno")
        else:
            sebep = ("Sıcaklık sensörü henüz ölçmedi ya da okunamıyor (DHT11 açılıştan ~2 sn "
                     "sonra ilk ölçümü yapar; kabloyu kontrol et).")
        return {"temperature_c": None, "hata": sebep}

    # ------------------------------------------------------------------ yardımcılar
    def _uno_durumu(self) -> tuple:
        """UNO'ya "status" sorar: (durum sözlüğü, None) ya da (None, hata metni).

        Neden önbelleğe (ev.durum()) bakmıyoruz? UNO bir komuttan sonra önce ack,
        HEMEN ardından state gönderir. Komut fonksiyonu ack gelince döner; state o
        an henüz okunmamış olabilir. Önbelleğe bakarsak bir önceki durumu görür ve
        "doğrulanamadı" derdik. Taze durumu karta sormak kesin sonuç verir.
        """
        try:
            ev = self._kaynak.ev_al()
        except device_error_sinifi() as hata:
            return None, str(hata)
        dugum = ev.uno
        if dugum is None or not dugum.bagli:
            return None, _kart_baglanti_metni(ev, "uno")
        try:
            durum = dugum.durum_al(zaman_asimi=DURUM_ZAMAN_ASIMI_SN)
        except AkilliEvHatasi as hata:
            return None, _hata_metni(ev, "uno", hata)
        if not durum:
            return None, "UNO durum bilgisi göndermedi."
        return durum, None

    @contextlib.contextmanager
    def _hatalari_cevir(self, dev: dict, tur: str):
        """Bu blokta oluşan HER hatayı Türkçe mesajlı DeviceError'a çevirir.

        KAVRAM: "with" ile kullanılan bağlam yöneticisi (context manager)
            @contextlib.contextmanager ile yazılan fonksiyonda "yield" satırı,
            with bloğunun içindeki kodun çalıştığı yerdir. Blokta hata çıkarsa
            o hata yield satırında "patlar"; biz de orada yakalayıp çeviririz.
            Böylece aynı try/except'i her metotta tekrar yazmayız.
        """
        DeviceError = device_error_sinifi()
        try:
            yield
        except DeviceError:
            raise                                   # zaten doğru türde, aynen geçsin
        except Exception as hata:
            try:
                ev = self._kaynak.ev_al()
            except Exception:
                ev = None
            raise DeviceError(f"{dev['name']}: {_hata_metni(ev, 'uno', hata)}") from hata


def _alanlari_kontrol_et(dev: dict, changes: dict, izinli: set) -> None:
    fazla = [alan for alan in changes if alan not in izinli]
    if fazla:
        raise _cihaz_hatasi(f"{dev['name']}: desteklenmeyen alan(lar): {', '.join(map(str, fazla))}.")


def _kart_baglanti_metni(ev, kart: str) -> str:
    """Kart neden ulaşılamaz? Kullanıcıya ne yapacağını söyleyen Türkçe açıklama."""
    ad = kart.upper()
    dugum = getattr(ev, kart, None) if ev is not None else None
    if ev is None:
        return "Arduino UNO bağlantısı yok."
    if dugum is None:
        return (f"Arduino {ad} kartı bulunamadı (başlangıçta hiçbir portta yoktu). Kartı takıp "
                f"asistanı yeniden başlat ya da portu elle ver (ör. --uno COM7).")
    if dugum.bagli:
        return f"Arduino {ad} kartıyla bağlantı o sırada koptu; tekrar dene."
    son = str(dugum.son_baglanti_hatasi or "")
    if "PermissionError" in son or "Access is denied" in son or "Erişim engellendi" in son:
        return (f"Arduino {ad} kartının portu ({dugum.tasima.ad}) başka bir program tarafından "
                f"kullanılıyor (Serial Monitor, Arduino IDE ya da ikinci bir asistan penceresi). "
                f"O programı kapat; köprü birkaç saniyede bir yeniden bağlanmayı dener.")
    if "FileNotFoundError" in son:
        return (f"Arduino {ad} kartının portu ({dugum.tasima.ad}) bulunamadı: kart takılı değil "
                f"ya da COM numarası yanlış (Aygıt Yöneticisi > Bağlantı noktaları).")
    return (f"Arduino {ad} kartı bağlı değil ({dugum.tasima.ad}). USB kablosunu kontrol et; "
            f"köprü birkaç saniyede bir yeniden bağlanmayı dener.")


def _hata_metni(ev, kart: str, hata: BaseException) -> str:
    """Bir hatayı (bizim, pyserial'ın ya da Python'un) kullanıcıya anlatan Türkçe metin."""
    if isinstance(hata, KomutReddedildi):
        aciklama = protokol.HATA_ACIKLAMALARI.get(hata.err, "")
        return f"kart komutu reddetti ({hata.err}{': ' + aciklama if aciklama else ''})."
    if isinstance(hata, ZamanAsimi):
        return (f"Arduino {kart.upper()} kartı cevap vermedi (zaman aşımı). Kabloyu ve kartın "
                f"gücünü kontrol et.")
    if isinstance(hata, BaglantiYok):
        return _kart_baglanti_metni(ev, kart)
    if isinstance(hata, GecersizArguman):
        return f"geçersiz değer: {hata}"
    if isinstance(hata, AkilliEvHatasi):
        return f"Arduino köprüsü hatası: {hata}"
    if isinstance(hata, ImportError):
        return (f"gerekli bir Python kütüphanesi eksik ({hata}). Gerçek kartlar için pyserial "
                f"gerekir; depo kökünde: .venv\\Scripts\\python -m pip install -r iot\\kopru\\requirements.txt")
    if isinstance(hata, OSError):          # pyserial'ın SerialException'ı da bir OSError'dır
        return f"seri port hatası: {hata}"
    log.error("Beklenmeyen hata", exc_info=hata)
    return f"beklenmeyen bir hata oldu ({type(hata).__name__}: {hata})."


def baglanti_hatasi_metni(hata: BaseException) -> str:
    """Bağlantı KURULURKEN oluşan hatayı anlatır (Ev.seri_porttan / simulator_ile)."""
    if isinstance(hata, ImportError):
        return _hata_metni(None, "uno", hata)
    if isinstance(hata, BaglantiYok):
        # Bağlantı kurulurken BaglantiYok yalnızca Ev.seri_porttan'dan gelir: "hiçbir
        # portta kart yok". Onun (ASCII) metni aşağıdaki tavsiyenin aynısını
        # söylediği için iki kez yazmıyoruz; asıl metni yalnızca DEBUG seviyesinde logluyoruz.
        log.debug("Bağlantı hatasının ayrıntısı: %s", hata)
        return ("Arduino UNO bulunamadı: hiçbir COM portunda cevap veren kart yok. "
                "USB kablolarını ve Aygıt Yöneticisi'ndeki COM numaralarını kontrol et; kartlar "
                "başka bir programda (Serial Monitor, Arduino IDE, ikinci bir asistan penceresi) "
                "açıksa onu kapat; ya da portu elle ver (--uno COM7).")
    if isinstance(hata, AkilliEvHatasi):
        return f"Arduino köprüsü başlatılamadı: {hata}"
    return f"Arduino bağlantısı kurulamadı ({type(hata).__name__}: {hata})."



# =============================================================================
# 3) SÜREÇ BAŞINA TEK BAĞLANTI
# =============================================================================
class ArduinoBaglantisi:
    """Ev'i ARKA PLANDA kuran ve paylaştıran nesne (süreç başına bir tane).

    NEDEN ARKA PLANDA?
        Gerçek kartlarda bağlanmak saniyeler sürer (her COM portu ~3 sn yoklanır,
        her kartın hello'su beklenir). Kart takılı değilse ya da port başka bir
        programdaysa bu bekleme asistanın AÇILIŞINI kilitlememeli. Bu yüzden
        bağlantı ayrı bir thread'de kurulur; backend_olustur() en fazla
        baglanti_bekleme_sn bekler, sonra asistan yine açılır. O sırada gelen
        kart komutları anlaşılır bir DeviceError alır ("bağlanılıyor..." ya da
        "kartlar bulunamadı"). Bağlantı başarısız olduysa bir sonraki komutta
        (en sık YENIDEN_DENEME_ARALIGI_SN'de bir) yeniden denenir.

    NEDEN TEK?
        Bir COM portunu aynı anda yalnızca BİR program (ve program içinde bir
        nesne) açabilir. İki Ev oluştursaydık ikincisi portu açamazdı. Ayrıca iki
        termostat aynı şerit için yarışırdı.
    """

    YENIDEN_DENEME_ARALIGI_SN = 15.0

    def __init__(self, ayarlar: dict, ev_olusturucu=None):
        """ayarlar: donanim_ayarlarini_yukle() çıktısı.
        ev_olusturucu: Ev döndüren parametresiz fonksiyon (testler sahte saatli Ev
            vermek için kullanır). Verilmezse ayarlardaki backend'e göre kurulur.
        """
        self.ayarlar = ayarlar
        self._ev_olusturucu = ev_olusturucu if ev_olusturucu is not None else self._ev_olustur
        self._kilit = threading.Lock()
        self._ev = None
        self._termostat = None
        self._hata = None               # son bağlantı denemesinin hata metni
        self._deneme_suruyor = False
        self._son_deneme = None         # time.monotonic()
        self._deneme_bitti = threading.Event()
        self._kapandi = False

    # ------------------------------------------------------------------ dış arayüz
    def baglanmayi_baslat(self) -> None:
        """Bağlantı yoksa ve deneme sürmüyorsa arka planda bir deneme başlatır.

        Son deneme BAŞARISIZ olduysa ve üzerinden YENIDEN_DENEME_ARALIGI_SN
        geçmediyse yeni deneme başlatmaz. Neden? Başlatıcı bağlantıyı açılışta
        başlatır; birkaç saniye sonra Modül 1'in DeviceController()'ı da
        (backend_olustur üzerinden) bunu çağırır. Kart yoksa ilk deneme hemen
        biter; ikinci çağrı aynı port taramasını boşuna tekrarlar ve aynı uyarıyı
        ikinci kez basardı.
        """
        with self._kilit:
            if self._hata is not None and not self._yeniden_deneme_zamani_mi():
                return
            self._denemeyi_baslat()

    @property
    def deneme_suruyor(self) -> bool:
        """Arka planda bir bağlantı denemesi şu an sürüyor mu?"""
        with self._kilit:
            return self._deneme_suruyor

    def bekle(self, sure: float) -> bool:
        """Süren denemenin bitmesini en fazla 'sure' sn bekler. Bağlıysa True."""
        with self._kilit:
            if self._ev is not None:
                return True
            if not self._deneme_suruyor:
                return False
        self._deneme_bitti.wait(sure)
        with self._kilit:
            return self._ev is not None

    def ev_al(self):
        """Hazır Ev'i döndürür; hazır değilse Türkçe mesajlı DeviceError fırlatır."""
        with self._kilit:
            if self._ev is not None:
                return self._ev
            if self._kapandi:
                mesaj = "Arduino bağlantısı kapatıldı."
            elif self._deneme_suruyor:
                mesaj = "Arduino UNO'ya bağlanılıyor; birkaç saniye sonra tekrar dene."
            else:
                mesaj = self._hata or "Arduino UNO'ya henüz bağlanılmadı."
                if self._yeniden_deneme_zamani_mi():
                    self._denemeyi_baslat()
                    mesaj += " Yeniden bağlanmayı deniyorum; birazdan tekrar dene."
        raise _cihaz_hatasi(mesaj)

    def termostat_al(self, ayar: dict | None = None):
        """Ortak Termostat'ı döndürür; ilk istekte 'ayar' ile kurar ve başlatır.

        ayar: termostat_ayarlari() çıktısı (backend, doğrulanmış eşlemelerden verir).
        Termostat süreç başına tek olsun diye burada, bağlantının içinde tutulur.
        Hiç kurulmadıysa ve ayar verilmediyse None. Bağlantı hazır değilse DeviceError.
        """
        ev = self.ev_al()
        with self._kilit:
            if self._termostat is None and ayar is not None and not self._kapandi:
                self._termostat = Termostat(ev, **ayar)
                self._termostat.baslat()     # arka planda aralik_sn'de bir kontrol
            return self._termostat

    def durum_metni(self) -> str:
        with self._kilit:
            if self._ev is not None:
                return "bağlı"
            if self._deneme_suruyor:
                return "bağlanılıyor"
            return self._hata or "bağlı değil"

    def kapat(self) -> None:
        """Termostatı durdurur (uyarı şeridini söndürür) ve karttaki bağlantıyı kapatır."""
        with self._kilit:
            if self._kapandi:
                return
            self._kapandi = True
            ev, termostat = self._ev, self._termostat
            self._ev = self._termostat = None
        _kapat(ev, termostat)

    # ------------------------------------------------------------------ iç işler
    def _yeniden_deneme_zamani_mi(self) -> bool:
        """Son denemenin başından beri YENIDEN_DENEME_ARALIGI_SN geçti mi? (kilit TUTULURKEN)"""
        return self._son_deneme is None or \
            time.monotonic() - self._son_deneme >= self.YENIDEN_DENEME_ARALIGI_SN

    def _denemeyi_baslat(self) -> None:
        """self._kilit TUTULURKEN çağrılır."""
        if self._kapandi or self._ev is not None or self._deneme_suruyor:
            return
        self._deneme_suruyor = True
        self._son_deneme = time.monotonic()
        self._deneme_bitti.clear()
        threading.Thread(target=self._baglan, name="ev-arkadasi-arduino-baglanti",
                         daemon=True).start()

    def _ev_olustur(self):
        """Ayarlardaki backend'e göre Ev kurar (arka plan thread'inde çalışır)."""
        if self.ayarlar["backend"] == "arduino_sim":
            log.info("Arduino simülatörü (donanımsız) başlatılıyor")
            return Ev.simulator_ile()
        from . import tasima
        if tasima.serial is None:
            raise ImportError("pyserial")
        portlar = self.ayarlar["portlar"]
        log.info("Arduino UNO'ya bağlanılıyor (port=%s; boşsa otomatik aranır)", portlar["uno"])
        return Ev.seri_porttan(portlar["uno"])

    def _baglan(self) -> None:
        """Arka plan thread'i: Ev'i kurar. Hiçbir hata dışarı sızmaz.

        (Termostat burada kurulmaz; ilk termostat_al() çağrısında, backend'in
        doğruladığı eşleme ayarlarıyla kurulur.)
        """
        ev = None
        hata_metni = None
        try:
            ev = self._ev_olusturucu()
        except Exception as hata:
            # Bu thread'deki bir hata hiçbir yere iletilemez (kimse yakalamaz);
            # bu yüzden HER hatayı yakalayıp metne çeviriyoruz.
            hata_metni = baglanti_hatasi_metni(hata)
            log.warning("Arduino bağlantısı kurulamadı: %s", hata_metni)
            ev = None
        with self._kilit:
            self._deneme_suruyor = False
            kapandi = self._kapandi
            if not kapandi:
                if ev is not None:
                    self._ev, self._hata = ev, None
                else:
                    self._hata = hata_metni
        if kapandi:
            _kapat(ev, None)            # biz bağlanırken program kapanıyordu: açtığını kapat
        elif ev is not None:
            log.info("Arduino bağlantısı hazır")
        self._deneme_bitti.set()


def _kapat(ev, termostat) -> None:
    """Önce termostat (uyarı şeridini söndürür), sonra Ev. Hatalar loglanır, fırlatılmaz."""
    if termostat is not None:
        try:
            termostat.durdur()
        except Exception:
            log.exception("Termostat durdurulamadı")
    if ev is not None:
        try:
            ev.kapat()
        except Exception:
            log.exception("Arduino bağlantısı kapatılamadı")


_ortak_kilit = threading.Lock()
# Kapatmayı BAŞTAN SONA koruyan kilit. Kapatma iki thread'den aynı anda istenebilir:
# ana thread (finally / atexit) ve Windows'un pencere kapatma işleyicisi
# (arduino_ile_baslat.py). İkincisi, birincisi uyarı şeridini söndürmeyi BİTİRENE kadar
# beklemeli; yoksa "kapatacak bir şey yok" deyip hemen döner ve Windows programı
# temizlik yarıdayken sonlandırabilir. RLock: aynı thread iç içe çağırırsa kilitlenmesin.
_kapatma_kilidi = threading.RLock()
_ortak = None
_atexit_kayitli = False


def ortak_baglanti(ayarlar: dict | None = None, ev_olusturucu=None) -> ArduinoBaglantisi:
    """Süreç başına TEK ArduinoBaglantisi döndürür (ilk çağrıda oluşturur).

    Sonraki çağrılar parametrelere bakmadan aynı nesneyi döndürür; böylece iki
    DeviceController (örn. sohbet ve sesli asistan aynı programdaysa) aynı Ev'i
    ve aynı termostatı paylaşır.

    atexit: Python program biterken kayıtlı fonksiyonları çağırır. Program
    kapanırken termostatı durdurup (uyarı şeridi sönsün) portları kapatmak için.
    """
    global _ortak, _atexit_kayitli
    with _ortak_kilit:
        if _ortak is None:
            if ayarlar is None:
                ayarlar = donanim_ayarlarini_yukle()
            _ortak = ArduinoBaglantisi(ayarlar, ev_olusturucu)
            if not _atexit_kayitli:
                atexit.register(ortak_baglantiyi_kapat)
                _atexit_kayitli = True
        return _ortak


def ortak_baglantiyi_kapat() -> None:
    """Ortak bağlantıyı kapatır ve unutur (sonraki ortak_baglanti() yenisini kurar).

    Başka bir thread o an kapatıyorsa, onun bitmesini bekler (_kapatma_kilidi).
    """
    global _ortak
    with _kapatma_kilidi:
        with _ortak_kilit:
            baglanti, _ortak = _ortak, None
        if baglanti is not None:
            baglanti.kapat()


# =============================================================================
# 4) HEPSİNİ BİRLEŞTİREN KISA YOL
# =============================================================================
def backend_olustur(devices: dict, *, yedek_sinifi, ayarlar: dict | None = None,
                    bekleme_sn: float | None = None) -> ArduinoBackend:
    """Modül 1 için hazır bir ArduinoBackend kurar (önerilen giriş noktası).

        devices: DeviceController.devices
        yedek_sinifi: eşlenmeyen cihazlar için sınıf: Modül 1'in ORİJİNAL SimulatedBackend'i
            (zorunlu; bu dosya ev_arkadasi'yi yalnızca DeviceError için içe aktarır)
        ayarlar: donanim_ayarlarini_yukle() çıktısı (verilmezse iot/donanim.json okunur)
        bekleme_sn: bağlantı için en fazla bekleme (verilmezse ayarlardaki baglanti_bekleme_sn)

    Bağlantı bu sürede kurulamazsa asistan YİNE AÇILIR (uyarı loglanır); kart
    komutları bağlantı kurulana kadar DeviceError alır.
    Modül 1 sorumlusu ileride kalıcı bağlantı isterse:
        dc = DeviceController()
        dc.backend = backend_olustur(dc.devices, yedek_sinifi=SimulatedBackend)
    """
    if ayarlar is None:
        ayarlar = donanim_ayarlarini_yukle()
    eslemeler = eslemeleri_dogrula(ayarlar["eslemeler"], devices)
    baglanti = ortak_baglanti(ayarlar)
    baglanti.baglanmayi_baslat()
    sure = ayarlar.get("baglanti_bekleme_sn", VARSAYILAN_BAGLANTI_BEKLEME_SN) \
        if bekleme_sn is None else bekleme_sn
    if not baglanti.bekle(sure):
        if baglanti.deneme_suruyor:
            log.warning("Arduino UNO'ya %g sn içinde bağlanılamadı; bağlantı arka planda "
                        "denenmeye devam ediyor. Asistan yine de açılıyor; kartlı cihaz komutları "
                        "bağlantı kurulana kadar hata verecek.", sure)
        else:
            # Deneme bitti ve başarısız oldu. Sebebini bağlantı thread'i (_baglan)
            # zaten yazdı; aynı uzun metni burada ikinci kez basmıyoruz.
            log.warning("Arduino UNO bağlı değil (sebep yukarıda). Asistan yine de açılıyor; "
                        "kartlı cihaz komutları hata verecek. Köprü, bir kart komutu gelince en "
                        "sık %g sn'de bir yeniden bağlanmayı dener.",
                        ArduinoBaglantisi.YENIDEN_DENEME_ARALIGI_SN)
    return ArduinoBackend(devices, eslemeler, baglanti, yedek_sinifi(devices))
