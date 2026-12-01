"""
test_termostat.py — termostat.py'nin testleri (donanımsız, sahte saatli simülatörle).

Ne deniyoruz?
  1) karar_ver(): histerezis bandı, bilinmeyen sıcaklık, hatalı parametreler.
  2) sicaklik_oku(): UNO yok / veri eski / sensör bozuk durumlarında None.
  3) Termostat: soğuk -> şerit MAVİ, sıcak -> KIRMIZI, hedefe yaklaşınca söner.
  4) Şerit çakışması: kullanıcının ışığına dokunmaz, kullanıcı değiştirirse bırakır.
  5) durdur(): uyarıyı söndürür; serit_uyarisi=False: şeride hiç dokunmaz.
"""

import pytest

from akilli_ev.hatalar import GecersizArguman
from akilli_ev.termostat import (SICAK_RENGI, SOGUK_RENGI, Termostat, karar_ver,
                                 sicaklik_oku)
from yardimcilar import bekle


def oda_sicakligi(ev, derece: float) -> None:
    """Simüle odayı ısıtır/soğutur ve ölçümün köprüye ulaşmasını bekler."""
    ev.simulasyon.uno.sicaklik_ayarla(derece)
    ev.simulasyon.zamani_ilerlet(2.5)
    assert bekle(lambda: sicaklik_oku(ev) == derece), f"{derece} °C köprüye ulaşmadı"


def serit_rgb(ev):
    return (ev.durum(tazele=True)["uno"]["durum"] or {}).get("rgb")


# --------------------------------------------------------------------------- karar_ver
@pytest.mark.parametrize("sicaklik, onceki, beklenen", [
    (21.5, (False, False), (True, False)),     # hedef - histerezis: soğuk başlar
    (21.0, (False, False), (True, False)),
    (21.7, (False, False), (False, False)),    # bant: önceki durum (kapalı) korunur
    (21.7, (True, False), (True, False)),      # bant: önceki durum (soğuk) korunur
    (22.0, (True, False), (False, False)),     # hedefe ulaştı: söner
    (22.5, (False, False), (False, False)),
    (22.5, (False, True), (False, True)),      # sıcak bandı: önceki durum korunur
    (23.0, (False, False), (False, True)),     # hedef + pay: sıcak başlar
    (25.0, (True, False), (False, True)),
])
def test_karar_ver_hedef_22(sicaklik, onceki, beklenen):
    assert karar_ver(sicaklik, 22.0, *onceki, 0.5, 1.0) == beklenen


@pytest.mark.parametrize("bilinmeyen", [None, float("nan"), float("inf"), True, "24"])
def test_karar_ver_bilinmeyen_sicaklikta_uyari_yok(bilinmeyen):
    assert karar_ver(bilinmeyen, 22.0, True, True) == (False, False)


def test_karar_ver_hatali_parametre():
    with pytest.raises(GecersizArguman):
        karar_ver(20, "sıcak", False, False)
    with pytest.raises(GecersizArguman):
        karar_ver(20, 22, False, False, histerezis_c=0)
    with pytest.raises(GecersizArguman):
        karar_ver(20, 22, False, False, sicak_payi_c=-1)


# --------------------------------------------------------------------------- sicaklik_oku
def test_sicaklik_oku_olculen_degeri_verir(ev):
    oda_sicakligi(ev, 19.0)
    assert sicaklik_oku(ev) == 19.0


def test_sicaklik_oku_eski_veride_none(ev):
    oda_sicakligi(ev, 19.0)
    assert sicaklik_oku(ev, azami_veri_yasi_sn=0.0000001) is None
    assert sicaklik_oku(ev, azami_veri_yasi_sn=None) == 19.0


def test_sicaklik_oku_sensor_bozuksa_none(ev):
    ev.simulasyon.uno.dht_arizasi_ayarla(True)
    ev.simulasyon.zamani_ilerlet(3)
    assert bekle(lambda: sicaklik_oku(ev) is None)


# --------------------------------------------------------------------------- Termostat
def test_hedef_ayarlanmadan_hicbir_sey_yapmaz(ev):
    oda_sicakligi(ev, 15.0)
    t = Termostat(ev)
    assert t.adim()["aktif"] is False
    assert serit_rgb(ev) == [0, 0, 0]


@pytest.mark.parametrize("hedef", [4.9, 35.1, None, True, "22", float("nan")])
def test_hatali_hedef_reddedilir(ev, hedef):
    with pytest.raises(GecersizArguman):
        Termostat(ev).hedef_ayarla(hedef)


def test_soguk_oda_serit_mavi_olur(ev):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    d = t.adim()
    assert d["durum"] == "soguk" and d["serit_uyarisi"] is True
    assert bekle(lambda: serit_rgb(ev) == list(SOGUK_RENGI))


def test_sicak_oda_serit_kirmizi_olur(ev):
    oda_sicakligi(ev, 26.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    d = t.adim()
    assert d["durum"] == "sicak" and d["serit_uyarisi"] is True
    assert bekle(lambda: serit_rgb(ev) == list(SICAK_RENGI))


def test_hedefe_yaklasinca_uyari_soner(ev):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    t.adim()
    assert bekle(lambda: serit_rgb(ev) == list(SOGUK_RENGI))
    oda_sicakligi(ev, 22.0)
    d = t.adim()
    assert d["durum"] == "normal" and d["serit_uyarisi"] is False
    assert bekle(lambda: serit_rgb(ev) == [0, 0, 0])


def test_ayni_durumda_komut_tekrarlanmaz(ev, monkeypatch):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    t.adim()
    sayac = []
    gercek = ev.rgb_ayarla
    monkeypatch.setattr(ev, "rgb_ayarla", lambda *a: (sayac.append(a), gercek(*a)))
    for _ in range(3):
        t.adim()
    assert sayac == []


def test_sicaklik_bilinmiyorsa_uyari_yok(ev):
    t = Termostat(ev)               # UNO henüz ölçmedi
    t.hedef_ayarla(22)
    d = t.adim()
    assert d["durum"] is None and d["serit_uyarisi"] is False
    assert serit_rgb(ev) == [0, 0, 0]


def test_kullanicinin_acik_isigina_dokunmaz(ev):
    ev.isik_ayarla(seviye=60)
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    d = t.adim()
    assert d["durum"] == "soguk" and d["serit_uyarisi"] is False   # soğuk ama şerit kullanıcının
    assert (ev.durum(tazele=True)["uno"]["durum"])["lamp"] == 60


def test_kullanici_seriti_degistirirse_termostat_birakir(ev):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    t.adim()
    assert bekle(lambda: serit_rgb(ev) == list(SOGUK_RENGI))
    ev.rgb_ayarla(0, 255, 0)                    # kullanıcı yeşil yaptı
    ev.durum(tazele=True)
    oda_sicakligi(ev, 22.0)                     # artık normal: normalde uyarıyı söndürürdü
    d = t.adim()
    assert d["serit_uyarisi"] is False
    assert serit_rgb(ev) == [0, 255, 0]         # kullanıcının yeşili korundu


def test_serit_uyarisi_false_ise_seride_dokunmaz(ev):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev, serit_uyarisi=False)
    t.hedef_ayarla(22)
    d = t.adim()
    assert d["durum"] == "soguk" and d["serit_uyarisi"] is False
    assert serit_rgb(ev) == [0, 0, 0]


def test_durdur_uyari_seridini_sondurur(ev):
    oda_sicakligi(ev, 18.0)
    t = Termostat(ev)
    t.hedef_ayarla(22)
    t.adim()
    assert bekle(lambda: serit_rgb(ev) == list(SOGUK_RENGI))
    t.durdur()
    assert bekle(lambda: serit_rgb(ev) == [0, 0, 0])
    assert t.durum()["aktif"] is False


def test_arka_plan_thread_baslar_ve_durur(ev):
    t = Termostat(ev, aralik_sn=0.02)
    t.baslat()
    t.baslat()                                  # ikinci çağrı ikinci thread açmaz
    t.hedef_ayarla(22)
    oda_sicakligi(ev, 18.0)
    assert bekle(lambda: t.durum()["durum"] == "soguk")
    t.durdur()
    assert t.durum()["aktif"] is False
