# sp-video-tedarik — Tarayıcıyla Video Yakalama

Bu belge, API'si olmayan ancak ticari lisansı temiz kütüphanelerden (`mixkit.co`, `coverr.co` web, `isorepublic.com`, `freenaturestock.com`, `focastock.com`, `splitshire.com`, `lifeofvids.com`) özgün video dosyasını almak için sayfa bağlamındaki seçicileri ve sponsorlu kutu eleme kurallarını tanımlar. Araç yüzeyi çalışma anında çözülür (agents-tr: günlük `ab`, sayfa içi betik/DOM/ağ incelemesi `cd`; başka ortamda eşdeğer tarayıcı geliştirici araçları).

## 1. Kullanım Koşulları

Tarayıcı yolu yalnız şu durumlarda kullanılır:

- Kaynağın resmi API'si yoktur.
- Sayfadaki lisans `serbest-ticari` (atıfsız ticari) veya `kamu-mali` (CC0/PD) olarak doğrulanmıştır.
- Video YouTube, TikTok, Instagram, ücretli stok sitesi (Shutterstock/Adobe/Getty/Artgrid sponsorlu önizlemeler) veya filigranlı sayfadan **değildir**.

## 2. Adım Adım Yakalama Akışı

1. **Lisansı ve sponsor ayrımını doğrula:** Birçok ücretsiz video sitesi arama sonuçlarının üstüne/arasına Shutterstock veya iStock sponsorlu kutuları yerleştirir. URL'nin ve lisans metninin gerçekten platformun kendi ücretsiz ticari lisansına veya CC0'a ait olduğunu sayfada doğrula; sayfa ve lisans URL'sini kaydet. Mixkit'te sayfadaki lisans bağlantısında `videoRestricted` / `Restricted License` geçiyorsa adayı hemen ele (Çıkış 8) — bu videolar yalnız kişisel/eğitim kullanımına açıktır, reklam/sosyal medya pazarlaması ve ticari kullanım yasaktır.
2. **Sayfayı aç:** Kaynak sayfayı tarayıcı aracıyla aç; gerekirse sekme değiştir veya gezin.
3. **Özgün video URL'sini bul:** Sayfa bağlamında sayfa içi betik çalıştırarak şu sırayla dene:
   - Sayfadaki resmi "Download Free / HD / 4K" düğmesinin `href` bağlantısını oku.
   - Yoksa `<video>` ve `<source>` etiketlerindeki `currentSrc` / `src` adreslerini ve `videoWidth` / `videoHeight` değerlerini oku. Önizleme düşük çözünürlüklü (`_preview.mp4`, `_small.mp4`) ise indirme bağlantısındaki tam çözünürlüklü `.mp4` varlığını tercih et.
   - Gerekirse ağ isteklerini inceleyerek `media` / `.mp4` isteklerini kontrol et.
   - Sayfa/DOM kara listesi: `premium`, `watermark`, `sponsored`, `istockphoto`, `shutterstock`, `plus` (`Premium`/`Plus` plan etiketi), `_preview`/`_small` düşük çözünürlük, HLS/DASH (`m3u8`/`mpd`) içeren URL veya DOM sınıfları; bunlardan herhangi biri varsa adayı atla.
4. **Özgün dosyayı indir:** `kaydet --url <video-url> --referer <sayfa-url> --sayfa-url <sayfa-url> --lisans "<lisans>" --lisans-sinifi <kamu-mali|serbest-ticari> --lisans-url <lisans-url> --ad <seo-ad>`.
   - `--referer` yalnız tarayıcının doğal gönderdiği sayfa adresidir; sahte başlık veya DRM / token atlatma kullanılmaz.
5. **Tarayıcı indirmesiyle geldiyse:** Dosya tarayıcı üzerinden diske indiyse `kaydet --dosya <yerel-yol> --sayfa-url <sayfa-url> --varlik-url <video-url> --lisans "<lisans>" --lisans-sinifi <sınıf> --lisans-url <lisans-url> --yontem tarayici --ad <seo-ad>` ile arşive al; araç otomatik olarak `ffprobe` doğrulamasını, poster üretimini ve hibrit denetim tablosunu çıkarır.

## 3. Önerilen Sayfa Bağlamı Seçicileri

Aşağıdaki seçiciler sayfa bağlamında çalıştırılacak betiklerde örnek kullanımdır; siteye göre ayarlanmalıdır.

```js
// 1. "Download Free / HD / 4K" düğmesi
const downloadBtn = document.querySelector('a[href*=".mp4"], a[download], .download-btn, button.download, a.btn-download');
const downloadUrl = downloadBtn ? downloadBtn.href : null;

// 2. <video> / <source> etiketleri
const video = document.querySelector('video');
const videoSrc = video ? (video.currentSrc || video.src) : null;
const videoWidth = video ? video.videoWidth : 0;
const videoHeight = video ? video.videoHeight : 0;
const sources = Array.from(document.querySelectorAll('source[src]')).map(s => s.src);

// 3. Ağ üzerinden .mp4 istekleri (tarayıcı geliştirici araçlarındaki ağ incelemesiyle)
// Performance üzerinden media / .mp4 isteklerini filtrele.
```

## 4. Sponsorlu Kutu Eleme Kuralları

Aşağıdaki durumlar tespit edilirse o aday **atlanır**, sonraki kaynağa geçilir:

- Sayfa üstünde veya arama sonuçları arasında "Sponsored by Shutterstock / iStock / Adobe Stock" etiketi varsa.
- İndirme düğmesi ücretli plan gerektiriyorsa (kredi kartı, abonelik, "Premium" veya "Plus" etiketi).
- Video önizlemesinde filigran, stok önizleme katmanı veya kanal logosu varsa.
- Lisans metni `CC BY`, `CC BY-SA`, `CC-ND`, "attribution required", "editorial use only" veya "all rights reserved" içeriyorsa.
- İndirme URL'si HLS / DASH (`.m3u8` / `.mpd`) veya DRM korumalıysa.
- Mixkit sayfasında lisans bağlantısı `videoRestricted` / `Restricted License` ise (yalnız kişisel/eğitim).
- Sayfa/URL `premium`, `plus`, `watermark`, `sponsored`, `istockphoto`, `shutterstock` sınıf veya etiketlerinden birini taşıyorsa.
- Coverr'da Premium/Plus plan etiketi veya filigranlı önizleme varsa; `is_ai_generated` işaretli video varsa (AI videolar varsayılan olarak dışlanır).

## 5. Denetim Listesi (Kurucu)

- [ ] Lisans `serbest-ticari` veya `kamu-mali` olarak sayfada onaylandı.
- [ ] Sayfa ve lisans URL'si `credits.json` içinde `sayfa_url` ve `lisans_url` olarak kaydedildi (`--sayfa-url` ve `--lisans-url` zorunlu).
- [ ] Özgün `.mp4` / `.webm` / `.mov` dosyası bulundu (önizleme değil, tam çözünürlük).
- [ ] Sponsorlu kutu / filigran / ekran arayüzü kalıntısı yok.
- [ ] `--referer` sadece sayfanın kendi adresi; sahte başlık yok.
- [ ] HLS / DRM akışı yok.
- [ ] Varsayılan sessiz kodlama ile ses kanalı çıkarıldı (`--sesli` yalnız kamu-mali + açık istek).
- [ ] Lisans bağlantısında `videoRestricted`/`Restricted License` yok (Mixkit).
- [ ] Premium / watermark / sponsored / istockphoto / shutterstock kara listesi temiz.
- [ ] AI üretimi video değil (AI videolar varsayılan olarak dışlanır).
- [ ] `read_image` ile hibrit denetim karesi (baş+son+sahne kesmeleri, ≤12) incelendi ve onay alındı.

## 6. Kaynak Özel Notları

| Kaynak | Lisans | Özel Kural |
| --- | --- | --- |
| mixkit.co | serbest-ticari | Yalnız Stock Video Free License; `videoRestricted`/Restricted License → ele (Çıkış 8), sponsorlu kutular ele |
| coverr.co (web) | serbest-ticari | Ücretsiz API katmanı atıf zorunludur; web yolu atıfsız; Premium/filigranlı elenir, AI videolar dışlanır |
| isorepublic.com | serbest-ticari | CC0 benzeri, atıfsız |
| freenaturestock.com | CC0 | Kamu mülkü, atıfsız |
| focastock.com | serbest-ticari | Atıfsız ticari |
| splitshire.com | serbest-ticari | Atıfsız ticari |
| lifeofvids.com | serbest-ticari | Atıfsız ticari |
| noaa.gov | kamu-mali | ABD Federal Kamu Malı |
