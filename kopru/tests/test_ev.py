"""
test_ev.py — Ev + simülatör uçtan uca testleri.

"Uçtan uca": Ev metodu -> Dugum -> protokol -> SimTasima -> sahte kart -> geri.
Yani gerçek donanım dışındaki bütün zincir birlikte çalıştırılıyor.
'ev', 'olaylar', 'isinmis_ev' fixture'ları conftest.py'de.
"""

import logging
import threading
import time

import pytest

from akilli_ev import Ev
from akilli_ev.hatalar import BaglantiYok, BilinmeyenOda, GecersizArguman
from akilli_ev.simulator import ALARM_BITIS_SN, UNO_ACILIS_MESGUL_SN, Saat
from yardimcilar import bekle, olay_var_mi


# =============================================================================
# Her komut kartın durumunu değiştiriyor mu?
# =============================================================================
def test_isik(ev):
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=80)
    assert uno.serit_seviyesi() == 80
    ev.isik_ayarla(acik=False)
    assert uno.serit_seviyesi() == 0
    ev.isik_ayarla(acik=True)
    assert uno.serit_seviyesi() == 80          # son parlaklık
    ev.isik_ayarla(seviye=10, oda="salon")
    assert uno.serit_seviyesi() == 10


def test_isik_hatalari(ev):
    with pytest.raises(BilinmeyenOda):
        ev.isik_ayarla(seviye=50, oda="mutfak")
    with pytest.raises(GecersizArguman):
        ev.isik_ayarla()                     # ne seviye ne acik
    with pytest.raises(GecersizArguman):
        ev.isik_ayarla(seviye=101)
    assert ev.simulasyon.uno.serit_seviyesi() == 0      # hiçbiri karta ulaşmadı


def test_rgb(ev):
    uno = ev.simulasyon.uno
    ev.rgb_ayarla(255, 120, 0)
    assert uno.rgb == [255, 120, 0]
    # Işık komutu şeridi beyaza çevirir (aynı şeridi paylaşıyorlar).
    ev.isik_ayarla(seviye=100)
    assert uno.rgb == [255, 255, 255]


def test_hepsini_kapat(ev):
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=50)
    ev.rgb_ayarla(1, 2, 3)
    ev.hepsini_kapat()
    assert uno.rgb == [0, 0, 0]
    assert uno.serit_seviyesi() == 0


def test_guvenlik_ve_siren(ev):
    uno = ev.simulasyon.uno
    ev.guvenlik_modu(True)
    assert uno.armed is True
    ev.siren(True)
    assert uno.siren is True
    assert uno.buzzer_durumu() == "siren"
    ev.alarm_sustur()
    assert uno.siren is False
    ev.guvenlik_modu(False)
    assert uno.armed is False


def test_lcd_yaz_turkce_ve_kisaltma(ev):
    ev.lcd_yaz("Işık açık, hoş geldin!", "Şükrü")
    assert ev.simulasyon.uno.lcd_ekrani() == ("Isik acik, hos g", "Sukru")
    ev.lcd_yaz("tek satir", sure=2)
    assert ev.simulasyon.uno.lcd_ekrani() == ("tek satir", "")
    with pytest.raises(GecersizArguman):
        ev.lcd_yaz("x", sure=0)


def test_esik_ayarla(ev):
    uno = ev.simulasyon.uno
    ev.esik_ayarla(gaz=450)
    assert uno.esikler["gas"] == 450
    ev.esik_ayarla(yangin_sicaklik=40)
    assert uno.esikler["fire_temp"] == 40
    ev.esik_ayarla(yakin_cm=35)
    assert uno.esikler["near_cm"] == 35
    with pytest.raises(GecersizArguman):
        ev.esik_ayarla(yakin_cm=4)
    with pytest.raises(GecersizArguman):
        ev.esik_ayarla()
    with pytest.raises(GecersizArguman):
        ev.esik_ayarla(yangin_sicaklik=51)


# =============================================================================
# Durum
# =============================================================================
def test_durum(ev):
    ev.isik_ayarla(seviye=33)
    durum = ev.durum(tazele=True)
    assert "nano" not in durum
    assert durum["uno"]["bagli"] is True
    assert durum["uno"]["durum"]["lamp"] == 33
    assert "temp" in durum["uno"]["durum"]
    assert "type" not in durum["uno"]["durum"]
    assert durum["uno"]["son_guncelleme"] is not None
    assert durum["uno"]["port"] == "SIM-A"


def test_karta_baglanilamazsa_komut_hatasi(saat):
    ev = Ev(None, komut_zaman_asimi=0.2)
    try:
        with pytest.raises(BaglantiYok):
            ev.guvenlik_modu(True)
        assert ev.durum()["uno"]["bagli"] is False
    finally:
        ev.kapat()


def test_with_blogu_kapatir(saat):
    with Ev.simulator_ile(saat=saat) as ev:
        ev.isik_ayarla(seviye=1)
    assert ev.uno.bagli is False


# =============================================================================
# Olaylar
# =============================================================================
def test_olaylara_dugum_alani_eklenir(isinmis_ev, olaylar):
    isinmis_ev.simulasyon.uno.hareket_ayarla(True)
    assert bekle(lambda: olay_var_mi(olaylar, "motion", on=True, dugum="A"))
    isinmis_ev.simulasyon.uno.kart_okut("DEADBEEF")
    assert bekle(lambda: olay_var_mi(olaylar, "rfid", uid="DEADBEEF", dugum="A"))


def test_gaz_alarmi_ev_uzerinden(isinmis_ev, olaylar):
    ev = isinmis_ev
    ev.simulasyon.uno.gaz_ayarla(800)
    assert bekle(lambda: olay_var_mi(olaylar, "alarm", kind="gas", on=True))
    ev.alarm_sustur()
    assert ev.simulasyon.uno.susturuldu is True
    ev.simulasyon.uno.gaz_ayarla(100)
    ev.simulasyon.zamani_ilerlet(ALARM_BITIS_SN + 1)
    assert bekle(lambda: olay_var_mi(olaylar, "alarm", kind="gas", on=False))


def test_intrusion_yalniz_guvenlik_modunda(isinmis_ev, olaylar):
    ev = isinmis_ev
    uno = ev.simulasyon.uno
    uno.hareket_ayarla(True)
    assert bekle(lambda: olay_var_mi(olaylar, "motion", on=True))
    uno.hareket_ayarla(False)
    assert not olay_var_mi(olaylar, "intrusion")
    ev.guvenlik_modu(True)
    uno.hareket_ayarla(True)
    assert bekle(lambda: olay_var_mi(olaylar, "intrusion", src="motion"))


def test_geri_cagirma_icinden_komut_deadlock_olmaz(isinmis_ev):
    """Olay geri çağırmasının içinden komut göndermek kilitlenmeye yol açmamalı.

    Geri çağırma okuma thread'inde çalışsaydı, içindeki isik_ayarla() ack'i
    asla okunamayacağı için zaman aşımına düşerdi. Ev olayları ayrı bir
    dağıtıcı thread'de çalıştırdığı için komut hemen başarılı olmalı.
    """
    ev = isinmis_ev
    sonuc = {}
    bitti = threading.Event()

    def hareket_olunca_isik_ac(olay):
        if olay.get("name") == "motion" and olay.get("on"):
            sonuc["thread"] = threading.current_thread().name
            try:
                ev.isik_ayarla(seviye=75)       # geri çağırma içinden komut
                sonuc["tamam"] = True
            except Exception as hata:
                sonuc["hata"] = hata
            bitti.set()

    ev.olay_dinle(hareket_olunca_isik_ac)
    ev.simulasyon.uno.hareket_ayarla(True)
    # Zaman aşımlı bekleme: kilitlenme olursa test sonsuza dek takılmaz, başarısız olur.
    assert bitti.wait(3.0), "geri cagirma 3 sn icinde bitmedi (kilitlenme?)"
    assert sonuc.get("tamam") is True, sonuc.get("hata")
    assert ev.simulasyon.uno.serit_seviyesi() == 75
    assert sonuc["thread"] == "akilli-ev-olay-dagitici"
    assert not sonuc["thread"].startswith("akilli-ev-okuyucu")


def test_hatali_dinleyici_digerlerini_durdurmaz(isinmis_ev, olaylar):
    def bozuk(olay):
        raise RuntimeError("bilerek hata")

    isinmis_ev.olay_dinle(bozuk)
    isinmis_ev.simulasyon.uno.kart_okut("CAFEBABE")
    assert bekle(lambda: olay_var_mi(olaylar, "rfid", uid="CAFEBABE"))


# =============================================================================
# Kart yeniden başlayınca geri yükleme
# =============================================================================
def test_serit_yeniden_baslayinca_geri_yukleme(ev, olaylar):
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=60)
    ev.rgb_ayarla(10, 20, 30)          # şeride EN SON verilen komut bu

    uno.yeniden_baslat()               # elektrik gitti-geldi gibi
    assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"))
    assert uno.rgb == [10, 20, 30]


def test_isik_kapaliyken_yeniden_baslama(ev, olaylar):
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=60)
    ev.isik_ayarla(acik=False)
    uno.yeniden_baslat()
    # "yeniden_basladi" köprü olayı, geri yükleme BİTTİKTEN sonra gönderilir.
    assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"))
    assert uno.serit_seviyesi() == 0
    # Kart son parlaklığı unuttu (100); Ev de aynı şeyi varsaymalı
    ev.isik_ayarla(acik=True)
    assert uno.serit_seviyesi() == 100


def test_uno_yeniden_baslayinca_armed_ve_config(ev, olaylar):
    uno = ev.simulasyon.uno
    ev.guvenlik_modu(True)
    ev.esik_ayarla(gaz=550, yangin_sicaklik=42)
    uno.yeniden_baslat()
    assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"))
    assert uno.armed is True
    assert uno.esikler["gas"] == 550
    assert uno.esikler["fire_temp"] == 42


def test_geri_yukleme_yoldaki_kullanici_komutunu_ezmez(ev, olaylar):
    """Kart yeniden başladığı anda kullanıcının bir komutu yoldaysa, geri yükleme
    kullanıcının YENİ değerini görmeli; eski değeri kartın üstüne yazmamalı."""
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=80)
    # Kullanıcının komutu "yolda": komut kilidi şu an bu thread'de.
    with ev._komut_kilidi:
        uno.yeniden_baslat()
        # Okuma thread'i yeni hello'yu gördü; dağıtıcı thread geri yüklemeye
        # başlayıp komut kilidini beklemeye geçsin diye kısa bir süre tanı.
        assert bekle(lambda: ev.uno.yeniden_baslama_sayisi == 1)
        time.sleep(0.2)
        # Kullanıcının yeni ayarı (aynı thread, RLock olduğu için kilidi tekrar alabilir).
        ev.isik_ayarla(seviye=30)
    assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"))
    assert uno.serit_seviyesi() == 30          # geri yükleme 80'i geri getirmedi
    assert ev._istenen_uno["serit"] == ("light", 30)   # Ev'in bildiği ile kart aynı


def test_kablo_cekilip_takilinca_geri_yukleme(ev, olaylar):
    uno = ev.simulasyon.uno
    ev.isik_ayarla(seviye=80)
    ev.simulasyon.uno_tasima.kabloyu_cek()
    assert bekle(lambda: olay_var_mi(olaylar, "baglanti", dugum="A", bagli=False))
    with pytest.raises(BaglantiYok):
        ev.isik_ayarla(seviye=10)
    ev.simulasyon.uno_tasima.kabloyu_tak()
    assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"))
    assert bekle(lambda: uno.serit_seviyesi() == 80)   # BaglantiYok olan 10 değil, son başarılı 80


# =============================================================================
# Satır kaybı olan hatta Ev
# =============================================================================
def test_kayipli_hatta_komutlar_basarili():
    saat = Saat(gercek=False)
    ev = Ev.simulator_ile(saat=saat, kayip_orani=0.15, rastgele_tohum=3,
                          komut_zaman_asimi=0.05, komut_deneme=8)
    try:
        for seviye in (10, 20, 30, 40, 50, 60):
            ev.isik_ayarla(seviye=seviye)
            assert ev.simulasyon.uno.serit_seviyesi() == seviye
        ev.guvenlik_modu(True)
        assert ev.simulasyon.uno.armed is True
    finally:
        ev.kapat()


# =============================================================================
# UNO'nun açılış meşguliyeti (GERÇEK saatle; her test birkaç saniye sürer)
# =============================================================================
# Gerçek UNO hello'dan sonra ~1,2 sn LCD/RFID başlatır ve komut işlemez.
# Ev.simulator_ile() gerçek saatte simüle UNO'yu da böyle davrandırır.

def test_uno_acilisi_beklenmezse_ilk_durum_alinamaz(caplog):
    # Köprü beklemeyi bilmeseydi (uno_acilis_bekleme=0) ne olurdu? İlk "status"
    # 0,3 sn x 3 = 0,9 sn içinde cevap alamazdı. (Simülatörün sorunu yakaladığının kanıtı.)
    # Bütçeyi 0,2 x 3 = 0,6 sn'ye indiriyoruz ki yavaş bir bilgisayarda da
    # 1,2 sn'lik meşguliyetten belirgin şekilde kısa kalsın.
    with caplog.at_level(logging.WARNING):
        ev = Ev.simulator_ile(uno_acilis_bekleme=0.0, komut_zaman_asimi=0.2)
    try:
        assert ev.simulasyon.uno.acilis_mesgul_sn == UNO_ACILIS_MESGUL_SN
        assert "uno ilk durumu alinamadi" in caplog.text
    finally:
        ev.kapat()


def test_uno_acilisi_ve_yeniden_baslama_zaman_asimsiz(caplog):
    with caplog.at_level(logging.WARNING):
        ev = Ev.simulator_ile()
    try:
        # 1) Açılış: köprü UNO'nun meşguliyetini bekledi, ilk durum geldi.
        assert "ilk durumu alinamadi" not in caplog.text
        assert ev.durum()["uno"]["durum"] is not None

        ev.guvenlik_modu(True)
        olaylar = []
        ev.olay_dinle(olaylar.append)
        caplog.clear()
        with caplog.at_level(logging.WARNING):
            # 2) UNO yeniden başladı (elektrik gidip geldi gibi).
            ev.simulasyon.uno.yeniden_baslat()
            assert bekle(lambda: ev.uno.yeniden_baslama_sayisi == 1)
            # 3) Kart hâlâ meşgulken kullanıcı bir komut gönderiyor: köprü
            #    bekleyip gönderir; "cevap yok" hatası OLMAMALI.
            ev.siren(True)
            assert bekle(lambda: olay_var_mi(olaylar, "yeniden_basladi", dugum="A"), sure=5.0)
        uno = ev.simulasyon.uno
        assert uno.siren is True
        assert uno.armed is True                       # geri yükleme başarılı
        assert "basarisiz" not in caplog.text          # "Geri yukleme komutu basarisiz" yok
        assert "ack gelmedi" not in caplog.text        # boşuna tekrar gönderim de yok
    finally:
        ev.kapat()
