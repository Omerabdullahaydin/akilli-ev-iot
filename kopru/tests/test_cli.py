"""
test_cli.py — Komut satırının (__main__.py) testleri.

1) ayristir(): metin -> (komut, argümanlar). Saf fonksiyon, kart gerekmez.
2) KomutKabugu: komutları simülatörlü bir Ev üzerinde çalıştırır.
3) Gerçek bir alt süreçte "python -m akilli_ev --sim" çalıştırıp girdiyi
   borudan (stdin) veririz; kullanıcı gibi dener.
"""

import os
import pathlib
import subprocess
import sys

import pytest

from akilli_ev.__main__ import KomutKabugu, ayristir, durum_metni, olay_metni
from akilli_ev.hatalar import GecersizArguman
from yardimcilar import bekle

KOPRU_KLASORU = pathlib.Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("satir, beklenen", [
    ("", ("bos", {})),
    ("   ", ("bos", {})),
    ("yardim", ("yardim", {})),
    ("\ufeffyardim", ("yardim", {})),        # PowerShell borusunun eklediği BOM
    ("cikis", ("cikis", {})),
    ("çıkış", ("cikis", {})),
    ("durum", ("durum", {})),
    ("isik 80", ("isik_ayarla", {"seviye": 80})),
    ("isik ac", ("isik_ayarla", {"acik": True})),
    ("ışık kapat", ("isik_ayarla", {"acik": False})),
    ("ISIK AÇ", ("isik_ayarla", {"acik": True})),
    ("rgb 255 0 0", ("rgb_ayarla", {"r": 255, "g": 0, "b": 0})),
    ("hepsini kapat", ("hepsini_kapat", {})),
    ("guvenlik ac", ("guvenlik_modu", {"acik": True})),
    ("siren kapat", ("siren", {"acik": False})),
    ("sustur", ("alarm_sustur", {})),
    ('lcd "merhaba" "dunya"', ("lcd_yaz", {"satir1": "merhaba", "satir2": "dunya"})),
    ('lcd "iki kelime" "x" 5', ("lcd_yaz", {"satir1": "iki kelime", "satir2": "x", "sure": 5})),
    ("lcd tek", ("lcd_yaz", {"satir1": "tek"})),
    ("esik gaz 450", ("esik_ayarla", {"gaz": 450})),
    ("esik yangin 40", ("esik_ayarla", {"yangin_sicaklik": 40})),
    ("sim sicaklik 30", ("sim_sicaklik", {"deger": 30.0})),
    ("sim sicaklik 30,5", ("sim_sicaklik", {"deger": 30.5})),
    ("sim mesafe 20", ("sim_mesafe", {"deger": 20})),
    ("sim mesafe yok", ("sim_mesafe", {"deger": None})),
    ("sim sustur", ("sim_sustur", {})),
    ("esik yakin 30", ("esik_ayarla", {"yakin_cm": 30})),
    ("sim gaz 700", ("sim_gaz", {"deger": 700})),
    ("sim isik 20", ("sim_isik", {"deger": 20})),
    ("sim hareket ac", ("sim_hareket", {"acik": True})),
    ("sim kapi kapat", ("sim_kapi", {"acik": False})),
    ("sim kart DEADBEEF", ("sim_kart", {"uid": "DEADBEEF"})),
    ("sim reset uno", ("sim_reset", {"kart": "uno"})),
    ("sim zaman 60", ("sim_zaman", {"saniye": 60.0})),
    ("sim ekran", ("sim_ekran", {})),
])
def test_ayristir(satir, beklenen):
    assert ayristir(satir) == beklenen


@pytest.mark.parametrize("satir", [
    "bilinmeyen",
    "isik",
    "isik yuksek",
    "rgb 1 2",
    "fan 50",                 # artık olmayan komut
    "perde 100",
    "kilit ac",
    "sim reset nano",
    "sim buton mod",
    "hepsini ac",
    "sustur simdi",
    'lcd "kapanmamis',
    "esik nem 5",
    "sim nem 50",
    "esik gaz",
    "sim",
    "sim uc",
    "sim reset hepsi",
    "sim zaman -5",
    "sim zaman nan",          # "sayı değil": saati kalıcı olarak bozardı
    "sim zaman inf",          # sonsuz
    "sim sicaklik nan",
])
def test_ayristir_hatalari(satir):
    with pytest.raises(GecersizArguman):
        ayristir(satir)


def test_kabuk_komutlari_calistirir(ev):
    cikti = []
    kabuk = KomutKabugu(ev, yaz=cikti.append, olay_bekleme=0)
    assert kabuk.isle("isik 80") is True
    assert ev.simulasyon.uno.serit_seviyesi() == 80
    assert cikti[-1] == "Tamam."
    kabuk.isle("isik 150")
    assert cikti[-1].startswith("Hata:")
    kabuk.isle("sacma sapan")
    assert cikti[-1].startswith("Anlaşılmadı:")
    kabuk.isle("siren ac")                    # CLI'da kritik komutlar onaylı sayılır
    assert ev.simulasyon.uno.siren is True
    kabuk.isle("durum")
    assert "UNO" in cikti[-1] and "NANO" not in cikti[-1]
    assert "Şerit LED" in cikti[-1]
    assert kabuk.isle("cikis") is False


def iceren_satir_var_mi(satirlar: list, parca: str) -> bool:
    """Satırlardan herhangi biri 'parca' metnini içeriyor mu?"""
    for satir in satirlar:
        if parca in satir:
            return True
    return False


def test_kabuk_sim_ve_olay_yazdirma(ev):
    cikti = []
    kabuk = KomutKabugu(ev, yaz=cikti.append, olay_bekleme=0)
    ev.olay_dinle(kabuk.olayi_yazdir)
    kabuk.isle("sim gaz 700")
    kabuk.isle("sim zaman 61")
    assert bekle(lambda: iceren_satir_var_mi(cikti, "GAZ KAÇAĞI"))
    kabuk.isle("sim ekran")
    assert iceren_satir_var_mi(cikti, "!! GAZ KACAGI !!")
    kabuk.isle("sim gaz 5000")
    assert cikti[-1].startswith("Simülasyon hatası")


def test_kabuk_simsiz_ev_uyarir(ev):
    cikti = []
    ev.simulasyon = None          # gerçek kart varmış gibi
    kabuk = KomutKabugu(ev, yaz=cikti.append, olay_bekleme=0)
    kabuk.isle("sim gaz 700")
    assert "yalnızca --sim" in cikti[-1]


def test_olay_metni():
    assert olay_metni({"name": "motion", "on": True, "dugum": "A"}) == "[UNO] Hareket algılandı"
    assert "İZİNSİZ GİRİŞ" in olay_metni({"name": "intrusion", "src": "door", "dugum": "A"})
    assert "YANGIN" in olay_metni({"name": "alarm", "kind": "fire", "on": True, "dugum": "A"})
    assert olay_metni({"name": "rfid", "uid": "DEADBEEF", "dugum": "A"}) == "[UNO] RFID kart okutuldu: DEADBEEF"
    assert "KOPTU" in olay_metni({"type": "kopru", "name": "baglanti", "bagli": False, "dugum": "A"})


def test_durum_metni_eksik_veriyle_cokmez():
    bos = {"bagli": False, "port": None, "fw": None, "son_guncelleme": None, "durum": None}
    metin = durum_metni({"uno": bos})
    assert "BAĞLI DEĞİL" in metin


def test_cli_alt_surecte_sim(tmp_path):
    """Gerçek kullanıcı gibi: python -m akilli_ev --sim, girdiler borudan."""
    girdi = "\n".join([
        "isik 80",
        "rgb 0 0 255",
        "sim zaman 6",
        "sim gaz 700",
        "sim zaman 60",
        "sustur",
        "sim ekran",
        "guvenlik ac",
        "sim reset uno",        # UNO yeniden başlar; köprü güvenlik modunu geri yükler
        "durum",
        "cikis",
    ]) + "\n"
    ortam = dict(os.environ)
    ortam["PYTHONIOENCODING"] = "utf-8"     # çıktıyı UTF-8 okuyabilelim
    sonuc = subprocess.run(
        [sys.executable, "-m", "akilli_ev", "--sim"],
        input=girdi.encode("utf-8"),
        capture_output=True,
        cwd=KOPRU_KLASORU,
        env=ortam,
        timeout=60,
    )
    cikti = sonuc.stdout.decode("utf-8")
    hatalar = sonuc.stderr.decode("utf-8", "replace")     # log satırları buraya gider
    assert sonuc.returncode == 0, hatalar
    assert "SİMÜLASYON MODU" in cikti
    # Başlangıç uyarısı. (Yalnızca "sim zaman 60" aramak yetmezdi: girdideki
    # komut da "> sim zaman 60" diye ekrana geri yazıldığı için uyarı hiç
    # basılmasa bile bulunurdu.)
    assert "Beklemek istemezsen 'sim zaman 60' yaz." in cikti
    assert "ACİL DURUM BAŞLADI: GAZ KAÇAĞI" in cikti
    # LCD, gerçek firmware'in yazacağı metni göstermeli.
    assert "[!! GAZ KACAGI !!]" in cikti
    assert "[Susturuldu 5 dk ]" in cikti      # 15 karakter + 16'ya tamamlayan 1 boşluk
    # UNO yeniden başladı; güvenlik modu zaman aşımı olmadan geri yüklendi.
    assert "[UNO] Kart yeniden başladı" in cikti
    assert "Güvenlik modu: AÇIK" in cikti
    assert "basarisiz" not in hatalar
    assert "Şerit LED: ışık %100   renk: 0,0,255" in cikti    # yeniden başlama sonrası geri yüklendi
    assert "Görüşürüz." in cikti
