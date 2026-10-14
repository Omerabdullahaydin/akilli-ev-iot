"""
ornek_kullanim.py — Diğer modüller (yapay zekâ, mobil API, senaryo motoru)
köprüyü NASIL kullanır? Kısa, çalışan bir örnek.

ÇALIŞTIRMA (kopru klasöründe, PowerShell):
    .venv\\Scripts\\python.exe ornek_kullanim.py

Simülatörle çalışır; donanım gerekmez. Gerçek kartlarla denemek için
Ev.simulator_ile() yerine Ev.seri_porttan() yazman yeterli (o zaman
"ev.simulasyon" kısmını sil, çünkü gerçek evde sahte sensör yok).

OKURKEN DİKKAT ET:
  1) Ev nasıl açılıp kapatılıyor ('with' bloğu)
  2) Olaylar nasıl dinleniyor (olay_dinle + geri çağırma fonksiyonu)
  3) Yapay zekâ komutları NEDEN doğrudan değil komutlar.calistir ile gönderiyor
  4) Hatalar nasıl yakalanıyor (try/except)
"""

import time

from akilli_ev import Ev, komutlar
from akilli_ev.hatalar import (AkilliEvHatasi, GecersizArguman, IzinYok, KomutReddedildi,
                               OnayGerekli, ZamanAsimi)


def olay_geldi(olay: dict) -> None:
    """Her olayda köprü bu fonksiyonu çağırır (olay dağıtıcı thread'inde).

    Gerçek projede burada senaryo motoru karar verir; örneğin:
      * "approach" -> sesli asistan "Hoş geldiniz, şifrenizi söyler misiniz?"
      * "intrusion" -> mobil uygulamaya bildirim + siren
      * "alarm" (gas) -> mobil uygulamaya acil bildirim
    """
    print(f"   [OLAY] {olay}")


def yapay_zeka_karari_uygula(ev: Ev, ad: str, argumanlar: dict, kullanici_onayi: bool = False) -> None:
    """Modül 1'in (yapay zekâ) bir kararı nasıl uygulayacağını gösterir."""
    try:
        komutlar.calistir(ev, ad, argumanlar, onaylandi=kullanici_onayi)
        print(f"   {ad} {argumanlar} -> uygulandı")
    except IzinYok:
        print(f"   {ad} -> izin listesinde yok, uygulanmadı")
    except GecersizArguman as hata:
        print(f"   {ad} -> argüman hatalı: {hata}")
    except OnayGerekli:
        print(f"   {ad} -> kritik komut; kullanıcıya 'Emin misiniz?' diye sorulmalı")
    except KomutReddedildi as hata:
        print(f"   {ad} -> kart reddetti: {hata.err}")
    except ZamanAsimi:
        print(f"   {ad} -> kart cevap vermedi")
    except AkilliEvHatasi as hata:      # yukarıdakilerin dışında kalan her şey
        print(f"   {ad} -> hata: {hata}")


def main() -> None:
    print("1) Ev'i simülatörle başlatıyorum...")
    # 'with' bloğu bitince ev.kapat() otomatik çağrılır (hata olsa bile).
    with Ev.simulator_ile() as ev:
        ev.olay_dinle(olay_geldi)

        print("2) Doğrudan Ev metotları (mobil API veya senaryo motoru böyle kullanabilir):")
        ev.isik_ayarla(seviye=70)
        ev.rgb_ayarla(255, 80, 0)        # turuncu
        ev.fan_ayarla(40)
        ev.lcd_yaz("Hoş geldiniz", "Akıllı Ev")
        print("   ışık, RGB, fan ve LCD ayarlandı")

        print("3) Yapay zekâ kararları (izin listesi üzerinden):")
        yapay_zeka_karari_uygula(ev, "perde_ayarla", {"konum": 50})
        yapay_zeka_karari_uygula(ev, "isik_ayarla", {"seviye": 150})        # hatalı değer
        yapay_zeka_karari_uygula(ev, "kapiyi_patlat", {})                   # uydurma komut
        yapay_zeka_karari_uygula(ev, "kilit", {"acik": True})               # onaysız kritik
        yapay_zeka_karari_uygula(ev, "kilit", {"acik": True}, kullanici_onayi=True)

        print("4) Simülasyonda gaz kaçağı (sahte sensörler sadece simülasyonda var):")
        sim = ev.simulasyon
        sim.zamani_ilerlet(61)           # UNO'nun 60 sn ısınmasını atla
        sim.uno.gaz_ayarla(750)          # MQ-2 yüksek değer okusun
        time.sleep(0.3)                  # olayların ekrana düşmesi için kısa bekleme
        print("   NANO'daki 'alarmı sustur' butonuna basılıyor...")
        sim.nano.buton_bas("silence")    # köprü UNO'ya silence'ı kendisi gönderir
        time.sleep(0.3)

        print("5) Evin durumu:")
        durum = ev.durum(tazele=True)
        print("   NANO:", durum["nano"]["durum"])
        print("   UNO alarmlar:", durum["uno"]["durum"]["alarms"],
              "susturuldu:", durum["uno"]["durum"]["silenced"])

        print("6) Dil modeline verilecek araç listesinden ilk ikisi:")
        for arac in komutlar.llm_arac_tanimlari()[:2]:
            print("  ", arac["name"], "-", arac["description"])
    print("Bitti; bağlantılar kapatıldı.")


# Bu dosya doğrudan çalıştırılırsa main()'i çağır.
if __name__ == "__main__":
    main()
