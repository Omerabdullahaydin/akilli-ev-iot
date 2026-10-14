"""
akilli_ev paketi — Laptop (beyin) ile Arduino kartları arasındaki köprü.

__init__.py NEDİR?
    Bir klasörün Python "paketi" sayılması için içinde __init__.py bulunur.
    "import akilli_ev" yazıldığında ilk çalışan dosya budur. Burada paketin
    en çok kullanılan parçalarını öne çıkarıyoruz; böylece kullanan kişi
        from akilli_ev import Ev
    yazabilir (uzun hâli: from akilli_ev.ev import Ev).

PAKETİN DOSYALARI (okuma sırası önerisi)
    hatalar.py    -> bütün hata türleri
    protokol.py   -> PROTOKOL.md'nin Python hâli (kodla / çöz / doğrula)
    simulator.py  -> donanımsız deneme için sahte NANO ve UNO
    tasima.py     -> baytları taşıyan katman (seri port veya simülatör)
    dugum.py      -> tek bir kartla konuşma (thread, id, ack, tekrar deneme)
    ev.py         -> dış dünyaya açılan Ev sınıfı (cephe)
    komutlar.py   -> yapay zekâ / mobil için izin listesi
    __main__.py   -> "python -m akilli_ev" ile açılan komut satırı
"""

from . import hatalar, komutlar, protokol
from .ev import Ev
from .simulator import Saat

# __all__: "from akilli_ev import *" yazılırsa hangi adların gelmesi gerektiği.
__all__ = ["Ev", "Saat", "hatalar", "komutlar", "protokol"]

__version__ = "1.0.0"
