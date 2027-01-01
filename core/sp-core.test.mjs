import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync, lstatSync, readdirSync, symlinkSync, unlinkSync, rmSync, copyFileSync, openSync, closeSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { pathToFileURL, fileURLToPath } from 'node:url'
import { createServer } from 'node:http'
import { gzipSync } from 'node:zlib'
import { onBilgiAyir, turkceKatla, indeksiKur, indeksiYaz, tokenEst, doctorCalistir, yetenekCoz, bloguUret, tabanCizgiCoz, metrikleriHesapla, kapiKarariVer, hookGirdisiOku, hookCiktisiUret, gorulduOku, gorulduYaz, durumYolu, kurCalistir, anaGirisMi, profilYolu, profilOku, profilYaz, kirikBaglantilariTemizle, gitCalistir, originDogrula, enYeniDamga, gitIcerigiGetir, blobSha1, agactanHarita, tarCoz, arsivCoz, agacOzetiHesapla, dizindenHarita, indir, apiGetir, arsivIcerigiGetir, kilitAl, syncCalistir, urlKullaniciBilgisiMaskele, proxyIpucu } from './sp-core.mjs'
import SpCorePlugin, { oturumDurumuYarat, baglamOlayiniIsle } from './opencode/sp-core.plugin.mjs'

const depokoku = fileURLToPath(new URL('..', import.meta.url))

// git komutunu verilen dizin ve ortamla calistirir; sifir disi cikista testi kirdirir ve sonucu dondurur
function gitKomutu(cwd, ortam, ...args) {
  const r = spawnSync('git', args, { cwd, env: ortam, encoding: 'utf8', windowsHide: true })
  assert.equal(r.status, 0, `git ${args.join(' ')} basarisiz: ${r.stderr}`)
  return r
}

// sync alt surecini tek bicimde calistirir: betik koku, icerik koku, ortam ve ek argumanlar
function syncSureci(betikKoku, kok, ortam, ...ek) {
  return spawnSync(process.execPath, [join(betikKoku, 'core', 'sp-core.mjs'), 'sync', '--root', kok, ...ek], { encoding: 'utf8', env: ortam, cwd: tmpdir() })
}

function geciciKok(skilller) {
  const kok = mkdtempSync(join(tmpdir(), 'spcore-'))
  mkdirSync(join(kok, 'core'), { recursive: true })
  const satirlar = []
  for (const s of skilller) {
    mkdirSync(join(kok, s.id), { recursive: true })
    writeFileSync(join(kok, s.id, 'SKILL.md'), s.icerik, 'utf8')
    satirlar.push(`| [\`${s.id}\`](${s.id}/SKILL.md) | ${s.surum} | kapsam |`)
  }
  writeFileSync(join(kok, 'README.md'), '# Katalog\n\n' + satirlar.join('\n') + '\n', 'utf8')
  return kok
}

function skillIcerik(id, aciklama, extraGovde = '', surum = 'v202612150000') {
  return `---\nname: ${id}\ndescription: "${aciklama}"\nversion: "${surum}"\n---\n# ${id}\n${extraGovde}`
}

test('onBilgiAyir tirnakli ve katlanmis aciklamayi okur', () => {
  const r = onBilgiAyir('---\nname: x\ndescription: "uzun bir\n  aciklama"\nversion: "v202612150000"\n---\nGovde')
  assert.equal(r.name, 'x')
  assert.match(r.description, /uzun bir\s+aciklama/)
  assert.equal(r.version, 'v202612150000')
})

test('onBilgiAyir duz cok satirli aciklamayi katlar', () => {
  const r = onBilgiAyir('---\nname: y\ndescription: Birinci satir\n  ikinci satir\nversion: v202612150000\n---\nGovde')
  assert.match(r.description, /Birinci satir\s+ikinci satir/)
})

test('onBilgiAyir anchor ve alias iceren cepheyi reddeder', () => {
  assert.throws(
    () => onBilgiAyir('---\nname: &a x\ndescription: *a\n---\nG'),
    (e) => e.code === 'CEPHE_YASAK',
  )
})

test('onBilgiAyir 64 KiB ustunu reddeder', () => {
  const buyuk = '---\nname: x\ndescription: ' + 'a'.repeat(70 * 1024) + '\n---\nG'
  assert.throws(() => onBilgiAyir(buyuk), (e) => e.code === 'CEPHE_BUYUK')
})

test('onBilgiAyir cephe yoksa null doner', () => {
  assert.equal(onBilgiAyir('# Baslik\nGovde'), null)
})

test('turkceKatla İ ve I harflerini dogru katlar', () => {
  assert.equal(turkceKatla('İSTANBUL IĞDIR'), 'istanbul ığdır')
})

test('tokenEst karakter/4 tavan deger tahminidir', () => {
  assert.equal(tokenEst('abcd'), 1)
  assert.equal(tokenEst('abcde'), 2)
  assert.equal(tokenEst(''), 0)
})

test('indeksiKur tum sp-* skillerini deterministik uretir', () => {
  const a = indeksiKur('.')
  const b = indeksiKur('.')
  const beklenen = readdirSync('.', { withFileTypes: true }).filter((g) => g.isDirectory() && g.name.startsWith('sp-')).length
  assert.equal(a.skilller.length, beklenen)
  assert.deepEqual(a, b)
  const spa = a.skilller.find((s) => s.id === 'sp-mimari-web-spa')
  assert.ok(spa.aciklamaKarakter <= 240, 'spa aciklamasi Gorev 9 ile 240 hedefi altinda')
  assert.ok(spa.govde.satir > 0 && spa.govde.satir <= 500)
  assert.ok(Array.isArray(spa.tetikler))
  assert.equal(spa.composes[0].skill, 'sp-dizayn-web-uygulama')
})

test('indeks __pycache__, .pyc ve nokta girdilerini listelemez', () => {
  const kok = geciciKok([{ id: 'sp-x', surum: 'v202612150000', icerik: skillIcerik('sp-x', 'kisa aciklama') }])
  mkdirSync(join(kok, 'sp-x', 'scripts', '__pycache__'), { recursive: true })
  writeFileSync(join(kok, 'sp-x', 'scripts', 'a.py'), "print('x')\n", 'utf8')
  writeFileSync(join(kok, 'sp-x', 'scripts', '__pycache__', 'a.cpython-314.pyc'), 'x')
  writeFileSync(join(kok, 'sp-x', 'Thumbs.db'), 'x')
  mkdirSync(join(kok, 'sp-x', '.vscode'))
  writeFileSync(join(kok, 'sp-x', '.vscode', 's.json'), 'x')
  const yollar = indeksiKur(kok).skilller.find((s) => s.id === 'sp-x').referanslar.map((f) => f.yol)
  assert.deepEqual(yollar, ['scripts/a.py'])
})

test('indeksiYaz dosyayi yazar ve ozet doner', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  const r = indeksiYaz(kok)
  assert.equal(r.yol, 'core/index.json')
  assert.match(r.ozet, /^[0-9a-f]{64}$/)
  assert.equal(r.ozet, createHash('sha256').update(readFileSync(join(kok, 'core', 'index.json'))).digest('hex'))
})

test('doctor 481 karakter aciklamayi hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'a'.repeat(481)) }])
  indeksiYaz(kok)
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'aciklama-uzun' && h.skill === 'sp-test'))
})

test('doctor anchor cepheyi cokmeden hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: '---\nname: &a sp-test\ndescription: *a\nversion: "v202612150000"\n---\nG' }])
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'cephe-hatasi'))
})

test('doctor bozuk meta.composes tipini cokmeden hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({ 'sp-test': { tetikler: ['x'], composes: 'sp-yok' } }), 'utf8')
  indeksiYaz(kok)
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'meta-hatasi'))
})

test('doctor cephe yoklugunu hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: '# Cephe yok\nGovde' }])
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'cephe-yok'))
})

test('doctor bayat indeksi yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  indeksiYaz(kok)
  writeFileSync(join(kok, 'sp-test', 'SKILL.md'), skillIcerik('sp-test', 'degisti ama build yok'), 'utf8')
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'indeks-bayat'))
})

test('doctor damga uyumsuzlugunu yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202601010101', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  indeksiYaz(kok)
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'damga-uyumsuz'))
})

test('doctor olmayan referans baglantisini yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama', '\n[Bak](references/yok.md)\n') }])
  indeksiYaz(kok)
  const r = doctorCalistir(kok)
  assert.ok(r.hatalar.some((h) => h.kod === 'referans-yok'))
})

test('doctor gecerli fiksturde yesil baslangic toplamini raporlar', () => {
  const aciklama = 'kisa ve gecerli bir aciklama'
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', aciklama) }])
  indeksiYaz(kok)
  const r = doctorCalistir(kok)
  assert.deepEqual(r.hatalar, [])
  assert.equal(r.baslangicTokenToplam, tokenEst(aciklama))
})

test('doctor CLI yesilde 0 kirmizida 1 ile cikar', () => {
  const iyi = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  indeksiYaz(iyi)
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'doctor', '--root', iyi], { encoding: 'utf8' })
  assert.equal(a.status, 0, a.stdout + a.stderr)
  const kotu = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'a'.repeat(481)) }])
  indeksiYaz(kotu)
  const b = spawnSync(process.execPath, ['core/sp-core.mjs', 'doctor', '--root', kotu], { encoding: 'utf8' })
  assert.equal(b.status, 1)
  assert.match(b.stdout, /aciklama-uzun/)
})

test('acik isimlendirme kapiyi bypass eder', () => {
  const indeks = indeksiKur('.')
  const r = yetenekCoz(indeks, 'sp-mimari-web-spa kullan')
  assert.equal(r.oneri[0].id, 'sp-mimari-web-spa')
})

test('buyuk İ/I içeren mesaj dogru skilli bulur', () => {
  const indeks = indeksiKur('.')
  const r = yetenekCoz(indeks, "İSTANBUL'DA TELİFSİZ GÖRSEL BUL")
  assert.ok(r.oneri.some((o) => o.id === 'sp-gorsel-tedarik'))
})

test('olumsuz tetik yanlis skilli eler ama dogruyu elemez', () => {
  const indeks = indeksiKur('.')
  const r = yetenekCoz(indeks, 'AI görsel üretimi istemiyorum, stok video tedarik et')
  const idler = r.oneri.map((o) => o.id)
  assert.ok(!idler.includes('sp-gorsel-tedarik'), idler.join(','))
  assert.ok(idler.includes('sp-video-tedarik'), idler.join(','))
})

test('elIle skill otomatik onerilmez, isimle bypass edilir', () => {
  const indeks = indeksiKur('.')
  const genel = yetenekCoz(indeks, 'sade sakin az çok kuralıyla bir his istiyorum')
  assert.ok(!genel.oneri.some((o) => o.id === 'sp-zen-dizayn'))
  const panel = yetenekCoz(indeks, 'oturumlu panel modülü ve yetki akışı')
  assert.ok(!panel.oneri.some((o) => o.id === 'sp-mimari-web-uygulama'))
  const isimli = yetenekCoz(indeks, 'sp-zen-dizayn kullan')
  assert.ok(isimli.oneri.some((o) => o.id === 'sp-zen-dizayn'))
  const panelIsimli = yetenekCoz(indeks, 'sp-mimari-web-uygulama ile panel modülü')
  assert.ok(panelIsimli.oneri.some((o) => o.id === 'sp-mimari-web-uygulama'))
})

test('manuel matris: uc beceri otomatik, digerleri elIle', () => {
  const indeks = indeksiKur('.')
  const otomatik = new Set(['sp-google-web-ai', 'sp-gorsel-tedarik', 'sp-video-tedarik'])
  for (const s of indeks.skilller) assert.equal(s.elIle, !otomatik.has(s.id), s.id)
})

test('zayif eslesmede oneri bos', () => {
  const indeks = indeksiKur('.')
  assert.deepEqual(yetenekCoz(indeks, 'teşekkürler, eline sağlık').oneri, [])
})

test('resolve CLI metinle oneri basar, metinsiz 2 ile cikar', () => {
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'resolve', '--text', 'stok video tedarik et, sessize al'], { encoding: 'utf8' })
  assert.equal(a.status, 0, a.stdout + a.stderr)
  assert.match(a.stdout, /sp-video-tedarik/)
  const b = spawnSync(process.execPath, ['core/sp-core.mjs', 'resolve'], { encoding: 'utf8' })
  assert.equal(b.status, 2)
  const c = spawnSync(process.execPath, ['core/sp-core.mjs', 'resolve', '--text', 'teşekkürler', '--json'], { encoding: 'utf8' })
  assert.equal(JSON.parse(c.stdout).oneri.length, 0)
})

test('resolve CLI gecersiz --max ve --level degerlerini 2 ile reddeder', () => {
  for (const ek of [['--max', '-1'], ['--max', '1.5'], ['--level', '5'], ['--level', 'x']]) {
    const r = spawnSync(process.execPath, ['core/sp-core.mjs', 'resolve', '--text', 'panel modülü', ...ek], { encoding: 'utf8' })
    assert.equal(r.status, 2, `${ek.join(' ')}: ${r.stdout}${r.stderr}`)
    assert.match(r.stderr, /kullanim/)
  }
})

test('doctor meta bilinmeyen hedefi ve donguyu yakalar', () => {
  const kok = geciciKok([
    { id: 'sp-a', surum: 'v202612150000', icerik: skillIcerik('sp-a', 'kisa') },
    { id: 'sp-b', surum: 'v202612150000', icerik: skillIcerik('sp-b', 'kisa') },
  ])
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({
    'sp-a': { composes: [{ skill: 'yok-boyle', mode: 'required' }] },
  }), 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'meta-hedef-yok'))
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({
    'sp-a': { composes: [{ skill: 'sp-b', mode: 'required' }] },
    'sp-b': { composes: [{ skill: 'sp-a', mode: 'required' }] },
  }), 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'meta-dongu'))
})

test('seviye2 composes bagimliligini pointer olarak ekler, govde sizdirmaz', () => {
  const govdeSatiri = 'B'.repeat(80)
  const kayit = (id, aciklama, composes, elIle = false) => ({
    id, ad: id, aciklama, surum: '', yol: `${id}/SKILL.md`,
    tetikler: id === 'sp-a' ? ['alfa'] : [], olumsuzTetikler: [], composes, elIle,
  })
  const indeks = {
    skilller: [
      kayit('sp-a', govdeSatiri, [{ skill: 'sp-b', mode: 'required' }]),
      kayit('sp-b', 'beta', []),
    ],
  }
  const r = yetenekCoz(indeks, 'alfa', { seviye: 2 })
  assert.ok(r.oneri.some((o) => o.id === 'sp-a'))
  assert.ok(r.bagimliliklar.some((b) => b.id === 'sp-b' && b.kimden === 'sp-a'))
  assert.match(r.blok, /gerekir: sp-b/)
  assert.ok(!r.blok.includes(govdeSatiri))
})

test('seviye2 elIle bagimliligi otomatik eklemez', () => {
  const kayit = (id, composes, elIle = false) => ({
    id, ad: id, aciklama: '', surum: '', yol: `${id}/SKILL.md`,
    tetikler: id === 'sp-a' ? ['alfa'] : [], olumsuzTetikler: [], composes, elIle,
  })
  const indeks = {
    skilller: [
      kayit('sp-a', [{ skill: 'sp-b', mode: 'required' }]),
      kayit('sp-b', [], true),
    ],
  }
  const r = yetenekCoz(indeks, 'alfa', { seviye: 2 })
  assert.ok(r.oneri.some((o) => o.id === 'sp-a'))
  assert.deepEqual(r.bagimliliklar, [])
  assert.doesNotMatch(r.blok, /gerekir: sp-b/)
})

test('seviye1 bagimlilik eklemez ama blok birincilleri tasir', () => {
  const indeks = indeksiKur('.')
  const r = yetenekCoz(indeks, 'sp-mimari-web-uygulama ile htmx yetki akışı katmanlarını çıkar', { seviye: 1 })
  assert.deepEqual(r.bagimliliklar, [])
  assert.match(r.blok, /sp-mimari-web-uygulama \(yol: sp-mimari-web-uygulama\/SKILL\.md\)/)
  assert.doesNotMatch(r.blok, /gerekir:/)
})

test('composes dongusu sonsuza girmez ve tekillestirir', () => {
  const kayit = (id, composes) => ({
    id, ad: id, aciklama: '', surum: '', yol: `${id}/SKILL.md`,
    tetikler: id === 'sp-a' ? ['alfa'] : [], olumsuzTetikler: [], composes, elIle: false,
  })
  const indeks = {
    skilller: [
      kayit('sp-a', [{ skill: 'sp-b', mode: 'required' }]),
      kayit('sp-b', [{ skill: 'sp-a', mode: 'required' }]),
    ],
  }
  const r = yetenekCoz(indeks, 'alfa', { seviye: 2 })
  assert.equal(r.bagimliliklar.filter((b) => b.id === 'sp-b').length, 1)
})

test('goruldu kümesindeki skill tekrar onerilmez', () => {
  const indeks = indeksiKur('.')
  const metin = 'stok video tedarik et'
  const ilk = yetenekCoz(indeks, metin)
  const id = ilk.oneri[0].id
  const ikinci = yetenekCoz(indeks, metin, { goruldu: new Set([id]) })
  assert.ok(!ikinci.oneri.some((o) => o.id === id))
})

test('blok butcesi bagimliligi dusurur, birincili dusurmez', () => {
  const kayit = (id, composes) => ({
    id, ad: id, aciklama: '', surum: '', yol: `${id}/SKILL.md`,
    tetikler: id === 'sp-a' ? ['alfa'] : [], olumsuzTetikler: [], composes, elIle: false,
  })
  const indeks = {
    skilller: [
      kayit('sp-a', [{ skill: 'sp-b', mode: 'required' }]),
      kayit('sp-b', []),
    ],
  }
  const metin = 'alfa'
  assert.equal(yetenekCoz(indeks, metin, { seviye: 2 }).bagimliliklar.length, 1)
  const r = yetenekCoz(indeks, metin, { seviye: 2, blokUst: 10 })
  assert.deepEqual(r.bagimliliklar, [])
  assert.ok(r.oneri.length > 0)
  assert.match(r.blok, /ilgili-yetenekler/)
})

test('bloguUret bos sonucda bos metin doner', () => {
  assert.equal(bloguUret({ oneri: [], bagimliliklar: [] }), '')
})

test('metrikleriHesapla el hesabi ile eslesir', () => {
  const vakalar = [
    { id: 'v1', expect: ['a'] },
    { id: 'v2', expect: ['b'] },
    { id: 'v3', expect: [] },
    { id: 'v4', expect: ['a'] },
  ]
  const cozumler = {
    v1: { oneri: [{ id: 'a' }] },
    v2: { oneri: [{ id: 'x' }] },
    v3: { oneri: [{ id: 'a' }] },
    v4: { oneri: [] },
  }
  const m = metrikleriHesapla(vakalar, cozumler)
  assert.equal(m.dogru5Yuzde, 33)
  assert.equal(m.yanlisTetikYuzde, 50)
  assert.equal(m.n, 4)
})

test('kapiKarariVer mutlak taban kurallarini uygular', () => {
  const taban = { dogru5Yuzde: 100, yanlisTetikYuzde: 77 }
  // heldout gercegi: baz recall yuksek ama cok gurultulu; cozucu temiz ve taban ustundeyse seviye 1
  assert.equal(kapiKarariVer({ dogru5Yuzde: 63, yanlisTetikYuzde: 14 }, taban).seviye, 1)
  assert.equal(kapiKarariVer({ dogru5Yuzde: 45, yanlisTetikYuzde: 10 }, taban).seviye, 0)
  assert.equal(kapiKarariVer({ dogru5Yuzde: 90, yanlisTetikYuzde: 40 }, taban).seviye, 0)
  assert.equal(kapiKarariVer({ dogru5Yuzde: 90, yanlisTetikYuzde: 20 }, { dogru5Yuzde: 80, yanlisTetikYuzde: 10 }).seviye, 0)
})

test('cases.json semasi ve dagilimi plana uygun', () => {
  const vakalar = JSON.parse(readFileSync('core/bench/cases.json', 'utf8'))
  const idler = new Set(vakalar.map((v) => v.id))
  assert.equal(idler.size, vakalar.length, 'vaka idleri tekil olmali')
  const indeks = indeksiKur('.')
  const skillIdleri = new Set(indeks.skilller.map((s) => s.id))
  for (const v of vakalar) {
    assert.ok(v.expect.every((e) => skillIdleri.has(e)), `${v.id}: bilinmeyen skill ${v.expect.join(',')}`)
  }
  for (const s of indeks.skilller) {
    const dev = vakalar.filter((v) => v.kumesi === 'dev' && v.kind === 'positive' && v.expect.includes(s.id))
    const held = vakalar.filter((v) => v.kumesi === 'heldout' && v.kind === 'positive' && v.expect.includes(s.id))
    assert.ok(dev.length >= 3, `${s.id} dev positive ${dev.length} < 3`)
    assert.ok(held.length >= 2, `${s.id} heldout positive ${held.length} < 2`)
  }
  const negatifler = vakalar.filter((v) => v.kind === 'negative')
  assert.ok(negatifler.length >= 6)
  assert.ok(negatifler.every((v) => v.expect.length === 0))
  assert.ok(vakalar.filter((v) => v.kind === 'boundary').length >= 2)
})

test('boundary vakalari gercek indekste dogru skilli bulur', () => {
  const vakalar = JSON.parse(readFileSync('core/bench/cases.json', 'utf8'))
  const indeks = indeksiKur('.')
  for (const v of vakalar.filter((x) => x.kind === 'boundary')) {
    const r = yetenekCoz(indeks, v.text, { seviye: 2 })
    const idler = r.oneri.map((o) => o.id)
    assert.ok(v.expect.some((e) => idler.includes(e)), `${v.id}: ${idler.join(',')}`)
  }
})

test('bench CLI rapor ve kapi satiri basar, cikis hukumle tutarli', () => {
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'bench', '--gate'], { encoding: 'utf8' })
  assert.match(a.stdout, /heldout: n=\d+ dogru5=%\d+ yanlis=%\d+/)
  const m = a.stdout.match(/KAPI seviye=([01])/)
  assert.ok(m, a.stdout)
  assert.equal(a.status, m[1] === '1' ? 0 : 1, a.stdout + a.stderr)
})

test('hookGirdisiOku alan varyantlarini esler', () => {
  const a = hookGirdisiOku(JSON.stringify({ prompt: 'merhaba', session_id: 's1', cwd: '/x' }))
  assert.equal(a.metin, 'merhaba'); assert.equal(a.oturumId, 's1'); assert.equal(a.cwd, '/x')
  const b = hookGirdisiOku(JSON.stringify({ message: [{ type: 'text', text: 'parca bir' }, { type: 'text', text: 'parca iki' }], sessionId: 's2' }))
  assert.equal(b.metin, 'parca bir parca iki'); assert.equal(b.oturumId, 's2')
  const c = hookGirdisiOku(JSON.stringify({ input: { prompt: 'ic ice' } }))
  assert.equal(c.metin, 'ic ice')
})

test('hookGirdisiOku bozuk JSONda null doner', () => {
  assert.equal(hookGirdisiOku('bozuk{'), null)
  assert.equal(hookGirdisiOku(''), null)
  assert.equal(hookGirdisiOku(JSON.stringify({ alakasiz: 1 })), null)
})

test('hookCiktisiUret claude zarfini JSON, generic duz metin yapar', () => {
  const sonuc = { blok: '<ilgili-yetenekler>\n- sp-x\n</ilgili-yetenekler>' }
  const claude = JSON.parse(hookCiktisiUret('claude', sonuc))
  assert.equal(claude.hookSpecificOutput.hookEventName, 'UserPromptSubmit')
  assert.equal(claude.hookSpecificOutput.additionalContext, sonuc.blok)
  assert.equal(hookCiktisiUret('generic', sonuc), sonuc.blok)
  assert.equal(hookCiktisiUret('claude', { blok: '' }), '')
})

test('goruldu durumu yazilir okunur, bozuk dosyada bos doner', () => {
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  gorulduYaz('oturum-1', ['sp-a', 'sp-b'], ev)
  assert.deepEqual([...gorulduOku('oturum-1', ev)].sort(), ['sp-a', 'sp-b'])
  assert.equal(gorulduOku('yok-oturum', ev).size, 0)
  writeFileSync(durumYolu('bozuk', ev), 'bozuk{', 'utf8')
  assert.equal(gorulduOku('bozuk', ev).size, 0)
  assert.match(durumYolu('oturum-1', ev), /\.sp-core[\\/]sessions[\\/][0-9a-f]{64}\.json$/)
})

test('hook CLI bozuk stdin ile 0 ve bos cikti verir', () => {
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'hook', '--harness', 'claude'], { encoding: 'utf8', input: 'bozuk{' })
  assert.equal(a.status, 0, a.stderr)
  assert.equal(a.stdout.trim(), '')
})

test('hook CLI claude zarfi ve oturum tekrar engeli calisir', () => {
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const girdi = JSON.stringify({ prompt: 'stok video tedarik et', session_id: 'calisma-1', cwd: '.' })
  const env = { ...process.env, USERPROFILE: ev, HOME: ev }
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'hook', '--harness', 'claude', '--root', '.'], { encoding: 'utf8', input: girdi, env })
  assert.equal(a.status, 0, a.stderr)
  assert.match(JSON.parse(a.stdout).hookSpecificOutput.additionalContext, /sp-video-tedarik/)
  const b = spawnSync(process.execPath, ['core/sp-core.mjs', 'hook', '--harness', 'claude', '--root', '.'], { encoding: 'utf8', input: girdi, env })
  assert.equal(b.status, 0, b.stderr)
  assert.doesNotMatch(b.stdout, /sp-video-tedarik \(yol:/)
})

test('baglamOlayiniIsle son kullanici metninden blok uretir ve tekrar engeller', () => {
  const indeks = indeksiKur('.')
  const durum = oturumDurumuYarat()
  const coz = (metin, goruldu) => yetenekCoz(indeks, metin, { seviye: 1, goruldu })
  const olay = { messages: [{ role: 'assistant', content: 'onceki' }, { role: 'user', content: 'stok video tedarik et' }], sessionID: 's1' }
  const blok = baglamOlayiniIsle(olay, durum, coz)
  assert.match(blok, /sp-video-tedarik \(yol:/)
  const ikinci = baglamOlayiniIsle(olay, durum, coz)
  assert.ok(!ikinci || !ikinci.includes('sp-video-tedarik (yol:'))
})

test('baglamOlayiniIsle kullanici metni yoksa null doner', () => {
  const durum = oturumDurumuYarat()
  assert.equal(baglamOlayiniIsle({ messages: [{ role: 'assistant', content: 'x' }] }, durum, () => null), null)
  assert.equal(baglamOlayiniIsle({}, durum, () => null), null)
})

// eklenti çekirdeği profildeki kökten yüklediği için testler profili geçici ev dizininde kurar
function pluginEvKur(kok = depokoku, seviye = 1) {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  mkdirSync(join(ev, '.sp-core'), { recursive: true })
  writeFileSync(profilYolu(ev), JSON.stringify({ surum: 1, kok, profiler: [{ harness: 'opencode', hook: true, seviye }] }), 'utf8')
  return ev
}

// V2 context hook'unu kaydeden sahte ctx; kaydedilen geri çağırıcıyı tutar
function v2CtxKur() {
  const ctx = {}
  ctx.session = { hook: async (ad, geri) => { ctx.ad = ad; ctx.geri = geri } }
  return ctx
}

test('plugin V2 context hook kaydeder ve sisteme blok ekler', async () => {
  const ctx = v2CtxKur()
  await SpCorePlugin(ctx, { evDizini: pluginEvKur() })
  assert.equal(ctx.ad, 'context')
  const olay = { system: [], messages: [{ role: 'user', content: 'stok video tedarik et' }], sessionID: 'px1' }
  ctx.geri(olay)
  assert.equal(olay.system.length, 1)
  assert.match(olay.system[0].text, /sp-video-tedarik/)
})

test('plugin V1 dususunde transform hook nesnesi doner', async () => {
  const donus = await SpCorePlugin({}, { evDizini: pluginEvKur() })
  const fn = donus['experimental.chat.system.transform']
  assert.equal(typeof fn, 'function')
  const cikti = { system: [] }
  await fn({ messages: [{ role: 'user', content: 'stok video tedarik et' }], sessionID: 'px2' }, cikti)
  assert.equal(cikti.system.length, 1)
  assert.match(String(cikti.system[0].text ?? cikti.system[0]), /sp-video-tedarik/)
})

test('plugin bozuk ctx ile patlamadan yalnizca nesne doner', async () => {
  const donus = await SpCorePlugin(null, { evDizini: pluginEvKur() })
  assert.ok(donus && typeof donus === 'object')
})

test('plugin duzeyi opencode profil kaydindan okur, kayit yoksa 1 kullanir', async () => {
  const cozucuKur = (profiler) => {
    const kok = mkdtempSync(join(tmpdir(), 'spcore-kok-')); mkdirSync(join(kok, 'core'), { recursive: true })
    writeFileSync(join(kok, 'core', 'sp-core.mjs'), [
      'export const yetenekCoz = (indeks, metin, secenek) => { globalThis.__spCoreSeviye = secenek.seviye; return { oneri: [], blok: "" } }',
      `export const profilOku = () => (${JSON.stringify({ profiler })})`,
      'export const indeksiKur = () => ({ skilller: [] })',
    ].join('\n'), 'utf8')
    return kok
  }
  const duzey = async (profiler) => {
    const ctx = v2CtxKur()
    await SpCorePlugin(ctx, { evDizini: pluginEvKur(cozucuKur(profiler)) })
    ctx.geri({ system: [], messages: [{ role: 'user', content: 'oturumlu panel modülü kur' }], sessionID: 'p1' })
    return globalThis.__spCoreSeviye
  }
  assert.equal(await duzey([{ harness: 'opencode', seviye: 2 }]), 2)
  assert.equal(await duzey([{ harness: 'claude', seviye: 2 }]), 1)
})

test('plugin profilsiz yuklenmez, nesne doner ve tek satir uyari basar', async () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const uyarilar = []
  const eskiHata = console.error
  console.error = (satir) => uyarilar.push(satir)
  try {
    assert.deepEqual(await SpCorePlugin({}, { evDizini: ev }), {})
  } finally { console.error = eskiHata }
  assert.equal(uyarilar.length, 1)
  assert.match(uyarilar[0], /^UYARI sp-core: .*sp-skills install --harness opencode --hook çalıştırın$/)
})

test('kurCalistir copy modunda tum skilleri ve coreu kurar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const r = kurCalistir({ kok: '.', harness: 'dsh', hedef: dest, mod: 'copy' })
  const beklenen = readdirSync('.', { withFileTypes: true }).filter((g) => g.isDirectory() && g.name.startsWith('sp-')).length
  assert.equal(r.kurulan.filter((x) => x.startsWith('sp-')).length, beklenen)
  assert.ok(r.kurulan.includes('core'))
  assert.ok(existsSync(join(dest, 'sp-gorsel-tedarik', 'SKILL.md')))
  assert.ok(existsSync(join(dest, 'core', 'sp-core.mjs')))
  assert.ok(existsSync(join(dest, 'core', 'index.json')))
})

test('kurCalistir yabanci dizini ezmez', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  mkdirSync(join(dest, 'sp-zen-dizayn'), { recursive: true })
  writeFileSync(join(dest, 'sp-zen-dizayn', 'keep.txt'), 'benim dosyam', 'utf8')
  const r = kurCalistir({ kok: '.', harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(readFileSync(join(dest, 'sp-zen-dizayn', 'keep.txt'), 'utf8'), 'benim dosyam')
  assert.ok(r.atlanan.some((a) => a.id === 'sp-zen-dizayn'))
})

test('kurCalistir ikinci kosuda ayni dosyalarini atlar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ilk = kurCalistir({ kok: '.', harness: 'dsh', hedef: dest, mod: 'copy' })
  const ikinci = kurCalistir({ kok: '.', harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(ikinci.atlanan.length, ilk.kurulan.length)
  assert.equal(ikinci.kurulan.length, 0)
})

test('kurCalistir opencode hook ile yalniz plugin dosyasini kurar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const pluginHedef = mkdtempSync(join(tmpdir(), 'spcore-plugin-'))
  const r = kurCalistir({ kok: '.', harness: 'opencode', hedef: dest, mod: 'copy', hookMu: true, pluginHedef, seviye: 1 })
  assert.match(r.hookNotu, /plugin kuruldu/)
  // eklenti kaynağıyla bayt bayt aynı kurulur; çekirdeği profildeki kökten yüklediği için yanına kopya taşınmaz
  assert.equal(readFileSync(join(pluginHedef, 'sp-core.plugin.mjs'), 'utf8'), readFileSync('core/opencode/sp-core.plugin.mjs', 'utf8'))
  assert.equal(existsSync(join(pluginHedef, 'sp-core.mjs')), false)
  assert.equal(existsSync(join(pluginHedef, 'index.json')), false)
})

test('kurCalistir claude hookunu yabanciyi koruyarak ve yedekle ekler', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ayarYolu = join(ev, 'settings.json')
  writeFileSync(ayarYolu, JSON.stringify({ tema: 'koyu', hooks: { UserPromptSubmit: [{ hooks: [{ type: 'command', command: 'echo yabanci' }] }] } }), 'utf8')
  const r = kurCalistir({ kok: '.', harness: 'claude', hedef: dest, mod: 'copy', hookMu: true, seviye: 1, ayarYolu })
  assert.match(r.hookNotu, /hook eklendi/)
  const ayar = JSON.parse(readFileSync(ayarYolu, 'utf8'))
  assert.equal(ayar.tema, 'koyu')
  const tum = JSON.stringify(ayar.hooks)
  assert.match(tum, /yabanci/)
  const komutlar = ayar.hooks.UserPromptSubmit.flatMap((g) => g.hooks.map((h) => h.command))
  assert.ok(komutlar.some((k) => k.includes('sp-core.mjs" hook --harness claude')))
  assert.match(readFileSync(ayarYolu + '.sp-core.bak', 'utf8'), /yabanci/)
  const ikinci = kurCalistir({ kok: '.', harness: 'claude', hedef: dest, mod: 'copy', hookMu: true, seviye: 1, ayarYolu })
  assert.match(ikinci.hookNotu, /zaten kurulu/)
})

test('kurCalistir seviye 0 ile hook kurmaz', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ayarYolu = join(ev, 'settings.json')
  writeFileSync(ayarYolu, JSON.stringify({ tema: 'koyu' }), 'utf8')
  const r = kurCalistir({ kok: '.', harness: 'claude', hedef: dest, mod: 'copy', hookMu: true, seviye: 0, ayarYolu })
  assert.match(r.hookNotu, /seviye 0/)
  assert.doesNotMatch(readFileSync(ayarYolu, 'utf8'), /sp-core/)
})

test('kurCalistir junction modunda baglanti kurar', (t) => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  try {
    const r = kurCalistir({ kok: '.', harness: 'dsh', hedef: dest, mod: 'junction' })
    assert.ok(r.kurulan.includes('sp-mimari-web-spa'))
    assert.ok(lstatSync(join(dest, 'sp-mimari-web-spa')).isSymbolicLink())
  } catch (e) {
    t.skip(`junction desteklenmiyor: ${e.message}`)
  }
})

test('kurCalistir copy sonrasi junction istegi kopyayi baglantiya cevirir', (t) => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), '{}', 'utf8')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  try {
    const ilk = kurCalistir({ kok, harness: 'dsh', hedef: dest, mod: 'copy' })
    assert.ok(ilk.kurulan.includes('sp-test'))
    assert.equal(lstatSync(join(dest, 'sp-test')).isSymbolicLink(), false)
    const ikinci = kurCalistir({ kok, harness: 'dsh', hedef: dest, mod: 'junction' })
    assert.ok(ikinci.kurulan.includes('sp-test'))
    assert.ok(lstatSync(join(dest, 'sp-test')).isSymbolicLink())
  } catch (e) {
    if (/EPERM|EACCES|privilege/i.test(String(e.message))) t.skip(`junction desteklenmiyor: ${e.message}`)
    else throw e
  }
})

test('install CLI copy modunda calisir', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'install', '--harness', 'dsh', '--dest', dest, '--mode', 'copy'], { encoding: 'utf8', env: ortam })
  assert.equal(a.status, 0, a.stdout + a.stderr)
  assert.match(a.stdout, /kurulan=\d+/)
})

test('install CLI gecersiz --mode da kurulum yapmadan 2 ile cikar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'install', '--harness', 'dsh', '--dest', dest, '--mode', 'bogus'], { encoding: 'utf8', env: ortam })
  assert.equal(a.status, 2, a.stdout + a.stderr)
  assert.match(a.stderr, /kullanim/)
  assert.deepEqual(readdirSync(dest), []) // hedefe hicbir sey kurulmadi
})

test('install CLI gecersiz --level degerini 2 ile reddeder', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'install', '--harness', 'dsh', '--dest', dest, '--level', '5'], { encoding: 'utf8', env: ortam })
  assert.equal(a.status, 2, a.stdout + a.stderr)
  assert.match(a.stderr, /kullanim/)
  assert.deepEqual(readdirSync(dest), [])
})

test('doctor meta degisince bayat indeksi yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({ 'sp-test': { tetikler: ['alfa'] } }), 'utf8')
  indeksiYaz(kok)
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({ 'sp-test': { tetikler: ['beta'] } }), 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'indeks-bayat'))
})

test('doctor referans dosyasi eklenince bayat indeksi yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  mkdirSync(join(kok, 'sp-test', 'references'), { recursive: true })
  writeFileSync(join(kok, 'sp-test', 'references', 'a.md'), 'a', 'utf8')
  indeksiYaz(kok)
  writeFileSync(join(kok, 'sp-test', 'references', 'b.md'), 'b', 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'indeks-bayat'))
})

test('doctor bozuk meta JSONu hata sayar ve build firlatir', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), '{bozuk', 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'meta-hatasi'))
  assert.throws(() => indeksiKur(kok), (e) => e.code === 'META_BOZUK')
})

test('doctor bilinmeyen meta anahtarini hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), JSON.stringify({ 'yazim-hatali-id': { tetikler: ['x'] } }), 'utf8')
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'meta-bilinmeyen-id'))
})

test('doctor bos adi, bos aciklamayi ve dizinle uyumsuz adi hata sayar', () => {
  const kimliksiz = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: '---\nname: ""\ndescription: "x"\nversion: "v202612150000"\n---\nG' }])
  assert.ok(doctorCalistir(kimliksiz).hatalar.some((h) => h.kod === 'kimlik-yok'))
  const aciklamasiz = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: '---\nname: sp-test\ndescription: ""\nversion: "v202612150000"\n---\nG' }])
  assert.ok(doctorCalistir(aciklamasiz).hatalar.some((h) => h.kod === 'aciklama-yok'))
  const uyumsuz = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: '---\nname: baska-ad\ndescription: "x"\nversion: "v202612150000"\n---\nG' }])
  assert.ok(doctorCalistir(uyumsuz).hatalar.some((h) => h.kod === 'kimlik-uyumsuz'))
})

test('bypass bos ad ile her mesaji yakalamaz', () => {
  const indeks = {
    skilller: [{
      id: 'sp-bos', ad: '', aciklama: '', surum: '', yol: 'sp-bos/SKILL.md',
      tetikler: [], olumsuzTetikler: [], composes: [], elIle: false,
    }],
  }
  assert.deepEqual(yetenekCoz(indeks, 'teşekkürler').oneri, [])
})

test('doctor duz yazilmis olmayan referansi yakalar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama', '\nAyrinti icin bkz references/eksik-dosya.md burada.\n') }])
  indeksiYaz(kok)
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'referans-yok'))
})

test('doctor derin referans yolunu hata sayar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama', '\n[Bak](references/alt/derin.md)\n') }])
  mkdirSync(join(kok, 'sp-test', 'references', 'alt'), { recursive: true })
  writeFileSync(join(kok, 'sp-test', 'references', 'alt', 'derin.md'), 'x', 'utf8')
  indeksiYaz(kok)
  assert.ok(doctorCalistir(kok).hatalar.some((h) => h.kod === 'referans-derinlik'))
})

test('negasyonlu daldaki ifade veto etmez, dogru skill onerilir', () => {
  const indeks = indeksiKur('.')
  const a = yetenekCoz(indeks, 'ai video değil, stok fotoğraf bul').oneri.map((o) => o.id)
  assert.ok(a.includes('sp-gorsel-tedarik'), a.join(','))
  assert.ok(!a.includes('sp-video-tedarik'), a.join(','))
  const b = yetenekCoz(indeks, 'stok fotoğraf değil, stok video tedarik et').oneri.map((o) => o.id)
  assert.ok(b.includes('sp-video-tedarik'), b.join(','))
  assert.ok(!b.includes('sp-gorsel-tedarik'), b.join(','))
})

test('literal İ focus vakasi gorsel tedarik onerir', () => {
  const indeks = indeksiKur('.')
  const idler = yetenekCoz(indeks, "İSTANBUL'DA STOK FOTOĞRAF BUL").oneri.map((o) => o.id)
  assert.ok(idler.includes('sp-gorsel-tedarik'), idler.join(','))
})

test('ascii turkce gorsel tedarik bulur', () => {
  const indeks = indeksiKur('.')
  const idler = yetenekCoz(indeks, 'telifsiz gorsel bul').oneri.map((o) => o.id)
  assert.ok(idler.includes('sp-gorsel-tedarik'), idler.join(','))
})

test('ascii negasyon da calisir', () => {
  const indeks = indeksiKur('.')
  const idler = yetenekCoz(indeks, 'ai video degil, stok fotoğraf bul').oneri.map((o) => o.id)
  assert.ok(idler.includes('sp-gorsel-tedarik'), idler.join(','))
  assert.ok(!idler.includes('sp-video-tedarik'), idler.join(','))
})

function geciciKaynakKok(coreIcerik = 'SURUM1') {
  const kok = mkdtempSync(join(tmpdir(), 'spcore-kaynak-'))
  mkdirSync(join(kok, 'sp-test'), { recursive: true })
  mkdirSync(join(kok, 'core'), { recursive: true })
  writeFileSync(join(kok, 'sp-test', 'SKILL.md'), skillIcerik('sp-test', 'kisa aciklama'), 'utf8')
  writeFileSync(join(kok, 'core', 'sp-core.mjs'), coreIcerik, 'utf8')
  writeFileSync(join(kok, 'core', 'index.json'), '{}', 'utf8')
  return kok
}

test('kurulum kaynaktaki core degisince kopyayi tazeler', () => {
  const kaynak = geciciKaynakKok('SURUM1')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(readFileSync(join(dest, 'core', 'sp-core.mjs'), 'utf8'), 'SURUM1')
  writeFileSync(join(kaynak, 'core', 'sp-core.mjs'), 'SURUM2', 'utf8')
  const r2 = kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.ok(r2.kurulan.includes('core'))
  assert.equal(readFileSync(join(dest, 'core', 'sp-core.mjs'), 'utf8'), 'SURUM2')
})

test('kurCalistir copy modunda yalnizca referans dosyasi degisince kopyayi tazeler', () => {
  const kaynak = geciciKaynakKok('SURUM1')
  mkdirSync(join(kaynak, 'sp-test', 'references'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v1', 'utf8')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(readFileSync(join(dest, 'sp-test', 'references', 'x.md'), 'utf8'), 'v1')
  // SKILL.md ayni kaliyor: eski anahtar degisikligi gormezdi
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v2', 'utf8')
  const r2 = kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.ok(r2.kurulan.includes('sp-test'), JSON.stringify(r2))
  assert.equal(readFileSync(join(dest, 'sp-test', 'references', 'x.md'), 'utf8'), 'v2')
})

test('kurCalistir copy modunda kaynaktan silinen dosyayi kopyadan kaldirir', () => {
  const kaynak = geciciKaynakKok('SURUM1')
  mkdirSync(join(kaynak, 'sp-test', 'references'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v1', 'utf8')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  rmSync(join(kaynak, 'sp-test', 'references', 'x.md'))
  const r2 = kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.ok(r2.kurulan.includes('sp-test'), JSON.stringify(r2))
  assert.equal(existsSync(join(dest, 'sp-test', 'references', 'x.md')), false)
})

test('kurCalistir copy modunda silinen dosyanin bos kalan dizinini kaldirir', () => {
  const kaynak = geciciKaynakKok('SURUM1')
  mkdirSync(join(kaynak, 'sp-test', 'references'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v1', 'utf8')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  rmSync(join(kaynak, 'sp-test', 'references', 'x.md'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(existsSync(join(dest, 'sp-test', 'references')), false)
  assert.equal(existsSync(join(dest, 'sp-test', 'SKILL.md')), true)
})

test('kurCalistir copy modunda eski koku gosteren isareti tazeler, atlama korunur', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: geciciKaynakKok('SURUM1'), harness: 'dsh', hedef: dest, mod: 'copy' })
  // ayni agaci tasiyan yeni kok: kopya atlanir ama isaret yeni koku gosterir
  const kaynak2 = geciciKaynakKok('SURUM1')
  const r2 = kurCalistir({ kok: kaynak2, harness: 'dsh', hedef: dest, mod: 'copy' })
  assert.equal(r2.kurulan.length, 0, JSON.stringify(r2))
  assert.ok(r2.atlanan.some((a) => a.id === 'sp-test' && a.neden === 'ayni'), JSON.stringify(r2))
  assert.equal(readFileSync(join(dest, 'sp-test', '.sp-core-kurulum-isareti'), 'utf8'), resolve(kaynak2))
})

test('kurCalistir copy modunda engellenen yazma KURULUM hatasina cevrilir', () => {
  const kaynak = geciciKaynakKok('SURUM1')
  mkdirSync(join(kaynak, 'sp-test', 'references'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v1', 'utf8')
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' })
  // kopyada dosya yerinde dizin durur: uzerine yazma engellenir
  rmSync(join(dest, 'sp-test', 'references', 'x.md'))
  mkdirSync(join(dest, 'sp-test', 'references', 'x.md', 'engel'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-test', 'references', 'x.md'), 'v2', 'utf8')
  assert.throws(() => kurCalistir({ kok: kaynak, harness: 'dsh', hedef: dest, mod: 'copy' }),
    (e) => e.code === 'KURULUM' && /kopya güncellenemedi/.test(e.message))
})

test('opencode plugin metni duzeyden bagimsiz kaynakla bayt bayt aynidir', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const pluginHedef = mkdtempSync(join(tmpdir(), 'spcore-plugin-'))
  kurCalistir({ kok: '.', harness: 'opencode', hedef: dest, mod: 'copy', hookMu: true, pluginHedef, seviye: 2 })
  const metin = readFileSync(join(pluginHedef, 'sp-core.plugin.mjs'), 'utf8')
  assert.equal(metin, readFileSync('core/opencode/sp-core.plugin.mjs', 'utf8'))
  assert.doesNotMatch(metin, /SEVIYE/)
})

test('opencode plugin yabanci dosyayi yedekleyerek kurar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const pluginHedef = mkdtempSync(join(tmpdir(), 'spcore-plugin-'))
  writeFileSync(join(pluginHedef, 'sp-core.plugin.mjs'), 'yabanci-icerik', 'utf8')
  kurCalistir({ kok: '.', harness: 'opencode', hedef: dest, mod: 'copy', hookMu: true, pluginHedef, seviye: 1 })
  assert.match(readFileSync(join(pluginHedef, 'sp-core.plugin.mjs'), 'utf8'), /SpCorePlugin/)
  assert.equal(readFileSync(join(pluginHedef, 'sp-core.plugin.mjs.sp-core.bak'), 'utf8'), 'yabanci-icerik')
})

test('bozuk claude ayarinda kurulum cokmeden dokunmadigini raporlar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ayarYolu = join(ev, 'settings.json')
  const orijinal = '{"hooks":{"UserPromptSubmit":"bozuk"}}'
  writeFileSync(ayarYolu, orijinal, 'utf8')
  const r = kurCalistir({ kok: '.', harness: 'claude', hedef: dest, mod: 'copy', hookMu: true, seviye: 1, ayarYolu })
  assert.match(r.hookNotu, /dokunulmadi/)
  assert.equal(readFileSync(ayarYolu, 'utf8'), orijinal)
})

test('kok null claude ayarinda kurulum cokmeden dokunmadigini raporlar', () => {
  const dest = mkdtempSync(join(tmpdir(), 'spcore-dest-'))
  const ev = mkdtempSync(join(tmpdir(), 'spcore-ev-'))
  const ayarYolu = join(ev, 'settings.json')
  writeFileSync(ayarYolu, 'null', 'utf8')
  const r = kurCalistir({ kok: '.', harness: 'claude', hedef: dest, mod: 'copy', hookMu: true, seviye: 1, ayarYolu })
  assert.match(r.hookNotu, /dokunulmadı/)
  assert.equal(readFileSync(ayarYolu, 'utf8'), 'null')
})

test('build CLI bozuk metada kodlu hata ile 1 cikar, yigin basmaz', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), '{bozuk', 'utf8')
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'build', '--root', kok], { encoding: 'utf8' })
  assert.equal(a.status, 1)
  assert.match(a.stderr, /META_BOZUK/)
  assert.doesNotMatch(a.stderr, /\n\s+at /)
})

test('resolve CLI bozuk metada kodlu hata ile 1 cikar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  writeFileSync(join(kok, 'core', 'meta.json'), '{bozuk', 'utf8')
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'resolve', '--root', kok, '--text', 'merhaba'], { encoding: 'utf8' })
  assert.equal(a.status, 1)
  assert.match(a.stderr, /META_BOZUK/)
  assert.doesNotMatch(a.stderr, /\n\s+at /)
})

test('bench bayat indeksi degil taze indeksi olcer', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  mkdirSync(join(kok, 'core', 'bench'), { recursive: true })
  writeFileSync(join(kok, 'core', 'bench', 'cases.json'), JSON.stringify([
    { id: 'v1', text: 'sp-test kullan', expect: ['sp-test'], kind: 'positive', kumesi: 'dev' },
    { id: 'v2', text: 'sp-test kullan', expect: ['sp-test'], kind: 'positive', kumesi: 'heldout' },
  ]), 'utf8')
  writeFileSync(join(kok, 'core', 'index.json'), JSON.stringify({ surum: 1, kaynakOzetleri: {}, skilller: [] }), 'utf8')
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'bench', '--root', kok], { encoding: 'utf8' })
  assert.equal(a.status, 0, a.stdout + a.stderr)
  assert.match(a.stdout, /dev: n=1 dogru5=%100/)
})

test('indeksiYaz gecici kokte yazar, gecici dosya birakmaz', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  const r = indeksiYaz(kok)
  assert.equal(r.yol, 'core/index.json')
  const veri = JSON.parse(readFileSync(join(kok, 'core', 'index.json'), 'utf8'))
  assert.equal(veri.skilller.length, 1)
  const kalan = readdirSync(join(kok, 'core')).filter((f) => f.includes('.tmp-'))
  assert.deepEqual(kalan, [])
})

test('build CLI indeksi yazar', () => {
  const kok = geciciKok([{ id: 'sp-test', surum: 'v202612150000', icerik: skillIcerik('sp-test', 'kisa aciklama') }])
  const a = spawnSync(process.execPath, ['core/sp-core.mjs', 'build', '--root', kok], { encoding: 'utf8' })
  assert.equal(a.status, 0, a.stdout + a.stderr)
  const veri = JSON.parse(readFileSync(join(kok, 'core', 'index.json'), 'utf8'))
  assert.equal(veri.skilller.length, 1)
})

test('gitignore trail calisma dizinini kapsar', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const r = spawnSync('git', ['check-ignore', '-v', '.trail/cache/x'], { encoding: 'utf8', windowsHide: true })
  assert.equal(r.status, 0, r.stdout + r.stderr)
  assert.match(r.stdout, /\.gitignore:\d+:\.trail\//)
})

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
  const r = spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'resolve', '--text', 'stok video tedarik et'], { encoding: 'utf8', cwd: tmpdir() })
  assert.equal(r.status, 0)
  assert.match(r.stdout, /sp-video-tedarik/)
})

test('package.json sp-skills komutunu gosterir ve ozeldir', () => {
  const pk = JSON.parse(readFileSync(join(depokoku, 'package.json'), 'utf8'))
  assert.equal(pk.name, 'sp-skills')
  assert.equal(pk.private, true)
  assert.deepEqual(pk.bin, { 'sp-skills': './core/sp-core.mjs' })
  assert.match(pk.version, /^\d{4}\.\d{1,4}\.\d{1,4}$/)
  assert.equal(readFileSync(join(depokoku, 'core', 'sp-core.mjs'), 'utf8').split('\n')[0], '#!/usr/bin/env node')
})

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

test('profilYaz yazim basarisizda PROFIL-YAZILAMADI verir ve gecici dosyayi birakmaz', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  mkdirSync(join(ev, '.sp-core'), { recursive: true })
  mkdirSync(profilYolu(ev)) // profil yolu bir dizin: rename basarisiz olur
  assert.throws(() => profilYaz({ ...profilOku(ev), profiler: [] }, ev), { code: 'PROFIL-YAZILAMADI' })
  const kalan = readdirSync(join(ev, '.sp-core')).filter((f) => f.includes('.tmp-'))
  assert.deepEqual(kalan, [])
})

test('urlKullaniciBilgisiMaskele url kimlik bilgisini maskeler', () => {
  const s = urlKullaniciBilgisiMaskele("fatal: unable to access 'https://kullanici:sir@github.com/a/b.git/'")
  assert.match(s, /\[MASKELI\]@github\.com/)
  assert.ok(!s.includes('sir'), s)
  assert.equal(urlKullaniciBilgisiMaskele('git@github.com:spgroupenerji/skills.git'), 'git@github.com:spgroupenerji/skills.git')
  assert.equal(urlKullaniciBilgisiMaskele('maskelecek url yok'), 'maskelecek url yok')
  // yetki bilgisinde birden cok @ varsa son @ e kadar maskelenir
  assert.equal(urlKullaniciBilgisiMaskele('https://u:p@ss@github.com/x'), 'https://[MASKELI]@github.com/x')
  // scp biciminde parola tasiyan yetki bilgisi maskelenir; tek basina kullanici adi (git@) gizli degil
  assert.equal(urlKullaniciBilgisiMaskele('x-access-token:SIR@github.com:org/repo'), '[MASKELI]@github.com:org/repo')
  assert.equal(urlKullaniciBilgisiMaskele('https://[MASKELI]@github.com/x'), 'https://[MASKELI]@github.com/x')
})

test('install CLI hooksuz kosuste hook ve seviyeyi korur', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const kos = (...ek) => spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'install', '--root', depokoku, ...ek], { encoding: 'utf8', env: ortam })
  const x = join(ev, 'x'); const y = join(ev, 'y')
  assert.equal(kos('--harness', 'claude', '--dest', x, '--mode', 'copy', '--hook', '--level', '2').status, 0)
  assert.deepEqual(profilOku(ev).profiler, [{ harness: 'claude', hedef: resolve(x), mod: 'copy', hook: true, seviye: 2 }])
  assert.equal(kos('--harness', 'claude', '--dest', x, '--mode', 'copy').status, 0)
  assert.deepEqual(profilOku(ev).profiler, [{ harness: 'claude', hedef: resolve(x), mod: 'copy', hook: true, seviye: 2 }])
  assert.equal(kos('--harness', 'opencode', '--dest', y, '--mode', 'copy').status, 0)
  assert.deepEqual(profilOku(ev).profiler, [
    { harness: 'claude', hedef: resolve(x), mod: 'copy', hook: true, seviye: 2 },
    { harness: 'opencode', hedef: resolve(y), mod: 'copy', hook: false, seviye: 1 },
  ])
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

function gitVarMi() {
  return spawnSync('git', ['--version'], { encoding: 'utf8', windowsHide: true }).status === 0
}

// taklit uzak fiksturu damgali surum ister; sablonu tekillestirmek icin skillIcerik yeniden kullanilir
function damgaIcerik(id, aciklama, damga) {
  return skillIcerik(id, aciklama, '', damga)
}

function taklitUzakKur({ etiketsizCommit = false } = {}) {
  const kaynak = mkdtempSync(join(tmpdir(), 'sp-uzak-'))
  const ayarKok = mkdtempSync(join(tmpdir(), 'sp-ayar-'))
  const bosAyarDosyasi = join(ayarKok, 'bos-ayar')
  writeFileSync(bosAyarDosyasi, '', 'utf8')
  mkdirSync(join(kaynak, 'sp-deneme'), { recursive: true })
  mkdirSync(join(kaynak, 'core'), { recursive: true })
  writeFileSync(join(kaynak, 'README.md'), '# Katalog\n\n| [`sp-deneme`](sp-deneme/SKILL.md) | v202601010000 | kapsam |\n', 'utf8')
  writeFileSync(join(kaynak, 'sp-deneme', 'SKILL.md'), damgaIcerik('sp-deneme', 'deneme aciklamasi', 'v202601010000'), 'utf8')
  writeFileSync(join(kaynak, 'core', 'meta.json'), '{}\n', 'utf8')
  copyFileSync(join(depokoku, 'core', 'sp-core.mjs'), join(kaynak, 'core', 'sp-core.mjs'))
  copyFileSync(join(depokoku, '.gitattributes'), join(kaynak, '.gitattributes'))
  const ortam = {
    ...process.env,
    GIT_CONFIG_NOSYSTEM: '1',
    GIT_CONFIG_GLOBAL: bosAyarDosyasi,
    GIT_AUTHOR_NAME: 'sp-test',
    GIT_AUTHOR_EMAIL: 'sp-test@example.com',
    GIT_COMMITTER_NAME: 'sp-test',
    GIT_COMMITTER_EMAIL: 'sp-test@example.com',
    GIT_CONFIG_COUNT: '1',
    GIT_CONFIG_KEY_0: `url.${kaynak.replaceAll('\\', '/')}\\.insteadOf`,
    GIT_CONFIG_VALUE_0: 'https://github.com/spgroupenerji/skills.git',
  }
  const gitKok = (args) => gitKomutu(kaynak, ortam, ...args)
  const tazele = () => {
    const r = spawnSync(process.execPath, [join(kaynak, 'core', 'sp-core.mjs'), 'build', '--root', kaynak], { encoding: 'utf8' })
    assert.equal(r.status, 0, r.stdout + r.stderr)
  }
  tazele()
  gitKok(['init', '-b', 'main'])
  gitKok(['add', '-A'])
  gitKok(['commit', '-m', 'baslangic'])
  gitKok(['tag', 'v202601010000'])
  mkdirSync(join(kaynak, 'sp-iki'), { recursive: true })
  writeFileSync(join(kaynak, 'sp-iki', 'SKILL.md'), damgaIcerik('sp-iki', 'ikinci deneme aciklamasi', 'v202601020000'), 'utf8')
  writeFileSync(join(kaynak, 'README.md'), readFileSync(join(kaynak, 'README.md'), 'utf8') + '| [`sp-iki`](sp-iki/SKILL.md) | v202601020000 | kapsam |\n', 'utf8')
  tazele()
  gitKok(['add', '-A'])
  gitKok(['commit', '-m', 'ikinci'])
  gitKok(['tag', 'v202601020000'])
  if (etiketsizCommit) {
    writeFileSync(join(kaynak, 'README.md'), readFileSync(join(kaynak, 'README.md'), 'utf8') + '\n', 'utf8')
    gitKok(['add', '-A'])
    gitKok(['commit', '-m', 'etiketsiz'])
  }
  return { kaynak, ortam }
}

function tuketiciKlonla(t) {
  const hedef = mkdtempSync(join(tmpdir(), 'sp-tuketici-'))
  const r = spawnSync('git', ['clone', 'https://github.com/spgroupenerji/skills.git', hedef], { env: t.ortam, encoding: 'utf8', windowsHide: true })
  assert.equal(r.status, 0, r.stdout + r.stderr)
  return hedef
}

test('gitIcerigiGetir izlenmeyeni --ez sizin korur, --ez ile temizler, commit esitler', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const uzak = taklitUzakKur(); const klon = tuketiciKlonla(uzak)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  writeFileSync(join(klon, 'izlenmeyen.txt'), 'x')
  assert.throws(() => gitIcerigiGetir({ kok: klon, ortam: uzak.ortam, evDizini: ev }), { code: 'YEREL-DEGISIKLIK' })
  assert.equal(existsSync(join(klon, 'izlenmeyen.txt')), true)
  const r = gitIcerigiGetir({ kok: klon, ez: true, ortam: uzak.ortam, evDizini: ev })
  assert.equal(r.damga, 'v202601020000'); assert.equal(r.onceki, null)
  assert.equal(r.dal, 'main')
  assert.deepEqual(r.temizlenen, ['izlenmeyen.txt'])
  assert.equal(existsSync(join(klon, 'sp-iki', 'SKILL.md')), true)
  assert.equal(gitCalistir(klon, ['status', '--porcelain'], { ortam: uzak.ortam }).trim(), '')
  assert.equal(gitCalistir(klon, ['rev-parse', 'HEAD'], { ortam: uzak.ortam }).trim(), r.commit)
})

test('kirli agacta --ez yoksen YEREL-DEGISIKLIK, --ez ile ezilir', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const uzak = taklitUzakKur(); const klon = tuketiciKlonla(uzak)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  writeFileSync(join(klon, 'README.md'), 'bozuk')
  assert.throws(() => gitIcerigiGetir({ kok: klon, ortam: uzak.ortam, evDizini: ev }), { code: 'YEREL-DEGISIKLIK' })
  assert.equal(readFileSync(join(klon, 'README.md'), 'utf8'), 'bozuk')
  gitIcerigiGetir({ kok: klon, ez: true, ortam: uzak.ortam, evDizini: ev })
  assert.notEqual(readFileSync(join(klon, 'README.md'), 'utf8'), 'bozuk')
})

test('gitIcerigiGetir olmayan kokde KAYNAK-UYUMSUZ verir, GIT-YOK sanmaz', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  assert.throws(() => gitIcerigiGetir({ kok: join(ev, 'yok-boyle-dizin'), ortam: process.env, evDizini: ev }), { code: 'KAYNAK-UYUMSUZ' })
})

test('itilmemis committe YEREL-DEGISIKLIK, --ez ile etiket commitine doner', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const uzak = taklitUzakKur(); const klon = tuketiciKlonla(uzak)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const g = (args) => gitKomutu(klon, uzak.ortam, ...args)
  writeFileSync(join(klon, 'yerel.txt'), 'x', 'utf8')
  g(['add', '-A']); g(['commit', '-m', 'yerel is'])
  const yerelBas = gitCalistir(klon, ['rev-parse', 'HEAD'], { ortam: uzak.ortam }).trim()
  assert.throws(() => gitIcerigiGetir({ kok: klon, ortam: uzak.ortam, evDizini: ev }), { code: 'YEREL-DEGISIKLIK' })
  assert.equal(gitCalistir(klon, ['rev-parse', 'HEAD'], { ortam: uzak.ortam }).trim(), yerelBas)
  const r = gitIcerigiGetir({ kok: klon, ez: true, ortam: uzak.ortam, evDizini: ev })
  assert.equal(gitCalistir(klon, ['rev-parse', 'HEAD'], { ortam: uzak.ortam }).trim(), r.commit)
  assert.equal(r.damga, 'v202601020000')
})

test('origin dal dogrulanamazsa gitIcerigiGetir dal=null doner', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const uzak = taklitUzakKur(); const klon = tuketiciKlonla(uzak)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  // origin/HEAD hayali dala baglanir; origin/<dal> dogrulanamaz, karsilastirma yapilmaz
  gitKomutu(klon, uzak.ortam, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/hayalDali')
  const r = gitIcerigiGetir({ kok: klon, ez: true, ortam: uzak.ortam, evDizini: ev })
  assert.equal(r.dal, null)
  assert.equal(r.yayimlanmamis, null)
})

test('yabanci origin YABANCI-DEPO verir ve token yazilmaz', () => {
  assert.throws(() => originDogrula('https://kullanici:SIR@gitlab.com/a/b.git'), (e) => e.code === 'YABANCI-DEPO' && !e.message.includes('SIR'))
  assert.doesNotThrow(() => originDogrula('https://kullanici:SIR@github.com/spgroupenerji/skills.git'))
  assert.doesNotThrow(() => originDogrula('git@github.com:spgroupenerji/skills.git'))
})

test('originDogrula yalniz github/spgroupenerji/skills adreslerini kabul eder', () => {
  for (const u of [
    'https://github.com/spgroupenerji/skills.git',
    'https://github.com/spgroupenerji/skills',
    'https://github.com/spgroupenerji/skills/',
    'https://x@github.com/spgroupenerji/skills.git',
    'https://u:p%40ss@github.com/spgroupenerji/skills.git',
    'https://GitHub.com/spgroupenerji/skills.git',
    'ssh://git@github.com/spgroupenerji/skills.git',
    'ssh://git@GitHub.COM/spgroupenerji/skills.git',
    'git@github.com:spgroupenerji/skills.git',
  ]) assert.doesNotThrow(() => originDogrula(u), u)
  for (const u of [
    'https://evil.com/x@github.com/spgroupenerji/skills.git',
    'git@evil.com:x@github.com/spgroupenerji/skills.git',
    'evil.com:x@github.com:spgroupenerji/skills.git',
    'git@@github.com:spgroupenerji/skills.git',
    'git@github.com:spgroupenerji/skills.git@evil.com',
    'github.com:spgroupenerji/skills.git:x',
    'http://github.com/spgroupenerji/skills.git',
    'git://github.com/spgroupenerji/skills.git',
    'https://github.com/spgroupenerji/skills-evil.git',
    'https://github.com/evil/skills.git',
    'https://github.com.evil.com/spgroupenerji/skills.git',
    'https://github.com:8443/spgroupenerji/skills.git',
    'https://github.com/spgroupenerji/../skills.git',
    'https://github.com/spgroupenerji%2Fskills',
    'github.com/spgroupenerji/skills',
  ]) assert.throws(() => originDogrula(u), { code: 'YABANCI-DEPO' }, u)
})

test('--surum ile eski damga kilitlenir, bilinmeyen damga DAMGA-YOK', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const uzak = taklitUzakKur(); const klon = tuketiciKlonla(uzak)
  assert.equal(gitIcerigiGetir({ kok: klon, damga: 'v202601010000', ortam: uzak.ortam }).damga, 'v202601010000')
  assert.equal(existsSync(join(klon, 'sp-iki', 'SKILL.md')), false)
  assert.throws(() => gitIcerigiGetir({ kok: klon, damga: 'v000000000000', ortam: uzak.ortam }), { code: 'DAMGA-YOK' })
})

test('enYeniDamga bicim bozuk etiketleri yok sayar', () => {
  assert.equal(enYeniDamga(['v1.0', 'v202601020000', 'v202601010000', 'siparis']), 'v202601020000')
  assert.equal(enYeniDamga([]), null)
})

// arsiv tasıyıcısı testleri icin elle ustar arsivi uretici
function ustarUret(girdiler) {
  const bloklar = []
  for (const g of girdiler) {
    const tip = g.tip ?? '0'
    const icerik = g.icerik ?? Buffer.alloc(0)
    const baslik = Buffer.alloc(512)
    baslik.write(g.yol.slice(0, 99), 0, 'utf8')
    baslik.write(tip === '5' ? '0000755\0' : '0000644\0', 100, 'utf8')
    baslik.write('0000000\0', 108, 'utf8')
    baslik.write('0000000\0', 116, 'utf8')
    baslik.write(`${icerik.length.toString(8).padStart(11, '0')}\0`, 124, 'utf8')
    baslik.write('00000000000\0', 136, 'utf8')
    baslik.write('        ', 148, 'utf8')
    baslik.write(tip, 156, 'utf8')
    baslik.write((g.bag ?? '').slice(0, 99), 157, 'utf8')
    baslik.write('ustar\0', 257, 'utf8')
    baslik.write('00', 263, 'utf8')
    const toplam = [...baslik].reduce((a, b) => a + b, 0)
    baslik.write(`${toplam.toString(8).padStart(6, '0')}\0 `, 148, 'utf8')
    bloklar.push(baslik)
    if (icerik.length) {
      const veri = Buffer.alloc(Math.ceil(icerik.length / 512) * 512)
      icerik.copy(veri)
      bloklar.push(veri)
    }
  }
  bloklar.push(Buffer.alloc(1024))
  return Buffer.concat(bloklar)
}

// GitHub API ve arsiv uc noktalarini taklit eden yerel http sunucusu
async function taklitSunucuKur({ girdiler = [], damga, commit, bozukYol, asiliYol, govdeAsiliYol, limit, bosEtiketler, hepYonlendir } = {}) {
  const tmp = mkdtempSync(join(tmpdir(), 'sp-sunucu-'))
  const istekler = []
  const agacGirdileri = girdiler
    .filter((g) => !g.tip || g.tip === '0')
    .map((g) => ({ path: g.yol, mode: '100644', type: 'blob', sha: blobSha1(g.icerik ?? Buffer.alloc(0)) }))
  // gercek GitHub agac yaniti blob yollarinin ima ettigi dizin girdilerini de tasiyor; agactanHarita bunlari atlamali
  const dizinler = new Set()
  for (const { path: yol } of agacGirdileri) {
    const parcalar = yol.split('/')
    for (let i = 1; i < parcalar.length; i++) dizinler.add(parcalar.slice(0, i).join('/'))
  }
  const agac = [
    ...[...dizinler].sort().map((d) => ({ path: d, mode: '040000', type: 'tree', sha: 'd'.repeat(40) })),
    ...agacGirdileri,
  ]
  const sunucu = createServer((istek, yanit) => {
    const yol = new URL(istek.url, 'http://localhost').pathname
    istekler.push(yol)
    const json = (veri) => {
      yanit.writeHead(200, { 'content-type': 'application/json' })
      yanit.end(JSON.stringify(veri))
    }
    if (asiliYol && yol === asiliYol) return // hicbir zaman yanit vermez; istemci zaman asimina duser
    // basliklar gelir, govde askida kalir; zaman asimi govde asamasinda duser
    if (govdeAsiliYol && yol === govdeAsiliYol) { yanit.writeHead(200, { 'content-type': 'application/json' }); return yanit.write('[') }
    if (hepYonlendir) { yanit.writeHead(302, { location: '/dongu' }); return yanit.end() }
    if (limit && yol === '/tags') { yanit.writeHead(403); return yanit.end() }
    if (bosEtiketler && yol === '/tags') return json([])
    if (yol === '/tags') return json([{ name: damga, commit: { sha: commit } }])
    // ağaç etiket adıyla istenir; referans ve etiket nesnesi uçları yoktur
    if (yol === `/git/trees/${damga}`) return json({ sha: commit, truncated: false, tree: agac })
    if (yol.endsWith(`/${damga}.tar.gz`)) {
      yanit.writeHead(302, { location: `/arsiv/${damga}.tgz` })
      return yanit.end()
    }
    if (yol === `/arsiv/${damga}.tgz`) {
      const tar = ustarUret(girdiler.map((g) => ({
        ...g,
        yol: `skills-${damga.slice(1)}/${g.yol}`,
        // bozukYol girdisi agactaki ozetle uyusmayan icerikle servis edilir
        icerik: g.yol === bozukYol ? Buffer.from('bozuk icerik') : g.icerik,
      })))
      // ust sinir testinin tetiklenmesi icin sikistirma yapmadan saklanir
      const tgz = gzipSync(tar, { level: 0 })
      yanit.writeHead(200, { 'content-length': tgz.length })
      return yanit.end(tgz)
    }
    yanit.writeHead(404)
    yanit.end()
  })
  await new Promise((c) => sunucu.listen(0, '127.0.0.1', c))
  const port = sunucu.address().port
  return {
    taban: { api: `http://127.0.0.1:${port}`, arsiv: `http://127.0.0.1:${port}/archive/refs/tags` },
    istekler,
    tmp,
    // asili istek soketleri kapatilmazsa close bekler; bekleyen soketler zorla dusurulur
    kapat: () => new Promise((c) => { sunucu.close(() => c()); sunucu.closeAllConnections() }),
  }
}

// yalnız GitHub API istekleri; arşiv indirme ve yönlendirme istekleri dışarıda kalır
function apiIstekleri(sunucu) {
  return sunucu.istekler.filter((yol) => yol === '/tags' || yol.startsWith('/git/'))
}

test('tarCoz kok onekini dusurur, pax global basligini atlar', () => {
  const b = ustarUret([{ yol: 'pax_global_header', tip: 'g', icerik: Buffer.from('52 comment=abc\n') }, { yol: 'skills-202601020000/', tip: '5' }, { yol: 'skills-202601020000/README.md', icerik: Buffer.from('x') }])
  assert.deepEqual([...tarCoz(b).keys()], ['README.md'])
})

// pax kayit uzunlugu: basamak sayisi + bosluk + "path=" + deger + satir sonu
function paxPathKaydi(ad) {
  let n = ad.length + 7
  for (; String(n).length + 1 + 5 + ad.length + 1 !== n; n++) {}
  return Buffer.from(`${n} path=${ad}\n`)
}

test('tarCoz pax x basligi sonraki girdinin adini gecersiz kilar, dosya uretmez', () => {
  const b = ustarUret([
    { yol: 'skills-1/PaxHeaders/a', tip: 'x', icerik: paxPathKaydi('skills-1/gercek-uzun-ad.md') },
    { yol: 'skills-1/kisa.md', icerik: Buffer.from('x') },
  ])
  assert.deepEqual([...tarCoz(b).keys()], ['gercek-uzun-ad.md'])
})

test('tarCoz GNU uzun ad basligini ad olarak uygular, dosya uretmez', () => {
  const uzun = 'skills-1/' + 'u'.repeat(120) + '.md'
  const b = ustarUret([
    { yol: '././@LongLink', tip: 'L', icerik: Buffer.from(`${uzun}\0`) },
    { yol: 'skills-1/kisa.md', icerik: Buffer.from('x') },
  ])
  assert.deepEqual([...tarCoz(b).keys()], [uzun.slice('skills-1/'.length)])
})

test('tarCoz .. yolunu ve simgebagi reddeder', () => {
  assert.throws(() => tarCoz(ustarUret([{ yol: 'r/../a', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
  assert.throws(() => tarCoz(ustarUret([{ yol: 'r/a', tip: '2', bag: '/etc/passwd' }])), { code: 'ARSIV-BOZUK' })
})

test('tarCoz mutlak yol, surucu harfi ve ters bolu iceren adlari reddeder', () => {
  assert.throws(() => tarCoz(ustarUret([{ yol: '/etc/passwd', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
  assert.throws(() => tarCoz(ustarUret([{ yol: 'r/..\\evil', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
  assert.throws(() => tarCoz(ustarUret([{ yol: 'C:\\x', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
  assert.throws(() => tarCoz(ustarUret([{ yol: 'C:/x', icerik: Buffer.from('x') }])), { code: 'ARSIV-BOZUK' })
})

test('tarCoz saglama toplami uymayan basligi reddeder', () => {
  const b = ustarUret([{ yol: 'a.txt', icerik: Buffer.from('x') }])
  b[0] ^= 0xff // ad alaninda bir bayt boz; saklanan saglama toplami artik uymaz
  assert.throws(() => tarCoz(b), { code: 'ARSIV-BOZUK' })
})

// boy alani bozuk basliklar saglama toplami gecerli olarak yeniden imzalanir
function boyAlaniniBoz(boyAlani) {
  const b = ustarUret([{ yol: 'a.txt', icerik: Buffer.from('x') }])
  Buffer.from(boyAlani, 'utf8').copy(b, 124)
  b.write('        ', 148, 'utf8')
  const toplam = [...b.subarray(0, 512)].reduce((a, x) => a + x, 0)
  b.write(`${toplam.toString(8).padStart(6, '0')}\0 `, 148, 'utf8')
  return b
}

test('tarCoz gecersiz boy alaninda ARSIV-BOZUK verir, takilmaz', () => {
  // negatif sekizli boy konumu geri sarar; sikisiz ayristirmada sonsuz dongu
  assert.throws(() => tarCoz(boyAlaniniBoz('-0000001000\0')), { code: 'ARSIV-BOZUK' })
  // tampone sigmayan boy beyani eski kodda sessizce kesisirdi
  assert.throws(() => tarCoz(boyAlaniniBoz('000000777777\0')), { code: 'ARSIV-BOZUK' })
  // 8 ve 9 sekizlik basamak degil; gecerse boy sessizce kesilirdi
  assert.throws(() => tarCoz(boyAlaniniBoz('00000001008\0')), { code: 'ARSIV-BOZUK' })
})

test('arsivCoz gzip bombasini ve bozuk gzip baytlarini reddeder', () => {
  const bomba = gzipSync(Buffer.alloc(8 * 1024), { level: 0 })
  assert.throws(() => arsivCoz(bomba, 1024), { code: 'ARSIV-BOZUK' })
  const duzgun = gzipSync(ustarUret([{ yol: 'a.txt', icerik: Buffer.from('x') }]))
  assert.throws(() => arsivCoz(duzgun.subarray(0, duzgun.length - 5)), { code: 'ARSIV-BOZUK' })
})

test('apiGetir zaman asiminda ZAMAN-ASIMI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), asiliYol: '/tags' })
  try {
    await assert.rejects(apiGetir('/tags?per_page=100', sunucu.taban, { zamanAsimiMs: 200 }), { code: 'ZAMAN-ASIMI' })
  } finally { await sunucu.kapat() }
})

test('proxyIpucu proxy degiskeninde ipucu dondurur, yoksa bos doner', () => {
  const ipucu = ' (proxy bulundu; NODE_USE_ENV_PROXY=1 ile çalıştırmayı deneyin)'
  assert.equal(proxyIpucu({ HTTPS_PROXY: 'http://p:8080' }), ipucu)
  assert.equal(proxyIpucu({ https_proxy: 'x' }), ipucu)
  assert.equal(proxyIpucu({ HTTP_PROXY: 'x', NODE_USE_ENV_PROXY: '1' }), '')
  assert.equal(proxyIpucu({ NODE_USE_ENV_PROXY: '1' }), '')
  assert.equal(proxyIpucu({}), '')
})

test('blobSha1 git blob ozeti verir, agacOzeti siraya duyarli', () => {
  assert.equal(blobSha1(Buffer.from('')), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')
  assert.equal(agacOzetiHesapla(new Map([['b', '2'], ['a', '1']])), agacOzetiHesapla(new Map([['a', '1'], ['b', '2']])))
})

test('agactanHarita kesilmis agaci ve yabanci kipi reddeder', () => {
  assert.throws(() => agactanHarita({ truncated: true, tree: [] }), { code: 'ARSIV-UYUMSUZ' })
  assert.throws(() => agactanHarita({ tree: [{ path: 'a', mode: '120000', type: 'blob', sha: 'x' }] }), { code: 'ARSIV-UYUMSUZ' })
})

test('agactanHarita dizin girdilerini atlar, bloblari esler, simgebag ve altmodulu reddeder', () => {
  const agac = {
    truncated: false,
    tree: [
      { path: 'sp-a', mode: '040000', type: 'tree', sha: 'd'.repeat(40) },
      { path: 'sp-a/alt', mode: '040000', type: 'tree', sha: 'd'.repeat(40) },
      { path: 'sp-a/alt/SKILL.md', mode: '100644', type: 'blob', sha: 'b1' },
      { path: 'README.md', mode: '100755', type: 'blob', sha: 'b2' },
    ],
  }
  assert.deepEqual([...agactanHarita(agac).entries()], [['sp-a/alt/SKILL.md', 'b1'], ['README.md', 'b2']])
  assert.throws(() => agactanHarita({ tree: [{ path: 'l', mode: '120000', type: 'blob', sha: 'x' }] }), { code: 'ARSIV-UYUMSUZ' })
  assert.throws(() => agactanHarita({ tree: [{ path: 's', mode: '160000', type: 'commit', sha: 'x' }] }), { code: 'ARSIV-UYUMSUZ' })
  assert.throws(() => agactanHarita({ tree: [{ path: 'u', mode: '100644', type: 'kayip', sha: 'x' }] }), { code: 'ARSIV-UYUMSUZ' })
})

test('arsivIcerigiGetir icerigi bayt bayt esitler ve ozeti profilde tutar', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }, { yol: 'sp-a/SKILL.md', icerik: Buffer.from('---\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    const r = await arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(r.damga, 'v202601020000')
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    assert.equal(profilOku(sunucu.tmp).agacOzeti, agacOzetiHesapla(dizindenHarita(kok)))
    assert.deepEqual(apiIstekleri(sunucu), ['/tags', '/git/trees/v202601020000'])
  } finally { await sunucu.kapat() }
})

test('arsiv bozuk blobda ARSIV-UYUMSUZ verir ve icerigi dokunmaz', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }], bozukYol: 'README.md' })
  try {
    const kok = join(sunucu.tmp, 'sp-skills'); mkdirSync(kok); writeFileSync(join(kok, 'eski.txt'), 'eski')
    await assert.rejects(arsivIcerigiGetir({ kok, ez: true, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'ARSIV-UYUMSUZ' })
    assert.equal(readFileSync(join(kok, 'eski.txt'), 'utf8'), 'eski')
  } finally { await sunucu.kapat() }
})

test('ilk arsiv senkronu bos olmayan yabanci dizinde YEREL-DEGISIKLIK ister', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills'); mkdirSync(kok); writeFileSync(join(kok, 'benim.txt'), 'benim', 'utf8')
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'YEREL-DEGISIKLIK' })
    assert.equal(readFileSync(join(kok, 'benim.txt'), 'utf8'), 'benim')
    await arsivIcerigiGetir({ kok, ez: true, taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    assert.equal(existsSync(join(kok, 'benim.txt')), false)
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

test('arsivIcerigiGetir --surum ile tek API istegi yapar, agac etiket adina cozulur', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    await arsivIcerigiGetir({ kok, damga: 'v202601020000', taban: sunucu.taban, evDizini: sunucu.tmp })
    // etiket listesi, referans ve imzalı etiket nesnesi istenmez; yalın ve imzalı etiket aynı yoldan çözülür
    assert.deepEqual(apiIstekleri(sunucu), ['/git/trees/v202601020000'])
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    // commit yalnız git taşıyıcısına aittir; arşiv yolunda profil boş taşır
    assert.equal(profilOku(sunucu.tmp).commit, null)
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir kilitli dosyada ICERIK-DEGISTIRILEMEDI verir, eski icerigi korur', async (t) => {
  if (process.platform !== 'win32') return t.skip('yalnız Windows kilit davranışı')
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    mkdirSync(join(kok, 'kilitli'), { recursive: true })
    writeFileSync(join(kok, 'kilitli', 'dosya.txt'), 'eski', 'utf8')
    const fd = openSync(join(kok, 'kilitli', 'dosya.txt'), 'r')
    try {
      await assert.rejects(arsivIcerigiGetir({ kok, ez: true, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'ICERIK-DEGISTIRILEMEDI' })
      assert.equal(readFileSync(join(kok, 'kilitli', 'dosya.txt'), 'utf8'), 'eski')
      for (const g of readdirSync(sunucu.tmp)) assert.doesNotMatch(g, /-(yeni|eski)-\d+$/)
    } finally { closeSync(fd) }
    await arsivIcerigiGetir({ kok, ez: true, taban: sunucu.taban, evDizini: sunucu.tmp })
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    assert.equal(existsSync(join(kok, 'kilitli')), false)
    for (const g of readdirSync(sunucu.tmp)) assert.doesNotMatch(g, /-(yeni|eski)-\d+$/)
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir yer degisimi sonrasi temizleme hatasi uyari verir, profil yine yazilir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.from('# x\n') }] })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    const uyarilar = []
    const r = await arsivIcerigiGetir({
      kok, taban: sunucu.taban, evDizini: sunucu.tmp,
      uyariCikti: (satir) => uyarilar.push(satir),
      temizleOzel: () => { throw new Error('temizleyici kilitlendi') },
    })
    assert.equal(r.damga, 'v202601020000')
    assert.equal(readFileSync(join(kok, 'README.md'), 'utf8'), '# x\n')
    assert.deepEqual(r.uyariYollari.map((y) => y.replace(/^.*-(eski|yeni)-\d+$/, '$1')), ['eski', 'yeni'])
    assert.equal(uyarilar.length, 2)
    assert.match(uyarilar[0], /^UYARI: geçici dizin silinemedi, elle silinebilir: .+-eski-\d+$/)
    assert.match(uyarilar[1], /^UYARI: geçici dizin silinemedi, elle silinebilir: .+-yeni-\d+$/)
    assert.equal(profilOku(sunucu.tmp).agacOzeti, agacOzetiHesapla(dizindenHarita(kok)))
  } finally { await sunucu.kapat() }
})

test('indir boyut ust sinirinda INDIRME-HATASI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler: [{ yol: 'README.md', icerik: Buffer.alloc(4096) }] })
  try {
    await assert.rejects(indir(`${sunucu.taban.arsiv}/v202601020000.tar.gz`, { enCokBayt: 512 }), { code: 'INDIRME-HATASI' })
  } finally { await sunucu.kapat() }
})

test('indir yonlendirme sinirini asinca INDIRME-HATASI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), hepYonlendir: true })
  try {
    await assert.rejects(indir(`${sunucu.taban.api}/dongu`, { yonlendirme: 1 }), { code: 'INDIRME-HATASI' })
  } finally { await sunucu.kapat() }
})

test('indir zaman asiminda ZAMAN-ASIMI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), asiliYol: '/arsiv/v202601020000.tgz' })
  try {
    await assert.rejects(indir(`${sunucu.taban.arsiv}/v202601020000.tar.gz`, { zamanAsimiMs: 200 }), { code: 'ZAMAN-ASIMI' })
  } finally { await sunucu.kapat() }
})

test('apiGetir govde askida kalinca ZAMAN-ASIMI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), govdeAsiliYol: '/tags' })
  try {
    await assert.rejects(apiGetir('/tags?per_page=100', sunucu.taban, { zamanAsimiMs: 200 }), { code: 'ZAMAN-ASIMI' })
  } finally { await sunucu.kapat() }
})

test('indir govde askida kalinca ZAMAN-ASIMI verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), govdeAsiliYol: '/arsiv/v202601020000.tgz' })
  try {
    await assert.rejects(indir(`${sunucu.taban.arsiv}/v202601020000.tar.gz`, { zamanAsimiMs: 200 }), { code: 'ZAMAN-ASIMI' })
  } finally { await sunucu.kapat() }
})

test('indir hata iletilerinde url kimlik bilgisi maskelenir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40) })
  try {
    const adres = `${sunucu.taban.api.replace('http://', 'http://u:p@ss@')}/olmayan`
    await assert.rejects(indir(`${adres}.tar.gz`), (e) => e.code === 'INDIRME-HATASI' && !e.message.includes('p@ss') && e.message.includes('[MASKELI]@'))
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir git klonunda KAYNAK-UYUMSUZ verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40) })
  try {
    const kok = join(sunucu.tmp, 'klon'); mkdirSync(join(kok, '.git'), { recursive: true })
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'KAYNAK-UYUMSUZ' })
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir bos etiket listesinde DAMGA-YOK verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), bosEtiketler: true })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'DAMGA-YOK' })
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir 403 yanitinda API-LIMIT verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), limit: true })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    await assert.rejects(arsivIcerigiGetir({ kok, taban: sunucu.taban, evDizini: sunucu.tmp }), { code: 'API-LIMIT' })
  } finally { await sunucu.kapat() }
})

test('arsivIcerigiGetir olmayan damgada DAMGA-YOK verir', async () => {
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40) })
  try {
    const kok = join(sunucu.tmp, 'sp-skills')
    await assert.rejects(
      arsivIcerigiGetir({ kok, damga: 'v202601010000', taban: sunucu.taban, evDizini: sunucu.tmp }),
      (e) => e.code === 'DAMGA-YOK' && e.message.includes('v202601010000'),
    )
  } finally { await sunucu.kapat() }
})

test('kilitAl ayni surecte ikinci kez SENKRON-SURUYOR verir, bayat kilidi kaldirir', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const birak = kilitAl(ev)
  try { assert.throws(() => kilitAl(ev), { code: 'SENKRON-SURUYOR' }) } finally { birak() }
  mkdirSync(join(ev, '.sp-core'), { recursive: true })
  writeFileSync(join(ev, '.sp-core', 'sync.lock'), '999999999') // olmayan PID
  kilitAl(ev)()
})

test('kilitAl kilit yolu bos olmayan dizinken SENKRON-SURUYOR verir', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  mkdirSync(join(ev, '.sp-core', 'sync.lock'), { recursive: true })
  writeFileSync(join(ev, '.sp-core', 'sync.lock', 'icinde.txt'), 'x', 'utf8')
  assert.throws(() => kilitAl(ev), { code: 'SENKRON-SURUYOR' })
})

test('kilitAl ev .sp-core dosyaysa PROFIL-YAZILAMADI verir', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  writeFileSync(join(ev, '.sp-core'), 'burada dizin olmali', 'utf8')
  assert.throws(() => kilitAl(ev), { code: 'PROFIL-YAZILAMADI' })
})

test('sync CLI git yolu: SENKRON satiri, profil, kirik baglanti temizligi', async () => {
  const t = taklitUzakKur({ etiketsizCommit: true }) // ucuncu commit etiketsiz: yayimlanmamis = 1
  const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const hedef = join(ev, 'hedef')
  const ortam = { ...process.env, ...t.ortam, USERPROFILE: ev, HOME: ev }
  const sur = (...ek) => syncSureci(klon, klon, ortam, ...ek)
  const a = sur('--harness', 'claude', '--dest', hedef)
  assert.equal(a.status, 0, a.stdout + a.stderr)
  assert.match(a.stdout, /^SENKRON kaynak=git damga=v202601020000 onceki=yok commit=[0-9a-f]{7,40} dal=main$/m)
  assert.match(a.stdout, /^kaldirilan=\d+ temizlenen=\d+$/m)
  assert.match(a.stdout, /^dogrulama=tamam$/m)
  assert.match(a.stdout, /UYARI.*yayımlanmamış commit/)
  assert.equal(profilOku(ev).profiler[0].harness, 'claude')
  assert.equal(profilOku(ev).damga, 'v202601020000')
  assert.equal(existsSync(join(hedef, 'sp-iki', 'SKILL.md')), true)
  // eski damgaya dönüp yeniden senkron: kaldırılan bağlantı raporlanır
  sur('--surum', 'v202601010000')
  assert.throws(() => lstatSync(join(hedef, 'sp-iki'))) // kirik baglanti kaldirildi
  const b = sur()
  assert.equal(b.status, 0, b.stdout + b.stderr)
  assert.match(b.stdout, /^SENKRON kaynak=git damga=v202601020000 onceki=v202601010000 commit=[0-9a-f]+ dal=main$/m)
})

test('sync arşiv yolu: senkronlanan icerikten kurulum ve commit=yok ozet satiri', async () => {
  // arşiv gerçek depo ağacıyla kurulur; kurulum ve doctor alt süreçleri senkronlanan içeriğin çekirdeğiyle koşar
  // arşiv yalnız doctor ve install'ın gerektirdiği ağacı taşır: katalog, core ve yetenek dizinleri; indeksin dışında tuttukları hariç
  const disinda = new Set(['node_modules', '__pycache__', '.git'])
  const girdiler = [{ yol: 'README.md', icerik: readFileSync(join(depokoku, 'README.md')) }]
  const gez = (dizin, yol) => {
    for (const g of readdirSync(dizin, { withFileTypes: true })) {
      if (disinda.has(g.name) || g.name.startsWith('.') || /\.(pyc|pyo)$/.test(g.name)) continue
      const tam = join(dizin, g.name); const goreceli = `${yol}/${g.name}`
      if (g.isDirectory()) gez(tam, goreceli)
      else if (goreceli !== 'core/sp-core.test.mjs') girdiler.push({ yol: goreceli, icerik: readFileSync(tam) })
    }
  }
  for (const g of readdirSync(depokoku, { withFileTypes: true })) {
    if (g.isDirectory() && (g.name === 'core' || g.name.startsWith('sp-'))) gez(join(depokoku, g.name), g.name)
  }
  const sunucu = await taklitSunucuKur({ damga: 'v202601020000', commit: 'c'.repeat(40), girdiler })
  try {
    const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const satirlar = []
    const r = await syncCalistir({ root: join(sunucu.tmp, 'sp-skills'), kaynak: 'arsiv', surum: 'v202601020000', taban: sunucu.taban, harness: 'dsh', dest: join(ev, 'hedef'), evDizini: ev, ortam: process.env, cikti: (s) => satirlar.push(s) })
    assert.equal(r, 0, satirlar.join('\n'))
    assert.ok(satirlar.includes('SENKRON kaynak=arsiv damga=v202601020000 onceki=yok commit=yok dal=yok'), satirlar.join('\n'))
    assert.deepEqual(apiIstekleri(sunucu), ['/git/trees/v202601020000'])
    assert.ok(satirlar.includes('dogrulama=tamam'), satirlar.join('\n'))
    assert.equal(existsSync(join(ev, 'hedef', 'sp-zen-dizayn', 'SKILL.md')), true)
    assert.equal(profilOku(ev).kaynak, 'arsiv')
  } finally { await sunucu.kapat() }
})

test('sync profili yazamazsa PROFIL-YAZILAMADI ile durur', async () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); mkdirSync(join(ev, '.sp-core'), { recursive: true }); mkdirSync(profilYolu(ev))
  const satirlar = []; const hataSatirlari = []
  const r = await syncCalistir({ root: klon, harness: 'claude', dest: join(ev, 'hedef'), evDizini: ev, ortam: t.ortam, cikti: (s) => satirlar.push(s), hataCikti: (s) => hataSatirlari.push(s) })
  assert.equal(r, 1)
  assert.ok(hataSatirlari.some((s) => s.startsWith('HATA PROFIL-YAZILAMADI')), hataSatirlari.join('\n'))
  assert.ok(!satirlar.some((s) => s.startsWith('HATA')), satirlar.join('\n'))
})

test('sync install ve doctor alt sureci 1 ile cikarsa HATA ile 1 doner', (t) => {
  if (!gitVarMi()) return t.skip('git yok')
  const t0 = taklitUzakKur(); const klon = tuketiciKlonla(t0)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const hedef = join(ev, 'hedef')
  const ortam = { ...process.env, ...t0.ortam, USERPROFILE: ev, HOME: ev }
  const g = (args) => gitKomutu(klon, t0.ortam, ...args)
  // sahte alt surec klonun core/sp-core.mjs ina yazilir; skip-worktree reset --hard in geri yazmasini engeller
  g(['update-index', '--skip-worktree', 'core/sp-core.mjs'])
  const sur = () => spawnSync(process.execPath, [join(depokoku, 'core', 'sp-core.mjs'), 'sync', '--root', klon, '--harness', 'claude', '--dest', hedef, '--mode', 'copy'], { encoding: 'utf8', env: ortam, cwd: tmpdir() })
  writeFileSync(join(klon, 'core', 'sp-core.mjs'), "process.exit(process.argv[2] === 'install' ? 1 : 0)\n", 'utf8')
  const a = sur()
  assert.equal(a.status, 1, a.stdout + a.stderr)
  assert.match(a.stderr, /HATA KURULUM/)
  writeFileSync(join(klon, 'core', 'sp-core.mjs'), "process.exit(process.argv[2] === 'doctor' ? 1 : 0)\n", 'utf8')
  const b = sur()
  assert.equal(b.status, 1, b.stdout + b.stderr)
  assert.match(b.stderr, /HATA DOGRULAMA/)
})

test('sync profilsiz ve --harness sizde uyari verir, kurulumu atlar', async () => {
  const t = taklitUzakKur(); const klon = tuketiciKlonla(t)
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-')); const satirlar = []
  const r = await syncCalistir({ root: klon, evDizini: ev, ortam: t.ortam, cikti: (s) => satirlar.push(s) })
  assert.equal(r, 0)
  assert.ok(satirlar.some((s) => s.startsWith('UYARI') && s.includes('kurulum profili yok')))
  assert.ok(satirlar.some((s) => /^kaldirilan=\d+ temizlenen=\d+$/.test(s)), satirlar.join('\n'))
})

test('sync CLI girdi dogrulamasi 2 ile cikar ve ev dizinine dokunmaz', () => {
  const ev = mkdtempSync(join(tmpdir(), 'sp-ev-'))
  const bosKok = mkdtempSync(join(tmpdir(), 'sp-bos-'))
  const ortam = { ...process.env, USERPROFILE: ev, HOME: ev }
  const kos = (...ek) => syncSureci(depokoku, bosKok, ortam, ...ek)
  const hatali = kos('--kaynak', 'elYazisi')
  assert.equal(hatali.status, 2, hatali.stdout + hatali.stderr)
  assert.match(hatali.stderr, /kullanim/)
  assert.equal(kos('--level', '5').status, 2)
  assert.equal(kos('--level', 'x').status, 2)
  assert.equal(kos('--surum', '202601010000').status, 2)
  assert.equal(kos('--harness', 'yokOyle').status, 2)
  assert.equal(kos('--mode', 'hardlink').status, 2)
  assert.equal(existsSync(join(ev, '.sp-core')), false)
})
