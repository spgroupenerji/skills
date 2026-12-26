# sp-skills Senkron Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `sp-skills sync` komutu iş yerindeki içeriği yayımlanmış en yeni etikete kanıtlı biçimde eşitler (git ya da gitsiz arşiv), bağlantıları yeniler ve kırıkları temizler.

**Architecture:** Tek dosyalık `core/sp-core.mjs` içinde tek durum makinesi: kilit → kaynak/kök → hedef damga → içerik getir (git veya arşiv) → `install` yeniden yürütme → kırık bağlantı temizliği → doğrulama → profil. Durum depo dışında (`~/.sp-core/kurulum.json`) tutulur. Arşiv yolu GitHub ağaç API'sindeki blob özetleriyle git derecesinde doğrulanır.

**Tech Stack:** Node ≥22 (yerleşik `node:fs`, `node:child_process`, `node:zlib`, `node:https`/genel `fetch`, `node:test`), Git (yalnız git taşıyıcısı ve test sabitleri için), sıfır bağımlılık.

**Spec:** `docs/superpowers/specs/2026-12-26-sp-skills-sync-design.md`

## Global Constraints

- `core/sp-core.mjs` tek dosya ve sıfır bağımlılık kalır (mini-core kararı); yeni paket eklenmez, `package.json` yalnız `bin` ve meta taşır (`private: true`).
- Kod tanımlayıcıları Türkçe kökenli ve ASCII (örn. `kirikBaglantilariTemizle`); kullanıcıya görünen iletiler Türkçe imla ile; yorum tek satır ve yalnız "ne/yeni".
- Sabitler `SCREAMING_SNAKE_CASE`; sihirli değer sabit olarak tanımlanır.
- Çıkış kodları: `0` tamam, `1` işletme hatası (`HATA <KOD>: <ileti>`), `2` kullanım. Hata üretimi mevcut `hata(kod, ileti)` ile.
- Hata kodları (birebir): `SENKRON-SURUYOR`, `YABANCI-DEPO`, `GIT-YOK`, `GIT-HATASI`, `ZAMAN-ASIMI`, `YEREL-DEGISIKLIK`, `DAMGA-YOK`, `DAMGA-YOK-UZAKTA`, `API-HATASI`, `API-LIMIT`, `INDIRME-HATASI`, `ARSIV-BOZUK`, `ARSIV-UYUMSUZ`, `KAYNAK-UYUMSUZ`, `PROFIL-YAZILAMADI`, `KURULUM`, `DOGRULAMA`.
- Damga biçimi `^v\d{12}$`; uzak depo sabiti `UZAK_SUNUCU = 'github.com'`, `UZAK_DEPO = 'spgroupenerji/skills'`.
- Gizli bilgi iletiye yazılmaz: `origin` adresinin kullanıcı bilgisi kısmı hiçbir çıktıda yer almaz.
- Doğrulama komutları: `node --test core/sp-core.test.mjs`, `node core/sp-core.mjs build && node core/sp-core.mjs doctor`, `node core/sp-core.mjs bench --gate`, `git diff --check`.
- Commit mesajları depo üslubunda: `sp-core: <emir kipi, kısa, tek amaç>`.
- Çalışma dalı `sp-skills-sync` (yerel); yayında `main` hızlı ileri alınır.

## Review Focus

1. Windows'ta küçük harf sürücü adediyle junction yolu (`c:\…`) — giriş koruması yine çalışmalı → Görev 1 testi.
2. Profil dizini yazılamıyor (dolaşım profili kilitli) — `install` başarılı kalır ve uyarır; `sync` çıkış 1 + `HATA PROFIL-YAZILAMADI` → Görev 4 ve Görev 8 testi.
3. `origin` adresinde kullanıcı bilgisi/token var — hata iletisi token'ı yazmamalı → Görev 6 testi.
4. Etiket yerelde yok ya da commit'e çözülemiyor — `HATA DAMGA-YOK`, ağaç değişmez → Görev 6 testi.
5. Arşiv üst sınırı aşılıyor — `HATA INDIRME-HATASI`, içerik dokunulmaz → Görev 7 testi.

---

### Task 1: İndeks dışlama (determinizm)

**Files:**
- Modify: `core/sp-core.mjs`
- Test: `core/sp-core.test.mjs`
- Regenerate: `core/index.json`

**Interfaces:**
- Produces: `export const INDEKS_DISI_KLASORLER = new Set(['__pycache__', 'node_modules', '.git'])`, `export const INDEKS_DISI_EKLER = new Set(['.pyc', '.pyo'])`, `export const INDEKS_DISI_ADLAR = new Set(['.DS_Store', 'Thumbs.db'])`.

- [ ] **Step 1: Write the failing test**

```js
test('indeks __pycache__, .pyc ve nokta girdilerini listelemez', () => {
  const kok = geciciKok() // mevcut yardımcı: tek skill'lik geçerli depo
  mkdirSync(join(kok, 'sp-x', 'scripts', '__pycache__'), { recursive: true })
  writeFileSync(join(kok, 'sp-x', 'scripts', '__pycache__', 'a.cpython-314.pyc'), 'x')
  writeFileSync(join(kok, 'sp-x', 'Thumbs.db'), 'x')
  mkdirSync(join(kok, 'sp-x', '.vscode'))
  writeFileSync(join(kok, 'sp-x', '.vscode', 's.json'), 'x')
  const yollar = indeksiKur(kok).skilller.find((s) => s.id === 'sp-x').referanslar.map((f) => f.yol)
  assert.deepEqual(yollar, ['scripts/a.py']) // fixture'de var olan tek kaynak dosyası
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `yollar` içinde `scripts/__pycache__/a.cpython-314.pyc`, `Thumbs.db`, `.vscode/s.json` göründüğü için FAIL.

- [ ] **Step 3: Implement**

`dosyalariListele` döngüsüne: `ad.name.startsWith('.') || INDEKS_DISI_ADLAR.has(ad.name)` atla; dizin için `INDEKS_DISI_KLASORLER.has(ad.name)` atla; dosya için uzantı `INDEKS_DISI_EKLER` içindeyse atla (`extname`).

- [ ] **Step 4: Regenerate index and verify**

Run: `node core/sp-core.mjs build && node core/sp-core.mjs doctor && node --test core/sp-core.test.mjs && git diff --check`
Expected: `doctor` çıkış 0 ve `hata=0`; `git diff --stat core/index.json` yalnız `.pyc` satırlarını siler.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs core/index.json
git commit -m "sp-core: indeks makineye ozgu onbellegi listelemez, index.json tazelendi"
```

---

### Task 2: Giriş koruması gerçek yolla ve kök dizin modül kökü

**Files:**
- Modify: `core/sp-core.mjs`
- Test: `core/sp-core.test.mjs`

**Interfaces:**
- Produces: `export function modulKoku(modulUrl = import.meta.url): string` (mutlak, normalize edilmiş depo kökü); `export function anaGirisMi(argv1 = process.argv[1], modulUrl = import.meta.url): boolean`.

- [ ] **Step 1: Write the failing tests**

```js
test('CLI junction uzerinden calisir: doctor OZET basar', () => {
  const kok = mkdtempSync(join(tmpdir(), 'sp-junc-'))
  symlinkSync(depokoku, join(kok, 'bag'), process.platform === 'win32' ? 'junction' : 'dir')
  try {
    const r = spawnSync(process.execPath, [join(kok, 'bag', 'core', 'sp-core.mjs'), 'doctor'], { encoding: 'utf8', cwd: tmpdir() })
    assert.equal(r.status, 0)
    assert.match(r.stdout, /^OZET baslangic-token-toplam=\d+ hata=\d+ uyari=\d+$/m)
  } finally { unlinkSync(join(kok, 'bag')) }
})

test('anaGirisMi kucuk surucu harfli junction yolunda true doner', { skip: process.platform !== 'win32' }, () => {
  const kok = mkdtempSync(join(tmpdir(), 'sp-junc-'))
  symlinkSync(depokoku, join(kok, 'bag'), 'junction')
  try {
    assert.equal(anaGirisMi(join(kok, 'bag', 'core', 'sp-core.mjs').replace(/^C:/, 'c:'), pathToFileURL(join(depokoku, 'core', 'sp-core.mjs')).href), true)
  } finally { unlinkSync(join(kok, 'bag')) }
})

test('kok varsayilani modul koku: baska dizinden resolve oneri verir', () => {
  const r = spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'resolve', '--text', 'tanitim sitesi tasarla'], { encoding: 'utf8', cwd: tmpdir() })
  assert.equal(r.status, 0)
  assert.match(r.stdout, /sp-dizayn-web-site/)
})
```

`depokoku` test dosyası kapsamında `fileURLToPath(new URL('..', import.meta.url))`; `symlinkSync`, `unlinkSync`, `pathToFileURL` içe aktarılır. Bağlantı yalnız `unlinkSync` ile kaldırılır (hedefe `rm -rf` uygulanmaz).

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: ilk iki test `OZET` eşleşmez (çıktı boş) ve `anaGirisMi is not a function`; üçüncü test onerisi bulamaz.

- [ ] **Step 3: Implement**

`modulKoku`: `resolve(fileURLToPath(new URL('..', modulUrl)))`. `anaGirisMi`: `argv1` yoksa ya da `realpathSync(argv1)` atarsa `false`; aksi `modulUrl === pathToFileURL(realpathSync(argv1)).href`. `anaCalistir` içinde `kok = bayrakOku(argv, '--root', modulKoku())`; `hook` dalındaki `kokKullan` satırı değişmez. Dosya sonundaki giriş bloğu `if (anaGirisMi()) { ... }` biçimini alır.

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test core/sp-core.test.mjs`
Expected: 79 pass, 0 fail.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: giris korumasi gercek yolla karsilastirildi, kok varsayilani modul koku oldu"
```

---

### Task 3: `package.json`, shebang, sürüm türetme

**Files:**
- Create: `package.json`
- Modify: `core/sp-core.mjs` (ilk satır), `core/sp-core.test.mjs`

**Interfaces:**
- Produces: `export function surumDenSemver(damga: string): string` — `v202612261530` → `2026.1126.1530` (`yıl.(ay-1)*100+gün.saat*100+dakika`).

- [ ] **Step 1: Write the failing test**

```js
test('surumDenSemver damgayi npm surumune cevirir', () => {
  assert.equal(surumDenSemver('v202612261530'), '2026.1126.1530')
  assert.equal(surumDenSemver('v202601010005'), '2026.100.5')
  assert.throws(() => surumDenSemver('1.2.3'), /damga/)
})

test('package.json sp-skills komutunu gosterir ve ozeldir', () => {
  const pk = JSON.parse(readFileSync(join(depokoku, 'package.json'), 'utf8'))
  assert.equal(pk.name, 'sp-skills')
  assert.equal(pk.private, true)
  assert.deepEqual(pk.bin, { 'sp-skills': './core/sp-core.mjs' })
  assert.match(pk.version, /^\d{4}\.\d{1,4}\.\d{1,4}$/)
  assert.equal(readFileSync(join(depokoku, 'core', 'sp-core.mjs'), 'utf8').split('\n')[0], '#!/usr/bin/env node')
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `surumDenSemver is not a function`; `ENOENT package.json`.

- [ ] **Step 3: Implement**

`surumDenSemver` damga biçimini doğrular (`hata('DAMGA-BICIMI', ...)`); `package.json` alanları: `name`, `version` (mevcut son damga `v202612150423` → `2026.1115.423`), `description` (README'nin ilk cümlesi), `private: true`, `bin`, `engines: { node: '>=22' }`, `license: 'UNLICENSED'`, `repository: { type: 'git', url: 'git+https://github.com/spgroupenerji/skills.git' }`. Shebang satırı dosyanın ilk satırı olur, mevcut ilk yorum onun altına geçer.

- [ ] **Step 4: Run tests**

Run: `node --test core/sp-core.test.mjs && node core/sp-core.mjs doctor`
Expected: 81 pass; `doctor` çıkış 0.

- [ ] **Step 5: Commit**

```bash
git add package.json core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: package.json ile sp-skills komutu ve damgadan turetilen surum eklendi"
```

---

### Task 4: Kurulum profili

**Files:**
- Modify: `core/sp-core.mjs` (`profilYolu`, `profilOku`, `profilYaz`, `install` dalı), `core/sp-core.test.mjs`

**Interfaces:**
- Produces: `export function profilYolu(evDizini = homedir()): string` → `join(evDizini, '.sp-core', 'kurulum.json')`.
- `export function profilOku(evDizini = homedir()): Profil` — dosya yoksa `{ surum: 1, kaynak: null, kok: null, damga: null, commit: null, agacOzeti: null, profiler: [], bozuk: false }`; okunamaz/ayrıştırılamazsa aynı nesne `bozuk: true`.
- `export function profilYaz(profil: Profil, evDizini = homedir()): void` — `mkdirSync` özyinelemeli, geçici dosya + `renameSync`; hata `PROFIL-YAZILAMADI`.
- `Profil.profiler` öğesi: `{ harness, hedef, mod, hook, seviye }`; `harness` anahtarıyla üstüne yazılır.
- `install` CLI dalı `kurCalistir` sonrası profili günceller; yazamamazsa `UYARI PROFIL-YAZILAMADI: <yol>` basar ve çıkış `0` kalır.
- Alan kuralı: `--hook` verilmemişse profilin `hook` ve `seviye` alanları korunur (yeni profilde `false`/`1`); `--hook` verildiyse `hook: true` ve verilen `seviye` yazılır. Hooksuz bir `install` kurulu hook'u bayatlatmaz.

- [ ] **Step 1: Write the failing tests**

```js
test('profilOku bozuk dosyayi bozuk isaretleyerek bos doner', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  mkdirSync(join(ev, '.sp-core'))
  writeFileSync(profilYolu(ev), '{bozuk')
  assert.equal(profilOku(ev).bozuk, true)
  assert.deepEqual(profilOku(ev).profiler, [])
})

test('profilYaz harness profili ustune yazar', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  profilYaz({ ...profilOku(ev), profiler: [{ harness: 'claude', hedef: 'a', mod: 'junction', hook: false, seviye: 1 }] }, ev)
  profilYaz({ ...profilOku(ev), profiler: [{ harness: 'claude', hedef: 'b', mod: 'copy', hook: true, seviye: 2 }] }, ev)
  assert.deepEqual(profilOku(ev).profiler, [{ harness: 'claude', hedef: 'b', mod: 'copy', hook: true, seviye: 2 }])
})

test('install CLI profili yazar, yazamazsa uyari verir ve 0 doner', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const hedef = join(ev, 'hedef')
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const a = spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'install', '--root', depokoku, '--harness', 'claude', '--dest', hedef], { encoding: 'utf8', env: ortam })
  assert.equal(a.status, 0)
  assert.equal(profilOku(ev).profiler[0].harness, 'claude')
  rmSync(profilYolu(ev))
  mkdirSync(profilYolu(ev)) // yazilamaz: profil yolu bir dizin
  const b = spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'install', '--root', depokoku, '--harness', 'opencode', '--dest', hedef], { encoding: 'utf8', env: ortam })
  assert.equal(b.status, 0)
  assert.match(b.stdout + b.stderr, /UYARI PROFIL-YAZILAMADI/)
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `profilYolu is not a function`.

- [ ] **Step 3: Implement**

`profilOku` dosyayı `JSON.parse` eder; `profil` bir nesne değilse ya da `profiler` dizi değilse `bozuk: true` döner. `install` dalı: `profil.profiler` içinde aynı `harness` varsa değiştirir, yoksa ekler; `profil.kok = resolve(kok)`.

- [ ] **Step 4: Run tests**

Run: `node --test core/sp-core.test.mjs`
Expected: 84 pass.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: kurulum profili ~/.sp-core/kurulum.json icinde tutulur"
```

---

### Task 5: Kırık bağlantı temizliği

**Files:**
- Modify: `core/sp-core.mjs`, `core/sp-core.test.mjs`

**Interfaces:**
- Consumes: `indeksiKur(kok).skilller` (Görev 1 hali).
- Produces: `export function kirikBaglantilariTemizle({ kok: string, hedef: string, indeks: { skilller: Array<{ id }> } }): { kaldirilan: string[] }`.

- [ ] **Step 1: Write the failing test**

```js
test('kirik baglanti ve isaretli kopya kaldirilir, yabanci dokunulmaz', () => {
  const kok = mkdtempSync(join(tmpdir(), 'sp-kok-'))
  const hedef = mkdtempSync(join(tmpdir(), 'sp-hedef-'))
  mkdirSync(join(kok, 'sp-yasayan')); mkdirSync(join(kok, 'sp-silinmis'))
  symlinkSync(join(kok, 'sp-silinmis'), join(hedef, 'sp-silinmis'), process.platform === 'win32' ? 'junction' : 'dir')
  rmSync(join(kok, 'sp-silinmis'), { recursive: true }) // bağlantı kırık
  symlinkSync(join(kok, 'sp-yasayan'), join(hedef, 'sp-yasayan'), process.platform === 'win32' ? 'junction' : 'dir')
  mkdirSync(join(hedef, 'sp-kopya')); writeFileSync(join(hedef, 'sp-kopya', '.sp-core-kurulum-isareti'), kok)
  mkdirSync(join(hedef, 'yabanci')); writeFileSync(join(hedef, 'yabanci', 'a.txt'), 'x')
  mkdirSync(join(hedef, 'yabanci-isaret')); writeFileSync(join(hedef, 'yabanci-isaret', '.sp-core-kurulum-isareti'), 'D:\\baska\\yer')
  const r = kirikBaglantilariTemizle({ kok, hedef, indeks: { skilller: [{ id: 'sp-yasayan' }] } })
  assert.deepEqual(r.kaldirilan.sort(), ['sp-kopya', 'sp-silinmis'])
  assert.equal(existsSync(join(kok, 'sp-yasayan')), true) // bağlantı hedefi dokunulmadı
  assert.equal(existsSync(join(hedef, 'yabanci', 'a.txt')), true)
  assert.equal(existsSync(join(hedef, 'yabanci-isaret', '.sp-core-kurulum-isareti')), true)
  assert.equal(existsSync(join(hedef, 'sp-yasayan')), true)
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `kirikBaglantilariTemizle is not a function`.

- [ ] **Step 3: Implement**

`hedef` yoksa `{ kaldirilan: [] }`. `readdirSync(hedef, { withFileTypes: true })` ile her giriş: `core` atlanır; `lstatSync(...).isSymbolicLink()` ise `readlinkSync` hedefi `resolve(hedef, okunan)`; hedef `<kok>` altında değilse dokunulmaz; indekste varsa VE hedef varsa dokunulmaz; aksi `unlinkSync`. Simgebağ değilse işaret dosyası yoksa dokunulmaz; işaret içeriği `resolve` edilince `<kok>` değilse dokunulmaz; indekste varsa dokunulmaz; aksi `rmSync(..., { recursive: true, force: true })`.

- [ ] **Step 4: Run tests**

Run: `node --test core/sp-core.test.mjs`
Expected: 85 pass.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: silinen yetenegin kirik baglantisi ve isaretli kopyasi temizlenir"
```

---

### Task 6: git taşıyıcısı

**Files:**
- Modify: `core/sp-core.mjs`, `core/sp-core.test.mjs`

**Interfaces:**
- Produces:
  - `export function gitCalistir(kok: string, args: string[], { zamanAsimiSn = GIT_VARSAYILAN_ZAMAN_ASIMI_SN, ortam = process.env } = {}): string` — stdout döner; `git` yoksa `GIT-YOK`, zaman aşımında `ZAMAN-ASIMI`, çıkış ≠ 0 ise `GIT-HATASI` (ileti stderr'nin son satırı).
  - `export function originDogrula(url: string): void` — `YABANCI-DEPO`; ileti yalnız beklenen adresi yazar.
  - `export function enYeniDamga(etiketler: string[]): string | null`.
  - `export function gitIcerigiGetir({ kok, damga = null, ez = false, ortam = process.env, evDizini = homedir() }): { damga, onceki, commit, temizlenen: string[], yayimlanmamis: number|null }`.
- Sabitler: `GIT_VARSAYILAN_ZAMAN_ASIMI_SN = 30`, `GIT_FETCH_ZAMAN_ASIMI_SN = 120`, `GIT_ORTAMI = { GIT_TERMINAL_PROMPT: '0', GCM_INTERACTIVE: 'never' }`.

- [ ] **Step 1: Write the fixture helper and the failing tests**

Test yardımcıları (test dosyasına): `taklitUzakKur({ etiketsizCommit = false } = {}): { kaynak, ortam }` — geçici dizinde `git init -b main`, tek skill'lik geçerli depo (README katalog satırı, `sp-deneme/SKILL.md` `v202601010000`, `core/meta.json`, gerçek `core/sp-core.mjs` ve `.gitattributes` kopyası, `build` ile üretilmiş `core/index.json`), commit + etiket `v202601010000`; ikinci commit `sp-iki` ekler (`v202601020000`) ve etiketler; `etiketsizCommit` true ise README'yi değiştiren etiketsiz üçüncü bir commit eklenir. `ortam` = `process.env` + `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=<boş dosya>`, yazar kimliği (`GIT_AUTHOR_*`, `GIT_COMMITTER_*`) + `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0='url.<kaynak>\\.insteadOf'`, `GIT_CONFIG_VALUE_0='https://github.com/spgroupenerji/skills.git'`. `git yoksa` testler `skip`. `tuketiciKlonla(t)`: `git clone https://github.com/spgroupenerji/skills.git <tmp>/tukeketici` (`ortam` ile).

```js
test('gitIcerigiGetir izlenmeyeni --ez sizin korur, --ez ile temizler, commit esitler', () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  writeFileSync(join(klon, 'izlenmeyen.txt'), 'x')
  assert.throws(() => gitIcerigiGetir({ kok: klon, ortam: t.ortam, evDizini: ev }), { code: 'YEREL-DEGISIKLIK' })
  assert.equal(existsSync(join(klon, 'izlenmeyen.txt')), true)
  const r = gitIcerigiGetir({ kok: klon, ez: true, ortam: t.ortam, evDizini: ev })
  assert.equal(r.damga, 'v202601020000'); assert.equal(r.onceki, null)
  assert.deepEqual(r.temizlenen, ['izlenmeyen.txt'])
  assert.equal(existsSync(join(klon, 'sp-iki', 'SKILL.md')), true)
  assert.equal(gitCalistir(klon, ['status', '--porcelain'], { ortam: t.ortam }).trim(), '')
  assert.equal(gitCalistir(klon, ['rev-parse', 'HEAD'], { ortam: t.ortam }).trim(), r.commit)
})

test('kirli agacta --ez yoksen YEREL-DEGISIKLIK, --ez ile ezilir', () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  writeFileSync(join(klon, 'README.md'), 'bozuk')
  assert.throws(() => gitIcerigiGetir({ kok: klon, ortam: t.ortam, evDizini: ev }), { code: 'YEREL-DEGISIKLIK' })
  assert.equal(readFileSync(join(klon, 'README.md'), 'utf8'), 'bozuk')
  gitIcerigiGetir({ kok: klon, ez: true, ortam: t.ortam, evDizini: ev })
  assert.notEqual(readFileSync(join(klon, 'README.md'), 'utf8'), 'bozuk')
})

test('yabanci origin YABANCI-DEPO verir ve token yazilmaz', () => {
  assert.throws(() => originDogrula('https://kullanici:SIR@gitlab.com/a/b.git'), (e) => e.code === 'YABANCI-DEPO' && !e.message.includes('SIR'))
  assert.doesNotThrow(() => originDogrula('https://kullanici:SIR@github.com/spgroupenerji/skills.git'))
  assert.doesNotThrow(() => originDogrula('git@github.com:spgroupenerji/skills.git'))
})

test('--surum ile eski damga kilitlenir, bilinmeyen damga DAMGA-YOK', () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  assert.equal(gitIcerigiGetir({ kok: klon, damga: 'v202601010000', ortam: t.ortam }).damga, 'v202601010000')
  assert.equal(existsSync(join(klon, 'sp-iki', 'SKILL.md')), false)
  assert.throws(() => gitIcerigiGetir({ kok: klon, damga: 'v000000000000', ortam: t.ortam }), { code: 'DAMGA-YOK' })
})

test('enYeniDamga bicim bozuk etiketleri yok sayar', () => {
  assert.equal(enYeniDamga(['v1.0', 'v202601020000', 'v202601010000', 'siparis']), 'v202601020000')
  assert.equal(enYeniDamga([]), null)
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `gitCalistir is not a function`.

- [ ] **Step 3: Implement**

`gitIcerigiGetir` sırası: `originDogrula(gitCalistir(kok, ['remote', 'get-url', 'origin']))` → `onceki = profilOku().kok === resolve(kok) ? profilOku().damga : null` (parametre `evDizini` ile) → `fetch --tags --prune --force origin` (120 sn) → `damga ??= enYeniDamga(git tag --list)`; yoksa `DAMGA-YOK` → `commit = rev-parse --verify <damga>^{commit}` (hata `DAMGA-YOK`) → kirli satır varsa (izlenen değişiklik ya da `?? ` izlenmeyen) ve `!ez` → `YEREL-DEGISIKLIK` (ileti en çok 5 yol) → `temizlenen` = `?? ` satırlarının yolları → `reset --hard <commit>` → `clean -fd` → doğrula `rev-parse HEAD === commit` ve `status --porcelain === ''` (değilse `GIT-HATASI`) → `dal` = `symbolic-ref --short refs/remotes/origin/HEAD` (hata verirse `main`); `origin/<dal>` yoksa `yayimlanmamis = null`, varsa `rev-list --count <commit>..origin/<dal>`. `gitCalistir` ortamı `{ ...ortam, ...GIT_ORTAMI }`, `windowsHide: true`.

- [ ] **Step 4: Run tests**

Run: `node --test core/sp-core.test.mjs`
Expected: 90 pass.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: damga kilitli git sert senkronu eklendi"
```

---

### Task 7: arşiv taşıyıcısı

**Files:**
- Modify: `core/sp-core.mjs`, `core/sp-core.test.mjs`

**Interfaces:**
- Produces:
  - `export function blobSha1(icerik: Buffer): string` — `sha1("blob " + bayt + "\0" + içerik)`.
  - `export function agactanHarita(agac: unknown): Map<string, string>` — `tree[]` içinde `type === 'blob'` ve `mode` `100644|100755`; `truncated === true` ya da başka kip → `ARSIV-UYUMSUZ`.
  - `export function tarCoz(tampon: Buffer): Map<string, Buffer>` — girdi anahtarları kök öneksiz; `g` atlanır, `x` `path=` uygulanır, `L` uygulanır; `..`, mutlak yol, `2`/`1` tipleri → `ARSIV-BOZUK`.
  - `export function agacOzetiHesapla(harita: Map<string, string>): string` — sıralı `yol\nsha1\n` birleşiminin sha256 on altılığı.
  - `export function dizindenHarita(kok: string): Map<string, string>` — tüm dosyalar (nokta dosyaları dahil), ayraç `/`.
  - `export async function indir(url: string, { zamanAsimiMs = INDIRME_ZAMAN_ASIMI_MS, enCokBayt = INDIRME_EN_COK_BAYT, yonlendirme = 5 } = {}): Buffer`.
  - `export async function apiGetir(yol: string, taban: string): Promise<unknown>` — 403/429 → `API-LIMIT`, diğer ≠ 200 → `API-HATASI`.
  - `export async function arsivIcerigiGetir({ kok, damga = null, ez = false, taban = ARSIV_TABANI, evDizini = homedir() }): Promise<{ damga, onceki, commit, agacOzeti, temizlenen: string[] }>`.
- Sabitler: `ARSIV_TABANI = { api: 'https://api.github.com/repos/spgroupenerji/skills', arsiv: 'https://github.com/spgroupenerji/skills/archive/refs/tags' }`, `INDIRME_ZAMAN_ASIMI_MS = 60000`, `INDIRME_EN_COK_BAYT = 64 * 1024 * 1024`, `ISTEK_UST_BILGILERI = { 'User-Agent': 'sp-skills', Accept: 'application/vnd.github+json' }`.

- [ ] **Step 1: Write the fixture helpers and the failing tests**

Test yardımcıları: `ustarUret(girdiler: Array<{ yol, icerik?: Buffer, tip?: '0'|'5'|'2'|'g'|'x'|'L', bag?: string }>): Buffer` (512 baytlık ustar başlıkları; `tip 'g'` ilk girdi olarak koyulur); `taklitSunucuKur({ girdiler, damga, commit, bozukYol? }): Promise<{ taban, istekler: string[], kapat }>` — `http.createServer`: `/tags` → `[{ name: damga, commit: { sha: commit } }]`, `/git/trees/<commit>` → `{ sha: commit, truncated: false, tree: blob girdileri }`, `/archive/<damga>.tar.gz` → 302 `/arsiv/<damga>.tgz`, `/arsiv/<damga>.tgz` → `gzipSync(ustarUret(...))`.

```js
test('tarCoz kok onekini dusurur, pax global basligini atlar', () => {
  const b = ustarUret([{ yol: 'pax_global_header', tip: 'g', icerik: Buffer.from('52 comment=abc\n') }, { yol: 'skills-202601020000/', tip: '5' }, { yol: 'skills-202601020000/README.md', icerik: Buffer.from('x') }])
  assert.deepEqual([...tarCoz(b).keys()], ['README.md'])
})

test('tarCoz .. yolunu ve simgebagi reddeder', () => {
  assert.throws(() => tarCoz(ustarUret([{ yol: 'r/../a', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
  assert.throws(() => tarCoz(ustarUret([{ yol: 'r/a', tip: '2', bag: '/etc/passwd' }])), { code: 'ARSIV-BOZUK' })
})

test('blobSha1 git blob ozeti verir, agacOzeti siraya duyarli', () => {
  assert.equal(blobSha1(Buffer.from('')), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')
  assert.equal(agacOzetiHesapla(new Map([['b', '2'], ['a', '1']])), agacOzetiHesapla(new Map([['a', '1'], ['b', '2']])))
})

test('agactanHarita kesilmis agaci ve yabanci kipi reddeder', () => {
  assert.throws(() => agactanHarita({ truncated: true, tree: [] }), { code: 'ARSIV-UYUMSUZ' })
  assert.throws(() => agactanHarita({ tree: [{ path: 'a', mode: '120000', type: 'blob', sha: 'x' }] }), { code: 'ARSIV-UYUMSUZ' })
})

test('arsivIcerigiGetir icerigi bayt bayt esitler ve ozeti profilde tutar', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }, { yol: 'sp-a/SKILL.md', icerik: Buffer.from('---\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    const r = await arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(r.damga, 'v202601020000')
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    assert.equal(profilOku(sunucu.tmp).agacOzeti, agacOzetiHesapla(dizindenHarita(kok)))
    assert.ok(sunucu.istekler.includes('/tags'))
  } finally { await sunucu.kapat() }
})

test('arsiv bozuk blobda ARSIV-UYUMSUZ verir ve icerigi dokunmaz', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }], bozukYol: 'README.md' })
  try {
    const kok = join(sunucu.tmp, 'sp-skills'); mkdirSync(kok); writeFileSync(join(kok, 'eski.txt'), 'eski')
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'ARSIV-UYUMSUZ' })
    assert.equal(readFileSync(join(kok, 'eski.txt'), 'utf8'), 'eski')
  } finally { await sunucu.kapat() }
})

test('--surum verilen etiket istegi atlanir; yerel sapma --ez ister', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    await arsivIcerigiGetir({ kok, damga: 'v202601020000', taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(sunucu.istekler.includes('/tags'), false)
    writeFileSync(join(kok, 'README.md'), 'degisti')
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'YEREL-DEGISIKLIK' })
    await arsivIcerigiGetir({ kok, ez: true, taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
  } finally { await sunucu.kapat() }
})

test('indir boyut ust sinininda INDIRME-HATASI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.alloc(4096) }] })
  try {
    await assert.rejects(indir(`${sunucu.taban.arsiv}/v202601020000.tar.gz`, { enCokBayt: 512 }), { code: 'INDIRME-HATASI' })
  } finally { await sunucu.kapat() }
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `blobSha1 is not a function`.

- [ ] **Step 3: Implement**

`arsivIcerigiGetir` sırası: `<kok>/.git` varsa `KAYNAK-UYUMSUZ` → `damga ??=` `apiGetir('/tags?per_page=100')` içinden `enYeniDamga`; yoksa `DAMGA-YOK` → `commit` = etiketler yanıtındaki `commit.sha` (damga verildiyse `apiGetir('/git/ref/tags/<damga>')` → `object.sha`; `type === 'tag'` ise `ARSIV-UYUMSUZ`) → `agac = apiGetir('/git/trees/<commit>?recursive=1')`, `beklenen = agactanHarita(agac)` → profil varsa ve `agacOzeti` farklıysa ve `!ez` → `YEREL-DEGISIKLIK` → `tampon = indir(taban.arsiv + '/' + damga + '.tar.gz')` → `cozulmus = tarCoz(tampon)`; yol kümeleri ya da herhangi bir blob özeti eşleşmezse `ARSIV-UYUMSUZ` → aşama dizini `<kok>-yeni-<pid>`: dosyalar yazılır, doğrulanır (`dizindenHarita(asama)` ile `beklenen` eşitliği) → `<kok>` içindeki girdiler listelenip silinir (`temizlenen`) → aşamadaki girdiler `renameSync` ile taşınır → aşama kaldırılır (hata durumunda `finally`'de aşama silinir) → profil güncellenir (`kok`, `kaynak: 'arsiv'`, `damga`, `commit`, `agacOzeti`). `indir`: `fetch(url, { redirect: 'manual', headers, signal: AbortSignal.timeout(...) })`; 3xx → `Location` ile en çok `yonlendirme` kez; 4xx/5xx → `INDIRME-HATASI`; `content-length` > sınır ya da akış sırasında aşım → `INDIRME-HATASI`.

- [ ] **Step 4: Run tests**

Run: `node --test core/sp-core.test.mjs`
Expected: 97 pass.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: gitsiz arsiv tasiyicisi blob ozetleriyle dogrulanarak eklendi"
```

---

### Task 8: `sync` orkestrasyonu ve CLI

**Files:**
- Modify: `core/sp-core.mjs`, `core/sp-core.test.mjs`

**Interfaces:**
- Consumes: Görev 4–7 ürettikleri.
- Produces: `export function kilitAl(evDizini = homedir()): () => void` (`~/.sp-core/sync.lock`, `flag: 'wx'`, içeriği `pid`; PID canlıysa `SENKRON-SURUYOR`, bayatsa silinip yeniden denenir).
- `export async function syncCalistir(secenek: { root?: string, kaynak?: 'git'|'arsiv', surum?: string, ez?: boolean, harness?: string, hook?: boolean, seviye?: number, mod?: string, dest?: string, evDizini?: string, ortam?: object, taban?: object, cikti?: (satir: string) => void }): Promise<number>`.
- CLI: `sync` komutu `anaCalistir` içinde `await syncCalistir({...})`; hata `HATA <KOD>: <ileti>` ve çıkış 1; kullanım satırları `sync` içerecek biçimde güncellenir; `anaCalistir` `async` olur.

- [ ] **Step 1: Write the failing tests**

```js
test('kilitAl ayni surecte ikinci kez SENKRON-SURUYOR verir, bayat kilidi kaldirir', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const birak = kilitAl(ev)
  try { assert.throws(() => kilitAl(ev), { code: 'SENKRON-SURUYOR' }) } finally { birak() }
  mkdirSync(join(ev, '.sp-core'), { recursive: true })
  writeFileSync(join(ev, '.sp-core', 'sync.lock'), '999999999') // olmayan PID
  kilitAl(ev)()
})

test('sync CLI git yolu: SENKRON satiri, profil, kirik baglanti temizligi', async () => {
  const t = taklitUzakKur({ etiketsizCommit: true }) // ucuncu commit etiketsiz: yayimlanmamis = 1
  const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const hedef = join(ev, 'hedef')
  const ortam = { ...process.env, ...t.ortam, USERPROFILE: ev, HOME: ev }
  const sur = (...ek) => spawnSync(process.execPath, [join(klon, 'core', 'sp-core.mjs'), 'sync', '--root', klon, ...ek], { encoding: 'utf8', env: ortam, cwd: tmpdir() })
  const a = sur('--harness', 'claude', '--dest', hedef)
  assert.equal(a.status, 0, a.stdout + a.stderr)
  assert.match(a.stdout, /^SENKRON kaynak=git damga=v202601020000 onceki=yok commit=[0-9a-f]{7,40}$/m)
  assert.match(a.stdout, /^dogrulama=tamam$/m)
  assert.match(a.stdout, /UYARI.*yayimlanmamis commit/)
  assert.equal(profilOku(ev).profiler[0].harness, 'claude')
  assert.equal(profilOku(ev).damga, 'v202601020000')
  assert.equal(existsSync(join(hedef, 'sp-iki', 'SKILL.md')), true)
  // eski damgaya dönüp yeniden senkron: kaldırılan bağlantı raporlanır
  sur('--surum', 'v202601010000')
  assert.throws(() => lstatSync(join(hedef, 'sp-iki'))) // kirik baglanti kaldirildi
  const b = sur()
  assert.equal(b.status, 0, b.stdout + b.stderr)
  assert.match(b.stdout, /^SENKRON kaynak=git damga=v202601020000 onceki=v202601010000/m)
})

test('sync profili yazamazsa PROFIL-YAZILAMADI ile durur', async () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); mkdirSync(join(ev, '.sp-core'), { recursive: true }); mkdirSync(profilYolu(ev))
  const r = await syncCalistir({ root: klon, harness: 'claude', dest: join(ev, 'hedef'), evDizini: ev, ortam: t.ortam, cikti: () => {} })
  assert.equal(r, 1)
})

test('sync profilsiz ve --harness sizde uyari verir, kurulumu atlar', async () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const satirlar = []
  const r = await syncCalistir({ root: klon, evDizini: ev, ortam: t.ortam, cikti: (s) => satirlar.push(s) })
  assert.equal(r, 0)
  assert.ok(satirlar.some((s) => s.startsWith('UYARI') && s.includes('kurulum profili yok')))
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test core/sp-core.test.mjs`
Expected: `kilitAl is not a function`; `sync` CLI çıkış 2 (bilinmeyen komut).

- [ ] **Step 3: Implement**

`syncCalistir` sırası (tüm adımlar `try/finally` içinde kilit ile): `kok = resolve(secenek.root ?? profilOku(ev).kok ?? modulKoku())` (arsiv kaynağında varsayılan `join(homedir(), 'sp-skills')`) → `kaynak = secenek.kaynak ?? profil.kaynak ?? (existsSync(join(kok, '.git')) ? 'git' : 'arsiv')` → `icerik = kaynak === 'git' ? gitIcerigiGetir({ kok, damga, ez, ortam, evDizini }) : await arsivIcerigiGetir({ kok, damga, ez, taban, evDizini })` → `cikti('SENKRON kaynak=… damga=… onceki=… commit=…')` → profil yoksa ve `harness` verilmemişse `UYARI kurulum profili yok…` ve kurulum atlanır → profildeki her profil için alt süreç `node <kok>/core/sp-core.mjs install --root <kok> --harness <ad> [--hook] [--level N] [--mode M] [--dest D]` (`stdio: 'inherit'`; çıkış ≠ 0 → `KURULUM`) → her profil için `kirikBaglantilariTemizle` → `cikti('kurulan=<n> atlanan=<m> kaldirilan=<k> temizlenen=<t>')` → `yayimlanmamis > 0` ise `UYARI` → alt süreç `doctor` (çıkış ≠ 0 → `DOGRULAMA`) → profil güncellenir (`kaynak`, `kok`, `damga`, `commit`, `agacOzeti`) → `cikti('dogrulama=tamam')` → `0`. `--harness` ilk kullanımda profili `install` alt süreciyle oluşturur. Modül kökü `kok`'tan farklıysa (npx önyükleme) son satır: `Kurulum tamamlandi; kuresel komut icin: cd "<kok>" && npm link`.

- [ ] **Step 4: Run tests and gates**

Run: `node --test core/sp-core.test.mjs && node core/sp-core.mjs doctor && node core/sp-core.mjs bench --gate && git diff --check`
Expected: 101 pass; `doctor` çıkış 0; `KAPI seviye=1`; `git diff --check` çıktısız.

- [ ] **Step 5: Commit**

```bash
git add core/sp-core.mjs core/sp-core.test.mjs
git commit -m "sp-core: sync komutu kilit, yeniden yurutme ve dogrulama ile eklendi"
```

---

### Task 9: README, yayın ve GitHub sayfası

**Files:**
- Modify: `README.md`, `package.json` (yalnız `version`), `docs/superpowers/specs/2026-12-26-sp-skills-sync-design.md` (yalnız uygulama sırasında değişen kararlar)

**Interfaces:**
- Consumes: Görev 1–8.

- [ ] **Step 1: README güncelle**

"Kurulum" bölümü iki yol olarak yeniden yazılır: **Git varsa** (`git clone https://github.com/spgroupenerji/skills.git %USERPROFILE%\sp-skills` → `cd` → `npm link` → `sp-skills doctor` doğrulaması → `sp-skills sync --harness claude --hook`), **Git yoksa** (`npx --yes https://github.com/spgroupenerji/skills/archive/refs/heads/main.tar.gz sync --kaynak arsiv --harness claude --hook` → `cd %USERPROFILE%\sp-skills && npm link`). "Günlük kullanım": `sp-skills sync`. "Yayın akışı (ev)": doğrulama → damga → `package.json` sürümü → commit → etiket → `git push origin main --follow-tags` → `gh release create <damga> --verify-tag`. "Geri alma": `sp-skills sync --surum <damga>`. "Sorun giderme": PATH (`OZET` satırı basılmıyorsa), PowerShell betik ilkesi (`sp-skills.cmd`), proxy (`NODE_USE_ENV_PROXY=1`). Core tablosuna `sync` satırı; "Doğrulama" listesine `git status --short` boşluğu. Sürümleme bölümüne `package.json` türetme formülü.

- [ ] **Step 2: Verify docs against behavior**

Run: `node core/sp-core.mjs` (argümansız) ve README'deki her komut kuru çalıştırmada (`--help` yok; kullanım satırı) kontrol edilir.
Expected: kullanım satırında `sync` görünür; README'deki bayraklar kullanım satırıyla birebir.

- [ ] **Step 3: Independent review**

Bağımsız inceleyici alt ajan tüm dalı gözden geçirir (`git diff main...sp-skills-sync`); bulgular düzeltilir, testler yeniden koşulur.

- [ ] **Step 4: Release**

Damga Türkiye saatinde üretilir (`vYYYYMMDDHHMM`), `package.json.version = surumDenSemver(damga)`; `node --test`, `build`, `doctor`, `bench --gate`, `git diff --check` yeşil; `main` hızlı ileri; commit `sp-skills: damga kilitli senkron yayini (<damga>)`; `git tag <damga>`; `git push origin main --follow-tags`.

- [ ] **Step 5: GitHub page**

`gh repo edit spgroupenerji/skills --description "<onaylı metin>" --add-topic <12 konu>`; `gh release create v202612150423 --verify-tag --title v202612150423 --notes-file <not>`; `gh release create <yeni damga> --verify-tag --title <damga> --notes-file <not>`.

---

## Self-Review

- **Spec coverage:** §5.1 komut yüzeyi → Görev 8; §5.2 profil → Görev 4; §5.3 akış → Görev 8; §5.4 git → Görev 6; §5.5 arşiv → Görev 7; §5.6 temizlik → Görev 5; §5.7 yan düzeltmeler → Görev 1–3; §5.8 çıktı → Görev 8 testi; §5.9 güvenlik → Görev 6 token testi, Görev 7 yol testi; §9 yayın → Görev 9.
- **Step scan:** imza ve testin belirlemediği gövde yalnız algoritmik adımlarda (ustar, sıralı akış) verildi.
- **Type consistency:** `kirikBaglantilariTemizle({ kok, hedef, indeks })`, `gitIcerigiGetir({ kok, damga, ez, ortam, evDizini })`, `arsivIcerigiGetir({ kok, damga, ez, taban, evDizini })`, `syncCalistir(secenek)` adları Görev 5–8'de aynı.
- **Review Focus:** 1 → Görev 1; 2 → Görev 4 ve 8; 3 → Görev 6; 4 → Görev 6; 5 → Görev 7.
- **Proportion:** plan, spec'ten kısadır; kod blokları yalnız test adları ve kesinler.
