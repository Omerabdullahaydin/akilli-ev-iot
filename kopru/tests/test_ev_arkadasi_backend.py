"""
test_ev_arkadasi_backend.py — Modül 1 bağdaştırıcısının (ArduinoBackend) testleri.

Modül 1'in (ev_arkadasi) kodu bu depoda yok; bu yüzden onun cihaz listesini
(devices.json'daki biçim) ve SimulatedBackend'ini burada SAHTE olarak yazdık.
Böylece testler tek başına çalışır. Gerçek Modül 1 ile deneme:
    python iot\\kopru\\arduino_ile_baslat.py --kontrol

Ne deniyoruz?
  1) iot/donanim.json geçerli; yanlış yazılırsa anlaşılır Türkçe hata (eski NANO'lu
     alanlar için de ipucu).
  2) Işık: set -> UNO şeridi gerçekten değişiyor, read_state UNO'dan okunuyor.
  3) Sıcaklık ve termostat: değer UNO DHT11'den; hedef ayarlanınca soğuk odada uyarı.
  4) Eşlenmeyen cihazlar (fan, yatak odası ışığı) Modül 1'in simülasyonunda kalıyor.
  5) Hatalar asla dışarı sızmıyor: hepsi DeviceError (Modül 1'in hata türü).
"""

import json
import pathlib

import pytest

from akilli_ev.ev_arkadasi_backend import (ArduinoBackend, ArduinoBaglantisi, CihazHatasi,
                                           DonanimAyarHatasi, backend_olustur,
                                           donanim_ayarlarini_yukle, eslemeleri_dogrula,
                                           ortak_baglantiyi_kapat)
from akilli_ev.termostat import SOGUK_RENGI, sicaklik_oku
from yardimcilar import bekle

CIHAZLAR = {
    "salon_isik": {"id": "salon_isik", "name": "Salon ışığı", "type": "light", "dimmable": True},
    "yatak_odasi_isik": {"id": "yatak_odasi_isik", "name": "Yatak odası ışığı", "type": "light", "dimmable": False},
    "salon_fan": {"id": "salon_fan", "name": "Salon fanı", "type": "fan", "max_speed": 3},
    "salon_sicaklik": {"id": "salon_sicaklik", "name": "Salon sıcaklığı", "type": "temp_sensor"},
    "termostat": {"id": "termostat", "name": "Termostat", "type": "thermostat", "min_c": 16, "max_c": 28},
}


class SahteSimulasyon:
    """Modül 1'in SimulatedBackend'inin yerine geçen minik taklit (eşlenmeyen cihazlar için)."""

    def __init__(self, devices):
        self.devices = devices
        self.gonderilenler = []

    def send(self, device_id, changes):
        self.gonderilenler.append((device_id, changes))

    def read_state(self, device_id):
        return {"kaynak": "modul1_simulasyonu"}


ESLEMELER = {
    "salon_isik": {"tur": "isik"},
    "salon_sicaklik": {"tur": "sicaklik"},
    "termostat": {"tur": "termostat", "sensor": "salon_sicaklik"},
}


@pytest.fixture(autouse=True)
def temiz_ortam(monkeypatch):
    monkeypatch.delenv("EV_ARKADASI_BACKEND", raising=False)
    ortak_baglantiyi_kapat()
    yield
    ortak_baglantiyi_kapat()


@pytest.fixture
def yedek():
    return SahteSimulasyon(CIHAZLAR)


@pytest.fixture
def backend(ev, yedek):
    return ArduinoBackend(CIHAZLAR, ESLEMELER, ev, yedek)


def oda_sicakligi(ev, derece):
    ev.simulasyon.uno.sicaklik_ayarla(derece)
    ev.simulasyon.zamani_ilerlet(2.5)
    assert bekle(lambda: sicaklik_oku(ev) == derece)


# --------------------------------------------------------------------------- donanim.json
def test_gercek_donanim_json_gecerli_ve_esleme_uyumlu():
    ayarlar = donanim_ayarlarini_yukle()
    assert ayarlar["backend"] == "arduino_sim"
    assert set(ayarlar["portlar"]) == {"uno"}
    temiz = eslemeleri_dogrula(ayarlar["eslemeler"], CIHAZLAR)
    # Donanım ekibinin kodunda sıcaklık sensörü yok: yalnızca şerit LED eşlenir.
    assert {e["tur"] for e in temiz.values()} == {"isik"}


def test_sicaklikli_donanim_json_hala_gecerli():
    # DHT11 eklenirse geri dönülecek eşleme dosyası bozulmamış olmalı.
    yol = pathlib.Path(__file__).resolve().parents[2] / "donanim.sicaklikli.json"
    ayarlar = donanim_ayarlarini_yukle(yol)
    temiz = eslemeleri_dogrula(ayarlar["eslemeler"], CIHAZLAR)
    assert {e["tur"] for e in temiz.values()} == {"isik", "sicaklik", "termostat"}
    assert temiz["termostat"]["serit_uyarisi"] is True


def _dosya(tmp_path, icerik):
    yol = tmp_path / "donanim.json"
    yol.write_text(json.dumps(icerik), encoding="utf-8")
    return yol


def test_ortam_degiskeni_ve_parametre_backend_secimini_ezer(tmp_path, monkeypatch):
    yol = _dosya(tmp_path, {"backend": "arduino_sim", "eslemeler": {}})
    monkeypatch.setenv("EV_ARKADASI_BACKEND", "arduino")
    assert donanim_ayarlarini_yukle(yol)["backend"] == "arduino"
    assert donanim_ayarlarini_yukle(yol, backend="arduino_sim")["backend"] == "arduino_sim"
    assert donanim_ayarlarini_yukle(yol, uno_port="COM7")["portlar"]["uno"] == "COM7"


@pytest.mark.parametrize("icerik, parca", [
    ({"backend": "bulut"}, "backend"),
    ({"portlar": {"nano": "COM5"}}, "NANO kartımız yok"),
    ({"portlar": {"uno": 5}}, "COM7"),
    ({"baglanti_bekleme_sn": -1}, "baglanti_bekleme_sn"),
    ({"bilinmeyen": 1}, "tanınmayan alan"),
])
def test_donanim_json_hatalari_turkce_aciklanir(tmp_path, icerik, parca):
    with pytest.raises(DonanimAyarHatasi, match=parca):
        donanim_ayarlarini_yukle(_dosya(tmp_path, icerik))


def test_gecersiz_json_ve_olmayan_dosya(tmp_path):
    yol = tmp_path / "bozuk.json"
    yol.write_text("{ bu json degil", encoding="utf-8")
    with pytest.raises(DonanimAyarHatasi, match="geçerli bir JSON"):
        donanim_ayarlarini_yukle(yol)
    with pytest.raises(DonanimAyarHatasi, match="bulunamadı"):
        donanim_ayarlarini_yukle(tmp_path / "yok.json")


@pytest.mark.parametrize("esleme, parca", [
    ({"salon_fan": {"tur": "fan"}}, "Fan, röle ve perde donanımımız yok"),
    ({"yok_cihaz": {"tur": "isik"}}, "devices.json içinde yok"),
    ({"salon_isik": {"tur": "sicaklik"}}, "tür uyuşmuyor"),
    ({"salon_isik": {"tur": "isik"}, "yatak_odasi_isik": {"tur": "isik"}}, "tek bir"),
    ({"salon_isik": {"tur": "isik", "isitici": "role"}}, "tanınmayan alan"),
    ({"termostat": {"tur": "termostat", "isitici": "role"}}, "Isıtıcı"),
    ({"termostat": {"tur": "termostat"}}, "sensor"),
    ({"salon_sicaklik": {"tur": "sicaklik"}, "termostat": {"tur": "termostat", "histerezis_c": 0}}, "histerezis_c"),
    ({"salon_sicaklik": {"tur": "sicaklik"}, "termostat": {"tur": "termostat", "serit_uyarisi": "evet"}}, "serit_uyarisi"),
])
def test_esleme_hatalari(esleme, parca):
    with pytest.raises(DonanimAyarHatasi, match=parca):
        eslemeleri_dogrula(esleme, CIHAZLAR)


# --------------------------------------------------------------------------- ışık
def test_isik_acinca_serit_yanar(ev, backend):
    backend.send("salon_isik", {"on": True, "brightness": 40})
    assert ev.durum(tazele=True)["uno"]["durum"]["lamp"] == 40
    assert backend.read_state("salon_isik") == {"on": True, "brightness": 40}


def test_isik_kapaninca_parlaklik_hafizada_kalir(ev, backend):
    backend.send("salon_isik", {"on": True, "brightness": 40})
    backend.send("salon_isik", {"on": False})
    assert backend.read_state("salon_isik") == {"on": False, "brightness": 40}
    backend.send("salon_isik", {"on": True})                   # son parlaklıkla açılır
    assert backend.read_state("salon_isik") == {"on": True, "brightness": 40}


def test_isik_baslangicta_kapali_ve_yuzde_100_hafizali(backend):
    assert backend.read_state("salon_isik") == {"on": False, "brightness": 100}


@pytest.mark.parametrize("degisiklik", [
    {"on": "evet"}, {"on": True, "brightness": 0}, {"on": True, "brightness": 101},
    {"on": True, "brightness": True}, {"on": True, "renk": "mavi"}, {},
])
def test_isik_hatali_istek_device_error(backend, degisiklik):
    with pytest.raises(CihazHatasi):
        backend.send("salon_isik", degisiklik)


def test_isik_degistirilince_kartta_onaylanmazsa_hata_disari_sizmaz(ev, backend):
    ev.kapat()                                                 # bağlantı koptu
    with pytest.raises(CihazHatasi):
        backend.send("salon_isik", {"on": True})
    durum = backend.read_state("salon_isik")                   # okuma hata FIRLATMAZ
    assert durum["on"] is None and "hata" in durum


# --------------------------------------------------------------------------- sıcaklık
def test_sicaklik_unodan_okunur(ev, backend):
    oda_sicakligi(ev, 23.0)
    assert backend.read_state("salon_sicaklik") == {"temperature_c": 23.0}


def test_sicaklik_henuz_olculmediyse_none_ve_sebep(backend):
    d = backend.read_state("salon_sicaklik")
    assert d["temperature_c"] is None and "DHT11" in d["hata"]


def test_sicaklik_ayarlanamaz(backend):
    with pytest.raises(CihazHatasi, match="sensördür"):
        backend.send("salon_sicaklik", {"temperature_c": 20})


# --------------------------------------------------------------------------- termostat
def test_termostat_soguk_odada_serit_uyarisi_verir(ev, backend):
    oda_sicakligi(ev, 18.0)
    backend.send("termostat", {"target_c": 22})
    d = backend.read_state("termostat")
    assert d["target_c"] == 22.0 and d["durum"] == "soguk" and d["serit_uyarisi"] is True
    assert bekle(lambda: ev.durum(tazele=True)["uno"]["durum"]["rgb"] == list(SOGUK_RENGI))


def test_termostat_baslangic_hedefi_ve_kapali_durum(backend):
    d = backend.read_state("termostat")
    assert d["target_c"] == 21.0 and d["aktif"] is False and d["durum"] is None


@pytest.mark.parametrize("degisiklik", [{}, {"target_c": 99}, {"target_c": "sıcak"}, {"target_c": 22, "fan": 1}])
def test_termostat_hatali_istek_device_error(backend, degisiklik):
    with pytest.raises(CihazHatasi):
        backend.send("termostat", degisiklik)


def test_termostat_sicaklik_okunamazsa_not_alani(ev, backend):
    backend.send("termostat", {"target_c": 22})
    d = backend.read_state("termostat")
    assert d["sicaklik_c"] is None and "not" in d


# --------------------------------------------------------------------------- eşlenmeyenler
def test_esleme_disi_cihazlar_modul1_simulasyonunda_kalir(backend, yedek):
    backend.send("salon_fan", {"on": True, "speed": 2})
    backend.send("yatak_odasi_isik", {"on": True})
    assert yedek.gonderilenler == [("salon_fan", {"on": True, "speed": 2}),
                                   ("yatak_odasi_isik", {"on": True})]
    assert backend.read_state("salon_fan") == {"kaynak": "modul1_simulasyonu"}


# --------------------------------------------------------------------------- bağlantı
def _sim_ayarlar():
    return {"backend": "arduino_sim", "portlar": {"uno": None}, "baglanti_bekleme_sn": 5.0,
            "eslemeler": ESLEMELER, "dosya": "test"}


def test_backend_olustur_simulatorle_baglanir_ve_calisir(yedek):
    backend = backend_olustur(CIHAZLAR, ayarlar=_sim_ayarlar(), yedek_sinifi=lambda d: yedek)
    try:
        backend.send("salon_isik", {"on": True, "brightness": 55})
        assert backend.read_state("salon_isik")["brightness"] == 55
        assert backend.termostat is not None          # ortak termostat kuruldu ve başlatıldı
    finally:
        ortak_baglantiyi_kapat()


def test_baglanti_yokken_komutlar_device_error_verir(yedek):
    def basarisiz():
        raise OSError("port yok")
    baglanti = ArduinoBaglantisi(_sim_ayarlar(), ev_olusturucu=basarisiz)
    backend = ArduinoBackend(CIHAZLAR, ESLEMELER, baglanti, yedek)
    baglanti.baglanmayi_baslat()
    baglanti.bekle(2.0)
    with pytest.raises(CihazHatasi):
        backend.send("salon_isik", {"on": True})
    d = backend.read_state("salon_sicaklik")
    assert d["temperature_c"] is None and "hata" in d
    baglanti.kapat()


def test_ortak_baglanti_tek_ve_kapatilabilir(ev):
    from akilli_ev.ev_arkadasi_backend import ortak_baglanti
    ilk = ortak_baglanti(_sim_ayarlar(), ev_olusturucu=lambda: ev)
    assert ortak_baglanti() is ilk
    ortak_baglantiyi_kapat()
    assert ortak_baglanti(_sim_ayarlar(), ev_olusturucu=lambda: ev) is not ilk
