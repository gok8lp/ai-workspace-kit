# Bağlam bütçesi ve context-guard

## Kısaca

Her oturum aynı notları modele yükleyerek açılır: hook ile `<vault>/memory/` içindeki hafıza notları
(Rules, Profile, Topics, Sessions, Log) ve AGENTS.md / CLAUDE.md. **Claude Code, hook'un eklediği bağlamı 10.000
karakterde keser.** O çizginin ötesi modele hiç ulaşmaz; en yeni devir notu genelde en son yüklendiği
için ilk kaybolan odur.

Birden fazla ajan bu notlara her gün ekleme yapar, notlar yalnız büyür. `context-guard` onları ölçer,
bütçe aşılınca oturumu bir kez durdurur ve **tek satır silmeden** küçültür:

```sh
context-guard check        # boyutlar, bütçeler, açılışın her nottan ne kadarını gösterdiği; çıkış 0 ok / 1 uyarı / 2 aşım
context-guard fix          # eski oturum kartları + konu tarihçesi -> arşiv klasörü (yedek, doğrulama, geri alma)
```

Ölçülenler: dosya başı karakter, bütçenin yüzdesi, tahmini token (karakter / 3,5), açılışın her nottan
gerçekten gösterdiği karakter (VISIBLE), AGENTS.md / CLAUDE.md / giriş sayfaları arasında tekrar eden talimat satırları ve
MEMORY.md satır sayısı.

---

## Oturum açılışında geçerli sınırlar

| Ne | Sınır | Kaynağı | Aşılınca |
|---|---|---|---|
| Hook'un eklediği bağlam (Claude Code) | 10.000 karakter | istemci | kesilir; kalanı sessizce düşer |
| context-guard açılış bütçesi | 8.000 (tüm hafıza notları) | `budgets.toml` | `check` aşım der, Stop hook bir kez hatırlatır |
| MEMORY.md | ilk 200 satır yüklenir | Claude Code otomatik hafıza | 200'den sonrası yüklenmez; bekçi 150'de uyarır |
| Skill'ler | yalnız ad + açıklama yüklenir | istemci | tam SKILL.md, skill kullanılınca yüklenir |
| MCP araç şemaları | ertelenir; çağrılana dek yalnız ad | istemci araç araması | tam şema gerektiğinde yüklenir |

Öntanımlı dosya bütçeleri (`tools/context-guard/budgets.toml`, kullanıcı değiştirebilir):

| Dosya | Bütçe | `fix` dokunur mu? |
|---|---|---|
| Rules.md | 800 | hayır, yalnız rapor |
| Profile.md | 2.500 | hayır, yalnız rapor |
| Topics.md | 2.000 | evet |
| Sessions.md | 1.500 | evet |
| Log.md | 400 | hayır, yalnız rapor |
| **Tüm hafıza notları** | **8.000** (sert sınır 10.000) | |
| AGENTS.md + CLAUDE.md + CLAUDE.local.md + global CLAUDE.md | 8.000 | hayır, yalnız rapor |
| MEMORY.md | 150 satır | hayır, yalnız rapor |

Yükleme önceliği (tahmini kesimin sırası da budur): Rules > Profile > Topics > Sessions > Log.

## Bütçeyi büyütmek neden çözüm değil

- 10.000 kesimi istemcide; hiçbir ayar onu kaydırmaz.
- Açılışta yüklenen her karakter her oturumda ve her turda ödenir, asıl işi modelin dikkatinden uzaklaştırır.
- Sorun boyut değil büyüme. 15k'ya çıkmış notlar 20k bütçeyle 25k'ya çıkar. Eski tarihçeyi arşivlemek
  onu vault içinde ve aranabilir tutar, ama her seferinde yüklemez.

## check

`context-guard check [--vault P] [--project P] [--json] [--config F]`

- Bütçe başına durum: `ok` ≤ %85, `warn` > %85, `over` > %100. Çıkış kodu en kötüsüdür.
- Açılış görünümü (VISIBLE sütunu): bir tahmindir ve öyle etiketlenir. 10.000 karakter öncelik sırasıyla
  doldurulur; sığmayan ilk not orada kesilir, sonrakiler düşer.
- Açılış durumu: kırpılan ya da düşen Rules/Profile/Topics/Sessions `over`; yalnız Log kırpılırsa `warn`.
- Tekrarlar: normalize edilmiş (madde işareti, numara, `*`, `` ` ``, büyük/küçük harf ve boşluk
  temizlenmiş) satırlardan iki ya da daha fazla talimat dosyasında geçenler; 24 karakterden kısalar
  sayılmaz. Giriş sayfalarını `[instructions] extra` altına ekleyin.
- `--project`, AGENTS.md / CLAUDE.md'si ölçülecek klasörü seçer (öntanımlı: vault). MEMORY.md
  `~/.claude/projects/<harf-rakam dışı karakterleri - olan proje yolu>/memory/MEMORY.md` yolunda aranır.

## fix

`context-guard fix [--dry-run] [--vault P] [--json]`

Yalnız bütçesinin %85'ini aşan dosyada çalışır ve yalnız metin taşır:

- **Sessions:** bütçenin %85'ine sığan en yeni tarihli oturum kartlarını (`## YYYY-MM-DD ...`) bırakır, en az
  birini her zaman; eski kartlar aynen `<arşiv>/Sessions-YYYY-MM.md` dosyasına (kartın ayı) gider.
  Kart olmayan bölümler yerinde kalır.
- **Topics:** her `### ` konu kartında en yeni tarihli `Status`/`Durum` satırını, en yeni
  `Next`/`Sonraki adım` satırını ve en yeni 2 tarihli günlük satırını (`- YYYY-MM-DD ...`) tutar; eskiler
  girintili devam satırlarıyla birlikte `<arşiv>/Topics-YYYY-MM.md` dosyasına (taşıma ayı) gider. Tarihsiz satırlar
  kalır. `## Closed` bölümündeki, başlığında `(Closed)` / `(Kapandı)` / `(Bitti)` / `(Done)` olan ya da
  en yeni durumu bu sözcüklerden biriyle başlayan kartlar tümüyle taşınır.
- **Profile / Rules / Log / talimat dosyaları:** hiç değişmez; elle düzenleme için listelenir.
- `hafiza ram --drain` (layered-agent-memory) da eski oturum kartlarını aynen taşır; ikisinden biri yeter.
- `<arşiv>`: not klasöründe zaten olan bir arşiv klasörü (`archive_dir_candidates`: `Arşiv`,
  `Archive`, `Arsiv`, `_arsiv`, `_archive`; büyük/küçük harf ve Unicode biçimi önemsiz), yoksa yeni
  `Archive/`. Var olan ay dosyalarına eklenir, üzerine yazılmaz.

Güvenlik sırası: not klasöründeki her Markdown dosyasını SHA-256 manifestiyle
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
yalnız değiştirdiğiniz anahtarları bırakın (`install.sh` yalnız `[notes] vault` içeren bir dosya yazar,
varsa üzerine yazmaz). Not başına dosya adları liste olduğu için başka adlar da çalışır
(ör. `names = ["Rules.md", "Kurallar.md"]`). Not klasörü `[notes] dir` (öntanımlı `memory`).
