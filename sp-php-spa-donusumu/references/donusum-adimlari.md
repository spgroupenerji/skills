# donusum-adimlari — PHP yapısından derlemeli SPA'ya geçiş

> Bu dosya `sp-php-spa-donusumu` becerisinin ayrıntılı adımlarını ve eşleme şablonunu taşır. Hedef ağaç `sp-kod-dizin-yapisi` becerisinin derlemeli SPA yapısıdır.

## 1. Envanter tablosu (doldurulmadan kod yazılmaz)

| Eski URL | Kaynak dosya | Yetki | Veri kaynağı | API uçları | Yeni SPA rotası |
| --- | --- | --- | --- | --- | --- |
| `/anasayfa` | `sayfa/anasayfa.php` | herkes | `destek/...` | `api/..._api.php` | `/` veya `/anasayfa` |
| `/is_emri` | `sayfa/is_emri.php` | `operator`+ | tablo | `api/is_emri_api.php` | `/is-emri` |

1.1. `index.php` içindeki rota haritası (`$sayfaYapisi` veya eşdeğeri), `sayfa/` dosyaları, `?page=` parametresi, dinamik slug çözümü ve `.htaccess` rewrite'ları satır satır taranır.
1.2. Her `api/<kod>_api.php` için eylem adları (`islem`), girdi alanları, çıktı şekli ve hata durumları listelenir; `$headless_moduller` açıkça işaretlenir.
1.3. Her sayfanın hangi veri kaynağını ve hangi istemci betiğini/ stilini kullandığı yazılır; ortak kabuk (`index.php` `<head>` + header/sidebar/footer) tek satırda toplanır.

## 2. Kaynak taşıma sırası

2.1. `spa/` iskeleti açılır: `spa/index.html`, `spa/main.tsx`, `spa/App.tsx`, `spa/ortak.tsx`, `spa/stil.css`, `spa/sayfa/`. Rota listesi tek kaynaktır ve sunucu fallback kuralıyla uyumludur.
2.2. Ortak kabuk bileşene dönüştürülür: `<head>` varlıkları Vite girişine, header/footer/sidebar `App.tsx` düzenine, menü `menu.ts` kataloğuna taşınır. Menü görünürlüğü yetki dizisinden türetilir; istemci gizlemesi yetki denetiminin yerine geçmez.
2.3. Sayfalar sırayla taşınır: sunucu HTML'i bileşenlere bölünür, formlar API çağrısına çevrilir, sayfa betikleri bileşen içi davranışa taşınır. Sunucu tarafı koşullu render'lar (oturum/yetki/veri) API yanıtına dönüşür.
2.4. Stil tek kaynaktır: Tailwind sınıfları `.tsx` içinde; `spa/stil.css` yalnız `@import "tailwindcss";`. Eski CSS dosyalarından yalnız gerçekten gerekli kurallar sınıflara çevrilir; `:root` token dosyası ve serbest `<style>` bloğu taşınmaz.
2.5. Görseller/medya `assets/` altına, statik marka/PWA varlıkları `data/` altına korunur; build `assets/` dizinine dokunmaz.

## 3. API eşleme kuralları

3.1. PHP işleyicisi olduğu gibi kalır; SPA `/api/<modül>/<islem>` (veya mevcut `/api/<action>` biçimi) üzerinden aynı `handle_<kod>_api($pdo, $input)` fonksiyonuna ulaşır. `api.php` gövdeyi çözer, oturum + CSRF + modül çözümünü denetler.
3.2. Eski HTML sayfasından form POST'u ile yapılan her işlem bir JSON sözleşmesine çevrilir: metot, yol, istek gövdesi, başarı gövdesi, hata kodları. Sayfa yenileme davranışı yerine istemci yönlendirmesi/geçersiz kılma kullanılır.
3.3. Hata zarfı tektir: `{ kod, mesaj, alanlar? }`; başarı verisi kendi alanında döner. HTTP durumu ile kod uyumludur: oturum yok 401, yetki yok 403, doğrulama 422, bulunamadı 404, beklenmeyen 500 (iç ayrıntı sızmaz).
3.4. Oturum ve CSRF aynı origin çerez tabanlıdır: bootstrap ucu (`GET /api/oturum` veya eşdeğeri) oturum durumu ve CSRF belirtecini döner; istemci belirteci başlıkta taşır. Oturumsuz istekte geri dönüş adresi kaydedilir ve girişe yönlendirilir.
3.5. Yükleme uçları (dosya) `multipart/form-data` ile aynı sözleşmeye girer; sunucu uzantı, MIME ve boyut doğrulamasına devam eder; yükleme dizini sürüm dışı ve script çalıştırmaya kapalı kalır.

## 4. Yönlendirme ve yayın iskeleti

4.1. `.htaccess` yeni sırası: hassas dosya/ dizin reddi → `/api/*` → `api.php` → `-f`/`-d` gerçek dosya → `GET|HEAD` fallback → `index.html`. `spa/`, `python_daq/`, `log/`, `veri/`, `config.php`, `.env`, `package*.json`, `tsconfig*.json`, `vite.config.*` 403.
4.2. Eski URL'ler tek atlamalı 301 haritasıyla yeni rotaya bağlanır; SPA içi geçişler `history.pushState` ile yapılır, tam sayfa yenilenmede fallback devreye girer.
4.3. Yayın: `public/` silinir, build çalışır, kök `index.html` + `public/` + `spa/` stage edilir, commit + push edilir. Sunucu yalnız commit çeker; `build.emptyOutDir=false` ile kök korunur.
4.4. Önbellek: `index.html` önbelleklenmez; `public/` hash'li dosyalar uzun ömürlü; `assets/` medya sürümlü ad veya kısa ömürlü.
4.5. `python_daq/` varsa değişmez; dağıtım sırası servis durdurulur → birleştirme → OPcache temizliği → servis başlatılır.

## 5. Riskler ve geri dönüş

5.1. Çift yüzey riski: `merkez.php` gibi panel ayrı yüzey olarak kalıyorsa `api.php` içindeki oturum/CSRF bağlamı iki yüzey arasında karıştırılmaz.
5.2. Yetki riski: istemci yönlendiricisindeki gizli rotalar güvenlik sınırı değildir; her API ucu sunucuda rol denetimi yapar.
5.3. SEO riski: sunucu-render sayfaların yerini istemci render alıyorsa meta/JSON-LD/sitemap etkisi kayda geçer; gerekirse prerender veya statik meta kararı ayrı iş olarak açılır.
5.4. Kesme öncesi son çalışan commit rollback hedefidir: `git revert <kesme-commit>` + push; sunucuda elle dosya geri alınmaz.
