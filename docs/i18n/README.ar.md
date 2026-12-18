[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

حزمة لا تحتاج إلى خادم، تثبّت بأمر واحد طريقة عملك مع الذكاء الاصطناعي: مخزن «عقل ثانٍ» (ملاحظات، معرفة، تقارير، إيصالات)، ومهارات (skills)، وخطّافات (hooks)، وخوادم MCP محلية، وسكربتات مساعدة. تعمل مع Claude Code وCodex CLI وGemini CLI، أيّها كان مثبّتًا لديك.

لمن يستخدم مساعدي الذكاء الاصطناعي في الطرفية يوميًا ويريد ذاكرة دائمة وقواعد عمل متسقة عبر الجلسات والعملاء.

![](../architecture.svg)

## التثبيت

1. انسخ المستودع ثم ثبّت (يُنشأ المخزن في المجلد المحدد):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. للتجربة أولًا دون تغيير أي شيء، أضف `--dry-run` إلى أمر التثبيت.
3. افتح عميل الذكاء الاصطناعي داخل مجلد المخزن.

## ما الذي يتغيّر بعد التثبيت

- يُنشأ مخزن «عقل ثانٍ»: ملاحظات الذاكرة (`memory/`)، و`knowledge/`، و`reports/`.
- تُثبَّت المهارات الخاصة (skill-manager وai-team وagent-orchestration وoriginal-work وbrain-maintenance وbrain-audit وbrain-doctor وbrain-sync وteam-board)، وتُنزَّل مهارات الأطراف الثالثة من مصدرها.
- تُسجَّل الخطّافات (skill router وleader guard وhafiza) وخوادم MCP المحلية (context7 وteam-board: لوحة رسائل على SQLite محلية).
- تُضاف سكربتات إلى bin: brain-search وskill-sync وai-limits وbrain-maintenance.
- تُطبَّق قواعد العمل: نسخة احتياطية ← تعديل ← تحقق ← تراجع، والتقرير إلزامي. مزامنة git اختيارية.

التفاصيل الكاملة: [README بالإنجليزية](../../README.md)
