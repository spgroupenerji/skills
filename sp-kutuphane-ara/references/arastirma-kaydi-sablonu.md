# `sp-kutuphane-ara.md` araştırma kaydı şablonu

Proje kökünde tutulan `sp-kutuphane-ara.md` dosyası bu becerinin kalıcı çıktısıdır. Amaç: `pick-ui-library` benzeri hızlı bir seçim tablosu oluşturmak ve her araştırmanın kanıtını git geçmişinde izlenebilir kılmak. Dosya git tarafından izlenir; `.gitignore`'a eklenmez.

## Kurallar

- Araştırmaya başlamadan önce dosyayı oku; aynı ihtiyaç için güncel kayıt varsa yeniden araştırma yapma, sürüm/tarih doğrulamasıyla yetin.
- Yeni araştırma en alta `## YYYY-MM-DD — <konu>` başlığıyla eklenir; eski kayıtlar silinmez.
- Hızlı seçim tablosunda her karar bir satır; eski karar geçersizse satırın Durum sütunu `güncel değil (YYYY-MM-DD)` yapılır ve yeni satır eklenir.
- Her tablo satırı kaynak URL'si veya "doğrulanmalı" etiketi taşır; ölçülen değerler birimleriyle yazılır.
- Secret, token, kişisel veri ve gizli müşteri bilgisi yazılmaz.
- Dosya yoksa bu iskeletle oluşturulur; kullanıcı farklı bir ad/yol vermedikçe konum proje kökü ve ad `sp-kutuphane-ara.md`'dir.
- Proje git deposu değilse dosya yine çalışma dizinine yazılır ve "git izlemesi dışında" notu düşülür.

## Hızlı seçim tablosu

| İhtiyaç | Seçim | Karar | Tarih | Durum |
| --- | --- | --- | --- | --- |
| <kısa ihtiyaç> | <ad + sürüm + URL> | <KARAR_KODU> | <YYYY-MM-DD> | güncel |

## Araştırma kayıtları

### YYYY-MM-DD — <konu>

- **İhtiyaç:** <tek cümle + kısıtlar>
- **Karar:** `KARAR_KODU` — <tek cümle gerekçe>
- **Seçilen:** <ad + sürüm + URL> (ya da "yok")
- **Araştırma tarihi:** <YYYY-MM-DD>

#### Aday karşılaştırması

| Aday | Sürüm / lisans | Nerede uygun | Nerede uygun değil | Kanıt düzeyi | Sonuç |
| --- | --- | --- | --- | --- | --- |
| <aday> | <sürüm / lisans> | <güçlü yön> | <sınır / risk> | <kanıt + URL> | <karar> |

#### Bulgular

| Bulgu | Kim/nerede | Nasıl biliyorum | Bize etkisi |
| --- | --- | --- | --- |
| <bulgu> | <kaynak> | <ölçüldü / kaynak koddan okundu / resmî dokümandan / ekran görüntüsünde> | <etki> |

#### Atlananlar

- <iyi görünen ama uymayan aday/desen — nedeni>

#### Doğrulanamayanlar

- <erişilemeyen/görülemeyen bilgi — "doğrulanmalı">

#### Sonraki adım ve kararı değiştirecek şey

- **Sonraki adım:** <time-boxed spike / entegrasyon sınırı / ölçüm>
- **Kararı değiştirecek şey:** <hangi yeni kanıt kararı tersine çevirir>
