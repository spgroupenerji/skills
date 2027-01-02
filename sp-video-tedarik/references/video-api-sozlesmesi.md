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
| `lisans_url` | str | Lisans sayfası URL'si (varsa) |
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
- Sorgular: `q`, `per_page`, `orientation` (`landscape`→`horizontal`, `portrait`→`vertical` eşlemesi kodda yapılır), `min_width`
- Yanıt: `hits[]` → `id`, `pageURL`, `type`, `width`, `height`, `duration`, `fps`, `videos` (`large`, `medium`, `small` → `url`, `width`, `height`, `size`)
- En iyi dosya: `videos.large.url` (MP4).

### 2.3 NASA (`nasa`) — kamu-mali, anahtarsız

- Arama uç noktası: `https://images-api.nasa.gov/search` (`q`, `media_type=video`, `page_size`); dosya manifesti: `https://images-api.nasa.gov/asset/<nasa_id>` (canlı doğrulanmalı).
- Yanıt: `collection.items[]` → `data[]` (`nasa_id`, `title`); asset yanıtındaki `href` listesinden `~orig.mp4` (yoksa `~large.mp4`, sonra ilk mp4) seçilir.
- Sayfa URL'si `https://images.nasa.gov/details/<nasa_id>` olarak kalıcı kaydedilir.
- Üçüncü taraf telif şerhi olmayan kayıtlar alınır; NASA onayı ima edilmez.

### 2.4 Wikimedia (`wikimedia`) — kamu-mali, anahtarsız

- Uç nokta: `https://commons.wikimedia.org/w/api.php`
- Sorgular: `action=query`, `generator=search`, `gsrsearch=filetype:video <konu>`, `gsrnamespace=6`, `gsrlimit` (en çok 50, lisans süzgeci sonrası `adet`), `prop=imageinfo`, `iiprop=url|size|extmetadata`, `format=json`
- Filtre: `extmetadata.LicenseShortName` değeri `CC0` veya `Public domain` olmalı.
- Dosya: yalnızca `.webm` (VP9/AV1) veya `.ogv`; FFmpeg ile H.264 `.mp4`'ye dönüştürülür.
- `extmetadata.LicenseShortName` `CC0` veya `Public domain` dışındaysa `kosullu` olarak sınıflandırılır ve elenir.

### 2.5 Library of Congress (`loc`) — kamu-mali, anahtarsız

- Uç nokta: `https://loc.gov/books/?fo=json&at=results,results.concurrent`
- Sorgular: `q`, `c`, `fa=online-format:video`
- Uç nokta: `https://loc.gov/search/?fo=json&at=results&fa=online-format:video` (canlı doğrulanmalı).
- Kayıtlar `results[]` içinden `id`, `title`, `url` alanlarıyla normalize edilir; `indirme_url` boştur (sayfa URL'si medya sanılmaz). Gerçek medya URL'si `kaydet --url/--varlik-url` veya tarayıcı yoluyla verilir; `rights_advisory` ve MP4 uygunluğu onay öncesi sayfadan doğrulanır.
- Yeniden deneme yalnız 429 hız limitinde 1-2-4 sn geri çekilmeyle yapılır.

### 2.6 Internet Archive (`internet_archive`) — kamu-mali, anahtarsız

- Uç nokta: `https://archive.org/advancedsearch.php`
- Sorgular: `q`, `fl[]`, `rows`, `output=json`
- Filtre: `mediatype:movies` AND `licenseurl:(*publicdomain* OR *zero/1.0*)`
- Dosya çekme: `metadata/<id>` hem `licenseurl` doğrulaması hem `files[]` listesi için çağrılır; en büyük `.mp4` dosyası (`name` + `size`) seçilir ve `https://archive.org/download/<id>/<url-encoded-name>` yolundan indirilir.
- Öğe bazında `metadata.licenseurl` doğrulanır (publicdomain/zero-1.0 değilse elenir); Prelinger gibi koleksiyonlarda yetim/telifli eser riski nedeniyle koleksiyon adına güvenilmez.

### 2.7 Vimeo CC0 (`vimeo_cc0`) — kamu-mali, anahtarlı

- Uç nokta: `https://api.vimeo.com/videos`
- Kimlik doğrulama: `Authorization: bearer VIMEO_ACCESS_TOKEN`
- Filtre: `filter=CC0` (Public Domain Dedication), `download` dizisi açık olan klipler.
- `download` dizisi `video_files` kapsamı ve yükseltilmiş hesap gerektirir; `download`/`play` linkleri 24 saatte sona erer (TTL).
- `credits.json`'a kalıcı `vimeo.com/<id>` sayfa URL'si yazılır; dosya anında yerel diske indirilir, geçici CDN linki kalıcı sanılmaz.

### 2.8 Flickr CC0 (`flickr_cc0`) — kamu-mali, anahtarlı

- Uç nokta: `https://api.flickr.com/services/rest/`
- Yöntem: `flickr.photos.search`, `flickr.photos.getSizes`
- Erişim: Aralık 2026 itibarıyla yalnız ücretli Pro/ticari anahtar bonusları; `FLICKR_COMMERCIAL_KEY=true` yoksa çağrılmaz. Kişisel anahtarlar başka üyelerin içeriğini arayamaz: error 22 (`This API key can only search the calling user's own photos`) veya getInfo error 4 döner; bu hata `AracHatasi` ile yakalanır ve auto_ara sonraki kaynağa düşer.
- Filtre: `media=videos`, `license=9,10` (CC0 ve Public Domain Mark)
- Boyut: `flickr.photos.getSizes` içinde `Site MP4` / `HD MP4` alınır; ücretsiz hesaplarda orijinaller/1024px üstü kısıtlıdır.

### 2.9 DVIDS (`dvids`) — kamu-mali, anahtarlı

- Uç nokta: `https://api.dvidshub.net/search`
- Kimlik doğrulama: `DVIDS_API_KEY`
- İçerik: mühendislik, havacılık, denizcilik, afet lojistiği ham çekimleri.
- Ticari kullanımda DoW feragatnamesi (`The appearance of U.S. Department of War (DoW) visual information does not imply or constitute DoW endorsement.`) ve ayırt edici askerî işaretlerin (kuyruk/tekne numarası, birlik arması, servis adı) gizlenmesi gerekir; `--feragatname-kabul` olmadan indirme kapalıdır, kabul edilince `zorunlu_feragatname: true` yazılır.
- Askeri personel / silah içeren kareler kurumsal uygunlukta elenir; kurum onayı ima edilmez.
- `indirme_url` yalnız medya uzantılı (`.mp4/.webm/.mov/.m4v`) URL ise doldurulur; aksi halde sayfa URL'si kaydedilir ve `kaydet` yolu kullanılır. Arama alanları (`width/height/duration`) canlı doğrulanmalı.

### 2.10 Coverr (`coverr`) — serbest-ticari, koşullu

- API: yalnız `COVERR_PRO=true` ortam değişkeni tanımlıysa açılır.
- Aksi halde `coverr.co` web sitesi tarayıcı yoluyla kullanılır; atıfsız `serbest-ticari`.
- AI içerik: `--ai-dahil` verilmediyse sorguda `filter=is_ai_generated:false` kullanılır ve `is_ai_generated: true` videolar adaptörde elenir; `--ai-dahil` ile bu süzgeç kaldırılır.
- Premium/Plus video önizlemeleri (filigranlı) ve sponsorlu kutular tarayıcı yakalayıcısında kara listededir.

## 2.11 AI İçeriği ve Eğitim Yasağı

- Pexels, Pixabay ve Coverr AI üretimi videolar yayınlayabilir; AI işaretli adaylar varsayılan olarak dışlanır, istenirse `--ai-dahil` kullanılır. Platform AI alanı yoksa tespit başlık/etiket sezgiselidir; kesin değildir.
- İndirilen stok videolar (Pexels/Pixabay/Coverr) hiçbir AI/ML veri seti oluşturma veya model eğitimi/fine-tune boru hattında kullanılamaz; bu platform koşullarında açıkça yasaktır.

## 3. Openverse Notu

Openverse API mevcut sürümde yalnızca görsel ve ses (images, audio) uç noktalarını destekler; **video API'si yoktur**. Bu yüzden video aramalarında çağrılmaz.

## 4. Çıkış Kodları

| Kod | Anlamı |
| --- | --- |
| 0 | Başarılı |
| 2 | Kullanım hatası (eksik/geçersiz bayrak veya dosya) |
| 3 | API anahtarı yok / geçersiz |
| 4 | Sonuç yok |
| 5 | Hız limiti (rate limit) |
| 6 | Doğrulama veya ffmpeg / ffprobe eksik |
| 7 | Kodek / dosya bozuk, geçersiz video içeriği, poster/denetim üretilemedi veya çözünürlük eşik altı (<1920x1080 yatay / <1080x1920 dikey) |
| 8 | Ticari lisans, koşullu atıf, ses, yasak alan adı/HLS-DRM veya risk işaretli kayıt; `denetle` sorun buldu |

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
  "ticari_degerlendirme": {"durum": "uygun", "riskler": [], "not": "hibrit kareler denetlendi: yüz/marka/filigran yok, sessiz"},
  "ticari_durum": "onaylandi",
  "ticari_onay": {"karar": "uygun", "onaylayan": "Ajanda", "tarih": "2026-12-31T...", "not": "hibrit kareler denetlendi..."},
  "sesli_onay": false,
  "kayit_zamani": "2026-12-31T...",
  "poster": "ofis-calisanlari-arkaplan-poster.webp",
  "poster_sha256": "<64 hane>",
  "denetim": "ofis-calisanlari-arkaplan-denetim.webp",
  "denetim_sha256": "<64 hane>",
  "kaynak_olcu": {"genislik": 3840, "yukseklik": 2160},
  "sure": 12.5,
  "fps": 30,
  "genislik": 1920,
  "yukseklik": 1080,
  "sessiz": true,
  "buyutuldu": false
}
```

- `sessiz: true` varsayılandır; `--sesli` yalnız kamu-mali kayıtta açık istekle kullanılır ve onay `--sesli-onay` ister. `dosyalar[].yol`, `poster`, `denetim` yolları `credits.json` klasörüne göre görelidir. Dosyalarda `sha256`, poster/denetimde `poster_sha256`/`denetim_sha256` zorunludur.
- `buyutuldu` alanı geriye uyumluluk için her kayıtta `false` yazılır; araç piksel büyütme yapmaz.
- `poster` ve `denetim` alanları `indir` / `kaydet` sonrası FFmpeg ile üretilir.
