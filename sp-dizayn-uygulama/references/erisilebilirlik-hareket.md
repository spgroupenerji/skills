# Erişilebilirlik ve Hareket Kontrol Listesi

> `sp-dizayn-uygulama` eki (web ve masaüstü ortak). WCAG 2.2 AA ölçütlerini, klavye/odak/duyuru desenlerini, kontrast/DPI ve hareket kontrolünü ölçülebilir adımlara çevirir.
> Doğrulama: WCAG 2.2 (W3C Recommendation, 12 Aralık 2024); MDN `prefers-reduced-motion`; platform erişilebilirlik ve animasyon davranışı çalışma anında resmî belgeden (gpui-kit vb.) doğrulanır; bu dosya API adı, imza ve sürüm iddiası taşımaz.

## 1. Bağlayıcı ölçütler

| Ölçüt | Seviye | Bu arayüzdeki karşılığı | Doğrulama |
| --- | --- | --- | --- |
| 1.3.1 Bilgi ve ilişkiler | A | başlık hiyerarşisi, `th scope`, `label for`; masaüstünde başlık ve etiket bağı | erişilebilirlik ağacı |
| 1.4.3 Kontrast (asgari) | AA | metin ≥4,5:1, büyük metin ≥3:1 | kontrast ölçer |
| 1.4.10 Yeniden akış | AA | web: 320px'te yatay gövde kaydırması yok | görünüm emülasyonu |
| 1.4.11 Bileşen kontrastı | AA | etkileşimli bileşen kenarı, ikon ve odak ≥3:1 | kontrast ölçer |
| 2.1.1 Klavye | A | tüm işlev klavyeyle erişilebilir | Tab turu |
| 2.4.3 Odak sırası | A | odak DOM/görsel okuma sırasını izler | klavye turu |
| 2.4.7 Görünür odak | AA | odak halkası her zeminde görünür | klavye turu |
| 2.4.11 Odak gizlenmemesi | AA | web: yapışkan üst çubuk ve sidebar odağı örtmez; masaüstü: odaklanan öğe kısmen görünür | kaydırmalı/küçük pencere turu |
| 2.5.8 Hedef boyutu | AA | web: ≥24x24 CSS px; masaüstü: ≥24x24 mantıksal piksel | ölçüm |
| 3.3.1 Hata tanımlama | A | hata alanı işaret eder, metin Türkçedir | form testi |
| 3.3.2 Etiketler | A | her kontrol görünür/erişilebilir etiketlidir | form/ağaç denetimi |
| 4.1.2 Ad, rol, değer | A | `aria-current`, `aria-sort`, `aria-busy`; masaüstünde ağaçta ad, rol ve değer doğrudur | erişilebilirlik ağacı |

Bu tablo asgari kümedir; eksik ölçüt WCAG 2.2 AA hedefini düşürür.

## 2. Klavye turu

1. Web: ilk Tab odağı "İçeriğe geç" bağlantısına gider; sidebar → üst çubuk → `<main>` sırası DOM sırasıyla ilerler ve her adımda odak görünürdür.
2. Masaüstü: sekme sırası menüden içeriğe, içerikten durum çubuğuna doğal sırayla ilerler; her adımda odak halkası görünürdür ve odak hiçbir öğede kaybolmaz.
3. Modal/katman açılınca odak içinde kalır (tuzak); ESC veya çıkış yolu kapatır ve odak tetikleyiciye döner.
4. Menü ok tuşlarıyla gezinir, Enter seçer, ESC kapatır.
5. Tablo sıralama başlığı Enter/Space ile çalışır; satır eylemleri erişilebilir adlıdır.
6. Form hatasında odak ilk hatalı alana taşınır; hata özeti varsa odaklanabilir özet gösterilir.
7. Birincil görev fare kullanılmadan tamamlanır; kaydırılan içerikte odaklanan öğe görünür alana kaydırılır.

## 3. Odak yönetimi

- Odak yalnız tanımlı durumlarda programatik taşınır: modal/katman açılış ve kapanışı, kısmi güncelleme, hata özeti, silme sonrası.
- Modal/katman kapanınca odak tetikleyiciye döner; silme sonrası odak silinen satırın komşusuna, liste boşsa boş durum başlığına gider.
- htmx kısmi değişiminde odak değişen bölgeye taşınır ve bölge `role="status"` ile duyurulur.
- Gizlenen öğe odakta bırakılmaz; devre dışı kontrol odaklanabilir kalıyorsa nedeni bildirilir.
- Kaydırmalı odaklamada öğe yapışkan çubuk altında kalmaz (`scroll-mt-16`); pencere yeniden boyutlandırılınca odaklanan öğe görünür alanda kalır.
- Odak halkası hiçbir durumda `outline-none` ile tek başına kaldırılmaz; yerine görünür `focus-visible:ring-*` konur; masaüstünde rengi temadan gelir ve yüksek kontrastlıdır.

## 4. Duyurular ve erişilebilirlik ağacı

| Durum | Web rolü | Politika |
| --- | --- | --- |
| Bilgi, başarı | `role="status"` | kibar duyuru; 5 sn sonra kapanır |
| Hata | `role="alert"` | acil duyuru; elle kapatılır |
| Yükleniyor | `aria-busy="true"` | bölge düzeyinde işaretlenir |
| İlerleme, sayaç | `role="status"` | metinle güncellenir |

- Aynı anda tek duyuru gösterilir; yığılma yoktur; başarı ve hata metni ekranda da görünür, yalnız ekran okuyucuya özel mesaj bırakılmaz.
- Her kontrol ad, rol ve değer taşır; yalnız ikonlu kontrol görünmez ad taşır; dekoratif görsel `alt=""` taşır; dekoratif ikon ağaçtan gizlenir.
- Başlıklar ve bölgeler ağaçta hiyerarşiyi doğru kurar; tablo başlıkları programatik tanımlıdır; durum değişimi ağaçta duyurulur (yalnız renk değişimi yeterli değildir).
- Salt-okunur ve devre dışı durumlar ağaçta neden bilgisiyle birlikte görünür.

## 5. Form hata deseni

- Web işaretleme örneği: references/web-bilesenler.md §6.2; etiket + `aria-invalid` + `aria-describedby` üçlüsü zorunludur.
- Hata metni alanın altında/yanında ve Türkçedir; hangi alanın, neden hatalı olduğunu söyler; zorunlu alan işareti metinle belirtilir, yıldız tek başına anlam taşımaz.
- Doğrulama hem istemcide hem sunucuda tekrarlanır; sunucu hatası da aynı deseni kullanır.
- Masaüstünde etiket ve hata alanı erişilebilirlik ağacında alana bağlıdır; hata alanı işaret eder ve ne yapılacağını söyler.

## 6. Kontrast ve DPI

- Metin ≥4,5:1; büyük metin, etkileşimli bileşen kenarı, odak halkası ve ikon ≥3:1.
- Açık ve koyu tema ayrı ölçülür; bir temada eşiği geçmeyen çift teslim edilmez.
- DPI değişiminde ölçüler mantıksal pikselde korunur; keskinlik kaybolmaz; yeniden boyutlandırmada düzen bozulmaz.
- Durum renkleri tek eşleme ile kullanılır; aynı anlam için ikinci renk ailesi seçilmez.

## 7. Hareket kontrolü

- Hareket yalnız değişimi açıklar; dekoratif, sürekli veya otomatik oynatılan animasyon yoktur.
- Web: süre 150ms, `ease-out`; yalnız `transform` ve `opacity` hareket eder; `active:scale-95` bası tepkisi tüm tıklanabilir buton ve kartlarda bulunur; animasyon kesintiye uğratılabilir.
- Web azaltılmış hareket: her hareketli öğe `motion-reduce:transition-none motion-reduce:transform-none motion-reduce:animate-none` taşır; JS animasyonu `matchMedia('(prefers-reduced-motion: reduce)')` ile atlanır; tarayıcı geliştirici araçlarının rendering panelinden "Emulate CSS prefers-reduced-motion: reduce" seçilerek doğrulanır.
- Masaüstü: süre ve eğri tema hareket token değerlerinden gelir, serbest süre yazılmaz; azaltılmış hareket tercihi açıkken animasyon hedef duruma sıçrar, ara değer gösterilmez; animasyon kesintiye uğratılabilir, yeni etkileşim mevcut animasyonu hedefe yönlendirir, tamamlanınca kare istemi durur, boşta kare istenmez.
- Yükleme göstergesi spinner + "Yükleniyor" metni + `aria-busy` taşır; durum yalnız spinner ile anlatılmaz.

## 8. Doğrulama adımları

1. Lighthouse erişilebilirlik denetimi (web) ve platform erişilebilirlik ağacı denetimi (masaüstü) çalıştırılır; ihlal yoktur.
2. §2 klavye turu tamamlanır; odak kaybolmaz, tuzak yalnız modalda/katmandadır.
3. 320px görünümde yatay gövde kaydırması yoktur (web); pencere asgari boyutta ve yüksek DPI'da düzen bozulmaz (masaüstü).
4. Kontrast ölçerle metin, kenar ve odak çiftleri ölçülür; eşik altı çift kalmamıştır.
5. Azaltılmış hareket emülasyonunda geçiş ve animasyon durur (web); animasyonlar hedef duruma sıçrar (masaüstü).
6. Ekran okuyucuyla modal, tablo ve durum duyurusu okunur; ad, rol ve değer doğrudur; hedef boyutlar ölçülür, WCAG 2.5.8 istisnaları kayda geçirilir.
7. Masaüstünde kare bütçesi release ölçümünde kayda geçirilir; boşta kare isteği yoktur.

## 9. Teslim kontrol listesi

- [ ] Sayfada tek `h1`/ekranda doğru başlık hiyerarşisi vardır; DOM/görsel okuma sırası tutarlıdır.
- [ ] Tüm etkileşim klavyeyle tamamlanır; odak görünür ve okuma sırasındadır.
- [ ] Odak tuzağı yalnız modalda/katmandadır; ESC/çıkış kapatır ve odak tetikleyiciye döner.
- [ ] Her form alanı görünür/erişilebilir etiketlidir; hata alana bağlıdır ve Türkçedir.
- [ ] Her tablo `th scope` ve sıralamada `aria-sort` taşır (web); tablo başlıkları programatik tanımlıdır (masaüstü).
- [ ] Yükleme, boş, hata ve çevrimdışı durumları tanımlıdır ve duyurulur.
- [ ] Metin ≥4,5:1, büyük metin ≥3:1, etkileşimli bileşen kenarı ve odak ≥3:1 kontrast sağlar; açık ve koyu tema ayrı ölçülmüştür.
- [ ] Etkileşim hedefleri ≥24x24 CSS px/mantıksal pikseldir; yapışkan çubuklar/pencereler odağı örtmez.
- [ ] 320px'te yatay gövde kaydırması yoktur (web); DPI değişiminde düzen ve keskinlik korunur (masaüstü).
- [ ] Azaltılmış harekette tüm geçişler durur; dekoratif animasyon ve boşta kare isteği yoktur.
- [ ] Tüm kullanıcı metinleri Türkçe imlâ ve yerelleşme denetiminden geçti.

## Kaynaklar

1. WCAG 2.2 (W3C Recommendation, 12 Aralık 2024) — https://www.w3.org/TR/WCAG22/
2. `prefers-reduced-motion` — https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
3. gpui-kit erişilebilirlik rehberi — https://gpui-kit.com/docs/accessibility
4. gpui-kit animasyon rehberi — https://gpui-kit.com/docs/animation
