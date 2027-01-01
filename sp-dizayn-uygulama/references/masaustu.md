# Masaüstü Token, Pencere ve Yerleşim Spesifikasyonları

> `sp-dizayn-uygulama` becerisinin masaüstü kolu eki. Tema token kategorileri, renk ve durum eşlemesi, ölçü-tipografi-hareket token kullanımı, platform bileşen ve ikon kataloğu kuralları; pencere modeli, yerleşim iskeleti, veri durumları, yıkıcı eylem akışı, kısayol geleneği ve doğrulama adımları.
> Doğrulama: bu dosya API imzası veya sürüm iddiası taşımaz; token alanları, bileşen varyantları, pencere seçenekleri ve hareket token değerleri çalışma anında resmî gpui-kit belgelerinden veya context7 üzerinden doğrulanır.

## 1. Token kategorileri

| Kategori | Ne taşır | Kural |
| --- | --- | --- |
| Renk: yüzey | panel, kart, arka plan | yüzey ve yüzey-üst ayrı token; açık yüzey üstüne açık yüzey yığılmaz |
| Renk: metin | gövde, soluk, ters | soluk metin de AA ölçülür |
| Renk: sınır | 1px kenar, ayırıcı | kalınlık artışı yalnız odak halkasında |
| Renk: vurgu | primary eylem, seçili durum | tek accent; ikinci accent yok |
| Renk: durum | başarı, uyarı, hata, bilgi | eşleme sabit |
| Yarıçap | bileşen ve katman köşeleri | token değerinden; sabit piksel yok |
| Boşluk | iç ve dış boşluk | 4'ün katı |
| Tipografi | punto, ağırlık, satır yüksekliği | token değerinden; serbest punto yok |
| Hareket | süre, eğri | token değerinden; serbest süre yok |

Token alanı yoksa değer ürün temasında tanımlanır; çağrı yerine palet değeri gömülmez. Tema erişimi için platformun tema erişim katmanı kapsamda tutulur; erişim yolunun adı çalışma anında doğrulanır.

## 2. Renk ve durum eşlemesi

| Rol | Eşleme | Sunum kuralı |
| --- | --- | --- |
| Başarı | emerald | metin + ikon |
| Uyarı | amber | metin + ikon |
| Hata | rose | metin + ikon + eylem önerisi |
| Bilgi | sky | metin + ikon |
| Primary eylem | vurgu token değeri | tek accent; ekranda tek primary |
| Seçili durum | vurgu token değeri | renk + işaret (ikon veya metin) |

- Aynı anlam için ikinci renk ailesi seçilmez.
- Açık ve koyu tema ayrı doğrulanır; bir temada eşiği geçmeyen çift yayınlanmaz.
- Durum metni Türkçe ve eyleme dönüktür; renk tek başına anlam taşımaz.

## 3. Boşluk ve ölçü token değerleri

| Kullanım | Aralık | Not |
| --- | --- | --- |
| Bileşen içi | 4/8/12 px | simetrik dikey dolgu |
| Grup içi | 8/12/16 px | ilişkili öğeler |
| Bölüm arası | 24/32/48 px | kavramsal ayrım |
| Pencere kenarı | 16/24/32 px | içerik kenara yapışmaz |

- Barem 4px; 4'ün katı olmayan ara değer yalnız tema token değerinde tanımlanır.
- Sabit ölçüde kırpma yok; esnek büyüme ve asgari sınır kullanılır.
- Pencere ve panel ölçüleri §10-§12'dedir.

## 4. Tipografi token değerleri

| Rol | Kural |
| --- | --- |
| Başlık | token puntosu + güçlü ağırlık; hiyerarşi ağırlıkla kurulur |
| Gövde | taban punto; satır yüksekliği token değerinden |
| Etiket | gövdeden küçük; orta ağırlık |
| Yardım metni | küçük punto; kontrast AA |
| Sayısal veri | eşit genişlikli rakam; sağa hizalı |

- Metne serbest punto veya piksel boyutu verilmez.
- İki-üç ağırlık yeterlidir; fazlası hiyerarşiyi bulanıklaştırır.
- Metin büyütmesinde düzen kırılmaz; uzun metin kırpılmaz.

## 5. Hareket token değerleri

| Token kategorisi | Kullanım | Kural |
| --- | --- | --- |
| Kısa süre | bası, vurgu, küçük geçiş | tema token değeri |
| Orta süre | panel ve katman açılışı | tema token değeri |
| Uzun süre | büyük düzen değişimi | nadir ve gerekçeli |
| Giriş/çıkış eğrisi | durum geçişleri | tema token değeri |
| Yay/momentum | sürükleme ve sıçrama | platform desteği doğrulanır |

- Serbest süre ve eğri yazılmaz; süre tema hareket token değerinden okunur.
- Azaltılmış harekette animasyon hedef duruma sıçrar.
- Animasyon tamamlanınca kare istemi durur; boşta kare istenmez.
- Kesin token adları ve süre değerleri için resmî belge doğrulanır; bu dosya API adı taşımaz.

## 6. Bileşen kullanım kuralları

| Bileşen | Zorunlu kural | Durumlar |
| --- | --- | --- |
| Buton | platform kataloğundan; varyant platformdan; etiket metni | varsayılan, hover, basılı, odak, devre dışı, yükleniyor |
| Girdi | görünür etiket; hata ve yardım metni alana bağlı | normal, odak, hata, devre dışı, salt-okunur |
| Tablo/liste | başlık tanımlı; sayısal kolon hizalı; yoğunluk boyut ölçeğiyle | yükleniyor, boş, hata, dolu |
| Modal/katman | yüzey-üst token değeri; odak tuzağı; çıkış yolu | açık, kapanıyor |
| Bildirim | tek kanal; durum rengi + metin + ikon | bilgi, başarı, hata |
| Menü/araç çubuğu | platform geleneği; kısayol etiketi görünür | açık, seçili, devre dışı |

- Standart kontrolü sıfırdan yazmak yasaktır; katalogda olmayan ihtiyaç önce katalog bileşeniyle çözülür.
- Bileşen rengi ve dolgusu elle geçersiz kılınmaz; varyant ve token kullanılır.
- Etkileşim hedefi en az 24x24 mantıksal pikseldir.
- Yükleme ve hata durumu metinle bildirilir; yalnız görsel gösterge yeterli değildir.

## 7. İkon kataloğu

- Tek ikon seti Lucide'dir; ikonlar yalnız platform varlık kataloğundan gelir.
- Yerel SVG, ikon fontu, sprite ve ikinci set yasaktır.
- İkon boyutu tipografi token değerinden türetilir; serbest piksel verilmez.
- Yalnız ikon taşıyan kontrol erişilebilir ad taşır; dekoratif ikon erişilebilirlik ağacından gizlenir.
- İkon yalnız anlam taşıdığında kullanılır; süs ikonu eklenmez.

## 8. Token genişletme akışı

1. Eksik rolü belirle: renk, yarıçap, boşluk, tipografi veya hareket.
2. Tema kaynağında alanın var olup olmadığını resmî belgeden doğrula.
3. Alan yoksa ürün temasında tanımla; çağrı yerine değer gömme.
4. Açık ve koyu temada değeri doğrula, kontrastı ölç.
5. Tanımı tek yerde tut; bileşenlerde tekrar tanımlama.

## 9. Doğrulama adımları

1. Sabit değer taraması: hex, rgb ve sabit süre/yarıçap aramaları boş döner.
2. Açık ve koyu tema görsel denetimi yapılır; kontrast ölçülür.
3. Bileşen envanteri çıkarılır: elle yazılmış kontrol kalmamıştır.
4. İkon denetimi yapılır: katalog dışı varlık yoktur.
5. Token, varyant ve hareket alanları resmî belge veya context7 ile doğrulanmıştır.

## 10. Pencere modeli

| Öğe | Kural |
| --- | --- |
| Asgari boyut | tanımlıdır; düzen bu boyuta kadar bozulmadan daralır |
| Başlangıç boyutu | asgari boyutun üstünde; ekran çalışma alanına sığar |
| Yeniden boyutlandırma | canlı ve sürekli; düzen akıcı biçimde yeniden akar |
| DPI değişimi | düzen bozulmaz; metin ve ikon keskin kalır |
| Pencere başlığı | uygulama + bölüm adı; Türkçe |

- Pencere seçenekleri platform API yüzeyinden verilir; seçenek adları çalışma anında doğrulanır.
- Ayrı pencere yalnız tanımlı akışta açılır; modal iş için yeni pencere açılmaz.
- Pencere kapanırken kaydedilmemiş değişiklik varsa onay istenir; sessiz veri kaybı yoktur.

## 11. Yerleşim iskeleti

Bölgeler: üst menü/araç çubuğu, sol gezinme, orta içerik, sağ bağlam paneli, alt durum çubuğu. Yalnız ihtiyaç duyulan bölge kurulur; boş bölge açılmaz.

- Orta içerik bölgesi büyür; gezinme ve panel bölgeleri asgari genişlikte ve yeniden boyutlandırılabilir.
- Bölünmüş panellerde kullanıcı oranı değiştirir; oran oturumlar arasında korunur.
- Kaydırma yalnız içerik bölgesinde olur; iç içe kaydırma alanı açılmaz.
- Bölge içi boşluk 16/24 px, bölgeler arası 24/32 px.
- Durum çubuğu bağlantı ve kısa durum bilgisi taşır; hata mesajı oraya tekrar yazılmaz (tek kanal).
- Araç çubuğu yalnız ekranın birincil eylemlerini taşır; ikincil eylemler menüye taşınır.

## 12. Pencere ve yerleşim durumları

| Durum | Görünüm | Kural |
| --- | --- | --- |
| Varsayılan | tüm bölgeler açık | odak içerik bölgesinde başlar |
| Asgari boyut | paneller katlanır; taşma yok | birincil görev erişilebilir kalır |
| Geniş ekran | içerik esner, okunabilir sütun korunur | boş alan doldurmak için sahte kart üretilmez |
| Odak kaybı | odak halkası korunur | durum renkleri ve metin solmaz |
| Ekran değişimi | yerleşim aynı kalır | bölgeler yeniden düzenlenmez |
| Salt-okunur | eylemler devre dışı | neden görünür metinle yazılır |

- Asgari boyutta yatay taşma ve kırpma olmaz; metin kaydırır veya alan büyür.
- Ekran değişiminde bölge sırası korunur; kullanıcı konumunu kaybetmez.

## 13. Veri durumları

| Durum | Gösterim | Eylem |
| --- | --- | --- |
| Yükleniyor | ilerleme metni veya iskelet; uzun işte iptal | iptal edilebilir işte iptal düğmesi |
| Boş | açıklama + tek birincil eylem | ilk kaydı oluştur |
| Hata | Türkçe, eyleme dönük mesaj; iç ayrıntı yok | yeniden dene |
| Çevrimdışı | kalıcı durum şeridi; son geçerli veri | yazma eylemleri devre dışı veya kuyruğa alınır |
| Salt-okunur | düzenleme eylemleri devre dışı | neden + yetki isteme yolu |

- Boş ekran bırakmak yasaktır; her durum tasarlanmış görünüme sahiptir.
- Yükleniyor durumu yanlışlıkla boş olarak gösterilmez; iki durum ayrıdır.
- Hata mesajı ne olduğunu ve ne yapılacağını söyler; yığın izi ve iç yol gösterilmez.
- Çevrimdışı yazma kuyruğa alınıyorsa kullanıcıya görünür ve geri alınabilir olur.

## 14. Yıkıcı eylem ve onay

- Geri alınamaz eylem ayrı vurgulu tehlikeli varyant ve onay diyaloğu ister.
- Onay metni sonucu Türkçe ve açık yazar; silinecek nesne ve kapsam belirtilir.
- Toplu işlemde etkilenen öğe sayısı gösterilir.
- Onay diyaloğunda odak güvenli seçenektedir; geri alınamaz eylem varsayılan değildir.
- Tek tıkla geri alınamaz silme yoktur; geri alma varsa süre ve kapsam belirtilir.
- Onay diyaloğu kapanınca odak tetikleyiciye döner.

## 15. Menü, kısayol ve platform geleneği

- macOS için cmd, Linux için ctrl gösterilir; kısayol etiketi menü öğesinde görünür.
- Kısayollar çakışmaz; kritik eylem klavyeyle erişilebilir.
- Menü ve araç çubuğu etiketleri Türkçedir; platform standart yerleşimi korunur.
- Kısayol etiketi biçimlendirilirken platform sembolleri kullanılır; metin karışık gösterilmez.

## 16. Metin, yerelleşme ve taşma

- Uzun açıklama ve yardım metni kırpılmadan okunur; kesip gizleme yoktur.
- Metin taşarsa alan büyür veya satır kaydırır; eksiltme yalnız tam metne erişim varken kullanılır.
- Sayı, tarih ve para Türkçe biçimde gösterilir; birimler ekran genelinde tutarlıdır.
- Hata mesajı alanı işaret eder ve ne yapılacağını söyler.
- Pencere başlığı ve bölüm başlıkları aynı adlandırma düzenini izler.

## 17. Doğrulama adımları

1. Pencere asgari boyuta indirilir; yatay taşma ve kırpma yoktur.
2. DPI %150 ve %200 değerlerinde düzen ve keskinlik kontrol edilir.
3. Bölünmüş panel oranı yeniden başlatma sonrası korunur.
4. Beş veri durumu gerçek veriyle açılır ve görüntüsü kayda geçirilir.
5. Yıkıcı eylem onay akışı klavyeyle tamamlanır; odak güvenli seçenektedir.
6. Menü kısayolları platforma göre doğru gösterilir.

## Kaynaklar

1. gpui-kit stil ve tema rehberi — https://gpui-kit.com/docs/style
2. gpui-kit varlık ve ikon rehberi — https://gpui-kit.com/docs/assets
3. gpui-kit tasarım ilkeleri — https://gpui-kit.com/docs/design-guides
4. gpui-kit kısayol rehberi — https://gpui-kit.com/docs/keybinding
5. WCAG 2.2 (W3C Recommendation, 12 Aralık 2024) — https://www.w3.org/TR/WCAG22/
