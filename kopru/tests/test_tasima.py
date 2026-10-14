"""
test_tasima.py — SeriTasima ve port bulmanın donanımsız testleri.

Gerçek COM portu olmadan SeriTasima'yı nasıl test ederiz? pyserial'in
serial.Serial sınıfını test süresince SAHTESİYLE değiştiririz. pytest'in
"monkeypatch" fixture'ı bunu yapar ve test bitince her şeyi eski hâline getirir.

İki sahte kullanıyoruz:
  * ParcaliSeri: readline() önceden verilmiş parçaları döndürür (yarım satır testi).
  * SimliSeri: arkasında bir SimNano/SimUno olan "port". Böylece Ev'i gerçek
    SeriTasima koduyla, uçtan uca deneyebiliyoruz.
"""

import time

import pytest
import serial

from akilli_ev import Ev, tasima
from akilli_ev.hatalar import BaglantiKoptu, BaglantiYok
from akilli_ev.simulator import Saat, SimNano, SimUno


# =============================================================================
# Sahte seri port sınıfları
# =============================================================================
class ParcaliSeri:
    """readline() her çağrıldığında listedeki sıradaki parçayı döndürür."""

    parcalar = []

    def __init__(self, port, baudrate, timeout, write_timeout):
        self.parcalar = list(ParcaliSeri.parcalar)
        self.yazilanlar = []

    def readline(self):
        if not self.parcalar:
            return b""
        parca = self.parcalar.pop(0)
        if isinstance(parca, Exception):
            raise parca
        return parca

    def write(self, veri):
        self.yazilanlar.append(veri)
        return len(veri)

    def close(self):
        pass


class SimliSeri:
    """Arkasında simülatör olan sahte port. kartlar: port adı -> SimNano/SimUno."""

    kartlar = {}
    acilanlar = []

    def __init__(self, port, baudrate, timeout, write_timeout):
        SimliSeri.acilanlar.append(port)
        if port not in SimliSeri.kartlar:
            raise serial.SerialException(f"{port} yok")
        assert baudrate == 115200
        self.sim = SimliSeri.kartlar[port]
        self.timeout = timeout
        # Gerçek Arduino gibi: port açılınca kart resetlenir ve hello der.
        self.sim.cikisi_temizle()
        self.sim.yeniden_baslat()

    def readline(self):
        self.sim.guncelle()
        satir = self.sim.cikis_satiri_al(self.timeout)
        if satir is None:
            return b""
        return satir

    def write(self, veri):
        self.sim.satir_al(veri)
        return len(veri)

    def close(self):
        pass


class SahtePort:
    """list_ports.comports()'un döndürdüğü nesnelerin sahtesi."""

    def __init__(self, device, description):
        self.device = device
        self.description = description


@pytest.fixture
def simli_portlar(monkeypatch):
    saat = Saat(gercek=False)
    SimliSeri.kartlar = {"COM5": SimNano(saat), "COM7": SimUno(saat)}
    SimliSeri.acilanlar = []
    monkeypatch.setattr(tasima.serial, "Serial", SimliSeri)
    return SimliSeri.kartlar


# =============================================================================
# SeriTasima
# =============================================================================
def test_yarim_satirlar_birlestirilir(monkeypatch):
    ParcaliSeri.parcalar = [b'{"type":"hel', b"", b'lo","node":"B"}\n', b"ikinci\n"]
    monkeypatch.setattr(tasima.serial, "Serial", ParcaliSeri)
    t = tasima.SeriTasima("COM9")
    t.ac()
    assert t.satir_oku() is None                       # yarım satır: henüz None
    assert t.satir_oku() is None                       # hiçbir şey gelmedi
    assert t.satir_oku() == b'{"type":"hello","node":"B"}\n'
    assert t.satir_oku() == b"ikinci\n"


def test_okuma_hatasi_baglanti_koptu_olur(monkeypatch):
    ParcaliSeri.parcalar = [serial.SerialException("ClearCommError failed")]
    monkeypatch.setattr(tasima.serial, "Serial", ParcaliSeri)
    t = tasima.SeriTasima("COM9")
    t.ac()
    with pytest.raises(BaglantiKoptu):
        t.satir_oku()


def test_acilmamis_porta_yazmak_hata():
    t = tasima.SeriTasima("COM9")
    with pytest.raises(BaglantiKoptu):
        t.yaz(b"x\n")
    with pytest.raises(BaglantiKoptu):
        t.satir_oku()


def test_olmayan_port_acilamaz(simli_portlar):
    with pytest.raises(BaglantiKoptu):
        tasima.SeriTasima("COM42").ac()


# =============================================================================
# Port bulma
# =============================================================================
def test_kartlari_bul_bluetoothu_atlar(simli_portlar, monkeypatch):
    portlar = [
        SahtePort("COM3", "Standard Serial over Bluetooth link (COM3)"),
        SahtePort("COM5", "USB-SERIAL CH340 (COM5)"),
        SahtePort("COM7", "Arduino Uno (COM7)"),
    ]
    monkeypatch.setattr(tasima.list_ports, "comports", lambda: portlar)
    bulunan = tasima.kartlari_bul(bekleme=1.0)
    assert bulunan == {"A": "COM7", "B": "COM5"}
    assert "COM3" not in SimliSeri.acilanlar


def test_hello_yoksa_status_ile_bulur(simli_portlar, monkeypatch):
    # Bu "kart" port açılınca resetlenmiyor: hello gelmiyor.
    asil_init = SimliSeri.__init__

    def hellosuz_init(self, port, baudrate, timeout, write_timeout):
        asil_init(self, port, baudrate, timeout, write_timeout)
        self.sim.cikisi_temizle()

    monkeypatch.setattr(SimliSeri, "__init__", hellosuz_init)
    baslangic = time.monotonic()
    assert tasima.portu_yokla("COM5", bekleme=0.2) == "B"
    assert time.monotonic() - baslangic < 2.0


# =============================================================================
# Ev.seri_porttan (gerçek SeriTasima kodu + sahte port)
# =============================================================================
def test_ev_ortam_degiskenindeki_portlarla(simli_portlar, monkeypatch):
    monkeypatch.setenv("AKILLI_EV_NANO_PORT", "COM5")
    monkeypatch.setenv("AKILLI_EV_UNO_PORT", "COM7")

    def aramamali(*argumanlar, **ayarlar):
        raise AssertionError("portlar verildigi halde arama yapildi")

    monkeypatch.setattr("akilli_ev.ev.kartlari_bul", aramamali)
    ev = Ev.seri_porttan(komut_zaman_asimi=0.3)
    try:
        ev.isik_ayarla(seviye=55)
        ev.guvenlik_modu(True)
        assert simli_portlar["COM5"].isik == 55
        assert simli_portlar["COM7"].armed is True
        assert ev.durum()["nano"]["port"] == "COM5"
    finally:
        ev.kapat()


def test_ev_argumanla_verilen_port_onceliklidir(simli_portlar, monkeypatch):
    monkeypatch.setenv("AKILLI_EV_NANO_PORT", "COM99")   # yanlış; argüman bunu ezmeli
    monkeypatch.setattr("akilli_ev.ev.kartlari_bul", lambda **ayarlar: {})
    ev = Ev.seri_porttan(nano_port="COM5", uno_port="COM7")
    try:
        assert ev.nano.tasima.ad == "COM5"
        assert ev.nano.bagli and ev.uno.bagli
    finally:
        ev.kapat()


def test_hic_kart_yoksa_baglanti_yok(monkeypatch):
    monkeypatch.delenv("AKILLI_EV_NANO_PORT", raising=False)
    monkeypatch.delenv("AKILLI_EV_UNO_PORT", raising=False)
    monkeypatch.setattr("akilli_ev.ev.kartlari_bul", lambda **ayarlar: {})
    with pytest.raises(BaglantiYok):
        Ev.seri_porttan()
