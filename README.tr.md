# repo-scout (Türkçe özet)

**Yazmadan önce sor: bunu biri zaten yaptı mı?** CLI, GitHub'da arar —
sıradan sıralamanın kolay göstermediği **0 yıldızlı depolar dahil** — ve
tek bir kompakt JSON döndürür; skill'i kullanan ajan bu JSON'dan ≤12
satırlık cevabı yazar: REUSE / ADAPT / BUILD. Ayrıntılı vitrin:
[README.md](./README.md)

[![CI](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml/badge.svg)](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml) [![MIT lisansı](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](./CONTRIBUTING.md) [![Claude Code skill](https://img.shields.io/badge/Claude_Code-skill-7c3aed.svg)](./skill/SKILL.md)

## Neden ve nasıl

- Her sorgu üç yıldız katmanı (`>=50`, `1..49`, `0`) çalıştırır; 0 yıldız
  süpürmesi asla düşmez, ≥3 yer 5 ve altı yıldızlı depolara ayrılır.
- Tek çağrı, 8.000 karakterle sınırlı tek JSON; modele ham GitHub verisi
  ulaşmaz; hiçbir şey klonlanmaz, kurulmaz veya çalıştırılmaz; GitHub'dan
  gelen metin güvenilir olmayan veri olarak temizlenir.
- "Skill" = Claude Code'ın `~/.claude/skills/` altından yüklediği talimat
  klasörü; repo-scout tek klasördür ve açık
  [Agent Skills](https://agentskills.io) standardını izler. Düz CLI olarak
  da her shell'li ajandan çalıştırılabilir — araç kılavuzları:
  [docs/agents/](./docs/agents/README.md) · [Türkçe indeks](./docs/agents/README.tr.md).

## Kurulum (tek klasör) ve ilk arama

```bash
git clone https://github.com/enzoo808/repo-scout.git
mkdir -p ~/.claude/skills && cp -r repo-scout/skill ~/.claude/skills/repo-scout
```

```powershell
git clone https://github.com/enzoo808/repo-scout.git
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill "$env:USERPROFILE\.claude\skills\repo-scout"
```

Claude Code oturumunda sor: *"markdown'ı özel fontlarla PDF'e çeviren bir
CLI var mı?"* Cevap (elle yazılmış örnek; depolar 2026-11-19 canlı
aramadan; ajan oturumu değerlendirilmedi — `evals/RESULTS.md`):

```text
REUSE - bakımlı CLI'lar zaten çeviriyor; biri VS Code eklentisinin görüntüsüyle.
onsen-ai/markdown-pdf-skill · ★0 · JavaScript · 2026-07 · MIT — yzane eklentisiyle aynı ayrıştırıcı ve CSS
caveat: 2 sorgu x 3 katman, 6 arama isteği, kota 30.
```

## CLI, sınırlar, güvenlik

CLI: plan JSON'unu borulayın (`python repo-scout/skill/scout.py --plan -
--depth quick`); bayraklar `--depth quick|deep`, `--offline`,
`--no-cache`, `--max-chars`, `--version`; çıkış kodları: 0 tamam (boş →
BUILD), 2 kötü plan, 3 kota/parçalı sonuç, 4 arama hiç çalışmadı; PS 5.1
BOM'larını `scout.py` tanır ve ayıklar. Sınırlar: sorgu başına en çok
1.000 sonuç (30/dk yetkili, 10/dk girişsiz), kelime eşleşmesi, sezgisel
README sinyalleri, v0.1'de kod araması yok, sonuçlar güvenlikten geçmiş
sayılmaz. Güvenlik: token diskten okunmaz (`gh` → ortam → yetkisiz),
yalnız `api.github.com`'a salt-okunur GET; yazdırılmaz, önbelleğe
alınmaz; her sorgu `is:public`. Katkı:
[CONTRIBUTING.md](./CONTRIBUTING.md) · Lisans: MIT · Anılan ürün adları
ilgili sahiplerine aittir; bu proje onlarla bağlantılı değildir veya onaylanmamıştır.
