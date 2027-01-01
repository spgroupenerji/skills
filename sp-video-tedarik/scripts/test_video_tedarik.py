#!/usr/bin/env python3
"""sp-video-tedarik — ağsız ve anahtarsız çevrimdışı testler.

Mock API yanıtları + (ffmpeg varsa) sentetik FFmpeg test klibi ile
lisans filtresi, credits.json şeması ve denetle kapısını sınar.
Tüm testler OK dönmeden değişiklik yayınlanmaz.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# video_tedarik.py'yi import et
sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_tedarik as vt  # noqa: E402

FFMPEG = vt.ffmpeg_var()


def _dummy_response(payladaki: dict) -> None:
    """json_istek ve ikili_istek'i mock'layan yardımcı."""

    def json_istek(url, ek_basliklar=None, azami_bayt=vt.AZAMI_JSON_BAYT):  # noqa: ARG001
        return payladaki

    def ikili_istek(url, ek_basliklar=None, azami_bayt=vt.AZAMI_VIDEO_BAYT):  # noqa: ARG001
        return b"FAKE-VIDEO-BYTES"

    eski = (vt.json_istek, vt.ikili_istek)
    vt.json_istek = json_istek
    vt.ikili_istek = ikili_istek
    return eski


def _dokun(klasor: Path, *adlar: str) -> list[Path]:
    yollar = [klasor / ad for ad in adlar]
    for yol in yollar:
        yol.write_bytes(b"x")
    return yollar


class TestSabitlerVeKomutlar(unittest.TestCase):
    def test_kaynaklar_cikis_0(self):
        rc = vt.cmd_kaynaklar(argparse_namespace())
        self.assertEqual(rc, vt.CIKIS_BASARILI)

    def test_manifest_okunur_bos_klasor(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, uyari = vt.manifest_oku(Path(td))
            self.assertEqual(manifest["surum"], vt.MANIFEST_SURUM)
            self.assertEqual(manifest["kayitlar"], [])
            self.assertIsNone(uyari)


PEXELS_PAYLADAKI = {
    "videos": [
        {
            "id": 42,
            "width": 1920,
            "height": 1080,
            "duration": 12.0,
            "url": "https://pexels.com/video/42",
            "image": "https://pexels.com/poster.jpg",
            "video_files": [
                {"file_type": "video/mp4", "width": 1920, "height": 1080, "url": "https://pexels.com/v.mp4"}
            ],
        }
    ]
}


class _PexelsMock(unittest.TestCase):
    def setUp(self):
        os.environ["PEXELS_API_KEY"] = "test-anahtar"
        eski_json, eski_ikili = _dummy_response(PEXELS_PAYLADAKI)
        self.addCleanup(setattr, vt, "json_istek", eski_json)
        self.addCleanup(setattr, vt, "ikili_istek", eski_ikili)


class TestKaynakAdaptorleri(_PexelsMock):

    def test_pexels_ara_serbest_ticari(self):
        sonuclar = vt.kaynaktan_ara("pexels", "ofis", 2, yon="landscape", min_genislik=1920)
        self.assertEqual(len(sonuclar), 1)
        s = sonuclar[0]
        self.assertEqual(s["kaynak"], "pexels")
        self.assertEqual(s["lisans_sinifi"], vt.LISANS_SERBEST_TICARI)
        self.assertEqual(s["genislik"], 1920)
        self.assertTrue(s["indirme_url"].endswith(".mp4"))

    def test_auto_ara_iki_kaynak(self):
        sonuclar = vt.auto_ara("doga", 4, "doga-cevre", min_genislik=1920)
        self.assertGreaterEqual(len(sonuclar), 1)
        for s in sonuclar:
            self.assertIn(s["lisans_sinifi"], (vt.LISANS_KAMU_MALI, vt.LISANS_SERBEST_TICARI))


class TestLisansFiltresi(unittest.TestCase):
    def test_sinif_sabitleri_farkli(self):
        self.assertEqual(vt.LISANS_KOSULLU, "kosullu")
        self.assertNotEqual(vt.LISANS_KOSULLU, vt.LISANS_SERBEST_TICARI)
        self.assertNotEqual(vt.LISANS_KOSULLU, vt.LISANS_KAMU_MALI)


class TestCreditsJsonSchema(unittest.TestCase):
    def test_kredi_kaydi_schema_alanlari(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            manifest, _ = vt.manifest_oku(klasor)
            kayit = {
                "kaynak": "pexels",
                "kimlik": "123",
                "ad": "test-video",
                "baslik": "Test video",
                "lisans": "Pexels License",
                "lisans_sinifi": vt.LISANS_SERBEST_TICARI,
                "lisans_url": "",
                "sayfa_url": "https://pexels.com/video/123",
                "varlik_url": "https://pexels.com/v.mp4",
                "fotografci": {"ad": "", "profil": ""},
                "dosyalar": [{"yol": "videos/test-video-1920.mp4", "genislik": 1920, "yukseklik": 1080, "bayt": 1000, "bicim": "mp4"}],
                "atif_html": "",
                "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": "denetim bekliyor"},
                "ticari_durum": vt.ONAY_BEKLIYOR,
                "ticari_onay": {},
                "kayit_zamani": vt.simdi_iso(),
                "poster": "",
                "denetim": "",
                "sure": 10.0,
                "fps": 30,
                "genislik": 1920,
                "yukseklik": 1080,
                "sessiz": True,
                "buyutuldu": False,
            }
            vt.kayit_ekle(manifest, kayit)
            vt.manifest_yaz(klasor, manifest)

            manifest2, _ = vt.manifest_oku(klasor)
            self.assertEqual(len(manifest2["kayitlar"]), 1)
            k2 = manifest2["kayitlar"][0]
            for alan in ("kaynak", "kimlik", "ad", "lisans_sinifi", "ticari_durum", "dosyalar", "kayit_zamani"):
                self.assertIn(alan, k2)
            self.assertEqual(k2["ticari_durum"], vt.ONAY_BEKLIYOR)
            self.assertTrue(k2["sessiz"])


class TestOnayVeDenetle(unittest.TestCase):
    def test_onayla_uygun_ve_denetle(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            video, poster, denetim = _dokun(klasor, "nasa-orbit-1920.mp4", "nasa-orbit-poster.webp", "nasa-orbit-denetim.webp")
            manifest, _ = vt.manifest_oku(klasor)
            kayit = {
                "kaynak": "nasa",
                "kimlik": "nasa-1",
                "ad": "nasa-orbit",
                "baslik": "NASA orbit",
                "lisans": "NASA PD",
                "lisans_sinifi": vt.LISANS_KAMU_MALI,
                "lisans_url": "",
                "sayfa_url": "https://nasa.gov/1",
                "varlik_url": "https://nasa.gov/v.mp4",
                "fotografci": {"ad": "", "profil": ""},
                "dosyalar": [{"yol": str(video), "genislik": 1920, "yukseklik": 1080, "bayt": 1000, "bicim": "mp4"}],
                "atif_html": "",
                "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": ""},
                "ticari_durum": vt.ONAY_BEKLIYOR,
                "ticari_onay": {},
                "kayit_zamani": vt.simdi_iso(),
                "poster": str(poster),
                "denetim": str(denetim),
                "sure": 12.0,
                "fps": 30,
                "genislik": 1920,
                "yukseklik": 1080,
                "sessiz": True,
                "buyutuldu": False,
            }
            vt.kayit_ekle(manifest, kayit)
            vt.manifest_yaz(klasor, manifest)

            # onayla
            args = argparse_namespace(id="nasa-1", ad=None, karar="uygun", onaylayan="Test Denetçisi", not_metni="hibrit kareler temiz", klasor=str(klasor))
            rc = vt.cmd_onayla(args)
            self.assertEqual(rc, vt.CIKIS_BASARILI)

            manifest2, _ = vt.manifest_oku(klasor)
            k2 = vt.kayit_bul(manifest2, "nasa", "nasa-1")
            self.assertEqual(k2["ticari_durum"], "onaylandi")
            self.assertEqual(k2["ticari_onay"]["karar"], "uygun")
            self.assertEqual(k2["ticari_onay"]["onaylayan"], "Test Denetçisi")
            self.assertEqual(vt._kayit_sorunlari(k2), [])

            # denetle -> onaysız kayıt kalmamalı
            args2 = argparse_namespace(klasor=str(klasor))
            rc2 = vt.cmd_denetle(args2)
            self.assertEqual(rc2, vt.CIKIS_BASARILI)

    def test_onayla_kayit_bulunamadi(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            args = argparse_namespace(id="yok", ad=None, karar="uygun", onaylayan="X", not_metni="", klasor=str(klasor))
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_onayla(args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_BULUNAMADI)


class TestAramaAkisi(_PexelsMock):

    def test_ara_json_yazar_ve_sure_araligi(self):
        with tempfile.TemporaryDirectory() as td:
            cikti = Path(td) / "arama.json"
            args = argparse_namespace(konu="ofis", kaynak="pexels", cikti=str(cikti), min_sure=5, max_sure=30)
            rc = vt.cmd_ara(args)
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            self.assertTrue(cikti.is_file())
            veri = json.loads(cikti.read_text(encoding="utf-8"))
            self.assertEqual(veri["sonuclar"][0]["kimlik"], "42")
        self.assertEqual(vt._sure_araligi("0,15"), (0.0, 15.0))
        self.assertEqual(vt._sure_araligi("15"), (0.0, 15.0))


class TestHttpVeFfmpegKapilari(unittest.TestCase):
    def test_govde_al_url_ve_referer_basligi(self):
        cagri = {}

        def sahte_istek(url, basliklar, azami_bayt):
            cagri.update(url=url, basliklar=basliklar, azami_bayt=azami_bayt)
            return b"VIDEO", {}

        eski = vt._istek
        vt._istek = sahte_istek
        try:
            veri = vt._govde_al("https://ornek.org/v.mp4", None, "https://sayfa.org/", 2)
        finally:
            vt._istek = eski
        self.assertEqual(veri, b"VIDEO")
        self.assertEqual(cagri["url"], "https://ornek.org/v.mp4")
        self.assertEqual(cagri["basliklar"]["Referer"], "https://sayfa.org/")
        self.assertEqual(cagri["azami_bayt"], 2 * 1024 * 1024)


    def test_ffmpeg_yoksa_varyant_uretmez(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            ham = klasor / "k.mp4"
            ham.write_bytes(b"x")
            eski = vt.ffmpeg_var
            vt.ffmpeg_var = lambda: False
            try:
                with self.assertRaises(vt.AracHatasi) as ctx:
                    vt._varyantlari_kodla(ham, klasor, "ad", {
                        "bicimler": ["mp4", "webm"], "cozunurlukler": [640],
                        "kaynak_genislik": 640, "sure": 1.0, "sessiz": True,
                    })
            finally:
                vt.ffmpeg_var = eski
            self.assertEqual(ctx.exception.kod, vt.CIKIS_DOGRULAMA)
            self.assertEqual(list(klasor.glob("ad-*")), [])


class TestDenetleVeOnizle(unittest.TestCase):
    def test_denetle_onay_bekleyen_ve_eksik_posteri_yakalar(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            poster, denetim = _dokun(klasor, "p.webp", "d.webp")
            bekleyen = {
                "kaynak": "nasa", "kimlik": "b1", "ad": "b", "ticari_durum": vt.ONAY_BEKLIYOR,
                "ticari_onay": {}, "poster": str(poster), "denetim": str(denetim),
                "sessiz": True, "dosyalar": [],
            }
            self.assertIn("ticari onay bekliyor", vt._kayit_sorunlari(bekleyen))
            onayli = dict(bekleyen, kimlik="a1", ad="a", ticari_durum=vt.ONAYLANDI, ticari_onay={"karar": "uygun"}, poster=str(klasor / "yok.webp"))
            self.assertIn("poster dosyası yok", " ".join(vt._kayit_sorunlari(onayli)))

    def test_onizle_sayisal_alanlari_kacirir(self):
        with tempfile.TemporaryDirectory() as td:
            girdi = Path(td) / "arama.json"
            cikti = Path(td) / "onizle.html"
            girdi.write_text(json.dumps({"sonuclar": [{
                "kaynak": "x", "kimlik": "1", "genislik": "<img src=x onerror=alert(1)>",
                "yukseklik": 1, "sure": "2", "fps": "<b>", "lisans_sinifi": "x", "baslik": "b",
            }]}), encoding="utf-8")
            rc = vt.cmd_onizle(argparse_namespace(dosya=str(girdi), cikti=str(cikti)))
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            html = cikti.read_text(encoding="utf-8")
            self.assertNotIn("<img src=x onerror", html)
            self.assertNotIn("<b>", html)


class TestYeniKapilar(unittest.TestCase):
    def test_ai_icerik_tespiti(self):
        self.assertTrue(vt.ai_icerik_mi("AI generated forest"))
        self.assertFalse(vt.ai_icerik_mi("ocean waves"))

    def test_flickr_ticari_anahtar_yoksa_kapali(self):
        os.environ.pop("FLICKR_COMMERCIAL_KEY", None)
        os.environ["FLICKR_API_KEY"] = "x"
        with self.assertRaises(vt.AracHatasi) as ctx:
            vt.kaynaktan_ara("flickr_cc0", "test", 2)
        self.assertEqual(ctx.exception.kod, vt.CIKIS_API)

    def test_dvids_feragatname_kapisi(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            manifest, _ = vt.manifest_oku(klasor)
            vt.kayit_ekle(manifest, {"kaynak": "dvids", "kimlik": "d1", "ad": "dvids-v", "indirme_url": "https://example.com/v.mp4", "sayfa_url": "https://www.dvidshub.net/video/d1", "lisans_adi": "DVIDS", "lisans_sinifi": vt.LISANS_KAMU_MALI})
            vt.manifest_yaz(klasor, manifest)
            args = argparse_namespace(kaynak="dvids", id="d1", ad=None, klasor=str(klasor))
            args.feragatname_kabul = False
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_indir(args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

    def test_kaydet_lisans_kapilari(self):
        durumlar = [
            {"sayfa_url": "https://mixkit.co/free-stock-video/x/", "lisans": "Stock Video Restricted License", "lisans_sinifi": vt.LISANS_SERBEST_TICARI},
            {"lisans": "CC0", "lisans_sinifi": vt.LISANS_KOSULLU},
        ]
        for ek in durumlar:
            args = argparse_namespace(url=None, dosya="yok.mp4", **ek)
            with self.assertRaises(vt.AracHatasi) as ctx:
                vt.cmd_kaydet(args)
            self.assertEqual(ctx.exception.kod, vt.CIKIS_TICARI)

    def test_denetle_sha256_uyusmazsa_onay_gecersiz(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            dosya, poster, denetim = _dokun(klasor, "v.mp4", "p.webp", "d.webp")
            kayit = {"kaynak": "pexels", "kimlik": "p1", "ad": "v", "poster": str(poster), "denetim": str(denetim), "sessiz": True, "ticari_durum": "onaylandi", "ticari_onay": {"karar": "uygun"},
                     "dosyalar": [{"yol": str(dosya), "sha256": "0" * 64}]}
            manifest = vt.bos_manifest()
            manifest["kayitlar"] = [kayit]
            vt.manifest_yaz(klasor, manifest)
            rc = vt.cmd_denetle(argparse_namespace(klasor=str(klasor)))
            self.assertEqual(rc, vt.CIKIS_BASARILI)
            manifest2, _ = vt.manifest_oku(klasor)
            self.assertEqual(manifest2["kayitlar"][0]["ticari_durum"], vt.ONAY_BEKLIYOR)


@unittest.skipIf(not FFMPEG, "ffmpeg bulunamadı; FFmpeg entegrasyon testi atlanıyor")
class TestFfmpegEntegrasyon(unittest.TestCase):
    def test_sentetik_klip_islenir(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kaynak = klasor / "testsrc.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=8:size=640x480:rate=30",
                 "-c:v", "libx264", "-t", "8", str(kaynak)],
                capture_output=True, check=True, timeout=120,
            )
            self.assertTrue(kaynak.is_file())
            g, y, s, fps = vt.video_olcu(kaynak)
            self.assertEqual(g, 640)
            self.assertEqual(y, 480)
            self.assertGreaterEqual(s, 7.0)
            self.assertEqual(fps, 30)

            cikti = klasor / "out.mp4"
            vt.sessi_ve_kodla(kaynak, cikti, {"crf": 24})
            self.assertTrue(cikti.is_file())
            g2, y2, s2, fps2 = vt.video_olcu(cikti)
            self.assertEqual(g2, 640)
            self.assertEqual(y2, 480)

            poster = klasor / "poster.webp"
            vt.poster_olustur(cikti, poster)
            self.assertTrue(poster.is_file())

            kare = klasor / "kare.webp"
            vt.kare_cikar(cikti, 2.0, kare)
            self.assertTrue(kare.is_file())

            denetim = klasor / "denetim.webp"
            vt.temas_sayfasi_olustur([(1.0, kare), (2.0, kare), (3.0, kare), (4.0, kare), (5.0, kare)], denetim)
            self.assertTrue(denetim.is_file())

    def test_gercek_ses_akisi_ve_sha256(self):
        with tempfile.TemporaryDirectory() as td:
            klasor = Path(td)
            kaynak = klasor / "sesli.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=30",
                 "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
                 "-c:v", "libx264", "-c:a", "aac", "-shortest", str(kaynak)],
                capture_output=True, check=True, timeout=120,
            )
            self.assertTrue(vt._ses_akisi_var(kaynak))
            cikti = klasor / "sessiz.mp4"
            vt.sessi_ve_kodla(kaynak, cikti)
            self.assertFalse(vt._ses_akisi_var(cikti))
            self.assertRegex(vt._dosya_sha256(cikti), r"^[0-9a-f]{64}$")
            sn = vt.denetim_saniyeleri(cikti, 3.0)
            self.assertIn(0.5, sn)
            self.assertLessEqual(len(sn), 12)


def argparse_namespace(**kwargs):
    defaults = {
        "konu": "test", "kaynak": "auto", "kategori": "genel", "adet": 2,
        "yon": None, "min_genislik": vt.VARSAYILAN_MIN_GENISLIK,
        "plan": None, "dosya": None,
        "id": None, "ad": None, "sure_kirp": None, "cozunurlukler": "1280,1920",
        "format": "mp4,webm", "sessiz": True, "klasor": "videos",
        "url": None, "sayfa_url": None, "lisans": None, "lisans_sinifi": vt.LISANS_SERBEST_TICARI,
        "yontem": "api", "karar": "uygun", "onaylayan": "Test", "not_metni": "",
        "ai_dahil": False, "max_boyut_mb": vt.AZAMI_BOYUT_MB, "feragatname_kabul": False,
        "sesli": False, "cikti": vt.ARAMA_ADI, "min_sure": None, "max_sure": None,
        "arama": vt.ARAMA_ADI, "referer": None, "varlik_url": None,
    }
    defaults.update(kwargs)
    return type("NS", (), defaults)()


if __name__ == "__main__":
    unittest.main()
