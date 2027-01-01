# Tarayıcıyla Görsel Tedarik

Bu belge araç rolüne ve sayfa bağlamında çalıştırılan betiklere göredir; çağrı protokolü ve parametreler çalışma anındaki araç yüzeyine bırakılır (agents-tr: günlük `ab`, sayfa içi betik/ölçüm/ekran görüntüsü `cd`; başka ortamda eşdeğer tarayıcı geliştirici araçları kullanılır).

Bu yol, API anahtarı olmayan veya konunun stok kaynaklarda bulunmadığı durumlarda kullanılır. Amaç, lisansı ticari kullanıma açık bir kaynaktan **özgün varlığı** almaktır; ekran görüntüsü son çaredir. Komutlarda `$BECERI` bu becerinin kurulu dizinidir (`~/.agents/skills/sp-gorsel-tedarik`); komutları proje kökünden çalıştır, başka dizindensen `--env-dosyasi <proje>/.env --klasor <proje>/assets/img` ver.

## 1. Ne zaman kullanılır

- Konu (ör. yerel bir gelenek, belirli bir yapı, ürün) CC0/PD stok kaynaklarda yoksa.
- Kaynak sayfada indirme düğmesi yoksa ama görsel doğrudan görüntülenebiliyorsa.
- API anahtarı yoksa ve kaynak sayfa ticari kullanıma izin veriyorsa.

Kullanılmaz:

- Lisansı belirsiz, editöryel, premium, "yalnız haber amaçlı" veya filigranlı sayfalarda.
- Google Görseller, Pinterest, Instagram gibi toplayıcı/önizleme yüzeylerinde (orijinal kaynak ve lisans doğrulanmadan).
- Filigranı kırpma, silme, bulanıklaştırma veya üstünü kapatma yoluyla.

## 2. Lisansı doğrula

1. Görselin **orijinal kaynak sayfasını** aç (toplayıcı sonuç sayfasını değil).
2. Sayfada açıkça şunlardan birini gör:
   - CC0 / Public Domain işareti, veya
   - Kaynağın kendi ticari lisansı (Pexels License, Pixabay Content License, Unsplash License gibi).
3. Lisans adını, lisans URL'sini ve sayfa URL'sini not et. Ticari sınırları `references/ticari-guvenlik.md` içinden kontrol et.
4. Emin değilsen görseli kullanma; `doğrulanmalı` olarak kullanıcıya bırak.

## 3. Özgün varlığı bul

Kaynak sayfayı tarayıcı aracıyla aç; sayfa zaten açıksa sekmeyi bul ve kullan. Sayfa yüklendikten sonra aday varlıkları sayfa bağlamında şu betikle çıkar:

```js
() => {
  const gorseller = [...document.images].map((img) => ({
    src: img.currentSrc || img.src,
    srcset: img.srcset || "",
    genislik: img.naturalWidth,
    yukseklik: img.naturalHeight,
    alt: img.alt || ""
  }));
  const arkaPlanlar = [...document.querySelectorAll("*")]
    .map((el) => getComputedStyle(el).backgroundImage)
    .filter((deger) => deger && deger !== "none");
  return { gorseller, arkaPlanlar };
}
```

- `srcset` içindeki en büyük adayı veya `currentSrc` değerini seç.
- Görselin gerçek boyutu `naturalWidth`/`naturalHeight`; sayfada küçültülmüş gösteriliyor olabilir.
- Aynı görselin birden çok kopyası varsa en büyük `naturalWidth` değerini vereni seç.
- `data:` veya `blob:` URL'leri doğrudan indirilemez; önce kaynak sayfadaki gerçek URL'yi bul.

## 4. İndirme yolu (tercih edilen)

Özgün varlık URL'sini `kaydet` ile indir:

```bash
python "$BECERI/scripts/gorsel_tedarik.py" kaydet \
  --url "https://.../gorsel.jpg" \
  --referer "https://.../kaynak-sayfa" \
  --sayfa-url "https://.../kaynak-sayfa" \
  --lisans "CC0 1.0" --lisans-sinifi kamu-mali \
  --lisans-url "https://creativecommons.org/publicdomain/zero/1.0/" \
  --ad "konya-surlari-gece" --genislikler 640,960,1440 --format webp
```

- `--referer` yalnız kaynağın normal tarayıcı isteğinde gönderdiği Referer'ı vermek için kullanılır; engel aşmak için sahte başlık üretme.
- `--lisans-url` zorunludur; lisans metni ve URL'si Türkçe/İngilizce ticari kısıt terimlerine karşı taranır, CC0/PD veya Pexels/Pixabay/Unsplash işaretleri beyan edilen `--lisans-sinifi` ile çapraz doğrulanır.
- İndirme boyutu `AZAMI_GORSEL_BAYT` (30 MB) ile sınırlıdır; daha büyük dosyada daha küçük varyantı seç.
- `kaydet` görseli Pillow ile tam çözümleyerek doğrular (bozuk/kesik dosya ve 100 MP üzeri piksel bombası reddedilir), ölçüyü okur ve `credits.json` kaydını `manuel_dogrulama_gerekli` olarak açar. Mevcut dosya geçerliyse yeniden kullanılır; bozuksa yeniden üretilir.

## 5. Ekran görüntüsü yolu (son çare)

Özgün varlık indirilemiyorsa (hotlink, oturum, canvas) ve lisans ticari kullanıma uygunsa:

1. Görseli kendi sekmesinde aç: varlık URL'sini yeni sekmede aç veya sayfadaki görseli yeni sekmede aç.
2. Görseli doğal boyutunda göster; gerekiyorsa görünüm alanını büyüt ve kaydırma çubuklarını kaldır.
3. Cihaz piksel oranını 2 (gerekirse 3) yap. DPR 2/3 ekran görüntüsü zaman aşımına düşerse DPR 1 ile al ve `kaydet --buyut` ile Lanczos büyüt; görsel kaydında `buyutuldu: true` işaretlenir.
4. Görsel öğesini sayfa içi betikle seç; görsel erişilebilirlik ağacında görünmüyorsa sayfa ekran görüntüsü al; kenar boşluklarını CSS ile sıfırla.
5. Ekran görüntüsünü `--kalite 95` webp olarak kaydet. Görsel öğesi seçilemiyorsa sayfa görüntüsü yeterlidir.
6. Sonucu `kaydet --dosya <yol> --yontem ekran-goruntusu --sayfa-url ... --varlik-url <görsel-url> --lisans ... --lisans-url ...` ile arşive ekle. Görselin URL'si bilinmiyorsa `--varlik-url` atlanır; sayfa URL'si yine zorunludur.

Kurallar:

- Kadraja tarayıcı arayüzü, çerez bandı, reklam, "önizleme" yazısı, filigran veya başka bir görselin parçası girmemeli.
- Sayfa görüntüsünü kırpmak için filigranı kadraj dışına atmak yasaktır; filigran varsa görsel elenir.
- Ekran görüntüsü, özgün varlığın yerine geçmez; `credits.json` içinde `yontem: ekran-goruntusu` olarak işaretlenir (özgün varlık `yontem: tarayici`).
- Renk yönetimi ve sıkıştırma kaynak sayfanın render'ına bağlıdır; mümkünse kaynak varlığı indir.

## 6. Piksel büyütme

Hedef genişlik kaynaktan büyükse (Pillow zorunlu):

```bash
python "$BECERI/scripts/gorsel_tedarik.py" kaydet ... --genislikler 1920,2560 --buyut
```

- Büyütme Lanczos enterpolasyonudur; **yeni detay üretmez**, yalnız piksel yoğunluğunu artırır.
- Çıktıda `buyutuldu: true` ve `kaynak_olcu` alanları yer alır; teslimde bu açıkça belirtilir.
- Pillow yoksa `--buyut` ve diğer görsel komutları çıkış `6` ile durur; sessizce kaynak boyutta devam edilmez.
- AI tabanlı büyütme/keskinleştirme (yeni detay uyduran modeller) bu aracın kapsamı dışındadır.

## 7. Denetim ve kayıt

1. `credits.json` kaydında `sayfa_url`, `varlik_url`, `lisans`, `lisans_sinifi`, `lisans_url`, `kaynak_olcu`, `buyutuldu`, `yontem` alanlarını kontrol et.
2. Görseli `read_image` ile aç; kişi/yüz, logo, sanat eseri, özel mülk, filigran, filtre/efekt ve hassas içerik yoksa `onayla --karar uygun --onaylayan "<ad>"` işle.
3. Sayfaya eklemeden önce `denetle` çalıştır; onaysız kayıtta çıkış 8, eksik dosyada çıkış 6 alırsan yayın yapma.
4. Görünür atıf gerekiyorsa `atif_html` alanını sayfaya uygula; Unsplash'te UTM ekle.

## 8. Hızlı denetim listesi

- [ ] Tarayıcı aracı/sarmalayıcı durumu doğrulandı; yokluk varsayılmadı.
- [ ] Lisans ticari kullanıma açık ve kaynak sayfada görünür.
- [ ] Kaynak sayfa URL'si ve lisans URL'si kayıtlı.
- [ ] Özgün varlık tercih edildi; ekran görüntüsü ise `yontem: ekran-goruntusu`.
- [ ] Filigran, önizleme katmanı, filtre/efekt, UI kalıntısı yok.
- [ ] Tanınabilir kişi/yüz, logo/marka, sanat eseri, özel mülk yok.
- [ ] Çözünürlük hedefe uygun; `buyutuldu` doğru işaretli.
- [ ] `credits.json` kaydı ve `onayla` kararı tamam; `denetle` temiz.
