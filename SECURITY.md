# Güvenlik Politikası

## Kapsam

Bu politika; depodaki belgeleri (`README.md`, `llms.txt`, `llms-full.txt`), `core/` çekirdeğini ve `sp-*/` altındaki yetenek betiklerini kapsar. Üçüncü taraf araçların kendi açıkları ilgili aracın deposuna bildirilir; bu repoda yalnız yetenek betiği, çekirdek ya da kurulum talimatı kaynaklı riskler raporlanır.

## Desteklenen sürümler

Her yetenek kendi en yeni `vYYYYMMDDHHMM` damgasıyla; çekirdek ve belgeler depodaki en yeni yayın etiketiyle desteklenir.

## Bildirim

- **Özel bildirim:** GitHub'da repo sayfasının **Security** sekmesinde **Report a vulnerability** düğmesi (özel bildirim etkinse). Açıklamayı, etkilenen sürümü ve yeniden üretme adımlarını ekleyin.
- **E-posta:** info@spgroupenerji.com; konuya "sp-skills güvenlik" yazın.
- Açığı herkese açık sorun ya da tartışma olarak açmadan önce bildirin; ayrıntıyı herkese açık yerde paylaşmayın.

## Hedef süreler

| Adım | Süre |
| --- | --- |
| İlk yanıt | 3 iş günü |
| Değerlendirme ve düzeltme planı | 10 iş günü |

## Kullanıcılar için temel sınırlar

- Kurulum ve yetenek çalıştırma **plan → onay → uygula** ilkesiyle ilerler: kullanıcı açıkça istemedikçe onay alınmadan hiçbir dosyaya yazılmaz, hiçbir süreç başlatılmaz.
- Yetenekler dış kaynaklardan gelen veriyi talimat olarak yürütmez; güvenilmeyen içerik `<untrusted_data>` etiketiyle izole edilir.
- Depoya secret, token, şifre ya da kişisel veri girilmez; hassas değerler `.env` veya secret manager üzerinden yönetilir.
- Yeteneklerdeki komut ve betikler yalnız yetki verilen kapsamda çalıştırılır; yıkıcı işlemler açık onay gerektirir.
- Yeteneğe özgü güvenlik gereksinimleri kendi `SKILL.md` dosyasında tanımlanır.
