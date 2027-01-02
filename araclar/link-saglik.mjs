#!/usr/bin/env node
// Belge bağlantı sağlığı: README, SECURITY, yetenek ve referans markdownlarındaki
// dış bağlantıları kimlik doğrulamalı GitHub API ya da doğrudan HTTP ile denetler.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs'
import { join, dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const KOK = join(dirname(fileURLToPath(import.meta.url)), '..')
const ZAMAN_ASIMI_MS = 20000
const ESZAMANLILIK = 6
const URL_DESENI = /https?:\/\/[^\s)\]`"']+/g
// Bot korumalı ya da kimlik isteyen yanıtlar "doğrulanamadı" sayılır; yalnız gerçek kayıp ve sunucu hataları hatalıdır.
const UYARI_DURUMLARI = new Set([401, 403, 405, 406, 418, 429, 999])
const KULLANICI_AGENT = 'Mozilla/5.0 (compatible; sp-skills-link-check/1.0; +https://github.com/spgroupenerji/skills)'
const ANAHTAR = process.env.GH_TOKEN || process.env.GITHUB_TOKEN || ''
const TEMEL_BASLIKLAR = { 'User-Agent': KULLANICI_AGENT, Accept: 'application/vnd.github+json, text/html;q=0.9, */*;q=0.5' }

// Token yalnız api.github.com'a gider; belgelerdeki başka bir hosta asla sızmaz.
function basliklarIcin(hedef) {
  let anaMakine = ''
  try { anaMakine = new URL(hedef).hostname.toLowerCase() } catch { return TEMEL_BASLIKLAR }
  return anaMakine === 'api.github.com' && ANAHTAR ? { ...TEMEL_BASLIKLAR, Authorization: 'Bearer ' + ANAHTAR } : TEMEL_BASLIKLAR
}

export function mdDosyalari(kok = KOK) {
  const dosyalar = []
  for (const ad of readdirSync(kok)) {
    if (ad.endsWith('.md') && statSync(join(kok, ad)).isFile()) dosyalar.push(ad)
  }
  const gez = (dizin, goreli) => {
    for (const giris of readdirSync(dizin, { withFileTypes: true })) {
      const yeniGoreli = goreli + '/' + giris.name
      if (giris.isDirectory()) gez(join(dizin, giris.name), yeniGoreli)
      else if (giris.isFile() && giris.name.endsWith('.md')) dosyalar.push(yeniGoreli)
    }
  }
  for (const ad of readdirSync(kok)) {
    if (!ad.startsWith('sp-')) continue
    const tam = join(kok, ad)
    if (statSync(tam).isDirectory()) gez(tam, ad)
  }
  const bench = 'core/bench/README.md'
  if (existsSync(join(kok, bench))) dosyalar.push(bench)
  return [...new Set(dosyalar)].sort()
}

// Şablon/örnek adresler (..., {değişken}, <id>) gerçek hedef değildir; denetime girmez.
export function gecerliMi(url) {
  if (url.includes('...') || /[<>{}]/.test(url)) return false
  try {
    const u = new URL(url)
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return false
    return Boolean(u.hostname) && u.hostname.includes('.') && !u.hostname.startsWith('.') && !u.hostname.endsWith('.')
  } catch {
    return false
  }
}

// Kod blokları ve satır içi kod örnekleri tıklanabilir bağlantı değildir; URL taraması dışında kalır.
export function kodDisi(metin) {
  return metin
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/~~~[\s\S]*?~~~/g, ' ')
    .replace(/`[^`\n]*`/g, ' ')
}

export function baglantilariTopla(kok = KOK) {
  const kayit = new Map()
  for (const yol of mdDosyalari(kok)) {
    const metin = kodDisi(readFileSync(join(kok, yol), 'utf8'))
    for (const m of metin.matchAll(URL_DESENI)) {
      const url = m[0].replace(/[.,;:]+$/, '')
      if (!gecerliMi(url)) continue
      if (!kayit.has(url)) kayit.set(url, new Set())
      kayit.get(url).add(yol)
    }
  }
  return [...kayit].map(([url, dosyalar]) => ({ url, dosyalar: [...dosyalar].sort() }))
}

// GitHub depo ve yol adresleri HTML yerine kimlik doğrulamalı API'den sorulur; HTML isteği hız sınırına takılabilir.
export function apiAdresi(url) {
  let u
  try { u = new URL(url) } catch { return '' }
  if (u.hostname.toLowerCase() !== 'github.com') return ''
  const parcalar = u.pathname.split('/').filter(Boolean)
  if (parcalar.length < 2) return ''
  let depo = parcalar[1]
  if (depo.endsWith('.git')) depo = depo.slice(0, -4)
  const repo = 'https://api.github.com/repos/' + parcalar[0] + '/' + depo
  if (parcalar.length === 2) return repo
  if (parcalar.length >= 5 && (parcalar[2] === 'blob' || parcalar[2] === 'tree')) {
    const ref = parcalar[3]
    const yol = parcalar.slice(4).join('/')
    return repo + '/contents/' + yol.split('/').map(encodeURIComponent).join('/') + '?ref=' + encodeURIComponent(ref)
  }
  return ''
}

async function sorgula(url) {
  const hedef = apiAdresi(url) || url
  for (let deneme = 0; deneme < 2; deneme++) {
    try {
      const yanit = await fetch(hedef, { headers: basliklarIcin(hedef), redirect: 'follow', signal: AbortSignal.timeout(ZAMAN_ASIMI_MS) })
      await yanit.body?.cancel()
      return yanit.status
    } catch (e) {
      if (deneme === 0) { await new Promise((r) => setTimeout(r, 500)); continue }
      return e.name === 'TimeoutError' ? 'zaman aşımı' : 'ağ hatası (' + (e.cause?.code || e.message) + ')'
    }
  }
}

async function havuz(isler, eszamanlilik) {
  const sonuc = new Array(isler.length)
  let siradaki = 0
  await Promise.all(Array.from({ length: eszamanlilik }, async () => {
    while (siradaki < isler.length) {
      const i = siradaki++
      sonuc[i] = await isler[i]()
    }
  }))
  return sonuc
}

async function calistir() {
  const baglantilar = baglantilariTopla()
  const sonuclar = await havuz(baglantilar.map((b) => async () => ({ ...b, sonuc: await sorgula(b.url) })), ESZAMANLILIK)
  const saglam = sonuclar.filter((s) => typeof s.sonuc === 'number' && s.sonuc < 400)
  const uyari = sonuclar.filter((s) => !saglam.includes(s) && typeof s.sonuc === 'number' && UYARI_DURUMLARI.has(s.sonuc))
  const hata = sonuclar.filter((s) => !saglam.includes(s) && !uyari.includes(s))

  console.log('Bağlantı sağlığı: ' + baglantilar.length + ' adres | sağlam ' + saglam.length + ' | doğrulanamadı ' + uyari.length + ' | hatalı ' + hata.length)
  for (const s of hata) console.log('HATA  ' + s.sonuc + '  ' + s.dosyalar.join(', ') + '  ' + s.url)
  for (const s of uyari) console.log('UYARI ' + s.sonuc + '  ' + s.dosyalar.join(', ') + '  ' + s.url)
  if (hata.length) {
    console.error('Hatalı bağlantı var: belgeleri düzeltin.')
    process.exitCode = 1
  }
}

if (process.argv[1] && resolve(process.argv[1]).toLowerCase() === resolve(fileURLToPath(import.meta.url)).toLowerCase()) {
  await calistir()
}
