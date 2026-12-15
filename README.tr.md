[English](README.md) · [Türkçe](README.tr.md) · [Español](docs/i18n/README.es.md) · [Deutsch](docs/i18n/README.de.md) · [Français](docs/i18n/README.fr.md) · [Português](docs/i18n/README.pt.md) · [Русский](docs/i18n/README.ru.md) · [中文](docs/i18n/README.zh.md) · [日本語](docs/i18n/README.ja.md) · [العربية](docs/i18n/README.ar.md) · [हिन्दी](docs/i18n/README.hi.md)

# AI Workspace Kit

Terminalde AI kod asistanı (Claude Code, Codex, Gemini CLI) kullananlar için hazır bir çalışma düzeni. Asistanlara ortak bir hafıza, ortak kurallar ve ekip olarak çalışma yolu verir. Kendi bilgisayarında çalışır; sunucu gerekmez.

**Ne kazanırsın**
- İkinci beyin: asistanların oturum başında okuduğu, oturum sonunda güncellediği bir not klasörü. Böylece sonraki oturum öncekinde ne olduğunu bilir.
- Skill'ler: bir işin en iyi nasıl yapılacağını anlatan kısa rehberler (hata ayıklama, test, arayüz, inceleme...). Bir hook her mesaj için uygun olanı önerir.
- Ekip çalışması: bir asistan lider olup işin parçalarını diğerlerine verebilir; yerel bir mesaj panosu üzerinden konuşurlar.
- Ev kuralları: değiştirmeden önce yedek al, sonra doğrula, rapor yaz, sırları hiçbir yere yazma.

**Kimin için:** Linux ya da macOS'ta (Windows'ta WSL ile) Claude Code, Codex ya da Gemini CLI'dan en az birini kullanan herkes.

## 3 adımda kurulum

1. Kit'i indir:
   ```bash
   git clone https://github.com/gok8lp/ai-workspace-kit
   cd ai-workspace-kit
   ```
2. Hiçbir şeyi değiştirmeden dene (3. adımda kullanacağın seçeneklerin aynısını ver ki önizleme kurulumla aynı olsun):
   ```bash
   ./install.sh --lang tr --dry-run                          # ya da: ./install.sh --lang tr --dry-run --vault ~/Notlar/beyin
   ```
   Deneme çalıştırması hiçbir şey yazmaz, ama en son beyin sürümünü sormak için yine `api.github.com` adresine bağlanır (ağa hiç çıkmasın istersen `--no-brain` ekle).
3. Kur:
   ```bash
   ./install.sh --lang tr                          # vault: ~/ai-workspace/brain
   ./install.sh --lang tr --vault ~/Notlar/beyin   # ya da vault'un yerini sen seç
   ```
   `--vault KLASÖR` yalnız beynin ("vault": notların, beynin betikleri ve kit'in skill'leri) klasörünü seçer. Verilmezse vault `~/ai-workspace/brain` olur. Var olan bir vault'u gösterirsen kit ona eklenir; notların korunur.

**Kurulum nereye yazar** (dokunduğu tüm yerler):

| | Nerede | Ne |
|---|---|---|
| a | vault (`--vault`, varsayılan `~/ai-workspace/brain`) | upstream beyin (`beyin.py`, companion notları, `<vault>/.claude/` ve `<vault>/.codex/` içindeki hook'ları), `knowledge/`, `reports/`, `.agents/skills/` içinde kit skill'leri |
| b | çalışma klasörü (`~/ai-workspace/`, `--workspace` ile değişir) | `AGENTS.md`, `ONBOARDING.md`, `CLAUDE.md`, `templates/report.md`. Kendin değiştirdiğin dosya korunur; kit sürümü yanına `*.kit-new` olarak yazılır |
| c | AI istemcinin ayarları, yalnız ayar klasörü zaten olan istemciler için | Claude Code: `settings.json` içine hook kayıtları, `CLAUDE.md` içine kısa işaretçi bloğu, kullanıcı kapsamında iki MCP sunucusu (`context7`, `team-board`), `skills/` içine skill bağlantıları. Codex: `~/.codex/hooks.json`, `~/.codex/AGENTS.md` içine işaretçi bloğu, skill bağlantıları. Gemini/agy: `~/.gemini/GEMINI.md` içine işaretçi bloğu, skill bağlantıları |
| d | `~/.local/bin` | `brain-search`, `skill-sync`, `ai-limits`, `brain-maintenance`, `context-guard` komutları (bağlantı), ayrıca `~/.config/ai-workspace-kit/config.env` ve `~/.local/share/context-guard/` |
| e | durum ve ayar | `~/.local/state/ai-workspace-kit/` (yedekler ve kurulum kaydı), `~/.config/ai-workspace-kit/` (`config.env`, isteğe bağlı `models.json`), `~/.config/context-guard/` (bütçeler) |

Upstream beyin vault'a kendi istemci klasörlerini (`.kiro/`, `.omp/`, `.opencode/`, `.pi/`) ve bir masaüstü dosyası da ekler. **Klonlanan kit klasörünü yerinde bırak:** komutlar ve MCP kayıtları ona işaret eder; taşıman gerekirse önce `./uninstall.sh`, sonra taşı, sonra yeniden kur. `ai-limits` (`codexbar` üzerinden) `codex`'i başlatıp `~/.codex`'i oluşturabilir.

Değişen her dosyanın önce yedeği alınır (`~/.local/state/ai-workspace-kit/backup-<tarih>/`), kendi kayıtların korunur, `./uninstall.sh` yalnız kit'in eklediklerini kaldırır. Kit bir istemcinin ayar klasörünü hiç oluşturmaz: `codex` ya da `gemini`/`agy` kurulu ama `~/.codex` ya da `~/.gemini` henüz yoksa kurulum neyi atladığını yazar; o istemciyi bir kez başlat ve `./install.sh`'i tekrar çalıştır.

3. adımı çalıştırmadan önce bilmen gerekenler:
- **PATH:** komutlar `~/.local/bin` altına bağlanır. Bu klasör `PATH`'inde olmalı. `echo $PATH` çıktısında yoksa şu satırı `~/.bashrc` (ya da `~/.zshrc`) dosyasına ekle ve yeni bir terminal aç: `export PATH="$HOME/.local/bin:$PATH"`. Eksikse kurulum seni uyarır.
- **Claude ayar klasörü:** Claude ayarların başka bir yerdeyse kurulum `~/.claude` yerine `$CLAUDE_CONFIG_DIR` klasörünü kullanır. Kurmadan önce `echo $CLAUDE_CONFIG_DIR` ile bak.
- **Kurulum çıktısında "action needed: the brain added hook files":** (upstream kurulum buna `trust_review_required` der; tam JSON sonucu `~/.local/state/ai-workspace-kit/brain-install-result.json` dosyasında durur) upstream beyin vault'a hook dosyaları ekledi ya da değiştirdi; istemcin bunları çalıştırmadan önce bir kez onaylamalı. Claude Code: vault'ta `claude` başlat, klasör güven sorusunu kabul et. Codex: vault'ta `codex` başlat, hook'ları onayla (`/hooks`, "Trust all and continue"). Gemini/Antigravity: vault klasörüne güven. Sonra yeni oturum aç. Bu bir hata değildir.

Sonra AI istemcini vault klasöründe aç.

## İlk çalıştırma: çalıştığını kontrol et

Bu kontrolleri yeni bir terminalde çalıştır. Her biri ne görmen gerektiğini söyler. İlk üçü her istemci için geçerlidir; MCP satırları istemci başına birer tanedir: hangi istemcin varsa onun satırını kullan.

| Komut | Görmen gereken | Değilse |
|---|---|---|
| `skill-sync --check` | son satır `total missing: 0, broken: 0, indirect: 0`. `skipped: <klasör> (client not set up)` satırı yalnız o istemcinin henüz ayar klasörü olmadığını söyler | bir kez `skill-sync` çalıştır, sonra tekrar kontrol et |
| `context-guard check` | son satır `result: OK (exit 0)` | `WARN` ya da `OVER` oturum başı notlarının uzun olduğunu gösterir: `context-guard fix --dry-run` çalıştır |
| `brain-search "<bir notta yazdığın herhangi bir kelime>"` | eşleşen notlar (önce arama dizinini eşitler, yeni notlar da bulunur). Kurallar bulunmadı mı? `Kurallar` dene. Yeni, boş bir vault'ta düz metin aramasına (fallback) düşüldüğünü söyleyen bir not görürsün; bu normaldir | komut bulunamadı: `PATH`'i düzelt (yukarıda) |
| Claude Code: `claude mcp list` | listede `context7` ve `team-board` (kurulum ekler) | listede yoksa `uv` eksiktir; kur ve `./install.sh`'ı tekrar çalıştır |
| Codex: `codex mcp list` | `settings/codex-config.example.toml` içindekileri `~/.codex/config.toml` dosyasına kopyaladıktan sonra `context7` ve `team-board` (kurulum bu dosyayı düzenlemez) | listede yoksa kayıtları kopyala, `__KIT__` ve `__VAULT__` yerine kendi yollarını yaz |
| Gemini CLI: `gemini mcp list` (ya da `gemini` içinde `/mcp`); Antigravity: `agy mcp list` | `settings/gemini-mcp.example.json` içindekileri ekledikten sonra `context7` ve `team-board` (Gemini CLI: `~/.gemini/settings.json`; Antigravity: `~/.gemini/config/mcp_config.json`) | listede yoksa `mcpServers` bloğunu ekle, `__KIT__` ve `__VAULT__` yerine kendi yollarını yaz |

**team-board "Not checked" mı diyor?** İlk başta bu beklenir. Claude Code MCP sunucularını yalnız güvendiğin klasörlerde kontrol eder. Vault klasöründe bir kez `claude` aç (`cd ~/ai-workspace/brain && claude`), güven sorusunu kabul et, sonra `claude mcp list` komutunu tekrar çalıştır.

**Kurunca ne değişir:** asistanların her oturuma bir öncekinin notlarıyla başlar, her mesajda skill önerisi alır, aynı kurallara uyar ve beş yeni komutun olur: `brain-search`, `skill-sync`, `ai-limits`, `brain-maintenance`, `context-guard`. Kurulumun dokunduğu her dosyanın önce yedeği alınır; `./uninstall.sh` hepsini geri alır.

**Bağlam bütçesi bekçisi:** birkaç asistan her gün aynı oturum başı notlarına ekleme yapar; notlar istemci onları kesene kadar büyür ve en yeni devir notu kaybolur. Kit bu notları her oturum başında ölçer, bütçe aşılınca asistana bir kez hatırlatır ve eski tarihçeyi tek satır silmeden arşiv klasörüne taşır.

![Mimari](docs/architecture.svg)

---

# Detaylar

- [Dosya yapısı](#dosya-yapısı)
- [Beyin](#beyin)
- [Skill'ler ve skill yönlendirici](#skilller-ve-skill-yönlendirici)
- [Lider modu ve AI ekibi](#lider-modu-ve-ai-ekibi)
- [Ekip panosu MCP](#ekip-panosu-mcp)
- [Komutlar](#komutlar)
- [Bağlam bütçesi bekçisi](#bağlam-bütçesi-bekçisi)
- [Hook'lar](#hooklar)
- [Çalışma kuralları](#çalışma-kuralları)
- [Cihazlar arası eşitleme](#cihazlar-arası-eşitleme)
- [Kurulum seçenekleri, güncelleme, kaldırma](#kurulum-seçenekleri-güncelleme-kaldırma)
- [Sorun giderme](#sorun-giderme)
- [Bilinen eksikler](#bilinen-eksikler)
- [Üçüncü taraf lisansları](#üçüncü-taraf-lisansları)

## Dosya yapısı

```text
ai-workspace-kit/
  install.sh               kurulum (Linux, macOS)
  uninstall.sh             kurulumun yaptıklarını geri alır
  bin/                     ai-limits, brain-search, skill-sync, brain-maintenance (~/.local/bin'e bağlanır)
  skills/                  kit'in kendi skill'leri (<vault>/.agents/skills altına kopyalanır)
    skill-manager/         iş -> skill tablosu, skill yönlendirici hook, güncelleme ve ölçüm betikleri
    ai-team/               Claude Code / Codex / Gemini'yi alt ajan olarak çağırma, brain-search
    agent-orchestration/   lider modu, lider bekçisi, bitiş bekçisi, filo gözeticisi, lane kartları
    original-work/         AI slop'u olmadan yaratıcı iş
    brain-maintenance/     haftalık beyin bakımı
    brain-sync/            vault'un git ile eşitlenmesi, ortak Claude hafızası, zamanlayıcılar
    team-board/            team-board MCP'nin kullanımı
    context-budget/        ajanlar oturum başı notlarını nasıl kısa tutar (tools/context-guard ile birlikte)
  mcp/team-board/          yerel stdio MCP sunucusu (Python, SQLite)
  settings/                Claude Code, Codex, Gemini için örnek ayarlar
  templates/               AGENTS.md, ONBOARDING.md, CLAUDE.md, report.md, knowledge/ iskeleti
    tr/                    Türkçe sürümler
  scripts/                 third-party-skills.sh, merge_hooks.py, verify.sh
  docs/                    architecture.svg, workflow.svg, detay sayfaları, i18n/
  tools/context-guard/     context-guard: oturum başı notları için check / fix / hook (docs/context-budget.tr.md)
    cguard/                check, fix, hook, arşiv planı, yedekler
    schedulers/            haftalık systemd zamanlayıcısı, launchd plist, crontab satırı
    tests/                 birim testleri (scripts/verify.sh çalıştırır)
```

Kurulumdan sonra:

```text
~/ai-workspace/            çalışma alanı: AGENTS.md, ONBOARDING.md, CLAUDE.md, templates/report.md
~/ai-workspace/brain/      vault (beyin)
~/.config/ai-workspace-kit/config.env
~/.local/share/context-guard/              context-guard (komut: ~/.local/bin/context-guard)
~/.config/context-guard/budgets.toml       senin bütçelerin (bir kez yazılır, üzerine yazılmaz)
~/.local/state/ai-workspace-kit/backup-<tarih>/   değişen her dosyanın yedeği
```

## Beyin

Beyin aracı MIT lisanslı upstream proje [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin)'den gelir; bu depo onu kopyalamaz. Kurulum en son sürümü (`beyin-v3-X.Y.Z.zip`) indirir, SHA-256 dosyasıyla doğrular, sürümün `install_v3.py --vault <vault>` betiğini, ardından `beyin.py doctor` komutunu çalıştırır.

- **Companion** notları (konular, son oturum, temel bilgiler, kurallar): upstream oluşturur ve oturum başında yükler.
- **knowledge/**: kit `index.md`, `decisions.md`, `lessons.md`, `reports-index.md` ekler (yalnız yoksa).
- **reports/**: her kritik iş için bir rapor.
- **receipts/**: oturum sonunda `beyin.py receipt` yazar.

**Önce Türkçe adlar.** Upstream beyin, companion notları ve başlangıç skill'leri önce Türkçe yazılmıştır; İngilizce şablonlarla kursan bile vault'unda Türkçe dosya ve klasör adları görürsün. Başlıcaları (İngilizce karşılıklarıyla, yabancı ekip arkadaşları ve araçlar bu adları böyle anar):

| Gördüğün ad | Anlamı (İngilizce) |
|---|---|
| `🔮 850-Companion/` | companion klasörü: her oturum başında okunan notlar |
| `Kurallar.md` | Rules |
| `Kurallar-Detay.md` | kuralların tam metni (`Kurallar.md` kırpılırsa) |
| `Threads.md`, `Last-Session.md`, `Core.md`, `Journal.md` | açık konular, son oturum kartı, temel bilgiler, günlük (adları zaten İngilizce) |
| `Arşiv/` | Archive (eski tarihçe) |
| `🏰 300-Projects/<proje>/Kurallar.md` | tek bir projenin kuralları |
| `beyin`, `beyin-doktor`, `beyin-guncelle`, `beyin-kontrol`, `veri-cek` | beyin skill'leri: hafıza işi, sağlık kontrolü, güncelleme, hafıza denetimi, başka sohbet uygulamasının senin hakkında bildiklerini taşıma |

`context-guard` companion klasörünü adındaki `Companion` kelimesinden bulur ve hem `Rules.md` hem `Kurallar.md` adını kabul eder. Kit'in kendi notları ve skill'leri İngilizcedir; `--lang tr` Türkçe çalışma alanı şablonlarını verir.

İsteğe bağlı ek: [layered-agent-memory](https://github.com/gok8lp/layered-agent-memory) beynin üstüne puanlı, katmanlı bir hafıza koyar (puana göre açılış, bağlam bekçisi, gece uyku geçişi). Ayrı kurulur.

Ayrıntı: [docs/brain.md](docs/brain.md) (İngilizce).

## Skill'ler ve skill yönlendirici

Yeni bir kurulumda üç tür skill vardır, toplam 61:

| Tür | Sayı | Nereden gelir |
|---|---|---|
| Kit skill'leri | 8 | bu depo (`skills/`) |
| Beyin başlangıç skill'leri | 5 | upstream beyin kurulumu (`beyin*`, `veri-cek`); Türkçedir |
| Üçüncü taraf skill'ler | 48 | kendi depolarından sabit bir commit'te indirilir (lisans tablosuna bak); `--no-skills` ile atlanır |

`--no-skills` ile 13 skill olur. `skill-sync` hepsini `~/.claude/skills`, `~/.codex/skills` ve `~/.gemini/config/skills` altına bağlar.

Skill yönlendirici hook her mesajı okur ve uyan skill'leri önerir (İngilizce ve Türkçe anahtar kelimeler; kolayca genişletilir). Asistanı hiçbir zaman durdurmaz.

Ayrıntı: [docs/skills.md](docs/skills.md).

## Lider modu ve AI ekibi

"Lider ol" ya da "you are the lead" dersen oturum ekip lideri olur (`agent-orchestration`): plan yapar, her parça için lane kartı yazar, parçaları alt ajanlara verir (Claude, Codex, Gemini; hangisi kuruluysa) ve her sonucu farklı, taze bir ajana kontrol ettirir. Claude Code'da bunu bir hook zorlar: lider proje dosyalarını düzenleyemez, yalnız plan, rapor ve beyin notu yazar. "Lider modu kapat" bitirir.

Her alt ajan çağrısından önce `ai-limits --pick simple|medium|heavy|image|team` abonelik kullanımını (CodexBar CLI ile) okur ve yeri olan sağlayıcıyı seçer. Seviyelere göre model adları: `skills/agent-orchestration/references/models.md` ve `~/.config/ai-workspace-kit/models.json`.

| İstemci | Ne için | Yoksa |
|---|---|---|
| Claude Code | lider, kod, beyin bakımı | atlanır |
| Codex (`codex exec`) | kod, ikinci görüş | atlanır |
| Gemini CLI / Antigravity (`gemini`, `agy`) | uzun bağlam, ikinci görüş | atlanır |

## Ekip panosu MCP

`mcp/team-board` küçük bir yerel MCP sunucusudur (stdio, Python, `uv`). Araçlar ve argüman adları:

| Araç | Argümanlar |
|---|---|
| `send` | `to` (ajan adı ya da `all`), `topic`, `text`, `sender` (isteğe bağlı; varsayılan: bu istemcinin adı) |
| `inbox` | `who` (isteğe bağlı; varsayılan: bu istemci), `unread_only` (varsayılan true), `limit` (varsayılan 20) |
| `reply` | `message_id`, `text`, `sender` (isteğe bağlı) |
| `topics` | yok |
| `brain_search` | `query`, `limit` (varsayılan 5) |
| `read_note` | `path` (vault içinde) |

Örnek: `send(to="codex", topic="inceleme", text="~/proj içindeki farkı incele")`. Mesajlar `~/.local/share/team-board/team.db` dosyasında 90 gün tutulur. `read_note` vault dışına çıkamaz; `.claude`, `_archive`, `receipts` ve özel notları vermez. Kurulum ayrıca kütüphane belgeleri için [context7](https://context7.com)'yi kaydeder.

Ayrıntı: [docs/mcp.md](docs/mcp.md).

## Komutlar

| Komut | Ne yapar |
|---|---|
| `brain-search "<konu>"` | beyinde arar (gerekirse düz metin aramasına geçer) |
| `skill-sync [--check]` | vault skill'lerini her ajanın skill klasörüne bağlar |
| `ai-limits [--pick SEVİYE] [--json]` | abonelik kullanımı ve model seçimi |
| `brain-maintenance [--dry-run]` | bayat konu/görev, dizinsiz rapor, beyin sağlığı |
| `context-guard check\|fix\|hook` | oturum başı notlarının boyutu; aşağıya bak |

## Bağlam bütçesi bekçisi

İstemci her oturum başında companion notlarını (Kurallar, Core, Threads, Last-Session, Journal) ve AGENTS.md / CLAUDE.md'yi yükler; hook'un eklediği bağlamı 10.000 karakterde keser. `context-guard` bunları bütçe içinde tutar. Ayrıntı: [docs/context-budget.tr.md](docs/context-budget.tr.md).

```bash
context-guard check            # boyutlar, bütçeler, VISIBLE = açılışın gerçekten gösterdiği; çıkış 0 ok / 1 uyarı / 2 aşım
context-guard fix --dry-run    # fix'in neyi taşıyacağı; hiçbir şey yazmaz
context-guard fix              # eski Last-Session kartları + Threads tarihçesi -> arşiv klasörü (yedek, doğrulama, geri alma)
context-guard hook --event SessionStart|Stop   # aşağıdaki hook'lar kullanır
```

| Not | Bütçe | `fix` değiştirir mi? |
|---|---|---|
| Kurallar.md / Rules.md | 800 | hayır, yalnız rapor |
| Core.md | 2.500 | hayır, yalnız rapor |
| Threads.md | 2.000 | evet: kapanan thread'ler ve eski tarihli satırlar taşınır |
| Last-Session.md | 1.500 | evet: eski kartlar `Last-Session-YYYY-MM.md` dosyasına taşınır |
| Journal.md | 400 | hayır, yalnız rapor |
| tüm companion notları | 8.000 (istemci kesimi: 10.000) | |
| AGENTS.md + CLAUDE.md (+ global) | 8.000 | hayır, yalnız rapor |
| MEMORY.md | 150 satır (istemci 200 satır yükler) | hayır, yalnız rapor |

- Vault'ta avenoxbeyin varsa VISIBLE `beyin.py doctor --json` çıktısından gelir (köprü bütçesini notlara pay olarak dağıtır); yoksa check bir tahmin basar ve onu `estimated` diye etiketler.
- `fix` zaten var olan arşiv klasörünü kullanır (`Arşiv`, `Archive`, `_arsiv` ...; liste `budgets.toml` içinde), yoksa `Archive/` oluşturur.
- Hook'lar: SessionStart tek satır basar (`context: 7.2k/8k ok`); Stop, bütçe aşılınca oturum başına bir kez hatırlatır.
- `./install.sh --with-timer` her pazar `fix` + `check` de çalıştırır (systemd kullanıcı zamanlayıcısı ya da launchd).

## Hook'lar

| İstemci | Olay | Hook |
|---|---|---|
| Claude Code | UserPromptSubmit | lider bekçisi, skill yönlendirici |
| Claude Code | PreToolUse (Edit, Write, NotebookEdit) | lider bekçisi |
| Codex | UserPromptSubmit | skill yönlendirici |
| Codex | SessionStart, Stop | bitiş bekçisi (dosya değişip receipt yazılmadıysa bir kez hatırlatır) |
| Claude Code, Codex | SessionStart, Stop | context-guard (tek satırlık boyut raporu; bütçe aşılınca oturum başına bir hatırlatma) |

Beynin kendi hook'larını upstream, vault'un proje ayarlarına kurar. Kit kendi kayıtlarını `scripts/merge_hooks.py` ile ekler, senin hook'larına dokunmaz ve önce dosyanın yedeğini alır. Ayrıntı: [docs/hooks.md](docs/hooks.md).

## Çalışma kuralları

`templates/tr/AGENTS.md` (`--lang tr` ile) `~/ai-workspace/AGENTS.md` olur; yanında tek sayfalık `ONBOARDING.md` durur. `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` ve `~/.gemini/GEMINI.md` içindeki kısa bir işaretçi bloğu her oturumu oraya yönlendirir. Temel döngü:

1. kritik değişiklikten önce yedek al,
2. her seferinde bir adım değiştir,
3. her adımdan sonra doğrula,
4. hata olursa geri dön ve farklı bir yöntem dene,
5. rapor ve receipt yaz.

![İş akışı](docs/workflow.svg)

Ayrıntı: [docs/workflow.md](docs/workflow.md).

## Cihazlar arası eşitleme

İsteğe bağlı. Vault'u **özel (private)** bir git deposuna gönder ve `brain-sync` skill'ini kullan:

```bash
bash <vault>/.agents/skills/brain-sync/scripts/install-timer.sh <vault> --with-sync   # bu cihaz
bash <vault>/.agents/skills/brain-sync/scripts/setup-device.sh <uzak-url> <vault>     # yeni cihaz
python3 <vault>/.agents/skills/brain-sync/scripts/check.py --short                    # durum
```

2 dakikada bir commit atar, rebase ile çeker ve gönderir, 15 dakikada bir denetler. Asla zorla göndermez (force-push yok) ve takılmaz: çakışmada diğer cihazın sürümü kalır, seninki yanına `*.conflict-*` kopyası olarak saklanır ve gözden geçirmen için bildirilir; başka cihazda yazılan not geldiği anda aranabilir. Zamanlayıcılar saate göre çalışır, oturum geç açılsa da durmaz; denetim, sonraki çalışması olmayan zamanlayıcıyı sorun olarak bildirir. Claude Code hafıza klasörünü de cihazlar arasında paylaşabilir.

## Kurulum seçenekleri, güncelleme, kaldırma

```text
./install.sh [--workspace KLASÖR] [--vault KLASÖR] [--lang en|tr] [--dry-run]
             [--no-brain] [--no-skills] [--no-hooks] [--no-mcp] [--with-timer]
```

- **Tekrar çalıştırmak güvenli:** değişmeyen dosyalar atlanır. Çalışma alanında kendi yazdığın bir `AGENTS.md` varsa korunur; kit sürümü `AGENTS.md.kit-new` olarak kaydedilir.
- **Güncelleme:** `git pull && ./install.sh` (kit skill'lerini ve beyni en son sürüme günceller). Üçüncü taraf skill'ler: `scripts/third-party-skills.sh --vault <vault> --update`, ya da önce `skill-source-update --dry-run`.
- **Kaldırma:** önce `./uninstall.sh --dry-run`, sonra `./uninstall.sh`. Komut bağlantılarını (yerine geçtikleri dosyayı yedekten geri koyarak), kit hook kayıtlarını, işaretçi bloklarını, eklediği MCP kayıtlarını, context-guard'ı (zamanlayıcısıyla ve değiştirmediysen `budgets.toml` dosyasıyla), kurulumun kendisinin oluşturup yeniden boş kalan ayar/talimat dosyalarını ve ayar dosyasını kaldırır. Vault, notlar ve context-guard yedekleri kalır.
- **Kit'in kendisini denetle:** `scripts/verify.sh` (sözdizimi, testler, shellcheck, JSON/SVG, gizlilik taraması).

Gereksinimler: `bash`, `git`, `python3` 3.10+, `curl` ve `unzip` (beyin indirmesi). İsteğe bağlı: `uv` (team-board MCP), `codexbar` (`ai-limits`), `claude`, `codex`, `agy`/`gemini`.

## Sorun giderme

Sık durumlar (codexbar yok, Codex hook'ları çalışmıyor, lider modu engelliyor, team-board açılmıyor, eşitleme hataları): [docs/faq.md](docs/faq.md) (İngilizce).

## Bilinen eksikler

- context-guard'ın VISIBLE sütunu yalnız avenoxbeyin ile kesindir (`beyin.py doctor --json`); başka düzenlerde yükleme sırasına göre 10.000 karakterlik kesimin tahmini gösterilir.
- `fix` yalnız Last-Session kartlarını ve Threads satırlarını taşır. Bütçeyi aşan Core, Kurallar, Journal ve AGENTS.md / CLAUDE.md elle kısaltılmalı.
- Hook'lar `beyin.py doctor` çalıştırır (tipik vault'ta ~1 sn, en fazla 3 sn); daha yavaş doctor tahmine düşer.
- `--with-timer` Linux'ta (systemd kullanıcı zamanlayıcısı) denendi; macOS launchd yolu CI'da denenmedi.
- `uninstall.sh`, `~/.claude/skills` vb. içinde vault'u gösteren skill bağlantılarını bırakır; silme komutunu ekrana yazar.
- Gemini / Antigravity hook'ları otomatik kurulmaz (hook dosyası sürüme göre değişiyor); bkz. [docs/hooks.md](docs/hooks.md).

## Üçüncü taraf lisansları

Kit'in kendisi MIT lisanslıdır ([LICENSE](LICENSE)). Aşağıdakiler bu depoda **yoktur**; kurulum onları kaynağından indirir ve her biri kendi lisansını korur (deponun LICENSE dosyası her skill'in yanına kopyalanır).

| Kaynak | Lisans | Ne için |
|---|---|---|
| [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin) | MIT | beyin (`beyin.py`, companion, receipt) |
| [obra/superpowers](https://github.com/obra/superpowers) | MIT | brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents, systematic-debugging, test-driven-development, verification-before-completion, requesting/receiving-code-review, using-superpowers |
| [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 | frontend-design, webapp-testing, mcp-builder |
| [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides) | MIT | frontend-slides |
| [trailofbits/skills](https://github.com/trailofbits/skills) | CC-BY-SA-4.0 | static-analysis-semgrep, supply-chain-risk-auditor, firebase-apk-scanner, differential-review, modern-python, rust-review, sharp-edges, property-based-testing |
| [K-Dense-AI/claude-scientific-skills](https://github.com/K-Dense-AI/claude-scientific-skills) | MIT | scientific-writing |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | MIT | security-audit |
| [android/skills](https://github.com/android/skills) | Apache-2.0 | testing-setup, anr-audit-and-fix, android-permissions-security, android-intent-security, jetpack-compose-performance, r8-analyzer, edge-to-edge, agp-9-upgrade |
| [Kotlin/kotlin-agent-skills](https://github.com/Kotlin/kotlin-agent-skills) | Apache-2.0 | kotlin-tooling-agp9-migration, kotlin-tooling-java-to-kotlin |
| [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) | MIT | stack-diagram |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | ui-ux-pro-max |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT | ponytail |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | MIT | kotlin-patterns, kotlin-coroutines-flows, kotlin-testing, android-clean-architecture, python-patterns, python-testing, docker-patterns, search-first |
| [heydamir/unslop](https://github.com/heydamir/unslop) | CC-BY-4.0 | unslop |
| [erkamyaman/unslop-anything](https://github.com/erkamyaman/unslop-anything) | MIT | unslop-anything |
| [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) (`mcp`, uv ile) | MIT | team-board MCP sunucusu |
| [Context7](https://context7.com) | uzak servis | kütüphane belgeleri MCP'si |

Kesin commit'ler: `skills/skill-manager/references/skill-sources.json`. Lisanslar orada kayıtlı olduğu gibidir; bir şeyi yeniden dağıtmadan önce her deponun lisansına bak.
