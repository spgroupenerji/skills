---
name: sp-php-spa-donusumu
description: "Yalnız kullanıcı manuel tetiklerse yükle: PHP sayfa/API yapısını derlemeli SPA'ya dönüştür: rota eşleme, JSON API, oturum/CSRF, kesintisiz geçiş. Kullan: PHP'yi SPA'ya çevir. Kullanma: sıfırdan SPA, tasarım."
version: "v202701020207"
---

# sp-php-spa-donusumu

## Yükleme koşulu

Bu beceri yalnız kullanıcı manuel tetiklediğinde yüklenir: kullanıcı beceriyi adıyla çağırdığında veya açıkça bu alanda çalışma istediğinde. Kullanıcı istemeden, başka bir becerinin önerisi veya `composes` bağımlılığıyla otomatik yüklenmez.

Sunucuda render edilen PHP yapısını (`index.php` kabuğu + `sayfa/<kod>.php` + `api.php` / `api/<kod>_api.php`) aynı ürünün derlemeli SPA teslimine dönüştürür: istemci kaynağı `spa/` altında (Vite + React), derleme çıktısı kök `index.html` + `public/`, API `api.php` ve PHP işleyicileri, veri katmanı ve varsa `python_daq/` korunur. Node yalnız derleme zamanındadır; sunucuda Node süreci çalışmaz. Hedef ağaç ve ad sözleşmesi `sp-kod-dizin-yapisi` becerisindeki derlemeli SPA yapısıdır.

## 0. Değişmezler

0.1. Kaynak kod tek doğruluk kaynağıdır; önce mevcut ağaç ve rota envanteri çıkarılır, varsayımla dönüşüm yapılmaz.
0.2. Veri katmanı, oturum kimliği ve yetki modeli değişmez; ikinci API katmanı veya ikinci kimlik sistemi kurulmaz.
0.3. Oturum, CSRF, yetki ve girdi doğrulaması sunucuda kalır; istemci doğrulaması yalnız deneyim içindir.
0.4. Eski `sayfa/` dosyası, rota ve API paritesi kanıtlanmadan silinmez; kullanılmayan hale gelen include ve betikler aynı değişiklikte temizlenir.
0.5. Geri dönüş tek adımdır: dönüşüm ayrı commit'lerde ilerler, kesme öncesi son çalışan commit rollback hedefidir; sunucuda elle dosya geri alınmaz.
0.6. Sırlar `.env` dosyasında kalır; derleme çıktısına ve istemci paketine sızmaz.

## 1. Envanter ve eşleme (kod yazmadan önce)

1.1. Rota envanteri: `index.php` içindeki rota haritası (`$sayfaYapisi`), `sayfa/` dosyaları, dinamik slug çözümü, eski 301 yönlendirmeleri ve `.htaccess` rewrite'ları tek tabloya yazılır: eski URL | kaynak dosya | yetki | veri kaynağı | kullanılan API uçları.
1.2. API envanteri: `api/<kod>_api.php` işleyicileri, `handle_<kod>_api` fonksiyonları, eylem adları, girdi/çıktı alanları ve hata durumları listelenir.
1.3. Kabuk envanteri: `index.php` kabuğu, `sidebar/` menüsü, `js/app.js` ve sayfa betikleri, `css/` stilleri, `data/` görselleri, çeviri anahtarları; SPA'da hangi bileşene/dosyaya gideceği yazılır.
1.4. Eşleme tablosu: `sayfa/<kod>.php` → `spa/sayfa/<Kod>.tsx` (rota yolu mümkünse aynı kalır), ortak kabuk → `spa/App.tsx`, menü → tek katalog modülü, `js/` betikleri → bileşen içi davranış, `css/` → `spa/stil.css` + Tailwind sınıfları, `data/` ve medya → `assets/`.
1.5. Karar kapısı: `merkez.php` / yönetim paneli gibi ayrı yüzeyler SPA içine sokulmaz; ayrı PHP yüzeyi olarak kalır (kendi oturum/CSRF bağlamı) veya ayrı iş olarak taşınır.
1.6. Ayrıntı ve tablo şablonu: [references/donusum-adimlari.md](references/donusum-adimlari.md).

## 2. Hedef dizin ve kaynak taşıma

2.1. `spa/` altında Vite kökü kurulur: `index.html`, `main.tsx`, `App.tsx`, `ortak.tsx`, `stil.css`, `sayfa/`. Sunucu kaynaklı sayfa HTML'i bileşen ağacına bölünür; iş kuralı ve veri erişimi istemciye kopyalanmaz.
2.2. `index.php`'nin kabuk üretimi kalkar; SPA derleme çıktısı kök `index.html` + `public/` dizinidir; `assets/` elle konan medya olarak kalır. `public/` dizinine elle dosya konmaz; `build.emptyOutDir=false`.
2.3. Stil: sınıflar `.tsx` içinde yazılır, `spa/stil.css` yalnız `@import "tailwindcss";` taşır; gerekli stiller `@tailwindcss/vite` ile derlenir; CDN yoktur. Sunucuda derleme yoktur.
2.4. `js/app.js` içindeki CSRF sarmalayıcı ve API istemcisi `spa/` içindeki tek istemci modülüne taşınır; modül içi ikinci fetch/kaçış kopyası üretilmez.
2.5. Çeviri anahtarları varsa mevcut sözlük dosyaları korunur; istemci yükleyici aynı anahtar sözleşmesini kullanır. PWA kabuğu (`manifest.json`, `sw.js`, `offline.html`) gerekiyorsa yeni fallback kuralıyla birlikte doğrulanır.

## 3. API ve oturum geçişi

3.1. `api.php` ve `api/<kod>_api.php` işleyicileri korunur; SPA uçları `/api/*` üzerinden aynı işleyicilere bağlanır. `api.php` modül çözümü, oturum denetimi ve CSRF doğrulamasına devam eder.
3.2. Her uç için metot, yol, girdi şeması, çıktı şeması ve hata kodları sözleşmede yazılır; istemci bu sözleşmeden tiplenir (`any` yok), cevap çalışma anında doğrulanır.
3.3. Tek zarf kullanılır: başarı verisi; hata kodu, mesaj ve alan listesi. HTTP durumu ile uygulama kodu uyumludur: oturum yok 401, yetki yok 403, doğrulama 422, bulunamadı 404.
3.4. Oturum çerezi HttpOnly, Secure ve SameSite; aynı origin (CORS yok). CSRF belirteci bootstrap ucuyla okunur ve durum değiştiren her istekte başlıkla taşınır; eksik veya geçersiz belirteç 403 döner.
3.5. `api/` altındaki işleyiciler sayfa/API eşleşme kuralıyla yaşar; SPA rotası karşılığı olmayan işleyici ya gerçek bir uca bağlanır ya da silinir. Headless modül listesi açıkça korunur.

## 4. Yönlendirme, yayın ve kesme

4.1. `.htaccess` sırası: hassas dosya/dizin reddi → `/api/*` → `api.php` → gerçek dosya/dizin → GET/HEAD fallback → kök `index.html`. Fallback yalnız GET/HEAD içindir; POST/PUT/PATCH/DELETE fallback'e düşmez. Doğrudan `/api.php` 403 döner; bilinmeyen `/api/*` JSON 404; eksik varlık 404.
4.2. Deny ve beyaz liste: `spa/`, `python_daq/`, `log/`, `veri/`, `.env`, `config.php`, `package.json`, `tsconfig*.json`, `vite.config.*` HTTP'den 403; PHP çalıştırma beyaz listesi yalnız `api.php`, `deploy/deploy.php`, `seo/sitemap-generator.php` ve (varsa) ayrı panel girişidir.
4.3. Yayın tek komuttur (`npm run yayin`): `public/` temizlenir, build çalışır, kök çıktı ve `spa/` stage edilir. Çıktı depoda izlenir; sunucu yalnız commit çeker, sunucuda build/npm/Node adımı yoktur.
4.4. Eski URL'ler 301 ile yeni SPA rotasına eşlenir; derin bağlantılar 200 döner. SEO yüzeyi varsa sitemap/meta/JSON-LD kararı ayrıca kayda geçer; sunucu-render SEO avantajı kayboluyorsa kullanıcıya açıkça bildirilir.
4.5. Kesme sırası: parite matrisi yeşil → eski `sayfa/` ve ölü include'lar silinir → `index.php` kabuğu kaldırılır → commit + push → kanca `git merge --ff-only` → canlı duman testi. Sıra atlanmaz.
4.6. Geri dönüş: kesme commit'i `git revert` ile geri alınır ve push edilir; `git push --force` ve geçmiş yeniden yazımı yasaktır.

## 5. Doğrulama (kesme kapısı)

- [ ] `npm run yayin` hatasız; ikinci koşu çalışma ağacında fark bırakmıyor.
- [ ] Rota paritesi: envanterdeki her eski URL ya aynı yolda 200 ya da 301 ile eşlenmiş hedefte 200.
- [ ] Derin bağlantı 200; `/api/*` PHP'ye gidiyor; bilinmeyen `/api/*` JSON 404; eksik varlık 404.
- [ ] CSRF'siz POST 403; oturumsuz korumalı uç 401; yetkisiz istek 403.
- [ ] Deny probu: `spa/main.tsx`, `.env`, `config.php`, `log/`, `python_daq/` 403; doğrudan `/api.php` 403.
- [ ] `php -l` hatasız; etkilenen API uçları için başarı ve hata durumu smoke testi geçti.
- [ ] Eski `sayfa/` ve kullanılmayan include/betik kalmadı; referanslar güncel.
- [ ] Rollback commit'i ve canlı duman listesi kayıtta.

Ayrıntı: [references/kabul-kapilari.md](references/kabul-kapilari.md).

## 6. Sınır ve references

6.1. Sınır: sıfırdan SPA kurulumu ve hedef ağaç `sp-kod-dizin-yapisi`, yapısal UI `sp-dizayn-web-uygulama`, estetik dil `sp-zen-dizayn` alanındadır; bu beceri yalnız PHP yapısından dönüşümü bağlar.
6.2. References: [donusum-adimlari](references/donusum-adimlari.md), [kabul-kapilari](references/kabul-kapilari.md).
