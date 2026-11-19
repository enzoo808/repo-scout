# repo-scout

<p align="center">
  <img src="docs/assets/hero.svg" alt="repo-scout banner: yazmadan önce mevcut GitHub depolarını bulur" width="1280">
</p>

**Yazmadan önce sor: bunu biri zaten yaptı mı?** Claude Code skill'i (açık [Agent Skills](https://agentskills.io) standardı) ve düz CLI; yazmaya başlamadan GitHub'da arar.

[![CI](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml/badge.svg)](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml) [![MIT lisansı](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](.github/workflows/ci.yml) [![Claude Code skill](https://img.shields.io/badge/Claude_Code-skill-7c3aed.svg)](skill/SKILL.md)

[Kurulum](#kurulum) · [Örnek](#örnek) · [Diğer ajanlar](docs/agents/README.md) · [English](README.md)

- GitHub'da senin için arar; yalnızca ilk sonuç sayfasını değil, popüler projeleri ve az bilinen iyi projeleri de öne çıkarır.
- 12 satır veya daha kısa bir cevapta net bir karar verir: **REUSE, ADAPT veya BUILD**, gerçek bağlantılarla.
- Tasarımı gereği güvenli: yalnızca herkese açık GitHub verisini okur; hiçbir şeyi indirmez veya çalıştırmaz.

## Örnek
<p align="center">
  <img src="docs/assets/terminal.svg" alt="repo-scout terminal çıktısı: gerçek depolarla tek kompakt JSON" width="800">
</p>
<p align="center"><sub>gerçek çıktı, canlı koşu 2026-11-19, kısaltıldı</sub></p>

## Kurulum
**Ön koşul:** Python 3.9+ (yalnız standart kütüphane) ve isteğe bağlı olarak oturum açmış `gh` CLI veya `GH_TOKEN`/`GITHUB_TOKEN` - arama kotasını 10'dan 30 istek/dakikaya çıkarır; ikisi olmadan da çalışır.

**1. Depoyu klonla**

```bash
git clone https://github.com/enzoo808/repo-scout.git
```
Git yok mu? Yeşil **Code** düğmesi > **Download ZIP** ile indir; açılan klasördeki skill klasörünü kopyala.

**2. Skill klasörünü kopyala** - komut tekrar çalıştırılırsa dosyaları yerinde yeniler, `repo-scout/repo-scout` oluşturmaz.

PowerShell (Windows):
```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills\repo-scout" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill\* "$env:USERPROFILE\.claude\skills\repo-scout"
```

macOS / Linux (bash veya zsh):
```bash
mkdir -p ~/.claude/skills/repo-scout
cp -r repo-scout/skill/. ~/.claude/skills/repo-scout/
```

**3. Claude Code'da sor** - herhangi bir projede yeni oturum aç:

> markdown'ı özel fontlarla PDF'e çeviren bir CLI var mı?

Çalıştığını şöyle anlarsın: Claude Code `python .../scout.py --plan ...` komutunu koşar ve `REUSE`, `ADAPT` veya `BUILD` ile gerçek depo satırları döndürür. `/repo-scout` ile de çağırabilirsin.

Başka ajan (Codex, OpenCode, Cursor, Copilot, ...) veya yalnız CLI mı? → [docs/agents/](docs/agents/README.md)

**Daha fazla:** [Nasıl çalışır](docs/how-it-works.md) · [`gh search repos` ile karşılaştırma](docs/comparison.md) · [Sınırlar ve güvenlik](docs/limits-and-privacy.md) · [SSS](docs/faq.md)

## Lisans
MIT - bkz. [LICENSE](LICENSE). Anılan ürün adları ilgili sahiplerine aittir; bu proje onlarla bağlantılı değildir veya onlar tarafından onaylanmamıştır.

repo-scout bir hafta sonu tekrar iş yapmanı engellediyse, bir yıldız başkalarının da bulmasına yardım eder.
