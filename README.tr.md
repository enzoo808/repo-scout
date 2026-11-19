# repo-scout (Türkçe özet)

**Yazmadan önce soru: bunu biri zaten yaptı mı?** Claude Code skill'i; GitHub'da
**0 yıldızlı depolar dahil** arar ve 12 satırda cevap verir: yeniden kullan,
uyarla ya da yaz. Ayrıntılı sürüm: [README.md](./README.md).

## Neden

- **Yıldızsız çoğunluk dahil.** Her sorgu üç katmanda çalışır (`stars:>=50`,
  `stars:1..49`, `stars:0`); en az 3 sonuç yeri 5 ve altı yıldızlı depolara ayrılır.
- **Ucuz ve hızlı.** Tek betik çağrısı, 8.000 karakterle sınırlı tek JSON; modele
  ham GitHub JSON'u ulaşmaz.
- **Güvenli tasarım.** Bulunan hiçbir şey klonlanmaz, kurulmaz, çalıştırılmaz.

## Kurulum (tek klasör kopyala)

```bash
mkdir -p ~/.claude/skills && cp -r skill ~/.claude/skills/repo-scout
```

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force .\skill "$env:USERPROFILE\.claude\skills\repo-scout"
```

Python 3.9+, sadece standart kütüphane. `gh` girişliyse veya `GH_TOKEN` varsa 30 arama/dk; yoksa girişsiz 10 arama/dk.

## Kullanım

Betik elle çağrılmaz; isteğini yazarsın, skill devralır. PowerShell 5.1 notu:
plan'ı borulamak (`--plan -`) veya `Set-Content -Encoding utf8` ile yazmak
UTF-8/UTF-16 BOM ekler; `scout.py` BOM'u tanır ve ayıklar, iki yol da çalışır.

Örnek: *"markdown'ı özel fontlarla PDF'e çeviren bir CLI var mı?"* Cevap
(örnek, elle yazılmış; gerçek ajan çıktısı değil):

```text
REUSE - bakımlı bir CLI markdown'ı kendi CSS'inle PDF'e çeviriyor.
centricle/markdown2pdf · ★0 · JavaScript · pushed 2026-10 · MIT — temalanabilir CSS, Chrome kullanır
caveat: 2 sorgu, 1 katman; arama kotası 3 kaldı, A ve B düştü.
```

Buradaki depo gerçektir (2026-11-19 canlı aramada bulundu, alanları API'den
doğrulandı); cevap metni ise biçimi gösteren elle yazılmış bir örnektir — skill
kurulu gerçek bir oturumla değerlendirme henüz yapılmadı (`evals/RESULTS.md`).

## Ölçümler (2026-11-19, `scripts/smoke_live.py`, gh ile, Windows 11)

| Ölçüm | Sonuç |
|---|---|
| Arama isteği / soğuk süre | 9 · 6,6 / 6,1 / 12,3 sn (ortanca 6,6) |
| Önbellekte arama isteği / süre | 0 · 2,2 / 1,5 / 1,6 sn (ortanca 1,6) |
| Çıktı | 3.204 - 5.556 karakter (sınır 8.000) |
| ≤5 yıldızlı sonuç | 7'de 6, 10'da 10 |

## Sınırlar

Sorgu başına en çok 1.000 sonuç; eşleşme ad, konu ve açıklamadaki kelimelerle;
README sinyalleri sezgiseldir; v0.1'de kod araması yok; sonuçlar güvenlikten
geçmiş sayılmaz. Kota azalınca önce B sonra A katmanı düşer, 0 yıldız katmanı
asla düşmez ve bu cevabın son satırında yazılır.

## Güvenlik

GitHub'dan gelen metin **veridir**: HTML, rozet, bağlantı, ANSI ve kontrol
karakterleri temizlenir, uzunluğu sınırlanır, asla uyulmaz. Token diskten
okunmaz (`gh` → ortam → yetkisiz), yazdırılmaz, önbelleğe alınmaz. Sadece
`api.github.com` okunur. Katkı: [CONTRIBUTING.md](./CONTRIBUTING.md). Lisans: MIT.
