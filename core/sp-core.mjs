// sp-core cekirdegi: frontmatter parser, dizin uretimi. Gorevler ilerledikce
// resolve/doctor/bench/hook/install alt komutlari bu dosyaya eklenir.
import { readFileSync, readdirSync, statSync, writeFileSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { join } from 'node:path'

export const CEPHE_UST_SINIR = 64 * 1024

function hata(kod, ileti) {
  const e = new Error(ileti)
  e.code = kod
  return e
}

export function onBilgiAyir(metin) {
  const m = metin.match(/^---\r?\n([\s\S]*?)\r?\n---/)
  if (!m) return null
  const fm = m[1]
  if (fm.length > CEPHE_UST_SINIR) throw hata('CEPHE_BUYUK', `frontmatter ${CEPHE_UST_SINIR} karakter ust sinirini asiyor`)
  const girisler = []
  for (const satir of fm.split(/\r?\n/)) {
    const km = satir.match(/^([A-Za-z0-9_-]+):[ \t]?(.*)$/)
    if (km && !/^\s/.test(satir)) girisler.push({ anahtar: km[1], deger: km[2] })
    else if (girisler.length) girisler[girisler.length - 1].deger += '\n' + satir
  }
  const alanlar = {}
  for (const g of girisler) {
    const baslangic = g.deger.trimStart()
    if (/^[&*][A-Za-z0-9_-]+(\s|$)/.test(baslangic)) {
      throw hata('CEPHE_YASAK', `YAML anchor/alias reddedildi: ${g.anahtar}`)
    }
    if (baslangic.startsWith('"')) {
      const kapanis = baslangic.lastIndexOf('"')
      const ic = kapanis > 0 ? baslangic.slice(1, kapanis) : baslangic.slice(1)
      alanlar[g.anahtar] = ic.replace(/\s*\n\s*/g, ' ').replace(/\\"/g, '"').replace(/\\\\/g, '\\').trim()
    } else {
      alanlar[g.anahtar] = g.deger.replace(/\s*\n\s*/g, ' ').trim()
    }
  }
  return { name: alanlar.name ?? '', description: alanlar.description ?? '', version: alanlar.version ?? '' }
}

export function turkceKatla(metin) {
  return String(metin).replaceAll('İ', 'i').replaceAll('I', 'ı').toLowerCase()
}

export function tokenEst(metin) {
  return Math.ceil(String(metin).length / 4)
}

function govdeAyir(metin) {
  const m = metin.match(/^---\r?\n[\s\S]*?\r?\n---[ \t]*\r?\n?([\s\S]*)$/)
  return m ? m[1] : metin
}

function dosyalariListele(dir, kok) {
  const sonuc = []
  for (const ad of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    const tamYol = join(dir, ad.name)
    if (ad.isDirectory()) sonuc.push(...dosyalariListele(tamYol, kok))
    else if (ad.isFile()) sonuc.push({ yol: tamYol.slice(kok.length + 1).replaceAll('\\', '/'), bayt: statSync(tamYol).size })
  }
  return sonuc
}

function metaOku(kok) {
  const yol = join(kok, 'core', 'meta.json')
  if (!existsSync(yol)) return {}
  try { return JSON.parse(readFileSync(yol, 'utf8')) } catch { return {} }
}

export function indeksiKur(kokDizin) {
  const kok = kokDizin
  const meta = metaOku(kok)
  const kaynakOzetleri = {}
  const skilller = []
  const dizinler = readdirSync(kok, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.'))
    .map((d) => d.name)
    .sort((a, b) => a.localeCompare(b))
  for (const ad of dizinler) {
    const skillYolu = join(kok, ad, 'SKILL.md')
    if (!existsSync(skillYolu)) continue
    const metin = readFileSync(skillYolu, 'utf8')
    const cephe = onBilgiAyir(metin) ?? { name: ad, description: '', version: '' }
    const govde = govdeAyir(metin)
    const govdeTemiz = govde.endsWith('\n') ? govde.slice(0, -1) : govde
    kaynakOzetleri[ad] = createHash('sha256').update(metin).digest('hex')
    const dogum = join(kok, ad)
    const referanslar = dosyalariListele(dogum, dogum).filter((f) => f.yol !== 'SKILL.md')
    const m = meta[ad] ?? {}
    skilller.push({
      id: ad,
      ad: cephe.name,
      aciklama: cephe.description,
      surum: cephe.version,
      yol: `${ad}/SKILL.md`,
      aciklamaKarakter: cephe.description.length,
      govde: {
        satir: govdeTemiz === '' ? 0 : govdeTemiz.split(/\r?\n/).length,
        karakter: govde.length,
        tahminToken: tokenEst(govde),
      },
      referanslar,
      tetikler: m.tetikler ?? [],
      olumsuzTetikler: m.olumsuzTetikler ?? [],
      composes: m.composes ?? [],
      elIle: m.elIle ?? false,
    })
  }
  return { surum: 1, kaynakOzetleri, skilller }
}

export function indeksiYaz(kokDizin, indeks = undefined) {
  const veri = indeks ?? indeksiKur(kokDizin)
  const icerik = JSON.stringify(veri, null, 2) + '\n'
  writeFileSync(join(kokDizin, 'core', 'index.json'), icerik, 'utf8')
  return { yol: 'core/index.json', ozet: createHash('sha256').update(icerik).digest('hex') }
}
