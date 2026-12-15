# sp-core mini-core tasarımı

Tarih: 2026-12-15 · Durum: onay bekliyor · Yaklaşım: mini-core (kullanıcının seçimi)

## 1. Amaç ve gerekçe

Bu depo 9 adet `sp-*` skill'i barındırıyor. Ölçülen mevcut durum (2026-12-15):

- Açıklamalar (`description`) toplamı tahmini **1.041 token** (karakter/4 tahminiyle); en büyüğü
  `sp-mimari-web-spa` tek başına 726 karakter — README'deki 480 karakter sınırı fiilen aşılmış.
- Gövde toplamı ~105 KB, gövde başına 78–155 satır; `references/` toplamı ~814 KB ve tembel yükleniyor.
- Yönlendirme katmanı yok: tetikleyiciler yalnız serbest metin açıklamada; katalog elle tutuluyor;
  doğrulama elle çalıştırılan bir PowerShell parçasından ibaret.

Amaç, `garrytan/gskills`'teki `@gskills/core` mimarisinin (çevrimdışı dizin, tur başına öneri,
oturum bütçesi, `composes:` genişletmesi, `doctor`/bench) bu deponun ölçeğine inmiş hâlini kurmak:
başlangıç token maliyetini düşürmek, gövde yükünü inceltmek ve skill seçimini ölçülebilir yapmak.

## 2. Hedefler / hedef olmayanlar / başarısızlık tanımı

**Hedefler**

- Başlangıçta listelenen açıklama maliyetini 1.041 → ≤500 tahmini token'a indirmek.
- Tek bağımlılıksız `core/sp-core.mjs` ile üretilen deterministik dizin (`index.json`), çevrimdışı
  çözümleyici (`resolve`), doğrulayıcı (`doctor`) ve ölçüm (`bench`) sunmak.
- Kademeli açılımı ölçülebilir kılmak: metadata (liste) → gövde → `references/` (yalnız gerektiğinde).
- Tüm harness'larda çalışmak: hook'lu ortamda tur başına pointer-only öneri, hook'suzda (DSH dahil)
  CLI + kısa yönlendirme snippet'i.

**Hedef olmayanlar**

- gskills'teki GBrain bağlantısı, ücretli model picker, e-posta/takvim özetleri, senkron zamanlayıcı.
- npm paketi olarak yayınlama (dizin formatı ileri uyumlu tasarlanacak; yayın ayrı iştir).
- Mevcut skill'lerin konu içeriğini yeniden yazmak; kapsam yalnız yükleme/yönlendirme katmanıdır.

**Başarısızlık (anti-hedef)**

- Çözümleyici, doğal açıklama eşleştirmesinden kötü çıkarsa core yine de "çalışıyor" sayılmaz:
  bench kapısı (§7) tutmazsa resolver kapatılır, teslim metadata sıkılaştırması olarak kapanır.
- Hook herhangi bir harness'ta oturumu bozarsa (fail-open ilkesi ihlali) entegrasyon geri alınır.

## 3. Kısıtlar ve doğrulanmış gerçekler

Kaynak + tarih ile; doğrulanamayanlar `doğrulanmalı` etiketli (anayasa §7.1).

- **Agent Skills belirtimi** (agentskills.io/specification, 2026-12-15 çekildi): başlangıçta yalnız
  `name`+`description` (~100 token/skill) yüklenir; gövde etkinleşince yüklenir, 5.000 token ve
  500 satır altında tutulması önerilir; `references/` gerektiğinde okunur; dosya başvuruları tek
  seviye derinlikte olur. Frontmatter alanları: name, description (≤1024), license, compatibility,
  metadata (string map), allowed-tools (deneysel).
- **OpenCode skill yükleme** (opencode.ai/docs/skills, 2026-12-15): her model adımında yalnız
  ID+name+description listelenir; `skill` aracı gövdeyi frontmatter'sız ekler, kök dizini ve en çok
  10 destek dosyası örneğini verir. `metadata.opencode/autoinvoke: false` listeden gizler ama ID ile
  açık yüklemeyi açık bırakır.
- **OpenCode plugin hook yüzeyi** (Context7 `/anomalyco/opencode`, dev dalı dokümanı,
  2026-12-15): V2 `ctx.session.hook("context", ...)` sistem metni ekleyebilir; V1
  `experimental.chat.system.transform` ve `chat.message` buna eşlenir. Kurulu sürüm farkı
  uygulama sırasında yoklanacak; hook fail-open olacak.
- **DSH** (bu depo README'sine göre): yalnız `name`+`description` okunur, açıklama 500 karakterde
  kırpılır, keşif tek seviyelidir, kurulum junction zorunludur. DSH resmî dokümanı bu oturumda
  açılmadı → **doğrulanmalı**. Sonuç: frontmatter'a DSH'nin yok sayacağı alan eklenmez.
- **Claude Code / Codex hook biçimi**: gskills dokümanları `UserPromptSubmit` desenini gösteriyor;
  biçimin kendisi uygulama sırasında ilgili harness dokümantasyonundan doğrulanacak → **doğrulanmalı**.
- **gskills'in dürüst sınırları** (kendi README/bench'i): çevrimdışı kelime eşleştiricisi doğru
  skill'de %47–53, gereksiz tetiklemede %44–59 ölçmüş; kendi %70/%20 barlarının altında. Bu yüzden
  resolver körü körüne kopyalanmaz; bench kapısı şarttır.
- **Yerel ortam**: Node v24.22.3, Python 3.14.3 mevcut (2026-12-15). Core dili Node ESM seçildi:
  hook komutları ve OpenCode plugin'i aynı dilde, sıfır bağımlılıkla çalışır.

## 4. Yaklaşımlar

1. **Mini-core (seçilen).** Tek dosyalık ESM çekirdek + üretilen dizin + elle yazılmış metadata.
   gskills mimarisinin 9 skill ölçeğine inmiş hâli; dizin şeması büyümeye uygun.
2. **Tam `@sp/core` npm paketi.** İkili dizin, hook worker'ları, set/seviye/guard/senkron.
   Reddedildi: 9 skill için haftalık ölçek ve kalıcı bakım yükü; ürünleşme kararı yok.
3. **Yalnız metadata sıkılaştırması.** Açıklama kısaltma + gövde bölme, çalışma zamanı kodu yok.
   Reddedildi: "core" isteğinin özü olan yönlendirme/ölçüm katmanı gelmiyor. (Bench kapısı
   tutmazsa teslim yine de bu kapsama düşer — bkz. §2 anti-hedef.)

## 5. Tasarım

### 5.1 Çekirdek dosyası: `core/sp-core.mjs`

Tek dosya, sıfır bağımlılık, hem CLI hem ESM kütüphane (`buildIndex`, `resolveSkills` dışa aktarılır).
Alt komutlar:

- `build` — `sp-*/SKILL.md` frontmatter'ını (yalnız name/description/version; sınırlı parser:
  tırnaklı/tırnaksız/katlanmış değer, 64 KiB üst sınır) ve `core/meta.json`'u okur, deterministik
  sıralı `core/index.json` yazar: her skill için id, kısa açıklama, gövde satır/karakter/tahmini
  token, referans manifesti (yol + boyut), tetik/olumsuz tetik/composes (meta'dan), kaynak özetleri
  (SHA-256) ve bütün dizin özeti. İki ardışık build bayt bayta aynı olmalı.
- `resolve` — `--text "<mesaj>" [--json] [--explain <id>] [--max 5]`. Motor ve puanlama §5.3.
- `doctor` — kapılar: frontmatter biçimi; açıklama ≤480 karakter (depo kuralı, sert kapı) ve
  >240 ise uyarı; sürüm damgası biçimi; katalog (README tablosu) ile dizin eşitliği; dizin tazeliği
  (özetler); referans dosyalarının varlığı ve tek seviye başvurular; gövde ≤500 satır (sert) ve
  ≤5.000 tahmini token (uyarı); başlangıç token toplamı raporu; CRLF uyarısı. Çıkış kodu kapılara göre.
- `bench` — `core/bench/cases.json` üzerinde ölçüm: doğru skill@5 oranı, gereksiz tetikleme oranı,
  başlangıç token öncesi/sonrası. Ayrıca açıklamadan kelime eşleştiren basit bir doğal baz çizgisini
  aynı vakalarda koşup resolver ile karşılaştırır.
  - **Vaka şeması:** `{id, text, expect[], kind}`; `expect` birincil skill id'leridir (boş olabilir =
    hiçbiri beklenmez), `kind ∈ positive|negative|boundary`.
  - **Köken ve döngü koruması (builder çağrısı):** gerçek ileti korpusu yok; vakalar builder tarafından
    README'deki kullanım niyetinden yazılır ancak ikiye ayrılır — *dev* kümesi ayarda kullanılır,
    *heldout* kümesi resolver ilk koşusundan önce dondurulur ve yalnız kapıda koşulur.
  - **Baz çizgisi algoritması:** katlanmış token örtüşmesi; puan = 3×(ad/id örtüşmesi) + 1×(açıklama
    örtüşmesi); en çok 5 öneri, puan > 0 kapısı. Resolver ile aynı vakalar.
  - **Sayım:** hit = `expect`'teki skill birincil top-5 içindeyse; `composes` pointer'ları ne hit ne
    yanlış tetik sayılır; `expect` dışı birincil öneri yanlış tetiktir. Boş `expect`'te her birincil
    öneri yanlış tetiktir.
  - **Kapı kuralı (bağlayıcı):** seviye 0 yalnız şu durumda — doğru@5 <%50 (mutlak taban),
    yanlış tetik >%35 (gürültü tavanı) veya yanlış tetik baz çizgisinden yüksekse. (İlk sürüm
    görece ≥10 puan farkı kuralıydı; baz çizgisi 9 skill'in 5'ini gösterdiği için recall farkı
    yapısal olarak şişiyordu. Kullanıcı kararı 2026-12-15; gerekçe ve sayılar `core/bench/README.md`'de.)
- `hook` — paylaşılan adaptör çekirdeği: stdin'den esnek alan seçimiyle (prompt/text/message,
  session/session_id, cwd) iletiyi alır, `resolve` sonucunu pointer-only bloğa çevirir. Her türlü
  hatada boş çıktı + çıkış 0 (fail-open). Harness zarfı `--harness` ile değişir (§5.5).
- `install` — skill dizinlerini ve `core/` klasörünü hedef harness dizinine junction (desteklenmezse
  kopya) ile bağlar; hook'lu harness'larda `--hook` bayrağıyla ayar dosyasına kendi hook'unu ekler.
  Var olan yabancı hook/ayar asla ezilmez; yedek bırakılır.

Testler: `node --test core/sp-core.test.mjs` — parser fikstürleri (mevcut 9 dosyanın biçimleri),
Türkçe katlama (İ/i, I/ı), olumsuz tetik vetosu, composes döngüsü, oturum tekrarı, fail-open.

### 5.2 Metadata katmanı: `core/meta.json` (elle yazılır, frontmatter'a alan eklenmez)

Skill başına: `triggers[]`, `negative_triggers[]`, `composes[]` (`{skill, mode: required|optional}`),
`manual` (yalnız elle çağrılanlar). Başlangıç eşleşmeleri README "Kullanım" listesinden:

- `sp-mimari-web-site` ↔ `sp-dizayn-web-site` (required, iki yönlü değil; site işinde mimari ana skill,
  dizayn required bağımlılık)
- `sp-mimari-web-uygulama` ↔ `sp-dizayn-web-uygulama`
- `sp-mimari-masaustu` ↔ `sp-dizayn-masaustu`
- `sp-mimari-web-spa` → `sp-dizayn-web-uygulama` (required)
- `sp-gorsel-tedarik` tek başına; `sp-zen-dizayn` `manual: true` (otomatik öneriye girmez,
  açık isimlendirmede bypass ile gösterilir — mevcut kural korunur).

`meta.json` şeması `doctor` ile doğrulanır (bilinmeyen skill id, döngü, 8'den çok kenar = hata).

### 5.3 Resolver puanlama (çevrimdışı, ağ yok)

1. **Türkçe-duyarlı katlama:** küçük harf + İ→i, I→ı düzeltmesi, diakritik duyarsız ikincil anahtar.
2. **Açık isimlendirme bypass'ı:** ileti skill id/adını açıkça içeriyorsa kapı uygulanmadan önerilir.
3. **Puan:** tetik ifadesi birebir geçişi > ad/id örtüşmesi > açıklama anahtar kelime örtüşmesi
   (ağırlıklı); BM25F/n-gram gibi ağır istatistik yok — 9 skill'de gerekmez, bench gösterirse eklenir.
4. **Veto:** `negative_triggers` geçişi skill'i eler (ör. panel skill'ine "tanıtım sitesi" vetosu).
5. **Kapı:** en iyi puan eşiğin altındaysa boş sonuç; küçük sohbet ("teşekkürler") hiçbiri önermez.
6. **composes genişletmesi:** önerilen her skill'in required bağımlılıkları pointer olarak eklenir
   (derinlik ≤2, döngü koruması, tekilleştirme). Gövde yüklenmez; blok yalnız id + yol taşır.
7. **Oturum tekrarı/bütçe:** aynı oturumda önerilen skill tekrar önerilmez; tur başına en çok 5,
   blok ≤400 tahmini token (sabitler kodda, §6.5 ilkesiyle `SCREAMING_SNAKE_CASE`).

Çıktı (varsayılan insan-okur, `--json` makine): öneriler, gerekçe satırları, `--explain` ile
puan kırılımı. Ağırlık ve eşik değerleri bench ile ayarlanır; ilk değerler builder'ın çağrısıdır.

### 5.4 Skill gövdeleri ve açıklamalar

- Açıklamalar yeniden yazılır: hedef ≤240 karakter, sert sınır 480. Biçim:
  "<iş>. Şu durumlarda kullan: <tetik örnekleri>. Kullanma: <sınır>." Anahtar kelime yoğunluğu
  korunur (harness'ın doğal eşleştirmesi de bundan beslenir). `sp-mimari-web-spa` (726) ilk düzeltme.
- Gövde: ≤500 satır ve ≤5.000 tahmini token zaten sağlanıyor (78–155 satır); yalnız kanıtlanmış
  şişkin bölümler `references/`'a taşınır. Her gövdenin sonuna tek seviye referans haritası
  (varsa) eklenir; mevcut başvurular denetlenir.
- Değişen her skill'in sürüm damgası anayasa §11 ile yenilenir; README kataloğu eşitlenir.
  Eski gövde metni anlamca korunur — bu dilim bir içerik revizyonu değildir.
- **Açıklama onay kapısı (kullanıcı kararı, toplu diff):** 9 yeni açıklama tek tabloda
  (eski → yeni + tahmini token) sunulur; kullanıcının tek onayı olmadan hiçbir damga basılmaz.
  Site/panel/SPA sınırları bu metinlerde yaşadığı için builder'ın kelime seçimi onaya tabidir.
- **Release kapsamı (kullanıcı kararı, tag + push dahil):** değişen skill'ler tek yeni release
  damgasını alır (mevcut gelenek: çıplak `vYYYYMMDDHHMM` tag'i, değişmeyen skill kendi damgasını
  korur); tag oluşturulur ve `origin`'e push edilir; frontmatter = katalog = tag eşitliği
  doğrulanmadan release kapanmaz (§11.3). Yayınlanmış damga sonradan değiştirilmez (§11.4).

### 5.5 Harness entegrasyonu (hepsi)

| Ortam | Yol | Kanıt durumu |
| --- | --- | --- |
| OpenCode | Plugin (`core/opencode/sp-core.plugin.mjs`) V2 `context` hook'uyla pointer blok ekler; kurulum `install --harness opencode` | Hook yüzeyi Context7 ile doğrulandı; kurulu sürüme uyum uygulama sırasında yoklanır |
| Claude Code | `UserPromptSubmit` hook komutu: `node sp-core.mjs hook --harness claude` | Biçim uygulama sırasında resmî dokümandan doğrulanacak (doğrulanmalı) |
| Codex | Aynı hook çekirdeği, Codex zarfıyla | Aynı (doğrulanmalı); `/hooks` onayı notu README'ye yazılır |
| DSH + diğerleri (Cursor, Windsurf, MCP host) | Hook yok: `install` core dizinini skill dizininin yanına bağlar; README'deki 3 satırlık snippet ajanı `resolve` CLI'ına yönlendirir; doğal açıklama eşleştirmesi yedek olarak kalır | DSH davranışı depo README'sine göre (doğrulanmalı); diğer dizin yolları README'de zaten "doğrulanmalı" |

Oturum durumu: CLI/hook süreçleri durumunu `~/.sp-core/sessions/<oturum-özeti>.json` dosyasında
tutabilir (yalnız önerilen id'ler + zaman; kişisel veri yok); OpenCode plugin'i süreç içi bellek
kullanır. Durum dosyası yazılamazsa çözümleyici tekilleştirmesiz çalışır (fail-open).

Seviyeler (`--level 0|1|2`, varsayılan 1): 0 = yalnız CLI/index, hook kurulmaz; 1 = pointer-only
öneri bloğu; 2 = composes genişletmesi açık. gskills'teki salt-okunur özet/guard davranışları
kapsam dışıdır (§2).

### 5.6 Güvenlik ve gizlilik

Ağ çağrısı yok; sır okunmaz/yazılmaz; durum dosyası ileti metni saklamaz (oturum özeti + id listesi).
Frontmatter parser sınırlıdır (64 KiB, bağlantı/alias reddi kavramı gskills'ten ödünç alınır, kod
yeniden yazılır). Hook çıktısı yalnız id/yol/gerekçe taşır — skill gövdesi asla enjekte edilmez.

## 6. Kabul kriterleri (ölçülebilir)

1. Başlangıç açıklama toplamı ≤500 tahmini token; hiçbir açıklama >480 karakter.
2. Her gövde ≤500 satır; referans başvuruları tek seviye ve var olan dosyalara işaret eder.
3. `build` deterministik: iki çalıştırmada `index.json` bayt bayta aynı.
4. `doctor` depo üzerinde yeşil; bozuk fikstürde kırmızı (kendi testleriyle kanıtlanır).
5. `bench`: `cases.json` en az skill başına 3 olumlu + olumsuz (sohbet/diğer alan/sınır) vakalar,
   dev ve donmuş heldout kümeleriyle; doğru@5 ve yanlış tetik oranları baz çizgisiyle birlikte
   raporlanır; §5.1 kapı kuralı uygulanır ve karar (§7) yazılır.
6. Hook fail-open: bozuk stdin, eksik dizin, kararlı hata → boş çıktı, çıkış 0.
7. `resolve` açık isimlendirmede bypass, zayıf eşleşmede boş, olumsuz tetikte veto uygular (testli).

## 7. Uygulama dilimleri ve bench kapısı

1. **Dilim 1 — iskelet:** `sp-core.mjs` (build+doctor) + testler; skill'lere dokunulmaz.
2. **Dilim 2 — metadata + resolve + bench:** `meta.json`, puanlama, vakalar (dev + donmuş heldout).
   Bu dilimdeki kapı hükmü **geçicidir** (açıklamalar henüz eski uzun biçimindedir). Karar ve sayılar
   `core/bench/README.md`'ye yazılır; dilim 3 yine de yapılır.
   **Dilim 2→3 geçişi — bağlayıcı re-bench (builder çağrısı):** açıklamalar değiştiği için kapı §5.1
   kuralıyla yeniden koşulur; bu hüküm bağlayıcıdır. Geç flip olursa tek bir dev-kümesi ayarı yapılır,
   heldout'a dokunulmaz; yine tutmazsa entegrasyon (dilim 4) seviye 0 varsayılanıyla ship edilir —
   resolver kodda kalır ama hook kurulmaz.
3. **Dilim 3 — açıklamalar/gövdeler:** §5.4 sıkılaştırma, damga + katalog eşitleme.
4. **Dilim 4 — entegrasyon:** `hook` + `install`, OpenCode plugin, Claude/Codex zarfları
   (dokümantasyon doğrulamasıyla), README bölümleri.
5. **Dilim 5 — kapanış ve release:** tam kapı koşusu (doctor+test+bench), bağımsız gözden geçirme,
   fırsat kayıtları; ardından release işlemleri: tek yeni damga, değişen skill'lerin frontmatter +
   README kataloğu eşitlemesi, tag oluşturma ve push, uzak tarafta eşitlik doğrulaması. Remote/erişim
   hatası release'i kapatmaz; durum ve komut kanıtıyla raporlanır.

## 8. Riskler

- **Harness hook drift:** biçimler sürümle değişir → her adaptör yoklama + fail-open; doğrulanmalı
  etiketleri uygulama sırasında kapatılır.
- **Kelime eşleştiricinin gürültüsü:** gskills kendi ölçümünde barların altında kaldı → bench kapısı
  ve seviye 0 kaçış yolu tasarıma gömülü.
- **Token tahmini belirsizliği:** karakter/4 Türkçe'de yaklaşık; tüm sayılar "tahmini" etiketli,
  kararlar göreli farklara dayanır.
- **Damga çoğalması:** 9 skill'de damga değişimi tag/catalog senkronu ister (§11); dilim 3'te tek seferde.
- **DSH bilgisinin tek kaynağa dayanması:** README kuralı korunur; frontmatter değişmediği için risk sınırlı.

## 9. Builder'a kalanlar

Puan ağırlıkları/eşikler (bench ile), parser'ın köşe durumları, harness zarf biçimlerinin resmî
doğrulaması, `install` hedef yollarının harness dokümanından teyidi, OpenCode V1/V2 yoklama biçimi.
Bunlar §6 kapılarını değiştirmez; değişirse tasarım güncellenir.
