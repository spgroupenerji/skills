# Veri Tabanı (SQLite Talep Deposu)

Bu dosya sp-mimari-web-site gövdesinin "Panel, form, veri ve güvenlik" bölümünü açar: tanıtım sitesinin talep/lead deposu olarak SQLite kullanımını, bağlantı, şema, sorgu, yedek ve KVKK kurallarını tanımlar. Oturum PHP oturum yönetimindedir; içerik verisi veritabanında değildir. Motor sürümü ve API davranışı çalışma anında doğrulanır.

## 1. Kapsam

1.1. Veritabanı yalnız talep/lead verisi için açılır; kategori, hizmet, blog ve ürün içerikleri PHP veri dosyalarında tutulur.
1.2. Veritabanı gerektirmeyen içerik veri dosyasında tutulur; içerik saklamak için veritabanı açılmaz.
1.3. Kullanıcı hesabı ve kayıt yoktur; tek yönetici .env kimliğiyle panele girer, oturum PHP oturum katmanındadır.
1.4. Veritabanı kararı proje kaydına gerekçesiyle yazılır; gerekçesiz katman eklenmez.

## 2. Motor ve bağlantı

2.1. Motor SQLite'tır; depo dosyası `veri/` altında tutulur, ilk çalıştırmada sunucuda üretilir ve sürüm kontrolüne girmez.
2.2. Bağlantı tek yardımcıdan kurulur: `sqlite3` eklentisi birincil, kurulu değilse `pdo_sqlite` yedeği kullanılır.
2.3. Bağlantı ve sorgu hataları istemciye gösterilmez; genel Türkçe hata döner, ayrıntı sunucu loguna yazılır.
2.4. Depo dosyası web erişimine kapalıdır; dizin koruması .htaccess ile garanti edilir ve release'te canlı istekle doğrulanır.
2.5. Harici veritabanı aracı varsayılan değildir; bakım panel arayüzü ve CLI üzerinden yapılır.

## 3. Şema

3.1. Tablo ve kolon adları ASCII snake_case'tir; Türkçe karakter, boşluk ve büyük harf içeren tanımlayıcı yasaktır.
3.2. Her tabloda birincil anahtar bulunur; zorunlu alanlar NOT NULL ve varsayılan değerle tanımlanır.
3.3. Tarih ve saat kolonları UTC tutulur; yerelleştirme gösterim katmanında yapılır.
3.4. Şema kurulumu PHP içinde tanımlıdır ve ilk çalıştırmada uygulanır; Türkçe metin saklama ve karşılaştırma testle doğrulanır.
3.5. Şema değişikliği yalnız numaralı göç ile yapılır; üretimde elle ALTER yasaktır.

## 4. Sorgu ve bütünlük

4.1. Tüm sorgular hazırlanmış deyimle çalıştırılır; SQL metnine değer birleştirme yasaktır.
4.2. SELECT * yasaktır; yalnız kullanılan kolonlar listelenir, döngü içinde ayrı sorgu yazılmaz.
4.3. Liste sorgularında LIMIT zorunludur; üst sınırı olmayan sorgu yayına alınmaz.
4.4. WHERE koşulu indeksli kolonda kurulur; kolon üzerinde fonksiyon ve baştan jokerli LIKE yasaktır, karmaşık sorgu EXPLAIN ile doğrulanır.
4.5. Birden fazla tabloyu etkileyen yazma tek transaction içinde yürütülür; hata durumunda ROLLBACK zorunludur.
4.6. Transaction içinde ağ çağrısı, dosya işlemi ve e-posta gönderimi yapılmaz; eşzamanlı güncelleme version kolonuyla korunur.

## 5. Göçler

5.1. Tüm şema değişiklikleri numaralı göç dosyasıyla ve sürüm kontrolünde yapılır.
5.2. Her göç dosyası tek yapısal değişiklik içerir ve geri alma adımını belgeler.
5.3. *.sql dosyaları depoda izlenmez; şema kurulumu ve göçler .php olarak tutulur.
5.4. Göç çalıştırıcısı minimal PHP betiğidir; uygulanan göçleri kaydeder, tekrar çalıştırmaz ve hata durumunda durur.
5.5. Göç önce kopya veritabanında denenir; üretimde yedek ve onay sonrası çalıştırılır.

## 6. Yedek ve geri yükleme

6.1. Yıkıcı işlem ve göç öncesi depo dosyasının yedeği alınır; geri yükleme bir kez denenerek kanıtlanır.
6.2. Onay kaydı olmadan yıkıcı göç çalıştırılamaz.
6.3. Yedekler şifreli ve web erişimi dışında saklanır; saklama süresi tanımlıdır.

## 7. Lead verisi ve KVKK

7.1. Form yalnız amaca gerekli alanları toplar; özel nitelikli kişisel veri ve kart bilgisi tanıtım formunda toplanmaz.
7.2. Lead saklama süresi aydınlatma metninde belirtilir; süre sonunda kayıt silinir veya anonimleştirilir.
7.3. Amaç, hukuki sebep ve saklama süresi belgelenmeden veri toplanamaz.
7.4. Kişisel veri içeren alanlar loglarda maskelenir; form gövdesi ve e-posta içeriği loga yazılmaz.
7.5. Silme ve anonimleştirme işi tanımlı ve test edilmiştir; süre sonu işi elle hatırlamaya bırakılmaz.

## 8. Erişim katmanı

8.1. Veritabanı erişimi yalnız veri katmanından yapılır; şablon ve sunum dosyalarında SQL bulunamaz.
8.2. Veri katmanı parametre alır, deyimi kurar ve sonucu döner; hata domain hatasına çevrilir.
8.3. Veritabanı hatası istemciye gösterilmez; kullanıcıya genel Türkçe mesaj döner.
8.4. Sorgu ve şema değişikliği aynı değişiklikte ele alınır; şema ile kod arasında sürüm uyuşmazlığı bırakılmaz.

## 9. Doğrulama

9.1. Şema denetimi kopya veritabanında yapılır: birincil anahtar, NOT NULL ve indeks kontrolü.
9.2. EXPLAIN planında kritik sorgularda tam tablo taraması kalmamıştır.
9.3. git ls-files çıktısında .sql ve depo dosyası yoktur; göçler kopya veritabanında çalışmıştır.
9.4. Yedekten geri yükleme bir kez kanıtlanmıştır; loglarda kişisel veri bulunmaz.
9.5. Motor sürümü ve bağlantı modu (sqlite3/pdo_sqlite) çalışma anında doğrulanır; varsayım yapılmaz.
