"""
test_dugum.py — Dugum sınıfının testleri: id, ack, tekrar deneme, ret, yeniden bağlanma.

Burada Ev yok; tek bir Dugum'ü doğrudan bir SimTasima'ya bağlıyoruz.
Zaman aşımlarını çok kısa (0.05 sn) tutuyoruz ki tekrar deneme testleri hızlı olsun.
"""

import logging
import threading

import pytest

from akilli_ev.dugum import Dugum
from akilli_ev.hatalar import (BaglantiYok, GecersizArguman, KomutReddedildi, ZamanAsimi)
from akilli_ev.simulator import Saat, SimUno, SimUno
from akilli_ev.tasima import SimTasima
from yardimcilar import bekle


class HaberToplayici:
    """Dugum'ün dinleyicisi: gelen her haberi (tur, mesaj) listeye ekler."""

    def __init__(self):
        self.haberler = []
        self.kilit = threading.Lock()

    def __call__(self, dugum, tur, mesaj):
        # __call__: nesneyi fonksiyon gibi çağrılabilir yapar: toplayici(d, t, m)
        with self.kilit:
            self.haberler.append((tur, mesaj))

    def turler(self) -> list:
        with self.kilit:
            return [tur for tur, _ in self.haberler]


@pytest.fixture
def saat():
    return Saat(gercek=False)


def dugum_kur(sim, toplayici=None, beklenen=None):
    tasima = SimTasima(sim)
    dugum = Dugum(tasima, "test", beklenen, toplayici, yeniden_baglanma_araligi=0.05)
    dugum.baslat()
    assert dugum.hazir_bekle(2.0)
    return dugum, tasima


@pytest.fixture
def uno_dugum(saat):
    sim = SimUno(saat)
    toplayici = HaberToplayici()
    dugum, tasima = dugum_kur(sim, toplayici, beklenen="A")
    yield dugum, sim, tasima, toplayici
    dugum.kapat()


def test_hello_ile_kimlik_ogrenilir(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    assert dugum.bagli
    assert dugum.dugum_adi == "A"
    assert dugum.fw == sim.FW_SURUMU
    assert dugum.proto == 1


def test_komut_ack_doner_ve_durumu_degistirir(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    ack = dugum.komut_gonder("light", level=42, zaman_asimi=0.5)
    assert ack["ok"] is True
    assert sim.serit_seviyesi() == 42
    # ack'ten sonra gelen state önbelleğe girer
    assert bekle(lambda: (dugum.son_durum_kopyasi()[0] or {}).get("lamp") == 42)
    assert dugum.son_durum_kopyasi()[1] is not None   # zaman damgası


def test_idler_artar(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.alinan_komutlar.clear()
    dugum.komut_gonder("ping")
    dugum.komut_gonder("ping")
    idler = [k["id"] for k in sim.alinan_komutlar]
    assert idler[1] == idler[0] + 1


def test_id_65535ten_sonra_1e_sarar(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    dugum._son_id = 65534       # testi hızlandırmak için sayacı sona yaklaştır
    sim.alinan_komutlar.clear()
    dugum.komut_gonder("ping")
    dugum.komut_gonder("ping")
    assert [k["id"] for k in sim.alinan_komutlar] == [65535, 1]


def test_gecersiz_komut_karta_gitmez(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.alinan_komutlar.clear()
    with pytest.raises(GecersizArguman):
        dugum.komut_gonder("light", level=500)
    with pytest.raises(GecersizArguman):
        dugum.komut_gonder("curtain", pos=50)        # artık olmayan komut karta gönderilmez
    assert sim.alinan_komutlar == []


def test_kayip_komutta_tekrar_dener(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.alinan_komutlar.clear()
    sim.sonraki_komutlari_dusur(2)                  # ilk iki gönderim kaybolsun
    ack = dugum.komut_gonder("light", level=30, zaman_asimi=0.05, deneme=3)
    assert ack["ok"] is True
    assert sim.serit_seviyesi() == 30
    assert len(sim.alinan_komutlar) == 1            # karta yalnız 3. deneme ulaştı


def test_kayip_ackta_ayni_id_ile_tekrar(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.alinan_komutlar.clear()
    sim.sonraki_acklari_dusur(1)                    # komut uygulandı ama ack kayboldu
    dugum.komut_gonder("arm", on=True, zaman_asimi=0.05, deneme=3)
    assert sim.armed is True
    # Kart komutu iki kez aldı; ikisi de AYNI id ile (tekrar güvenli: mutlak değer)
    assert len(sim.alinan_komutlar) == 2
    assert sim.alinan_komutlar[0]["id"] == sim.alinan_komutlar[1]["id"]


def test_hic_ack_gelmezse_zaman_asimi(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.sonraki_komutlari_dusur(3)
    with pytest.raises(ZamanAsimi):
        dugum.komut_gonder("ping", zaman_asimi=0.05, deneme=3)
    # Sonraki komut normal çalışır
    assert dugum.komut_gonder("ping")["ok"] is True


def test_rastgele_kayipta_hepsi_sonunda_basarili(saat):
    sim = SimUno(saat, kayip_orani=0.2, rastgele_tohum=7)
    dugum, _ = dugum_kur(sim)
    try:
        for seviye in range(0, 100, 5):
            dugum.komut_gonder("light", level=seviye, zaman_asimi=0.05, deneme=10)
            assert sim.serit_seviyesi() == seviye
    finally:
        dugum.kapat()


def test_ok_false_istisna_ve_tekrar_yok(saat):
    sim = SimUno(saat, lcd=False)
    dugum, _ = dugum_kur(sim, beklenen="A")
    try:
        sim.alinan_komutlar.clear()
        with pytest.raises(KomutReddedildi) as bilgi:
            dugum.komut_gonder("lcd", l1="merhaba")
        assert bilgi.value.err == "disabled"
        assert len(sim.alinan_komutlar) == 1        # reddedilen komut tekrar denenmez
    finally:
        dugum.kapat()


def test_bozuk_satirlar_okuyucuyu_cokertmez(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    # Kartın çıkışına çöp baytlar ve yarım JSON koyuyoruz (açılıştaki gürültü gibi).
    sim._cikis.put(b"\x00\xff\xfe\n")
    sim._cikis.put(b'{"type":"ack","id":\n')
    sim._cikis.put(b"[1,2,3]\n")
    assert dugum.komut_gonder("ping")["ok"] is True


def test_yeni_hello_yeniden_basladi_haberi(uno_dugum):
    dugum, sim, _, toplayici = uno_dugum
    sim.yeniden_baslat()
    assert bekle(lambda: "yeniden_basladi" in toplayici.turler())
    assert dugum.yeniden_baslama_sayisi == 1


def test_olaylar_dinleyiciye_iletilir(uno_dugum):
    dugum, sim, _, toplayici = uno_dugum
    sim.kart_okut("DEADBEEF")
    assert bekle(lambda: ("olay", {"type": "event", "name": "rfid", "uid": "DEADBEEF"})
                 in toplayici.haberler)


def test_kablo_cekilince_kopar_takilinca_yeniden_baglanir(uno_dugum):
    dugum, sim, tasima, toplayici = uno_dugum
    tasima.kabloyu_cek()
    assert bekle(lambda: not dugum.bagli)
    with pytest.raises(BaglantiYok):
        dugum.komut_gonder("ping")
    assert ("baglanti", {"bagli": False}) in toplayici.haberler

    tasima.kabloyu_tak()
    assert bekle(lambda: dugum.bagli)
    # Port yeniden açılınca kart resetlenir -> yeni hello -> "yeniden başladı"
    assert bekle(lambda: "yeniden_basladi" in toplayici.turler())
    assert dugum.komut_gonder("ping")["ok"] is True


def test_baslangicta_port_yoksa_arka_planda_baglanir(saat):
    sim = SimUno(saat)
    tasima = SimTasima(sim)
    tasima.kabloyu_cek()
    dugum = Dugum(tasima, "test", "A", None, yeniden_baglanma_araligi=0.05)
    dugum.baslat()                      # hata fırlatmaz
    try:
        assert not dugum.bagli
        tasima.kabloyu_tak()
        assert bekle(lambda: dugum.bagli)
        assert dugum.hazir_bekle(1.0)
    finally:
        dugum.kapat()


def test_hello_gelmezse_status_ile_kimlik(saat):
    sim = SimUno(saat)
    tasima = SimTasima(sim)
    # Bu kart port açılınca resetlenmiyormuş gibi davransın: hello'yu yut.
    asil_ac = tasima.ac

    def hellosuz_ac():
        asil_ac()
        sim.cikisi_temizle()

    tasima.ac = hellosuz_ac
    dugum = Dugum(tasima, "test", "A", None)
    dugum.baslat()
    try:
        assert dugum.hazir_bekle(0.2)       # hello yok ama status cevabından öğrendi
        assert dugum.dugum_adi == "A"
    finally:
        dugum.kapat()


def test_ayni_anda_bircok_thread_komut_gonderebilir(uno_dugum):
    dugum, sim, _, _ = uno_dugum
    sim.alinan_komutlar.clear()
    hatalar = []
    basarili_acklar = []
    liste_kilidi = threading.Lock()

    def gonderici(baslangic):
        try:
            for i in range(20):
                ack = dugum.komut_gonder("light", level=(baslangic + i) % 101)
                with liste_kilidi:
                    basarili_acklar.append(ack)
        except Exception as hata:    # testte her türlü hatayı topla
            with liste_kilidi:
                hatalar.append(hata)

    # 4 thread aynı anda 20'şer komut göndersin.
    threadler = []
    for k in range(4):
        threadler.append(threading.Thread(target=gonderici, args=(k * 20,)))
    for t in threadler:
        t.start()
    for t in threadler:
        t.join(timeout=10)
    # join(timeout=10) süre dolunca thread bitmemiş olsa da döner. Bu yüzden
    # thread'lerin GERÇEKTEN bittiğini ayrıca kontrol ediyoruz; yoksa birbirini
    # bekleyip takılan (kilitlenen) thread'ler hata kaydetmediği için test
    # yanlışlıkla geçerdi.
    for t in threadler:
        assert not t.is_alive(), "thread 10 sn'de bitmedi (kilitlenme?)"
    assert hatalar == []
    assert len(basarili_acklar) == 80
    # 80 komutun hepsi karta ulaştı ve her birinin id'si farklı.
    assert len(sim.alinan_komutlar) == 80
    idler = set()
    for komut in sim.alinan_komutlar:
        idler.add(komut["id"])
    assert len(idler) == 80


def test_kapat_ile_yeniden_baglanma_yarisi(uno_dugum):
    """Okuma thread'i portu yeniden açmak üzereyken kapat() çağrılırsa port açık kalmamalı.

    Yarışı elle kuruyoruz: taşıma kilidini biz tutuyoruz; ikinci bir thread
    _baglanmayi_dene()'nin ilk kontrolünü geçip kilidi beklemeye başlıyor.
    O sırada "kapat() çağrıldı" bayrağını kaldırıp kilidi bırakıyoruz.
    """
    dugum, sim, tasima, _ = uno_dugum
    dugum._durdur.set()              # okuma thread'i dursun, araya girmesin
    dugum._thread.join(timeout=2.0)
    dugum._durdur.clear()
    tasima.kapat()
    dugum._bagli = False

    sonuc = []

    def baglanmayi_dene():
        sonuc.append(dugum._baglanmayi_dene())

    with dugum._tasima_kilidi:
        t = threading.Thread(target=baglanmayi_dene)
        t.start()
        t.join(timeout=0.2)          # thread ilk kontrolü geçip kilitte bekliyor
        assert t.is_alive()
        dugum._durdur.set()          # kapat()'ın yaptığı ilk iş
    t.join(timeout=2.0)
    assert sonuc == [False]
    assert dugum.bagli is False
    assert tasima._acik is False     # port YENİDEN açılmadı


def test_port_acilamazsa_sebebi_uyariya_yazilir(saat, caplog):
    sim = SimUno(saat)
    tasima = SimTasima(sim)
    tasima.kabloyu_cek()             # açmaya çalışınca BaglantiKoptu("... kablo takili degil")
    dugum = Dugum(tasima, "test", "A", None, yeniden_baglanma_araligi=0.05)
    try:
        with caplog.at_level(logging.WARNING):
            dugum.baslat()
        # Uyarı, açılamamanın SEBEBİNİ de içermeli (gerçek portta örn. PermissionError).
        assert "su an acilamadi" in caplog.text
        assert "kablo takili degil" in caplog.text
    finally:
        dugum.kapat()


# =============================================================================
# Açılış meşguliyeti (UNO hello'dan sonra ~1,2 sn komut işlemez)
# =============================================================================
# Bu testler GERÇEK saat kullanır (meşguliyet gerçek zamanda bitmeli); süreler
# kısa tutuldu: kart 0,6 sn meşgul, bir komutun bütçesi 0,1 sn x 2 = 0,2 sn.
SIM_MESGUL_SN = 0.6


def test_acilis_mesguliyeti_beklenmezse_zaman_asimi():
    # Köprü beklemeyi bilmeseydi ne olurdu? (Simülatörün sorunu yakaladığının kanıtı.)
    sim = SimUno(Saat(), acilis_mesgul_sn=SIM_MESGUL_SN)
    tasima = SimTasima(sim)
    dugum = Dugum(tasima, "test", "A", None, acilis_mesgul_suresi=0.0)
    dugum.baslat()
    try:
        assert dugum.hazir_bekle(2.0)
        with pytest.raises(ZamanAsimi):
            dugum.komut_gonder("ping", zaman_asimi=0.1, deneme=2)
    finally:
        dugum.kapat()


def test_acilis_mesguliyeti_beklenirse_komut_basarili():
    sim = SimUno(Saat(), acilis_mesgul_sn=SIM_MESGUL_SN)
    tasima = SimTasima(sim)
    dugum = Dugum(tasima, "test", "A", None, acilis_mesgul_suresi=SIM_MESGUL_SN + 0.3)
    dugum.baslat()
    try:
        assert dugum.hazir_bekle(2.0)
        sim.alinan_komutlar.clear()
        ack = dugum.komut_gonder("ping", zaman_asimi=0.1, deneme=2)
        assert ack["ok"] is True
        # Komut, kart hazır olana kadar bekletildi; karta tek kez gönderildi.
        assert len(sim.alinan_komutlar) == 1
    finally:
        dugum.kapat()
