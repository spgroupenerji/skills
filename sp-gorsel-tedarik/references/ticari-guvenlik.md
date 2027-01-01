# Ticari Güvenlik, Lisans Sınıfları ve Onay Kapısı

Doğrulama tarihi: 2026-11-08; kod hizalama: 2027-01-02. Kaynaklar resmî API/lisans sayfalarıdır; kurallar ve sayfa içerikleri değişebilir, yayın öncesi yeniden doğrula.
Bu belge hukuki danışmanlık değildir; ticari kampanya, reklam, marka veya tanınabilir kişi içeren kullanımlarda avukata danış.

## 1. Temel ilke

Araç yalnız iki lisans sınıfını kullanır: **`kamu-mali`** (CC0 / Public Domain) ve **`serbest-ticari`** (Pexels, Pixabay, Unsplash özel lisansları). `kosullu` sınıf (CC-BY, CC-BY-SA, GFDL, ABD hükümet işi, `PD-USGov*` ve `pd-*` şablonları vb.) arama sonucunda **döndürülmez**; atıf/paylaşım koşulları ve belirsizlikleri yüzünden varsayılan ticari hatta girmez.

Telif lisansı temiz olsa bile **kişilik hakkı, marka hakkı ve özel mülk** ayrı risklerdir; bu yüzden her görsel `onayla --karar uygun` kaydı olmadan ticari sayfaya eklenmez. `kaydet` komutu Türkçe ve İngilizce ticari kısıt terimlerini (ör. "tüm hakları saklıdır", "izinsiz kullanılamaz", "ticari kullanım yasak", "yalnızca editoryal", "özel izin", "all rights reserved", "editorial", "by-nc") hem lisans metninde hem lisans URL'sinde arar; CC0/PD ve Pexels/Pixabay/Unsplash işaretlerini beyan edilen sınıfla çapraz doğrular ve uyuşmazlıkta çıkış 8 verir.

## 2. Kaynak lisans matrisi (doğrulanmış olgular)

| Kaynak | Lisans | Ticari | Atıf | Yerel kopya | Kritik sınır |
| --- | --- | --- | --- | --- | --- |
| Pexels | Pexels License | Evet | Gerekmez; API uygulamasında belirgin Pexels bağlantısı şart | Serbest | Değiştirilmemiş kopya satışı; stok/platform yeniden dağıtımı; onay iması yasak |
| Pixabay | Pixabay Content License | Evet | Gerekmez; API uygulamasında kaynak gösterimi beklenir | Serbest; **hotlink yasak** | Tek başına satış/dağıtım yasak; marka/logo ile ticari kullanım yasak; tanınabilir kişi sınırı |
| Unsplash | Unsplash License | Evet | **API'de zorunlu** (+UTM) | **Hotlink zorunlu**; yerel için açık kullanıcı kabulü | Değiştirilmeden satış; çekirdek deneyim klonlama; Unsplash+ ayrı lisans |
| Openverse | CC0 / PDM (süzülür) | Evet | Gerekmez | Serbest | Toplayıcıdır: orijinal kaynak ve lisans her kayıtta doğrulanır |
| Wikimedia Commons | CC0 / PD (süzülür) | Evet | Gerekmez (CC0/PD) | Serbest | Karışık lisans havuzu; yalnız sıkı CC0/PD geçer; kişilik hakkı saklı |

Ayrıntılı API/atıf davranışı: `kaynak-api-sozlesmesi.md`.

## 3. Kaynak bazlı kritik açıklamalar

- **Pexels:** "Attribution is not required" der; ancak API uygulamalarında belirgin bir Pexels bağlantısı beklenir (`atif_api_beklenir: true`, görünür atıf HTML'i üretilir). "Don't sell unaltered copies" ve "don't redistribute on stock/wallpaper platforms" yasakları; marka/logo ve tanınabilir kişi için izin gerekebilir. Lisans URL'si `credits.json` kaydına yazılır (`https://www.pexels.com/license/`).
- **Pixabay:** İçerik lisansı ticari kullanıma izin verir; "You cannot sell or distribute the Content on a Standalone basis" (baskı, poster, ürün, NFT). Marka/logo ile ticari kullanım açıkça yasak. Hotlink yasak: görsel indirilip barındırılmalı. Lisans URL'si `https://pixabay.com/service/license-summary/` olarak kaydedilir.
- **Unsplash:** Lisans atıf istemez; **API Guidelines** ise hotlink, görünür atıf + UTM ve indirme benzeri eylemde `links.download_location` tetikleyicisini ister. API kullanımında yerel kopya bu kural ile çelişebilir; araç varsayılan olarak hotlink önerir (`indir` yerine `ara` çıktısındaki `gorsel.indir` + `atif_html`), yerel indirmeyi yalnız `--yerel-kabul` ile yapar. Tetikleyici URL'si API hostu ile (`api.unsplash.com`) sınırlıdır; `download_location` eksikse indirme yapılmaz (çıkış 7). Unsplash+ / premium görseller standart lisans kapsamında değildir ve araç tarafından dışlanır.
- **Openverse:** CC0/PDM filtresi `license=cc0,pdm` ile istenir; her kayıtta `license` alanı yeniden doğrulanır. Kayıt `orijinal_kaynak` (`source`) ve `saglayici` (`provider`) alanlarıyla orijinal kaynağı gösterir; orijinal kaynağın ticari sınırları ayrıca geçerlidir. Lisans URL'si kayıttaki `license_url` değerinden alınır.
- **Wikimedia Commons:** Yalnız `extmetadata.License` değeri `cc0` veya `pd` olan ve `LicenseShortName` değeri `CC0`/`Public domain` ile uyumlu dosyalar kullanılır; `PD-USGov*`, `usgov`/`government work` içeren ve `pd-*` şablonlu lisanslar `kosullu` sayılıp elenir. `LicenseUrl` kayda yazılır. Kişi fotoğraflarında kişilik hakkı saklıdır.

### Tarayıcı yakalama

Tarayıcı yolu (`kaydet --yontem tarayici`) yalnız lisansı kaynak sayfada açıkça ticari kullanıma açık görsellerde kullanılır. Özgün varlık URL'si tercih edilir; ekran görüntüsü son çaredir ve `--yontem ekran-goruntusu` ile kaydedilir. Filigran, stok önizleme katmanı, editöryel/premium işaret, filtre/efekt veya AI ile üretilmiş/bozulmuş görsel kabul edilmez; filigran kaldırma veya kadraj dışına atma yasaktır. Kayıtta `sayfa_url`, `varlik_url`, zorunlu `lisans_url` ve doğrulama tarihi bulunur. Piksel büyütme Lanczos ile yapılır, yeni detay üretmez ve `buyutuldu: true` olarak işaretlenir. Ayrıntı: `tarayici-yakalama.md`.

## 4. İçerik riski heuristiği

Araç başlık, açıklama ve etiket metninde şu kategorileri **kelime sınırlı** eşleşmeyle arar ve `ticari.durum` üretir:

- `insan`: man, woman, person, people, child, face, portrait, group, team, hands, Türkçe karşılıkları (insan, kişi, çocuk, yüz, portre, grup, ekip, aile, eller).
- `marka`: logo, brand, trademark, billboard, storefront, bilinen marka adları, tabela, ürün.
- `eser`: painting, artwork, sculpture, mural, graffiti, statue, eser, heykel.
- `hassas`: silah, şiddet, kan, çıplaklık, uyuşturucu, sigara, alkol, kumar, siyaset, din, asker/polis, para, tıbbi karşılıkları.

Durumlar: `uygun` (metadata temiz), `manuel_dogrulama_gerekli` (risk terimi bulundu; hâlâ indirilebilir ama görsel denetim şart), `engelli` (indirilmez, çıkış 8).

Bu tarama **heuristiktir**: kelime sınırı sayesinde alt dize yanlış pozitifleri ("güneşli manzara", "kanepe", "surface" gibi) elenir; yine de kişiyi/logoyu tam yakalamaz ve seyrek yanlış negatif üretebilir. Nihai karar görsel denetimi ve kullanıcı sorumluluğudur.

## 5. Onay kapısı ve `credits.json`

Her indirme veya tarayıcı kaydı `credits.json` içine `ticari_durum: manuel_dogrulama_gerekli` ile yazılır. Ticari sayfaya eklemeden önce:

1. Görseli `read_image` ile aç; tanınabilir kişi/yüz, logo/marka, sanat eseri, özel mülk, hassas içerik, yanıltıcı bağlam yok mu?
2. Uygunsa: `onayla --kaynak <k> --id <id> --karar uygun --onaylayan "<ad>" --not "<denetim notu>"`.
3. Değilse: `--karar uygun-degil`; görsel kullanılmaz, yeni aday aranır.
4. Yalnız `ticari_durum: onaylandi` olan kayıt ticari sayfaya girer. `ticari_onay` alanı karar, onaylayan, tarih ve notu saklar. Onay; içerik özeti, sayfa URL'si, lisans adı/sınıfı/URL'si, varlık URL'si, fotoğrafçı/atıf veya yöntem değişirse otomatik sıfırlanır.

`denetle` komutu eksik dosyada çıkış 6, onaysız kayıtta çıkış 8, bozuk manifestte çıkış 6 verir; yayın öncesi çalıştırılır. Bozuk `credits.json` sessizce sıfırlanmaz: yalnız `--kurtar` bayrağı dosyayı `credits.json.bozuk-*` adıyla yedekleyip yeni manifest başlatır. Geçersiz kayıtlar atlanırken kullanıcıya sayı bildirilir; v1 manifest biçimi ilk okumada kalıcı olarak v2'ye göç ettirilir.

## 6. Denetim listesi

- [ ] Lisans sınıfı `kamu-mali` veya `serbest-ticari`; `kosullu` değil.
- [ ] Kaynakta premium/plus/editorial-only işaret yok.
- [ ] Filigran, stok önizleme katmanı, filtre/efekt yok; ekran görüntüsünde tarayıcı arayüzü/reklam kalıntısı yok.
- [ ] Tarayıcı kaydında `sayfa_url`, varsa `varlik_url`, zorunlu `lisans_url` ve doğrulama tarihi var.
- [ ] `buyutuldu` doğru işaretli; büyütme yeni detay vaat etmiyor; ekran görüntüsü `yontem: ekran-goruntusu`.
- [ ] Tanınabilir kişi/yüz yok; varsa ticari kullanım için izin durumu net.
- [ ] Logo, marka, tabela, ürün kimliği yok.
- [ ] Sanat eseri, heykel, mural, telifli tasarım yok.
- [ ] Özel mülk/ikonik yapı riski yok veya izin var.
- [ ] Hassas/uygunsuz bağlam yok; görsel sayfa bağlamına uygun.
- [ ] `credits.json`: lisans, lisans URL'si, kaynak sayfası, fotoğrafçı, dosyalar, `ticari_durum: onaylandi`, `ticari_onay` dolu.
- [ ] Görünür atıf/UTM (zorunlu kaynaklarda) ve hotlink/yerel kopya kararı bilinçli.
- [ ] `alt` metni yazıldı; `width`/`height` gerçek oran; LCP görseli eager.
- [ ] Ticari sınırlar: değiştirilmemiş satış yok, stok platformunda yeniden dağıtım yok, onay iması yok.

## 7. Sınırlar

- Anahtar kelime taraması ve görsel denetim hukuki garanti değildir; kişilik/marka hakkı ve özel mülk için izin kullanıcıya aittir.
- Lisanslar ve API koşulları değişebilir; kritik kararlar `doğrulanmalı` etiketiyle kullanıcıya bırakılır.
- ABD dışı yargı alanlarında kamu malı statüsü farklılaşabilir; uluslararası kampanyalarda hukuki görüş alın.
