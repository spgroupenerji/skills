# sp-video-tedarik — Ticari Güvenlik Video

Bu belge, `sp-video-tedarik` skill'i için kaynak bazlı lisans matrisi, model/mülk/ses riski ve red örneklerini tanımlar. `credits.json`'ın `lisans_sinifi` alanı yalnız aşağıdaki iki sınıfı kabul eder:

- `kamu-mali`: CC0, Public Domain Mark, ABD Federal Kamu Malı (NASA, LoC, NOAA, DVIDS).
- `serbest-ticari`: atıfsız ticari kullanıma açık özel lisanslar (Pexels, Pixabay, Mixkit, Coverr Web/Pro, ISO Republic, FOCA, SplitShire, Life of Vids, Free Nature Stock).

Her şey diğerinde `kosullu` olarak sınıflandırılır ve **el edilir**.

## 1. Lisans Sınıfı Matrisi

| Kaynak | Sınıf | Notlar |
| --- | --- | --- |
| Pexels (PEXELS_API_KEY) | serbest-ticari | HD/4K MP4, atıfsız ticari |
| Pixabay (PIXABAY_API_KEY) | serbest-ticari | `video_type=film\|animation` |
| Vimeo CC0 (VIMEO_ACCESS_TOKEN) | kamu-mali | Sadece `filter=CC0`, download dizisi açık |
| Flickr CC0 (FLICKR_API_KEY) | kamu-mali | `media=videos`, `license=9,10` |
| DVIDS (DVIDS_API_KEY) | kamu-mali | Askeri personel/arma içeren kareler elenir |
| Coverr (COVERR_API_KEY) | serbest-ticari | Sadece `COVERR_PRO=true` |
| Coverr web (tarayıcı) | serbest-ticari | Ücretsiz katman webinden atıfsız |
| NASA | kamu-mali | Anahtarsız, collection.json ~orig.mp4 |
| Wikimedia | kamu-mali | Sadece CC0 / Public domain, .webm/.ogv |
| LoC | kamu-mali | Anahtarsız, sadece temiz rights_advisory MP4 |
| Internet Archive | kamu-mali | `mediatype:movies` + publicdomain/zero/1.0 |
| Mixkit, ISO Republic, FOCA, SplitShire, Life of Vids, Free Nature Stock | serbest-ticari | Tarayıcı yedek havuzu |
| Coverr ücretsiz API (Demo) | kosullu | `"Videos by Coverr (coverr.co)"` atfı zorunlu |
| Dareful, ESO | kosullu | CC BY 4.0, zorunlu atıf |
| Videvo, Videezy, Vidsplay | kosullu | Karışık lisans / zorunlu backlink |
| Pond5 Free | kosullu | Bireysel atıflı |

## 2. Model / Mülk / Yüz Riski (Red Nedenleri)

Aşağıdaki her biri `ticari_durum` alanını `engelli` / `manuel_dogrulama_gerekli` yapar ve video `onayla --karar uygun` kabul edilmeden önce red edilir:

- Tanınabilir kişi / yüz (model izni belirsizliği) — ilk saniye boşsa bile sonraki karelerde (denetim tablosunda) çıkarsa red.
- Görünür marka / logo / plaka (bug, watermark, tabela).
- Telifli sanat eseri / ekran arayüzü / oyun arayüzü.
- Özel mülk / hassas içerik (asker, silah, tıbbi, politik, din, ciddi olay).
- Gömülü kanal logosu, abone ol / kanal filigranı, altyazı (burned-in), tarayıcı oynatıcı arayüzü kalıntısı.

## 3. Ses (Audio) Güvenliği

- Varsayılan `--sessiz` (`ffmpeg -an`): ses kanalı tamamen çıkarılır.
- Sesli kullanım istenirse sadece `kamu-mali` veya ses lisansı doğrulanmış kaynak.
- Arka planda radyo / müzik / insan diyaloğu duyulan stok klip ticari projeye sokulmaz.
- Telifli müzik izi bulunan video `ticari_durum: reddedildi` ile işaretlenir.

## 4. Lisans Tuzakları ve Red Örnekleri

| Kaynak | Tuzak | Karar |
| --- | --- | --- |
| Coverr API (free tier) | Web'de atıfsız, ama API katmanında atıf zorunlu | `kosullu` → elenir (API yolu) |
| Coverr web / tarayıcı | Sadece sayfa indirimi atıfsız | `serbest-ticari` |
| Dareful / ESO | 4K ama CC BY 4.0 (zorunlu atıf) | `kosullu` → elenir |
| Videvo / Videezy / Vidsplay | Karışık lisans, zorumlu backlink | `kosullu` → elenir |
| Wikimedia | .webm / .ogv, embedded telifli ses riski | `kamu-mali`, ffmpeg ile .mp4'ye çevrilir, ses çıkarılır |
| Shutterstock / Adobe / Getty / Artgrid | Sponsorlu önizleme, filigranlı | Kaynak olarak kabul edilmez |

## 5. credits.json Risk Alanı

`ticari_degerlendirme` sözlüğü `indir` / `kaydet` sonrası şu alanları doldurur:

- `durum`: `uygun` / `manuel_dogrulama_gerekli` / `engelli`
- `riskler`: tespit edilen risk kategorilerinin listesi (`insan`, `marka`, `eser`, `hassas`, `lisans_kosullu`, `ses_riskli`)
- `not`: denetim notu

`onayla --karar uygun` sonrası `ticari_durum: onaylandi` ve `ticari_onay` kaydı eklenir. Onaysız kayıt `denetle` ile yakalanır ve ticari yüzeye girmez.
