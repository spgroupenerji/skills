# kabul-kapilari — PHP → SPA dönüşümü kesme kapıları

> Bu dosya `sp-php-spa-donusumu` becerisinin kesme öncesi kanıt kapılarını taşır. Her kapı komut veya gözlem, beklenen sonuç ve tarihle kayda geçer; kanıtsız "tamamlandı" yoktur.

## 1. Geliştirme kapıları

1.1. Dizin kapısı: `git ls-files` çıktısında `spa/`, kök `index.html`, `public/`, `api.php` ve `destek/` beklenen ağaçtadır; `node_modules/`, `log/`, `uploads/`, `veri/`, `.env` izlenmiyor.
1.2. Sözdizimi: değişen PHP dosyalarında `php -l` hatasız; TypeScript derlemesi (`npm run build` / `tsc --noEmit`) hatasız.
1.3. API smoke: envanterdeki her uç için başarı ve hata durumu çağrılır; durum kodu ve zarf sözleşmeye uyar.
1.4. Oturum/CSRF smoke: CSRF'siz yazma 403; oturumsuz korumalı uç 401; yetkisiz rol 403; geçerli belirteçle yazma 200/201.

## 2. Kesme kapıları

2.1. `npm run yayin` temiz çalışır; ikinci koşu çalışma ağacında fark bırakmaz; `public/` yalnız build çıktısıdır.
2.2. Rota paritesi: envanterdeki her eski URL için ya aynı yolda 200 ya da 301 ile eşlenmiş hedefte 200 döner; bilinmeyen SPA rotası fallback ile 200 döner.
2.3. Varlık/yönlendirme: derin bağlantı 200; `/api/*` PHP'ye gider; bilinmeyen `/api/*` JSON 404; eksik varlık 404 (HTML dönmez); doğrudan `/api.php` 403.
2.4. Deny probu: `spa/main.tsx`, `python_daq/index.py`, `log/deploy.log`, `veri/` (varsa), `.env`, `config.php`, `package.json`, `tsconfig.json`, `vite.config.ts` 403.
2.5. PHP beyaz listesi: `api.php` dışındaki iç PHP dosyaları HTTP'de çalışmaz; `deploy/deploy.php` kendi oturum akışına girer.
2.6. Temizlik: eski `sayfa/` dosyaları, kullanılmayan include'lar ve eski istemci betikleri silinmiş; `index.php` kabuk üretimi kalkmış; referanslar güncel.
2.7. Canlı duman: kesme sonrası ana rotalar, giriş/çıkış, bir yazma işlemi ve bir dosya yükleme gerçek tarayıcıda denetlenir; konsol hatası yoktur.
2.8. Geri dönüş hazır: kesme öncesi commit kimliği, `git revert` adımı ve canlı duman listesi kayıtta.

## 3. Kanıt biçimi

3.1. Her kapı satırı: kapı adı | komut/gözlem | beklenen | sonuç | tarih.
3.2. Başarısız kapı varken kesme yapılmaz; kapı atlanmaz, atlanan kapı geçti sayılmaz.
