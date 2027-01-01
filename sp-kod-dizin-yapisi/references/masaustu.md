# masaustu — masaüstü uygulaması dizin sözleşmesi

> Bu dosya `sp-kod-dizin-yapisi` becerisinin Rust/GPUI masaüstü uygulaması yapısının ayrıntısıdır. Arayüz tasarımı `sp-dizayn-masaustu` alanındadır; burada dizin ve bağımlılık sınırı tanımlanır.

## 1. Katman ve dizin sorumlulukları

1.1. `src/ui/` pencere, yerleşim ve bileşenlerdir; SQL, ağ çağrısı, dosya yazma ve alt süreç yoktur. `render` gövdesinde iş kuralı, doğrulama, veri dönüşümü ve G/Ç yoktur; render yalnız durum çizer.
1.2. `src/domain/` alan modeli, doğrulama ve iş kurallarıdır; hiçbir arayüz paketini içe aktaramaz, arayüzden bağımsız ve test edilebilir.
1.3. `src/depo/` SQLite erişimi ve göçlerdir; SQLite paketini yalnız bu modül içe aktarır, paket gömülü derleme özelliğiyle gelir.
1.4. `src/mcp/` MCP araçları, taşıma (sidecar/named pipe) ve UI köprüsüdür; arayüz çizim kodu ve doğrudan SQL içermez, `ui/` altında MCP taşıma kodu bulunmaz.
1.5. Katmanlar arası veri tipli `struct` ve `enum` ile taşınır; `static mut` ve kilitsiz global mutable durum yoktur. Sistem sınırından giren veri doğrulanmadan iç katmana geçemez.
1.6. Bağımlılıklar: arayüz bağımlılığı tek paketle sınırlıdır, ikinci arayüz paketi veya ayrı GPUI çatalı eklenmez; sürümler tam numarayla sabitlenir, `Cargo.lock` depoda izlenir; yeni bağımlılık MIT/Apache-2.0 lisanslı ve gerekçeli olur.
1.7. WebView, gömülü tarayıcı motoru ve JavaScript köprüsü yoktur; arayüz yalnız yerel GPUI çizimiyle üretilir.

## 2. Yürütme, SQLite ve MCP

2.1. UI iş parçacığında veritabanı, ağ ve senkron dosya G/Ç yapılmaz; bu işler GPUI arka plan yürütücüsünde çalışır ve UI ile arasındaki veri sınırlı kapasiteli kanallarla taşınır. UI durumunu yalnız UI tarafı günceller.
2.2. Dış çağrılar katı zaman aşımıyla sınırlıdır; yeniden deneme üst sınır + üstel geri çekilme + rastgele sapma içerir; sürekli başarısız bağımlılık devre kesiciyle kapatılır.
2.3. SQLite açılışta WAL, yabancı anahtar zorlaması ve adlandırılmış bekleme süresi uygular; tek yazıcı ilkesi geçerlidir (tüm yazmalar tek arka plan yürütücüsünden sırayla geçer). Veritabanı yerel diskte tutulur, yol platform veri dizininden çözülür.
2.4. Göçler kod içinde tanımlanır, açılışta atomik uygulanır ve testte doğrulanır; yıkıcı göç öncesi doğrulanmış dosya yedeği alınır, kullanıcıdan Türkçe onay istenir.
2.5. Sorgular hazırlanmış ifadeyle çalışır; `SELECT *` yoktur; listeleme adlandırılmış sabit `LIMIT` taşır; sayfalama keyset ile yapılır; filtre ve sıralama indekslidir (`EXPLAIN QUERY PLAN` ile doğrulanır).
2.6. MCP varsayılanı stdio sidecar + named pipe'dir: istemci sidecar'ı alt süreç başlatır, sidecar pipe ile GUI'ye bağlanır, MCP oturumu GUI sürecinde yaşar. Gömülü Streamable HTTP yalnız loopback + Host/Origin doğrulaması + kimlik doğrulama ile seçilir.
2.7. stdio'da stdout yalnız MCP mesajı taşır; log ve panik çıktısı stderr'e veya dosyaya gider. Araçlar iş akışı düzeyinde, ASCII adlı, Türkçe açıklamalı ve tipli şemalıdır; yazma araçları idempotenttir veya idempotency anahtarı taşır; MCP görevleri UI iş parçacığında çalışmaz.

## 3. Derleme, sürüm ve artefakt

3.1. Tek giriş noktası vardır: `scripts/` altındaki üretim betiği damga, derleme, kopyalama, temizlik ve doğrulamayı yürütür; ikinci betik ve elle zorunlu adım yoktur.
3.2. Sürüm damgası `vYYYYMMDDHHMM` biçimindedir; derleme başlamadan betikte bir kez üretilir. Aynı damga dosya adı, uygulama içi sürüm, Hakkında ekranı ve release kaydında birebir taşınır; koda gömülü ikinci sürüm sabiti yoktur.
3.3. Artefakt `release/<uygulama>_beta-vYYYYMMDDHHMM.exe` adıyla tek dosyadır; geçici ada kopyala, boyut/uzantı doğrula, nihai ada atomik taşı. Her başarılı derlemeden sonra yalnız en güncel artefakt kalır; yeni artefakt doğrulanmadan eski dosya silinmez.
3.4. `release/` geçici çıktıdır; `Cargo.lock` ve kaynak izlenir, `target/` izlenmez. Derleme release profilidir; tempiz yalnız ayrı bayrak ve yazılı gerekçeyle yapılır.
3.5. Hata `Result` ile taşınır; üretim yolunda `unwrap()` yoktur, `expect()` yalnız başlangıçta değişmez kabul edilen ve Türkçe gerekçe taşıyan çağrılarda kullanılır. Kullanıcıya gösterilen hata Türkçe ve eyleme dönüktür; yığın izi, dosya yolu ve SQL ayrıntısı gösterilmez.
3.6. Sırlar yalnız `.env` veya işletim sistemi kimlik kasasından okunur; loglarda parola, token ve kişisel veri maskelenir.

## 4. Doğrulama

- [ ] Geliştirmede `cargo check` ve etkilenen testler yeşil; katman grep'i: `src/ui/` altında SQL/dosya yazma/alt süreç yok, `src/domain/` altında arayüz paketi yok.
- [ ] Release'de `cargo build --release --locked`, `cargo test --locked`, `cargo fmt --check`, `cargo clippy -- -D warnings` yeşil.
- [ ] `release/` altında tek artefakt var; ad, damga biçimi ve uygulama içi sürüm eşit; exe kurulum istemeden çalışıyor.
- [ ] MCP: stdout saflık testi, el sıkışma ve en az bir araç çağrısı; pipe ACL ve HTTP loopback doğrulaması geçti.
- [ ] SQLite: bütünlük kontrolü, göç testi ve `EXPLAIN QUERY PLAN` indeks doğrulaması kayıtlı.
