# Kaynak API Sözleşmesi

Doğrulama tarihi: 2026-11-08; resmî doküman + canlı API çağrıları. Kaynak sözleşmeleri değişebilir: yayın öncesi resmî belgeden yeniden doğrula, uygulamada `references/` ile `scripts/tedarik/kaynaklar/` aynı yayında güncellenir.
Araç ortak kuralları: yalnız HTTPS, açıklayıcı User-Agent (`sp-gorsel-tedarik/1.0 (SP GROUP; info@spgroupenerji.com)`), 3 deneme ve 1-2-4 sn geri çekilme, `Retry-After` desteği, JSON 2 MB / görsel 30 MB üst sınırı, görsel imza doğrulaması, atomik yazma. Test için taban URL `GORSEL_API_TABANI_<KAYNAK>` ile, kaynak CDN tabanı `GORSEL_CDN_TABANI_<KAYNAK>` ile ezilir.

## Ortam anahtarları

| Anahtar | Kaynak | Zorunlu mu |
| --- | --- | --- |
| `PEXELS_API_KEY` | Pexels | Evet |
| `PIXABAY_API_KEY` | Pixabay | Evet |
| `UNSPLASH_ACCESS_KEY` | Unsplash | Evet |
| `OPENVERSE_API_TOKEN` | Openverse | İsteğe bağlı |
| — | Openverse, Wikimedia | Anahtarsız |

Anahtarlar yalnız ortam değişkeni veya proje kökü `.env` üzerinden okunur; çıktıya/loga yazılmaz, API host'u dışına gönderilmez.

---

## Pexels

- Taban: `https://api.pexels.com`; arama `GET /v1/search`, ayrıntı `GET /v1/photos/{id}`.
- Kimlik: `Authorization: <PEXELS_API_KEY>` başlığı.
- Arama parametreleri: `query` (zorunlu), `orientation=landscape|portrait|square`, `size=large|medium|small`, `color`, `locale`, `page`, `per_page` (varsayılan 15, en fazla 80). Lisans/güvenli arama parametresi yok.
- Yanıt `photos[]`: `id`, `width`, `height`, `url`, `photographer`, `photographer_url`, `alt`, `src.original|large2x(1880)|large(940)|medium(640)|small(340)`.
- Hız: 200 istek/saat, 20.000 istek/ay; `X-Ratelimit-Limit/Remaining/Reset` başlıkları.
- Lisans/atıf: Pexels License; atıf gerekmez **ama API uygulamasında belirgin Pexels bağlantısı beklenir**; araç `atif_html` üretir.
- Yerel indirme: serbest. Görsel host: `images.pexels.com`.
- Doğrulandı: uçlar, parametreler, hız limiti, atıf metni (2026-11-08).

## Pixabay

- Taban: `https://pixabay.com`; arama `GET /api/`, ayrıntı `GET /api/?key=...&id={id}`.
- Kimlik: `key` sorgu parametresi.
- Arama parametreleri: `q`, `lang`, `image_type=photo`, `orientation=horizontal|vertical`, `min_width`, `min_height`, `safesearch=true` (varsayılan false — araç true gönderir), `order=popular|latest`, `page`, `per_page` 3-200.
- Yanıt `hits[]`: `id`, `pageURL`, `previewURL`, `webformatURL(640)`, `largeImageURL(1280)`, `fullHDURL(1920)`, `imageURL`, `imageWidth`, `imageHeight`, `user`, `tags`.
- Hız: 100 istek/60 sn; `X-RateLimit-*`. API yanıtlarının 24 saat önbelleklenmesi istenir; araç tek seferlik çalışır, toplu kazıma yapmaz.
- Lisans/atıf: Pixabay Content License; atıf gerekmez, API uygulamasında kaynak gösterimi beklenir; araç `pageURL` atfı üretir.
- Yerel indirme: serbest; **hotlink yasak** ("download them to your server first").
- Görsel host: `cdn.pixabay.com`.
- Doğrulandı: parametreler, hız limiti, hotlink yasağı, lisans sınırları.

## Unsplash

- Taban: `https://api.unsplash.com`; arama `GET /search/photos`, ayrıntı `GET /photos/{id}`, tetikleyici `links.download_location`.
- Kimlik: `Authorization: Client-ID <UNSPLASH_ACCESS_KEY>`.
- Arama parametreleri: `query`, `page`, `per_page` (varsayılan 10, en fazla 30), `order_by=relevant|latest`, `content_filter=low|high`, `orientation`, `color`, `lang`.
- Yanıt `results[]`: `id`, `width`, `height`, `color`, `alt_description`, `description`, `urls.raw|full|regular|small|thumb`, `links.html`, `links.download_location`, `user.name`, `user.username`, `user.links.html`.
- Dönüşüm: `urls.raw` + `w`, `q`, `fm=webp`, `fit=max`; `ixid` parametresi korunur.
- Hız: demo 50/saat, production 1.000/saat; `X-Ratelimit-*`.
- Lisans/atıf: Unsplash License ticari kullanıma izin verir, atıf istemez; **API Guidelines** hotlink + görünür atıf + UTM + indirme benzeri eylemde tetikleyici ister.
- Yerel indirme: API kuralı gereği varsayılan hotlink; yerel indirme yalnız `--yerel-kabul` ile. Tetikleyici çağrılmadan görsel indirilmez (çıkış 7).
- Premium/Unsplash+: standart lisans kapsamı dışı; `plus.unsplash.com` host'lu ve `premium`/`plus` işaretli adaylar dışlanır (alan adı resmî dokümanda belgeli değil; canlı yanıtla teyit edilmeli — **doğrulanmalı**).
- Görsel host: `images.unsplash.com`.
- Doğrulandı: arama parametreleri, per_page 30, hız limiti, API atıf/hotlink kuralı; premium bayrağı doğrulanmalı.

## Openverse

- Taban: `https://api.openverse.org/v1`; arama `GET /images/`, ayrıntı `GET /images/{id}/`.
- Kimlik: anahtarsız; `OPENVERSE_API_TOKEN` varsa `Authorization: Bearer`.
- Arama parametreleri: `q`, `page`, `page_size`, **`license=cc0,pdm`**, `aspect_ratio=wide|tall|square` (yönlendirme bu parametreyle yapılır; `orientation` kullanılmaz), `size`, `mature=false`, `extension`, `category`, `source`, `tags`. `license_type=commercial` şemada var ama canlı filtre etkisi doğrulanamadı; birincil filtre `license` parametresidir.
- Yanıt `results[]`: `id`, `title`, `url` (doğrudan dosya), `thumbnail`, `foreign_landing_url`, `creator`, `creator_url`, `license`, `license_version`, `license_url`, `attribution`, `source`, `provider`, `width`, `height`, `mature`.
- Hız: anonim varsayılan 5 istek/saat burst + 100 istek/gün (resmî repo varsayılanı); kayıtlı 100/dk + 10.000/gün — üretimde teyit **doğrulanmalı**.
- Lisans: her kayıtta `license` ∈ {cc0, pdm} ve `mature=false` doğrulanır; aksi aday atılır. CC0/PDM → atıf gerekmez.
- Yerel indirme: serbest. Görsel host: kayıt bazlı (https yeterli).
- Doğrulandı: uç, alanlar, license parametresi; kota ve license_type etkisi doğrulanmalı.

## Wikimedia Commons

- Taban: `https://commons.wikimedia.org`; uç `GET /w/api.php`.
- Arama: `action=query&generator=search&gsrsearch={q} filetype:bitmap&gsrnamespace=6&gsrlimit=N&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=W&iiextmetadatafilter=License|LicenseShortName|UsageTerms|AttributionRequired|LicenseUrl|Artist&format=json&formatversion=2`.
- Ayrıntı: `action=query&titles=File:{ad}&prop=imageinfo` (aynı `iiprop`).
- Kimlik: anahtarsız; **açıklayıcı User-Agent zorunlu**, istekler seri yapılır, paralel istek yok. Okuma için sert hız limiti yok ("be considerate").
- Yanıt `query.pages[]`: `pageid`, `title`, `imageinfo[0].url|descriptionurl|thumburl|width|height|mime`, `extmetadata`.
- Lisans tespiti: `extmetadata.License.value` ∈ {cc0, pd} (öncelikli); yedek `LicenseShortName` "CC0"/"Public domain". `Copyrighted` alanına güvenilmez. Aksi lisanslı dosya atılır.
- Yerel indirme: serbest (CC0/PD). Görsel host: `upload.wikimedia.org` (thumb CDN host'u dahil).
- Doğrulandı: alan adları, lisans kuralı, UA politikası; hız limiti yok.

---

## Tarayıcı yolu (API dışı)

API anahtarı olmayan veya konunun stokta bulunmadığı durumda `kaydet` komutu kullanılır. Bu bir API adaptörü değildir; `KAYNAKLAR` kaydına girmez ve `ara` içinde dönmez. Manifestte `kaynak: tarayici`, `kimlik: <sha256 kısaltması veya --id>` olarak yer alır; `sayfa_url`, `varlik_url`, `icerik_sha256`, `lisans`, `lisans_sinifi`, `lisans_url`, `yontem` (`tarayici`/`yerel`), `kaynak_olcu` ve `buyutuldu` alanlarını taşır. Lisans sınıfı yalnız `kamu-mali` veya `serbest-ticari` olabilir; `kosullu` ve ticari kısıtlı lisans metinleri reddedilir. Ayrıntılı tarayıcı akışı: `tarayici-yakalama.md`.

## Adaptör sözleşmesi (bakım için)

Her kaynak `scripts/tedarik/kaynaklar/<ad>.py` içinde `class XKaynak` ve `KAYNAK = XKaynak()` tanımlar; `Kaynak` protokolü `model.py`'dedir: `ara(istek, anahtar, taban)`, `detay(kimlik, anahtar, taban)` ve sınıf değişkenleri (`ad`, `lisans_adi`, `yerel_indirme`, `atif_zorunlu`, `anahtar_ortami`, `varsayilan_taban`, `taban_ortami`, `gorsel_hostlari`, `kota_basliklari`). Adaptör lisans süzgecini kendi içinde yapar ve `kosullu` aday döndürmez; görsel URL'lerini `host_guvenli` ile doğrular. Yeni kaynak eklemek: yeni modül + `kaynaklar/__init__.py` registry satırı + `references/` güncellemesi + test.
