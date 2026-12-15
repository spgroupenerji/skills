// sp-core OpenCode plugin adapteru: V2 context hook'uyla pointer blok ekler,
// V1'de experimental.chat.system.transform'a duser. Her hatada fail-open (noop).
import { existsSync, readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const SEVIYE = 1

export function oturumDurumuYarat() {
  return new Map()
}

function sonKullaniciMetni(olay) {
  const mesajlar = olay?.messages ?? []
  for (let i = mesajlar.length - 1; i >= 0; i--) {
    const m = mesajlar[i]
    if (m?.role !== 'user') continue
    const icerik = m.content ?? m.text ?? ''
    if (typeof icerik === 'string' && icerik.trim()) return icerik
    if (Array.isArray(icerik)) {
      const t = icerik.map((p) => (typeof p === 'string' ? p : (p?.text ?? ''))).filter(Boolean).join(' ')
      if (t.trim()) return t
    }
  }
  return null
}

export function baglamOlayiniIsle(olay, durum, cozFn) {
  const metin = sonKullaniciMetni(olay)
  if (!metin) return null
  const anahtar = String(olay?.sessionID ?? olay?.sessionId ?? olay?.session_id ?? 'varsayilan')
  const goruldu = durum.get(anahtar) ?? new Set()
  let sonuc
  try { sonuc = cozFn(metin, goruldu) } catch { return null }
  if (!sonuc?.blok) return null
  durum.set(anahtar, new Set([...goruldu, ...(sonuc.oneri ?? []).map((o) => o.id)]))
  return sonuc.blok
}

function sistemeEkle(sistem, blok) {
  if (!Array.isArray(sistem)) return
  if (typeof sistem[0] === 'string') sistem.push(blok)
  else sistem.push({ type: 'text', text: blok })
}

async function cekirdegiYukle() {
  const dizin = fileURLToPath(new URL('.', import.meta.url))
  const adayModuller = [
    join(dizin, 'sp-core.mjs'),
    join(dizin, '..', 'sp-core.mjs'),
    join(homedir(), '.sp-core', 'sp-core.mjs'),
  ]
  let modul = null
  for (const yol of adayModuller) {
    if (existsSync(yol)) {
      modul = await import(pathToFileURL(yol).href)
      break
    }
  }
  if (!modul) return null
  const adayIndeksler = [
    join(dizin, 'index.json'),
    join(dizin, '..', 'index.json'),
    join(homedir(), '.sp-core', 'index.json'),
  ]
  let indeks = null
  for (const yol of adayIndeksler) {
    try { indeks = JSON.parse(readFileSync(yol, 'utf8')); break } catch { /* siradaki aday */ }
  }
  if (!indeks) {
    for (const kok of [join(dizin, '..'), dizin]) {
      try {
        const deneme = modul.indeksiKur(kok)
        if (deneme?.skilller?.length) { indeks = deneme; break }
      } catch { /* siradaki aday */ }
    }
  }
  return { modul, indeks: indeks ?? { skilller: [] } }
}

export default async function SpCorePlugin(ctx) {
  try {
    const yuk = await cekirdegiYukle()
    if (!yuk) return {}
    const durum = oturumDurumuYarat()
    const coz = (metin, goruldu) => yuk.modul.yetenekCoz(yuk.indeks, metin, { seviye: SEVIYE, goruldu })
    if (typeof ctx?.session?.hook === 'function') {
      await ctx.session.hook('context', (olay) => {
        try {
          const blok = baglamOlayiniIsle(olay, durum, coz)
          if (blok) sistemeEkle(olay?.system, blok)
        } catch { /* fail-open */ }
      })
      return {}
    }
    return {
      'experimental.chat.system.transform': async (girdi, cikti) => {
        try {
          const blok = baglamOlayiniIsle(
            { messages: girdi?.messages ?? [], sessionID: girdi?.sessionID },
            durum,
            coz,
          )
          if (blok) sistemeEkle(cikti?.system, blok)
        } catch { /* fail-open */ }
      },
    }
  } catch {
    return {} // fail-open: plugin yuklenemezse OpenCode eskisi gibi calisir
  }
}
