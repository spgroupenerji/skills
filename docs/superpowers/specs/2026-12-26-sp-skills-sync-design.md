# sp-skills senkron tasarımı: damga kilitli sert senkronizasyon

- **Tarih:** 2026-12-26
- **Durum:** Onaylandı (yaklaşım ve tasarım; kullanıcı kararı 2026-12-26)
- **Kapsam:** `core/sp-core.mjs`, `core/sp-core.test.mjs`, `core/index.json`, `package.json` (yeni), `README.md`, GitHub depo sayfası (About, Releases)

## 1. Amaç ve gerekçe

İş yeri bilgisayarlarında GitHub oturumu yoktur ve depo Public'tir. Bu bilgisayarlar salt-okunur tüketicidir: tek komutla, soru sormadan ve çakışma vermeden evde yayımlanmış durumla birebir aynı olmalı; sonuç kanıtlanır, kanıtlanamazsa komut kodlu hatayla durur. Bugünkü `install` akışı bu güvenceyi vermez: komut çalışma dizinine bağlıdır, kaynağı güncellemez ve junction üzerinden çağrıldığında sessizce hiçbir şey yapmaz.

## 2. Hedefler, hedef olmayanlar, başarısızlık tanımı

**Hedefler**

1. Aynı uzak durum + aynı komut ⇒ her makinede aynı sonuç; hedef hareketli dal ucu değil yayımlanmış etikettir.
2. Çıktısız başarı yok: her çalışma bir özet satırı ya da kodlu `HATA` üretir.
3. İş yerinde hesap, token ve etkileşimli istem yok.
4. `sp-skills` herhangi bir çalışma dizininden çalışır.
5. Yeniden çalıştırma aynı sonuca yakınsar (idempotent); eşzamanlı iki çalışma birbirini bozmaz.
6. Geri alma aynı komutla önceki damgaya dönüdür (`--surum`).

**Hedef olmayanlar:** npm'e yayınlama, iş yerinden depoya yazma, zamanlanmış görev, birden fazla uzak depo, Windows dışı iş yeri senaryosu için ayrı yol.

**Başarısızlık tanımı:** çıkış 0 döndüğü hâlde içerik eski ya da bağlantı kırık; kullanıcıya ham git/npm hatası gösterilmesi; yanlış dizinde silme; kimlik bilgisi istemiyle asılı kalma.

## 3. Kanıt: bugünkü durum (2026-12-26, `df37969`, `v202612150423`)

| # | Bulgu | Kanıt | Kaynak |
|---|---|---|---|
| 1 | CLI giriş koruması junction üzerinden çalışmaz: çıktısız, çıkış 0 | `node <junction>\core\sp-core.mjs doctor` → boş çıkış; `import.meta.url` gerçek yol, `process.argv[1]` junction yolu | `core/sp-core.mjs:861` |
| 2 | Depodaki `core/index.json` makineye özgü 27 `.pyc` girdisi taşır; temiz klonda `doctor` = `indeks-bayat`, çıkış 1 | `git show HEAD:core/index.json` içinde `__pycache__`; `build` sonrası 108 satır siliniyor | `core/sp-core.mjs:62` `dosyalariListele` |
| 3 | `install` silinen yeteneğin bağlantısını kaldırmaz, seçeneklerini saklamaz | `kurCalistir` yalnız güncel indeksi dolaşır | `core/sp-core.mjs:487` |
| 4 | Komutlar kök dizini çalışma dizininden alır | `bayrakOku(argv, '--root', '.')` | `core/sp-core.mjs:717` |
| 5 | `npx github:…` git ister | git PATH'ten çıkarılınca `ENOENT spawn git`; tarball adresi git yokken de iner | npm 11.19.1; npm package-spec v11 (2026-12-26) |
| 6 | Arşiv içerikleri etiket ağacıyla blob özetinden eşit | `archive/refs/tags/v202612150423.tar.gz`: 94 dosya, `git/trees` API'siyle 94/94 eşleşme; ilk girdi `pax_global_header`, kök önek `skills-202612150423` (`v` düşer) | GitHub API, 2026-12-26 |
| 7 | `.git/config` uzak adresinde düz metin PAT | `git remote -v` çıktısı | Güvenlik notu, §10 |

Doğrulanmış araç bilgisi: `GIT_TERMINAL_PROMPT=0` ve `GIT_ASKPASS` (git belgeleri, 2026-12-26); `GCM_INTERACTIVE=never` = "Never prompt – fail if interaction is required" (GCM belgeleri, main, 2026-12-26); `npm link` küresel klasörde `{prefix}/lib/node_modules/<paket>` bağlantısı ve bin bağlantısı kurar (npm v11 belgeleri, 2026-12-26); arşiv adresi 302 ile `codeload.github.com` adresine yönlenir (ölçüm, 2026-12-26); `NODE_USE_ENV_PROXY=1` Node v22 ve v24 belgelerinde var (alt sürüm doğrulanmalı).

## 4. Yaklaşımlar

1. **A. Dal ucu takibi (araştırma hali).** `fetch` → `reset --hard origin/main` → `clean` → `install`. En basit; ama hedef hareketlidir ve §3'teki dört sessiz hata taşınır.
2. **B. Damga kilitli sert senkron (seçilen ana yol).** Aynı taşıma; hedef en yeni `vYYYYMMDDHHMM` etiketi, kimlik isteme kapalı, kilit, yeniden yürütme ve kanıtlı doğrulama. İş yerinde Git gerekir.
3. **C. npm kayıt defteri / arşiv (gitsiz).** Hesap ve yayınlama gerektirir ya da her güncellemede tam indirme yapar.

**Karar:** B kurulur; Git'in olmadığı bilgisayarlar için C'nin arşiv biçimi aynı komuta `--kaynak arsiv` olarak eklenir (kullanıcı kararı, 2026-12-26: "Karma"). npm yayını yapılmaz. İki taşıyıcı aynı durum makinesini ve aynı doğrulama gücünü paylaşır; taşıyıcı ilk kullanımda profilleşir, her çalışmada yeniden tahmin edilmez.

## 5. Tasarım

### 5.1 Komut yüzeyi

```
sp-skills sync [--kaynak git|arsiv] [--surum vX] [--ez] [--root <dir>]
               [--harness opencode|claude|codex|dsh] [--hook] [--level 0|1|2] [--mode junction|copy] [--dest <dir>]
```

`--root <dir>` içerik dizinini belirtir (diğer komutlardaki `--root` ile aynı bayrak).

- `sync` dışındaki komutlarda `--root` varsayılanı artık modülün kendi köküdür (`core/` dizininin üstü); depo kökünden çağrıda bugünkü davranışla aynıdır.
- Çıkış kodları: `0` tamam, `1` işletme hatası (`HATA <KOD>: <ileti>`), `2` kullanım hatası. Özet satırı `SENKRON kaynak=<g|a> damga=<vX> onceki=<vY|yok> commit=<kısa>`.
- Hata kodları: `SENKRON-SURUYOR`, `YABANCI-DEPO`, `GIT-YOK`, `GIT-HATASI`, `ZAMAN-ASIMI`, `YEREL-DEGISIKLIK`, `DAMGA-YOK`, `DAMGA-YOK-UZAKTA`, `API-HATASI`, `API-LIMIT`, `INDIRME-HATASI`, `ARSIV-BOZUK`, `ARSIV-UYUMSUZ`, `KAYNAK-UYUMSUZ`, `PROFIL-YAZILAMADI`, `KURULUM`, `DOGRULAMA`.

### 5.2 Durum dosyası (depo dışı)

`~/.sp-core/kurulum.json`; `git clean` ve arşiv yer değişiminden etkilenmez. Atomik yazılır (geçici dosya + `rename`).

```json
{ "surum": 1, "kaynak": "git", "kok": "C:\\Users\\u\\sp-skills", "damga": "v202612150423",
  "commit": "df37969…", "agacOzeti": "<sha256>", "profiler": [ { "harness": "claude", "hedef": "…", "mod": "junction", "hook": true, "seviye": 1 } ] }
```

### 5.3 Akış (tek durum makinesi)

```
1 kilit              ~/.sp-core/sync.lock ('wx'); PID canlıysa SENKRON-SURUYOR, bayatsa sil ve yeniden dene
2 kaynak ve kök      profil.kaynak -> --kaynak; yoksa <kok>/.git varsa git, yoksa arsiv
3 hedef damga        --surum yoksa en yeni ^v\d{12}$ etiketi
4 içerik getir       git (5.4) ya da arşiv (5.5)
5 yeniden yürüt      node <kok>/core/sp-core.mjs install … (kayıtlı profiller; --harness verildiyse o)
6 temizlik           kırık bağlantı/işaretli kopya kaldırma (5.6)
7 doğrula            git: HEAD = etiket commit'i ve ağaç temiz; arşiv: blob özetleri eşit; her ikisinde doctor yeşil
8 durum ve özet      kurulum.json yazılır; SENKRON satırı basılır
```

### 5.4 git taşıyıcısı

1. `origin` URL'si `github.com/spgroupenerji/skills` değilse `YABANCI-DEPO` (kullanıcı bilgisi kısmı yok sayılır).
2. `git fetch --tags --prune --force origin`; ortam: `GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`, `windowsHide`; zaman aşımı 120 sn.
3. Yerel değişiklik varsa (izlenen dosya değişmiş ya da izlenmeyen dosya var; `status --porcelain`'de herhangi bir satır) `--ez` yoksa `YEREL-DEGISIKLIK`; ağaca dokunulmaz. Bu kural evdeki geliştirme klonundaki henüz commit'lenmemiş dosyaları da korur.
4. `--ez` ile: `git reset --hard <commit>` → `git clean -fd` (yalnız izlenmeyenler; yok sayılanlar korunur); silinenler listelenir.
5. Doğrulama: `rev-parse HEAD` = `rev-parse <damga>^{commit}` ve `status --porcelain` boş.
6. `dal` = `origin/HEAD` simgesel başvurusu (yoksa `main`); `origin/<dal>` etiketten yeni commit içeriyorsa `UYARI`: "N yayımlanmamış commit var". Dal bulunamazsa uyarı verilmez ve özet satırında `dal=yok` yazar (sessiz kalmaz).

### 5.5 arşiv taşıyıcısı

1. Kaynak sabitleri: `UZAK_SUNUCU='github.com'`, `UZAK_DEPO='spgroupenerji/skills'`; başlıklar `User-Agent: sp-skills`, `Accept: application/vnd.github+json`.
2. Etiketler: `GET https://api.github.com/repos/<depo>/tags?per_page=100` → en yeni damga; `--surum` verilirse bu istek atlanır.
3. Beklenen ağaç: `GET …/git/trees/<commit>?recursive=1` → `{yol → blob sha1}`; `truncated` ya da `040000`/`100644`/`100755` dışı kip → `ARSIV-UYUMSUZ`.
4. İndirme: `https://github.com/<depo>/archive/refs/tags/<damga>.tar.gz`; en çok 5 yönlendirme, en çok 64 MiB, zaman aşımı 60 sn.
5. Çözüm (saf Node, `gunzipSync` + ustar): uyarı tipleri `g`/`x` atlanır (`x` içindeki `path=` uygulanır), `L` uzun ad uygulanır; kök önek ilk `0`/`5` girdisinden türetilir (GitHub `v` önekini düşürür, sabitlenmez); `..`, mutlak yol, simgebağ ve sabit bağlantı reddedilir.
6. Doğrulama: her dosyanın `sha1("blob <boy>\0" + içerik)` değeri beklenenle eşit ve yol kümeleri eşit; aksi `ARSIV-UYUMSUZ` ve içerik dokunulmaz.
7. Yerel sapma: `agacOzeti = sha256(sıralı "yol\nsha1\n" listesi)`; diskteki özet profildekinden farklıysa `--ez` yoksa `YEREL-DEGISIKLIK`.
8. Yer değişim: aşama dizini `<kok>-yeni-<pid>` → `<kok>` içindeki her şey silinir (listelenir) → yeniler `rename` ile taşınır → aşama silinir. `<kok>/.git` varsa `HATA KAYNAK-UYUMSUZ`: "git klonunda --kaynak git kullanın".
9. İçerik dizini: `--root` → profil.kok → `%USERPROFILE%\sp-skills`. Önyükleme (`npx <arşiv adresi> sync …`) modül önbellekte olduğundan kök bu varsayılan olur; içerik geldikten sonra kalan adımlar `<kok>/core/sp-core.mjs` alt süreciyle sürer. `.git` dizini olan makinede kaynak otomatik `git` seçilir; ikinci bir içerik dizini yalnız açıkça `--kaynak arsiv` ya da `--root` verilince doğar.
10. Proxy: ortamdan `NODE_USE_ENV_PROXY` geçer; bağlantı hatasında proxy değişkeni varsa ipucu basılır.

### 5.6 Kurulum yenileme ve kırık bağlantı temizliği

- `install` (CLI) her çağrıda `kurulum.json` içine `harness` anahtarlı profili yazar; `--hook` verilmemişse profilin `hook`/`seviye` alanları korunur (hooksuz `install` kurulu hook'u bayatlatmaz); `sync --harness …` ilk kullanımda bu profili oluşturur.
- `sync` profildeki her harness için `install` alt sürecini çalıştırır: `node <kok>/core/sp-core.mjs install --root <kok> --harness <ad> [--hook] [--level N] [--mode M] [--dest D]`.
- Temizlik kuralı (profil hedef dizinindeki her giriş): simgebağ/junction ise ve hedefi `<kok>` altındaysa ama indekste yoksa ya da hedefi yoksa yalnız bağlantı `unlink` edilir; `.sp-core-kurulum-isareti` taşıyan dizin işareti `<kok>` ise ve indekste yoksa dizin silinir. Diğer her şeye dokunulmaz; `core` girdisi korunur.
- Profil yoksa ve `--harness` verilmemişse kurulum atlanır, `UYARI: kurulum profili yok` basılır (içerik senkronu başarılı sayılır).

### 5.7 Zincirdeki yan düzeltmeler

1. **Giriş koruması:** `import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href`; `argv[1]` yoksa ya da okunamazsa koruma `false`.
2. **İndeks dışlama:** `dosyalariListele` nokta ile başlayan girdileri, `INDEKS_DISI_KLASORLER` (`__pycache__`, `node_modules`, `.git`) ve `INDEKS_DISI_EKLER` (`.pyc`, `.pyo`) listeler dışında tutar; `core/index.json` yeniden üretilir ve commit edilir.
3. **Kök dizin:** `--root` varsayılanı modül kökü (`fileURLToPath(new URL('..', import.meta.url))`). `hook` komutu değişmez: `--root` yoksa `girdi.cwd` düşer (`core/sp-core.mjs:774`); kurulu hook komutu `--root` değerini her zaman açıkça taşır.
4. **`package.json`:** `name: sp-skills`, `private: true`, `bin: { "sp-skills": "./core/sp-core.mjs" }`, `engines.node >=22`, `version` damgadan türetilir: `YYYY.(ay-1)*100+gün.saat*100+dakika` (örn. `v202612261530` → `2026.1126.1530`). `sp-core.mjs` ilk satırına `#!/usr/bin/env node` eklenir.

### 5.8 Çıktı sözleşmesi

```
SENKRON kaynak=git damga=v202612261530 onceki=v202612150423 commit=abc1234
kurulan=10 atlanan=0 kaldirilan=1 temizlenen=0
dogrulama=tamam
```

`UYARI` satırları insan kararına bağlı bilgi taşır (yayımlanmamış commit, profil yok, yabancı dizin atlandı). `HATA` satırları Türkçe, eyleme yönelik ve tek satırdır; alt süreç çıktısı aynen aktarılır.

### 5.9 Güvenlik

- Yıkıcı adım yalnız doğrulanmış `origin` (git) ya da doğrulanmış blob özetleri (arşiv) ile çalışır.
- Token, hesap ya da kimlik bilgisi istenmez; `origin` doğrulaması URL'nin kullanıcı bilgisi kısmını hiç yazmaz.
- Arşiv girdileri yol ve tip bakımından doğrulanır (§8'e uygun: `..`, mutlak yol, bağlantı reddi).
- Silinen dosya ve bağlantılar her çalışmada listelenir.

## 6. Kabul kriterleri (ölçülebilir)

1. Junction üzerinden `node <junction>\core\sp-core.mjs doctor` `OZET` satırı basar (bugün: boş çıkış).
2. `__pycache__` varken ve yokken üretilen `core/index.json` bayt bayt aynıdır; temiz klonda `doctor` çıkış 0.
3. git yolu (çevrimdışı taklit: yerel klon + `url.<yerel>.insteadOf` ile origin adresi korunur): `HEAD` = etiket commit'i, `status --porcelain` boş, `SENKRON` satırı, profil yazılır, kaldırılan bağlantı sayısı doğru.
4. Kirli klonda `--ez` yokken çıkış 1 + `HATA YEREL-DEGISIKLIK`; ağaç değişmez.
5. Arşiv yolu (yerel HTTP sunucusu + API taklidi): içerik bayt bayt eşit, `agacOzeti` doğru; tek bayt bozuk arşivde `HATA ARSIV-UYUMSUZ` ve içerik değişmez.
6. Eşzamanlı ikinci `sync` → `HATA SENKRON-SURUYOR`, çıkış 1.
7. `node --test core/sp-core.test.mjs` (75 + yeni testler) yeşil; `bench --gate` yeşil; `git diff --check` temiz; `doctor` temiz klonda çıkış 0.

## 7. Riskler (pre-mortem) ve hafifletme

| Risk | Etki | Hafifletme |
|---|---|---|
| Evdeki geliştirme klonunda `reset --hard` ile iş kaybı | Yüksek | `YEREL-DEGISIKLIK` + `--ez` (5.4/3) |
| Yanlış depoda yıkım | Yüksek | `YABANCI-DEPO` origin doğrulaması; arşivde blob doğrulaması |
| Kimlik bilgisi istemiyle asılı kalma | Orta | `GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`, zaman aşımı |
| `npm link` sonrası komut PATH'te yok | Orta | README doğrulama adımı: `sp-skills doctor` `OZET` basmalı |
| PowerShell betik ilkesi `.ps1` shim'ini engeller | Orta | `sp-skills.cmd` kullanımı README'de |
| Kurumsal proxy arşiv yolunu keser | Orta | `NODE_USE_ENV_PROXY=1` ipucu; git yolu kendi proxy ayarını kullanır |
| API oran sınırı (60/saat/IP, NAT arkasında) | Düşük | `API-LIMIT` kodu; `--surum` ile etiket isteği atlanır |
| Açık dosya kilidi yer değişimi engeller | Orta | Hata yolunu gösterir; yeniden çalıştırma yakınsar |
| Etiketsiz push iş yerine ulaşmaz | Düşük | `origin/<dal>` karşılaştırması ile `UYARI` |
| Geri alma gerekti | Orta | `sync --surum <önceki damga>`; kod tarafında önceki etiket |

## 8. Builder'a kalanlar

- ustar `x`/`L` başlık kayıtlarının ayrıştırma ayrıntısı ve test sabitleri (testte elle yazılmış ustar üreticisi).
- Kilit dosyasında bayatlık eşiği (PID yoklama süresi) ve zaman aşımı değerlerinin sabit adları.
- `sync` işlevlerinin dosya içi sırası ve bölüm yorumları; `sp-core.mjs` tek dosya olarak kalır (mevcut mini-core kararı, `docs/superpowers/specs/2026-12-15-sp-core-mini-core-design.md`).
- `README.md` bölüm sırası.

## 9. Ev tarafı yayın akışı ve GitHub sayfası

1. Değişiklik → `node --test core/sp-core.test.mjs`, `build`, `doctor`, `bench --gate`, `git diff --check` yeşil.
2. Yeni damga (Türkiye saati, `vYYYYMMDDHHMM`) → `package.json` sürümü damgadan türetilir → commit → etiket → `git push origin main --follow-tags`.
3. `gh release create <damga> --verify-tag --title <damga> --notes-file <dosya>`; etiketsiz release açılmaz.
4. GitHub About: açıklama ve 12 konu (metin kullanıcı onaylı, 2026-12-26); Website boş; lisans dosyasına dokunulmaz.

## 10. Güvenlik notu (depo dışı, kullanıcı kararı)

`.git/config` içindeki uzak adres düz metin PAT taşıyor ve 2026-12-26 oturum çıktısına yansıdı. Öneri: token iptal edilip yeni token kimlik yöneticisine (`git credential-manager`) taşınır; uzak adres `https://github.com/spgroupenerji/skills.git` biçimine getirilir. Bu çalışma kapsamında değildir.
