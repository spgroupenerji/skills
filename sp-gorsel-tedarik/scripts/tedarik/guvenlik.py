"""Ticari güvenlik: lisans engeli, içerik riski heuristiği ve onay kaydı."""

from __future__ import annotations

import re
from typing import Any

from .hata import AracHatasi
from .model import Aday
from .ortak import metin_temizle, simdi_iso, turkce_kucult
from .sabitler import (
    CIKIS_KULLANIM,
    CIKIS_TICARI,
    LISANS_KAMU_MALI,
    LISANS_KOSULLU,
    LISANS_SERBEST_TICARI,
    TICARI_ENGELLI,
    TICARI_MANUEL,
    TICARI_ONAYLANDI,
    TICARI_ONAY_UYGUN,
    TICARI_ONAY_UYGUN_DEGIL,
    TICARI_REDDEDILDI,
    TICARI_UYGUN,
)

RISK_TERIMLERI: dict[str, tuple[str, ...]] = {
    "insan": (
        "man", "woman", "person", "people", "child", "kid", "face", "portrait",
        "selfie", "group", "team", "businessman", "family", "hand", "hands", "insan",
        "kisi", "kisiler", "cocuk", "cocuklar", "yuz", "yuzler", "portre", "grup", "ekip", "aile", "eller",
    ),
    "marka": (
        "logo", "brand", "trademark", "billboard", "storefront", "marka",
        "tabela", "urun", "apple", "google", "microsoft", "nike", "samsung",
        "tesla", "coca", "pepsi", "adidas", "starbucks", "ikea",
    ),
    "eser": (
        "painting", "artwork", "sculpture", "mural", "graffiti", "statue",
        "eser", "heykel", "duvar-resmi", "sanat-eseri",
    ),
    "hassas": (
        "guns", "handgun", "firearm", "rifle", "pistol", "weapon", "violence", "blood",
        "nude", "naked", "drug", "smoking", "alcohol", "gambling", "politics", "religion",
        "military", "police", "money", "medical", "silah", "siddet", "kan", "ciplak",
        "uyusturucu", "sigara", "alkol", "kumar", "siyaset", "din", "dinler", "asker",
        "polis", "para", "tibbi",
    ),
}

_TICARI_ONAY_KARARLARI = (TICARI_ONAY_UYGUN, TICARI_ONAY_UYGUN_DEGIL)

LISANS_RISK_TERIMLERI = (
    "cc by", "cc-by", "by-nc", "by-nd", "by-sa", "/licenses/by/",
    "noncommercial", "non-commercial",
    "editorial", "editoryal",
    "premium", "plus", "unsplash+",
    "rights managed", "rights-managed", "all rights reserved",
    "getty", "shutterstock", "adobe stock", "alamy", "istock", "dreamstime",
    "no known copyright restrictions", "flickr-7", "flickr 7",
    "hakları saklıdır", "tüm hakları", "izinsiz kullanılamaz",
    "ticari kullanım yasak", "ticari amaçla kullanılamaz",
    "yalnızca editoryal", "sadece editoryal", "özel izin",
    "izin gereklidir", "kopyalanamaz", "dağıtılamaz", "kişisel kullanım",
)

_LISANS_SINIF_ISARETLERI = (
    ("kamu-mali", ("cc0", "public domain", "kamu mali", "kamu-mali", "publicdomain/zero", "publicdomain/mark")),
    ("serbest-ticari", ("pexels license", "pixabay content license", "unsplash license")),
)


def lisans_metni_riskleri(metin: str) -> list[str]:
    """Lisans metninde ticari kullanımı kısıtlayan ifadeleri bulur (Türkçe dâhil)."""
    kucuk = turkce_kucult(metin)
    terimler = {turkce_kucult(terim) for terim in LISANS_RISK_TERIMLERI}
    return [terim for terim in sorted(terimler) if terim and terim in kucuk]


def lisans_url_riskleri(url: str) -> list[str]:
    """Lisans URL'sinde koşullu/ticari kısıtlı Creative Commons yolunu yakalar."""
    kucuk = (url or "").lower()
    riskler: list[str] = []
    if any(parca in kucuk for parca in ("by-nc", "by-nd", "by-sa", "/licenses/by/")):
        riskler.append("lisans url koşullu")
    return riskler


def lisans_url_sinifi(url: str) -> str | None:
    """Bilinen lisans URL'lerinden lisans sınıfını çıkarır; bilinmiyorsa None."""
    kucuk = (url or "").lower()
    if any(parca in kucuk for parca in ("publicdomain/zero", "publicdomain/mark", "publicdomain")):
        return LISANS_KAMU_MALI
    if any(host in kucuk for host in ("unsplash.com/license", "pexels.com/license", "pixabay.com/service/license")):
        return LISANS_SERBEST_TICARI
    return None


def lisans_metni_sinifi(metin: str) -> str | None:
    """Lisans metninden açıkça anlaşılan sınıfı döndürür; belirsizse None."""
    kucuk = turkce_kucult(metin)
    for sinif, isaretler in _LISANS_SINIF_ISARETLERI:
        if any(turkce_kucult(isaret) in kucuk for isaret in isaretler):
            return sinif
    return None


def lisans_sinif_tutarsizliklari(metin: str, sinif: str, url: str) -> list[str]:
    """Beyan edilen lisans sınıfını metin ve URL işaretleriyle çapraz doğrular."""
    sorunlar: list[str] = []
    metin_sinifi = lisans_metni_sinifi(metin)
    url_sinifi = lisans_url_sinifi(url)
    if metin_sinifi and metin_sinifi != sinif:
        sorunlar.append(f"lisans metni {metin_sinifi} sınıfına işaret ediyor")
    if url_sinifi and url_sinifi != sinif:
        sorunlar.append(f"lisans URL'si {url_sinifi} sınıfına işaret ediyor")
    return sorunlar


def _terim_eslesir(tokens: list[str], terim: str) -> bool:
    parcalar = re.findall(r"[a-z0-9]+", turkce_kucult(terim))
    if not parcalar:
        return False
    if len(parcalar) > 1:
        uzunluk = len(parcalar)
        return any(tokens[sira:sira + uzunluk] == parcalar for sira in range(len(tokens) - uzunluk + 1))
    hedef = parcalar[0]
    if len(hedef) >= 5:
        return any(token == hedef or token.startswith(hedef) for token in tokens)
    return hedef in tokens


def riskleri_bul(metin: str) -> list[str]:
    """Metindeki risk kategorilerini kelime sınırlı eşleşmeyle döndürür."""
    tokens = re.findall(r"[a-z0-9]+", turkce_kucult(metin))
    if not tokens:
        return []
    bulunan: list[str] = []
    for kategori, terimler in RISK_TERIMLERI.items():
        if any(_terim_eslesir(tokens, terim) for terim in terimler):
            bulunan.append(kategori)
    return bulunan


def ticari_degerlendir(aday: Aday) -> dict[str, Any]:
    """Adayı ticari kullanım açısından sınıflandırır."""
    if aday.lisans_sinifi == LISANS_KOSULLU:
        return {"durum": TICARI_ENGELLI, "riskler": ["lisans kosullu"]}
    metin = " ".join((aday.risk_metni, aday.baslik, aday.aciklama))
    riskler = riskleri_bul(metin)
    if riskler:
        return {"durum": TICARI_MANUEL, "riskler": riskler}
    return {"durum": TICARI_UYGUN, "riskler": []}


def kapi(degerlendirme: dict[str, Any]) -> None:
    """Engelli adayı indirme aşamasında durdurur."""
    if degerlendirme.get("durum") != TICARI_ENGELLI:
        return
    riskler = ", ".join(str(risk) for risk in degerlendirme.get("riskler", []))
    raise AracHatasi(CIKIS_TICARI, f"Ticari risk: görsel indirilmedi ({riskler or 'engel'}).")


def onay_kaydi(karar: str, onaylayan: str, not_metni: str) -> dict[str, str]:
    """Görsel denetim onayını doğrular ve kayıt sözlüğü üretir."""
    if karar not in _TICARI_ONAY_KARARLARI:
        raise AracHatasi(CIKIS_KULLANIM, f"--karar {TICARI_ONAY_UYGUN} veya {TICARI_ONAY_UYGUN_DEGIL} olmalı.")
    onaylayan_temiz = metin_temizle(onaylayan, 80)
    if not onaylayan_temiz:
        raise AracHatasi(CIKIS_KULLANIM, "--onaylayan zorunlu (denetimi yapan kişi).")
    return {
        "karar": karar,
        "onaylayan": onaylayan_temiz,
        "tarih": simdi_iso(),
        "not": metin_temizle(not_metni, 240),
    }


def onay_durumu(karar: str) -> str:
    """Onay kararını kayıt durumuna çevirir."""
    return TICARI_ONAYLANDI if karar == TICARI_ONAY_UYGUN else TICARI_REDDEDILDI
