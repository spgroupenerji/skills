# Kanıt ve değerlendirme kılavuzu

Bu dosya `sp-kutuphane-ara` gövdesindeki kanıt merdiveni, aday sağlık denetimi ve karşılaştırma ölçütlerinin ayrıntısıdır. Çalışma anında sürüm, API, lisans ve güvenlik bilgileri resmî kaynaklardan yeniden doğrulanır; buradaki hiçbir ölçüt belirli bir araç veya sürüm iddiası taşımaz.

## 1. Kanıt merdiveni

Adayın bir yeteneği gerçekten sunduğunu göstermek için en güçlü elde edilebilir kanıt düzeyi kullanılır; düşük düzey açıkça etiketlenir.

| Düzey | Ad | Nedir | Ne sayılmaz |
| --- | --- | --- | --- |
| 1 | İddia (`claim`) | README, doküman, pazarlama sayfası, depo açıklaması, etiket, model kartı | Tek başına yetenek kanıtı değildir |
| 2 | Yapı (`structure`) | Depo düzeni, paket dışa aktarımları, örnekler, yapılandırma, adaptörler | Boş iskelet veya kullanılmayan dizin |
| 3 | Uygulama (`implementation`) | Kaynak dosya, giriş noktası, API işleyicisi, boru hattı, CLI bağlantısı | Yorum satırı, TODO, sahte stub |
| 4 | Çalıştırma (`execution`) | Testler, çalışan demo, yayımlanmış paket, release artefaktı, dağıtım yolu | Yalnız "çalışır" iddiası veya ekran görüntüsü |
| 5 | Benimsenme (`adoption`) | Yıldız, fork, indirme, issue hareketi, release ritmi, görünür kullanıcı | Yetenek kanıtı değil, ayrı bir sinyal |

**Kanıt kaydı kuralı:** Her ciddi aday için en az bir implementation/execution kanıtı ve tıklanabilir kaynak URL'si yazılır; erişilemeyen veya doğrulanamayan bilgi "doğrulanmalı" etiketiyle işaretlenir. İnceleme tarihi rapora eklenir.

**Düzey yükseltme:** README'de iddia edilen bir özellik için depo ağacında ilgili dosya/klasör aranır, giriş noktası ve 1–3 kaynak dosya okunur, varsa test veya release notu kontrol edilir. İddia kodda karşılık bulmuyorsa adayın o yeteneği yok sayılır.

## 2. Bulgu türü ve ölçüm

Her bulgu, nasıl bilindiğini açıkça taşır:

| Etiket | Ne demek | Örnek |
| --- | --- | --- |
| `ölçüldü` | Ürünü/paketi açıp değeri kendin ölçtün | paket/bundle boyutu, kurulum süresi, bağımlılık sayısı, bellek/gecikme, test sonucu |
| `kaynak koddan okundu` | Davranışı kaynak dosyada/entrypoint'te gördün | API yüzeyi, hata yolu, yapılandırma, durum yönetimi |
| `resmî dokümandan` | Sürüm notu, API referansı veya güvenlik duyurusu | sürüm, kırıcı değişiklik, lisans, desteklenen runtime |
| `ekran görüntüsünde` | Yalnız görünür davranışı gördün | arayüz akışı, durum gösterimi (UI işlerinde) |
| `iddia` | Yalnız README/pazarlama metni (kanıt düzeyi 1) | "10 kat daha hızlı" gibi doğrulanmamış iddia |

- **Nedeni al, görünüşü değil:** Bir seçim kendi kısıtları yüzünden işe yarar (ölçek, ekip büyüklüğü, lisans, ekosistem, kullanım sıklığı). Projen bu kısıtı paylaşmıyorsa detay aktarılmaz.
- **Hafıza nereye bakacağını söyler, ne gördüğünü değil:** Sürüm, boyut, gecikme veya API adı hatırlanmaz; açılır, ölçülür ya da kaynaktan okunur; okunamıyorsa "doğrulanmalı" yazılır.
- **Kesin değerler:** İlgili olanları aday başına yaz: sürüm, son release/commit tarihi, lisans, doğrudan/transitive bağımlılık sayısı, paket/bundle boyutu, kurulum/derleme süresi, varsa gecikme/bellek, test sayısı/kapsamı, açık kritik sorun sayısı.
- **Doğrulama sınırı:** Giriş/kayıt/ödeme arkasındaki ürünlerde yalnız açık doküman, changelog ve kamuya açık kaynak kullanılır; hesap açılmaz, form gönderilmez, ücret ödenmez. Erişilemeyen bilgi `doğrulanamayan` olarak yazılır ve yerine açılabilen bir referans konur.

## 3. Aday sağlık denetimi

Her aday için aşağıdaki maddeler işaretlenir; veri yoksa "veri yok" yazılır, tahmin edilmez.

### Bakım

- Son commit ve son release tarihi; son 12–24 ayda anlamlı hareket var mı?
- Arşivlenmiş, deprecated, EOL veya "bakım modunda" duyurusu var mı?
- Bakımcı sayısı ve yükü (tek bakımcı + uzun sessizlik risk işaretidir).
- Açık kritik sorunlar, kapatılmamış güvenlik bildirimleri ve yanıt süresi.
- Release ritmi ve kırıcı değişiklik geçmişi; sürüm notlarında göç yolu var mı?
- Küçük, kapsamı dar ve bitmiş bir kütüphanede düşük hareket tek başına ret nedeni değildir; kapsam ve güvenlik uyumu esastır.

### Güvenlik ve tedarik zinciri

- Bilinen CVE/OSV kayıtları ve güvenlik duyuruları; kritik açık kapatılmış mı?
- OpenSSF Scorecard veya eşdeğeri bakım/güvenlik sinyalleri.
- Resmî kayıt defterindeki paket adı ve namespace doğru mu (typosquatting/benzer ad riski)?
- Kurulum betikleri, yaşam döngüsü kancaları ve doğrudan/transitive bağımlılık sayısı.
- Paket imzası, provenance veya yayıncı doğrulaması varsa kaydedilir.
- Kritik ve kapatılmamış güvenlik açığı olan aday önerilmez.

### Lisans ve uyum

- Lisans açıkça yazılır; belirsiz veya çok lisanslıysa koşullar okunur.
- Ticari/kapalı projede MIT, Apache-2.0, BSD gibi izin verici lisanslar genellikle uygundur; GPL/AGPL/SSPL ve benzeri copyleft lisanslarda uyum riski ayrıca değerlendirilir.
- Transitive bağımlılıkların lisansı ve atıf yükümlülükleri kontrol edilir.
- Lisans uyumu hukuki görüş değildir; şüpheli durumda uyum/hukuk ekibine not düşülür.

### Proje uyumu ve maliyet

- Dil, runtime sürümü, platform, mimari ve mevcut bağımlılıklarla uyum.
- Entegrasyon maliyeti: kurulum, uyarlama, test, dokümantasyon, ekip öğrenme eğrisi.
- Operasyon maliyeti: ücret, altyapı, izleme, yükseltme, bakım yükü.
- Kilitlenme ve çıkış yolu: veri taşınabilirliği, standart dışı API yüzeyi, sağlayıcı değiştirme maliyeti.
- Aşırı karmaşıklık (overkill): ihtiyaçtan büyük kütüphane, kullanılmayan bağımlılık yığını, gereksiz soyutlama.

## 4. Karşılaştırma rubriği

Adaylar aynı eksenlerde karşılaştırılır; sayısal puan kullanılırsa ölçüt anlamı ve gerekçe görünür yazılır.

| Eksen | Değerlendirme sorusu |
| --- | --- |
| İhtiyaç uyumu | Gerekli yetenekleri kapsıyor mu; eksik blok hangisi? |
| Olgunluk ve bakım | Üretimde kullanılmış mı; bakım canlı mı; kırıcı değişiklik riski ne? |
| Güvenlik | Kritik açık, tedarik zinciri ve bakım güvenliği uygun mu? |
| Lisans | Projenin kullanım ve dağıtım modeliyle uyumlu mu? |
| Maliyet | Ücret + altyapı + geliştirme + bakım toplamı ne? |
| Entegrasyon | Mevcut sürüm/mimariyle ne kadar iş; geri alma zor mu? |
| Uzun vadeli karmaşıklık | Ekip bu bağımlılığı 1–2 yıl taşıyabilir mi? |
| Kilitlenme / çıkış | Değiştirme maliyeti ve veri taşınabilirliği ne? |

Yıldız, fork veya indirme sayısı tek başına puan değildir; benimsenme sütununda ayrı sinyal olarak gösterilir.

## 5. Arama kalıpları

Araştırma tek geniş sorguyla bırakılmaz; birden çok dar sorgu ve kaynak kullanılır.

- **Platform/standart:** Hedef dilin/platformun resmî standart kütüphanesi ve dokümanında aynı işi yapan API var mı?
- **Depo arama:** `site:github.com` ve `topic:` sorguları; "alternatives", "vs", "awesome" listeleri yalnız başlangıç fikri verir, kaynak incelemesiyle doğrulanır.
- **Kayıt defteri:** Resmî paket kayıt defterinde paket adı, sürüm geçmişi, indirme, bakımcı ve bağımlılıklar.
- **Güvenlik:** CVE/OSV/güvenlik duyurusu ve OpenSSF Scorecard veya eşdeğeri.
- **Resmî doküman:** Sürüm notları, göç rehberi, API referansı; sürüm proje runtime'ıyla karşılaştırılır.
- **Topluluk:** Issue, tartışma ve gerçek kullanım deneyimleri; iddialar kaynak kod/testle çapraz kontrol edilir.

**Gizlilik:** Özel/ticari fikir genel aramaya yazılmadan önce anonimleştirilir; müşteri adı, gizli iş kuralı, secret veya kişisel veri sorguya girmez.

## 6. BUILD kapısı kanıt şablonu

`SIFIRDAN_YAZ` önerisi şu başlıklarla kanıtlanır:

- **İncelenen adaylar:** En az 2–3 olgun aday; her biri için ret nedeni (kapsam, lisans, bakım, güvenlik, entegrasyon, ölçek/darboğaz) ve kanıt URL'si.
- **Native/standart yetersizliği:** Standart API veya 15–20 satırlık bakımı kolay çözüm neden yetmiyor?
- **Ayırt edici iş:** Kalan kısmın projeye özgü iş mantığı oranı ve neden dışarıdan alınamadığı.
- **Maliyet karşılaştırması:** Entegrasyon + bakım + lisans/operasyon maliyeti ile sıfırdan yazma maliyeti.
- **Risk:** En az 12–18 aylık bakım yükü, uç durumlar, güvenlik ve test yüzeyi; geri dönüş planı.

Bu maddelerden biri eksikse `SIFIRDAN_YAZ` yerine `KANIT_YETERSIZ` veya en yakın geçerli seçenek önerilir.

## 7. Kurgusal aday kartı örneği

Aşağıdaki değerler yalnız biçim örneğidir; gerçek bir öneri değildir ve doğrulanmalıdır:

```text
### OrnekKutuphane — vX.Y.Z (doğrulanmalı) | MIT (doğrulanmalı) | son sürüm: YYYY-AA (doğrulanmalı)
- Nedir / ne çözer: <tek cümle>
- ✅ Nerede uygun: <senaryo, ölçek, mimari>
- ❌ Nerede uygun değil: <aşırı karmaşık / darboğaz / lisans / bakım riski>
- Proje uyumu: <runtime sürümü, mimari, ekip>
- Kanıt: implementation — <URL> (incelendi: YYYY-AA-GG)
```
