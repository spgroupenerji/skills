// sp-core OpenCode plugin adapteru: V2 context hook'uyla pointer blok ekler,
// V1'de experimental.chat.system.transform'a duser. Her hatada fail-open (noop).
import { existsSync, readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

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

async function cekirdegiYukle(evDizini = homedir()) {
  // çekirdek ve düzey kurulum profilinden okunur: kok içerik kökünü, opencode kaydı düzeyi taşır; profil ya da çekirdek yoksa yüklenmez
  let kok
  try { kok = JSON.parse(readFileSync(join(evDizini, '.sp-core', 'kurulum.json'), 'utf8'))?.kok } catch { return null }
  if (typeof kok !== 'string' || !kok) return null
  const modulYolu = join(kok, 'core', 'sp-core.mjs')
  if (!existsSync(modulYolu)) return null
  const modul = await import(pathToFileURL(modulYolu).href)
  let indeks = null
  try { indeks = JSON.parse(readFileSync(join(kok, 'core', 'index.json'), 'utf8')) } catch { /* dizin yoksa taze üretilir */ }
  if (!indeks?.skilller?.length) {
    try { indeks = modul.indeksiKur(kok) } catch { /* üretilemezse boş dizinle sürer */ }
  }
  return { modul, indeks: indeks ?? { skilller: [] }, evDizini }
}

export default async function SpCorePlugin(ctx, { evDizini } = {}) {
  try {
    const yuk = await cekirdegiYukle(evDizini)
    // profil ya da çekirdek yoksa OpenCode olduğu gibi çalışır; nedeni tek satırla söylenir
    if (!yuk) {
      console.error('UYARI sp-core: kurulum profili ya da çekirdeği bulunamadı; sp-skills install --harness opencode --hook çalıştırın')
      return {}
    }
    const durum = oturumDurumuYarat()
    // düzey opencode kurulum kaydından okunur; kayıt yoksa 1
    const seviye = yuk.modul.profilOku(yuk.evDizini).profiler.find((p) => p?.harness === 'opencode')?.seviye ?? 1
    const coz = (metin, goruldu) => yuk.modul.yetenekCoz(yuk.indeks, metin, { seviye, goruldu })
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
