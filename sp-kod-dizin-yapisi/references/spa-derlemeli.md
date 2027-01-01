# spa-derlemeli — derlemeli SPA dizin sözleşmesi

> Bu dosya `sp-kod-dizin-yapisi` becerisinin HTML + PHP API + Python SPA yapısının ayrıntısıdır. Node yalnız derleme zamanındadır; üretimde Node çalışmaz. Kaynak kod tek doğruluk kaynağıdır.

## 1. Model ve dizinler

1.1. Çalışma zamanı üç parçadır: sunucunun kökten sunduğu statik dosyalar, PHP API (`api.php` + `destek/`) ve Python arka plan veri servisi (`python_daq/`). Dördüncü bir çalışma zamanı bileşeni eklenmez.
1.2. Yayın yüzeyi depo köküdür: derleme çıktısı doğrudan kök `index.html` ve kök `public/` dizinine yazılır; sunucu derleme yapmaz, yalnız commit çeker. Build çıktısı depoda izlenir.
1.3. Kaynak `spa/` altındadır ve Vite köküdür: `spa/index.html` giriş kabuğu, `spa/main.tsx`, `spa/App.tsx`, `spa/ortak.tsx`, `spa/stil.css`, `spa/sayfa/`. Kök `index.html` yalnız derleme çıktısıdır; iki giriş aynı yola yazılmaz.
1.4. `public/` ayrılmış çıktı dizinidir (`build.assetsDir`): yalnız build yazar, elle dosya konmaz. `assets/` elle konan medya dizinidir (görsel, video); build buraya yazmaz ve buradan silmez, içerik git'te izlenir.
1.5. `build.emptyOutDir` açıkça `false` olur; kök dizin hiçbir koşulda boşaltılmaz. Bayat hash'li dosyalar yayın adımının silme işiyle temizlenir.
1.6. Yayın tek komuttur (`npm run yayin`): `public/` silinir, build çalışır, kaynak ve kök çıktı birlikte stage edilir; elle dosya kopyalanmaz. Aynı lockfile ve komut aynı çıktıyı verir.
1.7. `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts` kökteki tek derleme zinciridir; `node_modules/` sürüm dışıdır. Build-time ortam değişkenleri yalnız kamuya açık değerleri taşır; sırlar PHP tarafındadır.

## 2. Yönlendirme ve erişim sınırı

2.1. `.htaccess` sırası: yasak yollar/dosyalar → `/api/*` → `api.php` → gerçek dosya/dizin → GET/HEAD fallback → kök `index.html`. Sıra değiştirilmez.
2.2. Fallback yalnız GET ve HEAD ile var olmayan yollar için çalışır; POST, PUT, PATCH ve DELETE fallback'e düşmez (404/405). Var olmayan varlık (uzantılı yol veya varlık dizini) `index.html` yerine 404 döner.
2.3. Bilinmeyen `/api/*` yolu PHP tarafında JSON 404 döner; HTML fallback'e düşmez. Doğrudan `/api.php` isteği işlenmez ve 403 döner; API yalnız `/api/*` üzerinden çağrılır.
2.4. Web'den erişilemez yollar: `spa/`, `python_daq/`, `log/`, `veri/`, `deploy/.env`, `.env`, `config.php`, `package.json`, `tsconfig*.json`, `vite.config.*`, `requirements.txt`, `*.sqlite*`, `*.parquet`.
2.5. PHP çalıştırma beyaz listesi: `api.php`, `deploy/deploy.php`, `seo/sitemap-generator.php` ve (varsa) ayrı panel girişi (`merkez.php`). Diğer PHP dosyaları yalnız include edilir.
2.6. `index.html` önbelleklenmez; `public/` altındaki hash'li dosyalar uzun ömürlü ve immutable sunulur; `assets/` medyası sürümlü ad veya kısa ömürle sunulur.

## 3. API, oturum ve güvenlik

3.1. `api.php` oturumu ve CSRF'i doğrular, modül/eylem çözümünü yapar ve `destek/` altındaki işleyicileri çağırır. Her uç için metot, yol, girdi şeması, çıktı şeması ve hata kodları önceden yazılır; istemci bu sözleşmeden tiplenir (`any` yok), cevap çalışma anında doğrulanır.
3.2. Tek zarf biçimi kullanılır: başarı verisi; hata kodu, mesaj ve alan listesi. HTTP durumu ile uygulama kodu uyumludur: oturum yok 401, yetki yok 403, doğrulama 422, bulunamadı 404.
3.3. React ve API aynı alan adındadır; CORS yapılandırılmaz, same-origin dışı istemci kabul edilmez. Oturum çerezi HttpOnly, Secure ve SameSite ile ayarlanır; girişte oturum kimliği yenilenir.
3.4. Durum değiştiren her istekte CSRF belirteci zorunludur; belirteç oturuma bağlıdır, başlıkla taşınır ve sabit zamanlı doğrulanır; eksik veya geçersiz belirteç 403 döner.
3.5. Girdi doğrulaması sunucuda zorunludur; şema dışı gövde 400/422 döner. Sırlar yayın çıktısına girmez; API anahtarları PHP tarafındadır.
3.6. Ayrı panel yüzeyi (`merkez.php`) SPA ile aynı sayfada karışmaz ve kendi oturum/CSRF bağlamını korur; SPA belirteci panele, panel belirteci SPA'ya geçmez.

## 4. Stil, Python servisi ve doğrulama

4.1. Stil kaynağı build'e girer: `.tsx` içinde Tailwind CSS sınıfları kullanılır, `spa/stil.css` yalnız `@import "tailwindcss";` taşır ve `@tailwindcss/vite` ile derlenir; CDN stil/script/font yoktur.
4.2. `python_daq/` ayrı süreçtir ve LiteSpeed/PHP içinde çalışmaz; HTTP karşılamaz, veriyi aynı sunucudaki depoya yazar, PHP oradan okur. `python_daq/data/` sürüm dışıdır; servis daemon olarak çalışır ve log `log/` altındadır.
4.3. Dağıtım: `npm run yayin` → commit → push → kanca `git merge --ff-only` → servis başlatma → canlı duman testi; sunucuda build, npm ve Node adımı yoktur. Rollback önceki yayın commit'idir (`git revert` + push).
4.4. Doğrulama kapısı:

- [ ] `npm run yayin` hatasız; ikinci koşu çalışma ağacında fark bırakmaz;
- [ ] derin bağlantı 200; `/api/*` PHP'ye gider; eksik varlık 404; bilinmeyen API yolu JSON 404;
- [ ] CSRF'siz POST 403; oturumsuz korumalı uç 401; yetkisiz istek 403;
- [ ] deny probu: `spa/main.tsx`, `package.json`, `config.php`, `log/deploy.log`, `python_daq/index.py` 403;
- [ ] doğrudan `api.php` 403; diğer PHP dosyaları çalışmaz;
- [ ] bundle bütçesi ölçüldü; kanca ping/push doğrulandı; canlı commit güncel.
