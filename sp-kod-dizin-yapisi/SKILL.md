---
name: sp-kod-dizin-yapisi
description: "Yalnız kullanıcı manuel tetiklerse yükle: PHP site, PHP+Python panel, derlemeli SPA (Node yalnız derlemede) ve masaüstü için kod dizin yapısı. Kullan: dizin yapısı, proje iskeleti, dosya düzeni. Kullanma: tasarım, API ayrıntısı."
version: "v202701020207"
---

# sp-kod-dizin-yapisi

## Yükleme koşulu

Bu beceri yalnız kullanıcı manuel tetiklediğinde yüklenir: kullanıcı beceriyi adıyla çağırdığında veya açıkça bu alanda çalışma istediğinde. Kullanıcı istemeden, başka bir becerinin önerisi veya `composes` bağımlılığıyla otomatik yüklenmez.

Kodun hangi dizinde ve dosyada yaşayacağını tek desenle belirler. Dört yapıyı kapsar: PHP web sitesi, PHP + Python web uygulaması, derlemeli SPA (HTML + PHP API + Python; Node yalnız derlemede) ve masaüstü uygulaması. Ağaçlar burada karar seviyesindedir; ayrıntılı kural ve denetimler yapı seçilince referansından okunur.

## 0. Ortak ilkeler

0.1. Öncelik: kullanıcı talimatı > anayasa > bu beceri > model bilgisi.
0.2. Değişmezler: güvenlik, veri bütünlüğü, sır yönetimi ve Türkçe imlâ her modda korunur; dizin düzeni bu kuralları gevşetmez.
0.3. Bilgi: sürüm, API ve davranış varsayılmaz; çalışma anında doğrulanır, doğrulanamayan bilgi "doğrulanmalı" etiketiyle verilir.
0.4. Yeni proje bu iskeletle açılır; mevcut proje bu ağaca göre denetlenir, bilinçli fark gerekçesiyle kayda geçer.
0.5. Bu beceri dizin yerleşimi ve dosya adı sözleşmesini bağlar; görsel tasarım `sp-dizayn-web-uygulama` / `sp-dizayn-masaustu`, estetik dil `sp-zen-dizayn`, PHP'den SPA'ya geçiş `sp-php-spa-donusumu` alanındadır.

## 1. Ortak omurga (web yapıları)

1.1. Tek sayfa girişi `index.php`, tek API girişi `api.php`; sayfa dosyaları `sayfa/<kod>.php`, API işleyicileri `api/<kod>_api.php`. Aynı `<kod>` sayfayı ve API'yi eşler.
1.2. Yeni modül = `sayfa/<kod>.php` + `api/<kod>_api.php` (+ gerekirse menü/katalog satırı). Elle tutulan izinli modül listesi yoktur; sayfası olmayan modül yalnız açık headless listesinde tanımlanır.
1.3. `index.php` oturumu ve yetkiyi denetler, kabuğu (head, sidebar, varlıklar) kurar ve `sayfa/<kod>.php` dosyasını yükler; `api.php` gövdeyi çözer, oturum + CSRF + modül çözümünü denetler ve `handle_<kod>_api($pdo, $input)` işleyicisini çağırır.
1.4. Paylaşılan iş mantığı `destek/` altındadır; sayfa dosyası ince görünüm kabuğudur, SQL ve iş kuralı `destek/` ile API işleyicisinde kalır. Ortak kabuk `sidebar/`, istemci sarmalayıcı `js/app.js` dosyasındadır.
1.5. İçerik ve menü verisi tek kaynaktan gelir (`destek/<veri>.php`); şablonlara kopyalanmaz.
1.6. Çalışma zamanı dizinleri (`log/`, `uploads/`, `cache/`, `veri/`, `python_daq/data/`, `vendor/`) sürüm dışıdır ve web'e kapalıdır; `.env` dosyaları depoda tutulmaz.
1.7. `.htaccess` sırası: hassas dosya/uzantı reddi → temiz URL rewrite → (SPA varsa) fallback; gerçek dosya ve dizin ezilmez. `docs/` geliştirici belgesidir, web'e kapalıdır.
1.8. Adlar ASCII snake_case; sayfa kodları `[a-z][a-z0-9_]*`, API soneki `_api.php`. `sayfa/`, `api/`, `destek/` yalnız include edilir, doğrudan HTTP çağrısı yapılmaz.
1.9. Ayrıntılı ağaç, kural ve denetim her yapının referansındadır; ilgili yapı seçilince tam okunur.

## 2. PHP web sitesi (sunucu-render tanıtım/kurumsal site)

```text
<kök>/
├── index.php              → tek web girişi: rota çözümü, <head>, header/footer kabuğu, PJAX, ETag, sürüm başlığı
├── api.php                → genel API: csrf (GET), iletisim (POST + CSRF); /api/<eylem> rewrite
├── merkez.php             → yönetim paneli; ?action=admin JSON modu (oturum + CSRF)
├── config.php             → .env yükleyici, bağlantı, e() kaçışı, CSRF, oturum, hız sınırı, log
├── sayfa/<rota>.php       → sabit rota sayfaları + dinamik sayfalar (blog-detay, uygulama-detay)
├── destek/                → veri kaynakları (kategori-verisi.php, blog-verisi.php, dil.php,
│                            sosyal-servis.php), ortak bileşen üreticileri, OAuth ve cron betikleri
├── dil/                   → diller.json + <kod>/<küme>.json sözlükleri + degistir.php
├── seo/                   → sitemap-generator.php, ai-discovery.php, rss.php,
│                            seo-hesapla.php, seo-yazdir.php, seo_data.php
├── css/                   → tailwind-kaynak.css (kaynak), site.css (çıktı), dil.css, yerel kütüphane stilleri
├── js/                    → app.js (kabuk) + sayfa bazlı betikler + self-host kütüphaneler
├── webfonts/              → yerel yazı tipleri
├── data/                  → statik marka ve PWA varlıkları
├── deploy/                → deploy.php (panel + kanca + CLI), log_dosya.php
├── docs/                  → geliştirici belgeleri (web'e kapalı)
├── manifest.json, sw.js, offline.html → PWA kabuğu
├── veri/, log/, cache/, uploads/ → çalışma zamanı (git dışı; .htaccess ile kapalı)
├── .htaccess              → hassas dosya reddi + temiz URL + kanonik yönlendirme
└── .env                   → sırlar (git dışı)
```

2.1. `index.php` içindeki `$sayfaYapisi` haritası sabit rotaları `sayfa/` dosyalarına bağlar; dinamik sayfalar slug'ı `destek/` veri dosyasından çözer. Eski adresler 301 haritasıyla korunur.
2.2. `.htaccess` `/blog/<slug>`, `/uygulama/<slug>`, `/hizmet/<slug>` ve `/api/<eylem>` biçimlerini parametreye çevirir; HTTPS, www → apex, sondaki `/` ve `/index.php` → `/` kanonik yönlendirmelerini yapar.
2.3. Kategori/hizmet metni `destek/kategori-verisi.php` tek kaynağındadır; menü, footer ve etiketler oradan türetilir.
2.4. Stil `css/tailwind-kaynak.css` → `npm run build:css` → `css/site.css`; sunucuda derleme ve Node yoktur. `<head>` yükleme sırası sabittir (ikon → bildirim → site.css → dil.css).
2.5. Sunucuda üretilen SEO uçları `seo/` altındadır; panel deposu `veri/seo-ayarlar.json`, yedek anlık görüntü `seo/seo_data.php` dosyasıdır.
2.6. Ayrıntı: [references/php-site.md](references/php-site.md).

## 3. PHP + Python web uygulaması (oturumlu panel + arka plan veri servisi)

```text
<kök>/
├── index.php              → kabuk + ?page=<kod> yönlendiricisi; sayfa/<kod>.php yükler
├── login.php              → oturum açma ekranı (?page=login yedeği)
├── api.php                → oturum + CSRF + modül çözümü + API yönlendirme kapısı
├── config.php             → .env, PDO/veritabanı, oturum, CSRF, hız sınırı, ortak yardımcılar
├── sayfa/<kod>.php        → sayfa görünümleri; sekmeli sayfalar ?tab= ile
├── api/<kod>_api.php      → sayfanın API işleyicisi: handle_<kod>_api($pdo, $input)
├── sidebar/               → sidebar.php (kabuk) + sidebar_config.php (menü/sayfa kataloğu, yetki)
├── destek/                → paylaşılan iş mantığı, PDF çıktısı, e-posta, arka plan işçileri
├── js/app.js              → CSRF'li fetch sarmalayıcı, apiIstek(), htmlTemizle(), bildirim, servis işçisi
├── deploy/                → deploy.php (panel + kanca + CLI), log_dosya.php
├── python_daq/            → arka plan veri toplama servisi (nohup daemon; HTTP karşılamaz, web'e kapalı)
│   ├── index.py, baglanti_yoneticisi.py, config.py, log.py, requirements.txt
│   ├── depo/              → anlik_sqlite.py, db.py, parquet.py
│   ├── destek/            → anlik.php, duckdb_komutu.py, hava_durumu_yoneticisi.py, zamanlayıcı, saat.py
│   ├── isleme/            → akis.py, eslestirici.py
│   ├── istemci/           → modbus.py, iec104_sebeke_cihaz.py, simulatur.py, ortak.py
│   └── data/              → anlik.sqlite, parquet/, cache/ (sürüm dışı)
├── data/                  → statik marka ve PWA varlıkları
├── log/, uploads/         → çalışma zamanı (git dışı; .htaccess ile kapalı)
├── docs/                  → geliştirici belgeleri (web'e kapalı)
├── composer.json / composer.lock → mPDF, PHPMailer; vendor/ sürüm dışı
├── manifest.json, sw.js, offline.html → PWA kabuğu
├── .htaccess              → hassas dosya reddi + temiz URL + /login kuralı + PHP handler
├── .env, python_daq/.env  → sırlar (git dışı)
└── vendor/                → Composer kurulumu (sürüm dışı)
```

3.1. `index.php` oturum, zaman aşımı ve logout'i karşılar; `$admin_yonetici_pages` listesini yetkiye göre daraltır. `info` ve `yasal` kabuk dışında kendi HTML'ini verir; `login.php` oturum açma ekranıdır.
3.2. Modül çözümü: `/^[a-z][a-z0-9_]*$/` deseni, `api/<modül>_api.php` dosyasının varlığı, `sayfa/<modül>.php` varlığı ya da `$headless_moduller` listesinde olma (yalnız `bildirim`). Eşleşmeyen istek "Geçersiz modül" döner.
3.3. Rol modeli üç yerde tekrarlanır: `index.php` sayfa listeleri, `api.php` `$admin_only_modules` ve `sidebar/sidebar_config.php` `yetki` alanları; sayfa eklerken üçü de gözden geçirilir.
3.4. Yazma eylemleri `destek/islem_logu.php` denetim kaydından geçer; kapsam fail-closed'dur. `api.php` işleyicisi `$input` dizisini doğrudan okur, doğrulama işleyicinin sorumluluğundadır.
3.5. `destek/` işçileri (alarm, e-posta kuyruğu, temizlik, log) CLI/cron ile çalışır; `deploy/deploy.php` panel + GitHub kancası (HMAC-SHA256) + CLI modlarını taşır.
3.6. `python_daq/` ayrı süreçtir (PID `daq.pid`, durdurma `daq.durdur`); PHP veriyi `duckdb_komutu.py` tek runner'ı ve `data/` deposu üzerinden okur. `passenger_wsgi.py` kullanılmaz.
3.7. Ayrıntı: [references/php-python-panel.md](references/php-python-panel.md).

## 4. Derlemeli SPA (HTML + PHP API + Python; Node yalnız derlemede)

```text
<kök>/
├── index.html              → derleme çıktısı: SPA kabuğu (kaynak: spa/index.html)
├── public/                 → derleme çıktısı: hash'li JS/CSS (yalnız build yazar)
├── assets/                 → elle konan medya (görsel, video); git'te izlenir
├── spa/                    → SPA kaynağı (Vite kökü)
│   ├── index.html, main.tsx, App.tsx, ortak.tsx, stil.css
│   └── sayfa/<Rota>.tsx    → rota bileşenleri
├── api.php                 → /api/* JSON uçları: oturum + CSRF + tek hata zarfı
├── destek/                 → paylaşılan PHP iş mantığı (veri erişimi, PDF, e-posta)
├── config.php              → yalnız include; doğrudan HTTP'de çalışmaz
├── python_daq/             → arka plan veri servisi (ayrı süreç; HTTP ucu yok)
├── deploy/                 → deploy.php (kanca + CLI + panel), log_dosya.php
├── veri/, log/, uploads/   → çalışma zamanı (git dışı; web erişimi kapalı)
├── docs/                   → geliştirici belgeleri (403)
├── package.json, package-lock.json, tsconfig.json, vite.config.ts → yalnız derleme zinciri
├── .htaccess               → deny → /api/* → api.php → gerçek dosya → GET/HEAD fallback index.html
└── .env                    → sırlar (git dışı)
```

4.1. Node yalnız geliştirme ve derleme zamanında çalışır; sunucuda Node süreci veya builder yoktur. Çalışma zamanı üç parçadır: statik dosyalar, PHP API ve Python arka plan servisi.
4.2. Build çıktısı (kök `index.html` + `public/`) depoda izlenir; `build.emptyOutDir=false`; tek komut (`npm run yayin`) `public/` temizler, build eder, kaynak ve kök çıktıyı stage eder. `public/` dizinine elle dosya konmaz.
4.3. Kaynak `spa/` altındadır; `assets/` elle konan medyadır (build dokunmaz). `spa/`, `python_daq/`, `log/`, `veri/`, `.env`, `config.php`, `package.json`, `tsconfig*.json`, `vite.config.*` HTTP'den 403 döner.
4.4. PHP çalıştırma beyaz listesi: `api.php`, `deploy/deploy.php`, `seo/sitemap-generator.php` ve (varsa) ayrı panel girişi; diğer PHP dosyaları yalnız include edilir.
4.5. Stil kaynağı `spa/stil.css` yalnız `@import "tailwindcss";` taşır; sınıflar `.tsx` içindedir ve `@tailwindcss/vite` ile derlenir; CDN yoktur.
4.6. API sözleşme-önce: her uç için metot, yol, girdi/çıktı şeması, hata kodları; tek zarf; same-origin (CORS yok); CSRF durum değiştiren isteklerde zorunlu; oturum yok 401, yetki yok 403, doğrulama 422, bulunamadı 404.
4.7. `.htaccess` sırası: yasak yollar/dosyalar → `/api/*` → `api.php` → gerçek dosya/dizin → GET/HEAD fallback → `index.html`. Doğrudan `/api.php` 403; bilinmeyen `/api/*` JSON 404; eksik varlık 404; POST/PUT/PATCH/DELETE fallback'e düşmez.
4.8. Ayrıntı: [references/spa-derlemeli.md](references/spa-derlemeli.md).

## 5. Masaüstü uygulaması (Rust/GPUI)

```text
<uygulama>/
├── Cargo.toml, Cargo.lock  → sürümler tam pinli; lock depoda
├── src/
│   ├── main.rs             → giriş: pencere, GPUI yürütücüsü, MCP başlatma
│   ├── ui/                 → pencere ve bileşenler; SQL, ağ, dosya G/Ç yok
│   ├── domain/             → alan modeli, doğrulama, iş kuralları; arayüz paketi yok
│   ├── depo/               → SQLite erişimi, göçler, tek yazıcı
│   └── mcp/                → MCP araçları, sidecar/pipe taşıma, UI köprüsü
├── migrations/             → göçler (tek mantıksal değişiklik; açılışta atomik)
├── assets/                 → ikon, font, görsel
├── tests/                  → birim/entegrasyon, stdout saflık, el sıkışma
├── scripts/                → tek üretim betiği (damga, derleme, artefakt)
├── release/                → <uygulama>_beta-vYYYYMMDDHHMM.exe (tek dosya)
├── docs/                   → geliştirici notları
└── .env                    → sırlar (git dışı)
```

5.1. Katman bağımlılığı tek yönlüdür: `ui/` → `domain/` → `depo/`; `ui/` SQL, ağ ve dosya G/Ç yapmaz, `domain/` arayüz paketi içe aktaramaz, SQLite yalnız `depo/` katmanındadır.
5.2. UI iş parçacığı G/Ç yapmaz; arka plan yürütücü ve sınırlı kanal kullanılır, UI durumunu yalnız UI tarafı günceller.
5.3. SQLite tek gömülü motordur; açılışta WAL ve yabancı anahtar zorlaması, tek yazıcı arka plan yürütücüsü, atomik göçler, hazırlanmış ve indeksli sorgular, sabit `LIMIT`.
5.4. MCP varsayılanı stdio sidecar + named pipe'dir; stdout yalnız MCP JSON-RPC taşır (log stderr/dosya), araçlar tipli şemalı ve yazma işlemleri idempotent/onaylıdır, MCP görevleri UI iş parçacığında çalışmaz.
5.5. WebView ve JavaScript köprüsü yoktur; arayüz yalnız yerel GPUI çizimidir.
5.6. Tek giriş betiği `scripts/` altındadır; sürüm damgası `vYYYYMMDDHHMM` derlemeden önce bir kez üretilir ve dosya adı, uygulama içi sürüm, Hakkında ekranı ile release kaydında aynıdır. Eski artefakt yeni artefakt doğrulanmadan silinmez.
5.7. Ayrıntı: [references/masaustu.md](references/masaustu.md).

## 6. Doğrulama ve sınır

6.1. Dizin denetimi: ağaç `git ls-files` ile listelenir; çalışma zamanı dizinleri (`log/`, `uploads/`, `cache/`, `veri/`, `python_daq/data/`, `vendor/`) ve `.env` izlenmiyor olmalıdır.
6.2. PHP dosyalarında `php -l`; sayfa↔API eşleşmesi (`sayfa/<kod>.php` ↔ `api/<kod>_api.php`) listeyle doğrulanır.
6.3. Route duman testi: her sabit rota 200, eksik sayfa 404, bilinmeyen API JSON 404; web koruma dizinleri 403.
6.4. Yapı değişikliği kanıtı: hedeflenen ağaç farkı ve doğrulama çıktısıdır; kanıtsız "tamamlandı" yoktur.
6.5. Sınır: sürümlenmiş yapı sözleşmesi dışındaki süreç ayrıntıları bu becerinin konusu değildir; PHP'den SPA'ya geçiş `sp-php-spa-donusumu` becerisindedir.

## 7. References

- [references/php-site.md](references/php-site.md): PHP web sitesi dizin kuralları, yönlendirme sırası, varlık derlemesi, çalışma zamanı ve doğrulama.
- [references/php-python-panel.md](references/php-python-panel.md): PHP + Python panel dizin kuralları, modül çözümü, rol katmanları, `python_daq/` yapısı ve doğrulama.
- [references/spa-derlemeli.md](references/spa-derlemeli.md): derlemeli SPA dizin kuralları, build/yayın, `.htaccess` sırası, API sözleşmesi ve doğrulama.
- [references/masaustu.md](references/masaustu.md): masaüstü dizin kuralları, katman sınırları, SQLite, MCP, derleme/artefakt ve doğrulama.
