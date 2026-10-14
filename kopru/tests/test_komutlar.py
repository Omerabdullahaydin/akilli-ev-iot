"""
test_komutlar.py — İzin listesinin (komutlar.calistir) testleri.

Yapay zekânın göndereceği kararları taklit ediyoruz: doğru olanlar çalışmalı,
listede olmayan / argümanı hatalı / onaysız kritik olanlar karta ULAŞMAMALI.
"""

import pytest

from akilli_ev import komutlar
from akilli_ev.ev import Ev
from akilli_ev.hatalar import GecersizArguman, IzinYok, OnayGerekli


def test_izinli_komut_calisir(ev):
    komutlar.calistir(ev, "isik_ayarla", {"seviye": 80})
    assert ev.simulasyon.nano.isik == 80
    komutlar.calistir(ev, "rgb_ayarla", {"r": 1, "g": 2, "b": 3})
    assert ev.simulasyon.nano.rgb == [1, 2, 3]
    komutlar.calistir(ev, "fan_ayarla", {"hiz": 25})
    assert ev.simulasyon.nano.fan == 25
    komutlar.calistir(ev, "hepsini_kapat")
    assert ev.simulasyon.nano.fan == 0


def test_durum_oku_sozluk_dondurur(ev):
    sonuc = komutlar.calistir(ev, "durum_oku", {})
    assert "nano" in sonuc and "uno" in sonuc


@pytest.mark.parametrize("ad", ["kapiyi_ac", "os.system", "", "__init__", "Isik_Ayarla"])
def test_listede_olmayan_komut(ev, ad):
    with pytest.raises(IzinYok):
        komutlar.calistir(ev, ad, {})


@pytest.mark.parametrize("ad, argumanlar", [
    ("isik_ayarla", {"seviye": 150}),            # aralık dışı
    ("isik_ayarla", {"seviye": True}),           # bool sayı yerine geçmez
    ("isik_ayarla", {"seviye": "80"}),           # metin sayı yerine geçmez
    ("isik_ayarla", {}),                         # seviye veya acik gerekli
    ("isik_ayarla", {"parlaklik": 50}),          # uydurma argüman adı
    ("isik_ayarla", {"seviye": 50, "oda": "mutfak"}),  # bilinmeyen oda
    ("rgb_ayarla", {"r": 1, "g": 2}),            # eksik zorunlu argüman
    ("fan_ayarla", {"hiz": -1}),
    ("role_ayarla", {"acik": "evet"}),
    ("lcd_yaz", {"satir1": "x", "sure": 99}),
    ("lcd_yaz", {"satir1": "x" * 100}),
    ("kilit", {"acik": 1}),                      # kritik olsa da önce argüman kontrolü
    ("esik_ayarla", {}),
])
def test_gecersiz_arguman(ev, ad, argumanlar):
    with pytest.raises(GecersizArguman):
        komutlar.calistir(ev, ad, argumanlar, onaylandi=True)


def test_argumanlar_sozluk_olmali(ev):
    with pytest.raises(GecersizArguman):
        komutlar.calistir(ev, "fan_ayarla", [50])


@pytest.mark.parametrize("ad, argumanlar", [
    ("kilit", {"acik": True}),
    ("alarm_sustur", {}),
    ("guvenlik_modu", {"acik": False}),
    ("siren", {"acik": True}),
    ("esik_ayarla", {"gaz": 1023}),
])
def test_kritik_komut_onaysiz_calismaz(ev, ad, argumanlar):
    uno = ev.simulasyon.uno
    once = len(uno.alinan_komutlar)
    with pytest.raises(OnayGerekli):
        komutlar.calistir(ev, ad, argumanlar)
    assert len(uno.alinan_komutlar) == once      # karta hiçbir şey gitmedi


@pytest.mark.parametrize("onay", ["false", "hayir", "evet", "true", 1, 0, [0], None])
def test_onay_yalnizca_gercek_bool_olabilir(ev, onay):
    # "if not onaylandi" yazsaydık "false" metni de, 1 de "onay" sayılırdı ve
    # mobil uygulamadan gelen {"onay": "false"} kapıyı açardı.
    uno = ev.simulasyon.uno
    once = len(uno.alinan_komutlar)
    with pytest.raises(GecersizArguman):
        komutlar.calistir(ev, "kilit", {"acik": True}, onaylandi=onay)
    assert len(uno.alinan_komutlar) == once      # karta hiçbir şey gitmedi
    assert uno.kilit_acik is False


def test_kritik_komut_onayla_calisir(ev):
    komutlar.calistir(ev, "kilit", {"acik": True}, onaylandi=True)
    assert ev.simulasyon.uno.kilit_acik is True
    komutlar.calistir(ev, "guvenlik_modu", {"acik": True}, onaylandi=True)
    assert ev.simulasyon.uno.armed is True


def test_kritik_bayraklari():
    kritikler = set()
    for ad, tanim in komutlar.IZINLI_KOMUTLAR.items():
        if tanim.kritik:
            kritikler.add(ad)
    assert {"kilit", "alarm_sustur", "guvenlik_modu", "siren"} <= kritikler
    assert "isik_ayarla" not in kritikler


def test_her_komutun_fonksiyonu_ev_metodu():
    for ad, tanim in komutlar.IZINLI_KOMUTLAR.items():
        assert callable(tanim.fonksiyon), ad
        assert getattr(Ev, tanim.fonksiyon.__name__) is tanim.fonksiyon


def test_llm_arac_tanimlari():
    araclar = komutlar.llm_arac_tanimlari()
    adlar = [a["name"] for a in araclar]
    assert adlar == list(komutlar.IZINLI_KOMUTLAR)
    isik = araclar[adlar.index("isik_ayarla")]
    assert isik["parameters"]["properties"]["seviye"] == {
        "type": "integer", "description": "Parlaklik yuzdesi, 0-100", "minimum": 0, "maximum": 100}
    kilit = araclar[adlar.index("kilit")]
    assert "KRITIK" in kilit["description"]
    assert kilit["parameters"]["required"] == ["acik"]
