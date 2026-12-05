# Sanat Yönü ve Tasarım Paketi

> sp-dizayn-web-site gövde 3 ve 4'ün ayrıntısı: ziyaretçi işi, referans, konsept, tek dünya, kompozisyon, tipografi/palet, design package, treatment ve makine kalıpları.
> Sınır: barındırma, SEO, bütçe ve release kapıları sp-mimari-web-site ile kabul-kapilari alanındadır. Stil: şablonlarda saf Tailwind + Standalone CLI çıktısı; elle yazılmış `site.css`/:root, runtime Node ve CSS CDN'i yok; medya statik teslim edilir; araç/sürüm iddiası taşınmaz.

## 1. Ziyaretçinin işi ve bölüm sırası

1.1. Tasarımdan önce tek cümle yazılır: ziyaretçi buraya ne yapmaya geldi? Cümle bölüm sırasını belirler; süsleme değildir.
1.2. İş türü sırayı belirler: seçmek (seçenekler erken ve yan yana, gerçek veya başlangıç fiyatı), güvenmek (kişiler ve kanıt erken, yöntem sonra), mekânı hissetmek (hero taşır; sonra oda/menü/saat/konum), anlamak (sade "nedir", üç adım, maliyet), işi görmek (eser sayfayı doldurur, araya az söz girer).
1.3. Bölüm listesi etiketle değil cümleyle yazılır: "Odalar: her odanın manzarasını gösteren üç yan yana kart". Liste her landing sayfası gibi okunuyorsa ziyaretçi işine göre yeniden sıralanır.
1.4. Tek CTA çapası seçilir; her bölüm aynı çapaya akar. Mobil sıra ayrı doğrulanır: ilk üç bölüm aynı işi görüyor mu, sıra anlam kaybediyor mu.
1.5. Eksik malzeme varsayımı tek satırda yazılır; lorem ipsum ve uydurma içerik yasaktır.

## 2. Araştırma ve referans yöntemi

2.1. Üç-beş site incelenir; her biri için "hangi işi nasıl çözmüş" sorusuna tek cümle cevap yazılır. Ölçüt referans sayısı değil, çıkarılan ilkedir.
2.2. Alınan şey ilkedir: hiyerarşi, ritim, kanıt yerleşimi, tipografi kararı. Kompozisyon, metin ve görsel kopyalanmaz.
2.3. Referansın iş türü kendi iş türüyle karşılaştırılır; farklı işin çözümü doğrudan taşınmaz. Rekabet paritesi ile fark ayrılır; fark tek imzadan gelir.
2.4. Ağ yoksa yerel arşiv ve kullanıcı örnekleri kullanılır; erişilemeyen site referans sayılmaz. Kaynak ve erişim tarihi not edilir; hatırlanan izlenim kanıt değildir.
2.5. Gerçek olmayan referans, uydurma metrik ve marka dışı iddia kullanılmaz.

## 3. İki-üç konsept yönü ve seçim

3.1. Konsept sayısı iki veya üçtür; her biri gerçekten farklı dünya, fikir ve kompozisyon önerir. Aynı düzenin renk/font varyasyonu konsept değildir.
3.2. Her konsept tek paragrafla yazılır: dayandığı tek gerçek kelime, taşıyıcı görsel özne, imza öğe, zirve ve kapanış.
3.3. Her konsept "hero tek cümleyle heyecanlı anlatılabiliyor mu" testinden geçer; anlatılamıyorsa kamera süsüdür. Özgünlük testi: imza tedavi bir rakibe aynen taşınabiliyorsa kişilik yoktur.
3.4. Seçim ölçütleri: ziyaretçi işine hizmet, kanıtlanabilir fark, mevcut medya yeteneğiyle üretilebilirlik, telefon ve azaltılmış harekette ayakta kalma.
3.5. Seçim kullanıcıyla yapılır; onaylanan yön design package'a girer, diğerleri gerekçesiyle reddedilmiş olarak kayda geçer.
3.6. Konsept aşamasında tam medya üretimi yapılmaz; yön kanıtı erken treatment ile verilir. Yetenek sınırı gerçektir: zor detay (yüz, el, tanıdık ürün) araç yeteneği doğrulanmadan konseptin merkezine konmaz.

## 4. Tek dünya, tek imza, zirve ve kapanış

4.1. Tek dünya: palet, tipografi, ışık, malzeme ve hareket öznenin kendi dünyasından türetilir; sayfa ile hero aynı yerde geçiyormuş gibi okunur.
4.2. Tek imza: yalnız bu sitede olan bir öğe; kaldırıldığında sayfa değişmiyorsa o süstür. İmza öznenin işleyişinden doğar (rotayı izleyen çizgi, katlanan menü, sayan fiyat); hazır efekt listesi imza yerine geçmez.
4.3. Tek zirve: sayfanın en iyi görseli, en geniş alanı ve çevresindeki sessizlik tek ana ayrılır; genellikle hero sonu veya ilk alt bölüm.
4.4. Destek anlar ölçek ve yoğunluk farkıyla ilgiyi taşır; her bölüm aynı güçte olmaz. Tekrar yalnız karşılaştırma gerektiğinde kullanılır; komşu bölümlerin işi farklıdır.
4.5. Kapanış tasarlanır: son ekran CTA, marka cümlesi ve gerçek iletişim bilgisi taşır; artık footer kabul edilmez.
4.6. Dünya tutarlılığı telefon ve azaltılmış harekette de korunur; statik kompozisyon boşluk değil, tasarlanmış son durumdur.

## 5. Kompozisyon

5.1. Ölçek kontrastı bilinçlidir: büyük başlık ve görsel gerçek yer kaplar; altı ekran boşluk büyük başlığın gerekçesi değildir.
5.2. Ritim: komşu bölümler farklı iş görür. İfade, sinematik görsel, sabitlenmiş sahne, galeri, dizin ve sakin kanıt bölümü bir olasılık sözlüğüdür, zorunlu sıra değildir.
5.3. Yoğunluk dalgalanır: yoğun bölümün ardından nefes bölümü gelir; her bölüm aynı dolulukta olmaz. Asimetri, örtüşme, tam bleed ve ızgarayı kıran görsel yalnız özneyi güçlendiriyorsa kullanılır.
5.4. Her bölümün anlamlı odağı vardır: görülmeye değer bir şey, anlaşılır bir açıklama veya yapılacak bir eylem. Süs odak değildir.
5.5. Boşluk ölçeği 4px'in katıdır (Tailwind ayrık adımları: 4, 8, 12, 16, 24, 32, 48, 64, 96, 128). Başlık üstü boşluk altından büyüktür; standart içerik `<section>`'ları `py-8 md:py-12 lg:py-16` taşır, tam-bleed hero ve sinematik sahneler içeriğe göre boyutlanır.
5.6. Satırlar taban çizgisinde hizalanır; ortalanmış kutu yığını kompozisyon değildir. Derinlik örtüşme, yumuşak gölge, ince kenar ışığı ve ölçekten gelir; her şeye çerçeve koymak derinlik değildir.
5.7. Telefon karşılığı aynı anda çizilir; kırpma yeterli değilse 9:16 kompozisyon yeniden kurulur.
5.8. Her bölümün oturmuş kırpıntısı geniş, ultra geniş ve telefon genişliğinde denetlenir; tam sayfa küçük görüntü zayıf odağı gizler.

## 6. Tipografi ve palet rolleri

6.1. İki aile yeter: karakterli display ve sakin gövde; üçüncü yalnız küçük etiket için. Varsayılan sistem yüzü display olarak kullanılmaz; gerçek font dosyaları (italik dahil) teslim edilir, sahte eğik yasaktır.
6.2. Palet rolleri belirlenir (zemin, panel, ana metin, ikincil metin, çizgi, tek vurgu). Varsayılan olarak Tailwind yerleşik paletinden seçilir; yalnız müşteri brief'i zorunlu kurumsal renk dayatıyorsa derleme girişinde minimal `@theme` tokenı tanımlanır; tuval saf siyah veya saf beyaz olmaz.
6.3. Vurgu nadirdir: CTA, odak halkası ve bir-iki vurgu anı. Her yerde olan vurgu vurgu değildir.
6.4. Kontrast tabanı ölçülür: gövde metni 4,5:1, büyük metin ve kontrol kenarı 3:1.
6.5. Gövde `text-base`–`text-xl` (16–20 px) aralığında Tailwind ölçeğinden seçilir; satır uzunluğu `max-w-prose` (45–75 karakter), satır yüksekliği `leading-relaxed` (~1,5–1,65) olur.
6.6. Büyük başlıkta negatif, küçük etikette pozitif harf aralığı; tek sayısal tracking değeri her yüzü kurtarmaz. Koyu zeminde açık metin biraz daha hafif ağırlık, biraz daha aralık ve satır yüksekliği kullanır.
6.7. Metin görüntü üstündeyse okunabilirlik sistemi kurulur: yerel scrim, gerçek gölge ve en kötü kareye göre kontrast ölçümü.
6.8. Font sayısı ve bütçesi sp-mimari-web-site alanındadır; tasarım kararı bu sınıra uyar, sınırı esnetmez.

## 7. Design package alanları

7.1. Design package tek yaşayan belgedir; build onu birebir tüketir, yeniden yazmaz. Omurga: ziyaretçi işi, cümleyle bölüm listesi, imza, zirve ve destek anlar.
7.2. Önerme: öznenin dünyasından tek gerçek kelime veya fikir; her bölüm, etkileşim ve kapanış cümlesi bu fikre hizmet eder.
7.3. Stil sözleşmesi: doğrudan şablonlarda Tailwind sınıfları kullanılır; elle `:root` CSS dosyası tutulmaz; yalnız zorunlu marka rengi/fontu varsa minimal `@theme` bloğu eklenir.
7.4. Tipografi ve hareket: yüzler, ağırlıklar, ölçek ilişkisi, geniş/telefon satır kırılımları, her ana başlığın film işareti ve oturduğu okuma durumu.
7.5. Hero/film planı: önce bitiş (poster) karesi tasarlanır; açılış ve olay aynı dünyanın yeni çekimleridir; kelimeler için sakin bölge üretimden önce ayrılır; telefon için ayrı plan yazılır.
7.6. Alt bölüm outline: her bölümün amacı, kompozisyonu, görseli ve birebir metni; SSS gerçek itirazları alıcının sözüyle yanıtlar.
7.7. Birebir metin: paketteki her görünür satır aynen uygulanır; build yeniden yazmaz. Vektör katmanı: elle çizilen SVG motif, çizgi ve ayırıcılar ile soluk parçacıkların yeri; azaltılmış harekette son durum gösterilir.
7.8. Kanıt: erken treatment, seçilen yön, masaüstü/telefon kırpıntıları, işaret haritası, önce/sonra puanı ve açık sınırlar. Sayılar başlangıç değeridir; test sonucu değişirse güncellenir.
7.9. Sınırlar açık yazılır: fiziksel cihazda görülmediyse "doğrulanmalı"; e-posta teslimi ile site yayını ayrı durumlardır.

## 8. Erken görsel treatment ve onay kapıları

8.1. Yön yazıyla değil çalışan treatment ile gösterilir: gerçek tipografi ve amaçlanan hareketle hero, temsili bir alt bölüm ve telefon görünümü. Storyboard tablosu değildir; kullanıcı ölçeği, kompozisyonu, atmosferi ve hareketi bakarak yargılayabilmelidir.
8.2. Onaylı varlık treatment'a girer; geçici görsel etiketlenir ve nihai sadakat kanıtı sayılmaz.
8.3. Onaylanmadan geniş medya üretimine geçilmez; onaylar taşınır, yön veya kapsam maddi değişirse yeni onay alınır.
8.4. Kullanıcıya ölçek, atmosfer ve kompozisyon üç-beş cümleyle anlatılır; kullanıcıdan teknik doğrulama istenmez.
8.5. Bağımsız gözden geçiren varsa en zayıf hero dışı bölüm ve nedeni sorulur; yoksa eleştirel öz-inceleme kanıtla kaydedilir. Karşılaştırma yalnız maddi fark taşıyan alternatifle ve bir kez yapılır.
8.6. Ücretli araç, API anahtarı ve dış servis varsayılmaz; yetenek yoksa tasarlanmış statik yola düşülür ve kullanıcı bilgilendirilir.

## 9. Makine yapımı görünen kalıplar

9.1. Komşu iki bölüm aynı iskeleti kullanmaz: küçük etiket, büyük başlık, paragraf, aynı ızgara; aynı ikonlu kart sırası bölümden bölüme tekrar etmez.
9.2. Her bölüme numara, "aşağı kaydır" oku, gradient başlık, süs veya buton eklenmez; ritim tekrar ve süsle değil, ölçek ve yoğunluk farkıyla kurulur.
9.3. Uydurma sayı, müşteri logosu, yorum, ödül, dashboard veya canlı sayaç yoktur; kurgusal markada örnek içerik açıkça işaretlenir.
9.4. Varsayılan paletler ancak öznenin dünyası gerçekten oradaysa kullanılır: krem+serif+terra, siyaha yakın+asit yeşili, mor-mavi degrade, ince çizgi brutalizmi.
9.5. Emoji ikon, her yerde cam kart ve her şeyin ortalanması yoktur; stok yapay zekâ işaretleri (fazla parlak, dokusuz, tekrar eden yüz/el) kabul edilmez.
9.6. Aynı CTA farklı sözlerle tekrarlanmaz; bölüm boşluğu içerik yokluğunu gizlemek için kullanılmaz.

## Kaynak ve sınır

- Dayanak: 10k-websites tasarım, design-package, checklist ve prompt-law referansları; WCAG AA eşikleri (https://www.w3.org/TR/WCAG22/).
- Teknik kapılar ve bütçeler bu dosyada tekrarlanmaz; kabul-kapilari ve sp-mimari-web-site dosyalarına başvurulur. Araç, sağlayıcı ve sürüm adı gömülmez.
