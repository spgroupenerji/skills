"""İndirme planı, görsel işleme, srcset ve atıf HTML üretimi."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from .hata import AracHatasi
from .model import Aday, Varyant
from .ortak import (
    atomik_yaz,
    gorsel_dogrula,
    gorsel_tur_belirle,
    host_guvenli,
    html_kacir,
    ikili_istek,
    pil_al,
    pil_gerekli,
    url_redakte,
)
from .sabitler import AZAMI_GORSEL_BAYT, AZAMI_PIKSEL, BICIMLER, CIKIS_DOGRULAMA, CIKIS_KULLANIM


def cevirici_var() -> bool:
    """Pillow ile yeniden boyutlandırma/biçim dönüşümü yapılabilir mi?"""
    return pil_al() is not None


def varyant_sec(varyantlar: tuple[Varyant, ...], genislik: int) -> Varyant:
    """İstenen genişliği karşılayan en küçük varyantı, yoksa en büyüğü seçer."""
    uygun = [varyant for varyant in varyantlar if varyant.genislik >= genislik]
    if uygun:
        return min(uygun, key=lambda varyant: varyant.genislik)
    return max(varyantlar, key=lambda varyant: varyant.genislik)


def plan_olustur(
    aday: Aday, genislikler: tuple[int, ...], bicim: str, buyut: bool = False
) -> tuple[list[dict[str, Any]], list[str]]:
    """İstenen genişlikler için indirme planı ve uyarıları üretir."""
    if bicim not in BICIMLER:
        raise AracHatasi(CIKIS_KULLANIM, "Biçim webp, jpg veya png olmalı.")
    if not aday.varyantlar:
        raise AracHatasi(CIKIS_DOGRULAMA, "Adayın indirilebilir varyantı yok.")
    pil_gerekli()
    uyarilar: list[str] = []
    plan: list[dict[str, Any]] = []
    gorulen: set[tuple[int, str]] = set()
    for genislik in genislikler:
        varyant = varyant_sec(aday.varyantlar, genislik)
        hedef_genislik = genislik
        buyut_adim = False
        if varyant.genislik and varyant.genislik < genislik:
            if buyut:
                buyut_adim = True
                uyarilar.append(
                    f"{genislik}px için {varyant.genislik}px kaynak Lanczos ile büyütülecek; yeni detay üretilmez."
                )
            else:
                hedef_genislik = varyant.genislik
                uyarilar.append(f"{genislik}px kaynakta yok; {varyant.genislik}px kullanıldı.")
        anahtar = (hedef_genislik, bicim)
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        plan.append({
            "hedef_genislik": hedef_genislik,
            "hedef_bicim": bicim,
            "buyut": buyut_adim,
            "varyant": varyant,
        })
    return plan, _tekille(uyarilar)


def _govde_indir(url: str, gorsel_hostlari: tuple[str, ...]) -> bytes:
    try:
        govde, _ = ikili_istek(url, None, azami_bayt=AZAMI_GORSEL_BAYT, izinli_hostlar=gorsel_hostlari)
    except AracHatasi as hata:
        if hata.mesaj == "Güvensiz veya desteklenmeyen URL.":
            raise AracHatasi(
                CIKIS_DOGRULAMA, "Görsel URL'si izinli host'larda değil veya güvenli değil.", url_redakte(url)
            ) from hata
        raise
    gorsel_dogrula(govde)
    return govde


def _resim_ac(govde: bytes) -> tuple[Any, Any]:
    """Pillow görselini açar, piksel sınırını denetler ve tam çözümlemeyi zorlar."""
    Image = pil_gerekli()
    try:
        resim = Image.open(io.BytesIO(govde))
        if resim.width * resim.height > AZAMI_PIKSEL:
            resim.close()
            raise AracHatasi(CIKIS_DOGRULAMA, "Görsel piksel sınırı aştı.")
        resim = _yon_duzelt(resim)
        resim.load()
    except AracHatasi:
        raise
    except Exception as hata:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel işlenemedi veya bozuk.", type(hata).__name__) from hata
    return Image, resim


def gorsel_isle(
    govde: bytes,
    hedef_bicim: str,
    hedef_genislik: int,
    kalite: int,
    buyut: bool = False,
) -> tuple[bytes, str, int, int]:
    """Gerekliyse yeniden boyutlandırır/biçim dönüştürür; aksi halde baytları korur."""
    tur = gorsel_tur_belirle(govde)
    if tur is None:
        raise AracHatasi(CIKIS_DOGRULAMA, "Yanıt geçerli bir görsel değil (imza tanınmadı).")
    if len(govde) < 12:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel yanıtı bozuk (çok kısa).")
    Image, resim = _resim_ac(govde)
    try:
        boyut_gerekli = bool(hedef_genislik) and (
            resim.width > hedef_genislik or (buyut and resim.width < hedef_genislik)
        )
        if tur == hedef_bicim and not boyut_gerekli:
            return govde, tur, resim.width, resim.height
        if boyut_gerekli:
            oran = hedef_genislik / resim.width
            resim = resim.resize((hedef_genislik, max(1, round(resim.height * oran))), Image.LANCZOS)
        cikti = io.BytesIO()
        if hedef_bicim == "webp":
            resim.save(cikti, format="WEBP", quality=kalite, method=6)
        elif hedef_bicim == "png":
            resim.save(cikti, format="PNG", optimize=True)
        else:
            resim.convert("RGB").save(cikti, format="JPEG", quality=kalite, optimize=True, progressive=True)
        return cikti.getvalue(), hedef_bicim, resim.width, resim.height
    except AracHatasi:
        raise
    except Exception as hata:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel dönüştürülemedi.", type(hata).__name__) from hata
    finally:
        resim.close()


def _yon_duzelt(resim: Any) -> Any:
    try:
        from PIL import ImageOps
        return ImageOps.exif_transpose(resim)
    except Exception:
        return resim


def _plani_uygula(
    plan: list[dict[str, Any]],
    klasor: Path,
    ad: str,
    kalite: int,
    uzerine_yaz: bool,
    kaynak_getir: Any,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Planı uygular; geçerli mevcut dosyayı yeniden kullanır, hata olursa yeni yazılanları siler."""
    uyarilar: list[str] = []
    dosyalar: list[dict[str, Any]] = []
    yazilanlar: list[Path] = []
    try:
        for adim in plan:
            hedef_genislik = int(adim["hedef_genislik"])
            hedef_bicim = str(adim["hedef_bicim"])
            dosya = klasor / f"{ad}-{hedef_genislik}.{_uzanti(hedef_bicim)}"
            if not uzerine_yaz:
                mevcut = _mevcut_dosya_bilgisi(dosya, hedef_bicim, klasor)
                if mevcut is not None:
                    dosyalar.append(mevcut)
                    continue
                if dosya.is_file():
                    uyarilar.append(f"Mevcut dosya geçersizdi; yeniden üretildi: {dosya.name}")
            govde = kaynak_getir(adim)
            ham, bicim, genislik, yukseklik = gorsel_isle(
                govde, hedef_bicim, hedef_genislik, kalite, bool(adim.get("buyut"))
            )
            atomik_yaz(dosya, ham)
            yazilanlar.append(dosya)
            dosyalar.append({
                "yol": _goreli(dosya, klasor),
                "genislik": genislik,
                "yukseklik": yukseklik,
                "bayt": len(ham),
                "bicim": bicim,
            })
    except BaseException:
        for yol in yazilanlar:
            try:
                yol.unlink()
            except OSError:
                pass
        raise
    return dosyalar, _tekille(uyarilar)


def indir(
    plan: list[dict[str, Any]],
    klasor: Path,
    ad: str,
    kalite: int,
    uzerine_yaz: bool,
    gorsel_hostlari: tuple[str, ...],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Planı indirir, dönüştürür ve dosya bilgilerini döndürür."""
    onbellek: dict[str, bytes] = {}

    def kaynak_getir(adim: dict[str, Any]) -> bytes:
        varyant: Varyant = adim["varyant"]
        govde = onbellek.get(varyant.url)
        if govde is None:
            govde = _govde_indir(varyant.url, gorsel_hostlari)
            onbellek[varyant.url] = govde
        return govde

    return _plani_uygula(plan, klasor, ad, kalite, uzerine_yaz, kaynak_getir)


def yerelden_isle(
    govde: bytes,
    plan: list[dict[str, Any]],
    klasor: Path,
    ad: str,
    kalite: int,
    uzerine_yaz: bool,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Yerel bir görseli plana göre yazar; ağ kullanmaz."""
    tur = gorsel_dogrula(govde)
    genislik, yukseklik = gorsel_olcu(govde)
    varyant = Varyant(genislik, "", tur)

    def kaynak_getir(_adim: dict[str, Any]) -> bytes:
        return govde

    return _plani_uygula(plan, klasor, ad, kalite, uzerine_yaz, kaynak_getir)


def gorsel_olcu(govde: bytes) -> tuple[int, int]:
    """Görselin yön düzeltmeli genişlik/yüksekliğini Pillow ile okur."""
    tur = gorsel_tur_belirle(govde)
    if tur is None:
        raise AracHatasi(CIKIS_DOGRULAMA, "Yanıt geçerli bir görsel değil (imza tanınmadı).")
    if len(govde) < 12:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel yanıtı bozuk (çok kısa).")
    _, resim = _resim_ac(govde)
    try:
        return resim.width, resim.height
    finally:
        resim.close()


def _mevcut_dosya_bilgisi(dosya: Path, beklenen_bicim: str, klasor: Path) -> dict[str, Any] | None:
    """Diskteki mevcut dosyayı doğrular; geçerliyse güncel ölçü ve bayt bilgisini döndürür."""
    if not dosya.is_file():
        return None
    try:
        govde = dosya.read_bytes()
    except OSError:
        return None
    if len(govde) > AZAMI_GORSEL_BAYT:
        return None
    try:
        tur = gorsel_dogrula(govde)
        genislik, yukseklik = gorsel_olcu(govde)
    except AracHatasi:
        return None
    if tur != _uzanti(beklenen_bicim):
        return None
    return {
        "yol": _goreli(dosya, klasor),
        "genislik": genislik,
        "yukseklik": yukseklik,
        "bayt": len(govde),
        "bicim": tur,
    }


def _uzanti(bicim: str) -> str:
    return "jpg" if bicim in ("jpg", "jpeg") else bicim


def _goreli(dosya: Path, klasor: Path) -> str:
    tam = dosya.resolve()
    for taban in (Path.cwd().resolve(), klasor.resolve()):
        try:
            return tam.relative_to(taban).as_posix()
        except ValueError:
            continue
    return tam.as_posix()


def _tekille(degerler: list[str]) -> list[str]:
    return list(dict.fromkeys(degerler))


def srcset_uret(dosyalar: list[dict[str, Any]]) -> str:
    """srcset niteliği üretir."""
    return ", ".join(f"{dosya['yol']} {dosya['genislik']}w" for dosya in dosyalar)


def img_etiketleri(dosyalar: list[dict[str, Any]], alt: str, aday: Aday) -> dict[str, Any]:
    """HTML img niteliklerini üretir; LCP görselinde çağıran eager/fetchpriority ekler."""
    if not dosyalar:
        raise AracHatasi(CIKIS_DOGRULAMA, "İndirilmiş dosya yok.")
    buyuk = max(dosyalar, key=lambda dosya: int(dosya["genislik"]))
    genislik = int(buyuk["genislik"])
    yukseklik = int(buyuk.get("yukseklik") or 0)
    if not yukseklik and aday.genislik:
        yukseklik = round(genislik * aday.yukseklik / aday.genislik)
    return {
        "src": buyuk["yol"],
        "srcset": srcset_uret(dosyalar),
        "width": genislik,
        "height": yukseklik,
        "alt": alt,
        "loading": "lazy",
        "decoding": "async",
    }


def guvenli_baglanti(url: str, metin: str) -> str:
    """Yalnız güvenli http(s) adresini bağlantıya çevirir; diğerlerini düz metin yazar."""
    if host_guvenli(url):
        return f'<a href="{html_kacir(url)}">{html_kacir(metin)}</a>'
    return html_kacir(metin)


def atif_html_uret(aday: Aday, kaynak_adi: str, atif_zorunlu: bool) -> str | None:
    """Kaynağa uygun görünür atıf paragrafı üretir."""
    ozel = aday.ek.get("atif_html")
    if isinstance(ozel, str) and ozel.strip():
        return ozel.strip()
    parcalar = []
    if aday.fotografci and aday.profil_url:
        parcalar.append(guvenli_baglanti(aday.profil_url, aday.fotografci))
    if aday.sayfa_url:
        parcalar.append(guvenli_baglanti(aday.sayfa_url, kaynak_adi))
    if not parcalar:
        return None
    if not atif_zorunlu and not aday.fotografci:
        return None
    return f'<p class="fotograf-atif">Fotoğraf: {" / ".join(parcalar)}</p>'
