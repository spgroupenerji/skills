# Bench kayıtları

Ölçüm: `node core/sp-core.mjs bench [--gate]` — `cases.json` (54 vaka: 25 dev + 16 heldout
olumlu, 7 dev + 3 heldout olumsuz, 2 dev + 1 heldout sınır). Sayım: hit = beklenen skill birincil top-5 içinde; `composes`
pointer'ları nötr; beklenti dışı birincil öneri yanlış tetiktir. Baz çizgisi: 3×(ad token) +
1×(açıklama token) örtüşmesi, puan > 0 kapısı, en çok 5.
Kapı kuralı (spec §5.1, kullanıcı kararı 2026-12-15 ile mutlak tabanlara çevrildi): seviye 0 yalnız
doğru@5 <%50, yanlış tetik >%35 veya yanlış tetik baz çizgisinden yüksekse. Kapı heldout kümesiyle verilir;
heldout ilk koşudan önce donduruldu, ayarda kullanılmaz.

## Dilim 2 koşusu (geçici hüküm) — 2026-12-15

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=31) | %100 | %16 | %100 | %84 |
| heldout (n=22) | %68 | %14 | %100 | %77 |

Geçici hüküm: **seviye 0** (gerekçe: doğru@5 bazın 32 puan altında).

Gözlem (hükmü değiştirmez): baz çizgisi 9 skill'in 5'ini gösterdiği için doğru@5'i yapısal olarak
yüksek; farkı yanlış tetikte (resolver %14 vs baz %77). Kural olduğu gibi uygulandı; bağlayıcı hüküm
açıklamalar yeniden yazıldıktan sonra Görev 10'daki re-bench ile verilir. O aşamada yalnız dev
kümesiyle bir ayar turuna izin vardır; heldout'a bakılarak ayar yapılmaz.

## Bağlayıcı re-bench (Görev 10) — 2026-12-15

Yukarıdaki geçici hüküm ilk (görece fark) kuralla verilmiştir. Kullanıcı kararı 2026-12-15 ile kural
mutlak tabanlara çevrildi (spec §5.1 güncellendi) ve kısa açıklamalarla yeniden ölçüldü:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=31) | %100 | %16 | %100 | %74 |
| heldout (n=22) | %63 | %14 | %100 | %73 |

Bağlayıcı hüküm: **seviye 1** — doğru@5 %63 ≥ %50 tabanı; yanlış tetik %14 ≤ %35 tavanı ve bazın
(%73) altında. Dev ayarı yapılmadı: dev doğru@5 tavanda (%100) ve heldout'a bakarak ayar yapılmaz.
Varsayılan seviye 1 kalır; hook/plugin/CLI varsayılanları (seviye 1) bununla uyumludur.

Düzeltme turu (son inceleme düzeltmeleri, 2026-12-15): negasyon dalı temizleme, ASCII Türkçe için
ikincil anahtar ve çıplak `panel` tetiği sonrası yeniden ölçüm — dev %100/%39, heldout %68/%27
(baz aynı); hüküm yine **seviye 1**. Çıplak panel tetiği belirsiz panel isteklerini çözülebilir
yaptı; panel vakalarında çift öneri arttığı için dev yanlış %16→%39, heldout yanlış %14→%27 oldu
(tavan %35'in altında).

## sp-dizayn-web-site silimi sonrası yeniden ölçüm — 2026-12-27

`sp-dizayn-web-site` kaldırıldı: 5 olumlu vaka çıkarıldı, `sinir-2` beklediği beceri `sp-mimari-web-site`
oldu (8 skill, 48 vaka). Tetik ve açıklamalarda ayar yapılmadı; heldout yalnız ölçümdedir:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=28) | %100 | %36 | %100 | %68 |
| heldout (n=20) | %65 | %25 | %100 | %70 |

Hüküm: **seviye 1** — doğru@5 %65 ≥ %50 tabanı; yanlış tetik %25 ≤ %35 tavanı ve bazın (%70) altında.

## sp-google-web-ai ve sp-video-tedarik vakaları — 2026-12-31

`sp-video-tedarik` ve `sp-google-web-ai` için 5'er vaka (3 dev + 2 heldout olumlu) eklendi;
`sp-core.test.mjs` sabit 8 skill sayısı yerine dizindeki `sp-*` sayısını okur (10 skill, 58 vaka).
`sp-google-web-ai` ve `sp-video-tedarik` tetikleri `core/meta.json`'da tanımlıdır.

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=34) | %100 | %32 | %100 | %74 |
| heldout (n=24) | %71 | %25 | %95 | %79 |

Hüküm: **seviye 1** — doğru@5 %71 ≥ %50 tabanı; yanlış tetik %25 ≤ %35 tavanı ve bazın (%79) altında.
Baz satırı 2027-01-01 açıklama güncellemesi sonrası güncel `bench` çıktısıdır; resolver ölçümü değişmedi.

## sp-kutuphane-ara vakaları — 2027-01-01

`sp-kutuphane-ara` için 5 vaka (3 dev + 2 heldout olumlu) eklendi; `elIle` manuel beceri olduğundan
vaka metinleri beceri adını açıkça taşır (12 skill, 63 vaka). Tetik ve açıklamalarda ayar yapılmadı:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=37) | %100 | %30 | %100 | %76 |
| heldout (n=26) | %74 | %23 | %96 | %81 |

Hüküm: **seviye 1** — doğru@5 %74 ≥ %50 tabanı; yanlış tetik %23 ≤ %35 tavanı ve bazın (%81) altında.

## Manuel tetik matrisi — 2027-01-02

`sp-google-web-ai`, `sp-gorsel-tedarik` ve `sp-video-tedarik` dışındaki 6 beceriye `elIle: true`
eklendi; bu becerilerin 30 olumlu vaka metni beceri adını açıkça taşıyacak şekilde güncellendi ve
iki sınır vakası otomatik becerilerin negasyon sınamasına taşındı (12 skill, 63 vaka). Otomatik üç
becerinin tetik/açıklamasına dokunulmadı; manuel 6 becerinin açıklamasına manuel koşul öneki,
gövdesine `## Yükleme koşulu` eklendi:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=37) | %100 | %3 | %100 | %89 |
| heldout (n=26) | %96 | %0 | %100 | %85 |

Hüküm: **seviye 1** — doğru@5 %96 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%85) altında.
Kalan iki sapma mevcut otomatik beceri vakalarıdır: heldout'ta `sp-gorsel-tedarik-held2` eksik,
dev'de `sp-video-tedarik-dev3` çift öneri. Manuel becerilerde pozitif vakalar açık ad bypass'ıyla
çözülür; motor tarafında tetik ayarı yapılmadı.

## sp-google-web-ai inceleme düzeltmeleri — 2027-01-02

`sp-google-web-ai` gözden geçirildi: `hl=tr` yeni sohbet, başlık sayısı + hazır sinyali + akış durumu
ile bekleme, son yanıt kabı (`nextElementSibling`) ve kaynak ayıklama, model/dosya/takip/hata/gizlilik
kuralları netleştirildi; gövde 84 → 73 satır, açıklama 235 → 187 karakter oldu. Tetikler daraltıldı
(`ai modu` ve `web ai` tek başına tetik olmaktan çıkarıldı; `web ai ile`, `web ai araştır`, `ai modu ile`,
`ai modu'nu`, `ai modunu`, `ai modunda`, `ai modu'nda` eklendi), olumsuz tetiklere `kazıma` eklendi ve
iki olumsuz dev vakası eklendi (`neg-dev4`: "AI Modu nedir?"; `neg-dev5`: "web ai nedir?") — 12 skill, 65 vaka:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=39) | %100 | %3 | %100 | %90 |
| heldout (n=26) | %96 | %0 | %100 | %85 |

Hüküm: **seviye 1** — doğru@5 %96 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%85) altında.
Kalan iki sapma mevcut otomatik beceri vakalarıdır: heldout'ta `sp-gorsel-tedarik-held2` eksik,
dev'de `sp-video-tedarik-dev3` çift öneri.

## sp-mimari-* kaldırıldı, dizin yapısı ve SPA dönüşümü becerileri — 2027-01-02

Kullanıcı kararıyla dört mimari beceri (`sp-mimari-web-site`, `sp-mimari-web-uygulama`,
`sp-mimari-web-spa`, `sp-mimari-masaustu`) kaldırıldı; 20 olumlu vakası çıkarıldı ve yerine
`sp-kod-dizin-yapisi` ile `sp-php-spa-donusumu` eklendi (5'er vaka; manuel beceri oldukları için
vaka metinleri beceri adını taşır). Katalog, meta ve testler yeni adlara çevrildi — 9 skill, 55 vaka:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=33) | %100 | %3 | %100 | %88 |
| heldout (n=22) | %95 | %0 | %100 | %82 |

Hüküm: **seviye 1** — doğru@5 %95 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%82) altında.
Kalan iki sapma mevcut otomatik beceri vakalarıdır: heldout'ta `sp-gorsel-tedarik-held2` eksik,
dev'de `sp-video-tedarik-dev3` çift öneri. Tetik ve açıklamalarda ayar yapılmadı.

## sp-gorsel-tedarik inceleme düzeltmeleri — 2027-01-02

`sp-gorsel-tedarik` gözden geçirildi: Pillow zorunlu hâle getirildi ve Pillow'suz yedek dallar
kaldırıldı; bozuk görsel/kesik dosya/piksel bombası tam çözümlemeyle reddediliyor, `atif_html`
yalnız güvenli http(s) bağlantılarını yazıyor, Wikimedia lisans kabulü sıkılaştırıldı
(`PD-USGov*`/`pd-*` elenir), `kaydet` lisans metni/URL'si Türkçe-İngilizce kısıtlara karşı taranıp
sınıfla çapraz doğrulanıyor, Unsplash tetikleyicisi zorunlu (`api.unsplash.com` allowlist),
`credits.json` bozukken komutlar duruyor (`--kurtar` ile yedekleme), `denetle` onaysız kayıtta
çıkış 8 veriyor, `--adet` sınırı ve yol çözümü düzeltildi; gövde 101 → 103 satır, açıklama
208 → 222 karakter oldu. Tetikler `görseli yükselt`, `görsel yükselt`, `çözünürlük yükselt`,
`düşük çözünürlüklü görsel`, `webp yap`, `webp'ye çevir`, `webp dönüştür`, `webp'ye dönüştür` ile
genişletildi; açıklamadan `webp yap` yerine `webp'ye çevir` kullanılarak video vakasıyla örtüşme
azaltıldı ve `sp-gorsel-tedarik-dev4` dev vakası eklendi — 9 skill, 56 vaka:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=34) | %100 | %0 | %100 | %88 |
| heldout (n=22) | %100 | %0 | %100 | %82 |

Hüküm: **seviye 1** — doğru@5 %100 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%82) altında.
Önceki iki sapma (`heldout` `sp-gorsel-tedarik-held2` eksik; `dev` `sp-video-tedarik-dev3` çift öneri)
bu turda kapandı; kalan sapma yok.

## sp-dizayn-uygulama birleşimi — 2027-01-02

`sp-dizayn-web-uygulama` ve `sp-dizayn-masaustu` tek beceride (`sp-dizayn-uygulama`) birleştirildi;
web ve masaüstü vakaları birleşik beceriye 3 dev + 2 heldout olarak taşındı (8 skill, 51 vaka).
Açıklama toplamı 499 → 447 token; tetik ve açıklamalarda ek ayar yapılmadı:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=31) | %100 | %0 | %100 | %87 |
| heldout (n=20) | %100 | %0 | %100 | %80 |

Hüküm: **seviye 1** — doğru@5 %100 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%87/%80) altında.

## sp-video-tedarik inceleme düzeltmeleri — 2027-01-02

`sp-video-tedarik` inceleme turu düzeltmeleri (24 bulgu + sadeleştirme) sonrası açıklama güncellendi
(`filigransız video` / `sessiz video` tetikleri eklendi); 2 dev negatif (YouTube/HLS, AI video üretimi) ve
1 dev sınır vakası (olumsuzlamalı stok video tedariki) eklendi (toplam 54 vaka). Tetiklerde ek ayar yapılmadı:

| Küme | Resolver doğru@5 | Resolver yanlış | Baz doğru@5 | Baz yanlış |
| --- | --- | --- | --- | --- |
| dev (n=34) | %100 | %0 | %100 | %85 |
| heldout (n=20) | %100 | %0 | %100 | %80 |

Hüküm: **seviye 1** — doğru@5 %100 ≥ %50 tabanı; yanlış tetik %0 ≤ %35 tavanı ve bazın (%85/%80) altında.
