# php-site — PHP web sitesi dizin sözleşmesi

> Bu dosya `sp-kod-dizin-yapisi` becerisinin PHP web sitesi yapısının ayrıntısıdır. Kaynak kod tek doğruluk kaynağıdır; ağaç koddaki gerçek dizilimle birlikte okunur.

## 1. Dizin sorumlulukları

1.1. Kök girişler: `index.php` tek web girişi ve rota çözücüsüdür; `<head>`, header/footer kabuğu, mobil alt bar, PJAX, ETag ve sürüm başlığı burada üretilir. `api.php` genel uç noktasıdır (`csrf` GET, `iletisim` POST + CSRF, `/api/<eylem>` rewrite). `merkez.php` yönetim panelidir; `?action=admin` JSON modu oturum + CSRF ister.
1.2. `config.php` tek yapılandırma girişidir: `.env` yükleyici, bağlantı, `e()` kaçışı, CSRF üretimi/doğrulaması, oturum ve ömrü, hız sınırı, günlük. `.env` sürüm dışıdır ve web'e kapalıdır.
1.3. `sayfa/` yalnız sayfa görünümlerini taşır; sabit rotalar girişteki rota haritasıyla dosyaya bağlanır. Dinamik sayfalar (`blog-detay`, `uygulama-detay`) slug'ı `destek/` veri dosyasından çözer. Sayfa dosyası doğrudan HTTP ile çağrılmaz.
1.4. `destek/` paylaşılan iş mantığıdır: veri kaynakları (`kategori-verisi.php`, `blog-verisi.php`, `dijital-veri.php`, `mobil-hizmetler-verisi.php`), ortak bileşen üreticileri (`sss-yigini.php`, `kapanis-cta.php`), dil yükleyici (`dil.php`), sosyal akış servisi, OAuth uçları (`linkedin-baglan.php`, `linkedin-donus.php`), cron betikleri ve dil denetimi. Kategori/hizmet metni tek kaynak `kategori-verisi.php` içindedir; menü, footer, etiketler ve haritalar oradan türetilir.
1.5. `dil/` sözlükleri taşır: `diller.json` kayıt defteri, `<kod>/<küme>.json` sözlükleri, `degistir.php` yalnız POST dil değiştirme ucu (303 yönlendirme). Dil seçimi çerez/oturumla yapılır; URL dil taşımaz.
1.6. `seo/` sunucuda üretilen keşif uçlarıdır: sitemap, AI keşif (`llms-full.txt`, `/.well-known/ai.txt`, `/ai/*.json`, `/ai/*.md`), RSS, meta/JSON-LD hesaplama ve yazdırma. Panelin SEO ayar deposu `veri/seo-ayarlar.json`, git'teki yedek anlık görüntü `seo/seo_data.php` dosyasıdır.
1.7. `css/` derleme kaynağı ve çıktıyı birlikte taşır: `tailwind-kaynak.css` kaynak, `site.css` tek sıkıştırılmış çıktı; `dil.css`, panel fontu ve yerel kütüphane stilleri ayrı dosyalardır. `js/` kabuk betiği `app.js`, sayfa bazlı betikler ve self-host kütüphaneleri taşır. `webfonts/` yerel yazı tipleridir; `data/` statik marka ve PWA varlıklarıdır.
1.8. `deploy/` dağıtım ekranı (`deploy.php`: panel + GitHub kancası + CLI) ve log görüntüleme geçidini (`log_dosya.php`) taşır. `docs/` geliştirici belgeleridir, web'e kapalıdır.

## 2. Yönlendirme ve `.htaccess`

2.1. `.htaccess` sırası: hassas uzantı/dosya reddi (`.env`, `.sqlite*`, `.sql`, `.log`, `.csv`, `error_log`) → `/login` iç rewrite → temiz URL 301'leri → gerçek dosya/dizin dışındaki yolları `index.php` parametresine yönlendiren kural. `docs/` ve çalışma zamanı dizinleri 403 döner.
2.2. `/blog/<slug>`, `/uygulama/<slug>`, `/hizmet/<slug>` ve `/api/<eylem>` biçimleri parametreye çevrilir; HTTPS, www → apex, sondaki `/` ve `/index.php` → `/` kanonik yönlendirmeleri yapılır. Büyük harfli sayfa parametresi 301 ile küçüğe çevrilir.
2.3. Eski adresler tek atlamalı 301 haritasıyla korunur (ör. `/projeler` → `/referanslar`, `/hizmetler` → `/epc`); kaldırılan sayfaların içeriği başka sayfaya taşınmışsa adres auditor kalır.

## 3. Varlık, stil ve çalışma zamanı

3.1. Stil derlemesi geliştirme zamanındadır: Tailwind sınıfları şablonlarda yazılır, `npm run build:css` sıkıştırılmış tek `css/site.css` üretir; sunucuda Node ve derleme yoktur. CSS kaynağı değişince derleme zorunludur.
3.2. `<head>` yükleme sırası sabittir: ikon → bildirim → `site.css` → `dil.css`; sıra değişirse özgüllük dengesi bozulur. CDN'den script/stil/font yüklenmez; kütüphaneler yerel dosyadır.
3.3. Statik varlıklar `filemtime` tabanlı `?v=` damgasıyla yüklenir; istemciye sürüm başlığı bildirilir.
3.4. Çalışma zamanı dizinleri (`veri/`, `log/`, `cache/`, `uploads/`) sürüm dışıdır ve `.htaccess` ile web'e kapalıdır; yalnız koruma dosyaları izlenir. `uploads/` depoda yoktur ve sunucuda elle oluşturulur.
3.5. PWA kabuğu kökte üç dosyadır: `manifest.json`, servis işçisi `sw.js` (yalnız gezinme istekleri, çevrimdışıysa `offline.html`) ve `offline.html`.

## 4. Doğrulama

- [ ] `npm run build:css` temiz; `css/site.css` güncel ve sunucuda Node çalışmıyor.
- [ ] `php -l` değişen PHP dosyalarında hatasız.
- [ ] Her sabit rota 200, bilinmeyen rota 404; eski adres 301 hedefe ulaşıyor.
- [ ] `docs/`, `veri/`, `log/`, `uploads/`, `.env` HTTP'den 403.
- [ ] `php destek/dil_kontrol.php` çıkış 0 (sözlük bütünlüğü).
- [ ] Yerel önizleme `php -S 127.0.0.1:8099 -t .` ile `/?page=<rota>` üzerinden açılıyor.
