# php-python-panel — PHP + Python web uygulaması dizin sözleşmesi

> Bu dosya `sp-kod-dizin-yapisi` becerisinin oturumlu PHP panel + Python arka plan veri servisi yapısının ayrıntısıdır. Kaynak kod tek doğruluk kaynağıdır.

## 1. Girişler ve istek akışı

1.1. `index.php` web kabuğu ve `?page=<kod>` yönlendiricisidir: oturumu ve zaman aşımını denetler, `logout` kodunu karşılar, `$admin_yonetici_pages` listesini yetkiye göre daraltır ve `sayfa/<kod>.php` dosyasını kabukla (sidebar + sayfa kütüphaneleri) birlikte yükler. `info` ve `yasal` kabuk dışında kendi HTML'ini verir.
1.2. `login.php` oturum açma ekranıdır (`?page=login` yedeği); parola bcrypt cost 12 hash ile `password_verify()` üzerinden doğrulanır, giriş denemeleri hız sınırlanır.
1.3. `api.php` API kapısıdır: oturum ve CSRF denetimi, `islemLoguKancasiKur()` denetim kaydı, `api/<kod>_api.php` dosyasının yüklenmesi ve `handle_<kod>_api($pdo, $input)` çağrısı. `api.php` ve `index.php` dosya adı kuralını türetir; ikinci bir kayıt listesi tutulmaz.
1.4. `config.php` `.env` yükleyici, PDO bağlantısı ve yeniden bağlanma, oturum, CSRF, hız sınırı, kapsam ve ortak yardımcıları taşır.

## 2. Modül çözümü ve ad sözleşmesi

2.1. Modül çözümü üç koşulla yapılır: `/^[a-z][a-z0-9_]*$/` desenine uyum, `api/<modül>_api.php` dosyasının varlığı, `sayfa/<modül>.php` varlığı ya da modülün `$headless_moduller` açık listesinde olması (yalnız `bildirim`). Eşleşmeyen istek "Geçersiz modül" ile reddedilir.
2.2. API dosyası `handle_<kod>_api($pdo, $input)` fonksiyonunu tanımlar ve `$input` dizisini doğrudan okur; merkezî şema doğrulayıcı yoktur, alan doğrulaması işleyicinin sorumluluğundadır.
2.3. Sayfa ile API aynı `<kod>` adını taşır: `sayfa/tanim.php` ↔ `api/tanim_api.php`. Başka dosya tarafından include edilen yardımcı API dosyaları (ör. `api/profil_api.php` içinden yüklenen `profil_telegram_api.php`) rota değildir ve `sayfa/` karşılığı yoktur.
2.4. `sayfa/` ve `api/` yalnız include edilir; doğrudan HTTP çağrısı yapılmaz. Sekmeli sayfalar (`tanim.php`, `sistem_ayar.php`) içeriği `?tab=` parametresiyle `sayfa/` altındaki dosyalardan çözer.

## 3. Katalog, yetki ve denetim

3.1. Rol modeli üç yerde tekrarlanır ve üçü birlikte güncellenir: `index.php` sayfa listeleri (`$allowed_pages`, `$admin_yonetici_pages`, `$yatirimci_izinli_sayfalar`), `api.php` `$admin_only_modules` ve `sidebar/sidebar_config.php` menü öğelerindeki `yetki` dizileri. Tek manifest yoktur.
3.2. `sidebar/sidebar.php` menü çizimi, daraltma, tema/dil ve bildirim panelini taşır; `sidebar/sidebar_config.php` menü/sayfa kataloğunu ve rol süzgecini üretir.
3.3. Yazma yolları `destek/islem_logu.php` üzerinden denetlenir; kapsam fail-closed'dur: okuma listesindeki eylemler loglanmaz, diğer her eylem loglanır. Modül eylemi boşsa kayıt yazılmaz.
3.4. İstemci sarmalayıcı `js/app.js` dosyasıdır: her durum değiştiren isteğe `X-CSRF-TOKEN` başlığı ve gövdeye `csrf_token` ekler, `apiIstek()`, `htmlTemizle()`, bildirim ve global hata dinleyicilerini taşır, servis işçisini kaydeder.
3.5. `destek/` paylaşılan iş mantığıdır: PDF çıktısı (`*_pdf.php`), alarm motoru ve bildirim işçileri, e-posta kuyruğu, geri dönüşüm, log temizliği, tanım/eşleştirme yardımcıları. Arka plan işçileri CLI/cron ile çalışır, HTTP'den çağrılmaz.

## 4. Python veri servisi (`python_daq/`)

4.1. `index.py` ana orkestratördür; `baglanti_yoneticisi.py` Modbus/IEC-104 oturumlarını yönetir. Alt modüller: `istemci/` (protokol istemcileri, simülatör), `isleme/` (akis, eşleştirici), `depo/` (SQLite anlık, veritabanı, Parquet), `destek/` (anlık köprü, DuckDB runner, hava durumu, rapor zamanlayıcı, saat).
4.2. Servis HTTP isteği karşılamaz ve WSGI/Passenger uygulaması değildir; `nohup` daemon olarak çalışır (`daq.pid`, `daq.durdur`). Bir başlatma/durdurma betiği (`destek/daq_yoneticisi.php`) süreci yönetir.
4.3. Veri deposu `python_daq/data/` altındadır (SQLite + wal/shm, Parquet, cache); sürüm dışıdır ve web'e kapalıdır. PHP tarafı DuckDB sorgularını tek runner (`python_daq/destek/duckdb_komutu.py`) üzerinden çalıştırır ve sonucu `data/cache/<sha256>.json` altında önbelleğe alır.
4.4. `python_daq/.env` sürüm dışıdır; bağımlılıklar `requirements.txt` ile sanal ortama kurulur, sistem Python'una kurulmaz. `passenger_wsgi.py` kullanılmaz.

## 5. Log, dağıtım ve çalışma zamanı

5.1. Tüm uygulama logları kök `log/` altındadır: PHP hata (`php-hata-<tarih>.log`, 2 MB), `daq.log` (6 MB, son 5 MB korunur), `daq_hata.log`, `daq_baslat.log`, `deploy.log` (1 MB). `log/.htaccess` doğrudan erişimi 403 ile kapatır; tarayıcıda görme tek yolu `deploy/log_dosya.php` uygulama denetimidir.
5.2. `deploy/deploy.php` panel oturumu + POST + CSRF ile çalışır, GitHub kancasını HMAC-SHA256 ile doğrular, `git merge --ff-only` kullanır, CLI `durum|onizle|guncelle|geri-al` komutlarını sunar; `uploads/` yedeğini zaman damgalı arşive alır.
5.3. `uploads/` depoda yoktur ve kodla oluşturulmaz; sunucuda elle oluşturulur, içine koruma `.htaccess` konur. `data/` statik marka/PWA varlıklarıdır; `.htaccess` bu dizinde `.php|.phtml|.phar` çalıştırmayı kapatır.
5.4. `docs/` geliştirici belgeleri ve saha listeleridir; web'e kapalıdır. `python_daq/` ve `log/` tamamen 403 döner.

## 6. Doğrulama

- [ ] `php -l` tüm değişen PHP dosyalarında hatasız; `python_daq` sözdizimi `destek/test_yollar.php` / Python derleme denetimiyle doğrulandı.
- [ ] Her `sayfa/<kod>.php` için karşılık `api/<kod>_api.php` var veya sayfa API'siz bilinçli bir görünümdür.
- [ ] Bilinmeyen modül isteği "Geçersiz modül"; bilinmeyen sayfa 404 döner.
- [ ] Oturumsuz API isteği 401/403; CSRF'siz yazma 403; yetkisiz rol 403 ve denetim kaydına düşer.
- [ ] `docs/`, `log/`, `python_daq/`, `.env`, `uploads/` HTTP'den 403.
- [ ] DAQ süreci `daq.pid` ile ayakta; `daq.log` güncel; `python_daq/data/` izlenmiyor.
