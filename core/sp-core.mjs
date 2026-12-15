// sp-core cekirdegi: frontmatter parser, dizin uretimi. Gorevler ilerledikce
// resolve/doctor/bench/hook/install alt komutlari bu dosyaya eklenir.
import { readFileSync, readdirSync, statSync, writeFileSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

export const CEPHE_UST_SINIR = 64 * 1024
export const ACIKLAMA_SERT_SINIR = 480
export const ACIKLAMA_HEDEF_SINIR = 240
export const GOVDE_SATIR_SINIR = 500
export const GOVDE_TOKEN_UYARI = 5000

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

export function indeksiKur(kokDizin, secenek = {}) {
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
    let cephe
    try {
      cephe = onBilgiAyir(metin)
    } catch (e) {
      if (secenek.hatalar) { secenek.hatalar.push({ id: ad, kod: 'cephe-hatasi', ileti: e.message }); continue }
      throw e
    }
    if (!cephe) {
      if (secenek.hatalar) { secenek.hatalar.push({ id: ad, kod: 'cephe-yok', ileti: 'frontmatter yok' }); continue }
      cephe = { name: ad, description: '', version: '' }
    }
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

export function doctorCalistir(kok) {
  const hatalar = []
  const uyarilar = []
  const toplama = { hatalar: [] }
  const indeks = indeksiKur(kok, toplama)
  for (const h of toplama.hatalar) hatalar.push({ kod: h.kod, skill: h.id, ileti: h.ileti })

  const indeksYolu = join(kok, 'core', 'index.json')
  if (!existsSync(indeksYolu)) {
    hatalar.push({ kod: 'indeks-yok', ileti: 'core/index.json yok; build kos' })
  } else {
    try {
      const kayit = JSON.parse(readFileSync(indeksYolu, 'utf8'))
      if (JSON.stringify(kayit.kaynakOzetleri) !== JSON.stringify(indeks.kaynakOzetleri)) {
        hatalar.push({ kod: 'indeks-bayat', ileti: 'skill degismis, build yenile' })
      }
    } catch {
      hatalar.push({ kod: 'indeks-bayat', ileti: 'index.json okunamiyor' })
    }
  }

  const katalog = new Map()
  const readmeYolu = join(kok, 'README.md')
  if (existsSync(readmeYolu)) {
    const mtxt = readFileSync(readmeYolu, 'utf8')
    for (const m of mtxt.matchAll(/\[`([^`]+)`\]\(([^)]+)\)\s*\|\s*(v\d{12})/g)) katalog.set(m[1], m[3])
  } else {
    hatalar.push({ kod: 'katalog-yok', ileti: 'README.md bulunamadi' })
  }

  let toplam = 0
  const gorulen = new Set()
  for (const s of indeks.skilller) {
    gorulen.add(s.id)
    toplam += tokenEst(s.aciklama)
    if (s.aciklamaKarakter > ACIKLAMA_SERT_SINIR) {
      hatalar.push({ kod: 'aciklama-uzun', skill: s.id, ileti: `${s.aciklamaKarakter} karakter > ${ACIKLAMA_SERT_SINIR}` })
    } else if (s.aciklamaKarakter > ACIKLAMA_HEDEF_SINIR) {
      uyarilar.push({ kod: 'aciklama-hedef', skill: s.id, ileti: `${s.aciklamaKarakter} karakter > ${ACIKLAMA_HEDEF_SINIR} hedefi` })
    }
    if (!/^v\d{12}$/.test(s.surum || '')) {
      hatalar.push({ kod: 'damga-bicimi', skill: s.id, ileti: `surum bicimi bozuk: ${s.surum}` })
    } else if (katalog.get(s.id) !== s.surum) {
      hatalar.push({ kod: 'damga-uyumsuz', skill: s.id, ileti: `katalog: ${katalog.get(s.id) ?? 'yok'} != cephe: ${s.surum}` })
    }
    if (s.govde.satir > GOVDE_SATIR_SINIR) {
      hatalar.push({ kod: 'govde-satir', skill: s.id, ileti: `${s.govde.satir} satir > ${GOVDE_SATIR_SINIR}` })
    }
    if (s.govde.tahminToken > GOVDE_TOKEN_UYARI) {
      uyarilar.push({ kod: 'govde-token', skill: s.id, ileti: `${s.govde.tahminToken} tahmin token > ${GOVDE_TOKEN_UYARI}` })
    }
    const ham = readFileSync(join(kok, s.id, 'SKILL.md'), 'utf8')
    if (ham.includes('\r\n')) uyarilar.push({ kod: 'crlf-uyari', skill: s.id, ileti: 'CRLF satir sonu var' })
    for (const lm of govdeAyir(ham).matchAll(/\]\(([^)\s]+)\)/g)) {
      const hedef = lm[1]
      if (/^(https?:|mailto:|#)/.test(hedef)) continue
      const temiz = hedef.split('#')[0]
      if (!temiz.endsWith('.md')) continue
      if (!existsSync(join(kok, s.id, temiz))) {
        hatalar.push({ kod: 'referans-yok', skill: s.id, ileti: `baglanti yok: ${temiz}` })
      }
    }
  }
  for (const id of katalog.keys()) {
    if (!gorulen.has(id) && !toplama.hatalar.some((h) => h.id === id)) {
      hatalar.push({ kod: 'damga-uyumsuz', skill: id, ileti: 'katalogda var, skill dizini yok' })
    }
  }
  return { hatalar, uyarilar, baslangicTokenToplam: toplam }
}

function bayrakOku(argv, ad, varsayilan) {
  const i = argv.indexOf(ad)
  return i >= 0 && argv[i + 1] ? argv[i + 1] : varsayilan
}

function anaCalistir(argv) {
  const komut = argv[0]
  const kok = bayrakOku(argv, '--root', '.')
  if (komut === 'build') {
    const r = indeksiYaz(kok)
    console.log(`${r.yol} ozet=${r.ozet}`)
    return 0
  }
  if (komut === 'doctor') {
    const r = doctorCalistir(kok)
    for (const h of r.hatalar) console.log(`HATA ${h.kod} ${h.skill ?? ''}: ${h.ileti}`)
    for (const u of r.uyarilar) console.log(`UYARI ${u.kod} ${u.skill ?? ''}: ${u.ileti}`)
    console.log(`OZET baslangic-token-toplam=${r.baslangicTokenToplam} hata=${r.hatalar.length} uyari=${r.uyarilar.length}`)
    return r.hatalar.length ? 1 : 0
  }
  console.error('kullanim: build|doctor [--root <dir>]')
  return 2
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = anaCalistir(process.argv.slice(2))
}
