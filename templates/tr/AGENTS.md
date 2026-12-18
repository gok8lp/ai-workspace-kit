# Ajan çalışma kuralları

Bu çalışma alanında çalışan her AI ajanı (Claude Code, Codex, Gemini CLI / agy, diğerleri) bu kurallara uyar. Kuralların sahibi kullanıcıdır. Tek sayfalık özet: `__WORKSPACE__/ONBOARDING.md`.

Aşağıda geçen yollar:
- Çalışma alanı: `__WORKSPACE__`
- Hafıza vault'u: `__VAULT__` (hafıza dosyaları `__VAULT__/memory/` içinde)
- Raporlar: `__VAULT__/reports/`

## 1. Sırlar ve izinler
- Parola, token, API anahtarı ve `.env` içeriği hiçbir dosyaya, nota, commit'e, log'a, rapora ya da sohbete yazılmaz.
- Bir komut parola ya da giriş kodu isterse onu kullanıcı kendi terminalinde girer. Ajan girmez.
- Bir görev için verilen izin sonraki göreve geçmez.
- Bir ajanın oturumunda reddedilen ya da engellenen iş başka bir ajana verilmez.

## 2. Yedek -> değişiklik -> doğrulama -> geri dönüş döngüsü
1. **İş başı yedeği:** Kritik bir işe (sistem dosyası, servis, paket, vault düzeni, veri taşıma) başlamadan önce etkilenecek her şeyin tam yedeği alınır. Yedek yolu ve SHA-256'sı rapora yazılır.
2. **Adım yedeği:** Her kritik adımdan önce o adımın dokunacağı dosyalar yedeklenir.
3. **Doğrulama:** Her adımdan sonra sonuç denenir (servis ayakta mı, komut çalışıyor mu, lint temiz mi).
4. **Hata olursa:** Son adım yedeğine dönülür. Aynı yöntem tekrar denenmez; hata incelenir, **farklı bir yöntem** bulunur ve yazılır.
5. **Çıkmaz:** İş içinden çıkılmaz hale gelirse iş başı yedeğine dönülür, durum doğrulanır, kullanıcıya söylenir.

## 3. Rapor zorunlu
Her kritik işin sonunda `__VAULT__/reports/` altına rapor yazılır (şablon: kit'teki `templates/report.md`). Raporda şunlar olur:
- Her adımın **tarih ve saat:dakika:saniye**'si (`date '+%F %T'`) ve adımı **kimin** yaptığı (ajan adı/model ya da kullanıcı).
- Dokunulan her dosyanın **tam yolu**, değişiklikten önceki ve sonraki içeriği ya da diff'i.
- Alınan yedekler (yol + SHA-256), doğrulama sonuçları, başarısız denemeler ve neden başka yönteme geçildiği, geri dönüşler.
- Son durum ve açık kalan konular.

Eksik rapor = bitmemiş iş.

## 4. AI ekibi
Claude Code, Codex (`codex exec`) ve Gemini (`agy -p` ya da `gemini -p`) birbirini alt ajan olarak çağırabilir; herhangi biri kurulu olmayabilir. Nasıl ve hangi kurallarla: `ai-team` skill'i. Hangi iş hangi modele gider: `agent-orchestration` skill'i ve `references/models.md`. Önce kotaya bak: `ai-limits --pick <seviye>`.

## 5. Diğer
- Sonuçlar beyne bölüm 6'daki bitiş adımlarıyla yazılır; sır ve başkalarına ait kişisel veri yazılmaz.
- Silmek yerine arşiv klasörüne (`_archive/`) taşımak tercih edilir.
- Doğrulamadığın şeye "çalışıyor" deme.

## 6. Her AI oturumunun başı ve sonu
Başlangıç:
1. `__WORKSPACE__/ONBOARDING.md` (tek sayfa) ve bu bölümü oku.
2. `skill-sync --check`; eksik varsa `skill-sync`.
3. `skill-manager` tablosundan skill seç ve aç.
4. Vault'ta ara: `brain-search "<konu>"`.
5. Alt ajan çağıracaksan: `ai-limits --pick <seviye>`.
6. Vault eşitlemesi kuruluysa: `python3 __VAULT__/.agents/skills/brain-sync/scripts/check.py --short`.
7. `__VAULT__/knowledge/brain-maintenance.md` içinde açık soru ya da ajan işi varsa `brain-maintenance` skill'ini uygula.

Çalışırken:
- Çok parçalı işte `agent-orchestration` lider kuralları ve kayma yasağı geçerli.
- Yaratıcı işte (serbest takıl, tasarım, metin) `original-work`.
- Arayüz (ekran, site, uygulama, dashboard) ürettiysen, görev başka bir şey olsa bile teslimden önce `unslop` ile denetle.

Bitiş (her anlamlı işte). Anlamlı = dosya değiştiren, karar üreten ya da yarım kalan iş. Tek soruluk cevap kayıt istemez.
- `__VAULT__/reports/` altına rapor (bölüm 3).
- `__VAULT__/knowledge/reports-index.md` dosyasına bir satır: `- YYYY-AA-GG <rapor dosya adı>: <tek cümle>`.
- `__VAULT__/memory/Sessions.md` en üstüne oturum kartı: başlık `## YYYY-AA-GG SS:DD · <etiket> · <oturum kimliği>` (saat `date '+%F %H:%M'`; istemci oturum kimliği vermiyorsa istemci adını yaz, ör. `· codex`, uydurma). İlk satır `- Ajan: <istemci/hesap adı>`, altında üç satır: yapılan, doğrulanan, açık kalan.
- Kalıcı karar -> `knowledge/decisions.md`; ders -> `knowledge/lessons.md`.
- Açık iş -> `__VAULT__/memory/Topics.md` içindeki konu kartını güncelle (`## Active Topics` altında `###` kart) ya da `knowledge/tasks.md` dosyasına bir satır ekle.
- Kalıcı bilgi -> `hafiza write --topic "<konu>" --text "<bilgi>" --source <rapor yolu>`.
- Sandbox yazmaya izin vermiyorsa raporu cevabına koy; lider yazar.

<!-- __kit_managed__: install.sh updates this file and keeps a backup of the old one. Remove this line to keep your own version. -->
