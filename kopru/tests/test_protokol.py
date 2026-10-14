"""
test_protokol.py — protokol.py'nin testleri: Türkçe dönüşüm, kodlama, çözme, doğrulama.

Bu dosyadaki testler thread kullanmaz, kart kullanmaz; saf fonksiyonları dener.
pytest.raises(HataTuru): "içerideki kod BU hatayı fırlatmalı" demektir.
pytest.mark.parametrize: aynı testi farklı girdilerle birçok kez çalıştırır.
"""

import json

import pytest

from akilli_ev import protokol
from akilli_ev.hatalar import BilinmeyenKomut, GecersizArguman, SatirCokUzun


# ----------------------------------------------------------------- ascii_yap
def test_turkce_harfler_cevrilir():
    assert protokol.ascii_yap("ıışğüöç") == "iisguoc"
    assert protokol.ascii_yap("İŞĞÜÖÇ") == "ISGUOC"
    assert protokol.ascii_yap("Işık açık") == "Isik acik"


def test_diger_aksanlar_ve_emoji():
    assert protokol.ascii_yap("hâlâ café") == "hala cafe"
    assert protokol.ascii_yap("a😀b") == "a?b"
    # Sonuç her zaman saf ASCII olmalı
    protokol.ascii_yap("Ünlü şarkıcı ☃").encode("ascii")


# ----------------------------------------------------------------- kodlama
def test_komut_kodla_bicim():
    veri = protokol.komut_kodla("light", {"level": 80}, 17)
    assert veri == b'{"id":17,"cmd":"light","level":80}\n'


def test_komut_kodla_id_olmadan():
    assert protokol.komut_kodla("ping", {}) == b'{"cmd":"ping"}\n'


def test_komut_kodla_turkce_metni_cevirir():
    veri = protokol.komut_kodla("lcd", {"l1": "Şükrü", "l2": "çay ığdır"}, 3)
    mesaj = json.loads(veri)
    assert mesaj["l1"] == "Sukru"
    assert mesaj["l2"] == "cay igdir"
    veri.decode("ascii")   # ASCII dışı bayt yok


def test_160_bayt_siniri():
    # Tam 160 bayt kabul edilmeli, 161 reddedilmeli. l1 uzunluğunu ayarlayarak deneriz.
    bos = protokol.komut_kodla("lcd", {"l1": "", "l2": ""}, 65535)
    taban = len(bos) - 1                      # \n hariç
    kabul = protokol.komut_kodla("lcd", {"l1": "x" * (160 - taban), "l2": ""}, 65535)
    assert len(kabul) - 1 == 160
    with pytest.raises(SatirCokUzun):
        protokol.komut_kodla("lcd", {"l1": "x" * (161 - taban), "l2": ""}, 65535)


def test_bilinmeyen_komut():
    with pytest.raises(BilinmeyenKomut):
        protokol.komut_kodla("lihgt", {"level": 5})


@pytest.mark.parametrize("komut_id", [0, 65536, -1, True, "5", 1.5])
def test_gecersiz_id(komut_id):
    with pytest.raises(GecersizArguman):
        protokol.komut_kodla("ping", {}, komut_id)


@pytest.mark.parametrize("cmd, alanlar", [
    ("light", {"level": 101}),
    ("light", {"level": -1}),
    ("light", {"level": True}),        # bool, int yerine kabul edilmez
    ("light", {"level": 50.0}),        # ondalıklı sayı kabul edilmez
    ("light", {"on": 1}),              # 1, bool yerine kabul edilmez
    ("light", {}),                     # level veya on gerekli
    ("rgb", {"r": 1, "g": 2}),         # b eksik
    ("rgb", {"r": 256, "g": 0, "b": 0}),
    ("fan", {"speed": True}),
    ("fan", {}),
    ("curtain", {"pos": 101}),
    ("relay", {"on": "true"}),
    ("arm", {}),
    ("lock", {"open": 0}),
    ("lcd", {"sec": 5}),               # l1 veya l2'den en az biri olmalı
    ("lcd", {"l1": "a", "l2": "b", "sec": 0}),
    ("lcd", {"l1": "a", "l2": "b", "sec": 61}),
    ("lcd", {"l1": 5, "l2": "b"}),
    ("config", {}),                    # en az bir eşik
    ("config", {"fire_temp": 51}),     # DHT11 en fazla 50
    ("config", {"approach_cm": 4}),
    ("config", {"approach_cm": 201}),
    ("config", {"gas": 1024}),
    ("light", {"level": 5, "levle": 6}),   # tanımsız alan (yazım hatası)
])
def test_gecersiz_alanlar(cmd, alanlar):
    with pytest.raises(GecersizArguman):
        protokol.komut_dogrula(cmd, alanlar)


@pytest.mark.parametrize("cmd, alanlar", [
    ("ping", {}),
    ("status", {}),
    ("light", {"level": 0}),
    ("light", {"level": 100}),
    ("light", {"on": False}),
    ("light", {"level": 30, "on": True}),
    ("light", {"level": 30, "room": "salon"}),   # room alanına izin var
    ("rgb", {"r": 0, "g": 255, "b": 128}),
    ("fan", {"speed": 0}),
    ("curtain", {"pos": 100}),
    ("curtain_zero", {}),
    ("relay", {"on": True}),
    ("all_off", {}),
    ("arm", {"on": True}),
    ("siren", {"on": False}),
    ("silence", {}),
    ("lock", {"open": True}),
    ("lcd", {"l1": "a", "l2": ""}),
    ("lcd", {"l1": "yalniz ust"}),
    ("lcd", {"l2": "yalniz alt"}),
    ("lcd", {"l1": "a", "l2": "b", "sec": 60}),
    ("config", {"gas": 0, "water": 1023, "fire_temp": 50, "approach_cm": 5, "clap": 600}),
])
def test_gecerli_alanlar(cmd, alanlar):
    protokol.komut_dogrula(cmd, alanlar)   # hata fırlatmamalı


def test_komut_dugumleri_protokole_uygun():
    # PROTOKOL.md: NANO komutları yalnız B'de, UNO komutları yalnız A'da, ping/status ikisinde.
    for cmd in ("light", "rgb", "fan", "curtain", "curtain_zero", "relay", "all_off"):
        assert protokol.KOMUTLAR[cmd].dugumler == ("B",)
    for cmd in ("arm", "siren", "silence", "lock", "lcd", "config"):
        assert protokol.KOMUTLAR[cmd].dugumler == ("A",)
    for cmd in ("ping", "status"):
        assert set(protokol.KOMUTLAR[cmd].dugumler) == {"A", "B"}


# ----------------------------------------------------------------- çözme
def test_satir_coz_gecerli():
    mesaj = protokol.satir_coz(b'{"type":"ack","id":17,"ok":true}\r\n')
    assert mesaj == {"type": "ack", "id": 17, "ok": True}


def test_satir_coz_metin_de_kabul_eder():
    assert protokol.satir_coz('{"type":"hello","node":"B"}')["node"] == "B"


@pytest.mark.parametrize("cop", [b"\x00", b"\x00\xf0", b"\xff\xfe ", b"xx"])
def test_satir_coz_bastaki_copu_atar(cop):
    # Reset sırasında oluşan çöp baytlar hello'nun önüne yapışsa bile hello
    # kaybolmamalı; yoksa köprü kartın yeniden başladığını anlayamaz.
    satir = cop + b'{"type":"hello","node":"A","fw":"1.0.0","proto":1}\n'
    assert protokol.satir_coz(satir) == {"type": "hello", "node": "A", "fw": "1.0.0", "proto": 1}


@pytest.mark.parametrize("satir", [
    b"",
    b"\r\n",
    b"\x00\xff\xfe garbage",          # açılıştaki çöp baytlar
    b'{"type":"ack","id":1',           # yarım satır
    b"42",                             # JSON ama nesne değil
    b'["type"]',
    b'{"id":1}',                       # type alanı yok
    b'{"type":5}',                     # type metin değil
    pytest.param(b"[" * 100000, id="asiri_ic_ice"),   # aşırı iç içe
    None,
    12,
])
def test_satir_coz_bozuk_satirda_none(satir):
    assert protokol.satir_coz(satir) is None


def test_mesaj_satiri_yap_tek_satir():
    veri = protokol.mesaj_satiri_yap({"type": "event", "name": "x", "metin": "a\nb"})
    # Metin içindeki \n kaçış koduna çevrilmeli; satır tek parça kalmalı.
    assert veri.count(b"\n") == 1
    assert veri.endswith(b"\n")
