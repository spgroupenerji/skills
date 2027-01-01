"""credits.json v2: okuma, v1 göçü, yazma, kayıt ve onay işlemleri."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .hata import AracHatasi
from .model import Aday
from .ortak import atomik_yaz, metin_temizle, simdi_iso
from .sabitler import (
    CIKIS_BULUNAMADI,
    CIKIS_DOGRULAMA,
    KAYNAK_TARAYICI,
    LISANS_SERBEST_TICARI,
    MANIFEST_ADI,
    TICARI_MANUEL,
    TICARI_ONAYLANDI,
    TICARI_REDDEDILDI,
)

MANIFEST_SURUM = 2
ONAY_BEKLIYOR = TICARI_MANUEL


def bos_manifest() -> dict[str, Any]:
    """Yeni boş v2 manifest üretir."""
    zaman = simdi_iso()
    return {"surum": MANIFEST_SURUM, "olusturma": zaman, "guncelleme": zaman, "kayitlar": []}


def _v1_goc(eski: dict[str, Any]) -> dict[str, Any]:
    kayitlar: list[dict[str, Any]] = []
    for ham in eski.get("fotograflar", []):
        if not isinstance(ham, dict):
            continue
        fotografci = ham.get("fotografci") if isinstance(ham.get("fotografci"), dict) else {}
        dosyalar = []
        for ham_dosya in ham.get("dosyalar", []):
            if not isinstance(ham_dosya, dict):
                continue
            dosyalar.append({
                "yol": str(ham_dosya.get("dosya") or ""),
                "genislik": int(ham_dosya.get("genislik") or 0),
                "yukseklik": 0,
                "bayt": 0,
                "bicim": str(ham.get("bicim") or ""),
            })
        kayitlar.append({
            "kaynak": "unsplash",
            "kimlik": str(ham.get("id") or ""),
            "ad": str(ham.get("ad") or ""),
            "baslik": metin_temizle(ham.get("aciklama"), 120),
            "lisans": str(ham.get("lisans") or "Unsplash License"),
            "lisans_sinifi": LISANS_SERBEST_TICARI,
            "sayfa_url": str(ham.get("fotograf_sayfasi") or ""),
            "fotografci": {
                "ad": str(fotografci.get("ad") or ""),
                "profil": str(fotografci.get("profil_url") or ""),
            },
            "dosyalar": dosyalar,
            "atif_html": str(ham.get("atif_html") or ""),
            "ticari_durum": str(ham.get("ticari_durum") or ONAY_BEKLIYOR),
            "ticari_onay": ham.get("ticari_onay") if isinstance(ham.get("ticari_onay"), dict) else {},
            "kayit_zamani": str(ham.get("indirme_tarihi") or simdi_iso()),
            "goc": "v1",
        })
    manifest = bos_manifest()
    manifest["kayitlar"] = kayitlar
    return manifest


def _kayit_normalize(ham: Any) -> dict[str, Any] | None:
    if not isinstance(ham, dict):
        return None
    kaynak = str(ham.get("kaynak") or "")
    kimlik = str(ham.get("kimlik") or "")
    ad = str(ham.get("ad") or "")
    if not kaynak or not kimlik or not ad:
        return None
    kayit = dict(ham)
    kayit["kaynak"] = kaynak
    kayit["kimlik"] = kimlik
    kayit["ad"] = ad
    if not isinstance(kayit.get("dosyalar"), list):
        kayit["dosyalar"] = []
    if not isinstance(kayit.get("ticari_onay"), dict):
        kayit["ticari_onay"] = {}
    return kayit


def manifest_oku(klasor: Path, kurtar: bool = False) -> tuple[dict[str, Any], str | None]:
    """credits.json'ı okur; bozuksa kurtar bayrağı olmadan durur, v1 biçimini kalıcı göç ettirir."""
    yol = klasor / MANIFEST_ADI
    if not yol.is_file():
        return bos_manifest(), None
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as hata:
        return _bozuk_isle(yol, hata, kurtar)
    if not isinstance(veri, dict):
        return _bozuk_isle(yol, ValueError("manifest nesne değil"), kurtar)
    if isinstance(veri.get("fotograflar"), list):
        goc = _v1_goc(veri)
        manifest_yaz(klasor, goc)
        return goc, "credits.json v1 biçimi v2'ye göç edildi ve kaydedildi."
    kayitlar: list[dict[str, Any]] = []
    atlanan = 0
    for ham in veri.get("kayitlar", []) if isinstance(veri.get("kayitlar"), list) else []:
        kayit = _kayit_normalize(ham)
        if kayit is None:
            atlanan += 1
            continue
        kayitlar.append(kayit)
    manifest = bos_manifest()
    manifest["olusturma"] = str(veri.get("olusturma") or manifest["olusturma"])
    manifest["kayitlar"] = kayitlar
    uyari = f"{atlanan} geçersiz kayıt atlandı." if atlanan else None
    return manifest, uyari


def _bozuk_isle(yol: Path, hata: Exception, kurtar: bool) -> tuple[dict[str, Any], str | None]:
    if not kurtar:
        raise AracHatasi(
            CIKIS_DOGRULAMA,
            "credits.json bozuk veya okunamadı; dosyayı düzeltin veya `--kurtar` ile yedekleyip yeni manifest başlatın.",
            type(hata).__name__,
        ) from hata
    yedek = yol.with_name(f"{MANIFEST_ADI}.bozuk-{simdi_iso().replace(':', '').replace('-', '')[:15]}")
    sira = 2
    while yedek.exists():
        yedek = yol.with_name(f"{yedek.name}-{sira}")
        sira += 1
    try:
        yol.replace(yedek)
    except OSError as yedek_hatasi:
        raise AracHatasi(
            CIKIS_DOGRULAMA, "Bozuk credits.json yedeklenemedi; dosyayı elle kontrol edin."
        ) from yedek_hatasi
    return bos_manifest(), f"Bozuk credits.json yedeklendi: {yedek.name} ({type(hata).__name__})."


def manifest_yaz(klasor: Path, manifest: dict[str, Any]) -> None:
    """Manifesti atomik olarak yazar."""
    veri = {
        "surum": MANIFEST_SURUM,
        "olusturma": str(manifest.get("olusturma") or simdi_iso()),
        "guncelleme": simdi_iso(),
        "kayitlar": [kayit for kayit in manifest.get("kayitlar", []) if isinstance(kayit, dict)],
    }
    gorunum = (json.dumps(veri, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomik_yaz(klasor / MANIFEST_ADI, gorunum)


def kayit_bul(
    manifest: dict[str, Any],
    kaynak: str | None = None,
    kimlik: str | None = None,
    ad: str | None = None,
) -> dict[str, Any] | None:
    """Kaydı kaynak+kimlik veya ad ile bulur."""
    for kayit in manifest.get("kayitlar", []):
        if not isinstance(kayit, dict):
            continue
        if kimlik is not None and kaynak is not None:
            if kayit.get("kaynak") == kaynak and str(kayit.get("kimlik")) == str(kimlik):
                return kayit
        elif ad is not None and kayit.get("ad") == ad:
            return kayit
    return None


def kayit_ekle(manifest: dict[str, Any], kayit: dict[str, Any]) -> dict[str, Any]:
    """Aynı kaynak+kimlik kaydını günceller, yoksa sona ekler."""
    mevcut = kayit_bul(manifest, kayit.get("kaynak"), kayit.get("kimlik"))
    if mevcut is not None:
        mevcut.clear()
        mevcut.update(kayit)
        return mevcut
    manifest.setdefault("kayitlar", []).append(kayit)
    return kayit


def _disk_cakismasi(klasor: Path | None, ad: str) -> bool:
    if klasor is None or not klasor.is_dir():
        return False
    return any(klasor.glob(f"{ad}-*"))


def ad_benzersiz(
    manifest: dict[str, Any],
    istenen: str,
    kaynak: str,
    kimlik: str,
    klasor: Path | None = None,
) -> str:
    """Aynı adı başka görsel veya diskteki sahipsiz dosya kullanıyorsa sonuna sayı ekler."""
    sahip = kayit_bul(manifest, ad=istenen)
    if sahip is None and not _disk_cakismasi(klasor, istenen):
        return istenen
    if sahip is not None and sahip.get("kaynak") == kaynak and str(sahip.get("kimlik")) == str(kimlik):
        return istenen
    sira = 2
    while True:
        aday = f"{istenen}-{sira}"
        sahip = kayit_bul(manifest, ad=aday)
        sahipsiz = _disk_cakismasi(klasor, aday)
        if sahip is None and not sahipsiz:
            return aday
        if sahip is not None and sahip.get("kaynak") == kaynak and str(sahip.get("kimlik")) == str(kimlik):
            return aday
        sira += 1


def onay_yaz(
    manifest: dict[str, Any],
    karar: dict[str, str],
    durum: str,
    kaynak: str | None = None,
    kimlik: str | None = None,
    ad: str | None = None,
) -> dict[str, Any]:
    """Ticari onay kararını kayda işler."""
    kayit = kayit_bul(manifest, kaynak, kimlik, ad)
    if kayit is None:
        raise AracHatasi(CIKIS_BULUNAMADI, "Kayıt bulunamadı; önce indir veya --ad ile mevcut kaydı seç.")
    kayit["ticari_durum"] = durum
    kayit["ticari_onay"] = karar
    return kayit


def _temel_kayit(
    *,
    kaynak: str,
    kimlik: str,
    ad: str,
    baslik: str,
    lisans: str,
    lisans_sinifi: str,
    lisans_url: str,
    sayfa_url: str,
    fotografci_ad: str,
    fotografci_profil: str,
    dosyalar: list[dict[str, Any]],
    atif_html: str | None,
    ticari: dict[str, Any],
) -> dict[str, Any]:
    return {
        "kaynak": kaynak,
        "kimlik": kimlik,
        "ad": ad,
        "baslik": metin_temizle(baslik, 120),
        "lisans": lisans,
        "lisans_sinifi": lisans_sinifi,
        "lisans_url": lisans_url,
        "sayfa_url": sayfa_url,
        "fotografci": {"ad": fotografci_ad, "profil": fotografci_profil},
        "dosyalar": dosyalar,
        "atif_html": atif_html or "",
        "ticari_degerlendirme": ticari,
        "ticari_durum": ONAY_BEKLIYOR,
        "ticari_onay": {},
        "kayit_zamani": simdi_iso(),
    }


def kayit_uret(
    aday: Aday,
    ad: str,
    dosyalar: list[dict[str, Any]],
    atif_html: str | None,
    ticari: dict[str, Any],
    lisans_url: str = "",
) -> dict[str, Any]:
    """İndirme sonucundan v2 kayıt sözlüğü üretir."""
    kayit = _temel_kayit(
        kaynak=aday.kaynak,
        kimlik=str(aday.kimlik),
        ad=ad,
        baslik=aday.baslik,
        lisans=aday.lisans_adi,
        lisans_sinifi=aday.lisans_sinifi,
        lisans_url=lisans_url or str(aday.ek.get("lisans_url") or ""),
        sayfa_url=aday.sayfa_url,
        fotografci_ad=aday.fotografci,
        fotografci_profil=aday.profil_url,
        dosyalar=dosyalar,
        atif_html=atif_html,
        ticari=ticari,
    )
    kayit["orijinal_kaynak"] = str(aday.ek.get("orijinal_kaynak") or "")
    kayit["saglayici"] = str(aday.ek.get("saglayici") or "")
    return kayit


def kayit_uret_yerel(
    *,
    kimlik: str,
    ad: str,
    baslik: str,
    lisans: str,
    lisans_sinifi: str,
    lisans_url: str,
    sayfa_url: str,
    varlik_url: str,
    fotografci: str,
    profil_url: str,
    dosyalar: list[dict[str, Any]],
    atif_html: str | None,
    ticari: dict[str, Any],
    yontem: str,
    kaynak_olcu: tuple[int, int],
    buyutuldu: bool,
    icerik_sha256: str,
) -> dict[str, Any]:
    """Tarayıcıdan veya yerelden alınan görselin v2 kaydını üretir."""
    kayit = _temel_kayit(
        kaynak=KAYNAK_TARAYICI,
        kimlik=kimlik,
        ad=ad,
        baslik=baslik,
        lisans=lisans,
        lisans_sinifi=lisans_sinifi,
        lisans_url=lisans_url,
        sayfa_url=sayfa_url,
        fotografci_ad=fotografci,
        fotografci_profil=profil_url,
        dosyalar=dosyalar,
        atif_html=atif_html,
        ticari=ticari,
    )
    kayit.update({
        "varlik_url": varlik_url,
        "icerik_sha256": icerik_sha256,
        "yontem": yontem,
        "kaynak_olcu": {"genislik": kaynak_olcu[0], "yukseklik": kaynak_olcu[1]},
        "buyutuldu": buyutuldu,
    })
    return kayit


def onay_devam_ettir(onceki: Any, yeni: dict[str, Any], alanlar: tuple[str, ...]) -> bool:
    """Kaydın lisans/kaynak/atıf alanları değişmediyse önceki onayın korunabileceğini bildirir."""
    return isinstance(onceki, dict) and all(onceki.get(alan) == yeni.get(alan) for alan in alanlar)


def onaysiz_kayitlar(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Ticari onayı tamamlanmamış kayıtları döndürür."""
    return [
        kayit for kayit in manifest.get("kayitlar", [])
        if isinstance(kayit, dict) and kayit.get("ticari_durum") not in (TICARI_ONAYLANDI, TICARI_REDDEDILDI)
    ]


def yol_coz(yol: str, klasor: Path | None = None) -> Path:
    """Manifestteki göreli dosya yolunu çalışma dizinine ve klasöre göre çözer."""
    hedef = Path(yol)
    if hedef.is_absolute():
        return hedef
    adaylar = [Path.cwd() / hedef]
    if klasor is not None:
        adaylar.extend([Path(klasor) / hedef, Path(klasor) / hedef.name])
    for aday in adaylar:
        if aday.is_file():
            return aday
    return adaylar[0]


def eksik_dosyalar(manifest: dict[str, Any], klasor: Path | None = None) -> list[str]:
    """Manifestte kayıtlı olup diskte bulunmayan dosya yollarını döndürür."""
    eksik = []
    for kayit in manifest.get("kayitlar", []):
        if not isinstance(kayit, dict):
            continue
        for dosya in kayit.get("dosyalar", []):
            if not isinstance(dosya, dict):
                continue
            yol = str(dosya.get("yol") or "")
            if not yol:
                continue
            if not yol_coz(yol, klasor).is_file():
                eksik.append(yol)
    return eksik
