# sp-video-tedarik — Video API Sözleşmesi

Bu belge, `sp-video-tedarik` skill'i tarafından desteklenen video kaynaklarının uç nokta sözleşmesini ve normalize JSON şemasını tanımlar. Tüm kaynak yanıtları bir `Aday` yapısına normalize edilir; daha sonra `ara` / `onizle` / `indir` komutları bu yapı üzerinden çalışır.

## 1. Normalize Aday Şeması (Aday)

Her kaynak, `ara` çağrısı sonucu aşağıdaki alanları içeren liste döndürür:

| Alan | Tür | Açıklama |
| --- | --- | --- |
| `kaynak` | str | Kaynak adı (`pexels`, `pixabay`, `nasa`, `wikimedia`, `loc`, `internet_archive`, `vimeo_cc0`, `flickr_cc0`, `dvids`, `coverr`) |
| `kimlik` | str | Kaynak tarafındaki benzersiz video kimliği |
| `baslik` | str | Video başlığı / konu özeti |
| `genislik` | int | Video genişliği (px) |
| `yukseklik` | int | Video yüksekliği (px) |
| `sure` | float | Video saniye cinsinden süresi |
| `fps` | int | Kare hızı |
| `lisans_adi` | str | Lisans adı (ör. "Pexels License", "CC0", "Public Domain") |
| `lisans_sinifi` | str | `kamu-mali` veya `serbest-ticari` |
| `sayfa_url` | str | Kaynak sayfası URL'si |
| `indirme_url` | str | Doğrudan indirilebilir video dosyası URL'si (.mp4 / .webm / .mov) |
| `poster_url` | str | Önizleme poster URL'si (varsa) |
| `risk_metni` | str | Risk heuristiği için başlık + açıklama birleşimi |
| `ek` | dict | Kaynak özel ek alanları (fotografci, profil_url, varlik_url, vb.) |

## 2. Kaynak Uç Noktaları

### 2.1 Pexels (`pexels`) — serbest-ticari, anahtarlı

- Uç nokta: `https://api.pexels.com/videos/search`
- Kimlik doğrulama: `Authorization: PEXELS_API_KEY` başlığı
- Sorgular: `query`, `per_page` (adet), `orientation` (landscape/portrait/square), `min_width`
- Yanıt: `videos[]` → `id`, `width`, `height`, `duration`, `video_files[]` (`quality`, `file_type`, `url`, `width`, `height`)
- En iyi dosya: `file_type: video/mp4` ve en yüksek çözünürlüklü `url` seçilir.

### 2.2 Pixabay (`pixabay`) — serbest-ticari, anahtarlı

- Uç nokta: `https://pixabay.com/api/videos/`
- Kimlik doğrulama: `key=PIXABAY_API_KEY` sorgu parametresi
- Sorgular: `q`, `per_page`, `orientation`, `min_width`, `video_type` (film|animation)
- Yanıt: `hits[]` → `id`, `pageURL`, `type`, `width`, `height`, `duration`, `fps`, `videos` (`large`, `medium`, `small` → `url`, `width`, `height`, `size`)
- En iyi dosya: `videos.large.url` (MP4).

### 2.3 NASA (`nasa`) — kamu-mali, anahtarsız

- Uç nokta: `https://images.nasa.gov/api` (collection.json manifest)
- Sorgular: `q`, `media_type=video`
- Yanıt: `collection.items[]` → `data[]` (`title`, `description`, `date_created`), `links[]` (`href`, `render`)
- Video dosyası: `~orig.mp4` veya `~large.mp4` üzerinden indirilir.
- Üçüncü taraf telif şerhi olmayan kayıtlar alınır; NASA onayı ima edilmez.

### 2.4 Wikimedia (`wikimedia`) — kamu-mali, anahtarsız

- Uç nokta: `https://commons.wikimedia.org/w/api.php`
- Sorgular: `action=query`, `generator=search`, `gsrsearch`, `gsrnamespace=6`, `filetype=video`, `prop=imageinfo`, `iiprop=url|size|extmetadata`
- Filtre: `extmetadata.LicenseShortName` değeri `CC0` veya `Public domain` olmalı.
- Dosya: yalnızca `.webm` (VP9/AV1) veya `.ogv`; FFmpeg ile H.264 `.mp4`'ye dönüştürülür.
- `extmetadata.LicenseShortName` `CC0` veya `Public domain` dışındaysa `kosullu` olarak sınıflandırılır ve elenir.

### 2.5 Library of Congress (`loc`) — kamu-mali, anahtarsız

- Uç nokta: `https://loc.gov/books/?fo=json&at=results,results.concurrent`
- Sorgular: `q`, `c=100`, `sp=1`
- Filtre: `rights_advisory` temiz, açık erişimli/telifsiz MP4 varlıkları.
- Yalnızca MP4 varlıklı kayıtlar döndürülür.

### 2.6 Internet Archive (`internet_archive`) — kamu-mali, anahtarsız

- Uç nokta: `https://archive.org/advancedsearch.php`
- Sorgular: `q`, `fl[]`, `rows`, `output=json`
- Filtre: `mediatype:movies` AND `licenseurl:(*publicdomain* OR *zero/1.0*)`
- Dosya çekme: `https://archive.org/metadata/<id>` üzerinden `.mp4` dosyası bulunur ve indirilir.

### 2.7 Vimeo CC0 (`vimeo_cc0`) — kamu-mali, anahtarlı

- Uç nokta: `https://api.vimeo.com/videos`
- Kimlik doğrulama: `Authorization: bearer VIMEO_ACCESS_TOKEN`
- Filtre: `filter=CC0` (Public Domain Dedication), `download` dizisi açık olan klipler.
- Yalnızca CC0 lisanslı ve indirilebilir klipler alınır.

### 2.8 Flickr CC0 (`flickr_cc0`) — kamu-mali, anahtarlı

- Uç nokta: `https://api.flickr.com/services/rest/`
- Yöntem: `flickr.photos.search`
- Filtre: `media=videos`, `license=9,10` (CC0 ve Public Domain Mark)
- Boyut: `flickr.photos.getPhotos` / `flickr.photos.getSizes` içinde `Site MP4` / `HD MP4` alınır.

### 2.9 DVIDS (`dvids`) — kamu-mali, anahtarlı

- Uç nokta: `https://www.dvidshub.net/api/`
- Kimlik doğrulama: `DVIDS_API_KEY`
- İçerik: mühendislik, havacılık, denizcilik, afet lojistiği ham çekimleri.
- Askeri personel / silah içeren kareler kurumsal uygunlukta elenir; kurum onayı ima edilmez.

### 2.10 Coverr (`coverr`) — serbest-ticari, koşullu

- API: yalnız `COVERR_PRO=true` ortam değişkeni tanımlıysa açılır.
- Aksi halde `coverr.co` web sitesi tarayıcı yoluyla (DevTools) kullanılır; atıfsız `serbest-ticari`.

## 3. Openverse Notu

Openverse API mevcut sürümde yalnızca görsel ve ses (images, audio) uç noktalarını destekler; **video API'si yoktur**. Bu yüzden video aramalarında çağrılmaz.

## 4. Çıkış Kodları

| Kod | Anlamı |
| --- | --- |
| 0 | Başarılı |
| 3 | API anahtarı yok / geçersiz |
| 4 | Sonuç yok |
| 5 | Hız limiti (rate limit) |
| 6 | Doğrulama veya ffmpeg / ffprobe eksik |
| 7 | Kodek / dosya bozuk veya süre / çözünürlük eşik altı |
| 8 | Ticari lisans, koşullu atıf veya ses / hotlink riski |

## 5. credits.json Kayıt Şeması (v2)

Her indirilen video `credits.json`'ın `kayitlar` dizisine şu kayıtla eklenir:

```json
{
  "kaynak": "pexels",
  "kimlik": "1234567",
  "ad": "ofis-calisanlari-arkaplan",
  "baslik": "Office workers typing on laptops",
  "lisans": "Pexels License",
  "lisans_sinifi": "serbest-ticari",
  "lisans_url": "https://www.pexels.com/license/",
  "sayfa_url": "https://www.pexels.com/video/1234567/",
  "varlik_url": "https://.../video.mp4",
  "fotografci": {"ad": "", "profil": ""},
  "dosyalar": [
    {"yol": "videos/ofis-calisanlari-arkaplan-1920.mp4", "genislik": 1920, "yukseklik": 1080, "bayt": 6500000, "bicim": "mp4"},
    {"yol": "videos/ofis-calisanlari-arkaplan-1280.webm", "genislik": 1280, "yukseklik": 720, "bayt": 3200000, "bicim": "webm"}
  ],
  "atif_html": "",
  "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": "5 kare denetlendi: yüz/marka/filigran yok, sessiz"},
  "ticari_durum": "onaylandi",
  "ticari_onay": {"karar": "uygun", "onaylayan": "Ajanda", "tarih": "2026-12-31T...", "not": "5 kare denetlendi..."},
  "kayit_zamani": "2026-12-31T...",
  "poster": "videos/ofis-calisanlari-arkaplan-poster.webp",
  "denetim": "videos/ofis-calisanlari-arkaplan-denetim.webp",
  "sure": 12.5,
  "fps": 30,
  "genislik": 1920,
  "yukseklik": 1080,
  "sessiz": true,
  "buyutuldu": false
}
```

- `sessiz: true` varsayılan (`--sessiz` ile ses kanalı çıkarılır).
- `buyutuldu: true` sadece eski/tarihî `kamu-mali` arşiv görüntülerinde açıkça `--buyut` verildiğinde yazılır.
- `poster` ve `denetim` alanları `indir` / `kaydet` sonrası FFmpeg ile üretilir.
