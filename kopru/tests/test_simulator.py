"""
test_simulator.py — Sahte kartların PROTOKOL.md'ye uyduğunu doğrudan (köprüsüz) test eder.

Burada thread yok: komutu sim.komut_isle() ile veriyoruz, çıkan mesajları
hemen alıyoruz; zamanı saat.ilerlet() + sim.guncelle() ile ilerletiyoruz.
Bu yüzden testler tamamen belirlenimlidir (her çalıştırmada aynı sonuç).
"""

import pytest

from akilli_ev.simulator import (ALARM_BITIS_SN, ALKIS_BEKLEME_SN, DHT_OKUMA_ARALIGI_SN,
                                 ISINMA_SN, MESAFE_OLCUM_ARALIGI_SN, PERDE_TAM_SURE_SN,
                                 SUSTURMA_SN, UNO_ACILIS_MESGUL_SN, UNO_ALIM_TAMPONU_BAYT,
                                 Saat, SimNano, SimUno)
from yardimcilar import olaylari_suz

# Bir DHT okumasının kesinlikle yapılması için ilerletilecek süre. Okumalar
# 2 sn'de bir; 0,1 sn pay, adımların (0,05 sn) yuvarlama farkını da karşılar.
BIR_DHT_OKUMASI = DHT_OKUMA_ARALIGI_SN + 0.1


@pytest.fixture
def saat():
    return Saat(gercek=False)


@pytest.fixture
def nano(saat):
    sim = SimNano(saat)
    sim.cikanlari_al()       # açılıştaki hello'yu temizle
    return sim


@pytest.fixture
def uno(saat):
    sim = SimUno(saat)
    sim.cikanlari_al()
    return sim


def ilerlet(saat, sim, saniye):
    """Zamanı ilerletir, kartın bu süreyi işlemesini sağlar, çıkan mesajları döndürür."""
    saat.ilerlet(saniye)
    sim.guncelle()
    return sim.cikanlari_al()


def durum_sor(sim):
    """Bekleyen çıktıları temizler, status gönderir ve gelen state mesajını döndürür."""
    sim.cikanlari_al()
    mesajlar = sim.komut_isle({"id": 99, "cmd": "status"})
    assert mesajlar[0] == {"type": "ack", "id": 99, "ok": True}
    return mesajlar[1]


@pytest.fixture
def isinmis_uno(saat, uno):
    ilerlet(saat, uno, ISINMA_SN + 1)
    return uno


# =============================================================================
# Ortak davranış: hello, ack, hata kodları
# =============================================================================
def test_hello(saat):
    sim = SimNano(saat)
    mesajlar = sim.cikanlari_al()
    assert mesajlar[0]["type"] == "hello"
    assert mesajlar[0]["node"] == "B"
    assert mesajlar[0]["proto"] == 1
    assert SimUno(saat).cikanlari_al()[0]["node"] == "A"


def test_yeniden_baslat_hello_gonderir(nano):
    nano.yeniden_baslat()
    assert nano.cikanlari_al()[0]["type"] == "hello"


def test_ping_sadece_ack(nano):
    mesajlar = nano.komut_isle({"id": 9, "cmd": "ping"})
    assert mesajlar == [{"type": "ack", "id": 9, "ok": True}]


def test_status_ack_sonra_state(nano):
    mesajlar = nano.komut_isle({"id": 3, "cmd": "status"})
    assert mesajlar[0] == {"type": "ack", "id": 3, "ok": True}
    assert mesajlar[1]["type"] == "state"
    assert mesajlar[1]["node"] == "B"


def test_id_yoksa_sifir(nano):
    assert nano.komut_isle({"cmd": "ping"})[0]["id"] == 0


def test_gecersiz_id_sifir_sayilir(nano):
    assert nano.komut_isle({"id": "abc", "cmd": "ping"})[0]["id"] == 0
    assert nano.komut_isle({"id": 70000, "cmd": "ping"})[0]["id"] == 0


def test_parse_hatasi(nano):
    nano.satir_al(b"bu json degil\n")
    assert nano.cikanlari_al() == [{"type": "ack", "id": 0, "ok": False, "err": "parse"}]
    nano.satir_al(b"[1,2]\n")
    assert nano.cikanlari_al()[0]["err"] == "parse"


def test_too_long(nano):
    nano.satir_al(b'{"cmd":"ping","x":"' + b"a" * 200 + b'"}\n')
    assert nano.cikanlari_al() == [{"type": "ack", "id": 0, "ok": False, "err": "too_long"}]
    # Sonraki satır normal işlenmeli
    assert nano.komut_isle({"id": 2, "cmd": "ping"})[0]["ok"] is True


def test_too_long_parca_parca_gelirse(nano):
    # Uzun satır birkaç parçada (\n'siz) gelse de "too_long" olmalı.
    for _ in range(5):
        nano.satir_al(b"a" * 50)
    nano.satir_al(b"\n")
    assert nano.cikanlari_al()[0]["err"] == "too_long"


def test_no_cmd(nano):
    assert nano.komut_isle({"id": 4})[0]["err"] == "no_cmd"
    assert nano.komut_isle({"id": 4, "cmd": 5})[0]["err"] == "no_cmd"


def test_unknown_cmd(nano, uno):
    assert nano.komut_isle({"id": 1, "cmd": "arm", "on": True})[0]["err"] == "unknown_cmd"
    assert uno.komut_isle({"id": 1, "cmd": "light", "level": 5})[0]["err"] == "unknown_cmd"
    assert nano.komut_isle({"id": 1, "cmd": "dans"})[0]["err"] == "unknown_cmd"


@pytest.mark.parametrize("komut", [
    {"id": 1, "cmd": "light"},
    {"id": 1, "cmd": "light", "level": 101},
    {"id": 1, "cmd": "light", "level": 50.5},
    {"id": 1, "cmd": "light", "on": 1},
    {"id": 1, "cmd": "rgb", "r": 1, "g": 2},
    {"id": 1, "cmd": "fan", "speed": True},
    {"id": 1, "cmd": "curtain", "pos": -5},
    {"id": 1, "cmd": "relay"},
])
def test_bad_arg_nano(nano, komut):
    mesajlar = nano.komut_isle(komut)
    assert mesajlar == [{"type": "ack", "id": 1, "ok": False, "err": "bad_arg"}]


def test_bilinmeyen_alan_yok_sayilir(nano):
    mesajlar = nano.komut_isle({"id": 1, "cmd": "light", "level": 20, "room": "salon", "xyz": 1})
    assert mesajlar[0]["ok"] is True
    assert nano.isik == 20


def test_null_alan_yok_sayilir(nano):
    # ArduinoJson gibi: null değerli alan "hiç yok" sayılır.
    mesajlar = nano.komut_isle({"id": 1, "cmd": "light", "level": None, "on": True})
    assert mesajlar[0]["ok"] is True
    assert nano.isik == 100


def test_crlf_kabul_edilir(nano):
    nano.satir_al(b'{"id":5,"cmd":"ping"}\r\n')
    assert nano.cikanlari_al()[0] == {"type": "ack", "id": 5, "ok": True}


def test_birden_cok_satir_tek_seferde(nano):
    nano.satir_al(b'{"id":1,"cmd":"ping"}\n{"id":2,"cmd":"ping"}\n')
    idler = [m["id"] for m in nano.cikanlari_al()]
    assert idler == [1, 2]


def test_bos_satir_yok_sayilir(nano):
    nano.satir_al(b"\n\r\n")
    assert nano.cikanlari_al() == []


def test_yalniz_bosluk_satiri_parse_hatasi(nano):
    # Firmware gibi: "   " boş satır DEĞİLDİR; JSON olarak çözülemez -> parse.
    nano.satir_al(b"   \n")
    assert nano.cikanlari_al() == [{"type": "ack", "id": 0, "ok": False, "err": "parse"}]


def test_satir_ortasindaki_cr_atilir(nano):
    # Firmware '\r'yi satırın neresinde olursa olsun yok sayar.
    nano.satir_al(b'{"id":5,\r"cmd":"ping"}\r\n')
    assert nano.cikanlari_al() == [{"type": "ack", "id": 5, "ok": True}]


def test_cr_160_bayt_sinirina_sayilmaz(nano):
    # Tam 160 baytlık geçerli bir satır, ardından '\r', '\n' ise AYRI bir
    # yazmada geliyor. Firmware '\r'yi saymadığı için satır geçerlidir.
    bas = b'{"id":7,"cmd":"ping","x":"'
    son = b'"}'
    satir = bas + b"a" * (160 - len(bas) - len(son)) + son
    assert len(satir) == 160
    nano.satir_al(satir + b"\r")
    nano.satir_al(b"\n")
    assert nano.cikanlari_al() == [{"type": "ack", "id": 7, "ok": True}]
    # 161 bayt ise "too_long"
    nano.satir_al(satir + b"b\n")
    assert nano.cikanlari_al()[0]["err"] == "too_long"


# =============================================================================
# NANO
# =============================================================================
def test_isik_kurallari(nano):
    # İlk açılışta on:true -> 100
    nano.komut_isle({"id": 1, "cmd": "light", "on": True})
    assert nano.isik == 100
    nano.komut_isle({"id": 2, "cmd": "light", "level": 30})
    assert nano.isik == 30
    nano.komut_isle({"id": 3, "cmd": "light", "on": False})
    assert nano.isik == 0
    # on:true -> son sıfır olmayan parlaklık (30)
    nano.komut_isle({"id": 4, "cmd": "light", "on": True})
    assert nano.isik == 30
    # level varsa on'a bakılmaz
    nano.komut_isle({"id": 5, "cmd": "light", "level": 0, "on": True})
    assert nano.isik == 0


def test_light_level_varsa_hatali_on_bile_onemsiz(nano):
    # NANO firmware'i "level" geçerliyse "on"u hiç okumaz; "on":5 bile sorun olmaz.
    mesajlar = nano.komut_isle({"id": 1, "cmd": "light", "level": 50, "on": 5})
    assert mesajlar[0] == {"type": "ack", "id": 1, "ok": True}
    assert mesajlar[1]["light"] == 50
    # "level" yoksa "on" doğrulanır.
    assert nano.komut_isle({"id": 2, "cmd": "light", "on": 5})[0]["err"] == "bad_arg"


def test_komut_sonrasi_state_icerigi(nano):
    mesajlar = nano.komut_isle({"id": 7, "cmd": "rgb", "r": 255, "g": 120, "b": 0})
    assert mesajlar[0]["ok"] is True
    durum = mesajlar[1]
    assert durum["rgb"] == [255, 120, 0]
    for anahtar in ("light", "rgb", "fan", "curtain", "curtain_target", "relay", "touch", "pot"):
        assert anahtar in durum


def test_fan_role_hepsini_kapat_perdeye_dokunmaz(saat, nano):
    nano.komut_isle({"id": 1, "cmd": "light", "level": 70})
    nano.komut_isle({"id": 2, "cmd": "rgb", "r": 1, "g": 2, "b": 3})
    nano.komut_isle({"id": 3, "cmd": "fan", "speed": 60})
    nano.komut_isle({"id": 4, "cmd": "relay", "on": True})
    nano.komut_isle({"id": 5, "cmd": "curtain", "pos": 100})
    ilerlet(saat, nano, PERDE_TAM_SURE_SN + 1)
    assert (nano.fan, nano.role, nano.perde_konum) == (60, True, 100)
    nano.komut_isle({"id": 6, "cmd": "all_off"})
    assert (nano.isik, nano.rgb, nano.fan, nano.role) == (0, [0, 0, 0], 0, False)
    assert nano.perde_konum == 100
    assert nano.perde_hedef == 100


def test_perde_zamanla_ilerler(saat, nano):
    mesajlar = nano.komut_isle({"id": 1, "cmd": "curtain", "pos": 100})
    assert mesajlar[0]["ok"] is True          # ack hemen döner
    assert mesajlar[1]["curtain"] == 0
    assert mesajlar[1]["curtain_target"] == 100

    cikanlar = ilerlet(saat, nano, PERDE_TAM_SURE_SN / 2)
    assert 45 <= nano.perde_konum <= 55        # yarı yolda
    assert olaylari_suz(cikanlar, "curtain_done") == []

    cikanlar = ilerlet(saat, nano, PERDE_TAM_SURE_SN)
    assert olaylari_suz(cikanlar, "curtain_done") == [
        {"type": "event", "name": "curtain_done", "pos": 100}]
    # Bir kez gönderilir
    assert olaylari_suz(ilerlet(saat, nano, 5), "curtain_done") == []


def test_perde_hareket_sirasinda_yeni_hedef(saat, nano):
    nano.komut_isle({"id": 1, "cmd": "curtain", "pos": 100})
    ilerlet(saat, nano, 1.0)
    nano.komut_isle({"id": 2, "cmd": "curtain", "pos": 0})
    cikanlar = ilerlet(saat, nano, PERDE_TAM_SURE_SN)
    # Yalnızca son hedef için tek bir curtain_done
    assert olaylari_suz(cikanlar, "curtain_done") == [
        {"type": "event", "name": "curtain_done", "pos": 0}]


def test_perde_zaten_hedefteyse_hemen_done(saat, nano):
    nano.komut_isle({"id": 1, "cmd": "curtain", "pos": 0})
    cikanlar = ilerlet(saat, nano, 0)
    assert olaylari_suz(cikanlar, "curtain_done") == [
        {"type": "event", "name": "curtain_done", "pos": 0}]


def test_curtain_zero(saat, nano):
    nano.komut_isle({"id": 1, "cmd": "curtain", "pos": 100})
    ilerlet(saat, nano, 1.0)
    nano.komut_isle({"id": 2, "cmd": "curtain_zero"})
    assert nano.perde_konum == 0
    assert nano.perde_hedef == 0
    # Hareket iptal: curtain_done gelmez
    assert olaylari_suz(ilerlet(saat, nano, 10), "curtain_done") == []


def test_butonlar_ve_dokunmatik(nano):
    nano.buton_bas("mode")
    nano.buton_bas("silence")
    nano.dokun()
    olaylar = olaylari_suz(nano.cikanlari_al())
    assert olaylar == [
        {"type": "event", "name": "button", "which": "mode"},
        {"type": "event", "name": "button", "which": "silence"},
        {"type": "event", "name": "touch", "on": True},
        {"type": "event", "name": "touch", "on": False},
    ]


def test_pot_esigi_ve_hiz_siniri(saat, nano):
    baslangic = nano.pot
    nano.pot_ayarla(baslangic + 2)              # 2 fark: olay yok
    assert olaylari_suz(nano.cikanlari_al(), "pot") == []
    nano.pot_ayarla(baslangic + 3)              # 3 fark: olay
    assert olaylari_suz(nano.cikanlari_al(), "pot") == [
        {"type": "event", "name": "pot", "value": baslangic + 3}]
    nano.pot_ayarla(baslangic + 10)             # 150 ms dolmadan: henüz olay yok
    assert olaylari_suz(nano.cikanlari_al(), "pot") == []
    cikanlar = ilerlet(saat, nano, 0.2)         # süre doldu: olay gelir
    assert olaylari_suz(cikanlar, "pot") == [
        {"type": "event", "name": "pot", "value": baslangic + 10}]


def test_nano_periyodik_state_gondermez(saat, nano):
    cikanlar = ilerlet(saat, nano, 10)
    assert [m for m in cikanlar if m["type"] == "state"] == []


# =============================================================================
# UNO
# =============================================================================
def test_uno_periyodik_state(saat, uno):
    cikanlar = ilerlet(saat, uno, 2.05)
    durumlar = [m for m in cikanlar if m["type"] == "state"]
    assert len(durumlar) == 1
    beklenen = {"temp", "hum", "motion", "door_open", "dist_cm", "gas", "water", "light",
                "sound", "armed", "alarms", "silenced", "siren", "lock_open", "warming"}
    assert beklenen <= set(durumlar[0])   # <= : alt küme mi
    assert durumlar[0]["warming"] is True
    assert isinstance(durumlar[0]["temp"], float)


def test_isinma_gaz_alarmini_ve_hareketi_bastirir(saat, uno):
    uno.gaz_ayarla(900)
    uno.hareket_ayarla(True)
    cikanlar = ilerlet(saat, uno, ISINMA_SN - 1)
    assert olaylari_suz(cikanlar, "alarm") == []
    assert olaylari_suz(cikanlar, "motion") == []
    assert uno.listelenen_alarmlar() == []
    assert durum_sor(uno)["motion"] is False      # ısınmada PIR'a güvenilmez
    # Isınma bitince alarm ve hareket olayı gelir
    cikanlar = ilerlet(saat, uno, 2)
    assert {"type": "event", "name": "alarm", "kind": "gas", "on": True} in cikanlar
    assert {"type": "event", "name": "motion", "on": True} in cikanlar
    assert durum_sor(uno)["warming"] is False


def test_su_alarmi_isinmadan_etkilenmez(uno):
    uno.su_ayarla(800)
    assert {"type": "event", "name": "alarm", "kind": "water", "on": True} in uno.cikanlari_al()
    assert uno.buzzer_durumu() == "alarm_yavas"     # su: 600/600 ms


def test_gaz_alarm_akisi_susturma_ve_tekrar_otme(saat, isinmis_uno):
    uno = isinmis_uno
    uno.cikanlari_al()
    uno.gaz_ayarla(700)
    assert olaylari_suz(uno.cikanlari_al(), "alarm") == [
        {"type": "event", "name": "alarm", "kind": "gas", "on": True}]
    assert uno.buzzer_durumu() == "alarm_hizli"
    assert uno.lcd_ekrani()[0] == "!! GAZ KACAGI !!"

    mesajlar = uno.komut_isle({"id": 5, "cmd": "silence"})
    assert mesajlar[0]["ok"] is True
    assert mesajlar[1]["silenced"] is True
    assert mesajlar[1]["alarms"] == ["gas"]
    assert uno.buzzer_durumu() == "kapali"

    # Susturma süresi dolmadan sessiz
    ilerlet(saat, uno, SUSTURMA_SN - 10)
    assert uno.buzzer_durumu() == "kapali"
    # Süre doldu, gaz hâlâ var -> yeniden öter
    ilerlet(saat, uno, 11)
    assert uno.susturuldu is False
    assert uno.buzzer_durumu() == "alarm_hizli"


def test_gaz_histerezis_ve_5_sn_bitis(saat, isinmis_uno):
    uno = isinmis_uno
    uno.gaz_ayarla(700)
    uno.cikanlari_al()
    # Eşik 400. 360, "eşik - 50" (350) üstünde: alarm bitmemeli.
    uno.gaz_ayarla(360)
    assert olaylari_suz(ilerlet(saat, uno, 30), "alarm") == []
    assert uno.listelenen_alarmlar() == ["gas"]
    # 340 < 350: bitiş sayacı başlar; 4,9 sn'de hâlâ aktif
    uno.gaz_ayarla(340)
    assert olaylari_suz(ilerlet(saat, uno, ALARM_BITIS_SN - 0.1), "alarm") == []
    # 5 sn dolunca biter
    assert olaylari_suz(ilerlet(saat, uno, 0.2), "alarm") == [
        {"type": "event", "name": "alarm", "kind": "gas", "on": False}]
    assert uno.listelenen_alarmlar() == []
    assert uno.buzzer_durumu() == "kapali"


def test_bitis_sayaci_kesintide_sifirlanir(saat, isinmis_uno):
    uno = isinmis_uno
    uno.gaz_ayarla(700)
    uno.gaz_ayarla(340)
    ilerlet(saat, uno, 3)
    uno.gaz_ayarla(380)          # histerezis bölgesi: bitiş koşulu bozuldu
    ilerlet(saat, uno, 1)
    uno.gaz_ayarla(340)
    ilerlet(saat, uno, 3)        # toplamda 6 sn düşük ama kesintili
    assert uno.listelenen_alarmlar() == ["gas"]
    ilerlet(saat, uno, 2.1)      # kesintisiz 5 sn doldu
    assert uno.listelenen_alarmlar() == []


def test_yeni_tur_susturmayi_iptal_eder(saat, isinmis_uno):
    uno = isinmis_uno
    uno.gaz_ayarla(700)
    uno.komut_isle({"id": 1, "cmd": "silence"})
    assert uno.susturuldu is True
    uno.su_ayarla(800)           # yeni tür: su
    assert {"type": "event", "name": "alarm", "kind": "water", "on": True} in uno.cikanlari_al()
    assert uno.susturuldu is False
    assert uno.buzzer_durumu() == "alarm_hizli"   # gaz da listede, hızlı ritim


def test_biten_ve_yeniden_baslayan_alarm_susturmayi_iptal_eder(saat, isinmis_uno):
    # UNO firmware'i, bitip yeniden başlayan aynı türü de "yeni" sayar.
    uno = isinmis_uno
    uno.gaz_ayarla(700)
    uno.komut_isle({"id": 1, "cmd": "silence"})
    uno.gaz_ayarla(100)
    ilerlet(saat, uno, ALARM_BITIS_SN + 1)        # gaz alarmı bitti
    assert uno.susturuldu is True                 # 5 dk henüz dolmadı
    uno.gaz_ayarla(700)                           # tekrar başladı
    assert uno.listelenen_alarmlar() == ["gas"]
    assert uno.susturuldu is False
    assert uno.buzzer_durumu() == "alarm_hizli"


def test_alarm_yokken_sustur(uno):
    uno.komut_isle({"id": 1, "cmd": "siren", "on": True})
    assert uno.buzzer_durumu() == "siren"
    mesajlar = uno.komut_isle({"id": 2, "cmd": "silence"})
    assert mesajlar[1]["siren"] is False
    assert mesajlar[1]["silenced"] is True        # firmware gibi koşulsuz
    assert uno.buzzer_durumu() == "kapali"
    uno.su_ayarla(800)                            # yeni alarm susturmayı iptal eder
    assert uno.susturuldu is False
    assert uno.buzzer_durumu() == "alarm_yavas"


def test_yangin_onceligi(saat, isinmis_uno):
    uno = isinmis_uno
    uno.cikanlari_al()
    uno.sicaklik_ayarla(46)       # fire_temp 45
    # Kart DHT11'i 2 sn'de bir okur; yeni sıcaklığı "görmesi" için bir okuma bekle.
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    uno.gaz_ayarla(700)
    alarmlar = olaylari_suz(uno.cikanlari_al(), "alarm")
    assert alarmlar == [            # firmware sırası: önce yangın, sonra gaz
        {"type": "event", "name": "alarm", "kind": "fire", "on": True},
        {"type": "event", "name": "alarm", "kind": "gas", "on": True},
    ]
    assert uno.listelenen_alarmlar() == ["fire"]   # gaz ayrıca listelenmez
    assert uno.lcd_ekrani() == ("!! YANGIN !!", "Gaz:700  46.0C")
    assert uno.buzzer_durumu() == "alarm_hizli"
    # Sıcaklık düştü: kart bunu bir sonraki DHT okumasında (en geç 2 sn) görür,
    # yangın koşulu 5 sn daha sağlanmayınca yangın biter, gaz kalır.
    uno.sicaklik_ayarla(30)
    cikanlar = ilerlet(saat, uno, DHT_OKUMA_ARALIGI_SN + ALARM_BITIS_SN + 0.1)
    assert olaylari_suz(cikanlar, "alarm") == [
        {"type": "event", "name": "alarm", "kind": "fire", "on": False}]
    assert uno.listelenen_alarmlar() == ["gas"]


def test_dht_ilk_okumaya_kadar_null(saat, uno):
    # Firmware gibi: açılışta henüz okuma yok -> null; ilk okuma 2. saniyede.
    assert durum_sor(uno)["temp"] is None
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    durum = durum_sor(uno)
    assert durum["temp"] == 24.0 and durum["hum"] == 45


def test_dht_arizasi_uc_hatali_okumadan_sonra_null(saat, isinmis_uno):
    uno = isinmis_uno
    assert durum_sor(uno)["temp"] == 24.0
    uno.dht_arizasi_ayarla(True)
    uno.sicaklik_ayarla(49)          # oda ısındı ama sensör artık okunamıyor
    # 2,1 sn içinde 1 veya 2 hatalı okuma olur (3'ten az): kart SON İYİ
    # değeri (24.0) korur, null göndermez.
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    assert durum_sor(uno)["temp"] == 24.0
    # Yangın kararı da bu eski değeri kullanır: 24 < 45, yalnızca gaz alarmı.
    uno.gaz_ayarla(700)
    assert uno.listelenen_alarmlar() == ["gas"]
    # En az 3 hatalı okuma: artık null; sıcaklık bilinmediği için yangın da yok.
    ilerlet(saat, uno, 3 * DHT_OKUMA_ARALIGI_SN + 0.5)
    durum = durum_sor(uno)
    assert durum["temp"] is None and durum["hum"] is None
    assert uno.listelenen_alarmlar() == ["gas"]
    # Sensör düzelince ilk başarılı okumada değer geri gelir.
    uno.dht_arizasi_ayarla(False)
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    assert durum_sor(uno)["temp"] == 49.0


def test_dht11_50_dereceyi_gecemez(saat, uno):
    uno.sicaklik_ayarla(80)
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    assert durum_sor(uno)["temp"] == 50.0


def test_siren_ve_alarm_onceligi(uno):
    uno.komut_isle({"id": 1, "cmd": "siren", "on": True})
    assert uno.buzzer_durumu() == "siren"
    uno.su_ayarla(800)
    assert uno.buzzer_durumu() == "alarm_yavas"   # acil durum ritmi sirenden öncelikli
    uno.komut_isle({"id": 2, "cmd": "silence"})
    assert uno.siren is False
    uno.komut_isle({"id": 3, "cmd": "siren", "on": True})
    assert uno.buzzer_durumu() == "siren"          # alarm susturuldu, siren sürekli


def test_yaklasma_histerezis(saat, uno):
    olcum = MESAFE_OLCUM_ARALIGI_SN + 0.01        # bir ölçüm aralığından biraz uzun
    uno.komut_isle({"id": 1, "cmd": "config", "approach_cm": 50})
    uno.cikanlari_al()
    uno.mesafe_ayarla(30)                         # eşik 50
    assert olaylari_suz(ilerlet(saat, uno, olcum), "approach") == []   # 1 ölçüm: olay yok
    assert olaylari_suz(ilerlet(saat, uno, olcum), "approach") == [    # 2. ölçüm: olay
        {"type": "event", "name": "approach", "dist_cm": 30}]
    assert olaylari_suz(ilerlet(saat, uno, 2), "approach") == []       # tekrar yok
    uno.mesafe_ayarla(60)               # 60 <= 50 + 15: hâlâ "yakında" sayılır
    ilerlet(saat, uno, 1)
    uno.mesafe_ayarla(20)
    assert olaylari_suz(ilerlet(saat, uno, 1), "approach") == []
    uno.mesafe_ayarla(70)               # 70 > 65: uzaklaştı
    ilerlet(saat, uno, 1)
    uno.mesafe_ayarla(25)
    assert olaylari_suz(ilerlet(saat, uno, 1), "approach") == [
        {"type": "event", "name": "approach", "dist_cm": 25}]


def test_yaklasma_tek_olcum_yetmez(saat, uno):
    olcum = MESAFE_OLCUM_ARALIGI_SN + 0.01
    uno.mesafe_ayarla(10)               # varsayılan eşik 30
    ilerlet(saat, uno, olcum)           # 1 ölçüm
    uno.mesafe_ayarla(150)              # sayaç sıfırlanır
    ilerlet(saat, uno, olcum)
    uno.mesafe_ayarla(10)
    assert olaylari_suz(ilerlet(saat, uno, olcum), "approach") == []


def test_yankisiz_olcum_uzaklasma_sayilir(saat, uno):
    olcum = MESAFE_OLCUM_ARALIGI_SN + 0.01
    uno.mesafe_ayarla(10)
    ilerlet(saat, uno, olcum * 2)       # approach gönderildi
    uno.mesafe_ayarla(None)             # yankı yok (önünde kimse yok)
    ilerlet(saat, uno, olcum)
    assert durum_sor(uno)["dist_cm"] is None
    uno.mesafe_ayarla(10)
    assert olaylari_suz(ilerlet(saat, uno, olcum * 2), "approach") == [
        {"type": "event", "name": "approach", "dist_cm": 10}]


def test_intrusion_yalniz_armed(saat, isinmis_uno):
    uno = isinmis_uno
    uno.cikanlari_al()
    uno.hareket_ayarla(True)
    uno.kapi_ayarla(True)
    olaylar = olaylari_suz(uno.cikanlari_al())
    assert olaylari_suz(olaylar, "intrusion") == []
    assert {"type": "event", "name": "motion", "on": True} in olaylar
    assert {"type": "event", "name": "door", "open": True} in olaylar

    uno.hareket_ayarla(False)
    uno.kapi_ayarla(False)
    uno.komut_isle({"id": 1, "cmd": "arm", "on": True})
    uno.cikanlari_al()
    uno.hareket_ayarla(True)
    uno.kapi_ayarla(True)
    assert olaylari_suz(uno.cikanlari_al(), "intrusion") == [
        {"type": "event", "name": "intrusion", "src": "motion"},
        {"type": "event", "name": "intrusion", "src": "door"},
    ]


def test_isinmada_hareket_intrusion_uretmez_kapi_uretir(uno):
    uno.komut_isle({"id": 1, "cmd": "arm", "on": True})
    uno.hareket_ayarla(True)
    uno.kapi_ayarla(True)
    assert olaylari_suz(uno.cikanlari_al(), "intrusion") == [
        {"type": "event", "name": "intrusion", "src": "door"}]


def test_rfid_tekrar_engeli(saat, uno):
    uno.kart_okut("deadbeef")
    assert olaylari_suz(uno.cikanlari_al(), "rfid") == [
        {"type": "event", "name": "rfid", "uid": "DEADBEEF"}]
    saat.ilerlet(1)
    uno.kart_okut("DEADBEEF")             # 2 sn içinde: yok sayılır
    assert olaylari_suz(uno.cikanlari_al(), "rfid") == []
    uno.kart_okut("CAFE01")               # başka kart: gönderilir
    assert len(olaylari_suz(uno.cikanlari_al(), "rfid")) == 1
    saat.ilerlet(2.1)
    uno.kart_okut("DEADBEEF")             # süre doldu: tekrar gönderilir
    assert len(olaylari_suz(uno.cikanlari_al(), "rfid")) == 1


def test_tek_alkis(saat, uno):
    uno.cikanlari_al()
    uno.alkis()                           # tek ölçümlük ani ses
    assert len(olaylari_suz(uno.cikanlari_al(), "clap")) == 1
    assert olaylari_suz(ilerlet(saat, uno, 2), "clap") == []   # ses ortam seviyesine döndü
    uno.alkis()
    assert len(olaylari_suz(uno.cikanlari_al(), "clap")) == 1


def test_surekli_yuksek_ses_her_300_ms_alkis(saat, uno):
    uno.cikanlari_al()
    uno.ses_ayarla(700)                   # eşik 600; ses yüksek KALIYOR
    assert len(olaylari_suz(uno.cikanlari_al(), "clap")) == 1
    assert olaylari_suz(ilerlet(saat, uno, ALKIS_BEKLEME_SN / 2), "clap") == []
    assert len(olaylari_suz(ilerlet(saat, uno, ALKIS_BEKLEME_SN), "clap")) == 1
    uno.ses_ayarla(100)
    assert olaylari_suz(ilerlet(saat, uno, 2), "clap") == []


def test_ses_tepe_degeri_statete(saat, uno):
    uno.alkis(900)
    assert durum_sor(uno)["sound"] == 900   # son 2 sn'nin en yükseği


def test_config_esikleri_degistirir(isinmis_uno):
    uno = isinmis_uno
    mesajlar = uno.komut_isle({"id": 1, "cmd": "config", "gas": 800})
    assert mesajlar[0]["ok"] is True
    uno.gaz_ayarla(700)
    assert uno.listelenen_alarmlar() == []
    assert uno.esikler["gas"] == 800
    assert uno.komut_isle({"id": 2, "cmd": "config"})[0]["err"] == "bad_arg"
    assert uno.komut_isle({"id": 3, "cmd": "config", "fire_temp": 60})[0]["err"] == "bad_arg"


def test_yeniden_baslayinca_ayarlar_sifirlanir(uno):
    uno.komut_isle({"id": 1, "cmd": "arm", "on": True})
    uno.komut_isle({"id": 2, "cmd": "config", "gas": 800})
    uno.yeniden_baslat()
    assert uno.armed is False
    assert uno.esikler["gas"] == 400
    assert uno.isinmada_mi() is True


def test_lcd_komutu(saat, uno):
    mesajlar = uno.komut_isle({"id": 1, "cmd": "lcd", "l1": "12345678901234567890",
                               "l2": "b", "sec": 3})
    assert mesajlar == [{"type": "ack", "id": 1, "ok": True}]   # lcd sonrası state yok
    assert uno.lcd_ekrani() == ("1234567890123456", "b")       # 16 karaktere kesildi
    ilerlet(saat, uno, 3.1)
    assert uno.lcd_ekrani() != ("1234567890123456", "b")       # süre doldu


def test_lcd_komutu_bayt_bazli_temizlenir(uno):
    # Firmware gibi: yazdırılamayan her BAYT '?' olur. "ç" UTF-8'de 2 bayttır.
    uno.komut_isle({"id": 1, "cmd": "lcd", "l1": "çay\tx", "l2": ""})
    assert uno.lcd_ekrani() == ("??ay?x", "")


# ---------------------------------------------------------------- LCD ekranı
# Beklenen metinler uno-dugum-a/src/ekran.cpp'deki kalıplardan alındı.
def test_lcd_acilis_ve_durum_ekrani(saat, uno):
    assert uno.lcd_ekrani() == ("Akilli Ev", "Dugum A basladi")   # açılış yazısı
    ilerlet(saat, uno, BIR_DHT_OKUMASI)                            # t = 2,1 sn
    assert uno.lcd_ekrani() == ("Sic 24.0C Nem45%", "Isiniyor 58 sn")
    ilerlet(saat, uno, ISINMA_SN)                                  # ısınma bitti
    assert uno.lcd_ekrani() == ("Sic 24.0C Nem45%", "Kapi:Kapali ")
    uno.komut_isle({"id": 1, "cmd": "arm", "on": True})
    uno.kapi_ayarla(True)
    assert uno.lcd_ekrani()[1] == "Kapi:Acik   Koru"          # Koru = güvenlik modu açık
    uno.sicaklik_ayarla(5)
    ilerlet(saat, uno, BIR_DHT_OKUMASI)
    assert uno.lcd_ekrani()[0] == "Sic  5.0C Nem45%"          # dtostrf(…, 4, 1) gibi
    uno.dht_arizasi_ayarla(True)
    ilerlet(saat, uno, 3 * DHT_OKUMA_ARALIGI_SN + 0.5)
    assert uno.lcd_ekrani()[0] == "Sic --.-C Nem--%"


def test_lcd_alarm_ekrani_ve_susturma_dakikasi(saat, isinmis_uno):
    uno = isinmis_uno
    uno.gaz_ayarla(700)
    assert uno.lcd_ekrani() == ("!! GAZ KACAGI !!", "Gaz degeri: 700")
    uno.komut_isle({"id": 1, "cmd": "silence"})
    assert uno.lcd_ekrani() == ("!! GAZ KACAGI !!", "Susturuldu 5 dk")
    ilerlet(saat, uno, 61)          # 3 dk 59 sn kaldı -> yukarı yuvarlanır
    assert uno.lcd_ekrani() == ("!! GAZ KACAGI !!", "Susturuldu 4 dk")


def test_lcd_su_alarmi_ekrani(uno):
    uno.su_ayarla(800)              # su alarmı ısınmayı beklemez
    assert uno.lcd_ekrani() == ("!! SU BASKINI !!", "Su degeri: 800")


def test_lcd_kapaliysa_ekran_bos(saat):
    uno = SimUno(saat, lcd=False)
    uno.su_ayarla(800)
    assert uno.lcd_ekrani() == ("", "")


# ---------------------------------------------------------- açılış meşguliyeti
def test_uno_acilista_mesgulken_komutlar_tamponda_bekler(saat):
    uno = SimUno(saat, acilis_mesgul_sn=UNO_ACILIS_MESGUL_SN)
    # hello, meşguliyetten ÖNCE gönderilir (firmware'deki setup() sırası).
    assert uno.cikanlari_al()[0]["type"] == "hello"
    uno.satir_al(b'{"id":1,"cmd":"ping"}\n')
    assert uno.cikanlari_al() == []                 # kart setup() içinde: cevap yok
    assert uno.lcd_ekrani() == ("", "")             # LCD de henüz başlatılıyor
    cikanlar = ilerlet(saat, uno, UNO_ACILIS_MESGUL_SN + 0.01)
    assert cikanlar == [{"type": "ack", "id": 1, "ok": True}]   # loop() başladı: işlendi


def test_uno_mesgulken_alim_tamponu_tasarsa_baytlar_kaybolur(saat):
    uno = SimUno(saat, acilis_mesgul_sn=UNO_ACILIS_MESGUL_SN)
    uno.cikanlari_al()
    satir = b'{"id":1,"cmd":"ping"}\n'              # 22 bayt
    for _ in range(13):                             # 286 bayt > 256
        uno.satir_al(satir)
    cikanlar = ilerlet(saat, uno, UNO_ACILIS_MESGUL_SN + 0.01)
    # Tampona yalnızca 256 bayt sığdı: 11 tam satır (242 bayt) + yarım satır.
    assert len(cikanlar) == UNO_ALIM_TAMPONU_BAYT // len(satir) == 11


def test_saat_nan_ve_sonsuz_ile_ilerletilemez(saat):
    for deger in (float("nan"), float("inf"), -1):
        with pytest.raises(ValueError):
            saat.ilerlet(deger)
    assert saat.simdi() == 0.0


def test_lock(uno):
    mesajlar = uno.komut_isle({"id": 1, "cmd": "lock", "open": True})
    assert mesajlar[1]["lock_open"] is True


def test_kapali_ozellikler_disabled(saat):
    uno = SimUno(saat, servo=False, lcd=False)
    uno.cikanlari_al()
    assert uno.komut_isle({"id": 1, "cmd": "lock", "open": True})[0]["err"] == "disabled"
    assert uno.komut_isle({"id": 2, "cmd": "lcd", "l1": "a", "l2": "b"})[0]["err"] == "disabled"
    assert durum_sor(uno)["lock_open"] is None


def test_kayip_orani_belirlenimli(saat):
    # Aynı tohumla iki sim aynı satırları düşürmeli (testler tekrarlanabilir olsun).
    sonuclar = []
    for _ in range(2):
        sim = SimNano(saat, kayip_orani=0.5, rastgele_tohum=42)
        sim.cikanlari_al()
        cevaplar = []
        for i in range(1, 21):
            cevaplar.append(len(sim.komut_isle({"id": i, "cmd": "ping"})))
        sonuclar.append(cevaplar)
    assert sonuclar[0] == sonuclar[1]
    assert 0 in sonuclar[0]          # bazıları kayboldu
    assert 1 in sonuclar[0]          # bazıları ulaştı
