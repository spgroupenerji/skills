"""Kaynak adaptör kayıt defteri."""

from __future__ import annotations

from typing import Any

from .openverse import OpenverseKaynak
from .pexels import PexelsKaynak
from .pixabay import PixabayKaynak
from .unsplash import UnsplashKaynak
from .wikimedia import WikimediaKaynak

KAYNAKLAR: dict[str, Any] = {
    kaynak.ad: kaynak
    for kaynak in (
        PexelsKaynak(),
        PixabayKaynak(),
        UnsplashKaynak(),
        OpenverseKaynak(),
        WikimediaKaynak(),
    )
}
KAYNAK_ADLARI: tuple[str, ...] = tuple(KAYNAKLAR)