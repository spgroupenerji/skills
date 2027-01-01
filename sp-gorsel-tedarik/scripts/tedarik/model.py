"""Araç veri modeli: arama isteği, aday, varyant ve kaynak sözleşmesi."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .sabitler import VARSAYILAN_ADET


@dataclass(frozen=True)
class Varyant:
    """Bir adayın indirilebilir genişlik varyantı."""

    genislik: int
    url: str
    bicim: str = "jpg"
    yukseklik: int | None = None


@dataclass(frozen=True)
class Aday:
    """Kaynaklardan bağımsız, ticari değerlendirmeye hazır görsel adayı."""

    kaynak: str
    kimlik: str
    baslik: str
    genislik: int
    yukseklik: int
    lisans_adi: str
    lisans_sinifi: str
    sayfa_url: str
    varyantlar: tuple[Varyant, ...]
    fotografci: str = ""
    profil_url: str = ""
    aciklama: str = ""
    risk_metni: str = ""
    ek: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AramaIstegi:
    """Kaynak adaptörlerine geçen normalize arama isteği."""

    konu: str
    adet: int = VARSAYILAN_ADET
    yon: str | None = None
    min_genislik: int = 0
    sayfa: int = 1
    kategori: str = "genel"
