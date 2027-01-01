"""Cevrimdisi test paketi: sahte HTTP API sunucusuyla CLI sozlesmesini dogrular."""

from __future__ import annotations

import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from PIL import Image

KOK = Path(__file__).resolve().parent
ARAC = KOK / "gorsel_tedarik.py"
sys.path.insert(0, str(KOK))

from tedarik import guvenlik, indirici, ortak
from tedarik.hata import AracHatasi
from tedarik.model import Aday, Varyant
from tedarik.sabitler import CIKIS_TICARI, LISANS_KOSULLU


def _png_parca(tur: bytes, veri: bytes) -> bytes:
    """Tek PNG chunk'ini uzunluk + CRC ile üretir."""
    return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)


def png_uret(genislik: int = 4, yukseklik: int = 2) -> bytes:
    """Gecerli, kucuk bir PNG uretir (Pillow'a gerek yok)."""
    ham = b"".join(b"\x00" + b"\x00\x00\x00" * genislik for _ in range(yukseklik))
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_parca(b"IHDR", struct.pack(">IIBBBBB", genislik, yukseklik, 8, 2, 0, 0, 0))
        + _png_parca(b"IDAT", zlib.compress(ham))
        + _png_parca(b"IEND", b"")
    )


def jpg_uret(genislik: int = 1200, yukseklik: int = 900, kalite: int = 70) -> bytes:
    """Gecerli JPEG uretir (Pillow zorunlu)."""
    tampon = io.BytesIO()
    Image.new("RGB", (genislik, yukseklik), (30, 60, 90)).save(tampon, format="JPEG", quality=kalite)
    return tampon.getvalue()


def webp_uret(genislik: int = 9, yukseklik: int = 6) -> bytes:
    """Gecerli WebP uretir (Pillow zorunlu)."""
    tampon = io.BytesIO()
    Image.new("RGB", (genislik, yukseklik), (70, 80, 90)).save(tampon, format="WEBP")
    return tampon.getvalue()


def bomba_png() -> bytes:
    """Piksel sinirini asan, gecerli baslikli ama cozulmeyen PNG."""
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_parca(b"IHDR", struct.pack(">IIBBBBB", 100000, 100000, 8, 2, 0, 0, 0))
        + _png_parca(b"IDAT", zlib.compress(b"\x00" * 96))
        + _png_parca(b"IEND", b"")
    )


HTML_GOVDE = b"<html><body>gecersiz gorsel</body></html>"
PNG_GOVDE = png_uret()
JPEG_GOVDE = jpg_uret()
KAYNAK_ADLARI = {"pexels", "pixabay", "unsplash", "openverse", "wikimedia"}
ANAHTARSIZLAR = ("openverse", "wikimedia")
ANAHTARLILAR = ("pexels", "pixabay", "unsplash")
GIZLI_ORTAMLAR = (
    "PEXELS_API_KEY", "PIXABAY_API_KEY", "UNSPLASH_ACCESS_KEY", "OPENVERSE_API_TOKEN",
)
ANAHTARLAR = {
    "PEXELS_API_KEY": "test-pexels",
    "PIXABAY_API_KEY": "test-pixabay",
    "UNSPLASH_ACCESS_KEY": "test-unsplash",
}
LISANS_URL_CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
LISANS_URL_UNSPLASH = "https://unsplash.com/license"


class _Isleyici(BaseHTTPRequestHandler):
    """Sahte sunucu isteklerini kaydedip kaynak yanitina yonlendirir."""

    def do_GET(self) -> None:
        parca = urlsplit(self.path)
        sorgu = {
            anahtar: (deger[0] if len(deger) == 1 else ",".join(deger))
            for anahtar, deger in parse_qs(parca.query).items()
        }
        self.server.sunucu.kayitlar.append({
            "yol": parca.path,
            "sorgu": sorgu,
            "basliklar": {anahtar.lower(): deger for anahtar, deger in self.headers.items()},
        })
        try:
            durum, govde, basliklar = self.server.sunucu.yanit(parca.path, sorgu)
        except Exception:
            durum, govde, basliklar = 500, {"hata": "test sunucusu"}, {}
        self._yaz(durum, govde, basliklar)

    def _yaz(self, durum: int, govde: Any, basliklar: dict[str, str]) -> None:
        if isinstance(govde, bytes):
            veri = govde
            tur = "image/jpeg"
        else:
            veri = json.dumps(govde, ensure_ascii=False).encode("utf-8")
            tur = "application/json"
        self.send_response(durum)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(veri)))
        for anahtar, deger in basliklar.items():
            self.send_header(anahtar, deger)
        self.end_headers()
        self.wfile.write(veri)

    def log_message(self, *_argumanlar: Any) -> None:
        """Test ciktisini kirletmemek icin erisim kaydini susturur."""


class SahteSunucu:
    """Yerel sahte API sunucusu; her kaynak icin gercek API alan adlariyla yanit verir."""

    def __init__(self) -> None:
        self.kayitlar: list[dict[str, Any]] = []
        self.sayac: dict[str, int] = {}
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Isleyici)
        self.httpd.daemon_threads = True
        self.httpd.sunucu = self
        self.port = int(self.httpd.server_address[1])
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def baslat(self) -> None:
        """Sunucuyu arka planda baslatir."""
        self.thread.start()

    def durdur(self) -> None:
        """Sunucuyu kapatir ve is parcacigini bekler."""
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)

    def gorsel(self, kaynak: str, dosya: str) -> str:
        """Ayni sunucudan sunulan gorsel URL'si uretir."""
        return f"http://127.0.0.1:{self.port}/{kaynak}/img/{dosya}"

    def yanit(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        """Yolu kaynak isleyicisine dagitir."""
        parcalar = [parca for parca in yol.split("/") if parca]
        kaynak = parcalar[0] if parcalar else ""
        isleyici = getattr(self, f"_{kaynak}", None)
        if isleyici is None:
            return 404, {"hata": f"bilinmeyen yol: {yol}"}, {}
        return isleyici(yol, sorgu)

    def _pexels(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if "/img/" in yol:
            if "105-" in yol and "-large." in yol:
                return 200, HTML_GOVDE, {}
            return 200, JPEG_GOVDE, {}
        if "/html" in yol:
            return 200, HTML_GOVDE, {}
        if yol.rstrip("/").endswith("/v1/search"):
            return self._pexels_arama(sorgu)
        if "/v1/photos/" in yol:
            return self._pexels_detay(yol.rstrip("/").rsplit("/", 1)[-1])
        return 404, {"hata": "pexels yolu"}, {}

    def _pexels_arama(self, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        konu = sorgu.get("query", "")
        if konu == "bos":
            return 200, {"photos": []}, {}
        if konu == "hata":
            return 500, {"hata": "sunucu"}, {"Retry-After": "0"}
        if konu == "limit":
            return 429, {"hata": "limit"}, {"Retry-After": "0"}
        if konu == "deneme":
            sayi = self.sayac.get("deneme", 0)
            self.sayac["deneme"] = sayi + 1
            if sayi == 0:
                return 500, {"hata": "gecici"}, {"Retry-After": "0"}
        if konu == "businessman":
            return 200, {"photos": [self._pexels_foto(112, "businessman portrait in office")]}, {}
        return 200, {"photos": [self._pexels_foto(101, "Quail and Millet"), self._pexels_foto(102, "Calm forest")]}, {}

    def _pexels_detay(self, kimlik: str) -> tuple[int, Any, dict[str, str]]:
        basliklar = {
            "101": "Quail and Millet", "102": "Calm forest",
            "103": "Quail and Millet", "112": "businessman portrait in office",
        }
        if kimlik == "104":
            veri = self._pexels_foto(104, "imza testi")
            veri["src"] = {anahtar: f"http://127.0.0.1:{self.port}/pexels/html" for anahtar in veri["src"]}
            return 200, veri, {}
        if kimlik == "105":
            return 200, self._pexels_foto(105, "temizlik testi"), {}
        if kimlik == "106":
            veri = self._pexels_foto(106, "guvenli baglanti testi")
            veri["url"] = "javascript:alert(1)"
            veri["photographer_url"] = "javascript:alert(2)"
            return 200, veri, {}
        if kimlik not in basliklar:
            return 404, {"hata": "fotograf yok"}, {}
        return 200, self._pexels_foto(int(kimlik), basliklar[kimlik]), {}

    def _pexels_foto(self, kimlik: int, alt: str) -> dict[str, Any]:
        taban = self.gorsel("pexels", str(kimlik))
        return {
            "id": kimlik, "width": 1720, "height": 1840,
            "url": f"https://www.pexels.com/photo/{kimlik}/",
            "photographer": "Ayse Yilmaz",
            "photographer_url": "https://www.pexels.com/@ayse-yilmaz",
            "alt": alt,
            "src": {
                "original": f"{taban}-original.jpg",
                "large2x": f"{taban}-large2x.jpg",
                "large": f"{taban}-large.jpg",
                "medium": f"{taban}-medium.jpg",
                "small": f"{taban}-small.jpg",
                "tiny": f"{taban}-tiny.jpg",
            },
        }

    def _pixabay(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if "/img/" in yol:
            return 200, JPEG_GOVDE, {}
        if "q" in sorgu:
            return 200, {"totalHits": 2, "hits": [self._pixabay_hit(501, "tree, nature"), self._pixabay_hit(502, "lake")]}, {}
        if "id" in sorgu:
            return 200, {"totalHits": 1, "hits": [self._pixabay_hit(int(sorgu["id"]), "tree")]}, {}
        return 404, {"hata": "pixabay yolu"}, {}

    def _pixabay_hit(self, kimlik: int, etiketler: str) -> dict[str, Any]:
        taban = self.gorsel("pixabay", str(kimlik))
        return {
            "id": kimlik, "pageURL": f"https://pixabay.com/photos/{kimlik}/",
            "previewURL": f"{taban}-preview.jpg", "webformatURL": f"{taban}-640.jpg",
            "largeImageURL": f"{taban}-1280.jpg", "fullHDURL": f"{taban}-1920.jpg",
            "imageURL": f"{taban}-image.jpg", "imageWidth": 1200, "imageHeight": 800,
            "user": "PixabayUser", "user_id": 7, "tags": etiketler,
        }

    def _unsplash(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if "/img/" in yol:
            return 200, JPEG_GOVDE, {}
        if "/tetik/" in yol:
            return 200, {"ok": True}, {}
        if "/search/photos" in yol:
            return 200, {"total": 3, "total_pages": 1, "results": [self._unsplash_foto("u1"), self._unsplash_premium("u2"), self._unsplash_plus("u3")]}, {}
        if "/photos/" in yol:
            kimlik = yol.rstrip("/").rsplit("/", 1)[-1]
            if kimlik == "u4":
                veri = self._unsplash_foto("u4")
                veri["links"]["download_location"] = ""
                return 200, veri, {}
            return 200, self._unsplash_foto(kimlik), {}
        return 404, {"hata": "unsplash yolu"}, {}

    def _unsplash_foto(self, kimlik: str, alt: str = "calm lake") -> dict[str, Any]:
        taban = self.gorsel("unsplash", kimlik)
        return {
            "id": kimlik, "width": 1200, "height": 900, "color": "#dddddd",
            "alt_description": alt, "description": "Lake view",
            "urls": {
                "raw": f"{taban}-raw?ixid=test", "full": f"{taban}-full.jpg",
                "regular": f"{taban}-regular.jpg", "small": f"{taban}-small.jpg",
                "thumb": f"{taban}-thumb.jpg",
            },
            "links": {
                "html": f"https://unsplash.com/photos/{kimlik}",
                "download_location": f"http://127.0.0.1:{self.port}/unsplash/tetik/{kimlik}",
            },
            "user": {"name": "Ada Nur", "username": "adanur", "links": {"html": "https://unsplash.com/@adanur"}},
        }

    def _unsplash_premium(self, kimlik: str) -> dict[str, Any]:
        veri = self._unsplash_foto(kimlik, "premium manzara")
        veri["premium"] = True
        return veri

    def _unsplash_plus(self, kimlik: str) -> dict[str, Any]:
        veri = self._unsplash_foto(kimlik, "plus manzara")
        veri["urls"] = {anahtar: f"https://plus.unsplash.com/premium_{kimlik}.jpg" for anahtar in veri["urls"]}
        return veri

    def _openverse(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if "/img/" in yol:
            return 200, JPEG_GOVDE, {}
        if "/images" in yol:
            sonuclar = [self._openverse_kayit("ov-cc0", "cc0", False), self._openverse_kayit("ov-by", "by", False)]
            return 200, {"result_count": len(sonuclar), "results": sonuclar}, {}
        return 404, {"hata": "openverse yolu"}, {}

    def _openverse_kayit(self, kimlik: str, lisans: str, olgun: bool) -> dict[str, Any]:
        taban = self.gorsel("openverse", kimlik)
        return {
            "id": kimlik, "title": "Doku ornegi",
            "url": f"{taban}.jpg", "thumbnail": f"{taban}-thumb.jpg",
            "foreign_landing_url": f"https://example.org/{kimlik}", "creator": "Sanatci",
            "creator_url": "https://example.org/sanatci", "license": lisans,
            "license_version": "1.0", "license_url": LISANS_URL_CC0,
            "attribution": "", "source": "flickr", "provider": "flickr",
            "width": 1600, "height": 1200, "mature": olgun,
        }

    def _wikimedia(self, yol: str, sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if "/img/" in yol:
            return 200, JPEG_GOVDE, {}
        if "titles" in sorgu:
            return 200, {"query": {"pages": [self._wikimedia_sayfa("File:Cc0.jpg", 11, "cc0", "CC0 1.0")]}}, {}
        sayfalar = [
            self._wikimedia_sayfa("File:Cc0.jpg", 11, "cc0", "CC0 1.0"),
            self._wikimedia_sayfa("File:CcBySa.jpg", 12, "cc-by-sa", "CC BY-SA 4.0"),
            self._wikimedia_sayfa("File:UsGov.jpg", 13, "pd", "PD-USGov-NASA"),
        ]
        return 200, {"batchcomplete": True, "query": {"pages": sayfalar}}, {}

    def _wikimedia_sayfa(self, baslik: str, pageid: int, lisans: str, kisa: str) -> dict[str, Any]:
        taban = self.gorsel("wikimedia", baslik.replace("File:", "").replace(".", "-"))
        return {
            "pageid": pageid, "title": baslik,
            "imageinfo": [{
                "url": f"{taban}-orijinal.jpg",
                "descriptionurl": f"https://commons.wikimedia.org/wiki/{baslik}",
                "thumburl": f"{taban}-thumb.jpg", "width": 1600, "height": 1200,
                "mime": "image/jpeg",
                "extmetadata": {
                    "License": {"value": lisans}, "LicenseShortName": {"value": kisa},
                    "UsageTerms": {"value": kisa},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/publicdomain/"},
                    "Artist": {"value": "Sanatci"},
                },
            }],
        }

    def _kaydet(self, yol: str, _sorgu: dict[str, str]) -> tuple[int, Any, dict[str, str]]:
        if yol.endswith("/yonlendir"):
            return 302, b"", {"Location": "/kaydet/img.png"}
        if "/img" in yol:
            return 200, PNG_GOVDE, {}
        return 404, {"hata": "kaydet yolu"}, {}


class GorselTedarikTest(unittest.TestCase):
    """Sahte API sunucusu ve gecici klasorle calisan temel test sinifi."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.pil_klasoru = tempfile.TemporaryDirectory()
        Path(cls.pil_klasoru.name, "PIL.py").write_text("raise ImportError('test: Pillow yok')\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.pil_klasoru.cleanup()

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.kok = Path(self.tmp.name)
        self.sunucu = SahteSunucu()
        self.addCleanup(self.sunucu.durdur)
        self.sunucu.baslat()

    def tabanlar(self) -> dict[str, str]:
        """Her kaynak icin sahte sunucu taban URL'si uretir."""
        taban = f"http://127.0.0.1:{self.sunucu.port}"
        return {
            "GORSEL_API_TABANI_PEXELS": f"{taban}/pexels",
            "GORSEL_API_TABANI_PIXABAY": f"{taban}/pixabay",
            "GORSEL_API_TABANI_UNSPLASH": f"{taban}/unsplash",
            "GORSEL_API_TABANI_OPENVERSE": f"{taban}/openverse/v1",
            "GORSEL_API_TABANI_WIKIMEDIA": f"{taban}/wikimedia",
        }

    def ortam(self, anahtarlar: bool = True, ek: dict[str, str] | None = None, pil_siz: bool = True) -> dict[str, str]:
        """Anahtarlari temizlenmis izole subprocess ortami uretir."""
        ortam = {anahtar: deger for anahtar, deger in os.environ.items() if not anahtar.upper().startswith("GORSEL_API_TABANI_")}
        for ad in GIZLI_ORTAMLAR:
            ortam.pop(ad, None)
        ortam.update(self.tabanlar())
        ortam["GORSEL_YEREL_IZIN"] = "1"
        if anahtarlar:
            ortam.update(ANAHTARLAR)
        if ek:
            ortam.update(ek)
        yollar = [] if pil_siz else [type(self).pil_klasoru.name]
        mevcut = ortam.get("PYTHONPATH")
        if mevcut:
            yollar.append(mevcut)
        ortam["PYTHONPATH"] = os.pathsep.join(yollar)
        ortam["PYTHONIOENCODING"] = "utf-8"
        return ortam

    def calistir(
        self,
        *arguman: str,
        anahtarlar: bool = True,
        ek_ortam: dict[str, str] | None = None,
        pil_siz: bool = True,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """CLI'yi izole ortamda calistirir."""
        return subprocess.run(
            [sys.executable, str(ARAC), *arguman],
            cwd=str(cwd or self.kok), env=self.ortam(anahtarlar, ek_ortam, pil_siz),
            capture_output=True, text=True, encoding="utf-8", timeout=90,
        )

    def basarili(self, cp: subprocess.CompletedProcess[str]) -> dict[str, Any]:
        """Basarili CLI ciktisini JSON olarak dondurur."""
        self.assertEqual(cp.returncode, 0, (cp.stdout or "") + (cp.stderr or ""))
        return json.loads(cp.stdout)

    def hatali(self, cp: subprocess.CompletedProcess[str], kod: int) -> dict[str, Any]:
        """Beklenen cikis kodlu hatayi JSON olarak dondurur."""
        self.assertEqual(cp.returncode, kod, (cp.stdout or "") + (cp.stderr or ""))
        return json.loads(cp.stderr)

    def istekler(self, onek: str = "") -> list[dict[str, Any]]:
        """Sahte sunucuya gelen istekleri dondurur."""
        return [kayit for kayit in self.sunucu.kayitlar if str(kayit["yol"]).startswith(onek)]

    def gorsel_istekleri(self) -> list[str]:
        """Gorsel indirme isteklerinin yollarini dondurur."""
        return [str(kayit["yol"]) for kayit in self.sunucu.kayitlar if "/img/" in str(kayit["yol"])]

    def manifest_oku(self, klasor: str | Path = "assets/img") -> dict[str, Any]:
        """credits.json icerigini dondurur."""
        hedef = Path(klasor) if Path(klasor).is_absolute() else self.kok / klasor
        return json.loads((hedef / "credits.json").read_text(encoding="utf-8"))

    def kaydet_komutu(
        self,
        *ek: str,
        ad: str = "ornek",
        lisans: str = "CC0 1.0",
        lisans_url: str = LISANS_URL_CC0,
        sinif: str = "kamu-mali",
        genislikler: str = "320",
        bicim: str = "png",
        dosya: str = "kaynak.png",
    ) -> tuple[str, ...]:
        """Gecerli bir kaydet komutunun ortak argumanlarini uretir."""
        return (
            "kaydet", "--dosya", dosya, "--ad", ad, "--sayfa-url", "https://ornek.org/kaynak",
            "--lisans", lisans, "--lisans-url", lisans_url, "--lisans-sinifi", sinif,
            "--genislikler", genislikler, "--format", bicim, *ek,
        )

    def kaydet_dene(
        self,
        *ek: str,
        anahtarlar: bool = False,
        pil_siz: bool = True,
        **secenekler: Any,
    ) -> subprocess.CompletedProcess[str]:
        """kaynak.png ile kaydet komutunu calistirir."""
        return self.calistir(*self.kaydet_komutu(*ek, **secenekler), anahtarlar=anahtarlar, pil_siz=pil_siz)

    def test_01_kaynaklar_on_kaynak_ve_anahtar_durumu(self) -> None:
        veri = self.basarili(self.calistir("kaynaklar", anahtarlar=False))
        self.assertEqual(veri["komut"], "kaynaklar")
        self.assertIn("pillow", veri["cevirici"])
        kaynaklar = {kayit["ad"]: kayit for kayit in veri["kaynaklar"]}
        self.assertEqual(set(kaynaklar), KAYNAK_ADLARI)
        for ad in ANAHTARSIZLAR:
            self.assertEqual(kaynaklar[ad]["anahtar"], "gerekmez", ad)
        for ad in ANAHTARLILAR:
            self.assertEqual(kaynaklar[ad]["anahtar"], "yok", ad)
        for kayit in kaynaklar.values():
            self.assertIn("lisans", kayit)
            self.assertIn("lisans_url", kayit)
            self.assertIn("yerel_indirme", kayit)
            self.assertIn("atif_api_beklenir", kayit)
        self.assertEqual(veri["tarayici"]["durum"], "yapilandirma")
        self.assertIn("ekran-goruntusu", veri["tarayici"]["yontemler"])
        self.assertEqual(self.istekler(), [])

    def test_02_auto_kategori_sanat_openverse_wikimedia(self) -> None:
        veri = self.basarili(self.calistir("ara", "--konu", "tablo", "--kategori", "sanat", "--adet", "2", anahtarlar=False))
        self.assertEqual(veri["kaynaklar"], ["openverse", "wikimedia"])
        self.assertEqual({sonuc["kaynak"] for sonuc in veri["sonuclar"]}, {"openverse", "wikimedia"})
        self.assertTrue(any("/images/" in str(kayit["yol"]) for kayit in self.istekler("/openverse")))
        self.assertTrue(any("/w/api.php" in str(kayit["yol"]) for kayit in self.istekler("/wikimedia")))

    def test_03_pexels_normalize_ve_atif(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "pexels", "--konu", "quail", "--adet", "5"))
        kayit = next(sonuc for sonuc in veri["sonuclar"] if sonuc["kimlik"] == "101")
        self.assertEqual(kayit["kaynak"], "pexels")
        self.assertEqual(kayit["genislik"], 1720)
        self.assertEqual(kayit["yukseklik"], 1840)
        self.assertEqual(kayit["lisans"]["sinif"], "serbest-ticari")
        self.assertFalse(kayit["lisans"]["atif"])
        self.assertTrue(kayit["lisans"]["api_atif_beklenir"])
        self.assertTrue(kayit["sayfa"].startswith("https://www.pexels.com/photo/101"))
        self.assertTrue(kayit["gorsel"]["indir"].startswith("http://127.0.0.1"))
        self.assertIn("Ayse", kayit["atif_html"])
        self.assertIn("Pexels", kayit["atif_html"])
        self.assertEqual(kayit["yerel_indirme"], "serbest")
        sorgu = self.istekler("/pexels/v1/search")[0]["sorgu"]
        self.assertEqual(sorgu.get("query"), "quail")

    def test_04_pixabay_safesearch_ve_alanlar(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "pixabay", "--konu", "doga", "--adet", "4", "--yon", "landscape"))
        kayit = veri["sonuclar"][0]
        self.assertEqual(kayit["kimlik"], "501")
        self.assertEqual(kayit["lisans"]["sinif"], "serbest-ticari")
        self.assertIn("Pixabay", kayit["atif_html"] or "")
        sorgu = self.istekler("/pixabay/api")[0]["sorgu"]
        self.assertEqual(sorgu.get("q"), "doga")
        self.assertEqual(sorgu.get("safesearch"), "true")
        self.assertEqual(sorgu.get("image_type"), "photo")
        self.assertEqual(sorgu.get("orientation"), "horizontal")
        self.assertTrue(3 <= int(sorgu.get("per_page", "0")) <= 200)

    def test_05_unsplash_premium_plus_suzme(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "unsplash", "--konu", "lake", "--adet", "6"))
        self.assertEqual([sonuc["kimlik"] for sonuc in veri["sonuclar"]], ["u1"])
        sorgu = self.istekler("/unsplash/search/photos")[0]["sorgu"]
        self.assertEqual(sorgu.get("query"), "lake")
        self.assertLessEqual(int(sorgu.get("per_page", "99")), 30)

    def test_06_unsplash_yerel_kabul_kapisi(self) -> None:
        cp = self.calistir("indir", "--kaynak", "unsplash", "--id", "u1", "--ad", "gol", "--genislikler", "640", "--format", "jpg")
        hata = self.hatali(cp, 8)
        self.assertTrue(hata["hata"])
        self.assertFalse(any("/tetik/" in str(kayit["yol"]) for kayit in self.istekler("/unsplash")))
        self.assertFalse((self.kok / "assets").exists())

    def test_07_unsplash_yerel_kabul_ile_indirme(self) -> None:
        veri = self.basarili(self.calistir("indir", "--kaynak", "unsplash", "--id", "u1", "--ad", "gol", "--genislikler", "640", "--format", "jpg", "--yerel-kabul"))
        self.assertEqual(veri["durum"], "indirildi")
        self.assertTrue(any("/tetik/u1" in str(kayit["yol"]) for kayit in self.istekler("/unsplash")))
        self.assertTrue(veri["dosyalar"])
        self.assertEqual(veri["credits"]["surum"], 2)
        manifest = self.manifest_oku()
        self.assertEqual(manifest["kayitlar"][0]["kaynak"], "unsplash")
        self.assertEqual(manifest["kayitlar"][0]["lisans_url"], LISANS_URL_UNSPLASH)

    def test_08_openverse_license_parametresi_ve_cc_by_suzme(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "openverse", "--konu", "texture", anahtarlar=False))
        self.assertEqual([sonuc["kimlik"] for sonuc in veri["sonuclar"]], ["ov-cc0"])
        sorgu = self.istekler("/openverse")[0]["sorgu"]
        lisanslar = {parca.strip() for parca in sorgu.get("license", "").split(",")}
        self.assertEqual(lisanslar, {"cc0", "pdm"})
        self.assertEqual(veri["sonuclar"][0]["lisans"]["sinif"], "kamu-mali")

    def test_09_wikimedia_cc_by_sa_ve_usgov_suzme_cc0_tutma(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "wikimedia", "--konu", "texture", anahtarlar=False))
        self.assertEqual([sonuc["kimlik"] for sonuc in veri["sonuclar"]], ["File:Cc0.jpg"])
        sorgu = self.istekler("/wikimedia")[0]["sorgu"]
        self.assertIn("extmetadata", sorgu.get("iiprop", ""))
        self.assertIn("LicenseShortName", sorgu.get("iiextmetadatafilter", ""))
        self.assertEqual(sorgu.get("gsrnamespace"), "6")
        self.assertEqual(veri["sonuclar"][0]["lisans"]["sinif"], "kamu-mali")

    def test_10_wikimedia_sayfa_offset(self) -> None:
        self.basarili(self.calistir("ara", "--kaynak", "wikimedia", "--konu", "texture", "--adet", "3", "--sayfa", "2", anahtarlar=False))
        sorgu = self.istekler("/wikimedia")[0]["sorgu"]
        self.assertEqual(int(sorgu.get("gsroffset", "0")), 6)

    def test_15_ticari_heuristik_insan_manuel_kosullu_engelli(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "pexels", "--konu", "businessman", "--adet", "3"))
        self.assertEqual(len(veri["sonuclar"]), 1)
        ticari = veri["sonuclar"][0]["ticari"]
        self.assertEqual(ticari["durum"], "manuel_dogrulama_gerekli")
        self.assertIn("insan", ticari["riskler"])
        aday = Aday(kaynak="pexels", kimlik="7", baslik="kosullu lisans", genislik=100, yukseklik=100,
                    lisans_adi="CC BY 4.0", lisans_sinifi=LISANS_KOSULLU, sayfa_url="",
                    varyantlar=(Varyant(100, "http://127.0.0.1/x.jpg"),))
        degerlendirme = guvenlik.ticari_degerlendir(aday)
        self.assertEqual(degerlendirme["durum"], "engelli")
        with self.assertRaises(AracHatasi) as baglam:
            guvenlik.kapi(degerlendirme)
        self.assertEqual(baglam.exception.kod, CIKIS_TICARI)

    def test_16_indir_iki_genislik_srcset_manifest_v2_onay(self) -> None:
        veri = self.basarili(self.calistir("indir", "--kaynak", "pexels", "--id", "101", "--ad", "gun-batimi", "--genislikler", "640,940", "--format", "jpg"))
        self.assertEqual(veri["durum"], "indirildi")
        self.assertEqual([dosya["genislik"] for dosya in veri["dosyalar"]], [640, 940])
        for dosya in veri["dosyalar"]:
            yol = self.kok / dosya["yol"]
            self.assertTrue(yol.is_file(), dosya["yol"])
            self.assertTrue(yol.read_bytes().startswith(b"\xff\xd8\xff"))
            self.assertGreater(dosya["bayt"], 0)
            self.assertGreater(dosya["yukseklik"], 0)
        self.assertIn("640w", veri["srcset"])
        self.assertIn("940w", veri["srcset"])
        self.assertEqual(veri["img"]["width"], 940)
        self.assertGreater(veri["img"]["height"], 0)
        self.assertEqual(veri["ticari"]["durum"], "manuel_dogrulama_gerekli")
        self.assertEqual(veri["onay_durumu"], "manuel_dogrulama_gerekli")
        manifest = self.manifest_oku()
        self.assertEqual(manifest["surum"], 2)
        self.assertEqual(len(manifest["kayitlar"]), 1)
        self.assertEqual(manifest["kayitlar"][0]["ticari_durum"], "manuel_dogrulama_gerekli")
        self.assertEqual(len(manifest["kayitlar"][0]["dosyalar"]), 2)
        self.assertGreater(manifest["kayitlar"][0]["dosyalar"][0]["yukseklik"], 0)

    def test_17_cift_ad_ikinci_kayit_2_ekli(self) -> None:
        ilk = self.basarili(self.calistir("indir", "--kaynak", "pexels", "--id", "101", "--ad", "kahve-fincani", "--genislikler", "640", "--format", "jpg"))
        ikinci = self.basarili(self.calistir("indir", "--kaynak", "pexels", "--id", "103", "--ad", "kahve-fincani", "--genislikler", "640", "--format", "jpg"))
        self.assertEqual(ilk["ad"], "kahve-fincani")
        self.assertEqual(ikinci["ad"], "kahve-fincani-2")
        manifest = self.manifest_oku()
        self.assertEqual([kayit["ad"] for kayit in manifest["kayitlar"]], ["kahve-fincani", "kahve-fincani-2"])

    def test_18_onayla_onaylandi_ve_denetle(self) -> None:
        self.basarili(self.calistir("indir", "--kaynak", "pexels", "--id", "101", "--ad", "onay-testi", "--genislikler", "640", "--format", "jpg"))
        hata = self.hatali(self.calistir("denetle"), 8)
        self.assertIn("onaysız", hata["hata"])
        onay = self.basarili(self.calistir("onayla", "--kaynak", "pexels", "--id", "101", "--karar", "uygun", "--onaylayan", "Denetci"))
        self.assertEqual(onay["durum"], "onaylandi")
        self.assertEqual(onay["ticari"]["durum"], "onaylandi")
        manifest = self.manifest_oku()
        self.assertEqual(manifest["kayitlar"][0]["ticari_durum"], "onaylandi")
        self.assertEqual(manifest["kayitlar"][0]["ticari_onay"]["karar"], "uygun")
        denetim = self.basarili(self.calistir("denetle"))
        self.assertEqual(denetim["toplam"], 1)
        self.assertEqual(denetim["onaysiz"], [])
        self.assertEqual(denetim["eksik_dosyalar"], [])
        self.assertEqual(denetim["durum"], "tamam")

    def test_19_bozuk_credits_json_kapali_ve_kurtarma(self) -> None:
        klasor = self.kok / "assets" / "img"
        klasor.mkdir(parents=True)
        (klasor / "credits.json").write_text("{bozuk json", encoding="utf-8")
        hata = self.hatali(self.calistir("denetle"), 6)
        self.assertIn("credits.json", hata["hata"])
        self.assertTrue((klasor / "credits.json").exists())
        veri = self.basarili(self.calistir("denetle", "--kurtar"))
        self.assertIn("yedeklendi", veri["uyari"] or "")
        yedekler = list(klasor.glob("credits.json.bozuk-*"))
        self.assertEqual(len(yedekler), 1)
        self.assertFalse((klasor / "credits.json").exists())
        self.assertEqual(veri["toplam"], 0)
        self.assertEqual(veri["durum"], "tamam")

    def test_20_gorsel_imza_reddi_html_govde(self) -> None:
        cp = self.calistir("indir", "--kaynak", "pexels", "--id", "104", "--ad", "imza-testi", "--genislikler", "640", "--format", "jpg")
        hata = self.hatali(cp, 6)
        self.assertIn("imza", hata["hata"])
        self.assertFalse((self.kok / "assets").exists())

    def test_21_500_sonra_200_retry(self) -> None:
        basla = time.monotonic()
        veri = self.basarili(self.calistir("ara", "--kaynak", "pexels", "--konu", "deneme", "--adet", "1"))
        gecen = time.monotonic() - basla
        self.assertEqual(len(self.istekler("/pexels/v1/search")), 2)
        self.assertIn("101", [sonuc["kimlik"] for sonuc in veri["sonuclar"]])
        self.assertLess(gecen, 15)

    def test_22_cikis_kodlari(self) -> None:
        with self.subTest("kullanim"):
            hata = self.hatali(self.calistir("ara", "--konu", "xx", "--kaynak", "yok"), 2)
            self.assertIn("Bilinmeyen kaynak", hata["hata"])
        with self.subTest("anahtar"):
            self.hatali(self.calistir("indir", "--kaynak", "pexels", "--id", "101", "--ad", "x", anahtarlar=False), 3)
        with self.subTest("bulunamadi"):
            self.hatali(self.calistir("ara", "--kaynak", "pexels", "--konu", "bos", "--adet", "1"), 4)
        with self.subTest("api"):
            self.hatali(self.calistir("ara", "--kaynak", "pexels", "--konu", "hata", "--adet", "1"), 5)
        with self.subTest("ticari"):
            self.hatali(self.calistir("indir", "--kaynak", "unsplash", "--id", "u1", "--ad", "x", "--genislikler", "640", "--format", "jpg"), 8)

    def test_23_v1_manifest_gocu_kalici(self) -> None:
        klasor = self.kok / "assets" / "img"
        klasor.mkdir(parents=True)
        eski = {"fotograflar": [{
            "id": "u9", "ad": "eski-gorsel", "aciklama": "Eski kayit", "lisans": "Unsplash License",
            "fotografci": {"ad": "Ada", "profil_url": "https://unsplash.com/@ada"},
            "dosyalar": [], "fotograf_sayfasi": "https://unsplash.com/photos/u9",
            "atif_html": "<p>ada</p>", "ticari_durum": "onaylandi",
            "indirme_tarihi": "2026-01-01T00:00:00+03:00",
        }]}
        (klasor / "credits.json").write_text(json.dumps(eski), encoding="utf-8")
        denetim = self.basarili(self.calistir("denetle"))
        self.assertEqual(denetim["toplam"], 1)
        self.assertIn("v1", denetim["uyari"] or "")
        guncel = self.manifest_oku()
        self.assertEqual(guncel["surum"], 2)
        onay = self.basarili(self.calistir("onayla", "--ad", "eski-gorsel", "--karar", "uygun", "--onaylayan", "Denetci"))
        self.assertEqual(onay["durum"], "onaylandi")
        manifest = self.manifest_oku()
        self.assertEqual(manifest["surum"], 2)
        self.assertEqual(manifest["kayitlar"][0]["kaynak"], "unsplash")
        self.assertEqual(manifest["kayitlar"][0]["ticari_durum"], "onaylandi")

    def test_24_toplu_ara_plani(self) -> None:
        plan = [{"ad": "bir", "konu": "orman", "kaynak": "pexels"}, {"ad": "iki", "konu": "deniz", "kaynak": "pexels", "adet": 2}]
        (self.kok / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        veri = self.basarili(self.calistir("toplu-ara", "--plan", "plan.json", "--adet", "2"))
        self.assertEqual(veri["komut"], "toplu-ara")
        self.assertEqual([varlik["ad"] for varlik in veri["varliklar"]], ["bir", "iki"])
        for varlik in veri["varliklar"]:
            self.assertEqual(varlik["kaynaklar"], ["pexels"])
            self.assertTrue(varlik["sonuclar"])
        sorgular = [kayit["sorgu"].get("query") for kayit in self.istekler("/pexels/v1/search")]
        self.assertEqual(sorgular, ["orman", "deniz"])

    def test_25_ayni_dosya_tekrar_indirilmemesi(self) -> None:
        komut = ("indir", "--kaynak", "pexels", "--id", "101", "--ad", "tekrar-eden", "--genislikler", "640", "--format", "jpg")
        self.basarili(self.calistir(*komut))
        ilk_sayi = len(self.gorsel_istekleri())
        self.basarili(self.calistir(*komut))
        self.assertEqual(len(self.gorsel_istekleri()), ilk_sayi)
        manifest = self.manifest_oku()
        self.assertEqual(len(manifest["kayitlar"]), 1)
        self.assertTrue((self.kok / "assets" / "img" / "tekrar-eden-640.jpg").is_file())
        self.assertGreater(manifest["kayitlar"][0]["dosyalar"][0]["yukseklik"], 0)

    def test_26_429_retry_after(self) -> None:
        cp = self.calistir("ara", "--kaynak", "pexels", "--konu", "limit", "--adet", "1")
        hata = self.hatali(cp, 5)
        self.assertEqual(hata["kod"], 5)
        self.assertEqual(len(self.istekler("/pexels/v1/search")), 3)

    def test_29_renk_kontrast_ve_palet(self) -> None:
        from tedarik import renk
        self.assertEqual(renk.kontrast_orani("#ffffff", "#000000"), 21.0)
        self.assertEqual(renk.hex_coz("#abc"), (170, 187, 204))
        oneri = renk.metin_onerisi("#111111")
        self.assertEqual(oneri["renk"], "#ffffff")
        self.assertTrue(oneri["wcag_aa"])
        tampon = io.BytesIO()
        Image.new("RGB", (8, 8), (200, 30, 40)).save(tampon, format="PNG")
        analiz = renk.renk_analizi(tampon.getvalue())
        self.assertEqual(analiz["durum"], "ok")
        self.assertTrue(analiz["baskin"].startswith("#"))
        self.assertEqual(len(analiz["palet"]), 1)

    def test_32_kaydet_yerel_png_manifest(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        veri = self.basarili(self.kaydet_dene(ad="yerel-kaynak", genislikler="640"))
        self.assertEqual(veri["durum"], "kaydedildi")
        self.assertEqual(veri["kaynak"], "tarayici")
        self.assertFalse(veri["buyutuldu"])
        self.assertEqual(veri["dosyalar"][0]["genislik"], 4)
        self.assertEqual(veri["onay_durumu"], "manuel_dogrulama_gerekli")
        self.assertTrue((self.kok / veri["dosyalar"][0]["yol"]).is_file())
        kayit = self.manifest_oku()["kayitlar"][0]
        self.assertEqual(kayit["kaynak"], "tarayici")
        self.assertEqual(kayit["lisans_sinifi"], "kamu-mali")
        self.assertEqual(kayit["lisans_url"], LISANS_URL_CC0)
        self.assertEqual(kayit["sayfa_url"], "https://ornek.org/kaynak")
        self.assertEqual(kayit["ticari_durum"], "manuel_dogrulama_gerekli")
        self.assertEqual(kayit["kaynak_olcu"], {"genislik": 4, "yukseklik": 2})
        self.assertEqual(kayit["yontem"], "tarayici")

    def test_33_kaydet_pillow_yoksa_net_hata(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        cp = self.kaydet_dene("--buyut", ad="buyut-testi", genislikler="320", pil_siz=False)
        hata = self.hatali(cp, 6)
        self.assertIn("Pillow", hata["hata"])
        self.assertFalse((self.kok / "assets").exists())

    def test_34_kaydet_kosullu_lisans_reddi(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        cp = self.kaydet_dene(ad="kosullu", lisans="CC BY 4.0",
                              lisans_url="https://creativecommons.org/licenses/by/4.0/", sinif="kosullu")
        hata = self.hatali(cp, 2)
        self.assertEqual(hata["hata"], "Kullanım hatası.")
        self.assertIn("invalid choice", hata["ayrinti"])

    def test_35_kaydet_url_referer_ve_png(self) -> None:
        url = f"http://127.0.0.1:{self.sunucu.port}/kaydet/img.png"
        veri = self.basarili(self.calistir(
            "kaydet", "--url", url, "--referer", "https://ornek.org/kaynak",
            "--ad", "url-kaynak", "--sayfa-url", "https://ornek.org/kaynak",
            "--lisans", "CC0 1.0", "--lisans-url", LISANS_URL_CC0, "--lisans-sinifi", "kamu-mali",
            "--genislikler", "320", "--format", "png", anahtarlar=False))
        self.assertEqual(veri["dosyalar"][0]["genislik"], 4)
        istek = next(kayit for kayit in self.sunucu.kayitlar if kayit["yol"] == "/kaydet/img.png")
        self.assertEqual(istek["basliklar"].get("referer"), "https://ornek.org/kaynak")
        kayit = self.manifest_oku()["kayitlar"][0]
        self.assertEqual(kayit["varlik_url"], url)

    def test_36_onizle_html_ve_kacis(self) -> None:
        arama = {"komut": "ara", "sonuclar": [
            {
                "kaynak": "openverse", "kimlik": "ov-1",
                "baslik": "<script>alert(1)</script>", "genislik": 1600, "yukseklik": 1200,
                "lisans": {"sinif": "kamu-mali"},
                "ticari": {"durum": "uygun", "riskler": []},
                "gorsel": {"kucuk": "https://ornek.org/k.jpg", "indir": "https://ornek.org/k.jpg"},
                "sayfa": "https://ornek.org/kaynak",
            },
            {
                "kaynak": "wikimedia", "kimlik": "File:X.jpg",
                "baslik": "Ikinci aday", "genislik": "<script>alert(2)</script>", "yukseklik": 800,
                "lisans": {"sinif": "kamu-mali"},
                "ticari": {"durum": "manuel_dogrulama_gerekli", "riskler": ["insan"]},
                "gorsel": {"kucuk": "https://ornek.org/x.jpg", "indir": "https://ornek.org/x.jpg"},
                "sayfa": "https://ornek.org/x",
            },
        ]}
        (self.kok / "arama.json").write_text(json.dumps(arama), encoding="utf-8")
        veri = self.basarili(self.calistir("onizle", "--arama", "arama.json", "--cikti", "onizleme.html"))
        self.assertEqual(veri["aday_sayisi"], 2)
        html = (self.kok / "onizleme.html").read_text(encoding="utf-8")
        self.assertIn("openverse:ov-1", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<script>alert(2)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_37_gorsel_olcu_png_jpeg_webp(self) -> None:
        self.assertEqual(indirici.gorsel_olcu(PNG_GOVDE), (4, 2))
        self.assertEqual(indirici.gorsel_olcu(jpg_uret(7, 5)), (7, 5))
        self.assertEqual(indirici.gorsel_olcu(webp_uret(9, 6)), (9, 6))

    def test_39_kaydet_unsplash_yerel_kabul_kapisi(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        temel = (
            "kaydet", "--dosya", "kaynak.png", "--ad", "unsplash-test",
            "--sayfa-url", "https://unsplash.com/photos/x", "--lisans", "Unsplash License",
            "--lisans-url", LISANS_URL_UNSPLASH,
            "--lisans-sinifi", "serbest-ticari", "--genislikler", "320", "--format", "png",
        )
        cp = self.calistir(*temel, anahtarlar=False)
        hata = self.hatali(cp, 8)
        self.assertIn("yerel-kabul", hata["hata"])
        self.assertFalse((self.kok / "assets").exists())
        veri = self.basarili(self.calistir(*temel, "--yerel-kabul", anahtarlar=False))
        self.assertEqual(veri["durum"], "kaydedildi")

    def test_38_kaydet_lisans_degisince_onay_sifirlanir(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)

        def kaydet(lisans: str, url: str = LISANS_URL_CC0, ek: tuple[str, ...] = ()) -> dict[str, Any]:
            return self.basarili(self.kaydet_dene(*ek, ad="onay-testi", lisans=lisans, lisans_url=url))

        kaydet("CC0 1.0")
        self.basarili(self.calistir(
            "onayla", "--ad", "onay-testi", "--karar", "uygun", "--onaylayan", "Denetci"))
        kaydet("CC0 1.0")
        self.assertEqual(self.manifest_oku()["kayitlar"][0]["ticari_durum"], "onaylandi")
        kaydet("CC0 1.0", ek=("--atif", "Yeni atif"))
        self.assertEqual(self.manifest_oku()["kayitlar"][0]["ticari_durum"], "manuel_dogrulama_gerekli")
        self.basarili(self.calistir(
            "onayla", "--ad", "onay-testi", "--karar", "uygun", "--onaylayan", "Denetci"))
        kaydet("CC0 1.0", url="https://creativecommons.org/publicdomain/mark/1.0/")
        self.assertEqual(self.manifest_oku()["kayitlar"][0]["ticari_durum"], "manuel_dogrulama_gerekli")
        kaydet("CC0 1.0 (farkli)")
        kayit = self.manifest_oku()["kayitlar"][0]
        self.assertEqual(kayit["ticari_durum"], "manuel_dogrulama_gerekli")
        self.assertEqual(kayit["ticari_onay"], {})

    def test_40_kucultme_ve_buyutuldu_bayragi(self) -> None:
        (self.kok / "buyuk.png").write_bytes(png_uret(640, 320))
        veri = self.basarili(self.calistir(
            "kaydet", "--dosya", "buyuk.png", "--ad", "buyuk-kaynak",
            "--sayfa-url", "https://ornek.org/kaynak", "--lisans", "CC0 1.0",
            "--lisans-url", LISANS_URL_CC0,
            "--lisans-sinifi", "kamu-mali", "--genislikler", "320", "--format", "png",
            "--buyut", anahtarlar=False))
        self.assertFalse(veri["buyutuldu"])
        self.assertEqual(veri["dosyalar"][0]["genislik"], 320)
        self.assertEqual(veri["dosyalar"][0]["yukseklik"], 160)

    def test_41_onizle_toplu_ara_dali(self) -> None:
        arama = {"komut": "toplu-ara", "varliklar": [{
            "ad": "<script>alert(3)</script>",
            "sonuclar": [{
                "kaynak": "openverse", "kimlik": "ov-3", "baslik": "Toplu aday",
                "genislik": 1200, "yukseklik": 800,
                "lisans": {"sinif": "kamu-mali"},
                "ticari": {"durum": "uygun", "riskler": []},
                "gorsel": {"kucuk": "https://ornek.org/t.jpg", "indir": "https://ornek.org/t.jpg"},
                "sayfa": "https://ornek.org/t",
            }],
        }]}
        (self.kok / "toplu.json").write_text(json.dumps(arama), encoding="utf-8")
        veri = self.basarili(self.calistir("onizle", "--arama", "toplu.json", "--cikti", "toplu.html"))
        self.assertEqual(veri["aday_sayisi"], 1)
        html = (self.kok / "toplu.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(3)</script>", html)
        self.assertIn("&lt;script&gt;alert(3)", html)

    def test_42_kaydet_lisans_metni_ve_url_riski(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)

        def dene(lisans: str, lisans_url: str = LISANS_URL_CC0) -> None:
            cp = self.kaydet_dene(ad="lisans-riski", lisans=lisans, lisans_url=lisans_url, sinif="serbest-ticari")
            hata = self.hatali(cp, 8)
            self.assertIn("uygun değil", hata["hata"])
            self.assertFalse((self.kok / "assets").exists())

        dene("CC BY-NC 4.0")
        dene("Editorial")
        dene("Tüm hakları saklıdır, izinsiz kullanılamaz")
        dene("Ozel lisans", "https://creativecommons.org/licenses/by-nc/4.0/")
        dene("CC0 1.0", "https://creativecommons.org/licenses/by/4.0/")

    def test_43_kaydet_url_semasi(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        temel = self.kaydet_komutu(ad="sema-testi")
        for bayrak, deger in (
            ("--profil-url", "javascript:alert(1)"),
            ("--lisans-url", "javascript:alert(1)"),
            ("--varlik-url", "javascript:alert(1)"),
        ):
            cp = self.calistir(*temel, bayrak, deger, anahtarlar=False)
            hata = self.hatali(cp, 2)
            expected = "lisans-url" if bayrak == "--lisans-url" else bayrak.lstrip("-")
            self.assertIn(expected, hata["hata"])
            self.assertFalse((self.kok / "assets").exists())

    def test_44_host_ve_yonlendirme_guvenligi(self) -> None:
        self.assertTrue(ortak.host_guvenli("https://ornek.org/x"))
        self.assertTrue(ortak.host_guvenli("http://127.0.0.1/x"))
        self.assertFalse(ortak.host_guvenli("https://192.168.1.1/x"))
        self.assertFalse(ortak.host_guvenli("https://169.254.169.254/latest"))
        self.assertFalse(ortak.host_guvenli("https://evil.example/x", ("images.pexels.com",)))
        self.assertFalse(ortak.yonlendirme_guvenli("https://ornek.org/x", "http://127.0.0.1/x"))
        self.assertFalse(ortak.yonlendirme_guvenli("https://images.pexels.com/x", "https://evil.example/y", ("images.pexels.com",)))
        self.assertTrue(ortak.yonlendirme_guvenli("https://ornek.org/x", "https://cdn.ornek.org/y"))
        self.assertIn("[MASKELI]", ortak.url_redakte("https://ornek.org/x?key=abc&q=1"))

    def test_45_referer_satir_sonu(self) -> None:
        url = f"http://127.0.0.1:{self.sunucu.port}/kaydet/img.png"
        cp = self.calistir(
            "kaydet", "--url", url, "--referer", "https://ornek.org/\r\nX: y",
            "--ad", "referer-testi", "--sayfa-url", "https://ornek.org/kaynak",
            "--lisans", "CC0 1.0", "--lisans-url", LISANS_URL_CC0, "--lisans-sinifi", "kamu-mali",
            "--genislikler", "320", "--format", "png", anahtarlar=False)
        hata = self.hatali(cp, 2)
        self.assertIn("satır sonu", hata["hata"])

    def test_46_buyut_pillow_ile(self) -> None:
        tampon = io.BytesIO()
        Image.new("RGB", (4, 2), (10, 20, 30)).save(tampon, format="PNG")
        (self.kok / "kaynak.png").write_bytes(tampon.getvalue())
        veri = self.basarili(self.calistir(
            "kaydet", "--dosya", "kaynak.png", "--ad", "buyut-basarili",
            "--sayfa-url", "https://ornek.org/kaynak", "--lisans", "CC0 1.0",
            "--lisans-url", LISANS_URL_CC0,
            "--lisans-sinifi", "kamu-mali", "--genislikler", "320", "--format", "png",
            "--buyut", anahtarlar=False))
        self.assertTrue(veri["buyutuldu"])
        self.assertEqual(veri["dosyalar"][0]["genislik"], 320)
        self.assertEqual(veri["dosyalar"][0]["yukseklik"], 160)

    def test_47_kaydet_yerel_yonlendirme(self) -> None:
        url = f"http://127.0.0.1:{self.sunucu.port}/kaydet/yonlendir"
        veri = self.basarili(self.calistir(
            "kaydet", "--url", url, "--ad", "yonlendirme-testi",
            "--sayfa-url", "https://ornek.org/kaynak", "--lisans", "CC0 1.0",
            "--lisans-url", LISANS_URL_CC0,
            "--lisans-sinifi", "kamu-mali", "--genislikler", "320", "--format", "png",
            anahtarlar=False))
        self.assertEqual(veri["durum"], "kaydedildi")
        self.assertEqual(veri["kaynak_olcu"], {"genislik": 4, "yukseklik": 2})

    def test_48_exif_yonu_olcu(self) -> None:
        resim = Image.new("RGB", (4, 2), (10, 20, 30))
        exif = resim.getexif()
        exif[274] = 6
        tampon = io.BytesIO()
        resim.save(tampon, format="JPEG", exif=exif)
        self.assertEqual(indirici.gorsel_olcu(tampon.getvalue()), (2, 4))

    def test_49_atif_html_guvenli_baglanti(self) -> None:
        aday = Aday(
            kaynak="pexels", kimlik="1", baslik="x", genislik=10, yukseklik=10,
            lisans_adi="Pexels License", lisans_sinifi="serbest-ticari",
            sayfa_url="javascript:alert(1)", varyantlar=(),
            fotografci="Ali", profil_url="javascript:alert(2)",
        )
        html = indirici.atif_html_uret(aday, "Pexels", True)
        self.assertIsNotNone(html)
        self.assertNotIn('href="javascript', html)
        self.assertIn("Ali", html)
        self.assertIn("Pexels", html)

    def test_50_bozuk_gorsel_ve_piksel_bombasi(self) -> None:
        bozuk = bytearray(PNG_GOVDE)
        bozuk[-20] ^= 0xFF
        (self.kok / "bozuk.png").write_bytes(bytes(bozuk))
        hata = self.hatali(self.kaydet_dene(dosya="bozuk.png", ad="bozuk-testi"), 6)
        self.assertIn("bozuk", hata["hata"])
        (self.kok / "kesik.jpg").write_bytes(JPEG_GOVDE[: len(JPEG_GOVDE) // 2])
        hata = self.hatali(self.kaydet_dene(dosya="kesik.jpg", ad="kesik-testi", bicim="jpg"), 6)
        self.assertTrue("bozuk" in hata["hata"] or "çözülemedi" in hata["hata"])
        (self.kok / "bomba.png").write_bytes(bomba_png())
        hata = self.hatali(self.kaydet_dene(dosya="bomba.png", ad="bomba-testi"), 6)
        self.assertTrue("piksel" in hata["hata"] or "bozuk" in hata["hata"] or "çözülemedi" in hata["hata"])
        self.assertFalse((self.kok / "assets").exists())

    def test_51_mutlak_klasor_farkli_cwd(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        klasor = self.kok / "abs" / "img"
        self.basarili(self.kaydet_dene("--klasor", str(klasor), ad="cwd-testi"))
        self.basarili(self.calistir(
            "onayla", "--ad", "cwd-testi", "--karar", "uygun", "--onaylayan", "Denetci",
            "--klasor", str(klasor), anahtarlar=False))
        baska = self.kok / "baska"
        baska.mkdir()
        denetim = self.basarili(self.calistir("denetle", "--klasor", str(klasor), anahtarlar=False, cwd=baska))
        self.assertEqual(denetim["toplam"], 1)
        self.assertEqual(denetim["eksik_dosyalar"], [])

    def test_52_bozuk_mevcut_dosya_yeniden_uretilir(self) -> None:
        komut = ("indir", "--kaynak", "pexels", "--id", "101", "--ad", "mevcut-bozuk", "--genislikler", "640", "--format", "jpg")
        self.basarili(self.calistir(*komut))
        dosya = self.kok / "assets" / "img" / "mevcut-bozuk-640.jpg"
        dosya.write_bytes(b"<html>bozuk</html>" + b"0" * 80)
        veri = self.basarili(self.calistir(*komut))
        self.assertIn("geçersizdi", " ".join(veri["uyarilar"]))
        self.assertGreater(veri["dosyalar"][0]["yukseklik"], 0)
        self.assertTrue(dosya.read_bytes().startswith(b"\xff\xd8\xff"))
        self.assertGreater(self.manifest_oku()["kayitlar"][0]["dosyalar"][0]["yukseklik"], 0)

    def test_53_sahipsiz_disk_dosyasi_ad_cakismasi(self) -> None:
        klasor = self.kok / "assets" / "img"
        klasor.mkdir(parents=True)
        (klasor / "dalga-640.jpg").write_bytes(b"eski sahipsiz dosya")
        veri = self.basarili(self.calistir("indir", "--kaynak", "pexels", "--id", "101", "--ad", "dalga", "--genislikler", "640", "--format", "jpg"))
        self.assertEqual(veri["ad"], "dalga-2")
        self.assertTrue((klasor / "dalga-2-640.jpg").is_file())

    def test_54_temizlik_kismi_yazimda_orphan_birakmaz(self) -> None:
        cp = self.calistir("indir", "--kaynak", "pexels", "--id", "105", "--ad", "temizlik-testi", "--genislikler", "640,940", "--format", "jpg")
        self.hatali(cp, 6)
        klasor = self.kok / "assets" / "img"
        self.assertFalse((klasor / "temizlik-testi-640.jpg").exists())
        self.assertFalse((klasor / "credits.json").exists())

    def test_55_toplu_ara_plan_dogrulamasi(self) -> None:
        (self.kok / "plan1.json").write_text(json.dumps([{"ad": "x", "konu": "orman", "adet": "abc"}]), encoding="utf-8")
        hata = self.hatali(self.calistir("toplu-ara", "--plan", "plan1.json"), 2)
        self.assertIn("tam sayı", hata["hata"])
        (self.kok / "plan2.json").write_text(json.dumps([{"ad": f"v{i}", "konu": "orman"} for i in range(13)]), encoding="utf-8")
        hata = self.hatali(self.calistir("toplu-ara", "--plan", "plan2.json"), 2)
        self.assertIn("12", hata["hata"])
        (self.kok / "plan3.json").write_text(json.dumps([{"ad": "x", "konu": "orman", "yon": "capraz"}]), encoding="utf-8")
        self.hatali(self.calistir("toplu-ara", "--plan", "plan3.json"), 2)

    def test_56_adet_ust_siniri(self) -> None:
        veri = self.basarili(self.calistir("ara", "--kaynak", "pexels", "--konu", "quail", "--adet", "1"))
        self.assertEqual(len(veri["sonuclar"]), 1)

    def test_57_izlenebilirlik_alanlari(self) -> None:
        veri = self.basarili(self.calistir(
            "ara", "--kaynak", "pexels", "--konu", "quail", "--adet", "2"))
        self.assertIn("api_atif_beklenir", veri["sonuclar"][0]["lisans"])
        self.basarili(self.calistir("indir", "--kaynak", "openverse", "--id", "ov-cc0", "--ad", "doku", "--genislikler", "640", "--format", "jpg", anahtarlar=False))
        self.basarili(self.calistir("indir", "--kaynak", "wikimedia", "--id", "File:Cc0.jpg", "--ad", "wiki", "--genislikler", "640", "--format", "jpg", anahtarlar=False))
        manifest = self.manifest_oku()
        openverse = next(kayit for kayit in manifest["kayitlar"] if kayit["kaynak"] == "openverse")
        self.assertEqual(openverse["orijinal_kaynak"], "flickr")
        self.assertEqual(openverse["saglayici"], "flickr")
        self.assertTrue(openverse["lisans_url"].endswith("/publicdomain/zero/1.0/"))
        wikimedia = next(kayit for kayit in manifest["kayitlar"] if kayit["kaynak"] == "wikimedia")
        self.assertEqual(wikimedia["lisans_url"], "https://creativecommons.org/licenses/publicdomain/")

    def test_58_unsplash_tetikleyici_zorunlu(self) -> None:
        cp = self.calistir("indir", "--kaynak", "unsplash", "--id", "u4", "--ad", "tetiksiz", "--genislikler", "640", "--format", "jpg", "--yerel-kabul")
        hata = self.hatali(cp, 7)
        self.assertIn("tetikleyici", hata["hata"])
        self.assertFalse((self.kok / "assets").exists())

    def test_59_yontem_ekran_goruntusu(self) -> None:
        (self.kok / "kaynak.png").write_bytes(PNG_GOVDE)
        veri = self.basarili(self.kaydet_dene("--yontem", "ekran-goruntusu", ad="ekran-testi"))
        self.assertEqual(veri["yontem"], "ekran-goruntusu")
        self.assertEqual(self.manifest_oku()["kayitlar"][0]["yontem"], "ekran-goruntusu")

    def test_60_help_ve_argparse_turkce(self) -> None:
        yardim = self.calistir("--help")
        self.assertEqual(yardim.returncode, 0, yardim.stderr)
        self.assertIn("Çıkış kodları", yardim.stdout)
        self.assertIn("--adet 1-30", yardim.stdout)
        hata = self.hatali(self.calistir("ara", "--konu", "xx", "--kategori", "yok"), 2)
        self.assertEqual(hata["hata"], "Kullanım hatası.")
        self.assertIn("invalid choice", hata["ayrinti"])
        hata = self.hatali(self.calistir("ara", "--konu", "xx", "--adet", "99"), 2)
        self.assertIn("--adet", hata["hata"])

    def test_61_risk_heuristik_yanlis_pozitif(self) -> None:
        for metin in (
            "güneşli manzara", "gün batımı", "dinamik soyut arka plan", "kanepe",
            "paralel", "burun", "surface", "steam", "pineapple", "dining table",
        ):
            self.assertEqual(guvenlik.riskleri_bul(metin), [], metin)
        self.assertIn("insan", guvenlik.riskleri_bul("businessman portrait in office"))
        self.assertIn("insan", guvenlik.riskleri_bul("kadın portresi"))
        self.assertIn("hassas", guvenlik.riskleri_bul("silahlı polis"))

    def test_62_gecersiz_manifest_kayit_uyarisi(self) -> None:
        klasor = self.kok / "assets" / "img"
        klasor.mkdir(parents=True)
        veri = {"surum": 2, "olusturma": "x", "guncelleme": "x", "kayitlar": [
            {"kaynak": "pexels", "kimlik": "1", "ad": "ok", "ticari_durum": "reddedildi", "dosyalar": []},
            {"kaynak": "", "kimlik": "", "ad": ""},
        ]}
        (klasor / "credits.json").write_text(json.dumps(veri), encoding="utf-8")
        denetim = self.basarili(self.calistir("denetle"))
        self.assertEqual(denetim["toplam"], 1)
        self.assertIn("1 geçersiz kayıt", denetim["uyari"] or "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
