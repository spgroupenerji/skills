#!/usr/bin/env python3
"""sp-video-tedarik — ağsız ve anahtarsız çevrimdışı testler.

Mock API yanıtları + (ffmpeg varsa) sentetik FFmpeg test klipleri ile
lisans/AI kapıları, anahtarsız auto akışı, kırpma sonrası denetim,
credits.json bütünlüğü ve denetle kapısını sınar.
Tüm testler OK dönmeden değişiklik yayınlanmaz.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_tedarik as vt  # noqa: E402

FFMPEG = vt.ffmpeg_var()
FFPROBE = vt.ffprobe_var()
ENV_ANAHTARLARI = (
    "PEXELS_API_KEY", "PIXABAY_API_KEY", "VIMEO_ACCESS_TOKEN", "FLICKR_API_KEY",
    "FLICKR_COMMERCIAL_KEY", "DVIDS_API_KEY", "COVERR_API_KEY", "COVERR_PRO",
)
URL_ORNEK = "https://ornek.org/v.mp4"
SAYFA_ORNEK = "https://ornek.org/sayfa"


def argparse_namespace(**kwargs):
    defaults = {
        "konu": "test", "kaynak": "auto", "kategori": "genel", "adet": 2,
        "yon": None, "min_genislik": 0, "plan": None, "dosya": None,
        "id": None, "ad": None, "sure_kirp": None, "cozunurlukler": "1280,1920",
        "format": "mp4,webm", "klasor": "videos",
        "url": None, "sayfa_url": None, "lisans": None, "lisans_sinifi": vt.LISANS_SERBEST_TICARI,
        "lisans_url": None, "yontem": "api", "karar": "uygun", "onaylayan": "Test", "not_metni": "",
        "ai_dahil": False, "max_boyut_mb": vt.AZAMI_BOYUT_MB, "feragatname_kabul": False,
        "sesli": False, "sesli_onay": False, "risk": None, "cikti": vt.ARAMA_ADI,
        "min_sure": None, "max_sure": None, "arama": vt.ARAMA_ADI, "referer": None, "varlik_url": None,
    }
    defaults.update(kwargs)
    return argparse.Namespace(**defaults)


def _ortam_temizle(case: unittest.TestCase) -> None:
    for anahtar in ENV_ANAHTARLARI:
        eski = os.environ.pop(anahtar, None)
        if eski is not None:
            case.addCleanup(os.environ.__setitem__, anahtar, eski)


def _klip(klasor: Path, ad: str = "src.mp4", sure: float = 0.6, boyut: str = "1920x1080",
          renk: str = "testsrc", ses: bool = False) -> Path:
    hedef = klasor / ad
    kaynak = "testsrc" if renk == "testsrc" else f"color=c={renk}"
    komut = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-f", "lavfi", "-i", f"{kaynak}=duration={sure}:size={boyut}:rate=30"]
    if ses:
        komut += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={sure}"]
    komut += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
    if ses:
        komut += ["-c:a", "aac", "-shortest"]
    komut.append(str(hedef))
    subprocess.run(komut, capture_output=True, check=True, timeout=120)
    return hedef


def _kare_rgb(dosya: Path, sn: float = 0.5) -> tuple[int, int, int]:
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(sn), "-i", str(dosya), "-frames:v", "1",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True, timeout=60,
    ).stdout
    return (out[0], out[1], out[2]) if len(out) >= 3 else (0, 0, 0)


def _dosyalari_yaz(klasor: Path, *adlar: str) -> list[Path]:
    yollar = [klasor / ad for ad in adlar]
    for yol in yollar:
        yol.write_bytes(b"x")
    return yollar


def _onayli_kayit(klasor: Path, ad: str = "v", sessiz: bool = True) -> dict:
    video, poster, denetim = _dosyalari_yaz(klasor, f"{ad}.mp4", f"{ad}-p.webp", f"{ad}-d.webp")
    return {
        "kaynak": "pexels", "kimlik": ad, "ad": ad, "baslik": ad,
        "lisans": "Pexels License", "lisans_sinifi": vt.LISANS_SERBEST_TICARI,
        "lisans_url": "https://www.pexels.com/license/", "sayfa_url": "https://pexels.com/video/1",
        "varlik_url": "https://pexels.com/v.mp4", "fotografci": {"ad": "", "profil": ""},
        "dosyalar": [{"yol": video.name, "genislik": 1920, "yukseklik": 1080, "bayt": 1,
                      "bicim": "mp4", "sha256": vt._dosya_sha256(video)}],
        "atif_html": "", "ticari_degerlendirme": {"durum": vt.TICARI_UYGUN, "riskler": [], "not": ""},
        "ticari_durum": vt.ONAYLANDI,
        "ticari_onay": {"karar": "uygun", "onaylayan": "T", "tarih": vt.simdi_iso(), "not": ""},
        "sesli_onay": False, "kayit_zamani": vt.simdi_iso(),
        "poster": poster.name, "poster_sha256": vt._dosya_sha256(poster),
        "denetim": denetim.name, "denetim_sha256": vt._dosya_sha256(denetim),
        "sure": 1.0, "fps": 30, "genislik": 1920, "yukseklik": 1080, "sessiz": sessiz,
        "buyutuldu": False, "icerik_sha256": "a" * 64,
    }


class TestSabitlerVeDogrulama(unittest.TestCase):
    def test_kaynaklar_cikis_0(self):
        with contextlib.redirect_stdout(io.StringIO()) as tampon:
            rc = vt.cmd_kaynaklar(argparse_namespace())
        self.assertEqual(rc, vt.CIKIS_BASARILI)
        metin = tampon.getvalue()
        self.assertIn("FLICKR_COMMERCIAL_KEY", metin)
        self.assertIn("COVERR_PRO", metin)
        self.assertNotIn("Pillow", metin)

    def test_manifest_bos_klasor(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, uyari = vt.manifest_oku(Path(td))
            self.assertEqual(manifest["surum"], vt.MANIFEST_SURUM)
            self.assertEqual(manifest["kayitlar"], [])
            self.assertIsNone(uyari)

    def test_slug_turkce(self):
        self.assertEqual(vt.slug_uret("Güneş Işığı"), "gunes-isigi")
        self.assertEqual(vt._ad_coz("../../x", "video"), "x")

    def test_sure_araligi_gecerli(self):
        self.assertEqual(vt._sure_araligi("0,15"), (0.0, 15.0))
        self.assertEqual(vt._sure_araligi("15"), (0.0, 15.0))
        self.assertEqual(vt._sure_araligi(None), (0.0, None))

    def test_sure_araligi_gecersiz(self):
        for deger in ("15,10", "-1", "abc", "1,2,3", "0"):
            with self.subTest(deger=deger):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt._sure_araligi(deger)
                self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)

    def test_cozunurluk_ve_bicim_dogrulama(self):
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._cozunurluk_listesi("abc")
        self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._bicim_listesi("mkv")
        self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)
        self.assertEqual(vt._bicim_listesi("mp4,webm,mp4"), ["mp4", "webm"])

    def test_url_guvenligi(self):
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._url_guvenli_mi("http://localhost:8000/x")
        self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)
        for url in ("https://www.youtube.com/watch?v=abc", "https://example.com/a.m3u8", "https://cdn.example.com/x.mpd"):
            with self.subTest(url=url):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt._url_guvenli_mi(url)
                self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

    def test_video_icerik_imzasi(self):
        self.assertTrue(vt._video_icerik_mi(b"\x00\x00\x00\x18ftypmp42" + b"0" * 8))
        self.assertTrue(vt._video_icerik_mi(b"\x1a\x45\xdf\xa3" + b"0" * 20))
        self.assertFalse(vt._video_icerik_mi(b"<html>not video</html>"))
        self.assertFalse(vt._video_icerik_mi(b""))

    def test_hedef_genislikleri(self):
        self.assertEqual(vt.hedef_genislikleri(640, 480, [1280, 1920]), [(640, None)])
        self.assertEqual(vt.hedef_genislikleri(1080, 1920, [1280, 1920]), [(720, 720), (1080, None)])
        self.assertEqual(vt.hedef_genislikleri(641, 480, [1920]), [(640, 640)])
        self.assertEqual(vt.hedef_genislikleri(3840, 2160, [1280, 1920]), [(1280, 1280), (1920, 1920)])
        self.assertEqual(vt.hedef_genislikleri(0, 0, [1920, 1920]), [(1920, None)])


class TestKlasorYanEtkisi(unittest.TestCase):
    def test_okuma_ve_hata_yollarinda_videos_klasoru_olusmaz(self):
        eski_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as td:
            os.chdir(td)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(vt.cmd_denetle(argparse_namespace()), vt.CIKIS_BASARILI)
                self.assertFalse((Path(td) / "videos").exists())

                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_onayla(argparse_namespace(id="a", karar="uygun", onaylayan="T"))
                self.assertEqual(ctx.exception.kod, vt.CIKIS_BULUNAMADI)
                self.assertFalse((Path(td) / "videos").exists())

                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_indir(argparse_namespace(kaynak="nasa", id="yok", ad="x"))
                self.assertEqual(ctx.exception.kod, vt.CIKIS_BULUNAMADI)
                self.assertFalse((Path(td) / "videos").exists())
            finally:
                os.chdir(eski_cwd)


class TestHttpKatmani(unittest.TestCase):
    def test_localhost_reddedilir(self):
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._istek("http://localhost:8000/x", {}, 100)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)

    def test_url_redakte_maskeler(self):
        metin = vt.url_redakte("https://ornek.org/x?token=abc&q=1")
        self.assertIn("[MASKELI]", metin)
        self.assertNotIn("abc", metin)

    def test_govde_al_referer_ve_boyut(self):
        cagri = {}

        def sahte_istek(url, istek_basliklari, azami_bayt):
            cagri.update(url=url, basliklar=istek_basliklari, azami_bayt=azami_bayt)
            return b"VIDEO", {}

        with mock.patch.object(vt, "_istek", sahte_istek):
            veri = vt._govde_al(URL_ORNEK, None, "https://sayfa.org/", 2)
        self.assertEqual(veri, b"VIDEO")
        self.assertEqual(cagri["url"], URL_ORNEK)
        self.assertEqual(cagri["basliklar"]["Referer"], "https://sayfa.org/")
        self.assertEqual(cagri["azami_bayt"], 2 * 1024 * 1024)

    def test_govde_al_yerel_boyut_siniri(self):
        with tempfile.TemporaryDirectory() as td:
            dosya = Path(td) / "buyuk.mp4"
            dosya.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0" * (1024 * 1024 + 10))
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt._govde_al(None, str(dosya), "", 1)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)


class TestKaynakAdaptorleri(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_pexels_ara(self):
        os.environ["PEXELS_API_KEY"] = "test-anahtar"
        cagri = {}

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            cagri.update(url=url, basliklar=ek_basliklar)
            return {"videos": [{
                "id": 42, "width": 1920, "height": 1080, "duration": 12.0,
                "url": "https://pexels.com/video/office-42", "image": "https://pexels.com/p.jpg",
                "user": {"name": "Ali", "url": "https://pexels.com/@ali"},
                "video_files": [{"file_type": "video/mp4", "width": 1920, "height": 1080, "url": "https://pexels.com/v.mp4"}],
            }]}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.kaynaktan_ara("pexels", "ofis", 2, yon="landscape", min_genislik=1920)
        self.assertEqual(len(sonuclar), 1)
        s = sonuclar[0]
        self.assertEqual(s["lisans_sinifi"], vt.LISANS_SERBEST_TICARI)
        self.assertEqual(s["lisans_url"], "https://www.pexels.com/license/")
        self.assertEqual(s["ek"]["fotografci"]["ad"], "Ali")
        self.assertIn("orientation=landscape", cagri["url"])
        self.assertIn("min_width=1920", cagri["url"])
        self.assertEqual(cagri["basliklar"]["Authorization"], "test-anahtar")

    def test_pixabay_orientation_esleme(self):
        os.environ["PIXABAY_API_KEY"] = "test"
        urller: list[str] = []

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            urller.append(url)
            return {"hits": [{"id": 7, "tags": "sea ocean", "duration": 8, "fps": 30, "user": "veli", "user_id": 3,
                              "pageURL": "https://pixabay.com/v/7/",
                              "videos": {"large": {"url": "https://pixabay.com/v.mp4", "width": 1920, "height": 1080}}}]}

        with mock.patch.object(vt, "json_istek", sahte):
            vt.kaynaktan_ara("pixabay", "deniz", 2, yon="landscape")
            vt.kaynaktan_ara("pixabay", "deniz", 2, yon="portrait")
            vt.kaynaktan_ara("pixabay", "deniz", 2, yon="square")
        self.assertIn("orientation=horizontal", urller[0])
        self.assertIn("orientation=vertical", urller[1])
        self.assertNotIn("orientation=", urller[2])

    def test_wikimedia_filetype_ve_lisans(self):
        cagri = {}

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            cagri["url"] = url
            return {"query": {"pages": {
                "1": {"title": "File:Ocean.webm", "imageinfo": [{
                    "url": "https://upload.wikimedia.org/o.webm", "width": 1920, "height": 1080,
                    "extmetadata": {"LicenseShortName": {"value": "CC0"},
                                    "LicenseUrl": {"value": "https://creativecommons.org/publicdomain/zero/1.0/"}},
                }]},
                "2": {"title": "File:Bad.webm", "imageinfo": [{
                    "url": "https://upload.wikimedia.org/b.webm", "width": 1920, "height": 1080,
                    "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}},
                }]},
            }}}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.kaynaktan_ara("wikimedia", "ocean", 3)
        self.assertEqual(len(sonuclar), 1)
        self.assertEqual(sonuclar[0]["lisans_url"], "https://creativecommons.org/publicdomain/zero/1.0/")
        self.assertIn("filetype%3Avideo", cagri["url"])

    def test_internet_archive_dosya_secer(self):
        def sahte(url, ek_basliklar=None, azami_bayt=0):
            if "advancedsearch" in url:
                return {"response": {"docs": [{"identifier": "fil1", "title": "Arşiv"}]}}
            return {"metadata": {"licenseurl": "https://creativecommons.org/publicdomain/mark/1.0/"},
                    "files": [{"name": "fil1_tiny.mp4", "size": "100"},
                              {"name": "fil1_big.mp4", "size": "9000000"},
                              {"name": "fil1_text.pdf", "size": "999999999"}]}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.kaynaktan_ara("internet_archive", "tarih", 2)
        self.assertEqual(len(sonuclar), 1)
        self.assertTrue(sonuclar[0]["indirme_url"].endswith("/fil1_big.mp4"))

    def test_nasa_asset_orig_mp4(self):
        def sahte(url, ek_basliklar=None, azami_bayt=0):
            if "/search" in url:
                return {"collection": {"items": [{"data": [{"nasa_id": "nasa-1", "title": "Earth"}]}]}}
            return {"collection": {"items": [
                {"href": "https://images-assets.nasa.gov/video/nasa-1/nasa-1~thumb.jpg"},
                {"href": "https://images-assets.nasa.gov/video/nasa-1/nasa-1~orig.mp4"},
                {"href": "https://images-assets.nasa.gov/video/nasa-1/nasa-1~large.mp4"},
            ]}}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.kaynaktan_ara("nasa", "earth", 2)
        self.assertEqual(len(sonuclar), 1)
        self.assertTrue(sonuclar[0]["indirme_url"].endswith("~orig.mp4"))
        self.assertEqual(sonuclar[0]["sayfa_url"], "https://images.nasa.gov/details/nasa-1")

    def test_coverr_ai_haric(self):
        os.environ["COVERR_API_KEY"] = "test"
        os.environ["COVERR_PRO"] = "true"
        urller: list[str] = []
        oge = {"id": "c1", "title": "City", "url": "https://coverr.co/c1", "width": 1920, "height": 1080,
               "duration": 5, "urls": {"mp4": "https://coverr.co/c1.mp4"}, "is_ai_generated": True}

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            urller.append(url)
            return {"hits": [oge]}

        with mock.patch.object(vt, "json_istek", sahte):
            haric = vt.kaynaktan_ara("coverr", "city", 2, ai_haric=True)
            dahil = vt.kaynaktan_ara("coverr", "city", 2, ai_haric=False)
        self.assertEqual(haric, [])
        self.assertEqual(len(dahil), 1)
        self.assertIn("is_ai_generated%3Afalse", urller[0])
        self.assertNotIn("filter=", urller[1])

    def test_flickr_ticari_kapisi(self):
        os.environ["FLICKR_API_KEY"] = "x"
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt.kaynaktan_ara("flickr_cc0", "test", 2)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_API)

    def test_dvids_medya_urlu_ve_kimlik(self):
        os.environ["DVIDS_API_KEY"] = "test"

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            return {"results": [
                {"id": "d1", "title": "Saha", "url": "https://www.dvidshub.net/video/d1", "width": 1920, "height": 1080, "duration": 4},
                {"id": "d2", "title": "Dosya", "url": "https://d2w1x2.cloudfront.net/v/d2.mp4", "width": 1920, "height": 1080, "duration": 4},
            ]}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.kaynaktan_ara("dvids", "saha", 3)
        self.assertEqual(sonuclar[0]["indirme_url"], "")
        self.assertEqual(sonuclar[1]["indirme_url"], "https://d2w1x2.cloudfront.net/v/d2.mp4")
        self.assertEqual(sonuclar[1]["ek"]["zorunlu_feragatname"], True)

    def test_loc_indirme_urlu_bos(self):
        with mock.patch.object(vt, "json_istek", lambda *a, **k: {"results": [{"id": "l1", "title": "Film", "url": "https://loc.gov/item/l1"}]}):
            sonuclar = vt.kaynaktan_ara("loc", "film", 2)
        self.assertEqual(sonuclar[0]["indirme_url"], "")
        self.assertEqual(sonuclar[0]["sayfa_url"], "https://loc.gov/item/l1")


class TestAutoAramaVeFiltreler(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_anahtarsiz_auto_wikimedia_ulasir(self):
        def sahte(url, ek_basliklar=None, azami_bayt=0):
            if "commons.wikimedia.org" in url:
                return {"query": {"pages": {"1": {"title": "File:Ocean.webm", "imageinfo": [{
                    "url": "https://upload.wikimedia.org/o.webm", "width": 1920, "height": 1080,
                    "extmetadata": {"LicenseShortName": {"value": "CC0"}},
                }]}}}}
            return {}

        with mock.patch.object(vt, "json_istek", sahte):
            sonuclar = vt.auto_ara("ocean", 2, "genel")
        self.assertEqual(len(sonuclar), 1)
        self.assertEqual(sonuclar[0]["kaynak"], "wikimedia")

    def test_auto_hic_anahtar_yoksa_cikis_3(self):
        with mock.patch.dict(vt.KATEGORILER, {"yalniz-anahtarli": {"api": ["pexels", "pixabay"]}}, clear=False):
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.auto_ara("office", 2, "yalniz-anahtarli")
        self.assertEqual(ctx.exception.kod, vt.CIKIS_API)
        self.assertIn("API anahtarı tanımlı değil", ctx.exception.mesaj)

    def test_aday_filtrele_bilinmeyen_ve_esik(self):
        adaylar = [
            {"genislik": 1920, "yukseklik": 1080, "sure": 10.0},
            {"genislik": 0, "yukseklik": 0, "sure": 0.0},
            {"genislik": 1280, "yukseklik": 720, "sure": 4.0},
            {"genislik": 1080, "yukseklik": 1920, "sure": 8.0},
        ]
        self.assertEqual(len(vt._aday_filtrele(adaylar)), 4)
        self.assertEqual(len(vt._aday_filtrele(adaylar, min_sure=5)), 2)
        self.assertEqual(len(vt._aday_filtrele(adaylar, max_sure=5)), 1)
        self.assertEqual(len(vt._aday_filtrele(adaylar, min_genislik=1920)), 1)
        self.assertEqual(len(vt._aday_filtrele(adaylar, yon="portrait")), 1)
        self.assertEqual(vt._aday_filtrele(adaylar, yon="portrait")[0]["genislik"], 1080)

    def test_ai_filtresi(self):
        self.assertTrue(vt.ai_icerik_mi("AI generated forest"))
        self.assertFalse(vt.ai_icerik_mi("ocean waves"))
        os.environ["PEXELS_API_KEY"] = "x"

        def sahte(url, ek_basliklar=None, azami_bayt=0):
            return {"videos": [{"id": 1, "width": 1920, "height": 1080, "duration": 4,
                                "url": "https://pexels.com/ai-generated-video",
                                "video_files": [{"file_type": "video/mp4", "width": 1920, "url": "https://pexels.com/v.mp4"}]}]}

        with mock.patch.object(vt, "json_istek", sahte):
            self.assertEqual(vt.kaynaktan_ara("pexels", "x", 2, ai_haric=True), [])
            self.assertEqual(len(vt.kaynaktan_ara("pexels", "x", 2, ai_haric=False)), 1)


class TestAramaKomutlari(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_ara_json_yazar(self):
        os.environ["PEXELS_API_KEY"] = "test"
        with tempfile.TemporaryDirectory() as td:
            cikti = Path(td) / "arama.json"
            args = argparse_namespace(konu="ofis", kaynak="pexels", cikti=str(cikti), min_sure=5, max_sure=30)

            def sahte(url, ek_basliklar=None, azami_bayt=0):
                return {"videos": [{"id": 42, "width": 1920, "height": 1080, "duration": 12.0,
                                    "url": "https://pexels.com/video/42",
                                    "video_files": [{"file_type": "video/mp4", "width": 1920, "url": "https://pexels.com/v.mp4"}]}]}

            with mock.patch.object(vt, "json_istek", sahte), contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_ara(args)
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            veri = json.loads(cikti.read_text(encoding="utf-8"))
            self.assertEqual(veri["sonuclar"][0]["kimlik"], "42")

    def test_toplu_ara_plan_ve_sinir(self):
        os.environ["PEXELS_API_KEY"] = "test"
        with tempfile.TemporaryDirectory() as td:
            plan = Path(td) / "plan.json"
            cikti = Path(td) / "arama.json"
            plan.write_text(json.dumps({"kalemler": [{"konu": "ofis", "kaynak": "pexels"}]}), encoding="utf-8")

            def sahte(url, ek_basliklar=None, azami_bayt=0):
                return {"videos": [{"id": 5, "width": 1920, "height": 1080, "duration": 9.0, "url": "https://pexels.com/video/5",
                                    "video_files": [{"file_type": "video/mp4", "width": 1920, "url": "https://pexels.com/v.mp4"}]}]}

            with mock.patch.object(vt, "json_istek", sahte), contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_toplu_ara(argparse_namespace(plan=str(plan), cikti=str(cikti)))
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            veri = json.loads(cikti.read_text(encoding="utf-8"))
            self.assertEqual(veri["sonuclar"][0]["plan_indeksi"], 0)
            self.assertEqual(veri["sonuclar"][0]["plan_konu"], "ofis")

            plan_cok = Path(td) / "cok.json"
            plan_cok.write_text(json.dumps([{"konu": f"k{i}"} for i in range(9)]), encoding="utf-8")
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_toplu_ara(argparse_namespace(plan=str(plan_cok), cikti=str(cikti)))
            self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)

            plan_bozuk = Path(td) / "bozuk.json"
            plan_bozuk.write_text("{bozuk", encoding="utf-8")
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_toplu_ara(argparse_namespace(plan=str(plan_bozuk), cikti=str(cikti)))
            self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)

    def test_onizle_bozuk_sayi_ve_kacis(self):
        with tempfile.TemporaryDirectory() as td:
            girdi = Path(td) / "arama.json"
            cikti = Path(td) / "onizle.html"
            girdi.write_text(json.dumps({"sonuclar": [{
                "kaynak": "x", "kimlik": "1", "genislik": "<img src=x onerror=alert(1)>",
                "yukseklik": 1, "sure": "abc", "fps": "<b>", "lisans_sinifi": "x", "baslik": "b",
                "poster_url": "https://a/b' onerror='x",
            }]}), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_onizle(argparse_namespace(dosya=str(girdi), cikti=str(cikti)))
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            html = cikti.read_text(encoding="utf-8")
            self.assertNotIn("<img src=x onerror", html)
            self.assertNotIn("<b>", html)
            self.assertIn("0.0s", html)
            self.assertNotIn("onerror='x", html)


class TestFfmpegKapilari(unittest.TestCase):
    def test_esik_kontrolu(self):
        vt._esik_kontrolu(1920, 1080)
        vt._esik_kontrolu(1080, 1920)
        vt._esik_kontrolu(3840, 2160)
        vt._esik_kontrolu(0, 0)
        for g, y in ((640, 480), (1280, 720)):
            with self.subTest(g=g, y=y):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt._esik_kontrolu(g, y)
                self.assertEqual(ctx.exception.kod, vt.CIKIS_KODEK)

    def test_ffmpeg_yoksa_varyant_uretmez(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            ham = klasor / "k.mp4"
            ham.write_bytes(b"x")
            with mock.patch.object(vt, "ffmpeg_var", lambda: False):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt._varyantlari_kodla(ham, klasor, "ad", {
                        "bicimler": ["mp4", "webm"], "cozunurlukler": [640],
                        "kaynak_genislik": 640, "kaynak_yukseklik": 480, "sure": 1.0, "sessiz": True,
                    })
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)
            self.assertEqual(list(klasor.glob("ad-*")), [])

    def test_arac_on_kontrolu_ag_oncesi(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            manifest = vt.bos_manifest()
            manifest["kayitlar"] = [{
                "kaynak": "pexels", "kimlik": "1", "ad": "a", "lisans_adi": "Pexels License",
                "lisans_sinifi": vt.LISANS_SERBEST_TICARI, "sayfa_url": "https://pexels.com/video/1",
                "indirme_url": URL_ORNEK,
            }]
            vt.manifest_yaz(klasor, manifest)
            cagri = {"sayi": 0}

            def sahte_ikili(*a, **k):
                cagri["sayi"] += 1
                return b""

            args = argparse_namespace(kaynak="pexels", id="1", ad="a", klasor=str(klasor), arama=str(Path(td) / "yok.json"))
            with mock.patch.object(vt, "ffmpeg_var", lambda: False), mock.patch.object(vt, "ffprobe_var", lambda: True), \
                    mock.patch.object(vt, "ikili_istek", sahte_ikili):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_indir(args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)
            self.assertEqual(cagri["sayi"], 0)

            kaydet_args = argparse_namespace(dosya=str(Path(td) / "yok.mp4"), sayfa_url=SAYFA_ORNEK,
                                             lisans="Pexels License", max_boyut_mb=1)
            with mock.patch.object(vt, "ffmpeg_var", lambda: False), mock.patch.object(vt, "ffprobe_var", lambda: True):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_kaydet(kaydet_args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)


class TestLisansKapilari(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_lisans_ve_dvids_kapilari(self):
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._lisans_kapilari("Tüm hakları saklıdır, izinsiz kullanılamaz", vt.LISANS_SERBEST_TICARI, True, "", False)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._lisans_kapilari("CC0", vt.LISANS_KOSULLU, True, "", False)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._lisans_kapilari("Mixkit Stock Video Free License", vt.LISANS_SERBEST_TICARI, True,
                                "https://mixkit.co/free-stock-video/x/?license=videoRestricted", False)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._lisans_kapilari("DVIDS / DoW Public Domain", vt.LISANS_KAMU_MALI, True, "", False)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)
        vt._lisans_kapilari("DVIDS / DoW Public Domain", vt.LISANS_KAMU_MALI, True, "", True)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt._lisans_kapilari("Pexels License", vt.LISANS_SERBEST_TICARI, False, "", False)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)
        vt._lisans_kapilari("CC0", vt.LISANS_KAMU_MALI, False, "", False)

    def test_kaydet_kaynak_ve_lisans_kapilari(self):
        temel = dict(dosya="yok.mp4", sayfa_url="", lisans="Pexels License", lisans_sinifi=vt.LISANS_SERBEST_TICARI)
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt.cmd_kaydet(argparse_namespace(**temel))
        self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)

        durumlar = [
            dict(temel, sayfa_url="https://www.youtube.com/watch?v=abc", lisans="CC0", lisans_sinifi=vt.LISANS_KAMU_MALI),
            dict(temel, sayfa_url=SAYFA_ORNEK, url="https://cdn.ornek.org/a.m3u8", lisans="CC0", lisans_sinifi=vt.LISANS_KAMU_MALI),
            dict(temel, sayfa_url="https://mixkit.co/free-stock-video/x/?license=videoRestricted", lisans="Mixkit Stock Video Free License"),
            dict(temel, sayfa_url="https://www.dvidshub.net/video/d1", lisans="DVIDS / DoW Public Domain", lisans_sinifi=vt.LISANS_KAMU_MALI),
        ]
        for args_kwargs in durumlar:
            with self.subTest(sayfa=args_kwargs.get("sayfa_url")):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_kaydet(argparse_namespace(**args_kwargs))
                self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)


@unittest.skipIf(not FFMPEG or not FFPROBE, "ffmpeg/ffprobe bulunamadı; FFmpeg entegrasyon testleri atlanıyor")
class TestFfmpegEntegrasyon(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_sentetik_klip_isleme_ve_kisa_kare(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kaynak = _klip(klasor, "src.mp4", sure=0.8)
            g, y, s, fps = vt.video_olcu(kaynak)
            self.assertEqual((g, y, fps), (1920, 1080, 30))
            self.assertGreaterEqual(s, 0.6)

            kisa = _klip(klasor, "kisa.mp4", sure=0.35, boyut="640x480")
            poster, denetim = vt._denetim_uret(kisa, klasor, "kisa", 0.35)
            self.assertTrue(poster.is_file())
            self.assertTrue(denetim.is_file())
            self.assertEqual(list(klasor.glob("kisa-kare*")), [])
            sn = vt.denetim_saniyeleri(kisa, 0.35)
            self.assertTrue(sn)
            self.assertTrue(all(0 <= x < 0.35 for x in sn))

            kare = klasor / "tek.webp"
            vt.kare_cikar(kaynak, 0.2, kare)
            self.assertTrue(kare.is_file())
            self.assertEqual(vt.video_olcu(kare)[0], vt.DENETIM_KARE_GENISLIK)
            grid = klasor / "grid.webp"
            vt.temas_sayfasi_olustur([(0.1, kare), (0.2, kare), (0.3, kare)], grid)
            self.assertTrue(grid.is_file())
            self.assertEqual(vt.video_olcu(grid)[0], 2 * vt.DENETIM_KARE_GENISLIK)

    def test_kirpma_sonrasi_denetim_dogru_segmentten(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kaynak = klasor / "renk.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                 "-f", "lavfi", "-i", "color=c=black:s=640x480:d=3:r=30",
                 "-f", "lavfi", "-i", "color=c=red:s=640x480:d=3:r=30",
                 "-filter_complex", "concat=n=2:v=1", "-c:v", "libx264", "-preset", "ultrafast",
                 "-pix_fmt", "yuv420p", str(kaynak)],
                capture_output=True, check=True, timeout=120,
            )
            self.assertLess(_kare_rgb(kaynak, 0.5)[0], 30)
            self.assertGreater(_kare_rgb(kaynak, 3.5)[0], 200)
            dosyalar = vt._varyantlari_kodla(kaynak, klasor, "clip", {
                "bicimler": ["mp4"], "cozunurlukler": [480], "kaynak_genislik": 640,
                "kaynak_yukseklik": 480, "sure": 6.0, "baslangic": 3.0, "sure_kirp": 3.0, "sessiz": True,
            })
            self.assertEqual(dosyalar[0]["yol"], "clip-480.mp4")
            teslim = klasor / dosyalar[0]["yol"]
            poster, denetim = vt._denetim_uret(teslim, klasor, "clip", dosyalar[0]["sure"])
            self.assertTrue(poster.is_file() and denetim.is_file())
            r, g, b = _kare_rgb(poster, 0.0)
            self.assertGreater(r, 200)
            self.assertLess(g, 80)

    def test_varyant_adlandirma_ve_tekrar(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kaynak = _klip(klasor, "k.mp4", sure=0.4, boyut="640x480")
            dosyalar = vt._varyantlari_kodla(kaynak, klasor, "k", {
                "bicimler": ["mp4"], "cozunurlukler": [1280, 1920], "kaynak_genislik": 640,
                "kaynak_yukseklik": 480, "sure": 0.4, "sessiz": True,
            })
            self.assertEqual([d["yol"] for d in dosyalar], ["k-640.mp4"])
            self.assertEqual((dosyalar[0]["genislik"], dosyalar[0]["yukseklik"]), (640, 480))

    def test_kaydet_tam_akis_onay_denetle(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            kaynak = _klip(Path(td), "kaynak.mp4", sure=0.6)
            args = argparse_namespace(
                dosya=str(kaynak), sayfa_url="https://ornek.org/sayfa", varlik_url="https://ornek.org/v.mp4",
                lisans="CC0", lisans_sinifi=vt.LISANS_KAMU_MALI,
                lisans_url="https://creativecommons.org/publicdomain/zero/1.0/",
                ad="Güneş Işığı", yontem="tarayici", klasor=str(klasor),
            )
            with contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_kaydet(args)
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            manifest, _ = vt.manifest_oku(klasor)
            self.assertEqual(len(manifest["kayitlar"]), 1)
            k = manifest["kayitlar"][0]
            self.assertEqual(k["kaynak"], "tarayici")
            self.assertEqual(k["ad"], "gunes-isigi")
            self.assertEqual(k["lisans_url"], "https://creativecommons.org/publicdomain/zero/1.0/")
            self.assertEqual(k["sayfa_url"], "https://ornek.org/sayfa")
            self.assertEqual(k["kaynak_olcu"], {"genislik": 1920, "yukseklik": 1080})
            self.assertEqual(k["ticari_degerlendirme"]["durum"], vt.TICARI_MANUEL)
            self.assertTrue(k["sessiz"])
            self.assertEqual(k["dosyalar"][0]["yol"], "gunes-isigi-1920.mp4")
            self.assertTrue((klasor / k["dosyalar"][0]["yol"]).is_file())
            self.assertTrue((klasor / k["poster"]).is_file())
            self.assertTrue((klasor / k["denetim"]).is_file())
            self.assertEqual(len(k["poster_sha256"]), 64)
            self.assertEqual(len(k["denetim_sha256"]), 64)
            self.assertEqual(list(klasor.glob("*-kare*")), [])

            with contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_onayla(argparse_namespace(
                    id=k["kimlik"], ad=None, kaynak=k["kaynak"], karar="uygun",
                    onaylayan="Denetçi", not_metni="temiz", klasor=str(klasor),
                ))
                self.assertEqual(rc, vt.CIKIS_BASARILI)
                rc = vt.cmd_denetle(argparse_namespace(klasor=str(klasor)))
                self.assertEqual(rc, vt.CIKIS_BASARILI)
            manifest2, _ = vt.manifest_oku(klasor)
            k2 = manifest2["kayitlar"][0]
            self.assertEqual(k2["ticari_durum"], vt.ONAYLANDI)
            self.assertEqual(k2["ticari_degerlendirme"]["durum"], vt.TICARI_UYGUN)

            video_yolu = klasor / k2["dosyalar"][0]["yol"]
            with video_yolu.open("ab") as akis:
                akis.write(b"bozuldu")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = vt.cmd_denetle(argparse_namespace(klasor=str(klasor)))
            self.assertEqual(rc, vt.CIKIS_TICARI)
            manifest3, _ = vt.manifest_oku(klasor)
            self.assertEqual(manifest3["kayitlar"][0]["ticari_durum"], vt.ONAY_BEKLIYOR)

    def test_kaydet_icerik_dogrulama_ve_boyut(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            html = Path(td) / "sahte.mp4"
            html.write_bytes(b"<html>not a video</html>" * 5)
            args = argparse_namespace(
                dosya=str(html), sayfa_url=SAYFA_ORNEK, lisans="CC0",
                lisans_sinifi=vt.LISANS_KAMU_MALI, klasor=str(klasor),
            )
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_kaydet(args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_KODEK)

            html_buyuk = Path(td) / "buyuk.mp4"
            html_buyuk.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0" * (1024 * 1024 + 10))
            args2 = argparse_namespace(
                dosya=str(html_buyuk), sayfa_url=SAYFA_ORNEK, lisans="CC0",
                lisans_sinifi=vt.LISANS_KAMU_MALI, max_boyut_mb=1, klasor=str(klasor),
            )
            with self.assertRaises(vt.AracHatasi) as ctx2:
                vt.cmd_kaydet(args2)
            self.assertEqual(ctx2.exception.kod, vt.CIKIS_DOGRULAMA)

    def test_sesli_kamu_mali_onay_akisi(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            sesli = _klip(Path(td), "sesli.mp4", sure=0.6, ses=True)
            args = argparse_namespace(
                dosya=str(sesli), sayfa_url=SAYFA_ORNEK, lisans="CC0", lisans_sinifi=vt.LISANS_KAMU_MALI,
                ad="sesli-video", sesli=True, klasor=str(klasor),
            )
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vt.cmd_kaydet(args), vt.CIKIS_BASARILI)
            manifest, _ = vt.manifest_oku(klasor)
            k = manifest["kayitlar"][0]
            self.assertFalse(k["sessiz"])
            self.assertEqual(k["sesli_onay"], False)

            onay_args = argparse_namespace(id=k["kimlik"], ad=None, kaynak=k["kaynak"], karar="uygun",
                                           onaylayan="T", not_metni="", klasor=str(klasor))
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_onayla(onay_args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

            onay_args.sesli_onay = True
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vt.cmd_onayla(onay_args), vt.CIKIS_BASARILI)
                self.assertEqual(vt.cmd_denetle(argparse_namespace(klasor=str(klasor))), vt.CIKIS_BASARILI)
            manifest2, _ = vt.manifest_oku(klasor)
            self.assertTrue(manifest2["kayitlar"][0]["sesli_onay"])
            self.assertEqual(manifest2["kayitlar"][0]["ticari_onay"].get("sesli_onay"), True)

            serbest = argparse_namespace(
                dosya=str(sesli), sayfa_url=SAYFA_ORNEK, lisans="Pexels License",
                lisans_sinifi=vt.LISANS_SERBEST_TICARI, sesli=True, klasor=str(Path(td) / "v2"),
            )
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_kaydet(serbest)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

    def test_indir_akisi(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            klibi = _klip(Path(td), "kaynak.mp4", sure=0.6)
            govde = klibi.read_bytes()
            arama = Path(td) / "arama.json"
            aday = {
                "kaynak": "pexels", "kimlik": "42", "baslik": "Office", "genislik": 1920, "yukseklik": 1080,
                "sure": 0.6, "fps": 30, "lisans_adi": "Pexels License", "lisans_sinifi": vt.LISANS_SERBEST_TICARI,
                "lisans_url": "https://www.pexels.com/license/", "sayfa_url": "https://www.pexels.com/video/42/",
                "indirme_url": URL_ORNEK, "poster_url": "", "risk_metni": "Office",
                "ek": {"fotografci": {"ad": "Ali", "profil": "https://pexels.com/@ali"}},
            }
            arama.write_text(json.dumps({"sonuclar": [aday]}), encoding="utf-8")
            args = argparse_namespace(
                kaynak="pexels", id="42", ad="ofis", sure_kirp="0,0.4", cozunurlukler="1280",
                format="mp4", arama=str(arama), klasor=str(klasor),
            )
            with mock.patch.object(vt, "ikili_istek", lambda *a, **k: govde), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vt.cmd_indir(args), vt.CIKIS_BASARILI)
            manifest, _ = vt.manifest_oku(klasor)
            k = manifest["kayitlar"][0]
            self.assertEqual(k["ad"], "ofis")
            self.assertEqual(k["lisans_url"], "https://www.pexels.com/license/")
            self.assertEqual(k["fotografci"]["ad"], "Ali")
            self.assertEqual(k["dosyalar"][0]["yol"], "ofis-1280.mp4")
            self.assertEqual(k["dosyalar"][0]["genislik"], 1280)
            self.assertEqual(k["kaynak_olcu"], {"genislik": 1920, "yukseklik": 1080})
            self.assertEqual(k["ticari_degerlendirme"]["durum"], vt.TICARI_MANUEL)
            self.assertTrue((klasor / k["poster"]).is_file())
            self.assertTrue((klasor / k["denetim"]).is_file())
            self.assertAlmostEqual(k["sure"], 0.4, delta=0.15)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vt.cmd_onayla(argparse_namespace(
                    id="42", ad=None, kaynak="pexels", karar="uygun", onaylayan="T", not_metni="", klasor=str(klasor),
                )), vt.CIKIS_BASARILI)
                self.assertEqual(vt.cmd_denetle(argparse_namespace(klasor=str(klasor))), vt.CIKIS_BASARILI)


class TestOnayVeDenetleKapilari(unittest.TestCase):
    def setUp(self):
        _ortam_temizle(self)

    def test_kayit_sorunlari_ve_denetle(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            with mock.patch.object(vt, "_ses_akisi_var", return_value=False):
                kayit = _onayli_kayit(klasor)
                self.assertEqual(vt._kayit_sorunlari(kayit, klasor), [])

                eksik_sha = json.loads(json.dumps(kayit))
                del eksik_sha["dosyalar"][0]["sha256"]
                self.assertIn("sha256 eksik", " ".join(vt._kayit_sorunlari(eksik_sha, klasor)))

                kotu_poster = json.loads(json.dumps(kayit))
                kotu_poster["poster_sha256"] = "0" * 64
                self.assertIn("poster sha256 uyuşmuyor", " ".join(vt._kayit_sorunlari(kotu_poster, klasor)))

                riskli = json.loads(json.dumps(kayit))
                riskli["ticari_degerlendirme"]["riskler"] = ["insan"]
                self.assertIn("risk işaretli", " ".join(vt._kayit_sorunlari(riskli, klasor)))

                engelli = json.loads(json.dumps(kayit))
                engelli["ticari_degerlendirme"]["durum"] = vt.TICARI_ENGELLI
                self.assertIn("engelli", " ".join(vt._kayit_sorunlari(engelli, klasor)))

                reddedilmis = json.loads(json.dumps(kayit))
                reddedilmis["ticari_durum"] = vt.REDDEDILDI
                self.assertEqual(vt._kayit_sorunlari(reddedilmis, klasor), [])

                vt.manifest_yaz(klasor, {"surum": 2, "olusturma": vt.simdi_iso(), "kayitlar": [kayit]})
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(vt.cmd_denetle(argparse_namespace(klasor=str(klasor))), vt.CIKIS_BASARILI)

                eksik_sha["ticari_durum"] = vt.ONAYLANDI
                vt.manifest_yaz(klasor, {"surum": 2, "olusturma": vt.simdi_iso(), "kayitlar": [eksik_sha]})
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(vt.cmd_denetle(argparse_namespace(klasor=str(klasor))), vt.CIKIS_TICARI)

    def test_denetle_ffprobe_yoksa_hata_6(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kayit = _onayli_kayit(klasor)
            vt.manifest_yaz(klasor, {"surum": 2, "olusturma": vt.simdi_iso(), "kayitlar": [kayit]})
            with mock.patch.object(vt, "ffprobe_var", lambda: False):
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt.cmd_denetle(argparse_namespace(klasor=str(klasor)))
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)

    def test_onayla_risk_ve_coklu_kimlik(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            a = _onayli_kayit(klasor, "a")
            b = _onayli_kayit(klasor, "b")
            b["kaynak"] = "nasa"
            b["kimlik"] = "a"
            a["ticari_durum"] = vt.ONAY_BEKLIYOR
            b["ticari_durum"] = vt.ONAY_BEKLIYOR
            a["ticari_degerlendirme"]["durum"] = vt.TICARI_MANUEL
            b["ticari_degerlendirme"]["durum"] = vt.TICARI_MANUEL
            vt.manifest_yaz(klasor, {"surum": 2, "olusturma": vt.simdi_iso(), "kayitlar": [a, b]})
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_onayla(argparse_namespace(kaynak=None, id="a", karar="uygun", onaylayan="T", klasor=str(klasor)))
            self.assertEqual(ctx.exception.kod, vt.CIKIS_KULLANIM)

            with contextlib.redirect_stdout(io.StringIO()):
                vt.cmd_onayla(argparse_namespace(kaynak="nasa", id="a", karar="uygun", onaylayan="T", klasor=str(klasor)))
            manifest, _ = vt.manifest_oku(klasor)
            self.assertEqual(vt.kayit_bul(manifest, "nasa", "a")["ticari_durum"], vt.ONAYLANDI)
            self.assertEqual(vt.kayit_bul(manifest, "pexels", "a")["ticari_durum"], vt.ONAY_BEKLIYOR)

            risk_args = argparse_namespace(kaynak="pexels", id="a", karar="uygun", onaylayan="T",
                                           risk=["insan"], klasor=str(klasor))
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_onayla(risk_args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

            risk_args.karar = "uygun-degil"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vt.cmd_onayla(risk_args), vt.CIKIS_BASARILI)
            manifest2, _ = vt.manifest_oku(klasor)
            red = vt.kayit_bul(manifest2, "pexels", "a")
            self.assertEqual(red["ticari_durum"], vt.REDDEDILDI)
            self.assertEqual(red["ticari_degerlendirme"]["durum"], vt.TICARI_ENGELLI)
            self.assertEqual(red["ticari_degerlendirme"]["riskler"], ["insan"])

    def test_manifest_kilit_yasam_dongusu_ve_yol_cozme(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td) / "videos"
            klasor.mkdir()
            eski = _onayli_kayit(klasor, "eski")
            eski_dosya = klasor / eski["dosyalar"][0]["yol"]
            yeni = _onayli_kayit(klasor, "yeni")
            with mock.patch.object(vt, "_ses_akisi_var", return_value=False):
                baska = Path(td) / "baska"
                baska.mkdir()
                eski_cwd = Path.cwd()
                os.chdir(baska)
                try:
                    self.assertEqual(vt._kayit_sorunlari(eski, klasor), [])
                finally:
                    os.chdir(eski_cwd)
                self.assertEqual(vt._kayit_sorunlari(eski, klasor), [])
            vt._eski_dosyalari_temizle(klasor, eski, yeni)
            self.assertFalse(eski_dosya.exists())
            self.assertTrue((klasor / yeni["poster"]).is_file())

            manifest = vt.bos_manifest()
            vt.kayit_ekle(manifest, eski)
            korunmus = dict(eski)
            korunmus["dosyalar"] = yeni["dosyalar"]
            korunmus["poster"] = yeni["poster"]
            korunmus["denetim"] = yeni["denetim"]
            korunmus["ticari_onay"] = dict(eski["ticari_onay"])
            korunmus["ticari_durum"] = vt.ONAYLANDI
            korunmus["ticari_degerlendirme"] = dict(eski["ticari_degerlendirme"])
            vt.kayit_ekle(manifest, korunmus)
            self.assertEqual(vt.kayit_bul(manifest, "pexels", "eski")["ticari_durum"], vt.ONAYLANDI)

            degisen = dict(korunmus)
            degisen["icerik_sha256"] = "b" * 64
            degisen["ticari_durum"] = vt.ONAY_BEKLIYOR
            vt.kayit_ekle(manifest, degisen)
            self.assertEqual(vt.kayit_bul(manifest, "pexels", "eski")["ticari_durum"], vt.ONAY_BEKLIYOR)

            bozuk = klasor / vt.MANIFEST_ADI
            bozuk.write_text("{bozuk", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()) as hata_tamponu:
                m = vt.manifest_yukle(klasor)
            self.assertIn("Uyarı", hata_tamponu.getvalue())
            self.assertEqual(m["kayitlar"], [])
            self.assertTrue(list(klasor.glob("credits.json.bozuk-*")))

            with vt.manifest_kilidi(klasor):
                pass
            self.assertFalse((klasor / "credits.json.kilidi").exists())


if __name__ == "__main__":
    unittest.main()
