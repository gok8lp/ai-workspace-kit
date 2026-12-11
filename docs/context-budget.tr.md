# Bağlam bütçesi ve context-guard

## Kısaca

Her oturum aynı notları modele yükleyerek açılır: hook ile companion notları (Rules, Core, Threads,
Last-Session, Journal) ve AGENTS.md / CLAUDE.md. **Claude Code, hook'un eklediği bağlamı 10.000
karakterde keser.** O çizginin ötesi modele hiç ulaşmaz; en yeni devir notu genelde en son yüklendiği
için ilk kaybolan odur.

Birden fazla ajan bu notlara her gün ekleme yapar, notlar yalnız büyür. `context-guard` onları ölçer,
bütçe aşılınca oturumu bir kez durdurur ve **tek satır silmeden** küçültür:

```sh
context-guard check        # boyutlar, bütçeler, açılışın her nottan ne kadarını gösterdiği; çıkış 0 ok / 1 uyarı / 2 aşım
context-guard fix          # eski Last-Session kartları + Threads tarihçesi -> arşiv klasörü (yedek, doğrulama, geri alma)
```

Ölçülenler: dosya başı karakter, bütçenin yüzdesi, tahmini token (karakter / 3,5), açılışın her nottan
gerçekten gösterdiği karakter (VISIBLE), AGENTS.md / CLAUDE.md / giriş sayfaları arasında tekrar eden talimat satırları ve
MEMORY.md satır sayısı.

---

## Oturum açılışında geçerli sınırlar

| Ne | Sınır | Kaynağı | Aşılınca |
|---|---|---|---|
| Hook'un eklediği bağlam (Claude Code) | 10.000 karakter | istemci | kesilir; kalanı sessizce düşer |
| Not köprüsünün açılış bütçesi | `--companion-context-chars`, ör. 9.000 | köprü ayarı | sonraki dosyalar kısalır ya da atlanır |
| context-guard açılış bütçesi | 8.000 (tüm companion notları) | `budgets.toml` | `check` aşım der, Stop hook bir kez hatırlatır |
| Mesaj başı bağlam | `--context-chars`, ≤ 4.000, öntanımlı 1.500 | köprü ayarı | arama sonuçları sığacak kadar kesilir |
| MEMORY.md | ilk 200 satır yüklenir | Claude Code otomatik hafıza | 200'den sonrası yüklenmez; bekçi 150'de uyarır |
| Skill'ler | yalnız ad + açıklama yüklenir | istemci | tam SKILL.md, skill kullanılınca yüklenir |
| MCP araç şemaları | ertelenir; çağrılana dek yalnız ad | istemci araç araması | tam şema gerektiğinde yüklenir |

Öntanımlı dosya bütçeleri (`tools/context-guard/budgets.toml`, kullanıcı değiştirebilir):

| Dosya | Bütçe | `fix` dokunur mu? |
|---|---|---|
| Rules (Rules.md / Kurallar.md) | 800 | hayır, yalnız rapor |
| Core.md | 2.500 | hayır, yalnız rapor |
| Threads.md | 2.000 | evet |
| Last-Session.md | 1.500 | evet |
| Journal.md | 400 | hayır, yalnız rapor |
| **Tüm companion notları** | **8.000** (sert sınır 10.000) | |
| AGENTS.md + CLAUDE.md + CLAUDE.local.md + global CLAUDE.md | 8.000 | hayır, yalnız rapor |
| MEMORY.md | 150 satır | hayır, yalnız rapor |

Yükleme önceliği (beyin doctor verisi yokken tahmini kesimin sırası da budur): Rules > Core > Threads > Last-Session > Journal.

## Bütçeyi büyütmek neden çözüm değil

- 10.000 kesimi istemcide; hiçbir ayar onu kaydırmaz.
- Açılışta yüklenen her karakter her oturumda ve her turda ödenir, asıl işi modelin dikkatinden uzaklaştırır.
- Sorun boyut değil büyüme. 15k'ya çıkmış notlar 20k bütçeyle 25k'ya çıkar. Eski tarihçeyi arşivlemek
  onu vault içinde ve aranabilir tutar, ama her seferinde yüklemez.

## check

`context-guard check [--vault P] [--project P] [--json] [--config F]`

- Bütçe başına durum: `ok` ≤ %85, `warn` > %85, `over` > %100. Çıkış kodu en kötüsüdür.
- Açılış görünümü (VISIBLE sütunu): vault'ta avenoxbeyin varsa (`beyin.py`), check
  `beyin.py --vault <vault> doctor --json` çalıştırır ve `companion_opening` değerini okur. Köprü açılış
  bütçesini notlara **pay** olarak dağıtır; sığmayan ilk notta kesip gerisini atmaz. 9.000 bütçeli gerçek
  bir örnek: Core 4.298 → 841 görünür, Kurallar 381 tam, Last-Session 3.054 → 1.332, Threads 7.557 → 3.636,
  Journal 123 tam. VISIBLE her notun `rendered_chars` değeridir.
  beyin yoksa (ya da doctor hata verir, zaman aşımına uğrar veya `companion_opening` vermezse) check
  tahmine düşer ve bunu "estimated" diye yazar: 10.000 karakter öncelik sırasıyla doldurulur, sığmayan ilk
  not orada kesilir, sonrakiler düşer.
- Açılış durumu: kırpılan ya da hiç gösterilmeyen Rules/Core/Threads/Last-Session `over`; yalnız Journal
  kırpılırsa `warn`; `client_units` (UTF-16 birimi, Claude Code'un saydığı) bütçeyi aşarsa `warn`.
- `[beyin] use_doctor = false` doctor'ı kapatır. Hook doctor'ı en fazla 3 saniye bekler.
- Tekrarlar: normalize edilmiş (madde işareti, numara, `*`, `` ` ``, büyük/küçük harf ve boşluk
  temizlenmiş) satırlardan iki ya da daha fazla talimat dosyasında geçenler; 24 karakterden kısalar
  sayılmaz. Giriş sayfalarını `[instructions] extra` altına ekleyin.
- `--project`, AGENTS.md / CLAUDE.md'si ölçülecek klasörü seçer (öntanımlı: vault). MEMORY.md
  `~/.claude/projects/<harf-rakam dışı karakterleri - olan proje yolu>/memory/MEMORY.md` yolunda aranır.

## fix

`context-guard fix [--dry-run] [--vault P] [--json]`

Yalnız bütçesinin %85'ini aşan dosyada çalışır ve yalnız metin taşır:

- **Last-Session:** bütçenin %85'ine sığan en yeni tarihli kartları (`## YYYY-MM-DD ...`) bırakır, en az
  birini her zaman; eski kartlar aynen `<arşiv>/Last-Session-YYYY-MM.md` dosyasına (kartın ayı) gider.
  Kart olmayan bölümler yerinde kalır.
- **Threads:** her `### ` thread'inde en yeni tarihli `Status`/`Durum` satırını, en yeni
  `Next`/`Sonraki adım` satırını ve en yeni 2 tarihli günlük satırını (`- YYYY-MM-DD ...`) tutar; eskiler
  girintili devam satırlarıyla birlikte `<arşiv>/Threads-YYYY-MM.md` dosyasına (taşıma ayı) gider. Tarihsiz satırlar
  kalır. `## Closed` bölümündeki, başlığında `(Closed)` / `(Kapandı)` / `(Bitti)` / `(Done)` olan ya da
  en yeni durumu bu sözcüklerden biriyle başlayan thread'ler tümüyle taşınır.
- **Core / Rules / Journal / talimat dosyaları:** hiç değişmez; elle düzenleme için listelenir.
- Vault'ta `beyin.py` (avenoxbeyin) varsa önce onun kayıpsız `companion-compact` komutu çalışır.
- `<arşiv>`: companion klasöründe zaten olan bir arşiv klasörü (`archive_dir_candidates`: `Arşiv`,
  `Archive`, `Arsiv`, `_arsiv`, `_archive`; büyük/küçük harf ve Unicode biçimi önemsiz), yoksa yeni
  `Archive/`. Var olan ay dosyalarına eklenir, üzerine yazılmaz.

Güvenlik sırası: companion klasöründeki her Markdown dosyasını SHA-256 manifestiyle
`~/.local/state/context-guard/backup-<zaman>/` altına kopyalar ve kopyayı doğrular; planlama sırasında
değişen dosya varsa durur; önce arşivleri, sonra kısalmış notları geçici dosya + rename ile yazar;
önceki her boş olmayan satırın hâlâ var olduğunu (kalan ya da arşivde) doğrular; `check`'i yeniden
çalıştırır. Bir satır eksikse, bir not büyüdüyse ya da bir şey hata verirse her dosya anlık görüntüden
geri yüklenir ve bu çalışmanın oluşturduğu dosyalar silinir (çıkış 3). `--dry-run` hiçbir şey yazmaz,
yedek bile almaz. İkinci çalıştırma hiçbir şeyi değiştirmez.

## hook

`context-guard hook --event Stop|SessionStart` Claude Code ve Codex için: SessionStart tek satır basar
(`context: 7.2k/8k ok`); Stop, bütçe aşıldığında oturum başına bir kez durdurup `fix` çalıştırmayı ya da
kartı kısaltmayı hatırlatır. `install.sh` ikisini de `~/.claude/settings.json` ve `~/.codex/hooks.json`
dosyalarına ekler; JSON `tools/context-guard/INTEGRATION.md` içinde.

## Haftalık çalıştırma

`tools/context-guard/schedulers/`: systemd kullanıcı zamanlayıcısı, macOS launchd plist, crontab satırı.
Her biri pazar sabahı önce `fix`, sonra `check` çalıştırır. `./install.sh --with-timer` zamanlayıcıyı
(Linux) ya da plist'i (macOS) kurar; `uninstall.sh` kaldırır.

## Ayarlar

`tools/context-guard/budgets.toml` dosyasını `~/.config/context-guard/budgets.toml` olarak kopyalayın ve
yalnız değiştirdiğiniz anahtarları bırakın (`install.sh` yalnız `[companion] vault` içeren bir dosya yazar,
varsa üzerine yazmaz). Not başına dosya adları liste olduğu için çevrilmiş adlar
(`Kurallar.md`) da çalışır.
