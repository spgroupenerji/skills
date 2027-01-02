#!/usr/bin/env node
// Repo web yayini ve llms paketi ureteci: README, SECURITY, yetenekler ve
// referanslardan llms.txt, llms-full.txt ve GitHub Pages statik ciktisini uretir.
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync, readdirSync } from 'node:fs'
import { join, dirname, resolve, basename } from 'node:path'
import { homedir } from 'node:os'
import { fileURLToPath } from 'node:url'
import { indeksiKur } from '../core/sp-core.mjs'

const KOK = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const DEPO_URL = 'https://github.com/spgroupenerji/skills'
const HAM_KOK = 'https://raw.githubusercontent.com/spgroupenerji/skills/main'
const API_AGAC = 'https://api.github.com/repos/spgroupenerji/skills/git/trees/main?recursive=1'
const PAGES_KOK = 'https://spgroupenerji.github.io/skills'
const SITE_ISARETI = '.skills-site'
const AYIRAC = '='.repeat(80)

export const SABIT_BELGELER = [
  { yol: 'README.md', aciklama: 'Depo girişi: yetenek kataloğu, kurulum, kullanım, lisans ve sorumluluk reddi' },
  { yol: 'SECURITY.md', aciklama: 'Güvenlik politikası: kapsam, bildirim yolları ve desteklenen sürümler' },
  { yol: 'core/bench/README.md', aciklama: 'Çözümleyici bench ölçümü: yöntem ve sonuçlar' },
]

const lf = (metin) => metin.replace(/\r\n/g, '\n')
const dosyaOku = (yol, kok = KOK) => lf(readFileSync(join(kok, yol), 'utf8'))

function htmlKacis(metin) {
  return String(metin).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

// Sabit belgeler, yetenek tanimlari ve referanslardan yayinlanacak dosya listesini kurar.
function belgeleriTopla(indeks) {
  const belgeler = SABIT_BELGELER.map((b) => ({ ...b }))
  const referanslar = []
  for (const s of indeks.skilller) {
    belgeler.push({ yol: s.yol, aciklama: `${s.id} beceri tanımı (${s.surum})` })
    for (const r of s.referanslar) {
      if (!r.yol.endsWith('.md')) continue
      referanslar.push({ yol: `${s.id}/${r.yol}`, aciklama: `${s.id} referans dosyası: ${basename(r.yol)}` })
    }
  }
  return { belgeler, referanslar }
}

export function icerikleriUret(kok = KOK) {
  const indeks = indeksiKur(kok)
  const { belgeler, referanslar } = belgeleriTopla(indeks)
  const tumBelgeler = [...belgeler, ...referanslar]
  const llmsSatirlar = [
    '# spgroupenerji/skills',
    '',
    '> SP GROUP ajan yetenek kütüphanesi: her yetenek kendi dizininde `SKILL.md` tanımıyla yaşar; sıfır bağımlılıklı `sp-core` çekirdeği dizin üretimi, çözümleme, doğrulama ve senkron sağlar.',
    '',
    '## Doğrudan Erişim',
    '',
    '- [llms-full.txt (ham)](' + HAM_KOK + '/llms-full.txt): Tüm belgelerin, yetenek tanımlarının ve referansların tek dosyada birleştirilmiş tam metni',
    '- [llms-full.txt (Pages)](' + PAGES_KOK + '/llms-full.txt): GitHub Pages üzerindeki aynı birleşik paket',
    '- [GitHub Ağaç API](' + API_AGAC + '): Repodaki tüm dosya yollarının güncel JSON listesi',
    '- Depo: ' + DEPO_URL + ' · Ham kök: ' + HAM_KOK,
    '',
    '## Yetenekler',
    '',
    ...indeks.skilller.map((s) => '- [`' + s.yol + '`](' + HAM_KOK + '/' + s.yol + ') (' + s.surum + '): ' + s.aciklama),
    '',
    '## Belgeler',
    '',
    ...belgeler.filter((b) => !b.yol.endsWith('/SKILL.md')).map((b) => '- [' + b.yol + '](' + HAM_KOK + '/' + b.yol + '): ' + b.aciklama),
    '',
    '## Kurulum (kısa)',
    '',
    '- Depo kökünde: `node core/sp-core.mjs install --harness <opencode|claude|codex|dsh>` (isteğe bağlı `--hook`)',
    '- Günlük senkron: `sp-skills sync`',
    ''
  ]

  const paketParcalari = [
    '# spgroupenerji/skills — Tam Yetenek Paketi (llms-full.txt)',
    '',
    'Kaynak Repo: ' + DEPO_URL,
    'Ham Kök: ' + HAM_KOK,
    'Sürümler: ' + indeks.skilller.map((s) => s.id + '=' + s.surum).join(' | '),
    'İlke: Her yetenek kendi SKILL.md dosyasında tanımlanır; core/sp-core.mjs sıfır bağımlılıklı çekirdektir. Kurulum plan → onay → uygula akışıyla yapılır.',
    ''
  ]
  for (const d of tumBelgeler) {
    paketParcalari.push(AYIRAC, 'DOSYA: ' + d.yol, 'RAW: ' + HAM_KOK + '/' + d.yol, AYIRAC, dosyaOku(d.yol, kok).replace(/\n+$/, ''), '')
  }
  return { llmsTxt: llmsSatirlar.join('\n'), llmsFullTxt: paketParcalari.join('\n') }
}

function siteHtmlUret(kok = KOK) {
  const indeks = indeksiKur(kok)
  const { referanslar } = belgeleriTopla(indeks)
  const sabitler = SABIT_BELGELER.filter((b) => existsSync(join(kok, b.yol)))
  const satir = (dizi) => dizi.map((d) =>
    '        <tr><td><code>' + htmlKacis(d.yol) + '</code></td><td>' + htmlKacis(d.aciklama) + '</td><td><a href="./' + htmlKacis(d.yol) + '">Pages</a> · <a href="' + HAM_KOK + '/' + htmlKacis(d.yol) + '">Raw</a></td></tr>'
  ).join('\n')
  const skillSatirlari = indeks.skilller.map((s) =>
    '        <tr><td><a href="./' + htmlKacis(s.yol) + '"><code>' + htmlKacis(s.id) + '</code></a></td><td><code>' + htmlKacis(s.surum) + '</code></td><td>' + htmlKacis(s.aciklama) + '</td><td><a href="./' + htmlKacis(s.yol) + '">Pages</a> · <a href="' + HAM_KOK + '/' + htmlKacis(s.yol) + '">Raw</a></td></tr>'
  ).join('\n')

  return [
    '<!doctype html>',
    '<html lang="tr">',
    '<head>',
    '  <meta charset="utf-8">',
    '  <meta name="viewport" content="width=device-width, initial-scale=1">',
    '  <title>SP GROUP Skill Kütüphanesi (sp-skills)</title>',
    '  <meta name="description" content="SP GROUP ajan yetenek kütüphanesi: yetenek kataloğu, kurulum, llms.txt ve llms-full.txt erişim kapısı.">',
    '  <style>',
    '    :root { color-scheme: light dark; font-family: system-ui, -apple-system, sans-serif; line-height: 1.55; }',
    '    body { max-width: 1040px; margin: 2rem auto; padding: 0 1rem; }',
    '    pre, code { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.92em; }',
    '    pre { padding: 1rem; overflow-x: auto; border: 1px solid #8884; border-radius: 6px; }',
    '    table { width: 100%; border-collapse: collapse; margin: 1rem 0; }',
    '    th, td { text-align: left; padding: 0.5rem; border-bottom: 1px solid #8884; vertical-align: top; }',
    '    .kart { padding: 1rem; border: 1px solid #8884; border-radius: 6px; margin: 1rem 0; }',
    '    footer { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #8884; font-size: 0.9em; }',
    '  </style>',
    '</head>',
    '<body>',
    '  <h1>SP GROUP Skill Kütüphanesi (<code>sp-skills</code>)</h1>',
    '  <p>SP GROUP projelerinde kullanılan ajan yeteneklerinin tek deposu. <strong>' + indeks.skilller.length + '</strong> yetenek; her biri kendi <code>SKILL.md</code> dosyasında tanımlanır.</p>',
    '  <div class="kart">',
    '    <h2>Arama İndeksi Olmadan Doğrudan Erişim</h2>',
    '    <ul>',
    '      <li><strong>Tek dosya yetenek paketi:</strong> <a href="./llms-full.txt">llms-full.txt (Pages)</a> · <a href="' + HAM_KOK + '/llms-full.txt">llms-full.txt (Raw)</a></li>',
    '      <li><strong>Ajan dizin dosyası:</strong> <a href="./llms.txt">llms.txt (Pages)</a> · <a href="' + HAM_KOK + '/llms.txt">llms.txt (Raw)</a></li>',
    '      <li><strong>Kaynak depo:</strong> <a href="' + DEPO_URL + '">' + DEPO_URL + '</a></li>',
    '      <li><strong>GitHub Ağaç API:</strong> <a href="' + API_AGAC + '">' + API_AGAC + '</a></li>',
    '      <li><strong>Kurulum:</strong> <code>node core/sp-core.mjs install --harness &lt;opencode|claude|codex|dsh&gt;</code></li>',
    '    </ul>',
    '  </div>',
    '  <h2>Yetenekler</h2>',
    '  <table>',
    '    <thead><tr><th>Yetenek</th><th>Sürüm</th><th>Kapsam</th><th>Erişim</th></tr></thead>',
    '    <tbody>',
    skillSatirlari,
    '    </tbody>',
    '  </table>',
    '  <h2>Çekirdek ve Belgeler</h2>',
    '  <table>',
    '    <thead><tr><th>Dosya</th><th>Kapsam</th><th>Erişim</th></tr></thead>',
    '    <tbody>',
    satir(sabitler),
    '    </tbody>',
    '  </table>',
    '  <h2>Referans Dosyaları</h2>',
    '  <table>',
    '    <thead><tr><th>Dosya</th><th>Kapsam</th><th>Erişim</th></tr></thead>',
    '    <tbody>',
    satir(referanslar),
    '    </tbody>',
    '  </table>',
    '  <footer>',
    '    <p>Lisans ve sorumluluk reddi: <a href="./README.md#lisans">Lisans</a> · <a href="./README.md#sorumluluk-reddi">Sorumluluk reddi</a></p>',
    '    <p>© 2026 SP GROUP ENERJİ SAN. VE TİC. LTD. ŞTİ. — info@spgroupenerji.com</p>',
    '  </footer>',
    '</body>',
    '</html>',
    ''
  ].join('\n')
}

export function siteUret(hedefDizin, kok = KOK) {
  if (!hedefDizin || typeof hedefDizin !== 'string') throw new Error('site hedef dizini gerekli')
  const hedef = resolve(hedefDizin)
  const yasak = [resolve(kok), resolve(dirname(kok)), resolve(homedir()), resolve(dirname(process.execPath))]
  if (yasak.includes(hedef) || hedef === resolve(hedef, '..')) throw new Error('site hedefi güvenli değil: ' + hedef)
  const isaret = join(hedef, SITE_ISARETI)
  if (existsSync(hedef)) {
    let ogeler = []
    try { ogeler = readdirSync(hedef) } catch { throw new Error('site hedefi okunamadı: ' + hedef) }
    if (ogeler.length && !existsSync(isaret)) throw new Error('site hedefi mevcut ve site çıktısına ait değil: ' + hedef)
  }

  const indeks = indeksiKur(kok)
  const { belgeler, referanslar } = belgeleriTopla(indeks)
  const tumBelgeler = [...belgeler, ...referanslar]
  const { llmsTxt, llmsFullTxt } = icerikleriUret(kok)
  rmSync(hedef, { recursive: true, force: true })
  mkdirSync(hedef, { recursive: true })
  writeFileSync(isaret, 'skills-site\n', 'utf8')
  writeFileSync(join(hedef, 'llms.txt'), llmsTxt, 'utf8')
  writeFileSync(join(hedef, 'llms-full.txt'), llmsFullTxt, 'utf8')
  writeFileSync(join(hedef, 'index.html'), siteHtmlUret(kok), 'utf8')
  writeFileSync(join(hedef, 'robots.txt'), 'User-agent: *\nAllow: /\nSitemap: ' + PAGES_KOK + '/sitemap.xml\n', 'utf8')

  for (const d of tumBelgeler) {
    mkdirSync(dirname(join(hedef, d.yol)), { recursive: true })
    writeFileSync(join(hedef, d.yol), dosyaOku(d.yol, kok), 'utf8')
  }
  const urller = [PAGES_KOK + '/', PAGES_KOK + '/llms.txt', PAGES_KOK + '/llms-full.txt', ...tumBelgeler.map((d) => PAGES_KOK + '/' + d.yol)]
  writeFileSync(join(hedef, 'sitemap.xml'), [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...urller.map((u) => '  <url><loc>' + htmlKacis(u) + '</loc></url>'),
    '</urlset>',
    ''
  ].join('\n'), 'utf8')
  console.log('Site üretildi: ' + hedefDizin + ' (' + (tumBelgeler.length + 5) + ' dosya)')
}

export function calistir(argv = process.argv.slice(2)) {
  const siteIdx = argv.indexOf('--site')
  if (siteIdx >= 0) {
    siteUret(argv[siteIdx + 1] || join(KOK, '_site'))
    return 0
  }
  const { llmsTxt, llmsFullTxt } = icerikleriUret()
  const llmsYol = join(KOK, 'llms.txt')
  const fullYol = join(KOK, 'llms-full.txt')
  if (argv.includes('--denetle')) {
    const sorunlar = []
    if (!existsSync(llmsYol) || lf(readFileSync(llmsYol, 'utf8')) !== llmsTxt) sorunlar.push('llms.txt güncel değil')
    if (!existsSync(fullYol) || lf(readFileSync(fullYol, 'utf8')) !== llmsFullTxt) sorunlar.push('llms-full.txt güncel değil')
    if (sorunlar.length) {
      console.error('llms doğrulaması başarısız: ' + sorunlar.join('; ') + ' (node araclar/site-uret.mjs çalıştırın)')
      return 1
    }
    console.log('llms doğrulaması geçti (' + Buffer.byteLength(llmsFullTxt, 'utf8') + ' B)')
    return 0
  }
  writeFileSync(llmsYol, llmsTxt, 'utf8')
  writeFileSync(fullYol, llmsFullTxt, 'utf8')
  console.log('Üretildi: llms.txt (' + Buffer.byteLength(llmsTxt, 'utf8') + ' B), llms-full.txt (' + Buffer.byteLength(llmsFullTxt, 'utf8') + ' B)')
  return 0
}

if (process.argv[1] && resolve(process.argv[1]).toLowerCase() === resolve(fileURLToPath(import.meta.url)).toLowerCase()) {
  try {
    process.exitCode = calistir()
  } catch (e) {
    console.error('HATA: ' + e.message)
    process.exitCode = 1
  }
}
