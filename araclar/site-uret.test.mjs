import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { indeksiKur } from '../core/sp-core.mjs'
import { icerikleriUret, siteUret } from './site-uret.mjs'

const depoKoku = fileURLToPath(new URL('..', import.meta.url))

test('icerikleriUret: tüm yetenek ve referansları indekste ve tek dosya paketinde taşır', () => {
  const indeks = indeksiKur(depoKoku)
  const { llmsTxt, llmsFullTxt } = icerikleriUret()
  for (const s of indeks.skilller) {
    assert.ok(llmsTxt.includes(s.yol), s.id + ' indekste yok')
    assert.ok(llmsTxt.includes(s.surum), s.id + ' sürümü indekste yok')
    assert.ok(llmsFullTxt.includes('DOSYA: ' + s.yol), s.id + ' pakette yok')
    for (const r of s.referanslar) {
      if (!r.yol.endsWith('.md')) continue
      const yol = s.id + '/' + r.yol
      assert.ok(llmsFullTxt.includes('DOSYA: ' + yol), yol + ' pakette yok')
    }
  }
  assert.ok(llmsTxt.includes('README.md'))
  assert.ok(llmsTxt.includes('SECURITY.md'))
  assert.ok(llmsFullTxt.includes('DOSYA: README.md'))
  assert.ok(llmsFullTxt.includes('DOSYA: SECURITY.md'))
  assert.deepEqual(icerikleriUret(), { llmsTxt, llmsFullTxt })
})

test('siteUret: Pages çıktısını, llms dosyalarını, robots ve sitemap dosyalarını üretir', (t) => {
  const dizin = mkdtempSync(join(tmpdir(), 'skills-site-'))
  t.after(() => rmSync(dizin, { recursive: true, force: true }))
  siteUret(dizin)
  const indeks = indeksiKur(depoKoku)
  const index = readFileSync(join(dizin, 'index.html'), 'utf8')
  const sitemap = readFileSync(join(dizin, 'sitemap.xml'), 'utf8')
  for (const ad of ['index.html', 'llms.txt', 'llms-full.txt', 'robots.txt', 'sitemap.xml', '.skills-site', 'README.md', 'SECURITY.md']) {
    assert.ok(existsSync(join(dizin, ad)), ad + ' çıktıda yok')
  }
  for (const s of indeks.skilller) {
    assert.ok(existsSync(join(dizin, s.yol)), s.yol + ' Pages çıktısında yok')
    assert.ok(index.includes('./' + s.yol), s.yol + ' index bağlantısı yok')
    assert.ok(sitemap.includes('/' + s.yol), s.yol + ' sitemap kaydı yok')
    for (const r of s.referanslar) {
      if (!r.yol.endsWith('.md')) continue
      const yol = s.id + '/' + r.yol
      assert.ok(existsSync(join(dizin, yol)), yol + ' Pages çıktısında yok')
      assert.ok(sitemap.includes('/' + yol), yol + ' sitemap kaydı yok')
    }
  }
  assert.match(readFileSync(join(dizin, 'robots.txt'), 'utf8'), /Sitemap: https:\/\/spgroupenerji\.github\.io\/skills\/sitemap\.xml/)
  assert.match(index, /Sorumluluk reddi/)
})

test('siteUret: sahip olmadığı dizini silmez, kendi çıktısını yeniden üretir', (t) => {
  const dizin = mkdtempSync(join(tmpdir(), 'skills-site-koru-'))
  t.after(() => rmSync(dizin, { recursive: true, force: true }))
  const korunan = join(dizin, 'onemli.txt')
  writeFileSync(korunan, 'dokunma\n', 'utf8')
  assert.throws(() => siteUret(dizin), /site hedefi mevcut ve site çıktısına ait değil/)
  assert.ok(existsSync(korunan), 'korunan dosya silinmemeli')
  const hedef = join(dizin, 'site')
  assert.doesNotThrow(() => siteUret(hedef))
  assert.ok(existsSync(join(hedef, 'index.html')))
  assert.doesNotThrow(() => siteUret(hedef))
})

test('--denetle: kök llms dosyaları güncelken 0 döner', () => {
  const r = spawnSync(process.execPath, [join(depoKoku, 'araclar', 'site-uret.mjs'), '--denetle'], { encoding: 'utf8' })
  assert.equal(r.status, 0, r.stderr + r.stdout)
})
