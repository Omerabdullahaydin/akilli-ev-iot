"""
conftest.py — pytest'in otomatik okuduğu ortak test ayarları.

KAVRAM: pytest NEDİR?
    pytest, test_ ile başlayan dosyalardaki test_ ile başlayan fonksiyonları
    bulup çalıştırır. Fonksiyonun içinde "assert kosul" yazılır; koşul yanlışsa
    test BAŞARISIZ sayılır. Çalıştırmak için (kopru klasöründe):
        .venv\\Scripts\\python.exe -m pytest -q

KAVRAM: FIXTURE
    Birçok testin ihtiyaç duyduğu hazırlık (örn. "simülatörlü bir Ev oluştur").
    Test fonksiyonu parametresine fixture'ın adını yazınca pytest onu otomatik
    hazırlayıp verir:
        def test_isik(ev):      # <- pytest, aşağıdaki ev() fixture'ını çalıştırır
            ev.isik_ayarla(seviye=50)
    "yield" ile yazılan fixture'da yield'dan önceki kısım hazırlık, sonraki
    kısım temizliktir (test bitince, başarılı da olsa başarısız da olsa çalışır).
"""

import pathlib
import sys

import pytest

# pytest normalde kopru\ klasöründen çalıştırılır ve pytest.ini sayesinde
# "akilli_ev" paketini bulur. Biri testleri başka bir klasörden (örn. proje
# kökünden) çalıştırırsa pytest.ini okunmaz; o zaman da paket bulunabilsin
# diye kopru\ klasörünü Python'un arama yoluna (sys.path) kendimiz ekliyoruz.
KOPRU_KLASORU = pathlib.Path(__file__).resolve().parent.parent
if str(KOPRU_KLASORU) not in sys.path:
    sys.path.insert(0, str(KOPRU_KLASORU))

from akilli_ev import Ev  # noqa: E402  (yol ayarından SONRA import edilmeli)
from akilli_ev.simulator import ISINMA_SN, Saat


@pytest.fixture
def saat():
    """Sahte saat: zaman sadece saat.ilerlet() ile akar."""
    return Saat(gercek=False)


@pytest.fixture
def ev(saat):
    """Sahte saatli, iki simüle kartlı bir Ev. Test bitince kapatılır.

    Zaman aşımları ve yeniden bağlanma aralığı kısa tutuldu ki testler hızlı olsun.
    """
    ev = Ev.simulator_ile(saat=saat, komut_zaman_asimi=0.2, yeniden_baglanma_araligi=0.05)
    yield ev
    ev.kapat()


@pytest.fixture
def olaylar(ev):
    """Ev'den gelen bütün olayları toplayan liste."""
    liste = []
    # list.append bir fonksiyondur; geri çağırma olarak verilebilir:
    # her olay geldiğinde listeye eklenir.
    ev.olay_dinle(liste.append)
    return liste


@pytest.fixture
def isinmis_ev(ev):
    """UNO'nun 60 sn'lik ısınması bitmiş bir Ev (sahte saat ileri sarılmış)."""
    ev.simulasyon.zamani_ilerlet(ISINMA_SN + 1)
    return ev
