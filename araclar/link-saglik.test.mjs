import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apiAdresi, baglantilariTopla, gecerliMi, kodDisi } from './link-saglik.mjs'

test('kodDisi: kod blokları ve satır içi kod örneklerini URL taraması dışında bırakır', () => {
  const metin = 'dış https://ornek.test/a\n`https://kod.test/b`\n```\nhttps://blok.test/c\n```\n'
  const temiz = kodDisi(metin)
  assert.ok(temiz.includes('https://ornek.test/a'))
  assert.ok(!temiz.includes('https://kod.test/b'))
  assert.ok(!temiz.includes('https://blok.test/c'))
})

test('gecerliMi: şablon ve geçersiz adresleri eler', () => {
  assert.equal(gecerliMi('https://ornek.test/yol'), true)
  assert.equal(gecerliMi('https://.../gorsel.jpg'), false)
  assert.equal(gecerliMi('https://ornek.test/{id}'), false)
  assert.equal(gecerliMi('https://ornek.test/<id>'), false)
  assert.equal(gecerliMi('ftp://ornek.test/x'), false)
})

test('apiAdresi: GitHub depo, blob ve .git adreslerini API adresine çevirir', () => {
  assert.equal(apiAdresi('https://github.com/spgroupenerji/skills'), 'https://api.github.com/repos/spgroupenerji/skills')
  assert.equal(apiAdresi('https://github.com/spgroupenerji/skills.git'), 'https://api.github.com/repos/spgroupenerji/skills')
  assert.equal(apiAdresi('https://github.com/spgroupenerji/skills/blob/main/README.md'), 'https://api.github.com/repos/spgroupenerji/skills/contents/README.md?ref=main')
  assert.equal(apiAdresi('https://github.com/spgroupenerji/skills/archive/refs/heads/main.tar.gz'), '')
})

test('baglantilariTopla: yinelenen URL tekilleşir, kod örnekleri taranmaz', (t) => {
  const kok = mkdtempSync(join(tmpdir(), 'link-saglik-'))
  t.after(() => rmSync(kok, { recursive: true, force: true }))
  writeFileSync(join(kok, 'README.md'), 'Bir https://ornek.test/a ve `https://kod.test/b`.\n', 'utf8')
  mkdirSync(join(kok, 'sp-a'), { recursive: true })
  writeFileSync(join(kok, 'sp-a', 'SKILL.md'), 'Tekrar https://ornek.test/a\n', 'utf8')
  const baglantilar = baglantilariTopla(kok)
  assert.deepEqual(baglantilar.map((b) => b.url), ['https://ornek.test/a'])
  assert.deepEqual(baglantilar[0].dosyalar, ['README.md', 'sp-a/SKILL.md'])
})
