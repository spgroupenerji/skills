"""Adaptör yardımcıları: güvenli alan erişimi, URL ve varyant üretimi."""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

from ..model import Varyant
from ..ortak import host_guvenli


def alan(veri: Any, anahtar: str, varsayilan: Any = None) -> Any:
    """Sözlükten güvenli alan okur."""
    if not isinstance(veri, dict):
        return varsayilan
    deger = veri.get(anahtar)
    return varsayilan if deger is None else deger


def liste(veri: Any, anahtar: str) -> list[Any]:
    """Sözlükteki listeyi, yoksa boş listeyi döndürür."""
    deger = alan(veri, anahtar)
    return deger if isinstance(deger, list) else []


def sozluk(veri: Any, anahtar: str) -> dict[str, Any]:
    """Sözlükteki iç sözlüğü, yoksa boş sözlüğü döndürür."""
    deger = alan(veri, anahtar)
    return deger if isinstance(deger, dict) else {}


def tam_sayi(deger: Any, varsayilan: int = 0) -> int:
    """Değeri güvenli biçimde tam sayıya çevirir."""
    try:
        return int(float(deger))
    except (TypeError, ValueError):
        return varsayilan


def metin_html_temizle(veri: Any, sinir: int = 240) -> str:
    """HTML etiketlerini söker, boşlukları toparlar."""
    metin = re.sub(r"<[^>]+>", " ", str(veri or ""))
    return re.sub(r"\s+", " ", metin).strip()[:sinir]


def guvenli_url(deger: Any) -> str:
    """Yalnız güvenli http(s) adresini döndürür; değilse boş metin."""
    url = str(deger or "").strip()
    if not url or not url.startswith(("https://", "http://")):
        return ""
    return url if host_guvenli(url) else ""


def bicim_tahmin(url: str, varsayilan: str = "jpg") -> str:
    """URL uzantısından görsel biçimini tahmin eder."""
    yol = urllib.parse.urlsplit(url).path.lower()
    for uzanti, bicim in ((".webp", "webp"), (".png", "png"), (".jpg", "jpg"), (".jpeg", "jpg"), (".jfif", "jpg")):
        if yol.endswith(uzanti):
            return bicim
    return varsayilan


def varyantlari_uret(
    adaylar: list[tuple[int, str, str | None]],
    izinli: tuple[str, ...],
) -> tuple[Varyant, ...]:
    """URL/izin doğrulaması yapıp tekrarsız, büyükten küçüğe varyant listesi üretir."""
    gorulen: set[tuple[int, str]] = set()
    sonuc: list[Varyant] = []
    for genislik, url, bicim in adaylar:
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            continue
        if not host_guvenli(url, izinli):
            continue
        tur = bicim or bicim_tahmin(url)
        anahtar = (int(genislik), tur)
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        sonuc.append(Varyant(int(genislik), url, tur))
    sonuc.sort(key=lambda varyant: varyant.genislik, reverse=True)
    return tuple(sonuc)
