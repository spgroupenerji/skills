# Varlık, Barındırma ve Bütçe

Bu dosya sp-mimari-web-site gövdesinin "Giriş noktaları, rotalar ve dizin düzeni", "Stil, font ve varlık katmanı" ve "İstemci katmanı" bölümlerini açar: dizin düzeni, erişim kuralları, sunucu üretimi, stil/JS/font/görsel bütçesi, önbellek ve dağıtım. Sürüm, API ve barındırıcı davranışı varsayılmaz; her biri çalışma anında doğrulanır.

## 1. Barındırma ve ortam

1.1. Site tek web kökünden yayınlanır; çalışma zamanı dosyası kök dışına yazılmaz, yazılabilir alanlar veri/, log/, cache/ ve uploads/ dizinleridir ve hepsi HTTP erişimine kapalıdır.
1.2. HTTPS zorunludur; HTTP isteği 301 ile HTTPS'e yönlendirilir, sertifika yenileme izlenir.
1.3. Sunucu güncel HTTP sürümünü ve Brotli (yoksa gzip) sıkıştırmayı sunar; destek ve yapılandırma anahtarları barındırıcı belgesinden doğrulanır.
1.4. PHP dalı proje kaydında sabitlenir; sürüm ve destek takvimi çalışma anında resmî kaynaktan doğrulanır; dinamik sürüm etiketi kullanılmaz.
1.5. PHP framework'süzdür; rota, panel, SEO üretimi ve veri katmanı da PHP'dedir; Composer ve ORM varsayılan değildir, gerekçesiz eklenmez.
1.6. Üretimde hata görüntüleme kapalıdır; hata ayrıntısı yalnız sunucu loguna yazılır, istemciye genel Türkçe mesaj döner.
1.7. Ortam değişkenleri ve sırlar .env veya secret manager'dan okunur; .env web kökünde değilse de erişime kapalıdır ve sürüm kontrolünde izlenmez.

## 2. Dizin düzeni ve erişim

2.1. Kök düzeni: index.php, merkez.php, api.php, config.php, robots.txt, .htaccess, PWA kabuğu (manifest.json, sw.js, offline.html), css/, js/, webfonts/, sayfa/, destek/, dil/, seo/, deploy/, veri/, log/, cache/, uploads/, docs/.
2.2. `css/` derleme girişini (tailwind-kaynak.css) ve tek derleme çıktısını (site.css) tutar; ikon, bildirim ve dil seçici stilleri ile panel font stili de burada yereldir.
2.3. `sayfa/` rota ile yüklenen sayfaları, `destek/` veri dosyalarını ve yardımcıları taşır; her ikisine doğrudan HTTP isteği yasaktır; `destek/` altında yalnız beyaz listeli OAuth uçları kök rewrite ile açıktır.
2.4. veri/, log/, cache/, uploads/ ve docs/ web erişimine kapalıdır; .env, .sql ve dotfile'lar doğrudan istenemez, dizin listeleme kapalıdır.
2.5. .htaccess ile en az şunlar yapılandırılır: dizin listeleme kapalı, dahili dizinlere ret ve beyaz listeli uç istisnaları, HTTP'den HTTPS'e 301, sıkıştırma, varlık ve HTML önbellek başlıkları, güvenlik başlıkları.
2.6. Erişim kuralları release'te canlı istekle doğrulanır: sayfa/, destek/, veri/, log/, cache/, uploads/ ve docs/ altındaki bir dosya 403 veya 404 dönmelidir.
2.7. .htaccess yalnız Apache/LiteSpeed uyumlu sunucuda etkilidir; farklı sunucuda eşdeğer yapılandırma proje kaydında yazılır.

## 3. Sunucu üretimi ve PHP kullanımı

3.1. İçerik sayfaları sunucuda tam HTML olarak üretilir; ana içerik JavaScript ile oluşturulmaz.
3.2. Ortak HTML parçaları ve bileşen üreticileri include ile kullanılır; aynı meta, header veya footer sayfalara kopyalanmaz.
3.3. Etkileşim ihtiyacı önce HTML/CSS ile çözülür; gerekiyorsa küçük vanilla JS eklenir, SPA ve istemci tarafı yönlendirici kullanılmaz.
3.4. Veritabanı yalnız talep/lead verisi için açılır (SQLite; references/veri-tabani.md); içerik verisi PHP veri dosyalarında tutulur.
3.5. Yeni bağımlılık eklenmeden önce standart kütüphane veya mevcut yardımcı aranır; zorunluysa gerekçe tek cümleyle yazılır.
3.6. Sayfa başına tek h1 ve semantik yapı korunur; erişilebilirlik değişmezdir, JS kapalıyken de temel içerik ve form etiketleri okunur.

## 4. Stil kaynağı

4.1. Stil doğrudan HTML/PHP şablonlarında Tailwind CSS sınıflarıyla yazılır; derleme package.json'da sabitlenen Tailwind sürümüyle `npm run build:css` komutuyla yapılır: giriş `css/tailwind-kaynak.css`, çıktı sıkıştırılmış tek `css/site.css`; PostCSS yapılandırması, CSS CDN'i (`@tailwindcss/browser` dahil) ve harici `@import` yoktur.
4.2. Özel kabuk, bileşen ve alan stilleri derleme girişinde ve `tailwind.config.js`'de tanımlanır; şablon içinde serbest `<style>` bloğu ve `:root` token dosyası oluşturulmaz; `site.css` yalnız derleme çıktısıdır, elle yazılmaz.
4.3. Derleme çıktısı sunucuda üretilmez; CSS kaynağı değişen her sürümde derleme yeniden çalıştırılır. Kullanılmayan sınıflar derleme sırasında otomatik elenir; `!important` kalıntısı release öncesi temizlenir.
4.4. Varlık sürümlemesi `filemtime` tabanlı `?v=` damgasıyla yapılır; damga dosya değişince değişir ve sürüm bilgisi `X-SP-Surum` yanıt başlığıyla da bildirilir.

## 5. JavaScript bütçesi

5.1. JavaScript vanilla yazılır ve defer ile yüklenir; framework, SPA yönlendirici ve jQuery benzeri kütüphane kullanılmaz.
5.2. Yardımcı kütüphaneler (WebGL, konumlandırma, bildirim, çevrimdışı ikon koleksiyonu, sayaç) `js/` altına self-host edilir; üçüncü taraf betik CDN'i yasaktır.
5.3. Normal sayfa başına toplam JavaScript bütçesi 30 KB gzip'tir; ölçüm transfer toplamından alınır, bütçeyi aşan sürüm kabul edilmez.
5.4. Sinematik sayfa (proje kaydında onaylı WebGL/scroll katmanı) kendi sayfa bazlı bütçesine tabidir; bütçe proje kaydında tanımlanır ve istisna site geneline yayılmaz.
5.5. JS yalnız davranışı güçlendirir; kritik içerik, form etiketi ve gezinme JS'e bağımlı değildir; PJAX gezinmeyi güçlendirir, içeriği üretmez.
5.6. Ölçüm: ağ panelinde sayfa başına JS transferi; release'te gzip/Brotli toplamı bütçeyle karşılaştırılır.

## 6. Font bütçesi

6.1. Yazı tipleri `webfonts/` altından yerel servis edilir; harici font CDN'i ve CSS @import yasaktır.
6.2. Aile seti alan bazındadır: site geneli, dijital ürün alanı ve yalnız yayın paneli ayrı aileler kullanabilir; her aile yalnız kullandığı sayfada yüklenir.
6.3. Her font dosyası preload ve font-display swap taşır.
6.4. Font yüklemesi CLS'ye yol açmaz; fallback metrikleri tanımlanır ve görünür metin font değişiminde kaymaz.

## 7. Görsel ve medya bütçesi

7.1. Görseller AVIF veya WebP sunulur; desteklemeyen tarayıcı için picture içinde geri dönüş biçimi bulunur.
7.2. Her img etiketinde width ve height zorunludur; en-boy oranı belirtilmeyen görsel kabul edilmez.
7.3. LCP görseli sayfa tasarımında belirlenir, fetchpriority ve preload ile yüklenir; ilk görünümde lazy olmaz, katlanma altı görseller lazy taşır.
7.4. Hero video poster ile başlar; preload none, muted, playsinline taşır, sesli otomatik oynatılamaz, mobilde statik görsel sunulur ve kullanıcıya duraklatma denetimi verilir.
7.5. Bütçe aşılırsa dekoratif görsel kaldırılır; LCP görselini küçültmek yerine kompozisyon sadeleştirilir.
7.6. Görsel ve video dosyaları web kökünde statik dizinde tutulur; kullanıcı yüklemeleri `uploads/` altına gider ve yürütülemez; kaynak dosyalar ve ağır ara dosyalar dağıtıma girmez.

## 8. Önbellek ve dağıtım

8.1. Damgalı varlık Cache-Control: public, max-age=31536000, immutable ile sunulur; `?v=` damgası dosya değişince değişir.
8.2. HTML kısa ömürlüdür; form tokenı veya CSP nonce'u taşıyan HTML paylaşımlı önbelleğe alınmaz, gerekirse no-store kullanılır.
8.3. Sıkıştırma Brotli, desteklenmiyorsa gzip ile yapılır; sıkıştırmanın açık olduğu release'te başlıkla doğrulanır.
8.4. sitemap.xml uç betimiyle (24 saat + kaynak mtime önbelleği) üretilir ve sürüm kontrolüne girmez; robots.txt kökte izlenir.
8.5. Dağıtım git tabanlı ve tekrarlanabilir olmalıdır: kod çekme, önbellek temizliği ve başlık kontrolü aynı sırayla yapılır; CLI geri-al adımı bulunur.

## 9. Doğrulama

9.1. Geliştirmede `npm run build:css`, `php -l`, sözlük denetimi (`php destek/dil_kontrol.php`), tarayıcıda sayfa açma ve ağ panelinde bütçe kontrolü yeterlidir; her mikro değişiklikte tam release testi koşulmaz.
9.2. Release'te references/kabul-kapilari.md bölüm 1, 2 ve 5 uygulanır.
9.3. Barındırma sürümü, HTTP sürümü, Brotli ve PHP dalı gibi her iddia çalışma anında doğrulanır; doğrulanamayan "doğrulanmalı" işaretlenir.
