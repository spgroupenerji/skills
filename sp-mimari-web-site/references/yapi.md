# Yapı

Bu belge SP GROUP Enerji kurumsal sitesinin güncel uygulama yapısını, veri
kaynaklarını ve doğrulama akışını anlatır. Kaynak kod tek doğruluk kaynağıdır;
belge ile kod çelişirse kod geçerlidir.

## 1. Giriş noktaları

| Dosya | Rol |
| --- | --- |
| `index.php` | Tek web girişi: rota çözümü, `<head>`, header/footer kabuğu, mobil alt bar, PJAX, ETag ve `X-SP-Surum` |
| `merkez.php` | Yönetim paneli: oturum, talep listesi/detay/durum/silme/toplu silme/CSV, SEO ayarları, sitemap üretimi, sosyal akış senkronu, LinkedIn ayarı ve manuel paylaşım; `?action=admin` JSON API modu |
| `api.php` | Genel uç nokta: `csrf` (GET) ve `iletisim` (POST + CSRF); IP bazlı hız sınırı; `/api/<action>` rewrite |
| `dil/degistir.php` | Dil değiştirme uç noktası; yalnız POST, kaynak denetimi ve 303 yönlendirme |
| `seo/sitemap-generator.php` | `/sitemap.xml`; 24 saat + kaynak mtime önbelleği |
| `seo/ai-discovery.php` | `/llms-full.txt`, `/.well-known/ai.txt`, `/ai/*.json`, `/ai/*.md` |
| `seo/rss.php` | `/rss.xml` |
| `deploy/deploy.php` | Git tabanlı yayın; panel oturumu + POST + CSRF, GitHub kancası (HMAC-SHA256), CLI (`durum\|onizle\|guncelle\|geri-al`) |
| `deploy/log_dosya.php` | Yönetici oturumlu sunucu log görüntüleme geçidi |
| `manifest.json`, `sw.js`, `offline.html` | PWA kabuğu: bildirim, servis işçisi (gezinmede ağ-önceli, çevrimdışıyken `offline.html`) ve çevrimdışı sayfa |

## 2. Rotalar

`index.php` içindeki `$sayfaYapisi` haritası 18 sabit sayfayı `sayfa/` altındaki
dosyalara bağlar: `anasayfa`, `sosyal-medya`, `hakkimizda`, `mobil-menu`, `epc`,
`projelendirme`, `saha-altyapi`, `isletme`, `referanslar`, `yazilim-lisans`,
`ucretsiz-yazilimlar`, `blog`, `blog-detay`, `iletisim`, `hata`, `yasal-kvkk`,
`yasal-kullanim`, `yasal-cerez-gizlilik`.

- `uygulama-detay` dinamiktir: `destek/dijital-veri.php` içindeki `urunDosyaAdlari()`
  10 ürün sayfasını (`sayfa/yazilim-lisans-*.php`) eşler.
- `blog-detay` yazı slug'ını `destek/blog-verisi.php` içinden çözer.
- Eski adresler kalıcı yönlendirmeyle korunur: `/projeler` → `/referanslar`;
  `/karsilastirma`, `/karsilastirma/*`, `/karsilastirma-detay`, `/yazilim-karsilastirma`
  → `/yazilim-lisans#karsilastirma`; `/cozumler`, `/hizmetlerimiz`, `/hizmetler` → `/epc`;
  `/arac-sarj-istasyonu` → `/epc#arac-sarj-istasyonu`; `/hizmet/<slug>` → ilgili kategori
  çapası; `/yasal/` → `/yasal-kvkk`; `/login.php`, `/admin.php`, `/admin`, `/merkez/`
  → `/merkez.php`.
- `.htaccess` ayrıca `/blog/<slug>`, `/uygulama/<slug>`, `/hizmet/<slug>` ve
  `/api/<action>` biçimlerini `index.php`/`api.php` parametrelerine çevirir; HTTPS,
  www → apex, sondaki `/` ve `/index.php` → `/` kanonik yönlendirmelerini yapar.
  `index.php` sayfa parametresindeki büyük harfleri 301 ile küçüğe çevirir.

## 3. İçerik ve veri kaynakları

| Kaynak | İçerik |
| --- | --- |
| `destek/kategori-verisi.php` | **Tek kaynak**: 5 faaliyet alanı, 20 hizmet, SSS ve anahtar kelimeler; `hizmetMenusuVerisi()` navigasyon dizisini üretir |
| `destek/blog-verisi.php` | 31 blog yazısı |
| `destek/blog-icerik.php` | Blog yükleme, dil kaplaması, iç bağlantı üretimi ve okuma süresi yardımcıları |
| `destek/dijital-veri.php` | 10 ürün sayfası eşlemesi ve ürün verisi (`uygulamaVerisiTumu()`, dijital sahne sarmalayıcıları) |
| `destek/dijital-urun.php` | Ürün sayfası bileşenleri (`dunyaHero`, `cozumModulUfukBolumu`, `urunEkranlari`, `urunKarsilastirmaBolumu`, `urunSssBolumu`, `yakindaBolumu`) |
| `destek/mobil-hizmetler-verisi.php` | Mobil menü klasör/öğe üretimi ve marka ikonları |
| `destek/sosyal-servis.php` | Facebook, Instagram, YouTube, GitHub, LinkedIn ve X akışı; görsel önbelleği; LinkedIn OAuth |
| `destek/sss-yigini.php`, `destek/kapanis-cta.php` | Ortak SSS ve kapanış CTA bileşen üreticileri |
| `veri/spgroup.sqlite` | Talep deposu (SQLite; `config.php` içindeki `DepoBaglanti`); çalışma zamanında üretilir, git dışıdır |
| `veri/seo-ayarlar.json` | Panelin SEO ayar deposu; çalışma zamanında üretilir, git dışıdır; `seo/seo_data.php` yedek anlık görüntüsüdür |

Kural: kategori/hizmet metni yalnız `kategori-verisi.php` içinde tutulur; menü,
footer, blog etiketleri ve haritalar oradan türetilir. Yeni hizmet eklendiğinde
tek dosya düzenlenir.

Yardımcı ve işlem dosyaları: `destek/uyumluluk.php` (mbstring yedeği, `config.php`
içinden yüklenir), `destek/linkedin-baglan.php` + `destek/linkedin-donus.php`
(kök `/linkedin-baglan.php` ve `/linkedin-donus.php` adreslerine rewrite edilen
OAuth uçları), `destek/cron-sosyal-cek.php` (günlük sosyal akış önbelleği),
`destek/dil_kontrol.php` (CLI sözlük denetimi), `destek/dil_veri_cek.php` (Türkçe
veri sözlüklerini çıkarma).

## 4. Çok dillilik

- Sözlükler `dil/<kod>/<küme>.json` altındadır; kayıt defteri `dil/diller.json`.
- 7 dil: `tr` (kaynak), `en`, `az`, `es`, `de`, `it`, `uz`; her dilde 51 küme.
- Yükleyici `destek/dil.php`: `dilMetni()`, `dilYaz()`, `dilVeriCevirisi()`,
  `dilZenginMetin()`, `dilSeciciHtml()` ve `dilJsBetigi()`. Eksik anahtar Türkçeye düşer.
- Dil seçimi `sp_dil` çerezi/oturumu ile yapılır; seçici `dilSeciciHtml()` bileşenidir,
  değişim `dil/degistir.php` POST ucuna gider.
- Veri çevirileri `veri-<küme>.<yol>` anahtarlarıyla eşlenir; veri dizisinin yol ve
  alan adları çeviri sözleşmesidir, değiştirilirse sözlükler güncellenmelidir.

## 5. Stil katmanı

| Dosya | Kapsam |
| --- | --- |
| `css/tailwind-kaynak.css` | Tailwind girişi + kabuk, özel bileşenler ve dijital alan stilleri; derleme kaynağı |
| `css/site.css` | Tek birleşik sıkıştırılmış çıktı (`npm run build:css`); sunucuda derlenmez |
| `css/dil.css` | Dil seçici |
| `css/dm-sans.css` | Yalnız yayın paneli (`deploy/deploy.php`) yazı tipi |
| `css/font-awesome.min.css`, `css/notyf.min.css` | Yerel ikon ve bildirim stilleri |

Yükleme sırası `index.php` `<head>` içinde sabittir: font-awesome → notyf →
site.css → dil.css (`dilSeciciStilEtiketi()`). Sıra değişirse özgüllük dengesi bozulur.

Yazı tipleri `webfonts/` altından yerel servis edilir: Inter Variable (site
geneli, `site.css`), Archivo + JetBrains Mono + Plus Jakarta Sans (dijital alan,
`site.css`), DM Sans (yalnız yayın paneli, `dm-sans.css`).

## 6. İstemci katmanı

| Dosya | Rol |
| --- | --- |
| `js/app.js` | Kabuk davranışı: menü, aktif bağlantı, form, geçiş perdesi, PJAX, bildirim ve açılır panel konumlandırma |
| `js/safak-zemini.js` | WebGL şafak zemini |
| `js/dil.js` | Dil seçici ve istemci çeviri köprüsü |
| `js/mobil-menu.js` | Mobil uygulama menüsü (yalnız `mobil-menu` sayfası) |
| `js/dijital.js` | Dijital alan etkileşimleri (dijital sayfalar; `dijitalSahneBitir()`) |
| `js/ikon-seti.js` + `js/iconify-icon.min.js` | Çevrimdışı Lucide ikon koleksiyonu (yalnız dijital sayfalar) |
| `js/three.min.js`, `js/countUp.umd.js` | Yalnız `hizmet-yazilim-lisans.php` hero/sayaç |
| `js/floating-ui.core.umd.min.js`, `js/floating-ui.dom.umd.min.js`, `js/notyf.min.js` | `index.php` açılır panel konumlandırma ve bildirim |

Statik varlıklar `filemtime` tabanlı `?v=` damgasıyla yüklenir; `index.php`
`X-SP-Surum` başlığıyla istemciye sürüm bildirir.

## 7. SEO ve keşif

- Meta/JSON-LD üretimi `seo/seo-hesapla.php` (veri katmanı) + `seo/seo-yazdir.php`
  (markup) ile yapılır. Veri zinciri: `veri/seo-ayarlar.json` (panel deposu, git dışı)
  → `seo/seo_data.php` (git'teki yedek anlık görüntü). Panelde düzenlenmiş kayıtlar
  (`panel=true`) depodan, diğerleri anlık görüntüden okunur.
- `/sitemap.xml` üretimi 24 saat + kaynak dosya mtime önbelleğiyle çalışır.
- `llms.txt` (statik özet), `/llms-full.txt` (üretilen tam katalog),
  `/.well-known/ai.txt`, `/ai/summary.json`, `/ai/faq.json`, `/ai/service.json`
  ve `.md` karşılıkları ile `/.well-known/ard.json` AI keşif yüzeyini oluşturur.
- `robots.txt` sistem dizinlerini, `/api/` ve `.php` isteklerini kapatır; kamusal
  sayfaları, varlık dizinlerini ve keşif uçlarını açar.
- Arama motoru doğrulama dosyaları kökte statiktir: `yandex_a0c8fb5e6519635d.html`
  (Yandex Webmaster) ve `82d47455a17c4a978f7ff1c9a4b63797.txt` (IndexNow anahtarı).

## 8. Ortam ve güvenlik

- Sırlar `.env` dosyasındadır (`.gitignore`'da). Şablon: `.env.example` (yönetici
  kimliği, oturum ömrü, hız sınırı, deploy kancası, sosyal medya API'leri, GA4).
- `config.php`: `.env` yükleyici, SQLite bağlantısı (`sqlite3`; yoksa `pdo_sqlite`
  yedeği), `e()` kaçışı, CSRF üretimi/doğrulaması (`csrfTokenOlustur`,
  `csrfTokenDogrula`, `postVeCsrfDogrula`), oturum ve oturum ömrü, `log/` günlüğü.
  `destek/uyumluluk.php` mbstring eklentisi kapalıyken yedek sağlar.
- Yönetici şifresi `ADMIN_SIFRE_HASH` (bcrypt cost 12) ile `password_verify()`
  üzerinden doğrulanır; giriş denemeleri hız sınırlanır. Panel API'si
  `merkez.php?action=admin` altındadır ve oturum + CSRF ister.
- `.htaccess`: `config.php`, `.env`, dotfile'lar ve hassas uzantıları web'e kapatır;
  `sayfa/`, `docs/`, `cron/`, `cache/`, `log/`, `veri/`, `md/`, `graft/`, `test/`
  dizinlerini engeller; `destek/` altında yalnız `linkedin-baglan.php` ve
  `linkedin-donus.php` (kök rewrite), `seo/` altında yalnız `sitemap-generator.php`,
  `ai-discovery.php`, `rss.php`, `deploy/` altında yalnız `deploy.php` ve
  `log_dosya.php` açıktır. CSP, HSTS, `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, `Permissions-Policy` ve COOP/CORP başlıklarını basar.

## 9. Doğrulama

```sh
npm run build:css              # site.css derlemesi (CSS kaynağı değişince zorunlu)
php -l <dosya>                 # sözdizimi
php destek/dil_kontrol.php     # sözlük bütünlüğü (CLI; çıkış 0 = geçti)
php -S 127.0.0.1:8099 -t .     # yerel önizleme: /?page=<rota>
```

Depoda PHP birim test koşucusu yoktur; doğrulama sözdizimi, sözlük denetimi ve
sayfa duman testiyle yapılır. `test/` ve `cache/` sürüm dışıdır (yerelde kalır).
`destek/dil_kontrol.php` isteğe bağlı `--dil=`, `--kume=` ve `--kaynak` CLI
filtrelerini destekler.

## 10. Bilinçli sınırlar

- Harita kaldırılmıştır; Leaflet bağımlılığı ve `css/images/` varlıkları silinmiştir.
- Kaldırılan sayfalar (`/projeler`, `/cozumler`, `/karsilastirma/<slug>`,
  `/yazilim-karsilastirma`, `/arac-sarj-istasyonu`) içerik olarak başka sayfalara
  taşınmış, adresleri 301 ile korunmuştur.
- `docs/` yalnız geliştirici içindir; `.htaccess` ile web erişimi kapalıdır.
- `veri/`, `cache/`, `log/`, `uploads/` çalışma zamanı dizinleridir; veritabanı,
  önbellek ve yüklemeler depoya girmez, yalnız web koruma dosyaları izlenir.
