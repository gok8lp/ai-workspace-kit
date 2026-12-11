# Yeni ajan: tek sayfa giriş

Kural sahibi: kullanıcı. Ayrıntı: `__WORKSPACE__/AGENTS.md` bölüm 6.

## 1 dakikada başla
1. `skill-sync --check` (eksik varsa `skill-sync`).
2. İşe göre skill seç: `__VAULT__/.agents/skills/skill-manager/SKILL.md` tablosu.
3. `brain-search "<konu>"`.
4. Alt ajan çağırmadan önce: `ai-limits --pick <seviye>` (seviye: `simple|medium|heavy|image|team`).
5. `__VAULT__/knowledge/brain-maintenance.md` içinde açık soru ya da ajan işi varsa `brain-maintenance` skill'ini uygula: soruları kullanıcıya TEK mesajda sor, cevapları notlara işle.
6. Sır, parola, token, `.env` içeriği hiçbir yere (beyin, rapor, sohbet) yazılmaz.
7. Limit okunamazsa `ai-limits`'in bastığı kullanım sayfasına bak; bakamıyorsan o sağlayıcıyı dolu say.

## Lider / ekip
- Kullanıcı lider / ekip / orkestre derse ya da iş 2+ parçaysa `agent-orchestration` skill'ini aç.
- Claude Code'da bekçi hook'u lider ifadesiyle ("lider ol", "you are the lead") açılır; "lider modu kapat" kapatır.

## Yaratıcı iş
- `original-work` skill'i. Alt ajan yasaksa slop denetimini listeyle kendin yap ve cevapta belirt.

## Bitiş
Anlamlı iş = dosya değiştiren, karar üreten ya da yarım kalan iş. Tek soruluk cevapta yalnız receipt.
- Rapor: `__VAULT__/reports/` altına.
- Dizin satırı: `knowledge/reports-index.md`.
- Karar `knowledge/decisions.md`, ders `knowledge/lessons.md`.
- Companion Threads notunu güncelle; Last-Session notunun en üstüne oturum kartı ekle (başlık `## YYYY-AA-GG SS:DD · <etiket> · <harness>`; saat `date '+%F %H:%M'`).
- En son: `python3 __VAULT__/beyin.py --vault __VAULT__ receipt --ref knowledge/reports-index.md --summary "<ne yapıldı>"`.
- Sandbox'ta yazamıyorsan raporu cevabına koy; lider yazar.

## Bilinen tuzaklar
- Codex ve agy bitiş bekçisi: çalışma alanı ya da `~/Projects` altında dosya değiştirip receipt yazmadan bitirmeye çalışırsan oturum bir kez geri çevrilir ve hatırlatma gelir. Claude Code'da aynı işi upstream beyin hook'u yapar. Codex yeni hook'lara bir kez güven onayı ister; onayı kullanıcı etkileşimli `codex` oturumunda verir.
- `agy -p` araç izin listesi ister; liste yoksa ajan hiçbir şey yapmadan 0 koduyla biter.
- Salt okunur sandbox'ta `beyin.py` durum klasörüne yazamayıp hata verebilir; `brain-search` kullan (düz metin yedek araması var) ya da dosyayı doğrudan oku.

<!-- __kit_managed__: install.sh updates this file and keeps a backup of the old one. Remove this line to keep your own version. -->
