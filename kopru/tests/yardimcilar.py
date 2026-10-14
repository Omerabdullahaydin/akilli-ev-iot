"""
yardimcilar.py — Birden çok test dosyasının kullandığı küçük yardımcı fonksiyonlar.

Neden gerekli? Köprü arka planda thread'lerle çalışır: bir komut gönderince
sonucu (olay, durum) birkaç milisaniye SONRA, başka bir thread'de oluşur.
Test, "olay geldi mi?" diye hemen bakarsa henüz gelmemiş olabilir. bekle()
fonksiyonu, koşul doğru olana kadar kısa aralıklarla tekrar bakar.

DİKKAT: Buradaki bekleme GERÇEK zamandır ama çok kısadır (genelde birkaç ms).
Simülasyondaki uzun süreler (60 sn ısınma, 5 dk susturma) gerçek beklemeyle
değil, sahte saatin ilerlet() fonksiyonuyla geçilir.
"""

import time


def bekle(kosul, sure: float = 2.0) -> bool:
    """kosul() True dönene kadar en fazla 'sure' saniye bekler.

    kosul: parametresiz, True/False döndüren bir fonksiyon.
    Döndürdüğü: süre içinde True olduysa True.

    Testlerde genelde "lambda" ile çağrılır:
        bekle(lambda: sim.isik == 80)
    lambda, tek satırlık İSİMSİZ bir fonksiyon yazmanın kısa yoludur. Yukarıdaki
    satır şununla aynıdır:
        def kosul():
            return sim.isik == 80
        bekle(kosul)
    Koşulu hemen hesaplayıp True/False vermek işe yaramazdı; bekle() onu
    TEKRAR TEKRAR hesaplayabilmeli. Bu yüzden değeri değil, fonksiyonu veriyoruz.
    """
    bitis = time.monotonic() + sure
    while time.monotonic() < bitis:
        if kosul():
            return True
        time.sleep(0.005)
    return kosul()


def olay_var_mi(olaylar: list, ad: str, **alanlar) -> bool:
    """Olay listesinde adı 'ad' olan ve verilen alanları taşıyan bir olay var mı?

    Örnek: olay_var_mi(olaylar, "alarm", kind="gas", on=True)
    """
    for olay in olaylar:
        if olay.get("name") != ad:
            continue
        hepsi_uyuyor = True
        for anahtar, deger in alanlar.items():
            if olay.get(anahtar) != deger:
                hepsi_uyuyor = False
        if hepsi_uyuyor:
            return True
    return False


def olaylari_suz(mesajlar: list, ad: str | None = None) -> list:
    """Mesaj listesinden yalnızca event'leri (istenirse belirli adlı olanları) seçer."""
    sonuc = []
    for mesaj in mesajlar:
        if mesaj.get("type") != "event":
            continue
        if ad is not None and mesaj.get("name") != ad:
            continue
        sonuc.append(mesaj)
    return sonuc
