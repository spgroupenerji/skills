"""Ortak yardımcılar: HTTP, URL güvenliği, dosya, metin, .env ve görsel doğrulama."""

from __future__ import annotations

import io
import ipaddress
import json
import os
import re
import socket
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
from typing import Any

from .hata import AracHatasi
from .sabitler import (
    AZAMI_GORSEL_BAYT,
    AZAMI_JSON_BAYT,
    AZAMI_PIKSEL,
    CIKIS_API,
    CIKIS_ANAHTAR,
    CIKIS_BULUNAMADI,
    CIKIS_DOGRULAMA,
    CIKIS_KULLANIM,
    GERI_CEKILME,
    ISTEMCI_AJANI,
    SLUG_AZAMI,
    SLUG_YEDEK,
    UTM_UYGULAMA,
    YENIDEN_DENEME,
    YEREL_HOSTLAR,
    ZAMAN_ASIMI,
)

_TURKCE_HARITA = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
})

_GIZLI_SORGU_ANAHTARLARI = ("key", "client_id", "token", "access_token", "secret", "password", "authorization")
_HOST_ARALIKLARI_SN = {"api.openverse.org": 1.0, "commons.wikimedia.org": 0.5}
_HOST_IP_ONBELLEK: dict[str, bool] = {}
_SON_ISTEK_ZAMANI: dict[str, float] = {}


class _DurumHatasi(Exception):
    """HTTP durum kodu taşıyan iç istisna (yeniden deneme kararı için)."""

    def __init__(self, kod: int, govde: bytes, basliklar: dict[str, str]) -> None:
        super().__init__(f"HTTP {kod}")
        self.kod = kod
        self.govde = govde
        self.basliklar = basliklar


class _AgHatasi(Exception):
    """Ağ/timeout kaynaklı iç istisna."""


def turkce_kucult(metin: str) -> str:
    return (metin or "").translate(_TURKCE_HARITA).lower()


_PIL: Any = None


def pil_al() -> Any | None:
    """Pillow Image modülünü ilk kullanımda yükler; yoksa None döner."""
    global _PIL
    if _PIL is None:
        try:
            from PIL import Image
            _PIL = Image
        except ImportError:
            _PIL = False
    return _PIL or None


def pil_gerekli() -> Any:
    """Pillow Image modülünü döndürür; yoksa doğrulama hatası verir."""
    Image = pil_al()
    if Image is None:
        raise AracHatasi(CIKIS_DOGRULAMA, "Pillow gerekli; `pip install -r requirements.txt` çalıştırın.")
    return Image


def slug_uret(metin: str, yedek: str = SLUG_YEDEK) -> str:
    temel = turkce_kucult(metin)
    temel = re.sub(r"[^a-z0-9]+", "-", temel).strip("-")
    if not temel:
        temel = yedek
    return temel[:SLUG_AZAMI].strip("-") or yedek


def simdi_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def html_kacir(metin: Any) -> str:
    return escape(str(metin or ""), quote=True)


def metin_temizle(metin: Any, sinir: int = 240) -> str:
    temiz = re.sub(r"\s+", " ", str(metin or "")).strip()
    return temiz[:sinir].strip()


def url_sorgu_ekle(url: str, ekler: list[tuple[str, str]]) -> str:
    """URL'ye eksik sorgu parametrelerini ekler; mevcut anahtarlari (buyuk/kucuk harf duyarsiz) atlar."""
    if not url:
        return ""
    parca = urllib.parse.urlsplit(url)
    sorgu = urllib.parse.parse_qsl(parca.query, keep_blank_values=True)
    anahtarlar = {anahtar.lower() for anahtar, _ in sorgu}
    for anahtar, deger in ekler:
        if anahtar.lower() not in anahtarlar:
            sorgu.append((anahtar, deger))
    return urllib.parse.urlunsplit(
        (parca.scheme, parca.netloc, parca.path, urllib.parse.urlencode(sorgu), parca.fragment)
    )


def utm_ekle(url: str, uygulama: str = UTM_UYGULAMA) -> str:
    return url_sorgu_ekle(url, [("utm_source", uygulama), ("utm_medium", "referral")])


def url_redakte(url: str) -> str:
    """Hata mesajı ve ayrıntılarında sorgu sırrını ve kullanıcı bilgisini maskeler."""
    try:
        parca = urllib.parse.urlsplit(url)
    except ValueError:
        return str(url or "")[:180]
    host = parca.hostname or ""
    if parca.port:
        host = f"{host}:{parca.port}"
    sorgu = []
    for anahtar, deger in urllib.parse.parse_qsl(parca.query, keep_blank_values=True):
        gizli = any(parca_anahtar in anahtar.lower() for parca_anahtar in _GIZLI_SORGU_ANAHTARLARI)
        sorgu.append((anahtar, "[MASKELI]" if gizli else deger))
    return urllib.parse.urlunsplit((parca.scheme, host, parca.path, urllib.parse.urlencode(sorgu, safe="[]"), parca.fragment))


def _ip_guvenli(metin: str) -> bool:
    try:
        ip = ipaddress.ip_address(metin)
    except ValueError:
        return True
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_reserved or ip.is_multicast or ip.is_unspecified
    )


def _dns_guvenli(host: str) -> bool:
    if host in _HOST_IP_ONBELLEK:
        return _HOST_IP_ONBELLEK[host]
    try:
        bilgiler = socket.getaddrinfo(host, None)
    except OSError:
        return True
    sonuc = all(_ip_guvenli(str(bilgi[4][0])) for bilgi in bilgiler if bilgi[4])
    _HOST_IP_ONBELLEK[host] = sonuc
    return sonuc


def host_guvenli(url: str, izinli_hostlar: tuple[str, ...] = (), yerel_izin: bool = True) -> bool:
    try:
        parca = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    if parca.scheme not in ("https", "http") or not parca.hostname:
        return False
    host = parca.hostname.lower()
    if host in YEREL_HOSTLAR:
        return yerel_izin
    if parca.scheme != "https":
        return False
    if not _ip_guvenli(host):
        return False
    if not _dns_guvenli(host):
        return False
    if not izinli_hostlar:
        return True
    for izin in izinli_hostlar:
        temiz = izin.lower().lstrip(".")
        if host == temiz or host.endswith("." + temiz):
            return True
    return False


def yonlendirme_guvenli(
    eski_url: str,
    yeni_url: str,
    izinli_hostlar: tuple[str, ...] = (),
    yerel_izin: bool = True,
) -> bool:
    """Yönlendirmenin hedefini; host, izinli alan adı ve yerel adres kuralına göre doğrular."""
    if not host_guvenli(yeni_url, izinli_hostlar, yerel_izin):
        return False
    eski = (urllib.parse.urlsplit(eski_url).hostname or "").lower()
    yeni = (urllib.parse.urlsplit(yeni_url).hostname or "").lower()
    return not (yeni in YEREL_HOSTLAR and eski not in YEREL_HOSTLAR)


class _YonlendirmeDenetimi(urllib.request.HTTPRedirectHandler):
    """Her yönlendirme adımını host güvenliği ve izinli host listesi açısından denetler."""

    def __init__(self, izinli_hostlar: tuple[str, ...] = (), yerel_izin: bool = True) -> None:
        super().__init__()
        self.izinli_hostlar = izinli_hostlar
        self.yerel_izin = yerel_izin

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not yonlendirme_guvenli(req.full_url, newurl, self.izinli_hostlar, self.yerel_izin):
            raise urllib.error.HTTPError(newurl, code, "Güvensiz yönlendirme", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def gorsel_tur_belirle(govde: bytes) -> str | None:
    if govde.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if govde.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(govde) >= 12 and govde[:4] == b"RIFF" and govde[8:12] == b"WEBP":
        return "webp"
    if govde.startswith(b"GIF8"):
        return "gif"
    return None


def _pil_dogrula(govde: bytes, Image: Any) -> None:
    try:
        with Image.open(io.BytesIO(govde)) as resim:
            if resim.width * resim.height > AZAMI_PIKSEL:
                raise AracHatasi(CIKIS_DOGRULAMA, "Görsel piksel sınırı aştı.")
            resim.verify()
        with Image.open(io.BytesIO(govde)) as resim:
            if resim.width * resim.height > AZAMI_PIKSEL:
                raise AracHatasi(CIKIS_DOGRULAMA, "Görsel piksel sınırı aştı.")
            resim.load()
    except AracHatasi:
        raise
    except Exception as hata:
        raise AracHatasi(
            CIKIS_DOGRULAMA, "Görsel verisi bozuk veya çözülemedi.", type(hata).__name__
        ) from hata


def gorsel_dogrula(govde: bytes) -> str:
    tur = gorsel_tur_belirle(govde)
    if tur is None:
        raise AracHatasi(CIKIS_DOGRULAMA, "Yanıt geçerli bir görsel değil (imza tanınmadı).")
    if len(govde) < 12:
        raise AracHatasi(CIKIS_DOGRULAMA, "Görsel yanıtı bozuk (çok kısa).")
    _pil_dogrula(govde, pil_gerekli())
    return tur


def atomik_yaz(hedef: Path, veri: bytes) -> None:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    tanitici, gecici_ad = tempfile.mkstemp(prefix=".gorsel-", dir=str(hedef.parent))
    try:
        with os.fdopen(tanitici, "wb") as akis:
            akis.write(veri)
            akis.flush()
            os.fsync(akis.fileno())
        os.replace(gecici_ad, hedef)
    except BaseException:
        try:
            os.unlink(gecici_ad)
        except OSError:
            pass
        raise


def env_dosyasini_yukle(yol: str | Path | None) -> None:
    if not yol:
        return
    dosya = Path(yol)
    if not dosya.is_file():
        return
    for ham in dosya.read_text(encoding="utf-8", errors="replace").splitlines():
        satir = ham.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        anahtar, deger = satir.split("=", 1)
        anahtar = anahtar.strip()
        if anahtar.startswith("export "):
            anahtar = anahtar[len("export "):].strip()
        if not anahtar or anahtar in os.environ:
            continue
        os.environ[anahtar] = deger.strip().strip('"').strip("'")


def anahtar_ortamdan(ortam: str | None) -> str | None:
    if not ortam:
        return None
    deger = os.environ.get(ortam, "").strip()
    return deger or None


def taban_ortamdan(ortam: str, varsayilan: str) -> str:
    deger = os.environ.get(ortam, "").strip()
    return (deger or varsayilan).rstrip("/")


def _govde_ozeti(govde: bytes, sinir: int = 180) -> str | None:
    if not govde:
        return None
    metin = govde.decode("utf-8", errors="replace")
    temiz = metin_temizle(metin, sinir)
    return temiz or None


def _baslik_ayarla(ek: dict[str, str] | None, kabul: str) -> dict[str, str]:
    baslik = {"User-Agent": ISTEMCI_AJANI, "Accept": kabul}
    if ek:
        baslik.update({anahtar: deger for anahtar, deger in ek.items() if deger})
    return baslik


def _retry_after_sn(ham: str) -> float | None:
    ham = (ham or "").strip()
    if not ham:
        return None
    if ham.isdigit():
        return float(min(int(ham), 30))
    try:
        hedef = parsedate_to_datetime(ham)
    except (TypeError, ValueError):
        return None
    if hedef.tzinfo is None:
        hedef = hedef.replace(tzinfo=timezone.utc)
    return float(min(max((hedef - datetime.now(timezone.utc)).total_seconds(), 0.0), 30.0))


def _bekle(deneme: int, basliklar: dict[str, str]) -> None:
    bekleme = _retry_after_sn(basliklar.get("retry-after", ""))
    if bekleme is not None:
        time.sleep(bekleme)
        return
    time.sleep(GERI_CEKILME[min(deneme, len(GERI_CEKILME) - 1)])


def _host_bekle(url: str) -> None:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    aralik = _HOST_ARALIKLARI_SN.get(host)
    if not aralik:
        return
    onceki = _SON_ISTEK_ZAMANI.get(host)
    simdi = time.monotonic()
    if onceki is not None:
        kalan = aralik - (simdi - onceki)
        if kalan > 0:
            time.sleep(kalan)
    _SON_ISTEK_ZAMANI[host] = time.monotonic()


def _yeniden_denenir(kod: int) -> bool:
    return kod in (408, 429) or 500 <= kod <= 599


def _durum_hatasi(hata: _DurumHatasi, hata_kodu: int) -> AracHatasi:
    ozet = _govde_ozeti(hata.govde)
    if hata.kod == 400:
        return AracHatasi(CIKIS_KULLANIM, "İstek parametreleri geçersiz.", ozet)
    if hata.kod == 401:
        return AracHatasi(CIKIS_ANAHTAR, "API anahtarı geçersiz veya eksik.", ozet)
    if hata.kod == 403:
        return AracHatasi(CIKIS_API, "Erişim reddedildi (yetki veya hız limiti).", ozet)
    if hata.kod in (404, 410):
        return AracHatasi(CIKIS_BULUNAMADI, "Kayıt bulunamadı veya kaldırıldı.", ozet)
    if hata.kod == 429:
        return AracHatasi(CIKIS_API, "Hız limiti aşıldı; kısa süre sonra yeniden dene.", ozet)
    if 500 <= hata.kod <= 599:
        return AracHatasi(hata_kodu, f"Kaynak sunucusu hatası (HTTP {hata.kod}).", ozet)
    return AracHatasi(CIKIS_API, f"API hatası (HTTP {hata.kod}).", ozet)


def _yerel_izin_coz(yerel_izin: bool | None) -> bool:
    if yerel_izin is not None:
        return yerel_izin
    return os.environ.get("GORSEL_YEREL_IZIN") == "1"


def _tek_istek(
    url: str,
    basliklar: dict[str, str],
    azami_bayt: int,
    izinli_hostlar: tuple[str, ...],
    yerel_izin: bool,
) -> tuple[bytes, dict[str, str]]:
    istek = urllib.request.Request(url, headers=basliklar)
    acici = urllib.request.build_opener(_YonlendirmeDenetimi(izinli_hostlar, yerel_izin))
    try:
        with acici.open(istek, timeout=ZAMAN_ASIMI) as yanit:
            veri = yanit.read(azami_bayt + 1)
            baslik = {anahtar.lower(): deger for anahtar, deger in yanit.headers.items()}
    except urllib.error.HTTPError as hata:
        if str(hata.msg) == "Güvensiz yönlendirme":
            raise AracHatasi(CIKIS_DOGRULAMA, "Güvensiz yönlendirme engellendi.") from hata
        govde = hata.read(4096) if hata.fp else b""
        baslik = {anahtar.lower(): deger for anahtar, deger in (hata.headers or {}).items()}
        raise _DurumHatasi(hata.code, govde, baslik) from hata
    except (urllib.error.URLError, TimeoutError, OSError) as hata:
        raise _AgHatasi(str(hata)) from hata
    if len(veri) > azami_bayt:
        raise AracHatasi(CIKIS_DOGRULAMA, f"Yanıt boyutu sınırı aştı ({azami_bayt} bayt).")
    return veri, baslik


def _istek(
    url: str,
    basliklar: dict[str, str],
    azami_bayt: int,
    hata_kodu: int,
    izinli_hostlar: tuple[str, ...] = (),
    yerel_izin: bool | None = None,
) -> tuple[bytes, dict[str, str]]:
    yerel_izin = _yerel_izin_coz(yerel_izin)
    if not host_guvenli(url, izinli_hostlar, yerel_izin):
        raise AracHatasi(CIKIS_DOGRULAMA, "Güvensiz veya desteklenmeyen URL.", url_redakte(url))
    _host_bekle(url)
    son_hata = ""
    for deneme in range(YENIDEN_DENEME):
        try:
            return _tek_istek(url, basliklar, azami_bayt, izinli_hostlar, yerel_izin)
        except AracHatasi:
            raise
        except _DurumHatasi as hata:
            son_hata = f"HTTP {hata.kod}"
            if not _yeniden_denenir(hata.kod) or deneme == YENIDEN_DENEME - 1:
                raise _durum_hatasi(hata, hata_kodu) from hata
            _bekle(deneme, hata.basliklar)
        except _AgHatasi as hata:
            son_hata = str(hata)
            if deneme == YENIDEN_DENEME - 1:
                raise AracHatasi(CIKIS_API, "Ağ hatası: istek tamamlanamadı.", son_hata[:180]) from hata
            time.sleep(GERI_CEKILME[min(deneme, len(GERI_CEKILME) - 1)])
    raise AracHatasi(CIKIS_API, "İstek tamamlanamadı.", son_hata[:180])


def json_istek(
    url: str,
    ek_basliklar: dict[str, str] | None = None,
    hata_kodu: int = CIKIS_API,
    azami_bayt: int = AZAMI_JSON_BAYT,
) -> tuple[Any, dict[str, str]]:
    govde, basliklar = _istek(url, _baslik_ayarla(ek_basliklar, "application/json"), azami_bayt, hata_kodu)
    try:
        veri = json.loads(govde.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as hata:
        raise AracHatasi(CIKIS_DOGRULAMA, "API yanıtı geçerli JSON değil.", str(hata)[:180]) from hata
    return veri, basliklar


def ikili_istek(
    url: str,
    ek_basliklar: dict[str, str] | None = None,
    *,
    azami_bayt: int = AZAMI_GORSEL_BAYT,
    hata_kodu: int = CIKIS_API,
    izinli_hostlar: tuple[str, ...] = (),
    yerel_izin: bool | None = None,
) -> tuple[bytes, dict[str, str]]:
    return _istek(url, _baslik_ayarla(ek_basliklar, "*/*"), azami_bayt, hata_kodu, izinli_hostlar, yerel_izin)
