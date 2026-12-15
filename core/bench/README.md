# Bench kayıtları

Ölçüm: `node core/sp-core.mjs bench [--gate]` — `cases.json` (53 vaka: skill başına 3 dev + 2 heldout
olumlu, 6 olumsuz, 2 sınır). Sayım: hit = beklenen skill birincil top-5 içinde; `composes`
pointer'ları nötr; beklenti dışı birincil öneri yanlış tetiktir. Baz çizgisi: 3×(ad token) +
1×(açıklama token) örtüşmesi, puan > 0 kapısı, en çok 5.
Kapı kuralı (spec §5.1): resolver doğru@5'te bazın ≥10 puan altında **veya** yanlış tetikte
≥10 puan üstündeyse seviye 0; yanlış tetik >%35 ise ayrıca seviye 0. Kapı heldout kümesiyle verilir;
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
