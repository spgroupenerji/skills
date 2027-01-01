"""Tarayıcı sarmalayıcısı üzerinden DPR'lı ekran görüntüsü yakalama; özgün varlık indirilemediğinde son çare."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .hata import AracHatasi
from .indirici import gorsel_olcu
from .ortak import gorsel_dogrula, host_guvenli, yonlendirme_guvenli
from .sabitler import AZAMI_GORSEL_BAYT, CIKIS_DOGRULAMA, CIKIS_KULLANIM, CIKIS_UYUM

VARSAYILAN_SARMALAYICI = Path(".agents") / "agents-tr" / "tarayici" / "tarayici.mjs"
SARMALAYICI_ORTAMI = "GORSEL_TARAYICI_SARMALAYICI"
YAKALAMA_ZAMAN_ASIMI = 90
OLCU_BETIGI = (
    "() => { const i = document.querySelector('img');"
    " return i && i.naturalWidth ? {genislik: i.naturalWidth, yukseklik: i.naturalHeight, url: location.href} : null; }"
)
KENAR_BETIGI = (
    "() => { const i = document.querySelector('img');"
    " for (const el of [document.documentElement, document.body]) { el.style.margin = '0'; el.style.overflow = 'hidden'; }"
    " Object.assign(i.style, {position: 'fixed', left: '0', top: '0', margin: '0'});"
    " const r = i.getBoundingClientRect();"
    " return {sol: r.left, ust: r.top, genislik: r.width, yukseklik: r.height}; }"
)
KADRAJ_TOLERANSI = 1.0
SECILI_SAYFA = re.compile(r"^(\d+):.*\[selected\]", re.MULTILINE)
BETIK_SONUCU = re.compile(r"```json\s*(.*?)\s*```", re.DOTALL)

_calistir = subprocess.run


def sarmalayici_yolu() -> Path:
    """Sarmalayıcı betiğinin yolunu ortam değişkeninden ya da kullanıcı dizininden çözer."""
    deger = os.environ.get(SARMALAYICI_ORTAMI, "").strip()
    return Path(deger) if deger else Path.home() / VARSAYILAN_SARMALAYICI


def _cd(arguman: list[str], yol: Path) -> str:
    """Sarmalayıcı üzerinden bir tarayıcı geliştirici aracı komutu çalıştırır; başarısızsa uyum hatası yükseltir."""
    if not yol.is_file():
        raise AracHatasi(
            CIKIS_UYUM,
            f"Tarayıcı sarmalayıcı bulunamadı: {yol}. Tarayıcıyı açmak için: node <sarmalayıcı> ac",
            f"Yol {SARMALAYICI_ORTAMI} değişkeniyle verilebilir; varsayılan {VARSAYILAN_SARMALAYICI.as_posix()}",
        )
    try:
        sonuc = _calistir(
            ["node", str(yol), "cd", *arguman],
            capture_output=True, text=True, encoding="utf-8", timeout=YAKALAMA_ZAMAN_ASIMI,
        )
    except (OSError, subprocess.TimeoutExpired) as hata:
        raise AracHatasi(CIKIS_UYUM, f"Tarayıcı adımı çalıştırılamadı: {arguman[0]}", str(hata)[:180]) from hata
    if sonuc.returncode != 0:
        raise AracHatasi(
            CIKIS_UYUM, f"Tarayıcı adımı başarısız: {arguman[0]}", (sonuc.stderr or sonuc.stdout).strip()[:240]
        )
    return sonuc.stdout or ""


def _betik_sonucu(cikti: str) -> Any:
    """Sayfa içi betik çıktısındaki JSON bloğunu çıkarır."""
    eslesme = BETIK_SONUCU.search(cikti)
    if eslesme is None:
        raise AracHatasi(CIKIS_UYUM, "Tarayıcı betik sonucu okunamadı.", cikti.strip()[:180])
    try:
        return json.loads(eslesme.group(1))
    except ValueError as hata:
        raise AracHatasi(CIKIS_UYUM, "Tarayıcı betik sonucu geçerli JSON değil.", str(hata)[:120]) from hata


def gorsel_yakala(url: str, dpr: int = 2, yol: Path | None = None) -> tuple[bytes, dict[str, Any]]:
    """Görseli kendi sekmesinde doğal boyut ve DPR ile açıp kadrajı tam görsel yapan ekran görüntüsü döndürür."""
    if not host_guvenli(url):
        raise AracHatasi(CIKIS_KULLANIM, "--url https (veya yerel http) olmalı.")
    yol = yol or sarmalayici_yolu()
    secili = SECILI_SAYFA.search(_cd(["new_page", url], yol))
    if secili is None:
        raise AracHatasi(CIKIS_UYUM, "Yakalama sayfası açılamadı; tarayıcı açık mı?", f"node {yol} ac")
    sayfa = secili.group(1)
    uyari: str | None = None
    try:
        olcu = _betik_sonucu(_cd(["evaluate_script", OLCU_BETIGI, "--pageId", sayfa], yol))
        if not isinstance(olcu, dict) or not olcu.get("genislik") or not olcu.get("yukseklik"):
            raise AracHatasi(CIKIS_UYUM, "Sayfa doğrudan bir görsel değil; görselin kendi URL'sini --url ile ver.")
        varilan_url = str(olcu.get("url") or url)
        if not yonlendirme_guvenli(url, varilan_url):
            raise AracHatasi(CIKIS_UYUM, "Güvensiz yönlendirme hedefi; görsel yakalanmadı.", varilan_url[:180])
        _cd(["emulate", sayfa, "--viewport", f"{olcu['genislik']}x{olcu['yukseklik']}x{dpr}"], yol)
        kutu = _betik_sonucu(_cd(["evaluate_script", KENAR_BETIGI, "--pageId", sayfa], yol))
        try:
            sapma = (
                float(kutu["sol"]), float(kutu["ust"]),
                float(kutu["genislik"]) - olcu["genislik"], float(kutu["yukseklik"]) - olcu["yukseklik"],
            )
        except (KeyError, TypeError, ValueError) as hata:
            raise AracHatasi(CIKIS_UYUM, "Görsel kadrajı okunamadı.", str(kutu)[:120]) from hata
        if any(abs(deger) > KADRAJ_TOLERANSI for deger in sapma):
            raise AracHatasi(CIKIS_UYUM, "Görsel kadraja tam oturmadı; arayüz kalıntısı riski var.", str(sapma))
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as gecici:
            hedef = Path(gecici.name)
        try:
            _cd(["take_screenshot", sayfa, "--format", "png", "--filePath", str(hedef)], yol)
            boyut = hedef.stat().st_size
            if boyut > AZAMI_GORSEL_BAYT:
                raise AracHatasi(CIKIS_DOGRULAMA, "Ekran görüntüsü boyut sınırı aştı.", f"{boyut} bayt")
            govde = hedef.read_bytes()
        finally:
            hedef.unlink(missing_ok=True)
    finally:
        try:
            _cd(["close_page", sayfa], yol)
        except AracHatasi as hata:
            uyari = hata.mesaj
    gorsel_dogrula(govde)
    piksel = gorsel_olcu(govde)
    beklenen = (olcu["genislik"] * dpr, olcu["yukseklik"] * dpr)
    if piksel != beklenen:
        raise AracHatasi(CIKIS_UYUM, "Ekran görüntüsü beklenen piksel boyutunda değil.", f"{piksel} != {beklenen}")
    return govde, {
        "dpr": dpr,
        "dogal_olcu": {"genislik": olcu["genislik"], "yukseklik": olcu["yukseklik"]},
        "uyarilar": [f"Yakalama sayfası kapatılamadı: {uyari}"] if uyari else [],
    }
