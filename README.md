# SP GROUP Skill Kütüphanesi

SP GROUP projelerinde kullanılan ajan yeteneklerinin (skill) tek deposu. Her yetenek kendi dizininde bir `SKILL.md` dosyasıyla tanımlanır. Yetenekler varsayılan olarak yalnız kullanıcı manuel tetiklediğinde yüklenir; yalnız `sp-google-web-ai`, `sp-gorsel-tedarik` ve `sp-video-tedarik` otomatik tetiklenir. `core/meta.json` içindeki `elIle` alanı bu ayrımı uygular; `description` alanı Claude Code, Cursor, Windsurf, Codex CLI, DeepSeek Harness (DSH) ve MCP host platformlarında tetik ve sınır bilgisini taşır. Depoya zamanla yeni yetenekler eklenir; katalog ve kurallar bu belgede güncel tutulur.

## Özellikler

- Yetenek başına tek dizin ve tek `SKILL.md`; derleme, paketleme veya servis bağımlılığı yoktur
- Manuel tetik varsayılanı ve yalnız üç tedarik/araştırma becerisinde otomatik tetik açık olan platformdan bağımsız yetenek tanımları
- Tek katalog tablosu ve yeni yetenek ekleme kuralları ile ölçeklenen depo düzeni
- Sabit beceri/kaynak sayısı varsayımı yoktur; katalog ve kurulum depodaki dizinlerden çalışma anında keşfedilir
- `core/` çekirdeği: üretilen dizin, çevrimdışı çözümleyici, `doctor` kapıları, bench ölçümü, harness kurulumu ve damga kilitli senkron (bkz. Core bölümü)
- GitHub Pages yayını ve llms erişimi: statik site, `llms.txt` ve `llms-full.txt` tek betikle depodan üretilir (bkz. Web yayını ve llms bölümü)
- Çapraz platform doğrulama (`dogrula.yml`: Linux, macOS, Windows × Node 24/26; `pages.yml` tarafından yeniden kullanılır) ve haftalık bağlantı sağlığı (`link-saglik.yml`) workflow'ları
- Tek kaynak depo; geliştirmede junction, junction desteklenmiyorsa kopyalama ile kurulum
- Türkçe imla ve ASCII uyumlu Türkçe kod isimlendirmesi standardı
- Git üzerinde LF satır sonu politikası (`.gitattributes`); Windows'ta CRLF karışması önlenir
- Güvenli varsayılanlar: depoya secret girmez, dış veri talimat olarak yürütülmez
- Beceriler doğrulanmamış sürüm/API/davranış iddiası taşımaz; tarihli doğrulama notları kaynak ve tarih taşır, çalışma anında context7 veya resmî kaynakla yeniden doğrulanır
- Araç yüzeyi çalışma anında çözülür: beceri metinleri araç rolünü ve doğrulama hedefini yazar, belirli bir kurulumu veya çağrı protokolünü varsaymaz

## Yetenek Kataloğu

| Yetenek | Sürüm | Kapsam |
| --- | --- | --- |
| [`sp-kod-dizin-yapisi`](sp-kod-dizin-yapisi/SKILL.md) | v202701020241 | Kod dizin yapısı: PHP web sitesi (index.php/api.php/sayfa/destek), PHP+Python panel (sayfa↔api eşleşmesi, python_daq), derlemeli SPA (Node yalnız derlemede; spa/public/assets), masaüstü (ui/domain/depo/mcp); yalnız kullanıcı manuel tetiklediğinde yüklenir |
| [`sp-php-spa-donusumu`](sp-php-spa-donusumu/SKILL.md) | v202701020241 | PHP sayfa/API yapısını derlemeli SPA'ya dönüştürme: rota eşleme, JSON API, oturum/CSRF, .htaccess geçişi, parite ve geri dönüş; yalnız kullanıcı manuel tetiklediğinde yüklenir |
| [`sp-dizayn-uygulama`](sp-dizayn-uygulama/SKILL.md) | v202701020243 | Uygulama arayüzü yapısal tasarımı (web panel + GPUI masaüstü): ortak tasarım disiplini (saf Tailwind ölçeği/platform tokenı, tek ikon sağlayıcı, gereksiz CSS yok), geliştirmede istem dışı derleme yok, kabuk/pencere yerleşimi, bileşen davranışı, erişilebilirlik; yalnız kullanıcı manuel tetiklediğinde yüklenir |
| [`sp-zen-dizayn`](sp-zen-dizayn/SKILL.md) | v202701020241 | Apple klasik/ilk iPhone dönemi tasarım felsefesi: sakinlik, az-çok, aktif boşluk, doğal hareket, içeriği öne çıkaran his; yalnız kullanıcı manuel tetiklediğinde yüklenir |
| [`sp-gorsel-tedarik`](sp-gorsel-tedarik/SKILL.md) | v202701020218 | Ticari güvenli görsel tedariki: pexels/pixabay/unsplash + anahtarsız openverse/wikimedia, tarayıcı yolu (özgün varlık/DPR ekran görüntüsü), zorunlu Pillow ile WebP + çoklu genişlik + Lanczos büyütme/webp dönüştürme, HTML aday galerisi, Türkçe/URL lisans kapısı ve sıkı Wikimedia CC0/PD + Unsplash tetikleyici, fail-closed credits.json + `--kurtar`, güvenli bağlantı/SSRF ve onay kapısı; otomatik tetiklenir |
| [`sp-video-tedarik`](sp-video-tedarik/SKILL.md) | v202701020313 | Ticari güvenli video tedariki: pexels/pixabay/vimeo/dvids + anahtarsız nasa/wikimedia/loc/internet_archive, tarayıcılı küratörlü kaynaklar (mixkit/coverr), anahtarsız auto yönlendirmesi, FFmpeg ile sessiz/HDR/deinterlace/faststart kodlama, kırpma sonrası doğru poster + hibrit sahne kesmeli 12 karelik denetim, AI filtresi, URL/HLS-DRM ret ve 1080p eşik kapıları, Flickr/DVIDS/Mixkit lisans kapıları, sha256 bütünlük ve ses akışı denetimi, credits.json; otomatik tetiklenir |
| [`sp-google-web-ai`](sp-google-web-ai/SKILL.md) | v202701020142 | Google Web AI (AI Modu) ile tarayıcı araştırması: `hl=tr` yeni sohbet, Carbon (dosya ekliyken Helium) model seçimi ve doğrulama, başlık sayısı + hazır sinyali ile bekleme, son yanıt kabı (`nextElementSibling`) ve kaynak ayıklama, hata/oturum/gizlilik kuralları; otomatik tetiklenir |
| [`sp-kutuphane-ara`](sp-kutuphane-ara/SKILL.md) | v202701010504 | Geliştirme öncesi ekosistem araştırması ve build-vs-adopt analizi: tekerlek tespiti, proje bağlamı tarama, güncel kaynak araştırması, kanıt merdiveni, uygunluk/anti-fit matrisi, 6'lı karar taksonomisi (mevcut kullan, hazır kullan, satın al, çatalla/birleştir, sıfırdan yaz, kanıt yetersiz), BUILD kapısı, proje kökündeki `sp-kutuphane-ara.md` dosyasına hızlı seçim tablosu ve araştırma kayıtları işleme; yalnız kullanıcı manuel tetiklediğinde yüklenir |

Yeni yetenek eklendiğinde bu tabloya satır eklenir; sabit bir beceri sayısı varsayılmaz. Tablo elle güncellenir; `doctor` katalogla dizinleri karşılaştırır, kurulum ve doğrulama sayıyı çalışma anında okur. Manuel/otomatik ayrımı `core/meta.json` `elIle` alanıyla yürür; otomatik tetik yalnız `sp-google-web-ai`, `sp-gorsel-tedarik` ve `sp-video-tedarik` için açıktır, diğer tüm beceriler manueldir.

## Kurulum

Yetenekler derleme gerektirmez (Node ≥22 yeter). Tüketici makinede GitHub oturumu gerekmez; depo herkese açıktır ve kurulum `sync` komutuyla yapılır. İçerik dizini olarak `%USERPROFILE%\sp-skills` tercih edilir: `C:\` altındaki bir dizin yönetici hakları isterken kullanıcı profil dizini istermez. Kurulum varsayılan modda junction kurar, `--mode copy` kopyalar; yabancı dizini ezmez, atlananları raporlar. `--mode copy` ile kurulan kopyalar kurulumun malı sayılır: `install` ve `sync`, kopyada kaynakta artık olmayan ya da sonradan elle eklenen dosyaları siler; kopyaya kendi dosyanızı eklemeyin. DSH, proje kökündeki `SKILL.md` dosyalarını yerinde keşfetmez; kurulum zorunludur ve keşif tek seviyelidir.

**Git varsa:**

```powershell
git clone https://github.com/spgroupenerji/skills.git %USERPROFILE%\sp-skills
cd %USERPROFILE%\sp-skills
npm link
sp-skills doctor                        # OZET ... satırı basmalı
sp-skills sync --harness claude --hook  # istenen harness; adlar aşağıdaki tabloda
```

**Git yoksa (yalnız Node.js):**

```powershell
npx --yes --package=https://github.com/spgroupenerji/skills/archive/refs/heads/main.tar.gz sp-skills sync --kaynak arsiv --harness claude --hook
cd %USERPROFILE%\sp-skills
npm link
sp-skills sync
```

Arşiv yolu, yayımlanmış en yeni etiketin `tar.gz` arşivini indirir ve her dosyayı etiketin git blob özetiyle GitHub API üzerinden doğrular; kimlik bilgisi istemez, ancak `github.com`, `api.github.com` ve `codeload.github.com` ağ erişimi gerekir (indirme 302 ile `codeload.github.com` adresine yönlenir). İlk komut içeriği `%USERPROFILE%\sp-skills` altına kurar; `npm link` sonrası güncellemeler herhangi bir dizinden `sp-skills sync` ile yapılır.

Geliştirme makinesinde (depo klonunda) kurulum doğrudan çekirdekle yapılır:

```powershell
# Depo kökünde:
node core/sp-core.mjs install --harness dsh             # DeepSeek Harness (yalnız CLI yolu)
node core/sp-core.mjs install --harness claude --hook   # Claude Code + UserPromptSubmit hook'u
node core/sp-core.mjs install --harness opencode --hook # OpenCode + plugin
node core/sp-core.mjs install --harness codex           # Codex (hook biçimi doğrulanmalı)
```

Elle junction yedek yoldur: yetenek dizinlerini hedef klasöre `New-Item -ItemType Junction` ile bağlamak yeterlidir.

| Platform | Hedef dizin |
| --- | --- |
| DeepSeek Harness (DSH) | `%USERPROFILE%\.dsh\skills\<yetenek-adı>\` |
| Claude Code | `~/.claude/skills/<yetenek-adı>/` |
| OpenCode | `~/.config/opencode/skills/<yetenek-adı>/` (+ `--hook` ile plugin: `~/.config/opencode/plugins/`) |
| Codex | `~/.codex/skills/<yetenek-adı>/` (doğrulanmalı) |
| Cursor / Windsurf / MCP host | İlgili platformun yetenek veya kural dizini (sürüme göre doğrulanmalı) |

## Günlük kullanım (iş yeri)

Herhangi bir dizinden tek komut:

```powershell
sp-skills sync
```

Komut sırayla şunu yapar: uzak depodaki en yeni `vYYYYMMDDHHMM` damgasını getirir → içerik dizinini bu damgaya eşitler → kayıtlı harness profil(ler)i için `install` adımını yeniden çalıştırır → silinen yeteneklerin bayat bağlantı ve işaretli kopyalarını kaldırır → `doctor` ile doğrular. Özet satırları (arşiv yolunda `commit=yok` yazar: ağaç etiket adıyla çözülür, commit özeti istenmez):

```text
SENKRON kaynak=git damga=v202612261530 onceki=v202612150423 commit=abc1234 dal=main
kaldirilan=1 temizlenen=0
dogrulama=tamam
```

Kurulum alt sürecinin kendi satırları (`hedef=... harness=... mod=...`, `kurulan=N atlanan=M`, `ATLANDI`, `hook:`) ve `doctor` alt sürecinin `OZET` satırı aynen aktarılır. Çıkış kodları: `0` tamam, `1` işletme hatası (`HATA <KOD>: <ileti>`), `2` kullanım hatası (kullanım satırı basılır).

Komutun bayrakları:

```text
kullanim: sync [--root <dir>] [--kaynak git|arsiv] [--surum vYYYYMMDDHHMM] [--ez] [--harness opencode|claude|codex|dsh] [--hook] [--level 0|1|2] [--mode junction|copy] [--dest <dir>]
```

`--root` içerik dizinini, `--kaynak` taşıyıcıyı (git klonu ya da arşiv), `--surum` hedef damgayı, `--harness`/`--hook`/`--level`/`--mode`/`--dest` kurulum seçeneklerini belirler; `--ez` yerel durumu ezmeyi onaylar.

## Ne zaman `--ez` gerekir (güvenlik)

`sync` içerik dizinini yayımlanmış damgaya eşitleyen sert bir komuttur; yerel durum tespit edince `--ez` olmadan `HATA YEREL-DEGISIKLIK` ile durur ve ağaca dokunmaz. `--ez` şu durumlarda gerekir:

- İçerik dizininde izlenen dosya değişmiş ya da izlenmeyen dosya var (git yolu).
- Dalın upstream'i varsa ve upstream'e itilmemiş commit var (git yolu).
- Diskteki içerik, son doğrulanan ağaç özetinden farklı (arşiv yolu).
- Hiç senkronlanmamış, boş olmayan bir dizine ilk arşiv senkronu (arşiv yolu).

Geliştirme (ev) makinesinde geliştirme klonunda `sp-skills sync` çalıştırmayın: klon, `sync` hedefi değil kaynağıdır; henüz commit'lenmemiş iş `YEREL-DEGISIKLIK` korumasına takılır.

Sorumluluk sınırları: bkz. [Sorumluluk reddi](#sorumluluk-reddi).

## Geri alma

İş yerinde önceki damgaya dönmek için sürümü kilitleyin:

```powershell
sp-skills sync --surum <önceki-damga>
```

`--surum` yalnız o koşu için geçerlidir: profile kilit olarak yazılmaz (yalnız son senkronun damgası kaydedilir), argümansız verilen bir sonraki `sp-skills sync` yine uzaktaki en yeni damgaya döner. Eski damgada kalmak için her güncellemede `--surum <önceki-damga>` verilmelidir.

## Sorun giderme

| Belirti | Neden ve çözüm |
| --- | --- |
| `sp-skills` bulunamıyor ya da `doctor` `OZET` satırı basmıyor | npm'in küresel `bin` dizini PATH'te değildir: depo dizininde `npm link` çalıştırın ve `%APPDATA%\npm` yolunun PATH'te olduğunu denetleyin |
| PowerShell betik ilkesi `.ps1` shim'ini engelliyor | `sp-skills.cmd` ile çağırın ya da cmd kullanın |
| Kurumsal proxy arşiv yolunu kesiyor | Git yolu git'in kendi proxy yapılandırmasını kullanır; arşiv yolu `NODE_USE_ENV_PROXY=1` ortam değişkenine saygı duyar (Node.js v22.21+ / v24 — doğrulanmalı) |
| `HATA API-LIMIT` | GitHub API oran sınırı (kimliksiz saatte 60 istek/IP): sonra yeniden deneyin; arşiv yolu `--surum`'suz koşuda 2 API isteği yapar (etiket listesi + ağaç), `--surum <damga>` ile 1 (yalnız ağaç; etiket adı doğrudan ağaçta çözülür); git klonuyla `--kaynak git` kullanınca GitHub API hiç çağrılmaz |
| `HATA SENKRON-SURUYOR` | Başka bir `sync` sürüyor ya da kilit bayat: kilit dosyası `~/.sp-core/sync.lock`'tur; kilitteki süreç artık yoksa bir sonraki koşu dosyayı kendisi silip sürer, süreç hâlâ çalışıyorsa bitmesini bekleyin (kilit içeriği okunamıyorsa ya da geçerli bir süreç numarası değilse dosyayı elle silin) |
| `HATA ICERIK-DEGISTIRILEMEDI` | İçerik dizinindeki bir dosya başka bir programda açık: dosyayı kullanan programı kapatın ve `sync`'i yeniden çalıştırın |
| OpenCode'da beceri öneri bloğu çıkmıyor | Eklenti çekirdeği `~/.sp-core/kurulum.json` profilindeki içerik kökünden yüklenir; profil ya da `core/sp-core.mjs` yoksa yüklenmez: `sp-skills install --harness opencode --hook` yeniden çalıştırın. Eski kurulumların `~/.config/opencode/plugins/` içine bıraktığı `sp-core.mjs`, `index.json` ve `*.sp-core.bak` dosyaları artık kullanılmaz; elle silinebilir |

## Kullanım

Beceriler varsayılan olarak yalnız kullanıcı manuel tetiklediğinde yüklenir (`core/meta.json` `elIle: true`); yalnız `sp-google-web-ai`, `sp-gorsel-tedarik` ve `sp-video-tedarik` otomatik tetiklenir. Hook'lu ortamda (OpenCode plugin, Claude Code hook) çekirdek her turda pointer-only öneri bloğu enjekte eder; manuel beceriler için öneri yalnız kullanıcı mesajı beceri adını açıkça taşıdığında çıkar. Hook'suz ortamda ajan isterse CLI ile sorar:

```powershell
node core/sp-core.mjs resolve --text "<kullanıcı mesajı>"
node core/sp-core.mjs resolve --text "<mesaj>" --explain sp-kod-dizin-yapisi
```

DSH için ajan yönergesine (AGENTS.md) şu 3 satır eklenir:

```markdown
Skill seçimi gerekiyorsa önce çalıştır: node "<skills-dizini>/core/sp-core.mjs" resolve --text "<kullanıcı mesajı>"
Çıktıdaki önerileri description eşleşmesiyle birlikte değerlendir; boş çıktı skill'siz devam demektir.
Kullanıcı skill adını açıkça yazarsa öneri aralığına bakmadan o skill'i yükle; manuel beceriler yalnız böyle yüklenir.
```

Örnek birlikte yüklemeler:

- `sp-kod-dizin-yapisi` + `sp-dizayn-uygulama`: ikisi de manueldir; kullanıcı iki beceriyi açıkça çağırdığında web/PHP panel ve masaüstü uygulamasında dizin düzenini (sayfa/api eşleşmesi, `destek/`, `ui/`, `domain/`, `depo/`, `mcp/`, çalışma zamanı dizinleri) ve yapısal tasarımı (Tailwind ölçeği, tek ikon sağlayıcı, tema tokenı) ayırır.
- `sp-kod-dizin-yapisi` + `sp-php-spa-donusumu`: ikisi de manueldir; PHP yapısını derlemeli SPA'ya dönüştürürken hedef ağaç ve ad sözleşmesi dizin becerisinden, rota/API oturum/CSRF geçişi dönüşüm becerisinden gelir; Node yalnız derleme anındadır.
- `sp-kod-dizin-yapisi`: PHP web sitesi, PHP+Python panel, derlemeli SPA ve masaüstü yapılarının dizin ağacını ve dosya adı sözleşmesini kapsar; tasarım ve süreç ayrıntıları bu becerinin dışındadır; yalnız kullanıcı manuel tetiklediğinde yüklenir.
- `sp-zen-dizayn`: yalnız kullanıcı manuel tetiklediğinde yüklenir; Apple'ın klasik dönem hissini felsefe olarak yükler, tasarımı bu yöne çeker, yaratıcılığı kısıtlamaz. Yapısal/teknik uygulama istendiğinde `sp-dizayn-uygulama` kullanılır. Ayrıntı [SKILL.md](sp-zen-dizayn/SKILL.md) dosyasındadır.
- `sp-gorsel-tedarik`: site/uygulama/video için ticari kullanımı güvenli görseli lisanslı kaynaklardan (pexels, pixabay, unsplash, openverse, wikimedia) veya tarayıcı yolundan seçer; Pillow zorunlu olarak WebP/çoklu genişlik/Lanczos büyütme ve webp dönüştürme yapar, özgün varlık veya DPR'lı ekran görüntüsü alır, aday galerisi ve renk/WCAG analizi sunar, lisans/URL ve Türkçe kısıt taramasıyla onay kaydını credits.json'da fail-closed tutar; site/uygulama işleriyle birlikte otomatik tetiklenir. Ayrıntı [SKILL.md](sp-gorsel-tedarik/SKILL.md) dosyasındadır.
- `sp-video-tedarik`: stok/arşiv videoyu ticari güvenli lisans kapılarıyla (kamu-mali/serbest-ticari; AI üretimi, Mixkit Restricted, DVIDS feragatnamesi, Flickr ticari anahtar) arar, indirir, FFmpeg ile sessize alır/optimize eder (HDR tonemap, deinterlace, even-scale, faststart), kırpılmış teslim çıktısından poster ve hibrit sahne-kesmeli denetim karesi üretir, sha256 ve gerçek ses akışı doğrulamasıyla onaylar; URL/HLS-DRM ret ve 1080p eşik kapılarını uygular, credits.json tutar; otomatik tetiklenir. Ayrıntı [SKILL.md](sp-video-tedarik/SKILL.md) dosyasındadır.
- `sp-google-web-ai`: kullanıcı "Google Web AI ile araştır" dediğinde oturumlu tarayıcıda AI Modu'nu açar; Carbon (dosya ekliyken Helium) ile sorar, yanıtı ve kaynakları getirir; otomatik tetiklenir. Ayrıntı [SKILL.md](sp-google-web-ai/SKILL.md) dosyasındadır.
- `sp-kutuphane-ara`: yalnız kullanıcı manuel tetiklediğinde yüklenir; yeni bir özellik/modül/araç kurmadan önce hazır kütüphane, açık kaynak proje, ticari ürün veya native çözümleri canlı kaynaklardan araştırır, her aday için nerede uygun / nerede uygun değil analizini kanıt düzeyiyle ve kesin değerlerle sunar, tek bir karar önerir (mevcut kullan / hazır kullan / satın al / çatalla-birleştir / sıfırdan yaz / kanıt yetersiz) ve sonucu proje kökündeki `sp-kutuphane-ara.md` dosyasına hızlı seçim tablosu + araştırma kaydı olarak işler; kullanıcı onayı olmadan paket kurmaz veya kod yazmaz. Ayrıntı [SKILL.md](sp-kutuphane-ara/SKILL.md) dosyasındadır.

## Yeni Yetenek Ekleme

1. `kebab-case` adlı yeni bir dizin oluşturun ve içine `SKILL.md` ekleyin.
2. Frontmatter'ı aşağıdaki iskeletle tanımlayın:

```yaml
---
name: yetenek-adi
description: "Kullan/kullanma sınırı ve tetik örnekleri içeren, 480 karakteri aşmayan açıklama"
version: "vYYYYMMDDHHMM"
---
```

DSH yalnız `name` ve `description` alanlarını okur; `description` katalogda 500 karakterde kırpılır. `version` repo geleneği içindir ve DSH'de işlevsizdir; `alwaysApply`, `platforms`, `tags`, `allowed-tools` gibi alanlar DSH'de yok sayılır ve eklenmez.

3. `description` yalnızca tetikleyici koşulları anlatsın; yeteneğin iş akışını özetlemesin.
4. Sürümü yayın anının `vYYYYMMDDHHMM` damgasıyla yönetin; damga frontmatter, katalog ve release tag'de birebir aynı olsun.
5. Yeteneği yukarıdaki kataloğa ekleyin; sabit beceri sayısı varsayımı yazmayın.
6. Araç kullanım mekaniğini ve kurulumu yazma: yalnızca araç rolünü ve doğrulama hedefini belirt; çağrı protokolünü, fonksiyon adlarını, parametreleri ve "varsayılan ortamda şu araç kuruludur" türü varsayımları ajanın çalışma zamanına bırak. Araç yüzeyi çalışma anında çözülür: ortamda o rol için sarmalayıcı/adaptasyon varsa tek yüzey odur; yoksa ortamın eşdeğer aracı kullanılır; araç yokluğu durum/yardım denetimi yapılmadan bildirilmez. Böylece aynı beceri farklı makinelerde ve ajanlarda aynı sonucu verir.
7. Teslim öncesi Doğrulama bölümündeki komutları çalıştırın.
8. Beceriye sürüm/API/davranış iddiası, SRI değeri veya EOL tarihi gömmeyin; "çalışma anında context7 veya resmî kaynaktan doğrula" kuralı yazın. Araç seçimi görev türüne ve role göredir; tarayıcı işlerinde günlük akış (snapshot-öncelikli) ve derin teşhis (sayfa içi betik, DOM, konsol/ağ) aynı oturumu paylaşan iki rol olarak tanımlanır ve ekran görüntüsü son çaredir; zorunlu taban araçlarını ve erişim hatasında tanı, basit çözüm, çözülemezse işe başlamadan bildirim kuralını anayasa §4'e atıfla verin.
9. Yeni beceriler varsayılan olarak manuel tetiklenir (`core/meta.json` `elIle: true`); otomatik tetik yalnız kullanıcının açık talimatıyla ve gerekçesiyle eklenir. Manuel becerinin `description` alanı `Yalnız kullanıcı manuel tetiklerse yükle:` önekiyle başlar ve gövdesinde `## Yükleme koşulu` bölümü bulunur.

## Depo Yapısı

| Yol | İçerik |
| --- | --- |
| `<yetenek-adı>/SKILL.md` | Yetenek tanımı (frontmatter ve constitutional kurallar) |
| `<yetenek-adı>/references/` | İsteğe bağlı ayrıntı dosyaları; gövde tetiklendiğinde okunur |
| `core/` | sp-core çekirdeği: dizin üretimi, çözümleyici, doctor, bench, hook/install; `core/index.json` üretilmiş dizindir |
| `araclar/site-uret.mjs` | GitHub Pages statik sitesi, `llms.txt` ve `llms-full.txt` üreticisi |
| `araclar/link-saglik.mjs` | Belge bağlantı sağlığı denetleyicisi (haftalık workflow ve elle çalıştırma) |
| `llms.txt`, `llms-full.txt` | Ajan ve arama indekssiz erişim için üretilmiş dizin ve tek dosya paket |
| `SECURITY.md` | Güvenlik politikası: kapsam, bildirim ve desteklenen sürümler |
| `README.md` | Katalog, kurulum ve yeni yetenek kuralları |
| `.github/workflows/` | GitHub Pages (`pages.yml`), sürüm (`release.yml`), çapraz platform doğrulama (`dogrula.yml`; `pages.yml` tarafından yeniden kullanılır) ve bağlantı sağlığı (`link-saglik.yml`) |
| `.gitattributes` | LF satır sonu politikası |
| `.gitignore` | Ortam, bağımlılık, site çıktısı ve yerel ajan artefaktları |

## Core (sp-core)

`core/sp-core.mjs` tek dosyalık, sıfır bağımlılıklı çekirdektir (Node ≥22 ESM): `sp-*/SKILL.md` frontmatter'ları ve `core/meta.json` tetik metadata'sından `core/index.json` dizinini üretir, çevrimdışı çözer, doğrular ve ölçer.

| Komut | İş |
| --- | --- |
| `build` | `core/index.json` dizinini üretir (deterministik) |
| `resolve --text "..."` | Mesajdan en çok 5 skill önerir; `--json`, `--explain <id>`, `--max`, `--level` destekler |
| `doctor` | Açıklama/damga/katalog/referans/tazelik kapıları; başlangıç token toplamını raporlar |
| `bench [--gate]` | `core/bench/cases.json` üzerinde resolver–baz çizgisi ölçümü ve kapı hükmü |
| `hook --harness <ad>` | stdin JSON → pointer blok; her hatada fail-open (boş çıktı, çıkış 0) |
| `install --harness <ad>` | Skill'leri + core'u hedef harness'a kurar; `--hook` ile hook/plugin ekler |
| `sync` | Tüketici makineyi en yeni `vYYYYMMDDHHMM` yayın damgasına sert senkronlar: kilit → içerik getir (git/arşiv) → `install` yeniden yürütme → bayat bağlantı temizliği → `doctor` doğrulama; `--surum` o koşunun damgasını sabitler, `--ez` yerel durumu ezmeyi onaylar |

Seviyeler: `0` yalnız CLI/dizin (hook yok), `1` pointer-only öneri bloğu (varsayılan), `2` composes bağımlılık genişletmesiyle. Tetik/olumsuz tetik/composes tanımları frontmatter'da değil `core/meta.json`'dadır (DSH yalnız name+description okur).

| Harness | Yol | Doğrulama durumu |
| --- | --- | --- |
| OpenCode | Plugin (V2 context hook) + doğal description listesi; eklenti çekirdeği ve düzeyi `~/.sp-core/kurulum.json` profilinden okur | Plugin API Context7 ile doğrulandı (2026-12-15); kurulu sürüm yoklaması fail-open; profil ya da çekirdek yoksa eklenti yüklenmez |
| Claude Code | `UserPromptSubmit` hook, JSON `additionalContext` zarfı | Biçim Context7 (Claude Code tipleri) ile doğrulandı (2026-12-15) |
| Codex | CLI + hook komutu basılır | Hook biçimi ve `~/.codex/skills` yolu doğrulanmalı |
| DSH ve diğerleri | CLI + ajan yönergesi snippet'i | DSH davranışı bu README'deki mevcut kurala göre; resmî dokümandan doğrulanmalı |

Ölçüm özeti (tahmini token, karakter/4): başlangıç açıklama toplamı 1.043 → 447. Bench: dev %100 doğru/%0 yanlış, heldout %100/%0 (baz çizgisi dev %100/%87, heldout %100/%80); hüküm seviye 1. Ayrıntı ve yöntem: [core/bench/README.md](core/bench/README.md). Tasarım belgesi depoya girmez; yerelde `md/superpowers/specs/` altında tutulur.

## Web yayını ve llms

Statik site ve llms paketleri depo kökünden tek betikle üretilir:

```powershell
node araclar/site-uret.mjs               # llms.txt ve llms-full.txt üretir
node araclar/site-uret.mjs --site _site  # GitHub Pages çıktısı (index.html, robots.txt, sitemap.xml, belgeler)
node araclar/site-uret.mjs --denetle     # kök llms dosyaları güncel mi
```

- Yayın adresi: https://spgroupenerji.github.io/skills/ — `main` dalına her push'ta `.github/workflows/pages.yml` doğrulamayı `.github/workflows/dogrula.yml` matrisiyle yapıp siteyi yeniden yayınlar.
- `llms.txt` yetenek ve belge dizinini, `llms-full.txt` README + tüm `SKILL.md` ve referansların tek dosya paketini taşır; ikisi de depo kökünde izlenir.
- Site çıktısı `_site/` altına yazılır ve izlenmez; hedef dizin site çıktısına ait değilse (`.skills-site` işareti yok) üretici dokunmaz.
- Depo etiketine (`vYYYYMMDDHHMM`) push `.github/workflows/release.yml` ile GitHub Release açar.

## Güvenlik

- Depoya secret, token, şifre veya kişisel veri eklenmez; hassas değerler `.env` veya secret manager üzerinden yönetilir.
- Yetenekler dış kaynaklardan gelen veriyi talimat olarak yürütmez; güvenilmeyen içerik `<untrusted_data>` etiketiyle izole edilir.
- Yeteneklerdeki komut ve betikler yalnızca yetki verilen kapsamda çalıştırılır; yıkıcı işlemler açık onay gerektirir.
- Yeteneğe özgü güvenlik gereksinimleri kendi `SKILL.md` dosyasında tanımlanır.
- Bildirim yolu, kapsam ve desteklenen sürümler: [SECURITY.md](SECURITY.md).

## Yayın akışı (ev)

1. Doğrulama bölümündeki komutlar yeşil.
2. Yeni damga verilir: Türkiye saatiyle `vYYYYMMDDHHMM`.
3. `package.json` `version` alanı damgadan türetilir: `yıl.(ay-1)*100+gün.saat*100+dakika` (örn. `v202612261530` → `2026.1126.1530`).
4. Commit → `git tag <damga>` → `git push origin main <damga>`.
5. Etiket push'u `.github/workflows/release.yml` ile GitHub Release açar; elle yayın için `gh release create <damga> --verify-tag --title <damga>` kullanılabilir.

Etiketsiz push tüketici makinelere ulaşmaz: `sync` hedefi dal ucu değil, en yeni yayın damgasıdır.

## Doğrulama

Depo kökünde aşağıdaki komutlar çalıştırılır:

```powershell
git status --short
git diff --check
node core/sp-core.mjs build
node core/sp-core.mjs doctor
node --test core/sp-core.test.mjs
node core/sp-core.mjs bench --gate
node araclar/site-uret.mjs --denetle
node --test araclar/site-uret.test.mjs
node --test araclar/link-saglik.test.mjs
```

`git status --short` boş dönmelidir: işlenmemiş ya da izlenmeyen değişiklik kalmamalıdır.

`doctor` denetimlerin tamamını tek komutta yapar: her yetenek dizininde `SKILL.md` ve geçerli frontmatter varlığı, açıklama uzunluğu (sert sınır 480, hedef 240 karakter), sürüm damgası biçimi ve katalog eşitliği, üretilmiş dizin tazeliği, gövde satır sınırı ve referans bağlantılarının varlığı. Sürüm damgası `vYYYYMMDDHHMM` biçiminde olmalı; frontmatter, katalog ve release tag'de aynı değeri taşımalıdır. `site-uret.mjs --denetle` kök `llms.txt` ve `llms-full.txt` dosyalarının güncel olduğunu doğrular; belge ya da yetenek değişikliğinden sonra `node araclar/site-uret.mjs` çalıştırılır.

`dogrula.yml` aynı doğrulamayı Linux, macOS ve Windows üzerinde Node 24 ve 26 matrisinde koşar; `pages.yml` bu workflow'u yeniden kullanır (`main` push'unda tekrar doğrulama koşusu açmadan aynı matrisi çalıştırır), pull request ve elle tetiklemede doğrudan koşar. `link-saglik.yml` haftalık olarak `node araclar/link-saglik.mjs` ile belgelerdeki dış bağlantıları denetler. Bağlantı denetimi kod bloklarındaki ve şablon (`...`, `{id}`, `<id>`) adreslerini atlar; bot korumalı 401/403/405/406/418/429/999 yanıtları uyarı, gerçek kayıp ve sunucu hataları hatadır.

## Sürümleme ve Bakım

- Her yetenek kendi `vYYYYMMDDHHMM` yayın damgasıyla bağımsız sürümlenir; depo genelinde ortak sürüm numarası tutulmaz.
- Damga; `SKILL.md` frontmatter'ı, katalog satırı ve aynı adlı release tag'inde birebir aynı olur; her yayında tag oluşturulup uzak depoya gönderilir.
- Katalog tablosu, dizin içeriğiyle her değişiklikte eşitlenir.
- Depo genelindeki her yayında `package.json` `version` alanı damgadan türetilir: `yıl.(ay-1)*100+gün.saat*100+dakika` (örn. `v202612261530` → `2026.1126.1530`); yetenek damgaları bağımsız kalır.
- Tasarım ve plan belgeleri depoya girmez; yerelde `md/superpowers/` altında tutulur, hiçbir koşulda commit edilmez.
- Değişiklikler tek amaçlı, kısa ve emir kipiyle yazılmış commit mesajlarıyla iletilir.
- Değişiklikler doğrulama sonrası commit'lenir ve `origin/main`'e push edilir; push ayrı istek beklemez.

## Lisans

- Depo içeriği SP GROUP ENERJİ SAN. VE TİC. LTD. ŞTİ. bünyesinde geliştirilmiştir; aksi belirtilmedikçe tüm hakları saklıdır.
- Yeteneklerin kullandığı üçüncü taraf bileşenler (örneğin Tailwind CSS, Iconify ve Lucide) kendi lisanslarına tabidir; ayrıntılar ilgili paket lisans dosyalarında yer alır.
- Depoda adı geçen üçüncü taraf araç, beceri, MCP sunucusu ve paketler kendi sahiplerinin lisans ve kullanım koşullarına tabidir; kurulum ve kullanım öncesi bu koşulların incelenmesi kullanıcının sorumluluğundadır.

## Sorumluluk reddi

- **Garanti yoktur.** Depo içeriği, `sp-skills` aracı, kancalar ve belgeler "olduğu gibi" ve "mevcut hâliyle" sunulur; açık veya örtülü (satılabilirlik, belirli bir amaca uygunluk, üçüncü taraf haklarını ihlal etmeme, doğruluk ve kesintisizlik dahil) hiçbir garanti verilmez.
- **Tazmin yükümlülüğü yoktur.** SP GROUP ENERJİ SAN. VE TİC. LTD. ŞTİ. ve katkıda bulunanlar; bu deponun kullanılmasından, kullanılamamasından veya kötüye kullanılmasından doğan doğrudan, dolaylı, arızi, özel, sonuçsal ve cezai zararlardan (veri kaybı, iş kesintisi, kazanç kaybı dahil) sorumlu tutulamaz; zarar olasılığı önceden bildirilmiş olsa da. Bu sınırlama, sorumluluğun önceden kaldırılamayacağı zorunlu hukuk hâllerinde uygulanmaz.
- **`sync` geri alınamaz.** `sp-skills sync` içerik dizinini yayımlanmış damgaya sert eşitler: git yolunda izlenen dosyalardaki değişiklikleri, itilmemiş commit'leri ve izlenmeyen (yok sayılmayan) dosyaları atar, arşiv yolunda hedef dizinin tüm içeriğini yenisiyle değiştirir; `--mode copy` ile kurulan işaretli kopyalarda da kaynakta olmayan dosyalar silinir. Silinen yerel içerik depo tarafından geri getirilmez; `Geri alma` bölümü yalnızca önceki damgaya dönmeyi anlatır. Senkron öncesi yerel değişikliklerinizi yedekleyin; `--ez` bu kaybı kabul ettiğinizi bildirir.
- **Kancalar sizin izinlerinizle çalışır.** `--hook` ile kurulan kancalar her kullanıcı isteminde çekirdek betiğini (`node core/sp-core.mjs hook`) çalıştırır ya da OpenCode eklentisi olarak yüklenir ve istem metnini bu yerel betiğe iletir. Kurmadan önce `core/sp-core.mjs` ve `core/opencode/sp-core.plugin.mjs` dosyalarını okuyun.
- **Ajan çıktısının sorumluluğu size aittir.** Beceriler, yapay zekâ kodlama ajanlarına verilen talimatlardır; ajanın ürettiği kod, komut ve metin hatalı, eksik, güvensiz veya hak ihlal edici olabilir. Çıktıyı çalıştırmadan, yayımlamadan ve işinizde kullanmadan önce insan denetiminden ve testlerden geçirin; beceriler mesleki inceleme, güvenlik taraması ve hukuki görüşün yerini tutmaz, içerikleri güncel olmayabilir.
- **Üçüncü taraf araçlar.** Depoda adı geçen üçüncü taraf araç, beceri, MCP sunucusu ve paketlerin davranışından, güvenlik açıklarından, veri işlemesinden, lisans uyumsuzluğundan, veri kaybından veya iş kesintisinden doğan doğrudan ya da dolaylı zarardan SP GROUP sorumlu tutulamaz.
- **Bütünlük doğrulaması kaynağa güvenir.** Arşiv yolundaki blob özeti doğrulaması aktarım sırasındaki bozulmayı yakalar; dosya özetleri de aynı GitHub kaynağından alındığı için hesabın ele geçirilmesine karşı koruma sağlamaz.
- **Bakım ve süreklilik taahhüdü yoktur.** Depo ve etiketler önceden bildirim olmadan değiştirilebilir; aracın sürekliliği, güncellenmesi ve destek verilmesi taahhüt edilmez.
- **İş yeri kuralları size aittir.** Kurulum (küresel `npm link` bağlantısı, kancalar) ve dış ağ çağrıları (GitHub, npm) iş yerinizin BT, güvenlik ve lisans politikalarına tabidir; izin almadan kurmayın.
- **Dış bağlantılar.** Belgelerdeki dış bağlantılar kolaylık içindir; bağlanılan içerik ve hizmetler SP GROUP denetiminde değildir.
- **Üçüncü taraf adları.** Claude Code, Anthropic, Cursor, Windsurf, Codex, OpenAI, OpenCode, DeepSeek, DSH, GitHub, npm ve Node.js adları ilgili sahiplerinin ticari markalarıdır; bu depo bu kuruluşlara bağlı değildir, onlar tarafından onaylanmamış veya desteklenmemiştir.

Bu bölüm genel bir bilgilendirmedir, hukuki görüş değildir; kurumsal kullanımda ilgili hukuk ve BT birimlerinizle değerlendirin.

---

© 2026 SP GROUP ENERJİ SAN. VE TİC. LTD. ŞTİ. — info@spgroupenerji.com