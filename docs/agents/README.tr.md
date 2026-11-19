# repo-scout'un AI kodlama ajanlarıyla kullanımı (Türkçe indeks)

repo-scout düz bir Python CLI'ıdır: shell komutu çalıştırabilen her ajan
bunu çalıştırabilir. Araçtan araca değişen tek şey, ajanınıza bu komutu ne zaman
çağıracağını öğreten ince katmandır (skill klasörü, AGENTS.md parçası ya da
hiçbiri). Tam metin İngilizcedir; bu sayfa yalnızca yol gösterir.

## Hızlı başlangıç (ayrıntı: [generic.md](generic.md))

```powershell
git clone https://github.com/enzoo808/repo-scout.git
'{"intent":"markdown to PDF CLI","queries":[{"keywords":"markdown pdf cli"}]}' |
  python repo-scout\skill\scout.py --plan - --depth quick
```

Çıkan tek JSON: `meta` (ne oldu) + `cands` (adaylar). Cevap sözleşmesi:
1 satır REUSE/ADAPT/BUILD + en çok 8 depo (yalnız JSON'dakiler, birebir) +
son satırda kapsam uyarısı. Çıkış kodları: 0 tamam (boş sonuç da tamam), 2
kötü plan, 3 kota/parçalı sonuç, 4 arama hiç çalışmadı.

## Hangi sayfa?

- Ajanınız Agent Skills (`SKILL.md`) destekliyor mu? Klasörü kopyalayın:
  [Claude Code](claude-code.md) (`~/.claude/skills`), [Codex](codex.md)
  (`~/.agents/skills`), [OpenCode](opencode.md) (`.opencode/skills`),
  [Gemini CLI](gemini-cli.md) (`.gemini/skills`), [Cursor](cursor.md)
  (`.cursor/skills`), [GitHub Copilot](github-copilot.md)
  (`.github/skills`), [Windsurf](windsurf.md) (`.agents/skills`).
- Ajanınız `AGENTS.md` okuyor mu? Hazır parçayı yapıştırın:
  [integrations/agents-md/AGENTS.snippet.md](../../integrations/agents-md/AGENTS.snippet.md)
  ([Cline](cline.md), [Codex](codex.md), [OpenCode](opencode.md),
  [Windsurf](windsurf.md); [Gemini CLI](gemini-cli.md) bir yapı satırıyla).
- Aider için: parçayı `aider --read` ile yükleyin ([aider.md](aider.md)).
- Hiç ajan yok? [generic.md](generic.md) komutların kendisidir.

Ortak ön koşullar: Python 3.9+ (Windows `python`/`py`, Linux/macOS
`python3`); isteğe bağlı `gh` girişi veya `GH_TOKEN` (30/dk yetkili, 10/dk
girişsiz arama). Token yalnız `api.github.com`'a salt-okunur GET başlığında
gider; yazdırılmaz, günlülenmez, önbelleğe alınmaz; her sorgu `is:public`.
Uyumluluk matrisi ve güncel kaynaklar: [README.md](README.md).

Ürün adları ilgili sahiplerine aittir; bu proje onlarla bağlantılı değildir
veya onlar tarafından onaylanmamıştır.

Sources: https://github.com/enzoo808/repo-scout, read: 2026-11-19.
Status: document-based (not run here); komutların kendisi bu makinede
denendi - bkz. [generic.md](generic.md).
