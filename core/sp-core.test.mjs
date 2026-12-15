import { test } from 'node:test'
import assert from 'node:assert/strict'
import { onBilgiAyir, turkceKatla, indeksiKur, indeksiYaz, tokenEst } from './sp-core.mjs'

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

test('indeksiKur 9 sp-* skillini deterministik uretir', () => {
  const a = indeksiKur('.')
  const b = indeksiKur('.')
  assert.equal(a.skilller.length, 9)
  assert.deepEqual(a, b)
  const spa = a.skilller.find((s) => s.id === 'sp-mimari-web-spa')
  assert.ok(spa.aciklamaKarakter > 480, 'spa aciklamasi mevcut durumda 480 ustu (Gorev 9 duzeltecek)')
  assert.ok(spa.govde.satir > 0 && spa.govde.satir <= 500)
  assert.deepEqual(spa.tetikler, [])
})

test('indeksiYaz dosyayi yazar ve ozet doner', () => {
  const r = indeksiYaz('.')
  assert.equal(r.yol, 'core/index.json')
  assert.match(r.ozet, /^[0-9a-f]{64}$/)
})
