# sp-video-tedarik — Ticari Güvenlik Video

Bu belge, `sp-video-tedarik` skill'i için kaynak bazlı lisans matrisi, model/mülk/ses riski ve red örneklerini tanımlar. `credits.json`'ın `lisans_sinifi` alanı yalnız aşağıdaki iki sınıfı kabul eder:

- `kamu-mali`: CC0, Public Domain Mark, ABD Federal Kamu Malı (NASA, LoC, NOAA, DVIDS).
- `serbest-ticari`: atıfsız ticari kullanıma açık özel lisanslar (Pexels, Pixabay, Mixkit, Coverr Web/Pro, ISO Republic, FOCA, SplitShire, Life of Vids, Free Nature Stock).

Her şey diğerinde `kosullu` olarak sınıflandırılır ve **el edilir**.

## 1. Lisans Sınıfı Matrisi

| Kaynak | Sınıf | Notlar |
| --- | --- | --- |
| Pexels (PEXELS_API_KEY) | serbest-ticari | HD/4K MP4, atıfsız ticari |
| Pixabay (PIXABAY_API_KEY) | serbest-ticari | Anahtarlı arama; `videos.large` MP4 |
| Vimeo CC0 (VIMEO_ACCESS_TOKEN) | kamu-mali | `filter=CC0`; `download`/`play` linkleri 24 saatte sona erer, kalıcı sayfa URL'si kaydedilir |
| Flickr CC0 (FLICKR_API_KEY) | kamu-mali | Yalnız `FLICKR_COMMERCIAL_KEY=true`; `media=videos`, `license=9,10`; error 22/4 → devre dışı |
| DVIDS (DVIDS_API_KEY) | kamu-mali | `--feragatname-kabul` zorunlu; DoW feragatnamesi + askerî işaret gizleme; `zorunlu_feragatname: true` |
| Coverr (COVERR_API_KEY) | serbest-ticari | Sadece `COVERR_PRO=true`; AI videolar `is_ai_generated:false` |
| Coverr web (tarayıcı) | serbest-ticari | Ücretsiz katman webinden atıfsız; Premium/filigranlı elenir |
| NASA | kamu-mali | Anahtarsız, collection.json ~orig.mp4; insignia/logo ve astronot yüzü ticari materyalde kullanılamaz |
| Wikimedia | kamu-mali | Sadece CC0 / Public domain, .webm/.ogv |
| LoC | kamu-mali | Anahtarsız, `fa=online-format:video`; rights_advisory ve MP4 uygunluğu onay öncesi sayfadan doğrulanır |
| Internet Archive | kamu-mali | `mediatype:movies` + publicdomain/zero/1.0; öğe bazında licenseurl doğrulanır (Prelinger yetim eser riski) |
| Mixkit (Free License) | serbest-ticari | Yalnız Stock Video Free License sayfaları |
| Mixkit (Restricted License) | kosullu | Yalnız kişisel/eğitim; ticari yasak → elenir (videoRestricted) |
| ISO Republic, FOCA, SplitShire, Life of Vids, Free Nature Stock | serbest-ticari | Tarayıcı yedek havuzu |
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
- NASA insignia/logotype/mührü ve aktif NASA çalışanı/astronot yüzü tanıtım/ticari materyalde kullanılamaz (NASA logosu kamu malı değildir; NASA onayı ima edilmez). Prelinger/Internet Archive öğelerinde koleksiyon adına güvenilmez; yetim/telifli eser riski öğe bazlı `licenseurl` ile kontrol edilir.
- AI üretimi videolar (`is_ai_generated: true`, "AI generated" etiketleri) varsayılan olarak dışlanır; indirilen stok videolar AI eğitimi/fine-tune veri setine sokulamaz (Pexels/Pixabay/Coverr koşulları). AI tespiti platform AI alanı yoksa başlık/etiket sezgiseldir; kesin değildir, şüpheli aday kare denetiminde elenir.

## 3. Ses (Audio) Güvenliği

- Varsayılan sessiz (`ffmpeg -an`): ses kanalı tamamen çıkarılır.
- Sesli kullanım (`--sesli`) yalnız `kamu-mali` kaynakta açık istekle mümkündür; onay `onayla --sesli-onay` bayrağı ister, serbest-ticari kayıt sesli onaylanamaz.
- Arka planda radyo / müzik / insan diyaloğu duyulan stok klip ticari projeye sokulmaz.
- Telifli müzik izi bulunan video `ticari_durum: reddedildi` ile işaretlenir.
- `denetle`, `credits.json` içindeki `sessiz: true` bayrağına güvenmez; `ffprobe -select_streams a` ile gerçek ses akışı kalmadığını doğrular ve dosya `sha256` özetini onayla karşılaştırır; uyuşmazsa onayı geçersiz sayar.

## 4. Lisans Tuzakları ve Red Örnekleri

| Kaynak | Tuzak | Karar |
| --- | --- | --- |
| Coverr API (free tier) | Web'de atıfsız, ama API katmanında atıf zorunlu | `kosullu` → elenir (API yolu) |
| Coverr web / tarayıcı | Sadece sayfa indirimi atıfsız | `serbest-ticari` |
| Dareful / ESO | 4K ama CC BY 4.0 (zorunlu atıf) | `kosullu` → elenir |
| Videvo / Videezy / Vidsplay | Karışık lisans, zorumlu backlink | `kosullu` → elenir |
| Wikimedia | .webm / .ogv, embedded telifli ses riski | `kamu-mali`, ffmpeg ile .mp4'ye çevrilir, ses çıkarılır |
| Shutterstock / Adobe / Getty / Artgrid | Sponsorlu önizleme, filigranlı | Kaynak olarak kabul edilmez |
| Mixkit Restricted License | Ticari kullanım kesinlikle yasak | `kosullu` → elenir (Çıkış 8) |
| DVIDS | Ticari kullanımda DoW feragatnamesi + askerî işaret gizleme | `--feragatname-kabul` yoksa kapalı |
| Coverr / Pixabay / Pexels AI içerik | AI üretimi video + AI eğitimi yasağı | AI videolar varsayılan olarak dışlanır (`--ai-dahil` istisna); AI eğitimi kuralı |
| NASA | İnsignia/logo kamu malı değil; astronot/çalışan yüzü | Ticari materyalde kullanılamaz |
| Prelinger / Archive.org | Yetim eser / telifli film | Öğe bazlı licenseurl doğrulaması |

## 5. credits.json Risk Alanı

`ticari_degerlendirme` sözlüğü `indir` / `kaydet` sonrası şu alanları doldurur:

- `durum`: `uygun` / `manuel_dogrulama_gerekli` / `engelli`
- `riskler`: tespit edilen risk kategorilerinin listesi (`insan`, `marka`, `eser`, `hassas`, `lisans_kosullu`, `ses_riskli`)
- `not`: denetim notu

`indir` / `kaydet` sonrası `ticari_degerlendirme.durum` `manuel_dogrulama_gerekli` başlar. `onayla --karar uygun` için `riskler` boş ve `durum != engelli` olmalıdır; `--risk <kategori>` işaretlenen kayıt engelli sayılır ve uygun onaylanamaz. Onay sonrası `ticari_durum: onaylandi` ve `ticari_onay` kaydı eklenir; `denetle` onaysız, eksik, bütünlüğü bozuk, riskli veya onaysız sesli kaydı yakalar (sorun varsa çıkış 8) ve ticari yüzeye girmez.
