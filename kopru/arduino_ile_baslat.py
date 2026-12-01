"""
arduino_ile_baslat.py — Modül 1'i (sesli asistan) Modül 1'in dosyalarını DEĞİŞTİRMEDEN
Arduino UNO'muzla (Modül 2) çalıştıran başlatıcı.

NASIL ÇALIŞTIRILIR? (DEPO KÖKÜNDE, PowerShell'de)
    .\\.venv\\Scripts\\python iot\\kopru\\arduino_ile_baslat.py sohbet       # yazarak sohbet (Ollama gerekir)
    .\\.venv\\Scripts\\python iot\\kopru\\arduino_ile_baslat.py sesli        # sesli asistan
    .\\.venv\\Scripts\\python iot\\kopru\\arduino_ile_baslat.py --kontrol    # Ollama/mikrofon GEREKMEZ:
                                                                       # birkaç komutla bağlantıyı dener
  Seçenekler:
    --backend arduino_sim | arduino   arduino_sim = donanımsız simülatör, arduino = gerçek kart
                                      (verilmezse iot\\donanim.json'daki seçim)
    --uno COM7                        portu elle ver (verilmezse otomatik aranır)
    --donanim <yol>                   başka bir eşleme dosyası (varsayılan iot\\donanim.json)
    -v                                ayrıntılı log (bağlantı, termostat kararları)
  Bir kez, takımın sanal ortamına pyserial'ı kur (gerçek kart için gerekli):
    .\\.venv\\Scripts\\python -m pip install -r iot\\kopru\\requirements.txt

NE YAPIYOR?
    Modül 1'in DeviceController sınıfı, kendisine backend verilmezse şu satırla
    bir simülasyon backend'i kurar (ev_arkadasi/devices.py):

        self.backend = backend or SimulatedBackend(self.devices)

    chat.py ve voice.py de DeviceController()'ı parametresiz oluşturuyor. Yani
    Modül 1'in koduna dokunmadan ona "şu backend'i kullan" diyemiyoruz... ama
    Python'da bir modüldeki bir ADI (burada "SimulatedBackend") program
    çalışırken başka bir şeye bağlayabiliriz. DeviceController o adı her
    çalıştığında devices modülünün içinde ARAR; bulduğu şey bizim fabrikamız
    olursa, bizim ArduinoBackend'imizi alır.

KAVRAM: MONKEYPATCH ("maymun yaması")
    Bir modülün içindeki bir adı, dosyayı değiştirmeden, program ÇALIŞIRKEN
    bellekte değiştirmek. Burada:

        import ev_arkadasi.devices as d
        orijinal = d.SimulatedBackend                 # gerçek sınıfı sakla
        d.SimulatedBackend = arduino_fabrikasi        # adı bizim fonksiyona bağla

    Önemli özellikleri:
      * DİSKE HİÇBİR ŞEY YAZILMAZ. Modül 1'in dosyaları aynen kalır; git diff boştur.
      * Yalnızca BU programın (bu sürecin) belleğinde geçerlidir. Takım arkadaşın
        Modül 1'i kendi başlatıcısıyla (baslat.bat, python -m ev_arkadasi.voice)
        çalıştırırsa her şey eskisi gibi simülasyonla çalışır.
      * Geri alınabilir: yamayi_geri_al() orijinal sınıfı yerine koyar (testler kullanır).
    Zayıf yanı: Modül 1 ileride SimulatedBackend adını değiştirir ya da
    DeviceController onu kullanmayı bırakırsa yama boşa düşer. Bu yüzden yamadan
    önce kontrol ediyoruz; uymazsa açık bir hata veriyoruz (YamaHatasi).

NEDEN BU YOL? (Modül 1'e dokunmadan)
    Kural: "Diğerlerinin kodlarına dokunma." Kalıcı ve en temiz çözüm, Modül 1
    sorumlusunun DeviceController(backend=...) ile bizim backend'imizi vermesidir;
    bunu o karar verir. O zamana kadar bu başlatıcı, iki modülü kimsenin dosyasını
    değiştirmeden birlikte çalıştırmamızı sağlar. Karttaki bağlantı, termostat
    ve hata çevirisi akilli_ev/ev_arkadasi_backend.py dosyasındadır.
"""

import argparse
import dis
import json
import logging
import os
import sys
import time
from pathlib import Path

# Bu dosya: <depo>/iot/kopru/arduino_ile_baslat.py
KOPRU_KLASORU = Path(__file__).resolve().parent
IOT_KLASORU = KOPRU_KLASORU.parent
DEPO_KOKU = IOT_KLASORU.parent


def yollari_hazirla() -> None:
    """Depo kökünü (ev_arkadasi için) ve kopru klasörünü (akilli_ev için) arama yoluna ekler.

    sys.path: Python'un "import x" denince x'i aradığı klasörlerin listesi. Bir
    betiği "python iot\\kopru\\arduino_ile_baslat.py" diye çalıştırınca listeye
    yalnızca betiğin klasörü eklenir; depo kökü eklenmez. O yüzden ev_arkadasi
    bulunamazdı. Zaten listede olanı tekrar eklemiyoruz.
    """
    for klasor in (str(DEPO_KOKU), str(KOPRU_KLASORU)):
        if klasor not in sys.path:
            sys.path.insert(0, klasor)


yollari_hazirla()

from akilli_ev.ev_arkadasi_backend import (GECERLI_BACKENDLER, DonanimAyarHatasi,  # noqa: E402
                                           backend_olustur, ortak_baglanti,
                                           ortak_baglantiyi_kapat)


class YamaHatasi(RuntimeError):
    """Modül 1'in yapısı değişmiş; SimulatedBackend yaması uygulanamıyor."""


YAMA_HATASI_METNI = (
    "Modül 1'e (ev_arkadasi/devices.py) bağlanılamadı: {sebep}\n"
    "Bu başlatıcı, Modül 1'in dosyalarına dokunmamak için yalnızca bu programın belleğinde "
    "'SimulatedBackend' adını kendi backend'imizle değiştiriyordu; Modül 1'in yapısı değişmiş "
    "görünüyor.\n"
    "Kalıcı çözüm (Modül 1 sorumlusu karar verir): DeviceController'a backend'i doğrudan vermek, "
    "örneğin:\n"
    "    from akilli_ev.ev_arkadasi_backend import backend_olustur\n"
    "    dc = DeviceController()\n"
    "    dc.backend = backend_olustur(dc.devices, yedek_sinifi=SimulatedBackend)\n"
    "ya da DeviceController(backend=...) ile kalıcı bir bağlantı eklemek.")


# =============================================================================
# YAMA (monkeypatch)
# =============================================================================
def yama_uygulandi_mi() -> bool:
    import ev_arkadasi.devices as cihazlar
    return bool(getattr(getattr(cihazlar, "SimulatedBackend", None), "_arduino_yamasi", False))


def global_ad_kullaniyor_mu(fonksiyon, ad: str) -> bool:
    """'fonksiyon' çalışırken 'ad'ı GLOBAL bir ad olarak (kendi modülünde arayarak) mı kullanıyor?

    KAVRAM: BYTECODE ve dis modülü
        Python bir fonksiyonu çalıştırmadan önce onu "bytecode" denen küçük
        komutlara çevirir. dis (disassembler) modülü bu komutları listeler. Örneğin
        "SimulatedBackend(self.devices)" satırında şu komut vardır:
            LOAD_GLOBAL  SimulatedBackend   -> "bu adı modülün global adlarında ara"
        Yamamız tam olarak bu aramayı yakalar: modüldeki adı değiştiririz, fonksiyon
        her çalıştığında yeni değeri bulur. Bu yüzden aradığımız şey LOAD_GLOBAL'dir.

    Neden __code__.co_names yetmez? co_names, fonksiyonun kullandığı global adlarla
    BİRLİKTE nitelik ve metot adlarını da içerir (ör. self.backend'deki "backend",
    sozluk.get(...)'teki "get"). Yani bir ad co_names'te var diye global olarak arandığı
    kesin değildir; ileride "self.SimulatedBackend" yazılsa bile o kontrol geçerdi.
    """
    try:
        return any(komut.opname.startswith("LOAD_GLOBAL") and komut.argval == ad
                   for komut in dis.get_instructions(fonksiyon))
    except TypeError:
        # Python koduyla yazılmamış bir fonksiyon (bytecode'u yok) ya da None
        # (sınıf/metot bulunamadı): yama işe yaramaz.
        return False


def yamayi_uygula(ayarlar: dict | None = None) -> None:
    """ev_arkadasi.devices.SimulatedBackend adını bizim fabrikamıza bağlar (yalnızca bellekte).

    ayarlar: donanim_ayarlarini_yukle() çıktısı. None ise her DeviceController
        oluşturulduğunda iot/donanim.json yeniden okunur.
    Zaten uygulanmışsa hiçbir şey yapmaz. Uygulanamıyorsa YamaHatasi.
    """
    import ev_arkadasi.devices as cihazlar

    mevcut = getattr(cihazlar, "SimulatedBackend", None)
    if getattr(mevcut, "_arduino_yamasi", False):
        return
    # Yama ancak DeviceController gerçekten bu ADI global olarak arıyorsa işe yarar
    # (global_ad_kullaniyor_mu'daki açıklamaya bak).
    if not isinstance(mevcut, type):
        raise YamaHatasi(YAMA_HATASI_METNI.format(sebep="'SimulatedBackend' sınıfı bulunamadı."))
    kurucu = getattr(getattr(cihazlar, "DeviceController", None), "__init__", None)
    if not global_ad_kullaniyor_mu(kurucu, "SimulatedBackend"):
        raise YamaHatasi(YAMA_HATASI_METNI.format(
            sebep="DeviceController artık 'SimulatedBackend' adını kullanmıyor."))

    orijinal = mevcut

    def arduino_fabrikasi(devices):
        """DeviceController 'SimulatedBackend(self.devices)' dediğinde bu çağrılır.

        Eşlenmeyen cihazlar için ORİJİNAL SimulatedBackend sınıfını yedek olarak verir.
        """
        return backend_olustur(devices, ayarlar=ayarlar, yedek_sinifi=orijinal)

    # Fonksiyona etiket yapıştırıyoruz: "bu bizim yamamız" ve "asıl sınıf bu".
    # (Python'da fonksiyonlar da nesnedir; üzerlerine özellik eklenebilir.)
    arduino_fabrikasi._arduino_yamasi = True
    arduino_fabrikasi._orijinal = orijinal
    cihazlar.SimulatedBackend = arduino_fabrikasi


def yamayi_geri_al() -> None:
    """Yamayı kaldırır: SimulatedBackend adı yeniden Modül 1'in orijinal sınıfını gösterir."""
    import ev_arkadasi.devices as cihazlar

    mevcut = getattr(cihazlar, "SimulatedBackend", None)
    if getattr(mevcut, "_arduino_yamasi", False):
        cihazlar.SimulatedBackend = mevcut._orijinal


# =============================================================================
# AYARLAR
# =============================================================================
def ayarlari_hazirla(donanim=None, *, backend=None, uno=None) -> dict:
    """iot/donanim.json'u okur ve Modül 1'in config/devices.json'una göre doğrular.

    Hatalıysa DonanimAyarHatasi (Türkçe, ne yapılacağını söyleyen mesaj).
    """
    from akilli_ev.ev_arkadasi_backend import donanim_ayarlarini_yukle, eslemeleri_dogrula
    from ev_arkadasi.config import load_json

    ayarlar = donanim_ayarlarini_yukle(donanim, backend=backend, uno_port=uno)
    cihazlar = {cihaz["id"]: cihaz for cihaz in load_json("devices.json")["devices"]}
    eslemeleri_dogrula(ayarlar["eslemeler"], cihazlar)
    return ayarlar


# =============================================================================
# --kontrol: Ollama ve mikrofon olmadan hızlı bağlantı denemesi
# =============================================================================
# Gerçek kartta DHT11'in ilk ölçümü için en fazla bu kadar beklenir (3 ölçüm aralığı).
KONTROL_SICAKLIK_BEKLEME_SN = 6.0


def kontrol_calistir(ayarlar: dict, yaz=print) -> int:
    """Modül 1'in DeviceController + ToolExecutor'ı ile birkaç komut çalıştırır.

    Yapay zekânın kullandığı yolun AYNISI (ToolExecutor.call) kullanılır; yalnızca
    dil modeli yerine komutları biz veriyoruz. Her adımı ekrana yazar; hepsi
    beklendiği gibiyse 0, değilse 1 döndürür.
    """
    from ev_arkadasi.devices import DeviceController
    from ev_arkadasi.tools import ToolExecutor

    from akilli_ev.__main__ import durum_metni
    from akilli_ev.ev_arkadasi_backend import ArduinoBackend
    from akilli_ev.termostat import sicaklik_oku

    yaz("=== Arduino bağlantı kontrolü (Ollama ve mikrofon gerekmez) ===")
    yaz(f"Backend: {ayarlar['backend']}   Eşleme dosyası: {ayarlar['dosya']}")
    dc = DeviceController()               # yama sayesinde ArduinoBackend alır
    if not isinstance(dc.backend, ArduinoBackend):
        yaz("HATA: Yama uygulanmamış; DeviceController hâlâ SimulatedBackend kullanıyor.")
        return 1
    try:
        ev = dc.backend.ev
    except Exception as hata:             # DeviceError: kartlara bağlanılamadı
        yaz(f"HATA: Kartlara bağlanılamadı: {hata}")
        return 1

    araclar = ToolExecutor(dc, None)      # None: hafıza (Memory) kullanılmıyor
    basarisizlar = []

    def dene(aciklama: str, ad: str, argumanlar: dict) -> dict:
        sonuc = araclar.call(ad, argumanlar)
        etiket = "TAMAM" if sonuc.get("ok") else "HATA "
        yaz(f"[{etiket}] {aciklama}")
        yaz(f"         {ad}({json.dumps(argumanlar, ensure_ascii=False)}) -> "
            f"{json.dumps(sonuc, ensure_ascii=False)}")
        if not sonuc.get("ok"):
            basarisizlar.append(aciklama)
        return sonuc

    def kontrol_et(aciklama: str, kosul: bool, ayrinti: str | None = None) -> None:
        yaz(f"[{'TAMAM' if kosul else 'HATA '}] {aciklama}")
        if ayrinti:
            yaz(f"         {ayrinti}")
        if not kosul:
            basarisizlar.append(aciklama)

    # Hangi cihaz hangi türde eşlenmiş? ("isik" -> "salon_isik")
    turler = {esleme["tur"]: cihaz_id for cihaz_id, esleme in dc.backend.eslemeler.items()}

    dene("Cihaz listesi", "list_devices", {})

    if "isik" in turler:
        isik = dc.devices[turler["isik"]]
        argumanlar = {"device_id": isik["id"], "on": True}
        if isik.get("dimmable"):
            argumanlar["brightness"] = 60
        dene(f"{isik['name']} aç (UNO şerit LED)", "set_light", argumanlar)
        dene(f"{isik['name']} durumu", "get_device_status", {"device_id": isik["id"]})
        dene(f"{isik['name']} kapat", "set_light", {"device_id": isik["id"], "on": False})

    sim = ev.simulasyon
    if "sicaklik" in turler:
        if sim is not None:
            yaz("(Simülasyon: oda sıcaklığı 18 °C yapılıyor; UNO bunu ~2 sn'de bir ölçer.)")
            sim.uno.sicaklik_ayarla(18.0)
            sim.zamani_ilerlet(2.5)
            bitis = time.monotonic() + 5.0
            while time.monotonic() < bitis and sicaklik_oku(ev) != 18.0:
                time.sleep(0.05)
        elif ev.uno is not None and ev.uno.bagli:
            # Gerçek kart: UNO, DHT11'i açılıştan ~2 sn sonra ilk kez okur (sonra 2 sn'de
            # bir). Port az önce açıldıysa (port açılınca kart yeniden başlar) ilk
            # ölçümü biraz bekleyelim; yoksa sağlam bir sensör "okunamadı" görünür.
            bitis = time.monotonic() + KONTROL_SICAKLIK_BEKLEME_SN
            while time.monotonic() < bitis and sicaklik_oku(ev) is None:
                time.sleep(0.1)
        sonuc = dene("Sıcaklık (UNO DHT11)", "get_temperature", {"device_id": turler["sicaklik"]})
        if sonuc.get("ok"):
            # DİKKAT: get_temperature, sıcaklık OKUNAMASA da ok:true döner (değer null
            # olur). Araç "çalıştı" ama ölçüm yok: kabul testi için bu bir başarısızlıktır.
            # Sebebi (UNO yok, DHT11 arızalı...) cihaz durumundaki "hata" alanındadır.
            deger = sonuc.get("temperature_c")
            if deger is not None:
                kontrol_et(f"Sıcaklık değeri okundu ({deger} °C)", True)
            else:
                durum = araclar.call("get_device_status", {"device_id": turler["sicaklik"]})
                sebep = (durum.get("state") or {}).get("hata") or "sebebi bilinmiyor."
                kontrol_et("Sıcaklık değeri okunamadı", False, sebep)

    if "termostat" in turler:
        termostat = dc.devices[turler["termostat"]]
        hedef = min(max(24, termostat.get("min_c", 16)), termostat.get("max_c", 28))
        sonuc = dene(f"Termostat hedefi {hedef} °C (sıcaklık takibi + şerit uyarısı)",
                     "set_target_temperature", {"device_id": termostat["id"], "celsius": hedef})
        durum = dene("Termostat durumu", "get_device_status", {"device_id": termostat["id"]})
        if sonuc.get("ok") and durum.get("ok"):
            # Aynı tuzak: set_target_temperature yalnızca HEDEFİ doğrular. Termostat
            # sıcaklığı okuyamasa ya da şeride ulaşamasa da ok:true döner; sorun
            # yalnızca bilgi alanlarında ("hata", "not", sicaklik_c: null) görünür.
            bilgi = durum.get("state") or {}
            sorun = bilgi.get("hata")
            if not sorun and bilgi.get("sicaklik_c") is None:
                sorun = bilgi.get("not") or "Termostat sıcaklığı okuyamıyor."
            kontrol_et("Termostat sıcaklığı okuyor ve karta ulaşıyor", not sorun, sorun)
        if sim is not None and sonuc.get("ok"):
            # 18 °C < hedef - 0,5: oda "soğuk" sayılmalı ve (şerit kapalıysa) mavi uyarı yanmalı.
            kontrol_et(f"Simülasyonda 18 °C < {hedef} °C: oda 'soğuk' bulundu",
                       durum.get("state", {}).get("durum") == "soguk")
            rgb = (ev.durum(tazele=True)["uno"]["durum"] or {}).get("rgb")
            kontrol_et("Şerit mavi uyarı rengine döndü", rgb == [0, 80, 255], f"rgb = {rgb}")

    # Eşlenmemiş bir ışık: Modül 1'in kendi simülasyonunda çalışmaya devam etmeli (hibrit).
    for cihaz_id, cihaz in dc.devices.items():
        if cihaz["type"] == "light" and cihaz_id not in dc.backend.eslemeler:
            dene(f"{cihaz['name']} aç (eşlenmemiş: Modül 1 simülasyonu)", "set_light",
                 {"device_id": cihaz_id, "on": True})
            break

    for senaryo_id in dc.scenes:
        dene(f"Senaryo: {senaryo_id}", "run_scene", {"scene_id": senaryo_id})

    yaz("")
    yaz(durum_metni(ev.durum(tazele=True)))
    yaz("")
    if basarisizlar:
        yaz(f"KONTROL BAŞARISIZ ({len(basarisizlar)} adım): {', '.join(basarisizlar)}")
        return 1
    yaz("KONTROL BAŞARILI: bütün adımlar beklendiği gibi çalıştı.")
    return 0


# =============================================================================
# PENCERE KAPANIRKEN TEMİZLİK (yalnızca Windows)
# =============================================================================
# SORUN: main()'in sonundaki "finally" ve atexit, yalnızca Python KENDİ kapanış
# adımlarını yaparken çalışır (normal çıkış, Ctrl+C, Python hatası). Asistan
# penceresi sağ üstteki X ile kapatılırsa ya da Ctrl+Break'e basılırsa Windows
# programı bu adımlar olmadan bitirir. Termostat o an uyarı şeridini (mavi/kırmızı)
# yakmışsa şerit YANIK kalırdı: UNO'nun firmware'inde "bilgisayar sustu, şeridi
# söndür" diyen bir zaman aşımı yok.
#
# ÇÖZÜM: Windows, böyle bir "konsol olayı" olunca programa haber verebilir.
# kernel32.dll'deki SetConsoleCtrlHandler ile bir işleyici fonksiyon kaydederiz;
# Windows olay anında bu fonksiyonu AYRI bir thread'de çağırır ve pencere
# kapanırken programa yaklaşık 5 sn tanır. İşleyici temizliği HEMEN, orada yapar.
#
# KAVRAM: ctypes
#     Python'un standart modülü; Windows'un C ile yazılmış DLL fonksiyonlarını
#     Python'dan çağırmayı sağlar. WINFUNCTYPE, Python fonksiyonumuzu Windows'un
#     çağırabileceği bir C fonksiyonuna "sarar" (geri çağırma / callback).
#
# SINIR: Görev Yöneticisi'nden "Görevi sonlandır", elektrik kesilmesi ya da
# bilgisayarın çökmesi programa HİÇ haber vermez; o durumlarda uyarı şeridi yine yanık
# kalabilir. Bunu ancak kartın kendisi (firmware'de bir zaman aşımı) çözebilir.

# Windows'un konsol olay numaraları (Microsoft belgelerindeki CTRL_..._EVENT sabitleri)
KONSOL_CTRL_C = 0
KONSOL_OLAYLARI = {0: "Ctrl+C", 1: "Ctrl+Break", 2: "pencere kapatıldı",
                   5: "oturum kapatılıyor", 6: "bilgisayar kapanıyor"}

# Kayıtlı işleyici (ctypes nesnesi). Bir değişkende SAKLAMAK zorundayız: Python'da
# hiçbir değişkenin göstermediği nesneyi çöp toplayıcı siler; Windows silinmiş bir
# fonksiyonu çağırmaya kalkarsa program çöker.
_konsol_isleyicisi = None
_birakilan_isleyiciler = []     # kaydı kaldırılmış ama silinmemiş işleyiciler (aşağıya bak)


def konsol_olayi_isle(olay: int) -> bool:
    """Windows bir konsol olayı gönderdiğinde (ayrı bir thread'de) çağrılır.

    Ctrl+C: hiçbir şey yapmaz, False döner. Windows sıradaki işleyiciye geçer:
        Python'un kendi işleyicisi KeyboardInterrupt üretir ve main()'deki
        finally temizliği yapar (programın normal kapanış yolu).
    Diğerleri (Ctrl+Break, pencere X, oturum kapatma, bilgisayarı kapatma):
        ortak bağlantıyı BURADA, hemen kapatır: termostat durur (uyarı şeridi söner),
        portlar kapanır. Sonra False döner; Windows programı yine sonlandırır.
        (Pencere kapanırken True dönmek de programı kurtarmaz; Windows yine kapatır.)
    Hiçbir hata dışarı sızmaz: bu fonksiyonu Python değil Windows çağırıyor.
    """
    if olay == KONSOL_CTRL_C:
        return False
    try:
        if olay == 1:      # Ctrl+Break: pencere açık kalıyor, kullanıcı mesajı görür
            print("\n[Arduino] Ctrl+Break: uyarı şeridi söndürülüyor, kart bağlantısı kapanıyor...",
                  flush=True)
        ortak_baglantiyi_kapat()
    except Exception:
        logging.getLogger("akilli_ev").exception(
            "Kapanış temizliği yapılamadı (%s)", KONSOL_OLAYLARI.get(olay, olay))
    return False


def konsol_kapanisini_yakala() -> bool:
    """Windows'ta konsol olay işleyicisini kaydeder. Kaydedildiyse True.

    Windows dışında ya da zaten kayıtlıysa hiçbir şey yapmaz (False / True).
    """
    global _konsol_isleyicisi
    if _konsol_isleyicisi is not None:
        return True
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    # Windows'un beklediği imza: BOOL WINAPI HandlerRoutine(DWORD olay)
    isleyici_turu = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    isleyici = isleyici_turu(lambda olay: konsol_olayi_isle(olay))
    # Kendi WinDLL nesnemiz: ctypes.windll.kernel32'nin ayarlarını (argtypes) değiştirip
    # aynı programdaki başka kodları (Modül 1'in kütüphaneleri) etkilemeyelim.
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.SetConsoleCtrlHandler.argtypes = (isleyici_turu, wintypes.BOOL)
    kernel32.SetConsoleCtrlHandler.restype = wintypes.BOOL
    if not kernel32.SetConsoleCtrlHandler(isleyici, True):
        logging.getLogger("akilli_ev").warning(
            "Pencere kapatma olayı yakalanamadı (SetConsoleCtrlHandler hata kodu %s); "
            "asistandan Ctrl+C ile çık.", ctypes.get_last_error())
        return False
    _konsol_isleyicisi = (kernel32, isleyici_turu, isleyici)
    return True


def konsol_kapanisini_birak() -> None:
    """konsol_kapanisini_yakala()'nın kaydını geri alır (main() biterken).

    Kaydı kaldırdığımız an Windows işleyiciyi başka bir thread'de hâlâ çalıştırıyor
    olabilir (ör. kullanıcı pencereyi tam program biterken kapattı). Bu yüzden ctypes
    nesnesini silmiyoruz, _birakilan_isleyiciler listesinde saklıyoruz; çalışmakta
    olan bir fonksiyonun belleği silinirse program çökerdi. (Birkaç baytlık bir bedel.)
    """
    global _konsol_isleyicisi
    if _konsol_isleyicisi is None:
        return
    kernel32, _, isleyici = _konsol_isleyicisi
    kernel32.SetConsoleCtrlHandler(isleyici, False)
    _birakilan_isleyiciler.append(_konsol_isleyicisi)
    _konsol_isleyicisi = None


# =============================================================================
# GİRİŞ NOKTASI
# =============================================================================
def _gunlugu_hazirla(ayrintili: bool) -> None:
    """Yalnızca köprünün (akilli_ev) loglarını ekrana yazdırır.

    Kök (root) logger'a dokunmuyoruz; Modül 1'in kullandığı kütüphanelerin log
    ayarları değişmesin.
    """
    kayitci = logging.getLogger("akilli_ev")
    if not kayitci.handlers:
        isleyici = logging.StreamHandler()
        isleyici.setFormatter(logging.Formatter("  [arduino %(levelname)s] %(message)s"))
        kayitci.addHandler(isleyici)
    kayitci.setLevel(logging.INFO if ayrintili else logging.WARNING)
    kayitci.propagate = False


def main(argv=None) -> int:
    ayristirici = argparse.ArgumentParser(
        prog="arduino_ile_baslat.py",
        description="Modül 1'i (sesli asistan) Modül 2'nin Arduino UNO ile başlatır.")
    ayristirici.add_argument("mod", nargs="?", choices=("sohbet", "sesli"),
                             help="sohbet: yazarak (python -m ev_arkadasi.chat), sesli: sesli asistan")
    ayristirici.add_argument("--kontrol", action="store_true",
                             help="Ollama/mikrofon olmadan birkaç komutla bağlantıyı dene")
    ayristirici.add_argument("--backend", choices=GECERLI_BACKENDLER,
                             help="arduino_sim (donanımsız) veya arduino (gerçek kart)")
    ayristirici.add_argument("--uno", help="UNO'nun portu, örn. COM7")
    ayristirici.add_argument("--donanim", help="eşleme dosyası (varsayılan iot\\donanim.json)")
    ayristirici.add_argument("-v", "--ayrintili", action="store_true", help="ayrıntılı log")
    argumanlar = ayristirici.parse_args(argv)
    if argumanlar.kontrol == (argumanlar.mod is not None):
        ayristirici.error("ya bir mod (sohbet / sesli) ya da --kontrol ver (ikisi birden değil)")

    _gunlugu_hazirla(argumanlar.ayrintili)
    try:
        ayarlar = ayarlari_hazirla(argumanlar.donanim, backend=argumanlar.backend,
                                   uno=argumanlar.uno)
    except DonanimAyarHatasi as hata:
        print(f"Donanım ayarı hatalı: {hata}")
        return 2
    except ImportError as hata:
        print(f"Modül 1 (ev_arkadasi) yüklenemedi: {hata}\n"
              f"Depo kökünde kurulum: .venv\\Scripts\\python -m pip install -r requirements.txt")
        return 1

    try:
        yamayi_uygula(ayarlar)
    except YamaHatasi as hata:
        print(hata)
        return 1

    try:
        # Pencere X ile kapatılırsa / Ctrl+Break'e basılırsa da uyarı şeridi sönsün
        # (yukarıdaki "PENCERE KAPANIRKEN TEMİZLİK" bölümü).
        konsol_kapanisini_yakala()

        # Bağlantıyı HEMEN arka planda başlat. Bağlantı, Modül 1'in modülleri içe
        # aktarılırken (import) ilerler. Sonra Modül 1, DeviceController()'ı
        # oluştururken (yamanın çağırdığı backend_olustur() içinde) bağlantıyı en
        # fazla baglanti_bekleme_sn bekler. Sesli asistan Whisper'ı ve dil modelini
        # bu beklemeden SONRA yükler (voice.py'de DeviceController() satırı model
        # yüklemesinden önce gelir); yani modeller yüklenirken bağlanmıyoruz,
        # kazanç yalnızca import süresi kadardır.
        ortak_baglanti(ayarlar).baglanmayi_baslat()
        portlar = ayarlar["portlar"]
        if ayarlar["backend"] == "arduino":
            # Port seçme sırası köprüdekiyle aynı: önce donanim.json / --uno,
            # sonra ortam değişkeni (AKILLI_EV_UNO_PORT), ikisi de yoksa otomatik
            # arama. Ekrana da gerçekten kullanılacak olanı yaz.
            uno_port = portlar["uno"] or os.environ.get("AKILLI_EV_UNO_PORT") or "otomatik"
            print(f"[Arduino] Gerçek kart: UNO={uno_port}")
        else:
            print("[Arduino] Donanımsız simülatör (arduino_sim). Gerçek kart için: --backend arduino")

        if argumanlar.kontrol:
            return kontrol_calistir(ayarlar)
        try:
            if argumanlar.mod == "sohbet":
                from ev_arkadasi import chat as giris
            else:
                from ev_arkadasi import voice as giris
        except ImportError as hata:
            print(f"Modül 1'in kütüphaneleri eksik: {hata}\n"
                  f"Depo kökünde kurulum: .venv\\Scripts\\python -m pip install -r requirements.txt")
            return 1
        try:
            giris.main()
        except ConnectionError as hata:
            # Modül 1'in kullandığı ollama kütüphanesi, dil modeli sunucusuna (Ollama)
            # ulaşamayınca Python'un yerleşik ConnectionError hatasını fırlatır. Uzun,
            # İngilizce bir hata dökümü (traceback) yerine ne yapılacağını söyleyelim.
            # (Bu Modül 1'in davranışı; onun dosyalarına dokunmadan burada karşılıyoruz.)
            print(f"\nDil modeline (Ollama) ya da başka bir sunucuya bağlanılamadı: {hata}\n"
                  f"Ollama'nın kurulu ve açık olduğundan emin ol (depo kökündeki README > "
                  f"Kurulum), sonra asistanı yeniden başlat.")
            return 1
        return 0
    finally:
        # Termostatı durdur (uyarı şeridi sönsün) ve portu kapat. (atexit de
        # yapardı; burada açıkça çağırmak sırayı garanti eder.)
        ortak_baglantiyi_kapat()
        konsol_kapanisini_birak()
        yamayi_geri_al()


if __name__ == "__main__":
    sys.exit(main())
