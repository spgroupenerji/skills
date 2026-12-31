#!/usr/bin/env python3
"""sp-video-tedarik — ticari güvenli video tedariki CLI.

Tek-dosyalı araç. Komutlar:
  kaynaklar   Kaynak, lisans sınıfı, anahtar, ffmpeg/ffprobe, Pillow durumu
  ara         Tek kaynak / auto yönlendirmesiyle video adayı listesi
  toplu-ara   Plan dosyasından çoklu video araması
  onizle      Arama JSON'dan posterli HTML karşılaştırma galerisi
  indir       İndir, FFmpeg ile kırp/sessize al/kodla, poster + 5'li denetim, credits.json
  kaydet      Tarayıcıdan/yerelden gelen videoyu lisans kaydıyla arşive ekle
  onayla      5 kare denetim kararını credits.json'a yaz
  denetle     Onaysız / sessiz olmayan / posterior eksik kayıtları raporla
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

# sp-gorsel-tedarik ortak modülünden yeniden kullan (kodu kopyalamamak için)
_GORSEL_TEDARIK = Path(__file__).resolve().parents[2] / "sp-gorsel-tedarik" / "scripts"
if str(_GORSEL_TEDARIK) not in sys.path:
    sys.path.insert(0, str(_GORSEL_TEDARIK))
from tedarik.ortak import (  # noqa: E402
    atomik_yaz,
    host_guvenli,
    ikili_istek,
    json_istek,
    _baslik_ayarla as basliklar,
)

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------

MANIFEST_ADI = "credits.json"
MANIFEST_SURUM = 2
ONAY_BEKLIYOR = "manuel_dogrulama_gerekli"

VARSAYILAN_ADET = 6
VARSAYILAN_KALITE = 24
VARSAYILAN_MIN_GENISLIK = 1920
VARSAYILAN_MIN_SURE = 5
VARSAYILAN_MAX_SURE = 30
AZAMI_JSON_BAYT = 2_000_000
AZAMI_VIDEO_BAYT = 200_000_000
ZAMAN_ASIMI = 30
YENIDEN_DENEME = 3
GERI_CEKILME = (1, 2, 4)
ISTEMCI_AJANI = "sp-video-tedarik/1.0"

LISANS_KAMU_MALI = "kamu-mali"
LISANS_SERBEST_TICARI = "serbest-ticari"
LISANS_KOSULLU = "kosullu"

CIKIS_BASARILI = 0
CIKIS_KULLANIM = 2
CIKIS_API = 3
CIKIS_BULUNAMADI = 4
CIKIS_HIZ_LIMITI = 5
CIKIS_DOGRULAMA = 6
CIKIS_KODEK = 7
CIKIS_TICARI = 8

YEREL_HOSTLAR = ("localhost", "127.0.0.1", "::1")

KATEGORILER: dict[str, dict[str, Any]] = {
    "kurumsal": {
        "konu": "Modern iş, ofis, üretim, enerji, teknoloji, tesis, ürün",
        "api": ["pexels", "pixabay", "vimeo_cc0", "wikimedia"],
        "yedek": ["coverr.co", "mixkit.co", "isorepublic.com", "focastock.com"],
    },
    "genel": {
        "konu": "Nötr nesne, şehir, ulaşım, soyut geçiş, B-roll",
        "api": ["pexels", "pixabay", "wikimedia", "vimeo_cc0", "flickr_cc0"],
        "yedek": ["mixkit.co", "coverr.co", "lifeofvids.com", "splitshire.com"],
    },
    "doga-cevre": {
        "konu": "Doğa, güneş/rüzgar, deniz, orman, hava durumu, sürdürülebilirlik",
        "api": ["pexels", "pixabay", "wikimedia", "nasa"],
        "yedek": ["freenaturestock.com", "coverr.co", "noaa.gov", "mixkit.co"],
    },
    "bilim-uzay": {
        "konu": "Uzay, uydu, dünya görünümü, laboratuvar, mühendislik, havacılık",
        "api": ["nasa", "dvids", "wikimedia", "pixabay"],
        "yedek": ["svs.gsfc.nasa.gov", "noaa.gov"],
    },
    "endustri-saha": {
        "konu": "Ağır sanayi, altyapı, lojistik, denizcilik, hava çekimi (drone)",
        "api": ["pexels", "pixabay", "dvids", "wikimedia"],
        "yedek": ["mixkit.co", "coverr.co", "isorepublic.com"],
    },
    "tarih-arsiv": {
        "konu": "Tarihi film, belgesel arşiv, nostaljik doku, erken sinema",
        "api": ["loc", "internet_archive", "wikimedia", "flickr_cc0"],
        "yedek": ["archive.org/details/prelinger", "loc.gov/film-and-videos"],
    },
    "soyut-arkaplan": {
        "konu": "Web hero arka planı, döngüsel ışık/parçacık, hareketli grafik",
        "api": ["pixabay", "pexels", "vimeo_cc0", "wikimedia"],
        "yedek": ["mixkit.co", "coverr.co"],
    },
}

ANAHTAR_ORTAM = {
    "pexels": "PEXELS_API_KEY",
    "pixabay": "PIXABAY_API_KEY",
    "vimeo_cc0": "VIMEO_ACCESS_TOKEN",
    "flickr_cc0": "FLICKR_API_KEY",
    "dvids": "DVIDS_API_KEY",
    "coverr": "COVERR_API_KEY",
}

ANAHTARSIZ_KAYNAKLAR = ("nasa", "wikimedia", "loc", "internet_archive")

DENETIM_ORANLARI = (0.10, 0.30, 0.50, 0.70, 0.90)


class AracHatasi(Exception):
    """Çıkış kodu taşıyan CLI hatası."""

    def __init__(self, kod: int, mesaj: str, detay: str | None = None) -> None:
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj
        self.detay = detay or ""


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def simdi_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def slug_uret(metin: str, yedek: str = "video") -> str:
    temiz = re.sub(r"[^a-z0-9]+", "-", metin.lower().strip()).strip("-")
    if not temiz:
        temiz = yedek
    return temiz[:80].strip("-") or yedek


def bos_manifest() -> dict[str, Any]:
    zaman = simdi_iso()
    return {"surum": MANIFEST_SURUM, "olusturma": zaman, "guncelleme": zaman, "kayitlar": []}


def manifest_oku(klasor: Path) -> tuple[dict[str, Any], str | None]:
    yol = klasor / MANIFEST_ADI
    if not yol.is_file():
        return bos_manifest(), None
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as hata:
        return _bozuk_yedekle(yol, hata)
    if not isinstance(veri, dict):
        return _bozuk_yedekle(yol, ValueError("manifest nesne degil"))
    kayitlar = [k for k in (_kayit_normalize(ham) for ham in veri.get("kayitlar", [])) if k]
    manifest = bos_manifest()
    manifest["olusturma"] = str(veri.get("olusturma") or manifest["olusturma"])
    manifest["kayitlar"] = kayitlar
    return manifest, None


def _bozuk_yedekle(yol: Path, hata: Exception) -> tuple[dict[str, Any], str | None]:
    yedek = yol.with_name(f"{MANIFEST_ADI}.bozuk-{simdi_iso().replace(':', '').replace('-', '')[:15]}")
    try:
        yol.replace(yedek)
    except OSError as yedek_hatasi:
        raise AracHatasi(CIKIS_DOGRULAMA, "Bozuk credits.json yedeklenemedi.") from yedek_hatasi
    return bos_manifest(), f"Bozuk credits.json yedeklendi: {yedek.name}"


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


def manifest_yaz(klasor: Path, manifest: dict[str, Any]) -> None:
    veri = {
        "surum": MANIFEST_SURUM,
        "olusturma": str(manifest.get("olusturma") or simdi_iso()),
        "guncelleme": simdi_iso(),
        "kayitlar": [k for k in manifest.get("kayitlar", []) if isinstance(k, dict)],
    }
    gorunum = (json.dumps(veri, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomik_yaz(klasor / MANIFEST_ADI, gorunum)


def kayit_bul(manifest: dict[str, Any], kaynak: str | None = None, kimlik: str | None = None, ad: str | None = None) -> dict[str, Any] | None:
    for kayit in manifest.get("kayitlar", []):
        if not isinstance(kayit, dict):
            continue
        if kimlik is not None and kaynak is not None:
            if kayit.get("kaynak") == kaynak and str(kayit.get("kimlik")) == str(kimlik):
                return kayit
        elif kimlik is not None and kaynak is None and str(kayit.get("kimlik")) == str(kimlik):
            return kayit
        elif ad is not None and kayit.get("ad") == ad:
            return kayit
    return None


def kayit_ekle(manifest: dict[str, Any], kayit: dict[str, Any]) -> dict[str, Any]:
    mevcut = kayit_bul(manifest, kayit.get("kaynak"), kayit.get("kimlik"))
    if mevcut is not None:
        mevcut.clear()
        mevcut.update(kayit)
        return mevcut
    manifest.setdefault("kayitlar", []).append(kayit)
    return kayit


def onay_yaz(manifest: dict[str, Any], karar: dict[str, str], durum: str, kaynak: str | None = None, kimlik: str | None = None, ad: str | None = None) -> dict[str, Any]:
    kayit = kayit_bul(manifest, kaynak, kimlik, ad)
    if kayit is None:
        raise AracHatasi(CIKIS_BULUNAMADI, "Kayıt bulunamadı; önce indir veya --ad ile mevcut kaydı seç.")
    kayit["ticari_durum"] = durum
    kayit["ticari_onay"] = karar
    return kayit


def onaysiz_kayitlar(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [k for k in manifest.get("kayitlar", []) if isinstance(k, dict) and k.get("ticari_durum") not in ("onaylandi", "reddedildi")]


# ---------------------------------------------------------------------------
# HTTP / ağ
# ---------------------------------------------------------------------------

def _tek_istek(url: str, basliklar: dict[str, str], azami_bayt: int) -> tuple[bytes, dict[str, str]]:
    istek = urllib.request.Request(url, headers=basliklar)
    try:
        with urllib.request.urlopen(istek, timeout=ZAMAN_ASIMI) as yanit:
            veri = yanit.read(azami_bayt + 1)
            baslik = {a.lower(): d for a, d in yanit.headers.items()}
    except urllib.error.HTTPError as hata:
        govde = hata.read(4096) if hata.fp else b""
        baslik = {a.lower(): d for a, d in (hata.headers or {}).items()}
        if hata.code == 429:
            raise AracHatasi(CIKIS_HIZ_LIMITI, "Hız limiti aşıldı.") from hata
        if hata.code in (401, 403):
            raise AracHatasi(CIKIS_API, "API erişimi reddedildi.") from hata
        if hata.code in (404, 410):
            raise AracHatasi(CIKIS_BULUNAMADI, "Kaynak bulunamadı.") from hata
        raise AracHatasi(CIKIS_API, f"API hatası (HTTP {hata.code}).") from hata
    except (urllib.error.URLError, TimeoutError, OSError) as hata:
        raise AracHatasi(CIKIS_API, "Ağ hatası: istek tamamlanamadı.") from hata
    if len(veri) > azami_bayt:
        raise AracHatasi(CIKIS_DOGRULAMA, f"Yanıt boyutu sınırı aştı ({azami_bayt} bayt).")
    return veri, baslik


def _istek(url: str, basliklar: dict[str, str], azami_bayt: int, hata_kodu: int = CIKIS_API) -> tuple[bytes, dict[str, str]]:
    if not host_guvenli(url):
        raise AracHatasi(CIKIS_DOGRULAMA, "Güvensiz veya desteklenmeyen URL.", url)
    son_hata = ""
    for deneme in range(YENIDEN_DENEME):
        try:
            return _tek_istek(url, basliklar, azami_bayt)
        except AracHatasi as hata:
            son_hata = hata.mesaj
            if hata.kod in (CIKIS_HIZ_LIMITI,) and deneme < YENIDEN_DENEME - 1:
                import time as _time
                _time.sleep(GERI_CEKILME[min(deneme, len(GERI_CEKILME) - 1)])
                continue
            raise
    raise AracHatasi(hata_kodu, f"İstek tamamlanamadı. {son_hata}")


def json_istek(url: str, ek_basliklar: dict[str, str] | None = None, hata_kodu: int = CIKIS_API, azami_bayt: int = AZAMI_JSON_BAYT) -> Any:
    govde, _ = _istek(url, basliklar(ek_basliklar, "application/json"), azami_bayt, hata_kodu)
    try:
        return json.loads(govde.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as hata:
        raise AracHatasi(CIKIS_DOGRULAMA, "API yanıtı geçerli JSON değil.") from hata


def ikili_istek(url: str, azami_bayt: int = AZAMI_VIDEO_BAYT) -> bytes:
    govde, _ = _istek(url, basliklar(None, "*/*"), azami_bayt)
    return govde


def env_deger(anahtar: str) -> str | None:
    return os.environ.get(anahtar, "").strip() or None


def ffmpeg_var() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=False, timeout=10)
        return True
    except (OSError, FileNotFoundError, subprocess.TimeoutExpired):
        return False


def ffprobe_var() -> bool:
    try:
        subprocess.run(["ffprobe", "-version"], capture_output=True, check=False, timeout=10)
        return True
    except (OSError, FileNotFoundError, subprocess.TimeoutExpired):
        return False


def pillow_var() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------------------
# FFmpeg işlemleri
# ---------------------------------------------------------------------------

def video_olcu(dosya: Path) -> tuple[int, int, float, int]:
    """Genişlik, yükseklik, saniye, fps döndürür (ffprobe gerekir)."""
    if not ffprobe_var():
        raise AracHatasi(CIKIS_DOGRULAMA, "ffprobe bulunamadı; video ölçüsü okunamadı.")
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
             "-show_entries", "format=duration",
             "-of", "json", str(dosya)],
            capture_output=True, text=True, check=True, timeout=30,
        ).stdout
        veri = json.loads(out)
        akis = veri["streams"][0]
        genislik = int(akis.get("width") or 0)
        yukseklik = int(akis.get("height") or 0)
        sure = float(veri.get("format", {}).get("duration") or 0)
        fps_str = akis.get("r_frame_rate") or "0/1"
        try:
            pay, payda = fps_str.split("/")
            fps = round(int(pay) / int(payda)) if int(payda) else 0
        except (ValueError, ZeroDivisionError):
            fps = 0
        return genislik, yukseklik, sure, fps
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError, OSError) as hata:
        raise AracHatasi(CIKIS_DOGRULAMA, f"ffprobe ölçü hatası: {hata}") from hata


def sessi_ve_kodla(girdi: Path, cikti: Path, sure_kirp: float | None = None, crf: int = 24) -> None:
    """Video'yu sessize alır, istersek başı/sonunu kırpar, H.264 + faststart kodlar."""
    if not ffmpeg_var():
        raise AracHatasi(CIKIS_DOGRULAMA, "ffmpeg bulunamadı; video işlemesi yapılamıyor.")
    komut = ["ffmpeg", "-y", "-i", str(girdi), "-an", "-c:v", "libx264", "-crf", str(crf),
             "-preset", "medium", "-movflags", "+faststart", "-pix_fmt", "yuv420p"]
    if sure_kirp:
        komut += ["-ss", "0", "-t", str(sure_kirp)]
    komut.append(str(cikti))
    try:
        subprocess.run(komut, capture_output=True, check=True, timeout=300)
    except subprocess.CalledProcessError as hata:
        raise AracHatasi(CIKIS_KODEK, f"ffmpeg kodlama hatası: {hata.stderr.decode(errors='replace')[-300:] if hata.stderr else hata}") from hata


def kare_cikar(dosya: Path, saniye: float, cikti: Path) -> None:
    """Belirli bir saniyedeki tek kareyi webp olarak çıkarır."""
    if not ffmpeg_var():
        raise AracHatasi(CIKIS_DOGRULAMA, "ffmpeg bulunamadı; kare çıkarılamıyor.")
    komut = ["ffmpeg", "-y", "-ss", str(saniye), "-i", str(dosya),
             "-frames:v", "1", "-q:v", "2", str(cikti)]
    try:
        subprocess.run(komut, capture_output=True, check=True, timeout=60)
    except subprocess.CalledProcessError as hata:
        raise AracHatasi(CIKIS_KODEK, f"ffmpeg kare çıkarma hatası: {hata}") from hata


def temas_sayfasi_olustur(kareler: list[tuple[float, Path]], cikti: Path) -> None:
    """5 kareyi tek webp ızgarasında birleştirir (Pillow gerekir)."""
    try:
        from PIL import Image
    except ImportError:
        raise AracHatasi(CIKIS_DOGRULAMA, "Pillow bulunamadı; temas sayfası üretilemiyor.")
    imgler = [Image.open(k[1]).convert("RGB") for k in kareler]
    if not imgler:
        raise AracHatasi(CIKIS_DOGRULAMA, "Kare yok; temas sayfası üretilemiyor.")
    w, h = imgler[0].size
    satir = 3
    sutun = 2
    kenar = 8
    grid_w = sutun * w + (sutun + 1) * kenar
    grid_h = satir * h + (satir + 1) * kenar
    tuval = Image.new("RGB", (grid_w, grid_h), (24, 24, 24))
    for idx, img in enumerate(imgler):
        r, d = divmod(idx, sutun)
        x = kenar + d * (w + kenar)
        y = kenar + r * (h + kenar)
        tuval.paste(img, (x, y))
    tuval.save(cikti, "WEBP", quality=85)
    for img in imgler:
        img.close()


def poster_olustur(dosya: Path, cikti: Path) -> None:
    """İlk anlamlı kareden poster.webp üretir."""
    kare_cikar(dosya, 1.0, cikti)


# ---------------------------------------------------------------------------
# Kaynak adaptörleri
# ---------------------------------------------------------------------------

class Kaynak:
    def __init__(self, ad: str, lisans_sinifi: str, anahtar_ortami: str | None = None) -> None:
        self.ad = ad
        self.lisans_sinifi = lisans_sinifi
        self.anahtar_ortami = anahtar_ortami

    def anahtar(self) -> str | None:
        if self.anahtar_ortami:
            return env_deger(self.anahtar_ortami)
        return None

    def ara(self, konu: str, adet: int, **kwargs: Any) -> list[dict[str, Any]]:
        raise NotImplementedError


class _Pexels(Kaynak):
    def ara(self, konu: str, adet: int, yon: str | None = None, min_genislik: int = 0, **kwargs: Any) -> list[dict[str, Any]]:
        anahtar = self.anahtar()
        if not anahtar:
            raise AracHatasi(CIKIS_API, "PEXELS_API_KEY tanımlı değil.")
        params = {"query": konu, "per_page": min(adet, 20)}
        if yon:
            params["orientation"] = yon
        if min_genislik:
            params["min_width"] = min_genislik
        url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(params)
        veri = json_istek(url, {"Authorization": anahtar})
        sonuc: list[dict[str, Any]] = []
        for v in veri.get("videos", []):
            dosyalar = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"]
            if not dosyalar:
                continue
            en_iyi = max(dosyalar, key=lambda f: int(f.get("width") or 0))
            sonuc.append({
                "kaynak": self.ad,
                "kimlik": str(v.get("id")),
                "baslik": v.get("url", "").split("/")[-1] or konu,
                "genislik": int(v.get("width") or 0),
                "yukseklik": int(v.get("height") or 0),
                "sure": float(v.get("duration") or 0),
                "fps": 0,
                "lisans_adi": "Pexels License",
                "lisans_sinifi": self.lisans_sinifi,
                "sayfa_url": v.get("url", ""),
                "indirme_url": en_iyi.get("url", ""),
                "poster_url": v.get("image", ""),
                "risk_metni": "",
                "ek": {},
            })
        return sonuc


class _Pixabay(Kaynak):
    def ara(self, konu: str, adet: int, yon: str | None = None, min_genislik: int = 0, **kwargs: Any) -> list[dict[str, Any]]:
        anahtar = self.anahtar()
        if not anahtar:
            raise AracHatasi(CIKIS_API, "PIXABAY_API_KEY tanımlı değil.")
        params = {"key": anahtar, "q": konu, "per_page": min(adet, 20)}
        if yon:
            params["orientation"] = yon
        if min_genislik:
            params["min_width"] = min_genislik
        url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(params)
        veri = json_istek(url)
        sonuc: list[dict[str, Any]] = []
        for h in veri.get("hits", []):
            vid = h.get("videos", {}).get("large", {})
            if not vid.get("url"):
                continue
            sonuc.append({
                "kaynak": self.ad,
                "kimlik": str(h.get("id")),
                "baslik": h.get("tags", konu),
                "genislik": int(vid.get("width") or 0),
                "yukseklik": int(vid.get("height") or 0),
                "sure": float(h.get("duration") or 0),
                "fps": int(h.get("fps") or 0),
                "lisans_adi": "Pixabay License",
                "lisans_sinifi": self.lisans_sinifi,
                "sayfa_url": h.get("pageURL", ""),
                "indirme_url": vid.get("url", ""),
                "poster_url": h.get("picture_id", ""),
                "risk_metni": "",
                "ek": {},
            })
        return sonuc


class _Nasa(Kaynak):
    def ara(self, konu: str, adet: int, **kwargs: Any) -> list[dict[str, Any]]:
        url = "https://images.nasa.gov/api?" + urllib.parse.urlencode({"q": konu, "media_type": "video"})
        veri = json_istek(url)
        sonuc: list[dict[str, Any]] = []
        for item in veri.get("collection", {}).get("items", [])[:adet]:
            data = (item.get("data") or [{}])[0]
            links = item.get("links") or []
            href = links[0].get("href", "") if links else ""
            sonuc.append({
                "kaynak": self.ad,
                "kimlik": str(data.get("nasa_id") or konu),
                "baslik": data.get("title", konu),
                "genislik": 0,
                "yukseklik": 0,
                "sure": 0,
                "fps": 0,
                "lisans_adi": "NASA Public Domain",
                "lisans_sinifi": self.lisans_sinifi,
                "sayfa_url": href,
                "indirme_url": href.replace("~orig", "~orig.mp4") if href else "",
                "poster_url": "",
                "risk_metni": "",
                "ek": {},
            })
        return sonuc


class _Wikimedia(Kaynak):
    def ara(self, konu: str, adet: int, **kwargs: Any) -> list[dict[str, Any]]:
        params = {
            "action": "query", "generator": "search", "gsrsearch": konu,
            "gsrnamespace": 6, "gsrlimit": min(adet, 20),
            "prop": "imageinfo", "iiprop": "url|size|extmetadata",
            "format": "json",
        }
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        veri = json_istek(url)
        sonuc: list[dict[str, Any]] = []
        sayfalar = veri.get("query", {}).get("pages", {})
        for sayfa in sayfalar.values():
            for ii in sayfa.get("imageinfo", []):
                ext = ii.get("extmetadata", {})
                lisans = str(ext.get("LicenseShortName", {}).get("value", ""))
                if lisans not in ("CC0", "Public domain"):
                    continue
                url_i = ii.get("url", "")
                if not url_i.lower().endswith((".webm", ".ogv")):
                    continue
                sonuc.append({
                    "kaynak": self.ad,
                    "kimlik": sayfa.get("title", konu),
                    "baslik": sayfa.get("title", konu),
                    "genislik": int(ii.get("width") or 0),
                    "yukseklik": int(ii.get("height") or 0),
                    "sure": 0,
                    "fps": 0,
                    "lisans_adi": lisans,
                    "lisans_sinifi": self.lisans_sinifi,
                    "sayfa_url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(str(sayfa.get("title", ""))),
                    "indirme_url": url_i,
                    "poster_url": ii.get("thumburl", ""),
                    "risk_metni": "",
                    "ek": {},
                })
                if len(sonuc) >= adet:
                    return sonuc
        return sonuc


class _Loc(Kaynak):
    def ara(self, konu: str, adet: int, **kwargs: Any) -> list[dict[str, Any]]:
        url = "https://loc.gov/books/?" + urllib.parse.urlencode({"fo": "json", "at": "results,results.concurrent", "q": konu, "c": min(adet, 20)})
        veri = json_istek(url)
        sonuc: list[dict[str, Any]] = []
        for r in veri.get("results", [])[:adet]:
            sonuc.append({
                "kaynak": self.ad,
                "kimlik": str(r.get("id") or konu),
                "baslik": r.get("title", konu),
                "genislik": 0,
                "yukseklik": 0,
                "sure": 0,
                "fps": 0,
                "lisans_adi": "Library of Congress (Public Domain / open access)",
                "lisans_sinifi": self.lisans_sinifi,
                "sayfa_url": r.get("url", ""),
                "indirme_url": r.get("url", ""),
                "poster_url": "",
                "risk_metni": "",
                "ek": {},
            })
        return sonuc


class _InternetArchive(Kaynak):
    def ara(self, konu: str, adet: int, **kwargs: Any) -> list[dict[str, Any]]:
        q = f"({konu}) AND mediatype:movies AND (licenseurl:*publicdomain* OR licenseurl:*zero/1.0*)"
        url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({"q": q, "fl[]": ["identifier", "title"], "rows": min(adet, 20), "output": "json"})
        veri = json_istek(url)
        sonuc: list[dict[str, Any]] = []
        for doc in veri.get("response", {}).get("docs", []):
            ident = doc.get("identifier", "")
            sonuc.append({
                "kaynak": self.ad,
                "kimlik": str(ident),
                "baslik": doc.get("title", konu),
                "genislik": 0,
                "yukseklik": 0,
                "sure": 0,
                "fps": 0,
                "lisans_adi": "Internet Archive (Public Domain)",
                "lisans_sinifi": self.lisans_sinifi,
                "sayfa_url": f"https://archive.org/details/{ident}",
                "indirme_url": f"https://archive.org/download/{ident}/{ident}.mp4",
                "poster_url": "",
                "risk_metni": "",
                "ek": {},
            })
        return sonuc


KAYNAK_ADAPTORLER: dict[str, type[Kaynak]] = {
    "pexels": lambda: _Pexels("pexels", LISANS_SERBEST_TICARI, "PEXELS_API_KEY"),
    "pixabay": lambda: _Pixabay("pixabay", LISANS_SERBEST_TICARI, "PIXABAY_API_KEY"),
    "nasa": lambda: _Nasa("nasa", LISANS_KAMU_MALI),
    "wikimedia": lambda: _Wikimedia("wikimedia", LISANS_KAMU_MALI),
    "loc": lambda: _Loc("loc", LISANS_KAMU_MALI),
    "internet_archive": lambda: _InternetArchive("internet_archive", LISANS_KAMU_MALI),
    "vimeo_cc0": lambda: _Pexels("vimeo_cc0", LISANS_KAMU_MALI, "VIMEO_ACCESS_TOKEN"),
    "flickr_cc0": lambda: _Pexels("flickr_cc0", LISANS_KAMU_MALI, "FLICKR_API_KEY"),
    "dvids": lambda: _Pexels("dvids", LISANS_KAMU_MALI, "DVIDS_API_KEY"),
    "coverr": lambda: _Pexels("coverr", LISANS_SERBEST_TICARI, "COVERR_API_KEY"),
}


def kaynaktan_ara(kaynak_adi: str, konu: str, adet: int, yon: str | None = None, min_genislik: int = 0) -> list[dict[str, Any]]:
    fabrika = KAYNAK_ADAPTORLER.get(kaynak_adi)
    if not fabrika:
        raise AracHatasi(CIKIS_KULLANIM, f"Bilinmeyen kaynak: {kaynak_adi}")
    kay = fabrika()
    return kay.ara(konu, adet, yon=yon, min_genislik=min_genislik)


def auto_ara(konu: str, adet: int, kategori: str, yon: str | None = None, min_genislik: int = 0) -> list[dict[str, Any]]:
    kat = KATEGORILER.get(kategori)
    if not kat:
        raise AracHatasi(CIKIS_KULLANIM, f"Bilinmeyen kategori: {kategori}")
    birlesik: list[dict[str, Any]] = []
    for kay in kat["api"][:2]:
        try:
            sonuclar = kaynaktan_ara(kay, konu, adet, yon=yon, min_genislik=min_genislik)
            birlesik.extend(sonuclar)
            if len(birlesik) >= adet:
                return birlesik[:adet]
        except AracHatasi:
            continue
    return birlesik[:adet]


# ---------------------------------------------------------------------------
# Komutlar
# ---------------------------------------------------------------------------

def cmd_kaynaklar(_args: argparse.Namespace) -> int:
    satirlar: list[str] = []
    satirlar.append("Kaynak | Lisans Sınıfı | Anahtar Durumu")
    satirlar.append("--- | --- | ---")
    for ad in sorted(KAYNAK_ADAPTORLER):
        fabrika = KAYNAK_ADAPTORLER[ad]
        kay = fabrika()
        anahtar_durum = "var" if kay.anahtar() else ("gerekli" if kay.anahtar_ortami else "anahtarsız")
        satirlar.append(f"{ad} | {kay.lisans_sinifi} | {anahtar_durum}")
    print("\n".join(satirlar))
    print()
    print("ffmpeg:", "var" if ffmpeg_var() else "yok")
    print("ffprobe:", "var" if ffprobe_var() else "yok")
    print("Pillow:", "var" if pillow_var() else "yok")
    print("DevTools MCP:", "kullanılabilir (tarayici.video-yakalama.md references'a bakın)")
    return CIKIS_BASARILI


def cmd_ara(args: argparse.Namespace) -> int:
    konu = args.konu
    adet = args.adet
    kaynak = args.kaynak
    kategori = args.kategori
    yon = args.yon
    min_genislik = args.min_genislik

    if kaynak == "auto":
        sonuclar = auto_ara(konu, adet, kategori, yon=yon, min_genislik=min_genislik)
    else:
        sonuclar = kaynaktan_ara(kaynak, konu, adet, yon=yon, min_genislik=min_genislik)

    if not sonuclar:
        print("Sonuç yok.")
        return CIKIS_BULUNAMADI

    for s in sonuclar:
        print(f"{s['kaynak']:16s} | {s['kimlik']} | {s['genislik']}x{s['yukseklik']} | {s['sure']:.1f}s | {s['lisans_sinifi']:12s} | {s['baslik'][:60]}")
        print(f"      indirme: {s['indirme_url'][:120]}")
        print(f"      sayfa:   {s['sayfa_url'][:120]}")
    return CIKIS_BASARILI


def cmd_toplu_ara(args: argparse.Namespace) -> int:
    plan_yolu = Path(args.plan)
    if not plan_yolu.is_file():
        raise AracHatasi(CIKIS_KULLANIM, f"Plan dosyası bulunamadı: {plan_yolu}")
    plan = json.loads(plan_yolu.read_text(encoding="utf-8"))
    kalemler = plan.get("kalemler", plan) if isinstance(plan, dict) else plan
    if not isinstance(kalemler, list):
        raise AracHatasi(CIKIS_KULLANIM, "Plan dosyası geçersiz (kalemler dizisi bekleniyor).")
    tum_sonuclar: list[dict[str, Any]] = []
    for kalem in kalemler[:8]:
        konu = kalem.get("konu", "")
        adet = int(kalem.get("adet", VARSAYILAN_ADET))
        kaynak = kalem.get("kaynak", "auto")
        kategori = kalem.get("kategori", "genel")
        yon = kalem.get("yon")
        min_genislik = int(kalem.get("min_genislik", VARSAYILAN_MIN_GENISLIK))
        try:
            if kaynak == "auto":
                sonuclar = auto_ara(konu, adet, kategori, yon=yon, min_genislik=min_genislik)
            else:
                sonuclar = kaynaktan_ara(kaynak, konu, adet, yon=yon, min_genislik=min_genislik)
        except AracHatasi as hata:
            print(f"[kalem] {konu}: {hata.mesaj}")
            continue
        tum_sonuclar.extend(sonuclar)
    if not tum_sonuclar:
        print("Sonuç yok.")
        return CIKIS_BULUNAMADI
    for s in tum_sonuclar:
        print(f"{s['kaynak']:16s} | {s['kimlik']} | {s['genislik']}x{s['yukseklik']} | {s['sure']:.1f}s | {s['lisans_sinifi']:12s} | {s['baslik'][:60]}")
    return CIKIS_BASARILI


def cmd_onizle(args: argparse.Namespace) -> int:
    girdi_yolu = Path(args.dosya)
    if not girdi_yolu.is_file():
        raise AracHatasi(CIKIS_KULLANIM, f"Arama dosyası bulunamadı: {girdi_yolu}")
    veri = json.loads(girdi_yolu.read_text(encoding="utf-8"))
    if isinstance(veri, dict):
        sonuclar = veri.get("sonuclar", veri.get("kayitlar", []))
    else:
        sonuclar = veri
    if not isinstance(sonuclar, list) or not sonuclar:
        raise AracHatasi(CIKIS_BULUNAMADI, "Görüntülenecek aday yok.")
    satirlar: list[str] = []
    satirlar.append("<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'><title>Video Adayları</title>")
    satirlar.append("<style>body{font-family:system-ui,sans-serif;padding:16px;}table{border-collapse:collapse;width:100%;}th,td{border:1px solid #ccc;padding:8px;text-align:left;}img{max-width:160px;max-height:90px;display:block;} .sessiz{color:#0a0;} .riskli{color:#a00;}</style>")
    satirlar.append("</head><body><h1>Video Adayları</h1><table><thead><tr><th>Kaynak</th><th>Kimlik</th><th>Çözünürlük</th><th>Süre</th><th>FPS</th><th>Lisans</th><th>Poster</th><th>Başlık</th></tr></thead><tbody>")
    for s in sonuclar:
        satirlar.append(
            "<tr><td>{k}</td><td>{i}</td><td>{g}x{h}</td><td>{s:.1f}s</td><td>{f}</td><td>{ls}</td>"
            "<td>{poster}</td><td>{b}</td></tr>".format(
                k=escape(str(s.get("kaynak", ""))),
                i=escape(str(s.get("kimlik", ""))),
                g=s.get("genislik", 0),
                h=s.get("yukseklik", 0),
                s=float(s.get("sure") or 0),
                f=s.get("fps", 0),
                ls=escape(str(s.get("lisans_sinifi", ""))),
                poster=f"<img src='{escape(str(s.get('poster_url','')))}' alt='poster'>" if s.get("poster_url") else "—",
                b=escape(str(s.get("baslik", ""))[:80]),
            )
        )
    satirlar.append("</tbody></table></body></html>")
    cikti = Path(args.cikti or "onizle.html")
    cikti.write_text("\n".join(satirlar), encoding="utf-8")
    print(f"Önizleme galerisi yazıldı: {cikti}")
    return CIKIS_BASARILI


def cmd_indir(args: argparse.Namespace) -> int:
    kaynak = args.kaynak
    kimlik = args.id
    ad = args.ad or slug_uret(kimlik)
    sure_kirp = args.sure_kirp
    cozunurlukler = [int(x) for x in args.cozunurlukler.split(",")] if args.cozunurlukler else [1920]
    bicimler = args.format.split(",") if args.format else ["mp4"]
    sessiz = args.sessiz
    klasor = Path(args.klasor or "videos")
    klasor.mkdir(parents=True, exist_ok=True)

    manifest, _ = manifest_oku(klasor)
    mevcut = kayit_bul(manifest, kaynak, kimlik)
    if not mevcut:
        raise AracHatasi(CIKIS_BULUNAMADI, f"Kayıt bulunamadı: {kaynak}/{kimlik}. Önce 'ara' çalıştırıp adayı seçin.")
    indirme_url = mevcut.get("indirme_url") or mevcut.get("sayfa_url", "")
    if not indirme_url:
        raise AracHatasi(CIKIS_DOGRULAMA, "İndirme URL'si yok.")

    govde = ikili_istek(indirme_url)
    ham_dosya = klasor / f"{ad}-kaynak.mp4"
    atomik_yaz(ham_dosya, govde)

    genislik, yukseklik, sure, fps = 0, 0, 0, 0
    if ffprobe_var():
        genislik, yukseklik, sure, fps = video_olcu(ham_dosya)

    dosyalar: list[dict[str, Any]] = []
    for bicim in bicimler:
        for gen in cozunurlukler:
            cikti = klasor / f"{ad}-{gen}.{bicim}"
            if bicim == "mp4" and ffmpeg_var() and (genislik or yukseklik):
                sessi_ve_kodla(ham_dosya, cikti, sure_kirp=sure_kirp)
            elif ffmpeg_var():
                sessi_ve_kodla(ham_dosya, cikti, sure_kirp=sure_kirp)
            else:
                atomik_yaz(cikti, govde)
            boyut = cikti.stat().st_size if cikti.is_file() else 0
            dosyalar.append({"yol": str(cikti), "genislik": gen, "yukseklik": 0, "bayt": boyut, "bicim": bicim})

    poster = klasor / f"{ad}-poster.webp"
    denetim = klasor / f"{ad}-denetim.webp"
    try:
        poster_olustur(ham_dosya, poster)
    except AracHatasi:
        poster = None
    try:
        sureler = [sure * oran for oran in DENETIM_ORANLARI] if sure else [1, 3, 5, 7, 9]
        kare_yollari: list[tuple[float, Path]] = []
        for idx, sn in enumerate(sureler):
            kare_yolu = klasor / f"{ad}-kare{idx}.webp"
            kare_cikar(ham_dosya, sn, kare_yolu)
            kare_yollari.append((sn, kare_yolu))
        temas_sayfasi_olustur(kare_yollari, denetim)
    except AracHatasi:
        denetim = None

    kayit = {
        "kaynak": kaynak,
        "kimlik": str(kimlik),
        "ad": ad,
        "baslik": mevcut.get("baslik", ""),
        "lisans": mevcut.get("lisans_adi", ""),
        "lisans_sinifi": mevcut.get("lisans_sinifi", ""),
        "lisans_url": "",
        "sayfa_url": mevcut.get("sayfa_url", ""),
        "varlik_url": indirme_url,
        "fotografci": {"ad": "", "profil": ""},
        "dosyalar": dosyalar,
        "atif_html": "",
        "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": "FFmpeg işlendi; 5 kare denetim bekliyor"},
        "ticari_durum": ONAY_BEKLIYOR,
        "ticari_onay": {},
        "kayit_zamani": simdi_iso(),
        "poster": str(poster) if poster else "",
        "denetim": str(denetim) if denetim else "",
        "sure": sure,
        "fps": fps,
        "genislik": genislik,
        "yukseklik": yukseklik,
        "sessiz": bool(sessiz),
        "buyutuldu": False,
    }
    kayit_ekle(manifest, kayit)
    manifest_yaz(klasor, manifest)
    print(f"İndirildi ve kaydedildi: {ad} ({len(dosyalar)} dosya, poster={'var' if poster else 'yok'}, denetim={'var' if denetim else 'yok'})")
    return CIKIS_BASARILI


def cmd_kaydet(args: argparse.Namespace) -> int:
    url = args.url
    dosya = args.dosya
    sayfa_url = args.sayfa_url or ""
    lisans = args.lisans or ""
    lisans_sinifi = args.lisans_sinifi or LISANS_SERBEST_TICARI
    ad = args.ad or slug_uret(dosya or url or "video")
    yontem = args.yontem or ("tarayici" if dosya else "api")
    sessiz = args.sessiz
    klasor = Path(args.klasor or "videos")
    klasor.mkdir(parents=True, exist_ok=True)

    if dosya:
        kaynak_dosya = Path(dosya)
        if not kaynak_dosya.is_file():
            raise AracHatasi(CIKIS_DOGRULAMA, f"Yerel dosya bulunamadı: {dosya}")
        govde = kaynak_dosya.read_bytes()
    elif url:
        govde = ikili_istek(url)
    else:
        raise AracHatasi(CIKIS_KULLANIM, "--url veya --dosya zorunlu.")

    ham_dosya = klasor / f"{ad}-kaynak.mp4"
    atomik_yaz(ham_dosya, govde)

    genislik, yukseklik, sure, fps = 0, 0, 0, 0
    if ffprobe_var():
        genislik, yukseklik, sure, fps = video_olcu(ham_dosya)

    dosyalar: list[dict[str, Any]] = []
    for gen in [1920]:
        cikti = klasor / f"{ad}-{gen}.mp4"
        if ffmpeg_var():
            sessi_ve_kodla(ham_dosya, cikti)
        else:
            atomik_yaz(cikti, govde)
        dosyalar.append({"yol": str(cikti), "genislik": gen, "yukseklik": 0, "bayt": cikti.stat().st_size if cikti.is_file() else 0, "bicim": "mp4"})

    poster = klasor / f"{ad}-poster.webp"
    denetim = klasor / f"{ad}-denetim.webp"
    try:
        poster_olustur(ham_dosya, poster)
    except AracHatasi:
        poster = None
    try:
        sureler = [sure * oran for oran in DENETIM_ORANLARI] if sure else [1, 3, 5, 7, 9]
        kare_yollari = [(sn, klasor / f"{ad}-kare{i}.webp") for i, sn in enumerate(sureler)]
        for sn, kl in kare_yollari:
            kare_cikar(ham_dosya, sn, kl)
        temas_sayfasi_olustur(kare_yollari, denetim)
    except AracHatasi:
        denetim = None

    manifest, _ = manifest_oku(klasor)
    kayit = {
        "kaynak": "tarayici" if yontem == "tarayici" else kaynak_dosya.stem if dosya else "api",
        "kimlik": hashlib.sha256(govde).hexdigest()[:16],
        "ad": ad,
        "baslik": ad,
        "lisans": lisans,
        "lisans_sinifi": lisans_sinifi,
        "lisans_url": "",
        "sayfa_url": sayfa_url,
        "varlik_url": url or "",
        "fotografci": {"ad": "", "profil": ""},
        "dosyalar": dosyalar,
        "atif_html": "",
        "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": "Tarayıcı/yerel kayıt; 5 kare denetim bekliyor"},
        "ticari_durum": ONAY_BEKLIYOR,
        "ticari_onay": {},
        "kayit_zamani": simdi_iso(),
        "poster": str(poster) if poster else "",
        "denetim": str(denetim) if denetim else "",
        "sure": sure,
        "fps": fps,
        "genislik": genislik,
        "yukseklik": yukseklik,
        "sessiz": bool(sessiz),
        "buyutuldu": False,
        "yontem": yontem,
    }
    if dosya:
        kayit["kaynak_olcu"] = {"genislik": genislik, "yukseklik": yukseklik}
        kayit["icerik_sha256"] = hashlib.sha256(govde).hexdigest()
    kayit_ekle(manifest, kayit)
    manifest_yaz(klasor, manifest)
    print(f"Kayıt eklendi: {ad} (yöntem={yontem}, sessiz={sessiz}, denetim={'var' if denetim else 'yok'})")
    return CIKIS_BASARILI


def cmd_onayla(args: argparse.Namespace) -> int:
    klasor = Path(args.klasor or "videos")
    manifest, _ = manifest_oku(klasor)
    karar = args.karar
    onaylayan = args.onaylayan or ""
    not_metni = args.not_metni or ""
    if karar not in ("uygun", "uygun-degil"):
        raise AracHatasi(CIKIS_KULLANIM, "--karar 'uygun' veya 'uygun-degil' olmalı.")
    if not onaylayan:
        raise AracHatasi(CIKIS_KULLANIM, "--onaylayan zorunlu (denetimi yapan kişi).")
    durum = "onaylandi" if karar == "uygun" else "reddedildi"
    karar_kaydi = {
        "karar": karar,
        "onaylayan": onaylayan,
        "tarih": simdi_iso(),
        "not": not_metni,
    }
    hedef = None
    if args.id:
        hedef = kayit_bul(manifest, kimlik=args.id)
    elif args.ad:
        hedef = kayit_bul(manifest, ad=args.ad)
    if not hedef:
        raise AracHatasi(CIKIS_BULUNAMADI, "Kayıt bulunamadı.")
    onay_yaz(manifest, karar_kaydi, durum, hedef.get("kaynak"), hedef.get("kimlik"), hedef.get("ad"))
    manifest_yaz(klasor, manifest)
    print(f"Onay yazıldı: {hedef.get('ad')} -> {durum}")
    return CIKIS_BASARILI


def cmd_denetle(args: argparse.Namespace) -> int:
    klasor = Path(args.klasor or "videos")
    manifest, _ = manifest_oku(klasor)
    onaysiz = onaysiz_kayitlar(manifest)
    if not onaysiz:
        print("Tüm kayıtlar onaylı veya reddedildi.")
        return CIKIS_BASARILI
    print("Onay bekleyen kayıtlar:")
    for k in onaysiz:
        sorunlar: list[str] = []
        if not k.get("poster"):
            sorunlar.append("poster eksik")
        if not k.get("denetim"):
            sorunlar.append("5 kare denetim eksik")
        if not k.get("sessiz", True):
            sorunlar.append("sesli (sessiz değil)")
        print(f"  {k.get('kaynak')}/{k.get('kimlik')} | {k.get('ad')} | durum={k.get('ticari_durum')} | {', '.join(sorunlar) or 'denetim bekliyor'}")
    return CIKIS_BASARILI


# ---------------------------------------------------------------------------
# CLI kurulumu
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="video_tedarik.py", description="sp-video-tedarik — ticari güvenli video tedariki CLI.")
    sub = parser.add_subparsers(dest="komut", required=True)

    def ekle(ad: str, func, yardim: str, arglar: list[tuple]) -> None:
        p = sub.add_parser(ad, help=yardim)
        p.set_defaults(func=func)
        for isim, kwargs in arglar:
            p.add_argument(isim, **kwargs)

    ekle("kaynaklar", cmd_kaynaklar, "Kaynak, anahtar ve araç durumu", [])
    ekle("ara", cmd_ara, "Video adayı arar", [
        ("--konu", {"required": True, "help": "İngilizce somut arama terimi"}),
        ("--kaynak", {"default": "auto", "help": "Kaynak adı veya 'auto'"}),
        ("--kategori", {"default": "genel", "help": "Kategori (auto için)"}),
        ("--adet", {"type": int, "default": VARSAYILAN_ADET, "help": "Aday sayısı"}),
        ("--yon", {"choices": ["landscape", "portrait", "square"], "help": "Yönelim"}),
        ("--min-genislik", {"type": int, "default": VARSAYILAN_MIN_GENISLIK, "help": "Minimum genişlik"}),
    ])
    ekle("toplu-ara", cmd_toplu_ara, "Plan dosyasından çoklu arama", [
        ("--plan", {"required": True, "help": "JSON plan dosyası"}),
    ])
    ekle("onizle", cmd_onizle, "HTML önizleme galerisi oluşturur", [
        ("dosya", {"help": "Arama JSON dosyası"}),
        ("--cikti", {"default": "onizle.html", "help": "Çıktı HTML dosyası"}),
    ])
    ekle("indir", cmd_indir, "İndir, işle ve credits.json'a kaydet", [
        ("--kaynak", {"required": True, "help": "Kaynak adı"}),
        ("--id", {"required": True, "help": "Aday kimliği"}),
        ("--ad", {"help": "SEO dosya adı"}),
        ("--sure-kirp", {"type": float, "help": "Baştan kesilecek süre (sn)"}),
        ("--cozunurlukler", {"default": "1280,1920", "help": "Virgülle ayrılmış genişlikler"}),
        ("--format", {"default": "mp4,webm", "help": "Çıktı biçimleri"}),
        ("--sessiz", {"action": "store_true", "help": "Ses kanalını çıkar"}),
        ("--klasor", {"default": "videos", "help": "Çalışma klasörü"}),
    ])
    ekle("kaydet", cmd_kaydet, "Tarayıcı/yerel videoyu arşive ekler", [
        ("--url", {"help": "Video indirme URL'si"}),
        ("--dosya", {"help": "Yerel video dosyası yolu"}),
        ("--sayfa-url", {"help": "Kaynak sayfası URL'si"}),
        ("--lisans", {"help": "Lisans adı"}),
        ("--lisans-sinifi", {"default": LISANS_SERBEST_TICARI, "help": "kamu-mali veya serbest-ticari"}),
        ("--ad", {"help": "SEO dosya adı"}),
        ("--yontem", {"default": "api", "help": "tarayici veya api"}),
        ("--sessiz", {"action": "store_true", "help": "Ses kanalını çıkar"}),
        ("--klasor", {"default": "videos", "help": "Çalışma klasörü"}),
    ])
    ekle("onayla", cmd_onayla, "5 kare denetim onayını yazar", [
        ("--id", {"help": "Kayıt kimliği"}),
        ("--ad", {"help": "Kayıt adı"}),
        ("--karar", {"required": True, "help": "uygun veya uygun-degil"}),
        ("--onaylayan", {"help": "Onaylayan kişi"}),
        ("--not", {"dest": "not_metni", "help": "Denetim notu"}),
        ("--klasor", {"default": "videos", "help": "Çalışma klasörü"}),
    ])
    ekle("denetle", cmd_denetle, "Onaysız kayıtları raporlar", [
        ("--klasor", {"default": "videos", "help": "Çalışma klasörü"}),
    ])
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except AracHatasi as hata:
        sys.stderr.write(f"Hata ({hata.kod}): {hata.mesaj}\n")
        if hata.detay:
            sys.stderr.write(f"  {hata.detay}\n")
        return hata.kod
    except Exception as hata:  # noqa: BLE001
        sys.stderr.write(f"Beklenmeyen hata: {hata}\n")
        return CIKIS_DOGRULAMA


if __name__ == "__main__":
    raise SystemExit(main())
