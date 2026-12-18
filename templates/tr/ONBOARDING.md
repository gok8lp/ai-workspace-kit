# Yeni ajan: tek sayfa giriş

Kural sahibi: kullanıcı. Ayrıntı: `__WORKSPACE__/AGENTS.md` bölüm 6.

## 1 dakikada başla
1. `skill-sync --check` (eksik varsa `skill-sync`).
2. İşe göre skill seç: `__VAULT__/.agents/skills/skill-manager/SKILL.md` tablosu.
3. `brain-search "<konu>"`.
4. Alt ajan çağırmadan önce: `ai-limits --pick <seviye>` (seviye: `simple|medium|heavy|image|team`).
5. `__VAULT__/knowledge/brain-maintenance.md` içinde açık soru ya da ajan işi varsa `brain-maintenance` skill'ini uygula: soruları kullanıcıya TEK mesajda sor, cevapları notlara işle.
6. Sır, parola, token, `.env` içeriği hiçbir yere (vault, rapor, sohbet) yazılmaz.
7. Limit okunamazsa `ai-limits`'in bastığı kullanım sayfasına bak; bakamıyorsan o sağlayıcıyı dolu say.

## Lider / ekip
- Kullanıcı lider / ekip / orkestre derse ya da iş 2+ parçaysa `agent-orchestration` skill'ini aç.
- Claude Code'da bekçi hook'u lider ifadesiyle ("lider ol", "you are the lead") açılır; "lider modu kapat" kapatır.

## Yaratıcı iş
- `original-work` skill'i. Alt ajan yasaksa slop denetimini listeyle kendin yap ve cevapta belirt.

## Bitiş
Anlamlı iş = dosya değiştiren, karar üreten ya da yarım kalan iş. Tek soruluk cevap kayıt istemez.
- Rapor: `__VAULT__/reports/` altına.
- Dizin satırı: `knowledge/reports-index.md`.
- `memory/Sessions.md` en üstüne oturum kartı (başlık `## YYYY-AA-GG SS:DD · <etiket> · <oturum kimliği>`; saat `date '+%F %H:%M'`; ilk satır `- Ajan: <istemci/hesap adı>`; oturum kimliği yoksa istemci adı, ör. `· codex`, uydurma).
- Karar `knowledge/decisions.md`, ders `knowledge/lessons.md`.
- Açık iş: `memory/Topics.md` içindeki konu kartı ya da `knowledge/tasks.md` dosyasına bir satır.
- Kalıcı bilgi: `hafiza write --topic "<konu>" --text "<bilgi>" --source <rapor yolu>`.
- Sandbox'ta yazamıyorsan raporu cevabına koy; lider yazar.

## Bilinen tuzaklar
- Codex ve agy bitiş bekçisi: çalışma alanı ya da `~/Projects` altında dosya değiştirip oturum kartı ya da rapor yazmadan bitirmeye çalışırsan oturum bir kez geri çevrilir ve hatırlatma gelir. Codex yeni hook'lara bir kez güven onayı ister; onayı kullanıcı etkileşimli `codex` oturumunda verir.
- `agy -p` araç izin listesi ister; liste yoksa ajan hiçbir şey yapmadan 0 koduyla biter.
- Oturum başında `hafiza` hook'u konu kartlarının kısa haritasını gösterir; tam kartı `hafiza open "<başlık>"` açar.

<!-- __kit_managed__: install.sh updates this file and keeps a backup of the old one. Remove this line to keep your own version. -->
