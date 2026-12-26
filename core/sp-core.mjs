#!/usr/bin/env node
// sp-core cekirdegi: frontmatter parser, dizin uretimi. Gorevler ilerledikce
// resolve/doctor/bench/hook/install alt komutlari bu dosyaya eklenir.
import { readFileSync, readdirSync, statSync, writeFileSync, existsSync, mkdirSync, cpSync, copyFileSync, symlinkSync, lstatSync, readlinkSync, renameSync, realpathSync, rmSync, unlinkSync } from 'node:fs'
import { homedir } from 'node:os'
import { createHash } from 'node:crypto'
import { gunzipSync } from 'node:zlib'
import { join, resolve, isAbsolute, extname, sep, dirname } from 'node:path'
import { pathToFileURL, fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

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

// indeks listelemesine girmeyecek makine uretimi klasor, ek ve ad kumeleri
export const INDEKS_DISI_KLASORLER = new Set(['__pycache__', 'node_modules', '.git'])
export const INDEKS_DISI_EKLER = new Set(['.pyc', '.pyo'])
export const INDEKS_DISI_ADLAR = new Set(['.DS_Store', 'Thumbs.db'])

// tek dizin gezici: dosya basina (tam yol, kok e gore yol) verir; atla dogru dondururse girdi atlanir
function dizinGez(kok, ziyaret, atla = () => false) {
  const k = resolve(kok)
  gezici(k, k, ziyaret, atla)
}

// oz yinelemeli gezici: kok e goreli yol uretir; indeks ve dogrulama bu tek geziciyi kullanir
function gezici(k, dizin, ziyaret, atla) {
  for (const g of readdirSync(dizin, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    const tam = join(dizin, g.name)
    if (g.isDirectory()) {
      if (!atla(g.name, true)) gezici(k, tam, ziyaret, atla)
    } else if (g.isFile() && !atla(g.name, false)) {
      ziyaret(tam, tam.slice(k.length + 1).replaceAll(sep, '/'))
    }
  }
}

function dosyalariListele(dir) {
  const sonuc = []
  dizinGez(dir, (tam, yol) => sonuc.push({ yol, bayt: statSync(tam).size }), (ad, dizinMi) => (
    ad.startsWith('.') || INDEKS_DISI_ADLAR.has(ad)
    || (dizinMi && INDEKS_DISI_KLASORLER.has(ad))
    || (!dizinMi && INDEKS_DISI_EKLER.has(extname(ad)))
  ))
  return sonuc
}

function metaOku(kok, hatalarToplama = undefined) {
  const yol = join(kok, 'core', 'meta.json')
  if (!existsSync(yol)) return {}
  let veri
  try {
    veri = JSON.parse(readFileSync(yol, 'utf8'))
  } catch (e) {
    if (hatalarToplama) {
      hatalarToplama.push({ id: null, kod: 'meta-hatasi', ileti: `meta.json ayristirilamadi: ${e.message}` })
      return {}
    }
    throw hata('META_BOZUK', `meta.json ayristirilamadi: ${e.message}`)
  }
  if (!veri || typeof veri !== 'object' || Array.isArray(veri)) {
    if (hatalarToplama) {
      hatalarToplama.push({ id: null, kod: 'meta-hatasi', ileti: 'meta.json bir nesne olmali' })
      return {}
    }
    throw hata('META_BOZUK', 'meta.json bir nesne olmali')
  }
  return veri
}

export function indeksiKur(kokDizin, secenek = {}) {
  const kok = kokDizin
  const meta = metaOku(kok, secenek.hatalar)
  const gorulenIdler = new Set()
  const kaynakOzetleri = {}
  const skilller = []
  const dizinler = readdirSync(kok, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('.'))
    .map((d) => d.name)
    .sort((a, b) => a.localeCompare(b))
  for (const ad of dizinler) {
    const skillYolu = join(kok, ad, 'SKILL.md')
    if (!existsSync(skillYolu)) continue
    gorulenIdler.add(ad)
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
    const referanslar = dosyalariListele(dogum).filter((f) => f.yol !== 'SKILL.md')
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
  if (secenek.hatalar) {
    for (const [anahtar, giris] of Object.entries(meta)) {
      if (!gorulenIdler.has(anahtar)) {
        secenek.hatalar.push({ id: anahtar, kod: 'meta-bilinmeyen-id', ileti: `meta anahtari skill dizini degil: ${anahtar}` })
      }
      const diziMi = (v) => !v || (Array.isArray(v) && v.every((x) => typeof x === 'string'))
      const bicimBozuk = !giris || typeof giris !== 'object' || Array.isArray(giris)
        || !diziMi(giris.tetikler) || !diziMi(giris.olumsuzTetikler)
        || (giris.composes && !(Array.isArray(giris.composes) && giris.composes.every((c) => c && typeof c.skill === 'string')))
      if (bicimBozuk) {
        secenek.hatalar.push({ id: anahtar, kod: 'meta-hatasi', ileti: 'meta girisi bicimi bozuk' })
      }
    }
  }
  return { surum: 1, kaynakOzetleri, skilller }
}

function kanonikSirala(deger) {
  if (Array.isArray(deger)) return `[${deger.map((d) => kanonikSirala(d)).join(',')}]`
  if (deger && typeof deger === 'object') {
    return `{${Object.keys(deger).sort().map((k) => `${JSON.stringify(k)}:${kanonikSirala(deger[k])}`).join(',')}}`
  }
  return JSON.stringify(deger)
}

export function indeksiYaz(kokDizin, indeks = undefined) {
  const veri = indeks ?? indeksiKur(kokDizin)
  const icerik = JSON.stringify(veri, null, 2) + '\n'
  const yol = join(kokDizin, 'core', 'index.json')
  const geciciYol = join(kokDizin, 'core', `.index.json.tmp-${process.pid}`)
  writeFileSync(geciciYol, icerik, 'utf8')
  renameSync(geciciYol, yol)
  return { yol: 'core/index.json', ozet: createHash('sha256').update(icerik).digest('hex') }
}

export const PUAN_TETIK = 10
export const PUAN_AD_TOKEN = 5
export const PUAN_ACIKLAMA_TOKEN = 1
export const PUAN_ESIK = 10
export const PUAN_BYPASS = 1000

const DURDUR_KELIMELER = new Set([
  've', 'bir', 'için', 'ile', 'şu', 'bu', 'da', 'de', 'ne', 'en', 'gibi', 'olarak',
  'çok', 'her', 'kendi', 'yalnız', 'sadece', 'kullan', 'kullanma', 'kullanılır',
  'durumda', 'durumlarında', 'ilgili', 'tarafından', 'şu', 'şunlara', 'bunlara',
])

function tokenla(katlanmisMetin) {
  return katlanmisMetin.match(/[\p{L}\p{N}]+/gu) ?? []
}

export function ikincilAnahtar(metin) {
  return turkceKatla(metin).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replaceAll('ı', 'i')
}

function negasyonuTemizle(katlanmisMetin) {
  // "react spa değil, panel kur": değil'den önceki dal elenir; kalan dal puanlanir.
  return katlanmisMetin.split(/[,;]/).map((seg) => {
    let enErken = -1
    let uzunluk = 0
    for (const isaret of ['değil', 'degil']) {
      const i = seg.indexOf(isaret)
      if (i >= 0 && (enErken < 0 || i < enErken)) { enErken = i; uzunluk = isaret.length }
    }
    if (enErken < 0) return seg
    const son = seg.indexOf(' ', enErken + uzunluk)
    return son < 0 ? '' : seg.slice(son + 1)
  }).join(' ')
}

export function skoruHesapla(skill, katlanmisMetin) {
  const temizMetin = negasyonuTemizle(katlanmisMetin)
  const ikincilMetin = ikincilAnahtar(temizMetin)
  const icerir = (parca) => temizMetin.includes(turkceKatla(parca)) || ikincilMetin.includes(ikincilAnahtar(parca))
  const bypass = (skill.id && icerir(skill.id)) || (skill.ad && icerir(skill.ad))
  if (bypass) return { puan: PUAN_BYPASS, gerekceler: ['acik-isimlendirme'], bypass: true, elendi: false }
  for (const olumsuz of skill.olumsuzTetikler) {
    if (icerir(olumsuz)) {
      return { puan: 0, gerekceler: [`olumsuz-tetik:${olumsuz}`], bypass: false, elendi: true }
    }
  }
  const gerekceler = []
  let puan = 0
  for (const tetik of skill.tetikler) {
    if (icerir(tetik)) {
      puan += PUAN_TETIK
      gerekceler.push(`tetik:${tetik}`)
    }
  }
  const metinTokenlari = new Set(tokenla(temizMetin))
  const ikincilTokenlar = new Set(tokenla(ikincilMetin))
  const tokenEslesir = (t) => metinTokenlari.has(t) || ikincilTokenlar.has(ikincilAnahtar(t))
  for (const t of turkceKatla(skill.ad).split('-')) {
    if (t.length > 2 && t !== 'sp' && tokenEslesir(t)) {
      puan += PUAN_AD_TOKEN
      gerekceler.push(`ad:${t}`)
    }
  }
  const aciklamaTokenlari = new Set(tokenla(turkceKatla(skill.aciklama)).filter((t) => !DURDUR_KELIMELER.has(t)))
  let eslesme = 0
  for (const t of aciklamaTokenlari) if (tokenEslesir(t)) eslesme++
  if (eslesme) {
    puan += eslesme * PUAN_ACIKLAMA_TOKEN
    gerekceler.push(`aciklama:${eslesme} eslesme`)
  }
  return { puan, gerekceler, bypass: false, elendi: false }
}

export const COMPOSE_DERINLIK = 2
export const BLOK_TOKEN_UST = 400

export function bloguUret(sonuc) {
  if (!sonuc.oneri.length && !sonuc.bagimliliklar.length) return ''
  const satirlar = ['<ilgili-yetenekler>']
  for (const o of sonuc.oneri) {
    satirlar.push(`- ${o.id} (yol: ${o.yol ?? `${o.id}/SKILL.md`}) — ${o.gerekceler.join(', ')}`)
  }
  for (const b of sonuc.bagimliliklar) {
    satirlar.push(`- gerekir: ${b.id} (yol: ${b.yol ?? `${b.id}/SKILL.md`}) — ${b.kimden} icin`)
  }
  satirlar.push('</ilgili-yetenekler>')
  return satirlar.join('\n')
}

export function yetenekCoz(indeks, metin, secenek = {}) {
  const { enCok = 5, seviye = 1, goruldu = new Set(), blokUst = BLOK_TOKEN_UST } = secenek
  if (seviye === 0) return { oneri: [], bagimliliklar: [], blok: '' }
  const katlanmis = turkceKatla(metin)
  const oneri = []
  for (const skill of indeks.skilller) {
    const skor = skoruHesapla(skill, katlanmis)
    if (skor.elendi) continue
    if (skill.elIle && !skor.bypass) continue
    if (goruldu.has(skill.id) && !skor.bypass) continue
    if (skor.puan < PUAN_ESIK) continue
    oneri.push({ id: skill.id, puan: skor.puan, gerekceler: skor.gerekceler, birincil: true, yol: skill.yol })
  }
  oneri.sort((a, b) => b.puan - a.puan || a.id.localeCompare(b.id))
  oneri.length = Math.min(oneri.length, enCok)

  const sonuc = { oneri, bagimliliklar: [], blok: '' }
  if (seviye >= 2 && oneri.length) {
    const idHaritasi = new Map(indeks.skilller.map((s) => [s.id, s]))
    const alinmis = new Set(oneri.map((o) => o.id))
    const kuyruk = oneri.map((o) => ({ id: o.id, derinlik: 0 }))
    while (kuyruk.length) {
      const { id: kimden, derinlik } = kuyruk.shift()
      if (derinlik >= COMPOSE_DERINLIK) continue
      const skill = idHaritasi.get(kimden)
      if (!skill) continue
      for (const bag of skill.composes ?? []) {
        if (bag.mode !== 'required') continue
        if (alinmis.has(bag.skill)) continue
        const hedef = idHaritasi.get(bag.skill)
        if (!hedef || hedef.elIle) continue
        alinmis.add(bag.skill)
        sonuc.bagimliliklar.push({ id: bag.skill, kimden, yol: hedef.yol })
        kuyruk.push({ id: bag.skill, derinlik: derinlik + 1 })
      }
    }
  }
  sonuc.blok = bloguUret(sonuc)
  while (sonuc.bagimliliklar.length && tokenEst(sonuc.blok) > blokUst) {
    sonuc.bagimliliklar.pop()
    sonuc.blok = bloguUret(sonuc)
  }
  return sonuc
}

export const KAPI_DOGRU_TABAN = 50
export const KAPI_GURULTU_TAVAN = 35

export function tabanCizgiCoz(indeks, metin) {
  const metinTokenlari = new Set(tokenla(turkceKatla(metin)))
  const oneri = []
  for (const s of indeks.skilller) {
    let puan = 0
    for (const t of turkceKatla(s.ad).split('-')) {
      if (t.length > 2 && t !== 'sp' && metinTokenlari.has(t)) puan += 3
    }
    const aciklamaTokenlari = new Set(tokenla(turkceKatla(s.aciklama)).filter((t) => !DURDUR_KELIMELER.has(t)))
    for (const t of aciklamaTokenlari) if (metinTokenlari.has(t)) puan += 1
    if (puan > 0) oneri.push({ id: s.id, puan })
  }
  oneri.sort((a, b) => b.puan - a.puan || a.id.localeCompare(b.id))
  return { oneri: oneri.slice(0, 5) }
}

export function metrikleriHesapla(vakalar, cozumler) {
  let dogru = 0
  let dogruPayda = 0
  let yanlis = 0
  for (const v of vakalar) {
    const idler = (cozumler[v.id]?.oneri ?? []).map((o) => o.id)
    if (v.expect.length) {
      dogruPayda++
      if (v.expect.some((e) => idler.includes(e))) dogru++
    }
    if (idler.some((id) => !v.expect.includes(id))) yanlis++
  }
  return {
    dogru5Yuzde: dogruPayda ? Math.round((100 * dogru) / dogruPayda) : 0,
    yanlisTetikYuzde: vakalar.length ? Math.round((100 * yanlis) / vakalar.length) : 0,
    n: vakalar.length,
  }
}

export function kapiKarariVer(cozucu, taban) {
  // Mutlak tabanlar (kullanici karari 2026-12-15; spec §5.1): seviye 0 yalniz dogru@5 <%50,
  // yanlis >%35 veya yanlis tetik baz cizgisinden yuksekse.
  if (cozucu.dogru5Yuzde < KAPI_DOGRU_TABAN) {
    return { seviye: 0, neden: `dogru5 %${cozucu.dogru5Yuzde} < mutlak taban %${KAPI_DOGRU_TABAN}` }
  }
  if (cozucu.yanlisTetikYuzde > KAPI_GURULTU_TAVAN) {
    return { seviye: 0, neden: `yanlis tetik %${cozucu.yanlisTetikYuzde} > tavan %${KAPI_GURULTU_TAVAN}` }
  }
  if (cozucu.yanlisTetikYuzde > taban.yanlisTetikYuzde) {
    return { seviye: 0, neden: `yanlis tetik %${cozucu.yanlisTetikYuzde} > baz %${taban.yanlisTetikYuzde}` }
  }
  return { seviye: 1, neden: 'kapi gecti' }
}

function metinCikar(deger) {
  if (typeof deger === 'string') return deger
  if (Array.isArray(deger)) {
    return deger.map((p) => {
      if (typeof p === 'string') return p
      if (p && typeof p === 'object') return p.text ?? p.content ?? ''
      return ''
    }).filter(Boolean).join(' ')
  }
  if (deger && typeof deger === 'object') return metinCikar(deger.text ?? deger.content ?? deger.prompt ?? '')
  return ''
}

export function hookGirdisiOku(jsonMetin) {
  let veri
  try { veri = JSON.parse(jsonMetin) } catch { return null }
  if (!veri || typeof veri !== 'object') return null
  const ic = veri.input && typeof veri.input === 'object' ? veri.input : {}
  const metin = metinCikar(veri.prompt ?? veri.message ?? veri.text ?? ic.prompt ?? ic.message ?? ic.text ?? '')
  if (!metin) return null
  const oturumRaw = veri.session_id ?? veri.sessionId ?? veri.sessionID ?? veri.session ?? ic.session_id ?? ic.sessionId ?? null
  const cwdRaw = veri.cwd ?? veri.workingDirectory ?? veri.workspace ?? ic.cwd ?? null
  return {
    metin,
    oturumId: oturumRaw ? String(oturumRaw) : null,
    cwd: cwdRaw ? String(cwdRaw) : null,
  }
}

export function hookCiktisiUret(zarf, sonuc) {
  if (!sonuc?.blok) return ''
  if (zarf === 'claude') {
    return JSON.stringify({
      hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext: sonuc.blok },
    })
  }
  return sonuc.blok
}

export function durumYolu(oturumId, evDizini = undefined) {
  const ev = evDizini ?? homedir()
  const ozet = createHash('sha256').update(String(oturumId)).digest('hex')
  return join(ev, '.sp-core', 'sessions', `${ozet}.json`)
}

export function gorulduOku(oturumId, evDizini = undefined) {
  try {
    const veri = JSON.parse(readFileSync(durumYolu(oturumId, evDizini), 'utf8'))
    if (Array.isArray(veri?.gorulen)) return new Set(veri.gorulen.filter((x) => typeof x === 'string'))
  } catch { /* fail-open: durum okunamazsa tekillestirmesiz devam */ }
  return new Set()
}

export function gorulduYaz(oturumId, idler, evDizini = undefined) {
  try {
    mkdirSync(join(evDizini ?? homedir(), '.sp-core', 'sessions'), { recursive: true })
    writeFileSync(durumYolu(oturumId, evDizini), JSON.stringify({ gorulen: [...idler] }), 'utf8')
  } catch { /* fail-open: durum yazilamazsa sessizce tekillestirmesiz devam */ }
}

function bosProfil() {
  return { surum: 1, kaynak: null, kok: null, damga: null, commit: null, agacOzeti: null, profiler: [], bozuk: false }
}

export function profilYolu(evDizini = homedir()) {
  return join(evDizini, '.sp-core', 'kurulum.json')
}

export function profilOku(evDizini = homedir()) {
  let metin
  try {
    metin = readFileSync(profilYolu(evDizini), 'utf8')
  } catch (e) {
    // dosya yoksa temiz bos profil sayilir; baska okuma hatasi (orn. dizin) bozuk sayilir
    if (e?.code === 'ENOENT') return bosProfil()
    return { ...bosProfil(), bozuk: true }
  }
  try {
    const profil = JSON.parse(metin)
    if (!profil || typeof profil !== 'object' || Array.isArray(profil) || !Array.isArray(profil.profiler)) {
      return { ...bosProfil(), bozuk: true }
    }
    return { ...bosProfil(), ...profil, bozuk: false }
  } catch {
    return { ...bosProfil(), bozuk: true }
  }
}

export function profilYaz(profil, evDizini = homedir()) {
  const klasor = join(evDizini, '.sp-core')
  const yol = profilYolu(evDizini)
  const geciciYol = join(klasor, `.kurulum.json.tmp-${process.pid}`)
  try {
    mkdirSync(klasor, { recursive: true })
    writeFileSync(geciciYol, JSON.stringify(profil, null, 2) + '\n', 'utf8')
    renameSync(geciciYol, yol)
  } catch (e) {
    throw hata('PROFIL-YAZILAMADI', `profil yazılamadı: ${yol} (${e.message})`)
  } finally {
    // geçici dosya silinemezse bile asıl yazım hatası korunur
    try { rmSync(geciciYol, { force: true }) } catch { /* yoksay */ }
  }
}

// install sonrasi harness profilini upsert eder; hooksuz kosuste hook/seviye korunur
function kurProfiliniGuncelle({ harness, kok, hedef, mod, hookMu, seviye }) {
  const profil = profilOku()
  const eski = profil.profiler.find((p) => p?.harness === harness)
  const i = profil.profiler.findIndex((p) => p?.harness === harness)
  const kayit = {
    harness,
    hedef,
    mod,
    // hooksuz install kurulu hook bayatlatmaz; eski degerler korunur
    hook: hookMu ? true : eski?.hook ?? false,
    seviye: hookMu ? seviye : eski?.seviye ?? 1,
  }
  if (i >= 0) profil.profiler[i] = kayit
  else profil.profiler.push(kayit)
  profil.kok = resolve(kok)
  try {
    profilYaz(profil)
  } catch {
    console.log(`UYARI PROFIL-YAZILAMADI: ${profilYolu()}`)
  }
}

export const HARNESS_HEDEFLERI = {
  // codex yolu dogrulanmali; digerleri README/hedef tablosundan
  opencode: () => join(homedir(), '.config', 'opencode', 'skills'),
  claude: () => join(homedir(), '.claude', 'skills'),
  codex: () => join(homedir(), '.codex', 'skills'),
  dsh: () => join(homedir(), '.dsh', 'skills'),
}

function varMi(yol) {
  try { lstatSync(yol); return true } catch { return false }
}

// ayar dosyasini okur; bos ayar nesnesi, dokunulmadi iletisi ya da ayrıştırılmış nesne döner
function claudeAyarOku(yol) {
  if (!existsSync(yol)) return {}
  let ayar
  try {
    ayar = JSON.parse(readFileSync(yol, 'utf8'))
  } catch {
    return `ayar dosyasi ayristirilamadi, dokunulmadi: ${yol}`
  }
  if (!ayar || typeof ayar !== 'object' || Array.isArray(ayar)) {
    return `ayar bozuk (kök nesne değil), dokunulmadı: ${yol}`
  }
  return ayar
}

function claudeHookKur({ ayarYolu, komut }) {
  const yol = ayarYolu ?? join(homedir(), '.claude', 'settings.json')
  const okunan = claudeAyarOku(yol)
  if (typeof okunan === 'string') return okunan
  const ayar = okunan
  if (ayar.hooks !== undefined && (typeof ayar.hooks !== 'object' || Array.isArray(ayar.hooks))) {
    return `ayar bozuk (hooks nesne degil), dokunulmadi: ${yol}`
  }
  ayar.hooks ??= {}
  if (ayar.hooks.UserPromptSubmit !== undefined && !Array.isArray(ayar.hooks.UserPromptSubmit)) {
    return `ayar bozuk (UserPromptSubmit dizi degil), dokunulmadi: ${yol}`
  }
  const liste = ayar.hooks.UserPromptSubmit ?? []
  if (liste.some((g) => {
    const s = JSON.stringify(g)
    return s.includes('sp-core.mjs') && s.includes('hook --harness claude')
  })) return 'claude hook zaten kurulu'
  if (existsSync(yol)) writeFileSync(`${yol}.sp-core.bak`, readFileSync(yol), 'utf8')
  liste.push({ hooks: [{ type: 'command', command: komut }] })
  ayar.hooks.UserPromptSubmit = liste
  mkdirSync(join(yol, '..'), { recursive: true })
  writeFileSync(yol, JSON.stringify(ayar, null, 2) + '\n', 'utf8')
  return `claude hook eklendi: ${yol} (yedek: ${yol}.sp-core.bak)`
}

// kurulu kopyayi sp-core kurulumu olarak isaretleyen dosyanin adi
const KURULUM_ISARETI_ADI = '.sp-core-kurulum-isareti'
// kopya karsilastirmasinin disinda tutuldugu dosyalar: isaret kurulumun kendinindir, test dosyasi kopyalanmaz
const KOPYA_KARSILASTIRMA_DISI = new Set([KURULUM_ISARETI_ADI, 'sp-core.test.mjs'])

// birim agacini goreli yol -> icerik ozeti haritasi olarak deterministik ozetler
function birimAgaci(dizin) {
  const harita = new Map()
  dizinGez(dizin, (tam, yol) => harita.set(yol, createHash('sha256').update(readFileSync(tam)).digest('hex')),
    (ad, dizinMi) => !dizinMi && KOPYA_KARSILASTIRMA_DISI.has(ad))
  return harita
}

// isaretli kopyayi tum agac anahtariyla kiyaslar: ozdeyse atlanir, degisince kaynaga aynalanir
function kopyaBirimiIsle({ birim, kaynakKok, isaretYolu, sonuc }) {
  const kaynakAgaci = birimAgaci(birim.kaynak)
  const hedefAgaci = birimAgaci(birim.dest)
  const ayni = kaynakAgaci.size === hedefAgaci.size
    && [...kaynakAgaci].every(([yol, ozet]) => hedefAgaci.get(yol) === ozet)
  if (ayni) {
    // eski kökü gösteren işaret tazelenir; atlama sonucu korunur
    if (readFileSync(isaretYolu, 'utf8') !== kaynakKok) writeFileSync(isaretYolu, kaynakKok, 'utf8')
    sonuc.atlanan.push({ id: birim.id, neden: birim.ozetId ? 'ayni' : 'ayni (core)' })
    return
  }
  try {
    for (const [yol, ozet] of kaynakAgaci) {
      if (hedefAgaci.get(yol) === ozet) continue
      const hedefDosya = join(birim.dest, yol)
      mkdirSync(dirname(hedefDosya), { recursive: true })
      copyFileSync(join(birim.kaynak, yol), hedefDosya)
    }
    // kaynakta kalmayan fazlalıklar silinir; cpSync tek başına fazlalık silmez
    for (const yol of hedefAgaci.keys()) {
      if (kaynakAgaci.has(yol)) continue
      rmSync(join(birim.dest, yol), { recursive: true, force: true })
      bosDizinleriKaldir(birim.dest, dirname(join(birim.dest, yol)))
    }
  } catch (e) {
    // kilitli ya da engellenen yol kurulum hatasına çevrilir; ham sistem hatası iletiye sızmaz
    throw hata('KURULUM', `kopya güncellenemedi (${birim.id}); dosyayı kullanan programı kapatıp yeniden deneyin (${e.code ?? e.message})`)
  }
  writeFileSync(isaretYolu, kaynakKok, 'utf8')
  sonuc.kurulan.push(birim.id)
}

// silinen dosyanın üstünde boş kalan dizinleri birim köküne kadar kaldırır; kökün kendisi korunur
function bosDizinleriKaldir(kok, dizin) {
  while (dizin !== kok && dizin.startsWith(kok + sep) && existsSync(dizin) && readdirSync(dizin).length === 0) {
    rmSync(dizin, { recursive: true })
    dizin = dirname(dizin)
  }
}

export function kurCalistir(secenek = {}) {
  const harness = secenek.harness ?? 'opencode'
  const kok = secenek.kok ?? '.'
  const hedef = resolve(secenek.hedef ?? HARNESS_HEDEFLERI[harness]?.() ?? '')
  const mod = secenek.mod ?? 'junction'
  const seviye = secenek.seviye ?? 1
  const sonuc = { hedef, harness, mod, kurulan: [], atlanan: [], hookNotu: 'hook istenmedi' }
  if (!HARNESS_HEDEFLERI[harness]) {
    sonuc.hata = `bilinmeyen harness: ${harness}`
    return sonuc
  }
  const kaynakKok = resolve(kok)
  mkdirSync(hedef, { recursive: true })
  const indeks = indeksiKur(kok)
  const birimler = indeks.skilller.map((s) => ({
    id: s.id, kaynak: join(kaynakKok, s.id), dest: join(hedef, s.id), ozetId: s.id,
  }))
  birimler.push({ id: 'core', kaynak: join(kaynakKok, 'core'), dest: join(hedef, 'core'), ozetId: null })

  for (const b of birimler) {
    const isaretYolu = join(b.dest, KURULUM_ISARETI_ADI)
    if (varMi(b.dest)) {
      const st = lstatSync(b.dest)
      if (st.isSymbolicLink()) {
        let bagHedef = ''
        try {
          const okunan = readlinkSync(b.dest)
          bagHedef = isAbsolute(okunan) ? okunan : resolve(hedef, okunan)
        } catch { /* baglanti okunamazsa yabanci say */ }
        sonuc.atlanan.push({
          id: b.id,
          neden: bagHedef === b.kaynak ? 'junction zaten kurulu' : 'yabanci junction ezilmedi',
        })
        continue
      }
      if (!existsSync(isaretYolu)) {
        sonuc.atlanan.push({ id: b.id, neden: 'yabanci dizin ezilmedi' })
        continue
      }
      if (mod === 'copy') {
        // değişim anahtarı tüm birim ağacını kapsar; özdeş ağaç atlanır, değişen kopya kaynağa aynalanır
        kopyaBirimiIsle({ birim: b, kaynakKok, isaretYolu, sonuc })
        continue
      }
    }
    let kuruldu = false
    if (mod === 'junction' && !varMi(b.dest)) {
      try {
        symlinkSync(b.kaynak, b.dest, process.platform === 'win32' ? 'junction' : 'dir')
        kuruldu = true
      } catch { /* kopyaya dus */ }
    }
    if (!kuruldu) {
      cpSync(b.kaynak, b.dest, {
        recursive: true,
        filter: (k) => !k.replaceAll('\\', '/').endsWith('/sp-core.test.mjs'),
      })
      // junction basarisiz olup kopyaya dusulmusse de isaret yazilir; sonraki kosu kendi kopyasini yabanci sanmaz
      writeFileSync(isaretYolu, kaynakKok, 'utf8')
    }
    sonuc.kurulan.push(b.id)
  }

  if (secenek.hookMu) {
    const coreDest = join(hedef, 'core')
    if (seviye === 0) {
      sonuc.hookNotu = 'seviye 0: hook kurulmadi'
    } else if (harness === 'claude') {
      const komut = `node "${join(coreDest, 'sp-core.mjs')}" hook --harness claude --level ${seviye} --root "${hedef}"`
      sonuc.hookNotu = claudeHookKur({ ayarYolu: secenek.ayarYolu, komut })
    } else if (harness === 'opencode') {
      const pluginHedef = secenek.pluginHedef ?? join(homedir(), '.config', 'opencode', 'plugins')
      mkdirSync(pluginHedef, { recursive: true })
      const yedekleKopyala = (kaynak, dest) => {
        if (existsSync(dest)) {
          const eski = readFileSync(dest)
          const yeni = readFileSync(kaynak)
          if (!eski.equals(yeni)) writeFileSync(`${dest}.sp-core.bak`, eski)
        }
        cpSync(kaynak, dest)
      }
      yedekleKopyala(join(kaynakKok, 'core', 'sp-core.mjs'), join(pluginHedef, 'sp-core.mjs'))
      yedekleKopyala(join(kaynakKok, 'core', 'index.json'), join(pluginHedef, 'index.json'))
      const pluginMetin = readFileSync(join(kaynakKok, 'core', 'opencode', 'sp-core.plugin.mjs'), 'utf8')
        .replace(/^const SEVIYE = \d+/m, `const SEVIYE = ${seviye}`)
      const pluginDest = join(pluginHedef, 'sp-core.plugin.mjs')
      if (existsSync(pluginDest) && readFileSync(pluginDest, 'utf8') !== pluginMetin) {
        writeFileSync(`${pluginDest}.sp-core.bak`, readFileSync(pluginDest))
      }
      writeFileSync(pluginDest, pluginMetin, 'utf8')
      sonuc.hookNotu = `plugin kuruldu: ${pluginHedef} (seviye ${seviye})`
    } else if (harness === 'codex') {
      sonuc.hookNotu = `codex hook bicimi dogrulanmali; komut: node "${join(coreDest, 'sp-core.mjs')}" hook --harness codex --level ${seviye} --root "${hedef}"`
    } else if (harness === 'dsh') {
      sonuc.hookNotu = 'DSH hook desteklemiyor; core CLI kullanilir (README snippet)'
    }
  }
  return sonuc
}

// yol, kok dizininin kendisi ya da icindeyse dogru doner
function altindaMi(yol, kok) {
  const k = resolve(kok)
  const t = resolve(yol)
  return t === k || t.startsWith(k.endsWith(sep) ? k : k + sep)
}

export function kirikBaglantilariTemizle({ kok, hedef, indeks }) {
  if (!varMi(hedef)) return { kaldirilan: [] }
  const indeksteki = new Set((indeks?.skilller ?? []).map((s) => s.id))
  const kokKok = resolve(kok)
  const kaldirilan = []
  for (const giris of readdirSync(hedef, { withFileTypes: true })) {
    const ad = giris.name
    if (ad === 'core') continue
    const yol = join(hedef, ad)
    if (lstatSync(yol).isSymbolicLink()) {
      let bagHedef = ''
      try {
        bagHedef = resolve(hedef, readlinkSync(yol))
      } catch { continue } // baglanti okunamazsa yabanci sayilir
      if (!altindaMi(bagHedef, kokKok)) continue
      if (indeksteki.has(ad) && existsSync(bagHedef)) continue
      unlinkSync(yol)
      kaldirilan.push(ad)
      continue
    }
    const isaretYolu = join(yol, KURULUM_ISARETI_ADI)
    if (!existsSync(isaretYolu)) continue
    let isaretKoku = ''
    try {
      isaretKoku = readFileSync(isaretYolu, 'utf8').trim()
    } catch { continue } // isaret okunamazsa yabanci sayilir
    if (resolve(isaretKoku) !== kokKok) continue
    if (indeksteki.has(ad)) continue
    rmSync(yol, { recursive: true, force: true })
    kaldirilan.push(ad)
  }
  return { kaldirilan }
}

export const GIT_VARSAYILAN_ZAMAN_ASIMI_SN = 30
export const GIT_FETCH_ZAMAN_ASIMI_SN = 120
export const GIT_ORTAMI = { GIT_TERMINAL_PROMPT: '0', GCM_INTERACTIVE: 'never' }
export const UZAK_SUNUCU = 'github.com'
export const UZAK_DEPO = 'spgroupenerji/skills'
const DAMGA_BICIMI = /^v\d{12}$/
const VARSAYILAN_DAL = 'main'
const VARSAYILAN_ICERIK_DIZINI = 'sp-skills'
const UZAK_DAL_ONEKI = /^origin\//
// yerel değişiklik ve yabancı dizin iletilerinde en çok bu kadar girdi adı listelenir
const YEREL_DEGISIKLIK_LISTE_SINIRI = 5

// url'deki ://kullanici:bilgi@ bölümünü [MASKELI] yapar; kimlikli url sızıntısını engeller;
// acgozlu sinif yolu/sorguya gecmeden yetki bilgisindeki son @ e kadar maskeler
export function urlKullaniciBilgisiMaskele(metin) {
  return String(metin)
    .replace(/(:\/\/)[^/?#\s]*@/g, '$1[MASKELI]@')
    // scp biçiminde parola taşıyan kullanıcı:parola@sunucu:yol yetkisi maskelenir; tek başına kullanıcı adı (git@) gizli değil
    .replace(/([A-Za-z0-9._%+-]+):([^@\s:/]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+):(?=[^\s])/g, '[MASKELI]@$3:')
}

export function gitCalistir(kok, args, secenek = {}) {
  const { zamanAsimiSn = GIT_VARSAYILAN_ZAMAN_ASIMI_SN, ortam = process.env } = secenek
  const sonuc = spawnSync('git', args, {
    cwd: kok,
    env: { ...ortam, ...GIT_ORTAMI },
    encoding: 'utf8',
    timeout: zamanAsimiSn * 1000,
    windowsHide: true,
  })
  if (sonuc.error) {
    if (sonuc.error.code === 'ENOENT') throw hata('GIT-YOK', 'git bulunamadı; git kurulu ve PATH içinde olmalı')
    if (sonuc.error.code === 'ETIMEDOUT') throw hata('ZAMAN-ASIMI', `git zaman aşımına uğradı: git ${args.join(' ')}`)
    throw hata('GIT-HATASI', urlKullaniciBilgisiMaskele(sonuc.error.message))
  }
  if (sonuc.status !== 0) {
    const satirlar = String(sonuc.stderr ?? '').trim().split(/\r?\n/).filter(Boolean)
    throw hata('GIT-HATASI', urlKullaniciBilgisiMaskele(satirlar.at(-1) ?? `git başarısız (çıkış ${sonuc.status}): git ${args.join(' ')}`))
  }
  return sonuc.stdout
}

function depoYoluNormallestir(yol) {
  return yol.replace(/\.git$/i, '').replace(/\/+$/, '')
}

// yol ham haliyle birebir karsilastirilir; %2F kodlamasi ve .. normalizasyonu kabul edilmez
function depoYoluUyuyor(yol) {
  return depoYoluNormallestir(yol).replace(/^\//, '') === UZAK_DEPO
}

// semali adres: yalniz https/ssh + github.com + depo yolu; baska sema, port, sorgu ve .. reddedilir
function semaliOriginUygun(metin, sema) {
  let adres
  try {
    adres = new URL(metin)
  } catch {
    return false
  }
  // ssh gibi özel olmayan şemalarda URL sunucu adını küçültmez
  if (adres.hostname.toLowerCase() !== UZAK_SUNUCU || adres.search || adres.hash) return false
  // varsayılan port dışı port reddedilir
  if (adres.port && adres.port !== (sema === 'https' ? '443' : '22')) return false
  if (metin.includes('\\') || /\/\.\.(?:\/|$)/.test(metin)) return false
  return depoYoluUyuyor(adres.pathname)
}

// scp biçimi: git@github.com:yol; git sunucuyu ilk ":" ile ayırır, kullanıcı kısmında ":" ve "@" bulunamaz
function scpOriginUygun(metin) {
  const scp = metin.match(/^(?:[^:@/]+@)?([^:@/]+):(.+)$/)
  return Boolean(scp) && scp[1].toLowerCase() === UZAK_SUNUCU && depoYoluUyuyor(scp[2])
}

// origin kimligi: yalniz github.com/spgroupenerji/skills (https/ssh/scp) kabul edilir; baska her sey yabancidir
export function originDogrula(url) {
  const metin = String(url).trim()
  const semaEslesme = metin.match(/^([A-Za-z][A-Za-z0-9+.-]*):\/\//)
  const sema = semaEslesme?.[1].toLowerCase()
  const uygun = semaEslesme
    ? (sema === 'https' || sema === 'ssh') && semaliOriginUygun(metin, sema) // http/git: bütünlük doğrulaması yok
    : scpOriginUygun(metin)
  if (!uygun) {
    throw hata('YABANCI-DEPO', `origin beklenen depo değil; yalnız ${UZAK_SUNUCU}/${UZAK_DEPO} kabul edilir`)
  }
}

export function enYeniDamga(etiketler) {
  const gecerli = (etiketler ?? []).filter((t) => DAMGA_BICIMI.test(t)).sort()
  return gecerli.length ? gecerli[gecerli.length - 1] : null
}

export function gitIcerigiGetir({ kok, damga = null, ez = false, ortam = process.env, evDizini = homedir() } = {}) {
  // ilk git çağrısından önce kök varlığı denetlenir; eksik dizinin ENOENT'i git eksikliği sanılmaz
  if (!existsSync(kok) || !statSync(kok).isDirectory()) {
    throw hata('KAYNAK-UYUMSUZ', `kök dizin yok ya da dizin değil; önce klonlayın ya da --kaynak arsiv verin: ${kok}`)
  }
  // origin kimligi ham kayit uzerinden dogrulanir; get-url insteadOf ile yeniden yazildigi icin kullanilmaz
  originDogrula(gitCalistir(kok, ['config', '--get', 'remote.origin.url'], { ortam }))
  const profil = profilOku(evDizini)
  const onceki = profil.kok === resolve(kok) ? profil.damga : null
  gitCalistir(kok, ['fetch', '--tags', '--prune', '--force', 'origin'], { ortam, zamanAsimiSn: GIT_FETCH_ZAMAN_ASIMI_SN })
  damga ??= enYeniDamga(gitCalistir(kok, ['tag', '--list'], { ortam }).split(/\r?\n/).filter(Boolean))
  if (!damga) throw hata('DAMGA-YOK', `deposunda vYYYYMMDDHHMM damgası yok: ${kok}`)
  let commit
  try {
    commit = gitCalistir(kok, ['rev-parse', '--verify', `${damga}^{commit}`], { ortam }).trim()
  } catch {
    throw hata('DAMGA-YOK', `damga commit'e çözülmedi: ${damga}`)
  }
  const durumSatirlari = gitCalistir(kok, ['status', '--porcelain', '--untracked-files=all'], { ortam }).split(/\r?\n/).filter(Boolean)
  if (durumSatirlari.length && !ez) {
    const yollar = durumSatirlari.slice(0, YEREL_DEGISIKLIK_LISTE_SINIRI).map((s) => s.slice(3))
    throw hata('YEREL-DEGISIKLIK', `yerel değişiklik var; --ez gerekir: ${yollar.join(', ')}`)
  }
  // itilmemiş yerel commit varsa dal ucu eski etikete geri sürüklenmez; upstream yoksa denetim atlanır
  if (!ez) {
    let upstream = null
    try {
      upstream = gitCalistir(kok, ['rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'], { ortam }).trim()
    } catch { /* upstream yok: denetim yok */ }
    if (upstream) {
      const itilmemis = Number(gitCalistir(kok, ['rev-list', '--count', '@{u}..HEAD'], { ortam }).trim())
      if (itilmemis > 0) throw hata('YEREL-DEGISIKLIK', `${itilmemis} itilmemiş commit var; --ez gerekir`)
    }
  }
  const temizlenen = durumSatirlari.filter((s) => s.startsWith('?? ')).map((s) => s.slice(3))
  gitCalistir(kok, ['reset', '--hard', commit], { ortam })
  gitCalistir(kok, ['clean', '-fd'], { ortam })
  if (gitCalistir(kok, ['rev-parse', 'HEAD'], { ortam }).trim() !== commit
    || gitCalistir(kok, ['status', '--porcelain', '--untracked-files=all'], { ortam }).trim() !== '') {
    throw hata('GIT-HATASI', 'reset/clean sonrası ağaç doğrulanamadı')
  }
  let dal = VARSAYILAN_DAL
  try {
    dal = gitCalistir(kok, ['symbolic-ref', '--short', 'refs/remotes/origin/HEAD'], { ortam }).trim().replace(UZAK_DAL_ONEKI, '')
  } catch { /* origin/HEAD yoksa varsayilan dal varsayilir */ }
  let yayimlanmamis = null
  try {
    gitCalistir(kok, ['rev-parse', '--verify', `origin/${dal}`], { ortam })
    yayimlanmamis = Number(gitCalistir(kok, ['rev-list', '--count', `${commit}..origin/${dal}`], { ortam }).trim())
  } catch { /* origin/<dal> dogrulanamazsa karsilastirma olmaz; ozet dal=yok yazar */ dal = null }
  return { damga, onceki, commit, temizlenen, yayimlanmamis, dal }
}

export const ARSIV_TABANI = {
  api: 'https://api.github.com/repos/spgroupenerji/skills',
  arsiv: 'https://github.com/spgroupenerji/skills/archive/refs/tags',
}
export const INDIRME_ZAMAN_ASIMI_MS = 60000
export const INDIRME_EN_COK_BAYT = 64 * 1024 * 1024
export const API_ZAMAN_ASIMI_MS = 30000
export const API_SAYFA_BOYUTU = 100
export const KISA_COMMIT_UZUNLUK = 7
export const ISTEK_UST_BILGILERI = { 'User-Agent': 'sp-skills', Accept: 'application/vnd.github+json' }
// baglanti hatasinda ipucu uretmek icin taranacak proxy ortam degiskenleri
const PROXY_ORTAM_ANAHTARLARI = ['HTTPS_PROXY', 'https_proxy', 'HTTP_PROXY', 'http_proxy']

// git blob ozeti: "blob <bayt>\0" onekli icerigin sha1 i
export function blobSha1(icerik) {
  return createHash('sha1').update(`blob ${icerik.length}\0`).update(icerik).digest('hex')
}

// GitHub agac yanitini yol -> blob sha1 haritasina cevirir; kesilmis agac reddedilir,
// dizin girdileri (tree/040000) atlanir, simgebag ve altmodul gibi yabanci kipler reddedilir
export function agactanHarita(agac) {
  if (!agac || typeof agac !== 'object' || agac.truncated || !Array.isArray(agac.tree)) {
    throw hata('ARSIV-UYUMSUZ', 'ağaç yanıtı kesilmiş ya da bozuk')
  }
  const harita = new Map()
  for (const g of agac.tree) {
    // gerçek API yanıtı her dizin için bir girdi taşır; bunlar arşivde dosya olmadığından eşlenmez
    if (g?.type === 'tree' || g?.mode === '040000') continue
    if (g?.type !== 'blob' || (g.mode !== '100644' && g.mode !== '100755')) {
      throw hata('ARSIV-UYUMSUZ', `desteklenmeyen ağaç girişi: ${g?.path} (${g?.type}/${g?.mode})`)
    }
    harita.set(g.path, g.sha)
  }
  return harita
}

// ustar tamponunu kok oneksiz yol -> icerik haritasina cozer; guvensiz yol ve baglanti reddedilir
export function tarCoz(tampon) {
  const sonuc = new Map()
  let kokOneki = null
  let uzunAd = null
  let paxAdi = null
  let konum = 0
  while (konum + 512 <= tampon.length) {
    const baslik = tampon.subarray(konum, konum + 512)
    if (baslik.every((b) => b === 0)) break
    // ustar sağlama toplamı: 512 baytın alan boşluk (32) sayılarak alınan toplamı, saklanan sekizlik değere eşittir
    const saklanan = parseInt(baslik.subarray(148, 156).toString('utf8').replace(/[^0-7]/g, ''), 8)
    let hesap = 0
    for (let i = 0; i < 512; i++) hesap += i >= 148 && i < 156 ? 32 : baslik[i]
    if (!Number.isInteger(saklanan) || saklanan !== hesap) {
      throw hata('ARSIV-BOZUK', 'ustar başlık sağlama toplamı uyuşmuyor')
    }
    // boy alanı sıkı sekizliktir: bozuk/negatif/tasan boy ARSIV-BOZUK verir; aksi halde konum geri sarip dongu kilitlenir
    const boyMetni = baslik.subarray(124, 136).toString('utf8').replace(/[\0 ]+$/, '').trim()
    const boy = /^[0-7]+$/.test(boyMetni) ? parseInt(boyMetni, 8) : -1
    if (!Number.isSafeInteger(boy) || boy < 0 || konum + 512 + boy > tampon.length) {
      throw hata('ARSIV-BOZUK', 'ustar başlık boyu geçersiz')
    }
    const tip = String.fromCharCode(baslik[156])
    const veri = tampon.subarray(konum + 512, konum + 512 + boy)
    konum += 512 + Math.ceil(boy / 512) * 512
    if (tip === 'g') continue // pax global basligi atlanir
    if (tip === 'x') {
      paxAdi = veri.toString('utf8').match(/(?:^|\n)\d+ path=([^\n]+)/)?.[1] ?? null
      continue
    }
    if (tip === 'L') {
      uzunAd = veri.toString('utf8').replace(/\0+$/, '')
      continue
    }
    if (tip === '1' || tip === '2') throw hata('ARSIV-BOZUK', `bağlantı girişi reddedildi: tip ${tip}`)
    if (tip !== '0' && tip !== '\0' && tip !== '5') throw hata('ARSIV-BOZUK', `bilinmeyen tar girişi: tip ${tip}`)
    let ad = paxAdi ?? uzunAd
    paxAdi = null
    uzunAd = null
    if (!ad) {
      const adAlani = baslik.subarray(0, 100).toString('utf8').replace(/\0.*$/, '')
      // ustar onek alanı 100 karakteri asan adlari birlestirir
      const onekAlani = baslik.subarray(257, 262).toString('utf8') === 'ustar'
        ? baslik.subarray(345, 500).toString('utf8').replace(/\0.*$/, '')
        : ''
      ad = onekAlani ? `${onekAlani}/${adAlani}` : adAlani
    }
    // tüm ad birleşirildikten sonra denetlenir; mutlak ad kök önekine asla yedirilmez
    if (ad.startsWith('/') || /^[A-Za-z]:/.test(ad) || ad.includes('\\') || ad.includes('\0') || ad.split('/').includes('..')) {
      throw hata('ARSIV-BOZUK', `güvensiz tar yolu reddedildi: ${ad}`)
    }
    if (kokOneki === null) {
      const i = ad.indexOf('/')
      kokOneki = i >= 0 ? ad.slice(0, i + 1) : ''
    }
    if (!ad.startsWith(kokOneki)) throw hata('ARSIV-BOZUK', `kök öneki dışında tar girişi: ${ad}`)
    const goreceli = ad.slice(kokOneki.length)
    if (goreceli.startsWith('/') || goreceli.split('/').includes('..')) {
      throw hata('ARSIV-BOZUK', `güvensiz tar yolu reddedildi: ${ad}`)
    }
    if (goreceli && tip !== '5') sonuc.set(goreceli, Buffer.from(veri))
  }
  return sonuc
}

// gzipi enCokAcikBayt siniriyla acip tar i cozer; bomba ve bozuk arşiv dahil her hata ARSIV-BOZUK tur
export function arsivCoz(tampon, enCokAcikBayt = INDIRME_EN_COK_BAYT) {
  let ham
  try {
    ham = gunzipSync(tampon, { maxOutputLength: enCokAcikBayt })
  } catch {
    throw hata('ARSIV-BOZUK', 'arşiv gzip açılamadı')
  }
  return tarCoz(ham)
}

// sirali "yol\nsha1\n" birlesiminin sha256 si; harita sirasindan bagimsiz
export function agacOzetiHesapla(harita) {
  const satirlar = [...harita.entries()]
    .sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .map(([yol, sha]) => `${yol}\n${sha}\n`)
  return createHash('sha256').update(satirlar.join('')).digest('hex')
}

// dogrulama icin tum dosyalarin (nokta dosyalari dahil) yol -> blob ozeti haritasi
export function dizindenHarita(kok) {
  const harita = new Map()
  dizinGez(kok, (tam, yol) => harita.set(yol, blobSha1(readFileSync(tam))))
  return harita
}

// yanit akisini enCokBayt ust siniriyla okur; content-length ve akis asimi INDIRME-HATASI dir
async function akitVeSinirla(yanit, enCokBayt, adres) {
  const bildirilen = Number(yanit.headers.get('content-length') ?? 0)
  if (bildirilen > enCokBayt) throw hata('INDIRME-HATASI', `indirme ${bildirilen} baytla üst sınırı aştı: ${urlKullaniciBilgisiMaskele(adres)}`)
  const parcalar = []
  let toplam = 0
  try {
    for await (const parca of yanit.body) {
      toplam += parca.length
      if (toplam > enCokBayt) throw hata('INDIRME-HATASI', `indirme ${toplam} baytla üst sınırı aştı: ${urlKullaniciBilgisiMaskele(adres)}`)
      parcalar.push(Buffer.from(parca))
    }
  } catch (e) {
    if (e?.code === 'INDIRME-HATASI') throw e
    if (zamanAsimiMi(e)) throw hata('ZAMAN-ASIMI', `indirme zaman aşımına uğradı: ${urlKullaniciBilgisiMaskele(adres)}`)
    throw hata('INDIRME-HATASI', urlKullaniciBilgisiMaskele(`indirme akışı kesildi: ${adres} (${e.message})`))
  }
  return Buffer.concat(parcalar)
}

// baglanti hatasinda kurulu proxy degiskeni icin ipucu uretir; NODE_USE_ENV_PROXY=1 zaten etkinse ipucu gerekmez
export function proxyIpucu(ortam = process.env) {
  const kurulu = PROXY_ORTAM_ANAHTARLARI.some((a) => Boolean(ortam?.[a]))
  return kurulu && ortam?.NODE_USE_ENV_PROXY !== '1' ? ' (proxy bulundu; NODE_USE_ENV_PROXY=1 ile çalıştırmayı deneyin)' : ''
}

// ağ hatasının kendisi ya da nedeni zaman aşımı sinyali (TimeoutError/AbortError) taşıyor mu der
function zamanAsimiMi(e) {
  return [e, e?.cause].some((x) => x?.name === 'TimeoutError' || x?.name === 'AbortError')
}

// ag hatasini koduna cevirir: sinyal taskini zaman asimi, geri kalan baglanti hatasidir
function indirBaglantiHatasi(e, adres) {
  if (zamanAsimiMi(e)) {
    throw hata('ZAMAN-ASIMI', `indirme zaman aşımına uğradı: ${urlKullaniciBilgisiMaskele(adres)}`)
  }
  // neden iletisi de ham url tasiyabilir; maske tum iletiye uygulanir
  throw hata('INDIRME-HATASI', urlKullaniciBilgisiMaskele(`indirme başarısız: ${adres} (${e.cause?.message ?? e.message})${proxyIpucu()}`))
}

// arsivi zaman asimi, yonlendirme ve boyut sinirlariyla indirir
export async function indir(url, secenek = {}) {
  const { zamanAsimiMs = INDIRME_ZAMAN_ASIMI_MS, enCokBayt = INDIRME_EN_COK_BAYT, yonlendirme = 5 } = secenek
  let adres = String(url)
  for (let kalan = yonlendirme; ; kalan--) {
    let yanit
    try {
      yanit = await fetch(adres, { redirect: 'manual', headers: ISTEK_UST_BILGILERI, signal: AbortSignal.timeout(zamanAsimiMs) })
    } catch (e) {
      indirBaglantiHatasi(e, adres)
    }
    if (yanit.status >= 300 && yanit.status < 400) {
      const yer = yanit.headers.get('location')
      if (!yer || kalan <= 0) throw hata('INDIRME-HATASI', `indirme yönlendirme sınırını aştı: ${urlKullaniciBilgisiMaskele(adres)}`)
      adres = new URL(yer, adres).href
      continue
    }
    if (!yanit.ok) throw hata('INDIRME-HATASI', `sunucu ${yanit.status} döndü: ${urlKullaniciBilgisiMaskele(adres)}`)
    return akitVeSinirla(yanit, enCokBayt, adres)
  }
}

// GitHub API yanitini JSON dondurur; limit, zaman aşımı ve genel hata ayrı kodla raporlanır
export async function apiGetir(yol, taban, { zamanAsimiMs = API_ZAMAN_ASIMI_MS } = {}) {
  let yanit
  try {
    yanit = await fetch(`${taban.api}${yol}`, { headers: ISTEK_UST_BILGILERI, signal: AbortSignal.timeout(zamanAsimiMs) })
  } catch (e) {
    if (zamanAsimiMi(e)) {
      throw hata('ZAMAN-ASIMI', `GitHub API zaman aşımına uğradı: ${yol}`)
    }
    throw hata('API-HATASI', `GitHub API ulaşılamadı: ${yol} (${e.cause?.message ?? e.message})${proxyIpucu()}`)
  }
  if (yanit.status === 403 || yanit.status === 429) {
    throw hata('API-LIMIT', `GitHub API limiti aşıldı (${yanit.status}): ${yol}`)
  }
  if (!yanit.ok) {
    // 404 ayristirmasi cagri yerinde yapilsin diye durum kodu hataya eklenir
    const e = hata('API-HATASI', `GitHub API ${yanit.status} döndü: ${yol}`)
    e.durum = yanit.status
    throw e
  }
  try {
    return await yanit.json()
  } catch (e) {
    // gövde askıda kalırsa sinyal zaman aşımı verir; ayrıştırma hatası aynen raporlanır
    if (zamanAsimiMi(e)) throw hata('ZAMAN-ASIMI', `GitHub API zaman aşımına uğradı: ${yol}`)
    throw hata('API-HATASI', `GitHub API yanıtı ayrıştırılamadı: ${yol}`)
  }
}

// dogrulanmis asamayi kok e yerlestirir: kok un eski girdileri yedege, asama girdileri kok e tasinir;
// bir tasima kilitlenirse geri sarilir, geri sarma da kilitlenirse yedek ve asama yerinde birakilir
function icerigiYerDegistir(kok, asama, { temizleOzel = null, uyariCikti = null } = {}) {
  mkdirSync(kok, { recursive: true })
  const eski = `${kok}-eski-${process.pid}`
  mkdirSync(eski, { recursive: true })
  const engelHatasi = (engel) => hata('ICERIK-DEGISTIRILEMEDI', `içerik değiştirilemedi; engellenen yol: ${engel}; içeriği kullanan programı kapatın ve komutu yeniden çalıştırın`)
  const kalintiHatasi = (engel) => hata('ICERIK-DEGISTIRILEMEDI', `içerik değiştirilemedi ve geri sarma tamamlanamadı; engellenen yol: ${engel}; eski içerik ${eski} dizininde, doğrulanmış yeni içerik ${asama} dizininde duruyor; içeriği kullanan programı kapatın`)
  // adlari kaynaktan hedefe en iyi cabayla geri tasir; ilk kilitlenen yolu dondurur, kalani da dener
  const geriTasi = (kaynak, hedef, adlar) => {
    let engel = null
    for (const ad of adlar) {
      try { renameSync(join(kaynak, ad), join(hedef, ad)) } catch { engel ??= join(kaynak, ad) }
    }
    return engel
  }
  // varsayilan temizleyici rmSync hatalarini yol basina yakalar, silinemeyenleri dondurur
  const varsayilanTemizle = (dizinler) => {
    const silinemeyen = []
    for (const d of dizinler) {
      try { rmSync(d, { recursive: true, force: true }) } catch { silinemeyen.push(d) }
    }
    return silinemeyen
  }
  // temizlik en iyi cabadir: silinemeyen gecici dizin uyarilanir, islemin sonucunu degistirmez;
  // temizleOzel silinemeyen yollari dondurur, firlatirsa tum dizinler silinememis sayilir
  const temizle = () => {
    const dizinler = [eski, asama]
    let silinemeyen
    try { silinemeyen = temizleOzel ? temizleOzel(dizinler) : varsayilanTemizle(dizinler) } catch { silinemeyen = dizinler }
    for (const y of silinemeyen) uyariCikti?.(`UYARI: geçici dizin silinemedi, elle silinebilir: ${y}`)
    return silinemeyen
  }
  const eskiGirdiler = readdirSync(kok).sort()
  const yedeklenen = []
  let engel = null
  for (const ad of eskiGirdiler) {
    try { renameSync(join(kok, ad), join(eski, ad)); yedeklenen.push(ad) } catch { engel = join(kok, ad); break }
  }
  if (engel) {
    const geriEngel = geriTasi(eski, kok, yedeklenen)
    if (geriEngel) throw kalintiHatasi(geriEngel)
    temizle()
    throw engelHatasi(engel)
  }
  const kurulan = []
  for (const ad of readdirSync(asama).sort()) {
    try { renameSync(join(asama, ad), join(kok, ad)); kurulan.push(ad) } catch { engel = join(asama, ad); break }
  }
  if (engel) {
    const yeniEngel = geriTasi(kok, asama, kurulan)
    const eskiEngel = geriTasi(eski, kok, eskiGirdiler)
    if (yeniEngel || eskiEngel) throw kalintiHatasi(yeniEngel ?? eskiEngel)
    temizle()
    throw engelHatasi(engel)
  }
  const uyariYollari = temizle()
  return { temizlenen: eskiGirdiler, uyariYollari }
}

// gitsiz tasiyici: damgayi API den cozer, arsivi blob ozetleriyle dogrular, kok u yer degistirir
export async function arsivIcerigiGetir({ kok, damga = null, ez = false, taban = ARSIV_TABANI, evDizini = homedir(), temizleOzel = null, uyariCikti = (satir) => console.log(satir) } = {}) {
  if (existsSync(join(kok, '.git'))) {
    throw hata('KAYNAK-UYUMSUZ', 'hedef git klonu; arşiv kaynağı için ayrı dizin kullanın')
  }
  const profil = profilOku(evDizini)
  const onceki = profil.kok === resolve(kok) ? profil.damga : null
  // hiç senkronlanmamış kok boş olmayan bir dizinse yabancı içerik üzerine kurulamaz; ilk senkron --ez ister
  if (!ez && (profil.kok !== resolve(kok) || !profil.agacOzeti)) {
    const girdiler = existsSync(kok) ? readdirSync(kok).sort() : []
    if (girdiler.length) {
      throw hata('YEREL-DEGISIKLIK', `hedef dizin boş değil; --ez gerekir: ${girdiler.slice(0, YEREL_DEGISIKLIK_LISTE_SINIRI).join(', ')}`)
    }
  }
  let commit = null
  if (!damga) {
    const etiketler = await apiGetir(`/tags?per_page=${API_SAYFA_BOYUTU}`, taban)
    damga = enYeniDamga((Array.isArray(etiketler) ? etiketler : []).map((t) => t?.name))
    if (!damga) throw hata('DAMGA-YOK', 'uzak depoda geçerli vYYYYMMDDHHMM damgası yok')
    commit = etiketler.find((t) => t?.name === damga)?.commit?.sha ?? null
    if (!commit) throw hata('ARSIV-UYUMSUZ', `etiket yanıtında commit yok: ${damga}`)
  } else {
    let ref
    try {
      ref = await apiGetir(`/git/ref/tags/${damga}`, taban)
    } catch (e) {
      // damga referansındaki 404 damganın uzakta olmadığını gösterir; diğer API hataları aynen iletilir
      if (e?.code === 'API-HATASI' && e?.durum === 404) throw hata('DAMGA-YOK', `damga uzak depoda yok: ${damga}`)
      throw e
    }
    let sha = ref?.object?.sha
    let nesneTipi = ref?.object?.type
    // imzali etiket once tag nesnesine, oradan commit e cozulur
    if (nesneTipi === 'tag') {
      const etiketNesnesi = await apiGetir(`/git/tags/${sha}`, taban)
      sha = etiketNesnesi?.object?.sha
      nesneTipi = etiketNesnesi?.object?.type
    }
    if (nesneTipi !== 'commit' || typeof sha !== 'string' || !sha) {
      throw hata('ARSIV-UYUMSUZ', `damga commit'e çözülemedi: ${damga}`)
    }
    commit = sha
  }
  const beklenen = agactanHarita(await apiGetir(`/git/trees/${commit}?recursive=1`, taban))
  const mevcutOzet = existsSync(kok) ? agacOzetiHesapla(dizindenHarita(kok)) : null
  if (!ez && onceki && profil.agacOzeti && mevcutOzet !== null && mevcutOzet !== profil.agacOzeti) {
    throw hata('YEREL-DEGISIKLIK', `yerel değişiklik var; --ez gerekir: ${kok}`)
  }
  const tgz = await indir(`${taban.arsiv}/${damga}.tar.gz`)
  const cozulmus = arsivCoz(tgz)
  if (cozulmus.size !== beklenen.size) {
    throw hata('ARSIV-UYUMSUZ', `arşiv yolları ağaçla uyuşmuyor: arşiv=${cozulmus.size} ağaç=${beklenen.size}`)
  }
  for (const [yol, sha] of beklenen) {
    const icerik = cozulmus.get(yol)
    if (!icerik || blobSha1(icerik) !== sha) {
      throw hata('ARSIV-UYUMSUZ', `blob özeti uyuşmuyor: ${yol}`)
    }
  }
  const asama = `${kok}-yeni-${process.pid}`
  mkdirSync(asama, { recursive: true })
  try {
    for (const [yol, icerik] of cozulmus) {
      const hedefYol = join(asama, yol)
      mkdirSync(dirname(hedefYol), { recursive: true })
      writeFileSync(hedefYol, icerik)
    }
    if (agacOzetiHesapla(dizindenHarita(asama)) !== agacOzetiHesapla(beklenen)) {
      throw hata('ARSIV-UYUMSUZ', `aşama dizini doğrulanamadı: ${asama}`)
    }
  } catch (e) {
    // yer değişimi başlamadan düşen hata: doğrulanamayan aşama çöpe gider, eski içerik yerinde kalır
    rmSync(asama, { recursive: true, force: true })
    throw e
  }
  const yerDegisimi = icerigiYerDegistir(kok, asama, { temizleOzel, uyariCikti })
  profil.kok = resolve(kok)
  profil.kaynak = 'arsiv'
  profil.damga = damga
  profil.commit = commit
  profil.agacOzeti = agacOzetiHesapla(beklenen)
  profilYaz(profil, evDizini)
  return { damga, onceki, commit, agacOzeti: profil.agacOzeti, temizlenen: yerDegisimi.temizlenen, uyariYollari: yerDegisimi.uyariYollari }
}

// sync kilidi: evDizini/.sp-core/sync.lock; ya held ile doner ya SENKRON-SURUYOR firlatir, asla acik kalmaz
export function kilitAl(evDizini = homedir()) {
  const klasor = join(evDizini, '.sp-core')
  const yol = join(klasor, 'sync.lock')
  try {
    mkdirSync(klasor, { recursive: true })
  } catch (e) {
    // ~/.sp-core bir dosya olduğunda ham EEXIST/ENOTDIR yerine karar 1'in kodu verilir
    throw hata('PROFIL-YAZILAMADI', `eşzamanlama kilit klasörü oluşturulamadı: ${klasor} (${e.message})`)
  }
  const yazmayiDene = () => {
    try {
      writeFileSync(yol, String(process.pid), { flag: 'wx' })
      return true
    } catch (e) {
      if (e?.code === 'EEXIST') return false
      throw hata('PROFIL-YAZILAMADI', `eşzamanlama kilidi yazılamadı (~/.sp-core/sync.lock): ${yol} (${e.message})`)
    }
  }
  const bayatligiCoz = () => {
    // pid okunamıyorsa ya da ayrıştırılamıyorsa sahip canlı sayılır; kilit açık kalması ihtimali bırakılmaz
    let pid = 0
    let okunabildi = true
    try { pid = Number(readFileSync(yol, 'utf8').trim()) } catch { okunabildi = false }
    let canli = !okunabildi || !Number.isInteger(pid) || pid <= 0
    if (!canli) {
      try { process.kill(pid, 0); canli = true } catch (e) { canli = e?.code === 'EPERM' }
    }
    if (canli) throw hata('SENKRON-SURUYOR', `başka bir sync sürüyor (pid ${pid}): ${yol}`)
    try {
      rmSync(yol, { force: true })
    } catch (e) {
      throw hata('SENKRON-SURUYOR', `bayat kilit silinemedi: ${yol} (${e.message})`)
    }
  }
  if (!yazmayiDene()) {
    bayatligiCoz()
    // ikinci yazım da EEXIST ise yarışı başka bir süreç kazandı; bırakılan kilit sahibine aittir
    if (!yazmayiDene()) throw hata('SENKRON-SURUYOR', `kilit yeniden alınamadı, yarışı başka bir süreç kazandı: ${yol}`)
  }
  let birakildi = false
  return () => {
    if (birakildi) return
    birakildi = true
    rmSync(yol, { force: true })
  }
}

const SYNC_KULLANIM = 'kullanim: sync [--root <dir>] [--kaynak git|arsiv] [--surum vYYYYMMDDHHMM] [--ez] [--harness opencode|claude|codex|dsh] [--hook] [--level 0|1|2] [--mode junction|copy] [--dest <dir>]'

// sync seceneklerini okur ve dogrular; girdi denetimi kilit alinmadan ve hicbir seye dokunulmadan yapilir, gecersiz girdide null doner
function syncSecenekleriniOku(argv) {
  const kaynakHam = bayrakOku(argv, '--kaynak', undefined)
  if (kaynakHam !== undefined && kaynakHam !== 'git' && kaynakHam !== 'arsiv') return null
  const surumHam = bayrakOku(argv, '--surum', undefined)
  if (surumHam !== undefined && !DAMGA_BICIMI.test(surumHam)) return null
  const seviyeHam = bayrakOku(argv, '--level', null)
  if (seviyeHam !== null && (!/^\d+$/.test(seviyeHam) || Number(seviyeHam) > 2)) return null
  const harnessHam = bayrakOku(argv, '--harness', undefined)
  if (harnessHam !== undefined && !HARNESS_HEDEFLERI[harnessHam]) return null
  const modHam = bayrakOku(argv, '--mode', undefined)
  if (modHam !== undefined && modHam !== 'junction' && modHam !== 'copy') return null
  return {
    root: bayrakOku(argv, '--root', undefined),
    kaynak: kaynakHam,
    surum: surumHam,
    ez: argv.includes('--ez'),
    harness: harnessHam,
    hook: argv.includes('--hook'),
    seviye: seviyeHam !== null ? Number(seviyeHam) : undefined,
    mod: modHam,
    dest: bayrakOku(argv, '--dest', undefined),
  }
}

// sync orkestratoru: kilit -> icerik -> install yeniden yurutme -> temizlik -> doctor -> profil
export async function syncCalistir(secenek = {}) {
  const ev = secenek.evDizini ?? homedir()
  const cikti = secenek.cikti ?? ((satir) => console.log(satir))
  const hataCikti = secenek.hataCikti ?? ((satir) => console.error(satir))
  const birak = kilitAl(ev)
  try {
    const profilOnceki = profilOku(ev)
    const kokOnerilen = resolve(secenek.root ?? profilOnceki.kok ?? modulKoku())
    const kaynak = secenek.kaynak ?? profilOnceki.kaynak ?? (existsSync(join(kokOnerilen, '.git')) ? 'git' : 'arsiv')
    // acik kok ya da profil verilmemisse arsiv icerigi ev dizinine kurulur (npx onyuzleme)
    const kok = kaynak === 'arsiv' && !secenek.root && !profilOnceki.kok ? join(homedir(), VARSAYILAN_ICERIK_DIZINI) : kokOnerilen
    const ez = secenek.ez ?? false
    const ortam = secenek.ortam ?? process.env
    const hedefDamga = secenek.surum ?? null
    const icerik = kaynak === 'git'
      ? gitIcerigiGetir({ kok, damga: hedefDamga, ez, ortam, evDizini: ev })
      : await arsivIcerigiGetir({ kok, damga: hedefDamga, ez, taban: secenek.taban ?? ARSIV_TABANI, evDizini: ev, uyariCikti: cikti })
    cikti(`SENKRON kaynak=${kaynak} damga=${icerik.damga} onceki=${icerik.onceki ?? 'yok'} commit=${String(icerik.commit).slice(0, KISA_COMMIT_UZUNLUK)} dal=${icerik.dal ?? 'yok'}`)
    const profil = profilOku(ev)
    const profiller = profil.profiler.filter((p) => p?.harness)
    if (!profiller.length && !secenek.harness) {
      cikti('UYARI kurulum profili yok; kurulum atlandı')
    }
    const istenen = secenek.harness
      ? [{ harness: secenek.harness, hook: secenek.hook ?? false, seviye: secenek.seviye ?? 1, mod: secenek.mod ?? 'junction', hedef: secenek.dest }]
      : profiller
    // alt sureclerin profil ve hook yazimlari sync in ev dizinine gider
    const cocukOrtam = { ...ortam, USERPROFILE: ev, HOME: ev }
    const yurut = (args, kod, ileti) => {
      const r = spawnSync(process.execPath, [join(kok, 'core', 'sp-core.mjs'), ...args], { stdio: 'inherit', cwd: kok, env: cocukOrtam, windowsHide: true })
      if (r.status !== 0) throw hata(kod, `${ileti} (çıkış ${r.status ?? 'yok'})`)
    }
    let kurulan = 0
    for (const p of istenen) {
      const args = ['install', '--root', kok, '--harness', p.harness]
      if (p.hook) args.push('--hook')
      args.push('--level', String(p.seviye ?? 1))
      if (p.mod) args.push('--mode', p.mod)
      if (p.hedef) args.push('--dest', p.hedef)
      yurut(args, 'KURULUM', `install alt süreci başarısız: ${p.harness}`)
      kurulan++
    }
    let kaldirilan = 0
    if (istenen.length) {
      const indeks = indeksiKur(kok)
      for (const p of istenen) {
        const hedefDizin = p.hedef ?? HARNESS_HEDEFLERI[p.harness]?.() ?? ''
        kaldirilan += kirikBaglantilariTemizle({ kok, hedef: hedefDizin, indeks }).kaldirilan.length
      }
    }
    // kurulan/atlanan kurulum alt sürecinin kendi satırında akar; özet yalnız sync in kendi sayılarını taşır
    cikti(`kaldirilan=${kaldirilan} temizlenen=${icerik.temizlenen?.length ?? 0}`)
    if (icerik.yayimlanmamis > 0) cikti(`UYARI ${icerik.yayimlanmamis} yayımlanmamış commit var`)
    yurut(['doctor', '--root', kok], 'DOGRULAMA', 'doctor alt süreci başarısız')
    // son profil okumasi install alt sureclerinin yazdiklarini de kapsar
    const profilSon = profilOku(ev)
    profilSon.kaynak = kaynak
    profilSon.kok = resolve(kok)
    profilSon.damga = icerik.damga
    profilSon.commit = icerik.commit
    // git tasiyicisi agaci kendi basligiyle dogrular; agacOzeti arsiv dogrulamasina aittir
    profilSon.agacOzeti = icerik.agacOzeti ?? null
    try {
      profilYaz(profilSon, ev)
    } catch (e) {
      hataCikti(`HATA ${e.code ?? 'hata'}: ${e.message}`)
      return 1
    }
    cikti('dogrulama=tamam')
    if (kurulan > 0 && resolve(modulKoku()) !== resolve(kok)) {
      cikti(`Kurulum tamamlandı; küresel komut için: cd "${kok}" && npm link`)
    }
    return 0
  } finally {
    birak()
  }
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
      if (kanonikSirala(kayit) !== kanonikSirala(indeks)) {
        hatalar.push({ kod: 'indeks-bayat', ileti: 'index.json uretilenden farkli; build kos' })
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
    if (!s.ad || !s.ad.trim()) {
      hatalar.push({ kod: 'kimlik-yok', skill: s.id, ileti: 'bos name' })
    } else if (s.ad !== s.id) {
      hatalar.push({ kod: 'kimlik-uyumsuz', skill: s.id, ileti: `name '${s.ad}' != dizin '${s.id}'` })
    }
    if (!s.aciklama || !s.aciklama.trim()) {
      hatalar.push({ kod: 'aciklama-yok', skill: s.id, ileti: 'bos description' })
    }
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
    const govde = govdeAyir(ham)
    const raporlananRef = new Set()
    for (const lm of govde.matchAll(/\]\(([^)\s]+)\)/g)) {
      const hedef = lm[1]
      if (/^(https?:|mailto:|#)/.test(hedef)) continue
      const temiz = hedef.split('#')[0]
      if (!temiz.endsWith('.md')) continue
      if (raporlananRef.has(temiz)) continue
      if (!existsSync(join(kok, s.id, temiz))) {
        hatalar.push({ kod: 'referans-yok', skill: s.id, ileti: `baglanti yok: ${temiz}` })
        raporlananRef.add(temiz)
      }
    }
    for (const rm of govde.matchAll(/references\/[\p{L}\p{N}_.\/-]+\.md/gu)) {
      const mention = rm[0]
      if (raporlananRef.has(mention)) continue
      if (!/^references\/[^/]+\.md$/.test(mention)) {
        hatalar.push({ kod: 'referans-derinlik', skill: s.id, ileti: `tek seviye disi referans: ${mention}` })
        raporlananRef.add(mention)
      } else if (!existsSync(join(kok, s.id, mention))) {
        hatalar.push({ kod: 'referans-yok', skill: s.id, ileti: `baglanti yok: ${mention}` })
        raporlananRef.add(mention)
      }
    }
  }
  for (const id of katalog.keys()) {
    if (!gorulen.has(id) && !toplama.hatalar.some((h) => h.id === id)) {
      hatalar.push({ kod: 'damga-uyumsuz', skill: id, ileti: 'katalogda var, skill dizini yok' })
    }
  }

  const skillIdleri = new Set(indeks.skilller.map((s) => s.id))
  const kenarlar = new Map()
  for (const s of indeks.skilller) {
    if (s.composes.length > 8) {
      hatalar.push({ kod: 'meta-kenar', skill: s.id, ileti: `composes ${s.composes.length} kenar > 8` })
    }
    kenarlar.set(s.id, s.composes.map((c) => c.skill))
    for (const c of s.composes) {
      if (!skillIdleri.has(c.skill)) {
        hatalar.push({ kod: 'meta-hedef-yok', skill: s.id, ileti: `bilinmeyen hedef: ${c.skill}` })
      }
    }
  }
  const renk = new Map()
  let donguVar = false
  const ziyaret = (id) => {
    renk.set(id, 1)
    for (const komsu of kenarlar.get(id) ?? []) {
      if (!kenarlar.has(komsu)) continue
      const r = renk.get(komsu) ?? 0
      if (r === 1) { donguVar = true; return }
      if (r === 0) { ziyaret(komsu); if (donguVar) return }
    }
    renk.set(id, 2)
  }
  for (const id of kenarlar.keys()) {
    if ((renk.get(id) ?? 0) === 0) ziyaret(id)
    if (donguVar) break
  }
  if (donguVar) hatalar.push({ kod: 'meta-dongu', ileti: 'composes dongusu var' })
  return { hatalar, uyarilar, baslangicTokenToplam: toplam }
}

function bayrakOku(argv, ad, varsayilan) {
  const i = argv.indexOf(ad)
  return i >= 0 && argv[i + 1] ? argv[i + 1] : varsayilan
}

export function modulKoku(modulUrl = import.meta.url) {
  // modul URLsinin bir ust dizini (core/ ustu) depo kokudur; normalize edilir
  return resolve(fileURLToPath(new URL('..', modulUrl)))
}

export function anaGirisMi(argv1 = process.argv[1], modulUrl = import.meta.url) {
  // junction uzerinden calistirmada argv[1] gercek yola cozulerek karsilastirilir
  if (!argv1) return false
  try {
    return modulUrl === pathToFileURL(realpathSync(argv1)).href
  } catch {
    return false
  }
}

async function anaCalistir(argv) {
  const komut = argv[0]
  const kok = bayrakOku(argv, '--root', modulKoku())
  if (komut === 'build') {
    try {
      const r = indeksiYaz(kok)
      console.log(`${r.yol} ozet=${r.ozet}`)
      return 0
    } catch (e) {
      console.error(`HATA ${e.code ?? 'hata'}: ${e.message}`)
      return 1
    }
  }
  if (komut === 'resolve') {
    const metin = bayrakOku(argv, '--text', null)
    if (!metin) {
      console.error('kullanim: resolve --text "<mesaj>" [--json] [--max N] [--level 0|1|2] [--explain <id>]')
      return 2
    }
    let indeks
    try {
      indeks = JSON.parse(readFileSync(join(kok, 'core', 'index.json'), 'utf8'))
    } catch {
      try {
        indeks = indeksiKur(kok)
      } catch (e) {
        console.error(`HATA ${e.code ?? 'hata'}: ${e.message}`)
        return 1
      }
    }
    const acikla = bayrakOku(argv, '--explain', null)
    if (acikla) {
      const skill = indeks.skilller.find((s) => s.id === acikla)
      if (!skill) { console.error(`skill bulunamadi: ${acikla}`); return 2 }
      const skor = skoruHesapla(skill, turkceKatla(metin))
      if (argv.includes('--json')) console.log(JSON.stringify({ skill: acikla, ...skor }, null, 2))
      else console.log(`${acikla} puan=${skor.puan} elendi=${skor.elendi} bypass=${skor.bypass} gerekceler=${skor.gerekceler.join(', ')}`)
      return 0
    }
    const enCok = Number(bayrakOku(argv, '--max', '5')) || 5
    const seviyeHam = bayrakOku(argv, '--level', '1')
    const seviye = /^\d+$/.test(String(seviyeHam)) ? Number(seviyeHam) : 1
    const sonuc = yetenekCoz(indeks, metin, { enCok, seviye })
    if (argv.includes('--json')) {
      console.log(JSON.stringify(sonuc, null, 2))
    } else {
      for (const o of sonuc.oneri) console.log(`- ${o.id} puan=${o.puan} ${o.gerekceler.join(', ')}`)
      if (sonuc.blok) console.log(sonuc.blok)
      if (!sonuc.oneri.length) console.log('(oneri yok)')
    }
    return 0
  }
  if (komut === 'hook') {
    try {
      const zarf = bayrakOku(argv, '--harness', 'generic')
      const seviyeHam = bayrakOku(argv, '--level', '1')
      const seviye = /^\d+$/.test(String(seviyeHam)) ? Number(seviyeHam) : 1
      const girdi = hookGirdisiOku(readFileSync(0, 'utf8'))
      if (!girdi) return 0
      const kokKullan = bayrakOku(argv, '--root', null) ?? girdi.cwd ?? '.'
      let indeks
      try {
        indeks = JSON.parse(readFileSync(join(kokKullan, 'core', 'index.json'), 'utf8'))
      } catch {
        indeks = indeksiKur(kokKullan)
      }
      const goruldu = girdi.oturumId ? gorulduOku(girdi.oturumId) : new Set()
      const sonuc = yetenekCoz(indeks, girdi.metin, { seviye, goruldu })
      if (girdi.oturumId) {
        gorulduYaz(girdi.oturumId, [...goruldu, ...sonuc.oneri.map((o) => o.id)])
      }
      const cikti = hookCiktisiUret(zarf, sonuc)
      if (cikti) console.log(cikti)
      return 0
    } catch {
      return 0 // fail-open: hook hatasi oturumu bozamaz
    }
  }
  if (komut === 'bench') {
    let vakalar
    try {
      vakalar = JSON.parse(readFileSync(join(kok, 'core', 'bench', 'cases.json'), 'utf8'))
    } catch (e) {
      console.error(`cases.json okunamadi: ${e.message}`)
      return 2
    }
    let indeks
    try {
      indeks = indeksiKur(kok) // bayat indeksi olcmemek icin her zaman taze insa
    } catch (e) {
      console.error(`HATA ${e.code ?? 'hata'}: ${e.message}`)
      return 1
    }
    const olc = (kumesi) => {
      const liste = vakalar.filter((v) => v.kumesi === kumesi)
      const cozucuMap = {}
      const tabanMap = {}
      for (const v of liste) {
        cozucuMap[v.id] = yetenekCoz(indeks, v.text, { seviye: 2 })
        tabanMap[v.id] = tabanCizgiCoz(indeks, v.text)
      }
      return { cozucu: metrikleriHesapla(liste, cozucuMap), taban: metrikleriHesapla(liste, tabanMap) }
    }
    const dev = olc('dev')
    const held = olc('heldout')
    const bicim = (ad, m) => `${ad}: n=${m.n} dogru5=%${m.dogru5Yuzde} yanlis=%${m.yanlisTetikYuzde}`
    console.log(bicim('dev', dev.cozucu))
    console.log(bicim('heldout', held.cozucu))
    console.log(bicim('taban(dev)', dev.taban))
    console.log(bicim('taban(heldout)', held.taban))
    const hukum = kapiKarariVer(held.cozucu, held.taban)
    console.log(`KAPI seviye=${hukum.seviye} neden=${hukum.neden}`)
    return argv.includes('--gate') && hukum.seviye === 0 ? 1 : 0
  }
  if (komut === 'install') {
    const harness = bayrakOku(argv, '--harness', null)
    const mod = bayrakOku(argv, '--mode', 'junction')
    // tasarım §11.15: mod yalnız junction|copy olabilir, aksi kullanım hatasıdır
    if (!harness || !HARNESS_HEDEFLERI[harness] || (mod !== 'junction' && mod !== 'copy')) {
      console.error('kullanim: install --harness opencode|claude|codex|dsh [--dest <dir>] [--mode junction|copy] [--hook] [--level 0|1|2]')
      return 2
    }
    const seviyeHam = bayrakOku(argv, '--level', '1')
    const seviye = /^\d+$/.test(String(seviyeHam)) ? Number(seviyeHam) : 1
    const hookIstenildi = argv.includes('--hook')
    const sonuc = kurCalistir({
      harness,
      kok,
      hedef: bayrakOku(argv, '--dest', undefined),
      mod,
      hookMu: hookIstenildi,
      seviye,
    })
    console.log(`hedef=${sonuc.hedef} harness=${harness} mod=${sonuc.mod}`)
    console.log(`kurulan=${sonuc.kurulan.length} atlanan=${sonuc.atlanan.length}`)
    for (const a of sonuc.atlanan) console.log(`ATLANDI ${a.id}: ${a.neden}`)
    console.log(`hook: ${sonuc.hookNotu}`)
    kurProfiliniGuncelle({ harness, kok, hedef: sonuc.hedef, mod: sonuc.mod, hookMu: hookIstenildi, seviye })
    return 0
  }
  if (komut === 'sync') {
    const secenek = syncSecenekleriniOku(argv)
    if (!secenek) { console.error(SYNC_KULLANIM); return 2 }
    try {
      return await syncCalistir({ ...secenek, ortam: process.env })
    } catch (e) {
      console.error(`HATA ${e.code ?? 'hata'}: ${e.message}`)
      return 1
    }
  }
  if (komut === 'doctor') {
    const r = doctorCalistir(kok)
    for (const h of r.hatalar) console.log(`HATA ${h.kod} ${h.skill ?? ''}: ${h.ileti}`)
    for (const u of r.uyarilar) console.log(`UYARI ${u.kod} ${u.skill ?? ''}: ${u.ileti}`)
    console.log(`OZET baslangic-token-toplam=${r.baslangicTokenToplam} hata=${r.hatalar.length} uyari=${r.uyarilar.length}`)
    return r.hatalar.length ? 1 : 0
  }
  console.error('kullanim: build|doctor|resolve|bench|hook|install|sync [--root <dir>]')
  return 2
}

if (anaGirisMi()) { anaCalistir(process.argv.slice(2)).then((kod) => { process.exitCode = kod }, (e) => { console.error(`HATA ${e.code ?? 'hata'}: ${e.message}`); process.exitCode = 1 }) }
