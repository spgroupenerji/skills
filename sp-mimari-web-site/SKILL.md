---
name: sp-mimari-web-site
description: "Yalnız kullanıcı manuel tetiklerse yükle: Kurumsal site: PHP tek girişli rota + PJAX, panel, SQLite talep, çok dilli sözlük, Tailwind, self-host JS/font, SEO/AI, PWA, git dağıtımı. Kullan: kurumsal site, yayın. Kullanma: tam panel, SPA."
version: "v202701020103"
---

# sp-mimari-web-site

## Yükleme koşulu

Bu beceri yalnız kullanıcı manuel tetiklediğinde yüklenir: kullanıcı beceriyi adıyla çağırdığında veya açıkça bu alanda çalışma istediğinde. Kullanıcı istemeden, başka bir becerinin önerisi veya `composes` bağımlılığıyla otomatik yüklenmez.

Herkese açık kurumsal tanıtım sitesinin PHP mimarisi: tek giriş noktası, sunucuda üretilen içerik, hafif yönetim paneli, çok dil katmanı ve SEO keşif yüzeyi. Canlı referans uygulamanın güncel yapı haritası `references/yapi.md` dosyasındadır; kaynak kod tek doğruluk kaynağıdır, belgeyle çelişirse kod geçerlidir.

## 0. Ortak çalışma ilkeleri (kaynak: anayasa; bilinçli kopya)

0.1. Öncelik: kullanıcının güncel yazılı talimatı > anayasa > bu beceri > model bilgisi.
0.2. Mod: varsayılan geliştirmedir; release/prod kapıları yalnız risk sınıfı veya açık yayın isteğiyle yüklenir.
0.3. Değişmezler: güvenlik, erişilebilirlik, veri bütünlüğü, sır yönetimi ve Türkçe imlâ her modda korunur.
0.4. Bilgi: sürüm, API ve davranış varsayılmaz; çalışma anında context7 veya resmî kaynaktan doğrulanır; doğrulanamayan "doğrulanmalı" etiketiyle verilir.
0.5. Araç: işe göre seçilir, gerektiğinde hibrit kullanılır; erişim hatasında tanı, basit çözüm, çözülemezse işe başlamadan bildir (anayasa §4).
0.6. Kanıt: kanıtsız "tamamlandı" yoktur; kabul kapıları yalnız release veya risk tetiklediğinde yüklenir.
0.7. Yayın anında: push et; canlı çıktıyı/controller'ı tarayıcı geliştirici araçlarıyla gerçekten kontrol et; deploy ve webhook yapısı kodu çekmeli, çekmiyorsa yayın kapanmaz.
0.8. Kimlik: deploy sonrası verilen kalıcı giriş bilgisi yalnız yerel secret deposunda (.env / işletim sistemi kimlik kasası) tutulur; kalıcı bellekte yalnız referansı saklanır; depoya, kitaba, uzağa ve loga yazılmaz; sonraki oturumda tekrar sorulmaz.

## 1. Kapsam ve yığın

1.1. Kapsam: herkese açık kurumsal/tanıtım sitesi; sunucuda üretilen sayfalar, talep formu, hafif yönetim paneli, çok dillilik, SEO ve AI keşif, PWA ve git tabanlı dağıtım dahildir.
1.2. Kapsam dışı: SPA (sp-mimari-web-spa), oturumlu tam panel uygulaması (sp-mimari-web-uygulama), e-ticaret sepeti ve Node çalışma zamanı servisleri; Node yalnız derleme aracıdır, sitede çalışmaz.
1.3. Varsayılan yığın: framework'süz PHP + tek girişli rota; Tailwind sınıfları şablonlarda, derleme package.json'daki sabit devDependencies ile `npm run build:css`; vanilla JS ve self-host kütüphaneler; talep deposu SQLite.
1.4. Karar sırası: içerik verisi PHP dosyasında tek kaynakta tutulur; etkileşim önce HTML/CSS ile çözülür, JS sayfa bazlı eklenir; veritabanı yalnız talep/lead verisi içindir.
1.5. Yeni projede ilk adım kapsam ve sürüm doğrulamasıdır: PHP dalı ve Tailwind sürümü proje kaydına yazılır, doğrulanmamış sürüm kullanılmaz.
1.6. Gövde karar verir, ayrıntı referanstadır: yalnız ilgili referans dosyası tetiklendiğinde bütünüyle okunur.

## 2. Giriş noktaları, rotalar ve dizin düzeni

2.1. Tek web girişi `index.php`'dir: rota çözümü, `<head>`, header/footer kabuğu, mobil alt bar, PJAX, ETag ve `X-SP-Surum` başlığı burada üretilir; sayfa içerikleri `sayfa/` altından yüklenir.
2.2. Diğer uçlar: `merkez.php` (panel ve `?action=admin` JSON API), `api.php` (`csrf` GET, `iletisim` POST; `/api/<action>` rewrite), `dil/degistir.php` (yalnız POST, 303), `seo/sitemap-generator.php`, `seo/ai-discovery.php`, `seo/rss.php`, `deploy/deploy.php`, `deploy/log_dosya.php`.
2.3. Sabit rota haritası girişte tanımlanır; dinamik sayfalar (uygulama-detay, blog-detay) slug'ı veri dosyasından çözer; büyük harfli sayfa parametresi 301 ile küçültülür.
2.4. Eski adresler 301 haritasıyla tek atlamada korunur; `.htaccess` HTTPS, www → apex, sondaki `/` ve `/index.php` → `/` kanonik yönlendirmelerini ve `/blog/<slug>`, `/uygulama/<slug>`, `/hizmet/<slug>` biçimlerini rota parametrelerine çevirir.
2.5. Dizin düzeni: `sayfa/`, `destek/`, `dil/`, `css/`, `js/`, `webfonts/`, `seo/`, `deploy/`, `veri/`, `log/`, `cache/`, `uploads/`, `docs/`; `docs/` yalnız geliştirici içindir ve web'e kapalıdır; `veri/`, `cache/`, `log/`, `uploads/` çalışma zamanı dizinleridir, sürüme yalnız web koruma dosyaları girer.

## 3. İçerik ve veri kaynakları

3.1. Kategori/hizmet metni tek veri dosyasında tutulur; menü, footer, blog etiketleri ve haritalar oradan türetilir; yeni hizmette tek dosya düzenlenir.
3.2. Blog ve ürün verisi ayrı veri dosyalarındadır; ortak bileşenler (hero, SSS, kapanış CTA, dil seçici) yardımcı üreticilerden gelir, sayfalara kopyalanmaz.
3.3. Sosyal akış ve OAuth uçları `destek/` altındaki servis dosyasıyla yönetilir; günlük senkron cron betiğiyle yapılır, akış verisi önbelleğe alınır.
3.4. Çalışma zamanı dosyaları (SQLite deposu, SEO ayar deposu, önbellek, günlük, yüklemeler) sunucuda üretilir ve sürüm kontrolüne girmez.

## 4. Stil, font ve varlık katmanı

4.1. Stiller şablonlarda Tailwind sınıflarıyla yazılır; derleme girişi `css/tailwind-kaynak.css` (kabuk, özel bileşen ve alan stilleriyle), çıktı `npm run build:css` ile sıkıştırılmış tek `css/site.css`; sunucuda derleme yapılmaz, CSS kaynağı değişince derleme zorunludur.
4.2. Elle yazılmış `site.css`, `:root` token dosyası ve serbest `<style>` bloğu kullanılmaz; CSS CDN'i ve harici `@import` yoktur, ek stiller (ikon, bildirim, dil seçici, panel fontu) yerel dosyalardan gelir.
4.3. `<head>` yükleme sırası sabittir: ikon → bildirim → site.css → dil.css; sıra değişirse özgüllük dengesi bozulur.
4.4. Yazı tipleri `webfonts/` altından yerel servis edilir; aile seti alan bazındadır (site geneli, dijital alan, yalnız panel); her dosya preload ve font-display swap taşır.
4.5. Statik varlıklar `filemtime` tabanlı `?v=` damgasıyla yüklenir; `X-SP-Surum` başlığı istemciye sürüm bildirir.
4.6. Görsel ve medya bütçesi (AVIF/WebP, width/height, LCP preload, lazy, hero video kuralları) references/varlik-ve-butce.md dosyasındadır.

## 5. İstemci katmanı

5.1. JavaScript vanilla ve defer ile yüklenir; framework ve SPA yönlendirici yoktur; yardımcı kütüphaneler (WebGL, konumlandırma, bildirim, ikon, sayaç) `js/` altına self-host edilir, üçüncü taraf betik CDN'i kullanılmaz.
5.2. Kabuk davranışı tek betiktedir: menü, aktif bağlantı, form, geçiş perdesi, PJAX, bildirim ve açılır panel konumlandırma; her sayfa yalnız kendi betiğini yükler.
5.3. PJAX yalnız gezinmeyi güçlendirir; ana içerik sunucuda üretilir, JS kapalıyken metin ve bağlantılar okunur kalır.
5.4. Sinematik/WebGL katmanı proje kaydında onaylıysa yalnız ilgili sayfada açılır; reduced-motion fallback zorunludur ve istisna site geneline yayılmaz.
5.5. Normal sayfalarda JS bütçesi 30 KB gzip'tir; sinematik sayfalarda bütçe sayfa bazında proje kaydında tanımlanır; ölçüm ağ panelindeki transfer toplamıdır (references/varlik-ve-butce.md).

## 6. Çok dillilik

6.1. Sözlükler `dil/<kod>/<küme>.json`; kayıt defteri `dil/diller.json`; kaynak dil Türkçedir, eksik anahtar Türkçeye düşer.
6.2. Yükleyici tek yardımcıdır: metin yazma, veri çevirisi, zengin metin, seçici HTML ve istemci betiği üretimi tek dosyadan yapılır.
6.3. Dil seçimi çerez/oturumla yapılır; değişim yalnız POST ucundan 303 yönlendirmeyle olur; URL dil taşımaz, dolayısıyla hreflang üretilmez.
6.4. Veri çevirileri `veri-<küme>.<yol>` anahtarlarıyla eşlenir; veri dizisinin yol ve alan adları çeviri sözleşmesidir, değiştirilirse sözlükler güncellenir.
6.5. Sözlük bütünlüğü CLI denetimiyle kanıtlanır: `php destek/dil_kontrol.php` çıkış 0 döner; `--dil`, `--kume` ve `--kaynak` filtreleri desteklenir.

## 7. SEO ve keşif

7.1. Meta/JSON-LD üretimi veri katmanı ve markup katmanı olmak üzere iki dosyada yapılır; ayar zinciri panel deposundan (git dışı) okunur, panelde düzenlenmemiş kayıtlar git'teki yedek anlık görüntüden gelir.
7.2. Sitemap uç betimi 24 saat + kaynak dosya mtime önbelleğiyle üretir; sitemap sürüme girmez.
7.3. AI keşif yüzeyi: statik özet (llms.txt), üretilen tam katalog (llms-full.txt), `/.well-known/ai.txt`, `/ai/*.json` ve `.md` karşılıkları; robots.txt sistem dizinlerini ve `.php` isteklerini kapatır, kamusal sayfaları, varlık dizinlerini ve keşif uçlarını açar.
7.4. Arama motoru doğrulama dosyaları kökte statiktir; RSS akışı ayrı uç betiminden gelir.
7.5. Ayrıntılar ve doğrulama: references/seo.md; release kapıları references/kabul-kapilari.md.

## 8. Panel, form, veri ve güvenlik

8.1. Panel tek dosyadadır: oturum, talep listesi/detay/durum/silme/toplu silme/CSV, SEO ayarları, sitemap üretimi, sosyal akış senkronu ve manuel paylaşım; `?action=admin` JSON API oturum + CSRF ister.
8.2. Yönetici girişi bcrypt (cost 12) hash ile `password_verify()` üzerinden doğrulanır ve giriş denemeleri hız sınırlanır; kimlik `.env`'den okunur, düz metin parola saklanmaz.
8.3. Form uçları CSRF, hız sınırı ve sunucu doğrulaması taşır; genel API ucu `csrf` GET ve `iletisim` POST'u sunar; hata mesajı Türkçe ve iç ayrıntısızdır.
8.4. Talep deposu SQLite'tır (`sqlite3`; yoksa `pdo_sqlite` yedeği), çalışma zamanında üretilir ve sürüme girmez; erişim tek bağlantı yardımcısı ve veri katmanından yapılır.
8.5. `config.php` tek yapılandırma girişidir: .env yükleyici, bağlantı, `e()` kaçışı, CSRF üretimi/doğrulaması, oturum ve ömrü, günlük; mbstring yedeği ayrı uyumluluk dosyasındadır.
8.6. `.htaccess` sırları, dotfile'ları ve hassas uzantıları kapatır; dahili dizinlere yalnız beyaz listeli uçlar açıktır; CSP, HSTS, nosniff, X-Frame-Options, Referrer-Policy, Permissions-Policy ve COOP/CORP başlıklarını basar.
8.7. Ayrıntılar: references/form-guvenlik.md ve references/veri-tabani.md.

## 9. PWA ve dağıtım

9.1. PWA kabuğu üç dosyadır: `manifest.json`, servis işçisi (gezinmede ağ-önceli, çevrimdışıyken çevrimdışı sayfası) ve çevrimdışı sayfa.
9.2. Dağıtım git tabanlıdır: panel oturumu + POST + CSRF ile tetiklenir; GitHub kancası HMAC-SHA256 imzasıyla doğrulanır; CLI modu durum/önizle/güncelle/geri-al komutlarını sunar.
9.3. Dağıtım betiği kodu çeker; kanca kodu çekmiyorsa yayın kapanmaz (0.7); sunucu log görüntüleme geçidi yönetici oturumu ister.
9.4. Yayın anında canlı çıktı gerçek tarayıcıyla kontrol edilir (0.7); deploy sonrası kimlik 0.8'e göre saklanır.

## 10. Doğrulama ve mod sözleşmesi

10.1. Geliştirme varsayılandır: `npm run build:css`, `php -l` ve tarayıcı kontrolü; yerel önizleme `php -S 127.0.0.1:8099 -t .` ile `/?page=<rota>` üzerinden yapılır; her mikro değişiklikte tam release testi çalıştırılmaz.
10.2. PHP birim test koşucusu varsayılan değildir; doğrulama sözdizimi, sözlük denetimi ve sayfa duman testiyle yapılır; `test/` ve `cache/` sürüm dışıdır.
10.3. Geliştirmede form ucu iskeleti CSRF ve sunucu doğrulamasıyla birlikte kurulur; gerçek gönderim testi zararsız test adresi ve test veritabanıyla yapılır.
10.4. Release/prod kapıları yalnız risk sınıfı veya açık yayın isteğiyle açılır; kapı listesi references/kabul-kapilari.md dosyasındadır.
10.5. Release kapsamı: HTTPS/HSTS, CSP, sıkıştırma, lab CWV ölçümü ve varsa alan verisi, robots/sitemap, dizin erişim testi, yedek ve geri dönüş adımı, sürüm/API doğrulaması.
10.6. Ortamlar ayrıdır: dev, staging ve prod farklı yapılandırma kullanır; prod'da debug kapalıdır ve hata sunucu loguna yazılır.
10.7. Sürüm damgası `vYYYYMMDDHHMM` biçimindedir: küçük v öneki ve on iki haneli yıl-ay-gün-saat-dakika; nokta, tire, alt çizgi, iki nokta ve boşluk kullanılmaz. Damga dağıtım betiğinde yayın anında bir kez üretilir, çalışma anında hesaplanmaz, elle yazılmaz ve düzeltilmez. Bilgi/hakkında sayfasındaki sürüm satırı, release kaydı ve aynı adlı tag birebir aynı değeri taşır; farklıysa yayın kabul edilmez.

## 11. Sınır ve referanslar

11.1. Sınır: oturumlu tam panel uygulaması mimarisi, SPA mimarisi ve estetik dil bu becerinin dışındadır; erişilebilirlik, Türkçe imlâ ve veri/güvenlik değişmezleri her durumda bağlayıcıdır. Sitenin yaratıcı yönü, metni ve medyası bu becerinin dışındadır; estetik dil yalnız kullanıcı sp-zen-dizayn'ı istediğinde o becerinin alanındadır.
11.2. Referanslar tetiklendiğinde tam okunur: yapi (canlı referans uygulamanın güncel yapı haritası), varlik-ve-butce (barındırma, dizin, stil/JS/font/görsel bütçesi, önbellek), seo (indeksleme, yapısal veri, sitemap, AI keşif), form-guvenlik (form, CSRF, panel, e-posta, sır, başlıklar), veri-tabani (SQLite talep deposu, göç, KVKK), kabul-kapilari (release kapıları).
11.3. Şüphede kalınan her sürüm, API veya davranış çalışma anında doğrulanır; doğrulanamayan bilgi "doğrulanmalı" etiketiyle teslim edilir.
11.4. Teslimde hangi referansların okunduğu ve hangi kapıların çalıştığı komut ve özet çıktıyla kanıtlanır.
