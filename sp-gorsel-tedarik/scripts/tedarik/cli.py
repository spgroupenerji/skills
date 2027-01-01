"""sp-gorsel-tedarik komut satırı: ara, toplu-ara, indir, onayla, denetle, kaynaklar."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from . import guvenlik, indirici, manifest, renk, yonlendirme
from .hata import AracHatasi
from .kaynaklar import KAYNAKLAR
from .model import Aday, AramaIstegi, Varyant
from .ortak import (
    anahtar_ortamdan,
    atomik_yaz,
    env_dosyasini_yukle,
    gorsel_dogrula,
    host_guvenli,
    html_kacir,
    ikili_istek,
    metin_temizle,
    slug_uret,
    taban_ortamdan,
)
from .sabitler import (
    AZAMI_ADET,
    ASGARI_GENISLIK,
    AZAMI_GENISLIK,
    AZAMI_GORSEL_BAYT,
    CIKIS_ANAHTAR,
    CIKIS_API,
    CIKIS_BULUNAMADI,
    CIKIS_DOGRULAMA,
    CIKIS_KAYNAK,
    CIKIS_KULLANIM,
    CIKIS_TAMAM,
    CIKIS_TICARI,
    CIKIS_UYUM,
    KATEGORILER,
    KAYNAK_TARAYICI,
    LISANS_KAMU_MALI,
    LISANS_SERBEST_TICARI,
    MANIFEST_ADI,
    TARAYICI_YONTEMLERI,
    TICARI_ENGELLI,
    VARSAYILAN_ADET,
    VARSAYILAN_GENISLIKLER,
    VARSAYILAN_KALITE,
    VARSAYILAN_KLASOR,
    YEREL_ONAY,
    YONLER,
)

AÇIKLAMA = (
    "sp-gorsel-tedarik — ticari güvenli görsel tedariki, lisans kaydı, büyütme ve webp dönüştürme aracı.\n\n"
    "Çıkış kodları: 0 tamam, 2 kullanım hatası, 3 API anahtarı yok/geçersiz, 4 sonuç yok, "
    "5 API/ağ hatası, 6 doğrulama/Pillow hatası, 7 uyum/tetikleyici hatası, 8 ticari/hotlink/onay riski, "
    "9 kullanılabilir kaynak yok.\n"
    "Sınırlar: --adet 1-30, --genislikler 320-3840, --kalite 1-100, görsel 30 MB, toplu plan en fazla 12 kalem."
)


class _TurkceParser(argparse.ArgumentParser):
    """Argparse hatalarını İngilizce metin yerine Türkçe JSON hatasına çevirir."""

    def error(self, message: str) -> None:
        raise AracHatasi(CIKIS_KULLANIM, "Kullanım hatası.", message)


def _gorunen_ad(ad: str) -> str:
    return {
        "pexels": "Pexels",
        "pixabay": "Pixabay",
        "unsplash": "Unsplash",
        "openverse": "Openverse",
        "wikimedia": "Wikimedia Commons",
        KAYNAK_TARAYICI: "Tarayıcı",
    }.get(ad, ad.title())


def _json_yaz(veri: Any, akis: Any = None) -> None:
    akis = akis or sys.stdout
    akis.write(json.dumps(veri, ensure_ascii=False, separators=(",", ":")) + "\n")
    akis.flush()


def _kaynaklari_coz(kaynak_arg: str, kategori: str) -> tuple[tuple[str, ...], bool]:
    """--kaynak değerini kaynak listesine çevirir; ikinci değer açık seçim mi?"""
    ham = (kaynak_arg or "auto").strip().lower()
    if ham in ("auto", "otomatik", ""):
        kullanilabilir = {
            ad for ad, tanim in KAYNAKLAR.items()
            if not tanim.anahtar_ortami or anahtar_ortamdan(tanim.anahtar_ortami)
        }
        secilen = yonlendirme.otomatik_sec(kategori, kullanilabilir)
        if not secilen:
            raise AracHatasi(CIKIS_KAYNAK, "Kullanılabilir kaynak yok; API anahtarlarını veya ağı kontrol et.")
        return secilen, False
    adlar = tuple(parca.strip() for parca in ham.split(",") if parca.strip())
    bilinmeyen = [ad for ad in adlar if ad not in KAYNAKLAR]
    if bilinmeyen:
        raise AracHatasi(CIKIS_KULLANIM, f"Bilinmeyen kaynak: {', '.join(bilinmeyen)}.", ", ".join(KAYNAKLAR))
    return adlar, True


def _gorsel_anahtari(aday: Aday) -> str:
    if not aday.varyantlar:
        return f"{aday.kaynak}:{aday.kimlik}"
    from urllib.parse import urlsplit
    parca = urlsplit(max(aday.varyantlar, key=lambda varyant: varyant.genislik).url)
    return f"{parca.netloc.lower()}{parca.path}"


BICIM_ONCELIK = {"jpg": 0, "webp": 1, "png": 2}


def _aday_dict(aday: Aday, tanim: Any, ticari: dict[str, Any]) -> dict[str, Any]:
    if not aday.varyantlar:
        buyuk = kucuk = ""
    else:
        buyuk = max(aday.varyantlar, key=lambda varyant: (varyant.genislik, -BICIM_ONCELIK.get(varyant.bicim, 3))).url
        kucuk = min(aday.varyantlar, key=lambda varyant: (varyant.genislik, BICIM_ONCELIK.get(varyant.bicim, 3))).url
    return {
        "kaynak": aday.kaynak,
        "kimlik": str(aday.kimlik),
        "baslik": metin_temizle(aday.baslik, 90) or metin_temizle(aday.aciklama, 90) or "adsiz",
        "genislik": aday.genislik,
        "yukseklik": aday.yukseklik,
        "lisans": {
            "ad": aday.lisans_adi,
            "sinif": aday.lisans_sinifi,
            "atif": tanim.atif_zorunlu,
            "api_atif_beklenir": tanim.atif_api_beklenir,
        },
        "ticari": ticari,
        "gorsel": {"indir": buyuk, "kucuk": kucuk},
        "sayfa": aday.sayfa_url,
        "atif_html": indirici.atif_html_uret(
            aday, _gorunen_ad(tanim.ad), tanim.atif_zorunlu or tanim.atif_api_beklenir
        ),
        "yerel_indirme": tanim.yerel_indirme,
        "renk": aday.ek.get("renk") or None,
    }


def _yon_uygun(aday: Aday, yon: str | None) -> bool:
    """Kaynak API'si yön filtresini uygulamadıysa sonucu oranla süzer."""
    if not yon or not aday.genislik or not aday.yukseklik:
        return True
    oran = aday.genislik / aday.yukseklik
    if yon == "landscape":
        return oran >= 1.05
    if yon == "portrait":
        return oran <= 0.95
    if yon == "squarish":
        return 0.8 <= oran <= 1.25
    return True


def _adaylari_suz(
    adaylar: list[Aday],
    istek: AramaIstegi,
    tanim: Any,
    gorulen: set[str],
) -> list[dict[str, Any]]:
    """Adayları genişlik, yön, ticari risk ve tekrar süzgecinden geçirip normalize eder."""
    sonuc: list[dict[str, Any]] = []
    for aday in adaylar:
        if istek.min_genislik and aday.genislik < istek.min_genislik:
            continue
        if not _yon_uygun(aday, istek.yon):
            continue
        ticari = guvenlik.ticari_degerlendir(aday)
        if ticari.get("durum") == TICARI_ENGELLI:
            continue
        anahtar_url = _gorsel_anahtari(aday)
        if anahtar_url in gorulen:
            continue
        gorulen.add(anahtar_url)
        sonuc.append(_aday_dict(aday, tanim, ticari))
    return sonuc


def _kaynak_adaylari(
    ad: str, tanim: Any, istek: AramaIstegi, zorunlu: bool, uyarilar: list[dict[str, Any]]
) -> list[Aday] | None:
    """Tek kaynağın anahtarını denetler ve adaylarını getirir; atlanacaksa None döner."""
    anahtar = anahtar_ortamdan(tanim.anahtar_ortami)
    if tanim.anahtar_ortami and not anahtar:
        if zorunlu:
            raise AracHatasi(CIKIS_ANAHTAR, f"{ad}: API anahtarı yok ({tanim.anahtar_ortami}).")
        uyarilar.append({"kaynak": ad, "kod": CIKIS_ANAHTAR, "mesaj": f"anahtar yok ({tanim.anahtar_ortami})"})
        return None
    if ad == "openverse" and not anahtar_ortamdan("OPENVERSE_API_TOKEN"):
        uyarilar.append({
            "kaynak": ad,
            "kod": 0,
            "mesaj": "Openverse anahtarsız kotası düşük (5 istek/saat); toplu aramada az sorgu gönder veya token kullan.",
        })
    taban = taban_ortamdan(tanim.taban_ortami, tanim.varsayilan_taban)
    try:
        return tanim.ara(istek, anahtar, taban)
    except AracHatasi as hata:
        if zorunlu:
            raise
        uyarilar.append({"kaynak": ad, "kod": hata.kod, "mesaj": hata.mesaj})
        return None


def _arama_calistir(
    kaynak_adlari: tuple[str, ...], istek: AramaIstegi, zorunlu: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sonuclar: list[dict[str, Any]] = []
    uyarilar: list[dict[str, Any]] = []
    gorulen: set[str] = set()
    for ad in kaynak_adlari:
        tanim = KAYNAKLAR[ad]
        adaylar = _kaynak_adaylari(ad, tanim, istek, zorunlu, uyarilar)
        if adaylar is None:
            continue
        sonuclar.extend(_adaylari_suz(adaylar, istek, tanim, gorulen))
        if len(sonuclar) >= istek.adet:
            break
    return sonuclar[: istek.adet], uyarilar


def _temiz_konu(konu: str) -> str:
    temiz = re.sub(r"\s+", " ", (konu or "")).strip()
    if len(temiz) < 2:
        raise AracHatasi(CIKIS_KULLANIM, "--konu en az 2 karakter olmalı.")
    return temiz[:120]


def _adet_coz(adet: int) -> int:
    if not 1 <= adet <= AZAMI_ADET:
        raise AracHatasi(CIKIS_KULLANIM, f"--adet 1-{AZAMI_ADET} aralığında olmalı.")
    return adet


def _genislikleri_coz(metin: str) -> tuple[int, ...]:
    parcalar = [parca.strip() for parca in (metin or "").split(",") if parca.strip()]
    if not parcalar:
        raise AracHatasi(CIKIS_KULLANIM, "--genislikler en az bir genişlik içermeli (örn. 640,960,1440).")
    gecerli: set[int] = set()
    for parca in parcalar:
        try:
            genislik = int(parca)
        except ValueError as hata:
            raise AracHatasi(CIKIS_KULLANIM, f"Geçersiz genişlik: {parca}") from hata
        if not ASGARI_GENISLIK <= genislik <= AZAMI_GENISLIK:
            raise AracHatasi(CIKIS_KULLANIM, f"Genişlik {genislik} desteklenmiyor ({ASGARI_GENISLIK}-{AZAMI_GENISLIK}).")
        gecerli.add(genislik)
    return tuple(sorted(gecerli))


def _kaynak_ve_anahtar(ad: str) -> tuple[Any, str | None, str]:
    tanim = KAYNAKLAR.get(ad)
    if tanim is None:
        raise AracHatasi(CIKIS_KULLANIM, f"Bilinmeyen kaynak: {ad}.", ", ".join(KAYNAKLAR))
    anahtar = anahtar_ortamdan(tanim.anahtar_ortami)
    if tanim.anahtar_ortami and not anahtar:
        raise AracHatasi(CIKIS_ANAHTAR, f"{ad}: API anahtarı yok ({tanim.anahtar_ortami}).")
    return tanim, anahtar, taban_ortamdan(tanim.taban_ortami, tanim.varsayilan_taban)


def komut_kaynaklar(_ayar: argparse.Namespace) -> dict[str, Any]:
    kaynaklar = []
    for ad, tanim in KAYNAKLAR.items():
        anahtar_durumu = "gerekmez"
        if tanim.anahtar_ortami:
            anahtar_durumu = "var" if anahtar_ortamdan(tanim.anahtar_ortami) else "yok"
        kategoriler = [kategori for kategori, siralar in yonlendirme.KATEGORI_KAYNAKLARI.items() if ad in siralar]
        kaynaklar.append({
            "ad": ad,
            "lisans": tanim.lisans_adi,
            "lisans_url": tanim.lisans_url,
            "anahtar": anahtar_durumu,
            "ortam": tanim.anahtar_ortami,
            "yerel_indirme": tanim.yerel_indirme,
            "atif_zorunlu": tanim.atif_zorunlu,
            "atif_api_beklenir": tanim.atif_api_beklenir,
            "kategoriler": kategoriler,
        })
    return {
        "komut": "kaynaklar",
        "cevirici": {"pillow": indirici.cevirici_var()},
        "kaynaklar": kaynaklar,
        "tarayici": {
            "durum": "yapilandirma",
            "komut": "kaydet",
            "kaynak": KAYNAK_TARAYICI,
            "yontemler": list(TARAYICI_YONTEMLERI),
            "buyutme": indirici.cevirici_var(),
            "not": "Tarayıcı erişimi kaydet çağrısında tarayıcı aracıyla doğrulanır.",
        },
        "ipucu": "Anahtarsız kaynaklar hazır; konu yoksa tarayıcı yakalaması için kaydet komutunu kullan.",
    }


def komut_ara(ayar: argparse.Namespace) -> dict[str, Any]:
    istek = AramaIstegi(
        konu=_temiz_konu(ayar.konu),
        adet=_adet_coz(ayar.adet),
        yon=ayar.yon,
        min_genislik=max(0, int(ayar.min_genislik)),
        sayfa=max(1, int(ayar.sayfa)),
        kategori=ayar.kategori,
    )
    kaynak_adlari, acik = _kaynaklari_coz(ayar.kaynak, ayar.kategori)
    sonuclar, uyarilar = _arama_calistir(kaynak_adlari, istek, acik and len(kaynak_adlari) == 1)
    if not sonuclar:
        if uyarilar:
            raise AracHatasi(uyarilar[0].get("kod", CIKIS_API), "Hiçbir kaynak sonuç veremedi; uyarıları incele.", str(uyarilar))
        raise AracHatasi(CIKIS_BULUNAMADI, "Sonuç bulunamadı; terimi ve filtreleri değiştir.")
    return {
        "komut": "ara",
        "konu": istek.konu,
        "kategori": istek.kategori,
        "kaynaklar": list(kaynak_adlari),
        "sonuclar": sonuclar,
        "uyarilar": uyarilar,
        "ipucu": "Seçilen aday için: indir --kaynak <ad> --id <kimlik> --ad <seo-ad>. Unsplash'ta varsayılan hotlink için gorsel.indir ve atif_html kullanılır; yerel indirme --yerel-kabul ister.",
    }


def _plan_tam_sayi(ham_varlik: dict[str, Any], anahtar: str, varsayilan: int, sira: int) -> int:
    try:
        return int(ham_varlik.get(anahtar, varsayilan) if ham_varlik.get(anahtar) is not None else varsayilan)
    except (TypeError, ValueError) as hata:
        raise AracHatasi(CIKIS_KULLANIM, f"Plan {sira}. öğe {anahtar} değeri tam sayı olmalı.") from hata


def komut_toplu_ara(ayar: argparse.Namespace) -> dict[str, Any]:
    dosya = Path(ayar.plan)
    if not dosya.is_file():
        raise AracHatasi(CIKIS_KULLANIM, f"Plan dosyası bulunamadı: {dosya}")
    try:
        ham = json.loads(dosya.read_text(encoding="utf-8"))
    except ValueError as hata:
        raise AracHatasi(CIKIS_KULLANIM, "Plan dosyası geçerli JSON değil.", str(hata)) from hata
    if not isinstance(ham, list) or not ham:
        raise AracHatasi(CIKIS_KULLANIM, "Plan bir varlık listesi olmalı (ad, konu, kategori).")
    if len(ham) > 12:
        raise AracHatasi(CIKIS_KULLANIM, f"Plan en fazla 12 kalem içerebilir (verilen: {len(ham)}).")
    varliklar = []
    for sira, ham_varlik in enumerate(ham, 1):
        if not isinstance(ham_varlik, dict):
            raise AracHatasi(CIKIS_KULLANIM, f"Plan {sira}. öğe nesne değil.")
        ad = str(ham_varlik.get("ad") or f"varlik-{sira}")
        kategori = str(ham_varlik.get("kategori") or ayar.kategori)
        if kategori not in KATEGORILER:
            raise AracHatasi(CIKIS_KULLANIM, f"Geçersiz kategori: {kategori}")
        konu = ham_varlik.get("konu") or ad
        if not isinstance(konu, str):
            raise AracHatasi(CIKIS_KULLANIM, f"Plan {sira}. öğe konu değeri metin olmalı.")
        yon = ham_varlik.get("yon")
        if yon is not None and yon not in YONLER:
            raise AracHatasi(CIKIS_KULLANIM, f"Plan {sira}. öğe yön değeri geçersiz: {yon}")
        min_genislik = max(0, _plan_tam_sayi(ham_varlik, "min_genislik", int(ayar.min_genislik), sira))
        adet = _adet_coz(_plan_tam_sayi(ham_varlik, "adet", int(ayar.adet), sira))
        istek = AramaIstegi(
            konu=_temiz_konu(konu),
            adet=adet,
            yon=yon,
            min_genislik=min_genislik,
            sayfa=1,
            kategori=kategori,
        )
        kaynak_adlari, _acik = _kaynaklari_coz(str(ham_varlik.get("kaynak") or ayar.kaynak), kategori)
        sonuclar, uyarilar = _arama_calistir(kaynak_adlari, istek, False)
        varliklar.append({"ad": ad, "konu": istek.konu, "kategori": kategori,
                          "kaynaklar": list(kaynak_adlari), "sonuclar": sonuclar, "uyarilar": uyarilar})
    return {"komut": "toplu-ara", "varliklar": varliklar, "ipucu": "Her varlık için bir aday seç; indir komutunu ayrı çalıştır."}


def _renk_hesapla(dosyalar: list[dict[str, Any]], klasor: Path) -> dict[str, Any]:
    if not dosyalar:
        return {"durum": "atlandi", "neden": "dosya yok"}
    buyuk = max(dosyalar, key=lambda dosya: int(dosya["genislik"]))
    yol = manifest.yol_coz(str(buyuk["yol"]), klasor)
    try:
        return renk.renk_analizi(yol.read_bytes())
    except OSError as hata:
        return {"durum": "atlandi", "neden": str(hata)[:120]}


def _tetikle(aday: Aday, tanim: Any) -> None:
    tetik = aday.ek.get("tetik_url")
    if not isinstance(tetik, str) or not tetik.strip():
        if tanim.yerel_indirme == YEREL_ONAY:
            raise AracHatasi(
                CIKIS_UYUM, f"{tanim.ad}: indirme tetikleyicisi (download_location) eksik; görsel indirilmedi."
            )
        return
    tetik = tetik.strip()
    if not host_guvenli(tetik, ("api.unsplash.com",)):
        raise AracHatasi(CIKIS_UYUM, "İndirme tetikleyicisi güvenli değil; görsel indirilmedi.")
    try:
        ikili_istek(tetik, None, azami_bayt=64 * 1024)
    except AracHatasi as hata:
        raise AracHatasi(CIKIS_UYUM, "İndirme tetikleyicisi başarısız; görsel indirilmedi.", hata.mesaj) from hata


def _tetikle_ve_indir(aday: Aday, tanim: Any, ayar: argparse.Namespace) -> dict[str, Any]:
    ticari = guvenlik.ticari_degerlendir(aday)
    guvenlik.kapi(ticari)
    if tanim.yerel_indirme == YEREL_ONAY and not ayar.yerel_kabul:
        raise AracHatasi(
            CIKIS_TICARI,
            f"{tanim.ad} API kuralı hotlink ister; yerel indirme için --yerel-kabul bayrağını bilinçli kullan.",
        )
    _tetikle(aday, tanim)
    klasor = Path(ayar.klasor)
    genislikler = _genislikleri_coz(ayar.genislikler)
    plan, uyarilar = indirici.plan_olustur(aday, genislikler, ayar.format, bool(getattr(ayar, "buyut", False)))
    manifest_veri, manifest_uyari = manifest.manifest_oku(klasor, bool(getattr(ayar, "kurtar", False)))
    if manifest_uyari:
        uyarilar.append(manifest_uyari)
    onceki = manifest.kayit_bul(manifest_veri, aday.kaynak, str(aday.kimlik))
    ad = manifest.ad_benzersiz(manifest_veri, slug_uret(ayar.ad), aday.kaynak, str(aday.kimlik), klasor)
    dosyalar, indirme_uyarilari = indirici.indir(
        plan, klasor, ad, int(ayar.kalite), bool(ayar.uzerine_yaz), tanim.gorsel_hostlari,
    )
    uyarilar.extend(indirme_uyarilari)
    atif = indirici.atif_html_uret(aday, _gorunen_ad(tanim.ad), tanim.atif_zorunlu or tanim.atif_api_beklenir)
    kayit = manifest.kayit_uret(aday, ad, dosyalar, atif, ticari)
    kayit["kaynak_olcu"] = {"genislik": aday.genislik, "yukseklik": aday.yukseklik}
    kayit["buyutuldu"] = any(bool(adim.get("buyut")) for adim in plan)
    renk_verisi = _renk_hesapla(dosyalar, klasor)
    kayit["renk"] = renk_verisi
    if manifest.onay_devam_ettir(
        onceki, kayit,
        ("lisans", "lisans_sinifi", "sayfa_url", "atif_html", "lisans_url", "orijinal_kaynak", "saglayici"),
    ):
        kayit["ticari_durum"] = onceki.get("ticari_durum") or kayit["ticari_durum"]
        kayit["ticari_onay"] = onceki.get("ticari_onay") or {}
        kayit["kayit_zamani"] = onceki.get("kayit_zamani") or kayit["kayit_zamani"]
    manifest.kayit_ekle(manifest_veri, kayit)
    manifest.manifest_yaz(klasor, manifest_veri)
    return {
        "durum": "indirildi",
        "kaynak": aday.kaynak,
        "kimlik": str(aday.kimlik),
        "ad": ad,
        "tarih": kayit["kayit_zamani"],
        "dosyalar": dosyalar,
        "srcset": indirici.srcset_uret(dosyalar),
        "img": indirici.img_etiketleri(dosyalar, metin_temizle(aday.baslik, 120) or ad, aday),
        "atif_html": atif,
        "renk": renk_verisi,
        "buyutuldu": kayit["buyutuldu"],
        "onay_durumu": kayit["ticari_durum"],
        "credits": {"dosya": (klasor / MANIFEST_ADI).as_posix(), "surum": manifest.MANIFEST_SURUM},
        "ticari": {
            "degerlendirme": ticari,
            "durum": kayit["ticari_durum"],
            "onay_gerekli": True,
            "sonraki": f"onayla --kaynak {aday.kaynak} --id {aday.kimlik} --karar uygun --onaylayan <ad>",
        },
        "uyarilar": uyarilar,
    }


def komut_indir(ayar: argparse.Namespace) -> dict[str, Any]:
    tanim, anahtar, taban = _kaynak_ve_anahtar(ayar.kaynak)
    if not str(ayar.id or "").strip():
        raise AracHatasi(CIKIS_KULLANIM, "--id zorunlu.")
    if not str(ayar.ad or "").strip():
        raise AracHatasi(CIKIS_KULLANIM, "--ad zorunlu (SEO dostu Türkçe ad).")
    if not 1 <= int(ayar.kalite) <= 100:
        raise AracHatasi(CIKIS_KULLANIM, "--kalite 1-100 aralığında olmalı.")
    aday = tanim.detay(str(ayar.id).strip(), anahtar, taban)
    return _tetikle_ve_indir(aday, tanim, ayar)


def komut_onayla(ayar: argparse.Namespace) -> dict[str, Any]:
    if not ayar.id and not ayar.ad:
        raise AracHatasi(CIKIS_KULLANIM, "--id veya --ad zorunlu.")
    if ayar.id and not ayar.kaynak:
        raise AracHatasi(CIKIS_KULLANIM, "--id ile birlikte --kaynak zorunlu.")
    klasor = Path(ayar.klasor)
    manifest_veri, uyari = manifest.manifest_oku(klasor, bool(getattr(ayar, "kurtar", False)))
    karar = guvenlik.onay_kaydi(ayar.karar, ayar.onaylayan, ayar.not_metni)
    durum = guvenlik.onay_durumu(karar["karar"])
    kayit = manifest.onay_yaz(
        manifest_veri, karar, durum,
        kaynak=ayar.kaynak, kimlik=ayar.id, ad=ayar.ad_ham,
    )
    manifest.manifest_yaz(klasor, manifest_veri)
    return {
        "komut": "onayla",
        "durum": durum,
        "kaynak": kayit.get("kaynak"),
        "kimlik": kayit.get("kimlik"),
        "ad": kayit.get("ad"),
        "ticari": {"durum": durum, "onay": karar},
        "uyari": uyari,
    }


def komut_denetle(ayar: argparse.Namespace) -> dict[str, Any]:
    klasor = Path(ayar.klasor)
    manifest_veri, uyari = manifest.manifest_oku(klasor, bool(getattr(ayar, "kurtar", False)))
    kayitlar = manifest_veri.get("kayitlar", [])
    onaysiz = manifest.onaysiz_kayitlar(manifest_veri)
    eksik = manifest.eksik_dosyalar(manifest_veri, klasor)
    siniflar: dict[str, int] = {}
    for kayit in kayitlar:
        sinif = str(kayit.get("lisans_sinifi") or "bilinmiyor")
        siniflar[sinif] = siniflar.get(sinif, 0) + 1
    sonuc = {
        "komut": "denetle",
        "manifest": (klasor / MANIFEST_ADI).as_posix(),
        "toplam": len(kayitlar),
        "onaysiz": [{"kaynak": kayit.get("kaynak"), "kimlik": kayit.get("kimlik"), "ad": kayit.get("ad")} for kayit in onaysiz],
        "eksik_dosyalar": eksik,
        "lisans_siniflari": siniflar,
        "uyari": uyari,
    }
    if eksik:
        raise AracHatasi(CIKIS_DOGRULAMA, f"{len(eksik)} kayıtlı dosya diskte yok.", f"eksik={len(eksik)}")
    if onaysiz:
        raise AracHatasi(
            CIKIS_TICARI,
            f"{len(onaysiz)} kayıt onaysız; yayın öncesi onayla veya reddet.",
            f"onaysiz={len(onaysiz)}",
        )
    sonuc["durum"] = "tamam"
    return sonuc


def _yerel_govde(ayar: argparse.Namespace) -> bytes:
    """--dosya veya --url kaynağından görsel baytlarını üretir."""
    dosya = str(getattr(ayar, "dosya", "") or "").strip()
    url = str(getattr(ayar, "url", "") or "").strip()
    if bool(dosya) == bool(url):
        raise AracHatasi(CIKIS_KULLANIM, "--dosya veya --url seçeneklerinden tam olarak biri verilmeli.")
    if url:
        if not host_guvenli(url):
            raise AracHatasi(CIKIS_KULLANIM, "--url geçerli https URL olmalı.")
        referer = str(getattr(ayar, "referer", "") or "").strip()
        if "\r" in referer or "\n" in referer:
            raise AracHatasi(CIKIS_KULLANIM, "--referer satır sonu içeremez.")
        basliklar = {"Referer": referer} if referer else None
        govde, _ = ikili_istek(url, basliklar, azami_bayt=AZAMI_GORSEL_BAYT)
        return govde
    yol = Path(dosya)
    if not yol.is_file():
        raise AracHatasi(CIKIS_KULLANIM, f"Dosya bulunamadı: {yol}")
    if yol.stat().st_size > AZAMI_GORSEL_BAYT:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel boyutu sınırı aştı.")
    return yol.read_bytes()


def _yerel_atif(ayar: argparse.Namespace) -> str | None:
    """Fotoğrafçı ve atıf metninden görünür atıf paragrafı üretir."""
    parcalar = []
    fotografci = str(getattr(ayar, "fotografci", "") or "").strip()
    profil = str(getattr(ayar, "profil_url", "") or "").strip()
    atif = str(getattr(ayar, "atif", "") or "").strip()
    if fotografci:
        parcalar.append(indirici.guvenli_baglanti(profil, fotografci) if profil else html_kacir(fotografci))
    if atif:
        parcalar.append(html_kacir(atif))
    return f'<p class="fotograf-atif">Fotoğraf: {" / ".join(parcalar)}</p>' if parcalar else None


def _unsplash_kaynakli(ayar: argparse.Namespace, sayfa_url: str, lisans: str, lisans_url: str, varlik_url: str) -> bool:
    metinler = (sayfa_url, lisans, lisans_url, str(getattr(ayar, "profil_url", "") or ""))
    if any("unsplash" in parca.lower() for parca in metinler):
        return True
    return "images.unsplash.com" in varlik_url.lower()


def komut_kaydet(ayar: argparse.Namespace) -> dict[str, Any]:
    if not str(ayar.ad or "").strip():
        raise AracHatasi(CIKIS_KULLANIM, "--ad zorunlu (SEO dostu Türkçe ad).")
    if not 1 <= int(ayar.kalite) <= 100:
        raise AracHatasi(CIKIS_KULLANIM, "--kalite 1-100 aralığında olmalı.")
    sayfa_url = str(ayar.sayfa_url or "").strip()
    if not host_guvenli(sayfa_url):
        raise AracHatasi(CIKIS_KULLANIM, "--sayfa-url geçerli https URL olmalı (lisans denetim izi).")
    lisans_url = str(ayar.lisans_url or "").strip()
    if not lisans_url:
        raise AracHatasi(CIKIS_KULLANIM, "--lisans-url zorunlu (lisans denetim izi).")
    if not host_guvenli(lisans_url):
        raise AracHatasi(CIKIS_KULLANIM, "--lisans-url geçerli https URL olmalı.")
    profil_url = str(ayar.profil_url or "").strip()
    if profil_url and not host_guvenli(profil_url):
        raise AracHatasi(CIKIS_KULLANIM, "--profil-url geçerli https URL olmalı.")
    varlik_url = str(ayar.varlik_url or ayar.url or "").strip()
    if varlik_url and not host_guvenli(varlik_url):
        raise AracHatasi(CIKIS_KULLANIM, "--varlik-url geçerli https URL olmalı.")
    lisans = metin_temizle(ayar.lisans, 120)
    if not lisans:
        raise AracHatasi(CIKIS_KULLANIM, "--lisans zorunlu.")
    lisans_riskleri = sorted(set(
        guvenlik.lisans_metni_riskleri(f"{lisans} {lisans_url}") + guvenlik.lisans_url_riskleri(lisans_url)
    ))
    if lisans_riskleri:
        raise AracHatasi(
            CIKIS_TICARI,
            f"Lisans metni/URL'si ticari kullanıma uygun değil: {', '.join(lisans_riskleri)}.",
        )
    if ayar.lisans_sinifi not in (LISANS_KAMU_MALI, LISANS_SERBEST_TICARI):
        raise AracHatasi(CIKIS_KULLANIM, "--lisans-sinifi kamu-mali veya serbest-ticari olmalı.")
    tutarsizlik = guvenlik.lisans_sinif_tutarsizliklari(lisans, ayar.lisans_sinifi, lisans_url)
    if tutarsizlik:
        raise AracHatasi(CIKIS_TICARI, f"Lisans sınıfı metin/URL ile uyuşmuyor: {'; '.join(tutarsizlik)}.")
    if _unsplash_kaynakli(ayar, sayfa_url, lisans, lisans_url, varlik_url) and not ayar.yerel_kabul:
        raise AracHatasi(
            CIKIS_TICARI,
            "Unsplash kaynağında yerel kopya için --yerel-kabul bayrağını bilinçli kullan.",
        )
    govde = _yerel_govde(ayar)
    tur = gorsel_dogrula(govde)
    if tur == "gif":
        raise AracHatasi(CIKIS_KULLANIM, "GIF desteklenmiyor; PNG, JPEG veya WebP kullan.")
    genislik, yukseklik = indirici.gorsel_olcu(govde)
    icerik_ozeti = hashlib.sha256(govde).hexdigest()
    kimlik = str(getattr(ayar, "id", "") or "").strip() or icerik_ozeti[:16]
    aday = Aday(
        kaynak=KAYNAK_TARAYICI,
        kimlik=kimlik,
        baslik=metin_temizle(ayar.baslik or ayar.ad, 120),
        genislik=genislik,
        yukseklik=yukseklik,
        lisans_adi=lisans,
        lisans_sinifi=ayar.lisans_sinifi,
        sayfa_url=sayfa_url,
        varyantlar=(Varyant(genislik, "", tur),),
        fotografci=str(ayar.fotografci or "").strip(),
        profil_url=profil_url,
        aciklama=metin_temizle(ayar.aciklama, 240),
        risk_metni=metin_temizle(f"{ayar.baslik} {ayar.aciklama}", 240),
        ek={"lisans_url": lisans_url},
    )
    ticari = guvenlik.ticari_degerlendir(aday)
    guvenlik.kapi(ticari)
    klasor = Path(ayar.klasor)
    genislikler = _genislikleri_coz(ayar.genislikler)
    plan, uyarilar = indirici.plan_olustur(aday, genislikler, ayar.format, bool(ayar.buyut))
    manifest_veri, manifest_uyari = manifest.manifest_oku(klasor, bool(getattr(ayar, "kurtar", False)))
    if manifest_uyari:
        uyarilar.append(manifest_uyari)
    onceki = manifest.kayit_bul(manifest_veri, KAYNAK_TARAYICI, kimlik)
    ad = manifest.ad_benzersiz(manifest_veri, slug_uret(ayar.ad), KAYNAK_TARAYICI, kimlik, klasor)
    dosyalar, yerel_uyarilar = indirici.yerelden_isle(
        govde, plan, klasor, ad, int(ayar.kalite), bool(ayar.uzerine_yaz)
    )
    uyarilar.extend(yerel_uyarilar)
    buyutuldu = any(int(dosya["genislik"]) > genislik for dosya in dosyalar)
    atif = _yerel_atif(ayar)
    kayit = manifest.kayit_uret_yerel(
        kimlik=kimlik,
        ad=ad,
        baslik=ayar.baslik or ayar.ad,
        lisans=lisans,
        lisans_sinifi=ayar.lisans_sinifi,
        lisans_url=lisans_url,
        sayfa_url=sayfa_url,
        varlik_url=varlik_url,
        fotografci=str(ayar.fotografci or "").strip(),
        profil_url=profil_url,
        dosyalar=dosyalar,
        atif_html=atif,
        ticari=ticari,
        yontem=ayar.yontem,
        kaynak_olcu=(genislik, yukseklik),
        buyutuldu=buyutuldu,
        icerik_sha256=icerik_ozeti,
    )
    renk_verisi = _renk_hesapla(dosyalar, klasor)
    kayit["renk"] = renk_verisi
    if manifest.onay_devam_ettir(
        onceki, kayit,
        (
            "icerik_sha256", "sayfa_url", "lisans", "lisans_sinifi", "lisans_url",
            "varlik_url", "fotografci", "atif_html", "yontem",
        ),
    ):
        kayit["ticari_durum"] = onceki.get("ticari_durum") or kayit["ticari_durum"]
        kayit["ticari_onay"] = onceki.get("ticari_onay") or {}
        kayit["kayit_zamani"] = onceki.get("kayit_zamani") or kayit["kayit_zamani"]
    manifest.kayit_ekle(manifest_veri, kayit)
    manifest.manifest_yaz(klasor, manifest_veri)
    return {
        "durum": "kaydedildi",
        "kaynak": KAYNAK_TARAYICI,
        "kimlik": kimlik,
        "ad": ad,
        "yontem": ayar.yontem,
        "sayfa_url": sayfa_url,
        "varlik_url": varlik_url,
        "lisans_url": lisans_url,
        "kaynak_olcu": {"genislik": genislik, "yukseklik": yukseklik},
        "buyutuldu": buyutuldu,
        "dosyalar": dosyalar,
        "srcset": indirici.srcset_uret(dosyalar),
        "img": indirici.img_etiketleri(dosyalar, metin_temizle(ayar.baslik or ad, 120), aday),
        "atif_html": atif,
        "renk": renk_verisi,
        "onay_durumu": kayit["ticari_durum"],
        "credits": {"dosya": (klasor / MANIFEST_ADI).as_posix(), "surum": manifest.MANIFEST_SURUM},
        "ticari": {
            "degerlendirme": ticari,
            "durum": kayit["ticari_durum"],
            "onay_gerekli": True,
            "sonraki": f"onayla --kaynak {KAYNAK_TARAYICI} --id {kimlik} --karar uygun --onaylayan <ad>",
        },
        "uyarilar": uyarilar,
    }


def _onizleme_adaylari(veri: Any) -> list[tuple[str, dict[str, Any]]]:
    """Ara/toplu-ara JSON çıktısından (varlık, aday) çiftleri üretir."""
    if not isinstance(veri, dict):
        raise AracHatasi(CIKIS_KULLANIM, "--arama dosyası ara veya toplu-ara JSON çıktısı olmalı.")
    if isinstance(veri.get("sonuclar"), list):
        return [(str(veri.get("konu") or ""), sonuc) for sonuc in veri["sonuclar"] if isinstance(sonuc, dict)]
    if isinstance(veri.get("varliklar"), list):
        adaylar: list[tuple[str, dict[str, Any]]] = []
        for varlik in veri["varliklar"]:
            if not isinstance(varlik, dict):
                continue
            for sonuc in varlik.get("sonuclar") or []:
                if isinstance(sonuc, dict):
                    adaylar.append((str(varlik.get("ad") or ""), sonuc))
        return adaylar
    raise AracHatasi(CIKIS_KULLANIM, "--arama dosyası ara veya toplu-ara JSON çıktısı olmalı.")


def _onizleme_karti(sira: int, varlik: str, sonuc: dict[str, Any]) -> str:
    gorsel = sonuc.get("gorsel") if isinstance(sonuc.get("gorsel"), dict) else {}
    kucuk = str(gorsel.get("kucuk") or gorsel.get("indir") or "")
    lisans = sonuc.get("lisans") if isinstance(sonuc.get("lisans"), dict) else {}
    ticari = sonuc.get("ticari") if isinstance(sonuc.get("ticari"), dict) else {}
    riskler = ", ".join(str(risk) for risk in (ticari.get("riskler") or [])) or "yok"
    kimlik = f'{sonuc.get("kaynak", "")}:{sonuc.get("kimlik", "")}'
    sayfa = str(sonuc.get("sayfa") or "")
    resim = (
        f'<img src="{html_kacir(kucuk)}" alt="{html_kacir(sonuc.get("baslik") or "")}" loading="lazy" referrerpolicy="no-referrer">'
        if host_guvenli(kucuk) else '<div class="yok">görsel URL yok</div>'
    )
    baglanti = (
        f'<a href="{html_kacir(sayfa)}" target="_blank" rel="noreferrer">kaynak sayfası</a>'
        if host_guvenli(sayfa) else ""
    )
    return f"""
<article>
  <div class="sira">{sira}</div>
  <div class="gorsel">{resim}</div>
  <h2>{html_kacir(varlik or "varlık")}</h2>
  <p class="kimlik">{html_kacir(kimlik)}</p>
  <p>{html_kacir(sonuc.get("genislik", 0))}×{html_kacir(sonuc.get("yukseklik", 0))} · {html_kacir(lisans.get("sinif") or "")}</p>
  <p>{html_kacir(ticari.get("durum") or "")} · risk: {html_kacir(riskler)}</p>
  <p class="baslik">{html_kacir(sonuc.get("baslik") or "")}</p>
  {baglanti}
</article>"""


def _onizleme_stili() -> str:
    return """
  body { margin: 0; padding: 24px; background: #101114; color: #eceae4; font: 14px/1.45 system-ui, sans-serif; }
  h1 { font-size: 20px; margin: 0 0 18px; }
  .izgara { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; }
  article { position: relative; background: #191b20; border: 1px solid #2b2e36; border-radius: 10px; padding: 10px; overflow: hidden; }
  .sira { position: absolute; top: 14px; left: 14px; z-index: 1; background: #f4b942; color: #111; font-weight: 700; border-radius: 6px; padding: 2px 8px; }
  .gorsel { aspect-ratio: 4/3; background: #0b0c0e; border-radius: 7px; overflow: hidden; display: grid; place-items: center; }
  .gorsel img { width: 100%; height: 100%; object-fit: cover; }
  .yok { color: #777; }
  h2 { font-size: 15px; margin: 10px 0 4px; }
  p { margin: 3px 0; color: #a9adb8; }
  .kimlik { font-family: ui-monospace, monospace; color: #d9dbe2; }
  .baslik { color: #eceae4; }
  a { color: #f4b942; }"""


def _onizleme_html(adaylar: list[tuple[str, dict[str, Any]]], baslik: str) -> str:
    """Adayları tarayıcıda seçilebilir bir galeriye dönüştürür."""
    kartlar = "".join(_onizleme_karti(sira, varlik, sonuc) for sira, (varlik, sonuc) in enumerate(adaylar, 1))
    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>{html_kacir(baslik)}</title>
<style>{_onizleme_stili()}
</style>
</head>
<body>
<h1>{html_kacir(baslik)} · {len(adaylar)} aday</h1>
<div class="izgara">{kartlar}
</div>
</body>
</html>
"""


def komut_onizle(ayar: argparse.Namespace) -> dict[str, Any]:
    dosya = Path(ayar.arama)
    if not dosya.is_file():
        raise AracHatasi(CIKIS_KULLANIM, f"Arama dosyası bulunamadı: {dosya}")
    try:
        veri = json.loads(dosya.read_text(encoding="utf-8"))
    except ValueError as hata:
        raise AracHatasi(CIKIS_KULLANIM, "Arama dosyası geçerli JSON değil.", str(hata)[:180]) from hata
    adaylar = _onizleme_adaylari(veri)
    if not adaylar:
        raise AracHatasi(CIKIS_BULUNAMADI, "Arama dosyasında aday yok.")
    cikti = Path(ayar.cikti)
    atomik_yaz(cikti, _onizleme_html(adaylar, ayar.baslik).encode("utf-8"))
    return {
        "komut": "onizle",
        "dosya": cikti.as_posix(),
        "aday_sayisi": len(adaylar),
        "ipucu": "Galeriyi tarayıcıda aç; seçtiğin adayı indir veya kaydet ile arşive ekle.",
    }


def _ortak_argumanlar(ayristirici: argparse.ArgumentParser) -> None:
    ayristirici.add_argument("--env-dosyasi", default=".env", help="Ortam dosyası yolu (varsayılan .env).")


def _kurtarma_argumani(ayristirici: argparse.ArgumentParser) -> None:
    ayristirici.add_argument("--kurtar", action="store_true", help="Bozuk credits.json'ı yedekleyip yeni manifest başlat.")


def _ust_ayristirici() -> argparse.ArgumentParser:
    ayristirici = _TurkceParser(
        prog="gorsel_tedarik",
        description=AÇIKLAMA,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    alt = ayristirici.add_subparsers(dest="komut", required=True, parser_class=_TurkceParser)

    kaynaklar = alt.add_parser("kaynaklar", help="Kaynakları, lisansları ve anahtar durumunu listeler.")
    _ortak_argumanlar(kaynaklar)

    ara = alt.add_parser("ara", help="Tek konu için kaynaklarda arama yapar.")
    ara.add_argument("--konu", required=True)
    ara.add_argument("--kaynak", default="auto", help="auto veya virgüllü liste (pexels,pixabay...).")
    ara.add_argument("--kategori", default="genel", choices=KATEGORILER)
    ara.add_argument("--adet", type=int, default=VARSAYILAN_ADET, help="Aday sayısı (1-30).")
    ara.add_argument("--yon", choices=YONLER, default=None)
    ara.add_argument("--min-genislik", type=int, default=0)
    ara.add_argument("--sayfa", type=int, default=1, help="Sayfa numarası (1 veya üzeri).")
    _ortak_argumanlar(ara)

    toplu = alt.add_parser("toplu-ara", help="Plan dosyasındaki çoklu varlıklar için arama yapar.")
    toplu.add_argument("--plan", required=True, help="[{ad, konu, kategori, yon}] JSON dosyası (en fazla 12 kalem).")
    toplu.add_argument("--kaynak", default="auto")
    toplu.add_argument("--kategori", default="genel", choices=KATEGORILER)
    toplu.add_argument("--adet", type=int, default=VARSAYILAN_ADET, help="Varlık başına aday sayısı (1-30).")
    toplu.add_argument("--min-genislik", type=int, default=0)
    _ortak_argumanlar(toplu)

    indir = alt.add_parser("indir", help="Seçilen adayı indirir, credits.json günceller.")
    indir.add_argument("--kaynak", required=True)
    indir.add_argument("--id", required=True)
    indir.add_argument("--ad", required=True)
    indir.add_argument("--klasor", default=VARSAYILAN_KLASOR)
    indir.add_argument("--genislikler", default=VARSAYILAN_GENISLIKLER, help="Virgüllü genişlikler (320-3840).")
    indir.add_argument("--format", default="webp", choices=("webp", "jpg", "png"))
    indir.add_argument("--kalite", type=int, default=VARSAYILAN_KALITE, help="1-100.")
    indir.add_argument("--yerel-kabul", action="store_true", help="Hotlink isteyen kaynakta yerel indirmeyi kabul et.")
    indir.add_argument("--buyut", action="store_true", help="Kaynak küçükse Lanczos ile büyüt.")
    indir.add_argument("--uzerine-yaz", action="store_true")
    _kurtarma_argumani(indir)
    _ortak_argumanlar(indir)

    onayla = alt.add_parser("onayla", help="Görsel denetim onayını credits.json'a işler.")
    onayla.add_argument("--kaynak")
    onayla.add_argument("--id")
    onayla.add_argument("--ad")
    onayla.add_argument("--karar", required=True, choices=("uygun", "uygun-degil"))
    onayla.add_argument("--onaylayan", required=True)
    onayla.add_argument("--not", dest="not_metni", default="")
    onayla.add_argument("--klasor", default=VARSAYILAN_KLASOR)
    _kurtarma_argumani(onayla)
    _ortak_argumanlar(onayla)

    denetle = alt.add_parser("denetle", help="credits.json kayıtlarını ve onay durumunu denetler.")
    denetle.add_argument("--klasor", default=VARSAYILAN_KLASOR)
    _kurtarma_argumani(denetle)
    _ortak_argumanlar(denetle)

    kaydet = alt.add_parser("kaydet", help="Tarayıcıdan veya yerelden alınan görseli lisans kaydıyla arşive ekler.")
    girdi = kaydet.add_mutually_exclusive_group(required=True)
    girdi.add_argument("--dosya", help="Yerel görsel dosyası (tarayıcı ekran görüntüsü dâhil).")
    girdi.add_argument("--url", help="İndirilecek görsel varlığının URL'si.")
    kaydet.add_argument("--referer", default="", help="--url indirmesinde gönderilecek Referer.")
    kaydet.add_argument("--ad", required=True)
    kaydet.add_argument("--baslik", default="")
    kaydet.add_argument("--aciklama", default="")
    kaydet.add_argument("--sayfa-url", required=True, help="Lisansın doğrulandığı kaynak sayfası.")
    kaydet.add_argument("--lisans", required=True)
    kaydet.add_argument("--lisans-sinifi", required=True, choices=(LISANS_KAMU_MALI, LISANS_SERBEST_TICARI))
    kaydet.add_argument("--lisans-url", required=True, help="Lisans belgesinin URL'si (denetim izi).")
    kaydet.add_argument("--varlik-url", default="", help="Görsel varlığının URL'si (ekran görüntüsünde kaynak izi).")
    kaydet.add_argument("--atif", default="")
    kaydet.add_argument("--fotografci", default="")
    kaydet.add_argument("--profil-url", default="")
    kaydet.add_argument("--id", default="", help="Kimlik (varsayılan: dosya SHA-256 kısaltması).")
    kaydet.add_argument("--yontem", default="tarayici", choices=TARAYICI_YONTEMLERI,
                        help="tarayici (özgün varlık), ekran-goruntusu (son çare) veya yerel.")
    kaydet.add_argument("--klasor", default=VARSAYILAN_KLASOR)
    kaydet.add_argument("--genislikler", default=VARSAYILAN_GENISLIKLER, help="Virgüllü genişlikler (320-3840).")
    kaydet.add_argument("--format", default="webp", choices=("webp", "jpg", "png"))
    kaydet.add_argument("--kalite", type=int, default=VARSAYILAN_KALITE, help="1-100.")
    kaydet.add_argument("--buyut", action="store_true", help="Hedef genişlik kaynaktan büyükse Lanczos ile büyüt.")
    kaydet.add_argument("--yerel-kabul", action="store_true", help="Unsplash gibi hotlink isteyen kaynakta yerel kopyayı kabul et.")
    kaydet.add_argument("--uzerine-yaz", action="store_true")
    _kurtarma_argumani(kaydet)
    _ortak_argumanlar(kaydet)

    onizle = alt.add_parser("onizle", help="Ara/toplu-ara JSON'undan HTML aday galerisi üretir.")
    onizle.add_argument("--arama", required=True)
    onizle.add_argument("--cikti", default="gorsel-onizleme.html")
    onizle.add_argument("--baslik", default="Görsel adayları")
    _ortak_argumanlar(onizle)
    return ayristirici


def _komut_calistir(ayar: argparse.Namespace) -> dict[str, Any]:
    env_dosyasini_yukle(getattr(ayar, "env_dosyasi", ".env"))
    komutlar = {
        "kaynaklar": komut_kaynaklar,
        "ara": komut_ara,
        "toplu-ara": komut_toplu_ara,
        "indir": komut_indir,
        "onayla": komut_onayla,
        "denetle": komut_denetle,
        "kaydet": komut_kaydet,
        "onizle": komut_onizle,
    }
    isleyici = komutlar.get(ayar.komut)
    if isleyici is None:
        raise AracHatasi(CIKIS_KULLANIM, f"Bilinmeyen komut: {ayar.komut}")
    if hasattr(ayar, "kaynak") and getattr(ayar, "kaynak", None):
        ayar.kaynak = str(ayar.kaynak).strip().lower()
    if hasattr(ayar, "id") and getattr(ayar, "id", None) is not None:
        ayar.id = str(ayar.id).strip()
    ayar.ad_ham = getattr(ayar, "ad", None)
    return isleyici(ayar)


def _cikti_kodlamasi() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def _hata_yaz(hata: AracHatasi) -> None:
    govde: dict[str, Any] = {"hata": hata.mesaj, "kod": hata.kod}
    if hata.ayrinti:
        govde["ayrinti"] = hata.ayrinti
    sys.stderr.write(json.dumps(govde, ensure_ascii=False) + "\n")
    sys.stderr.flush()


def main(argv: list[str] | None = None) -> int:
    _cikti_kodlamasi()
    try:
        ayar = _ust_ayristirici().parse_args(argv)
    except AracHatasi as hata:
        _hata_yaz(hata)
        return hata.kod
    except SystemExit as cikis:
        return int(cikis.code) if cikis.code is not None else CIKIS_KULLANIM
    try:
        sonuc = _komut_calistir(ayar)
    except AracHatasi as hata:
        _hata_yaz(hata)
        return hata.kod
    except KeyboardInterrupt:
        return 130
    except Exception as hata:  # noqa: BLE001 - kullanıcıya yığın izi göstermemek için
        _hata_yaz(AracHatasi(1, "Beklenmeyen hata.", type(hata).__name__))
        return 1
    _json_yaz(sonuc)
    return CIKIS_TAMAM
