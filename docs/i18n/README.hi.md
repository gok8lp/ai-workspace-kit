[English](../../README.md) · [Türkçe](../../README.tr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

# AI Workspace Kit

यह बिना सर्वर वाला किट है, जो एक कमांड से AI के साथ आपके काम करने का तरीका सेट कर देता है: सेकंड-ब्रेन वॉल्ट (नोट्स, ज्ञान, रिपोर्ट, रसीदें), skills, hooks, लोकल MCP सर्वर और सहायक स्क्रिप्ट। यह Claude Code, Codex CLI और Gemini CLI के साथ चलता है, जो भी इंस्टॉल हो।

उनके लिए जो रोज़ टर्मिनल में AI असिस्टेंट इस्तेमाल करते हैं और सत्रों व क्लाइंट्स के बीच स्थायी मेमोरी और एक जैसे काम के नियम चाहते हैं।

![](../architecture.svg)

## इंस्टॉलेशन

1. रिपॉज़िटरी क्लोन करें और इंस्टॉल करें (वॉल्ट बताए गए फ़ोल्डर में बनता है):

```bash
git clone https://github.com/gok8lp/ai-workspace-kit
cd ai-workspace-kit
./install.sh --vault ~/Brain
```

2. बिना कुछ बदले पहले आज़माने के लिए इंस्टॉल कमांड में `--dry-run` जोड़ें।
3. अपना AI क्लाइंट वॉल्ट फ़ोल्डर में खोलें।

## इंस्टॉल करने पर क्या बदलता है

- सेकंड-ब्रेन वॉल्ट बनता है: मेमोरी नोट्स (`memory/`), `knowledge/` और `reports/`।
- अपने skills (skill-manager, ai-team, agent-orchestration, original-work, brain-maintenance, brain-audit, brain-doctor, brain-sync, team-board) इंस्टॉल होते हैं; तीसरे पक्ष के skills उनके स्रोत से डाउनलोड होते हैं।
- hooks (skill router, leader guard, hafiza) और लोकल MCP सर्वर (context7, team-board — लोकल SQLite पर संदेश बोर्ड) रजिस्टर होते हैं।
- bin में स्क्रिप्ट जुड़ती हैं: brain-search, skill-sync, ai-limits, brain-maintenance।
- काम के नियम लागू होते हैं: बैकअप → बदलाव → जाँच → रोलबैक, रिपोर्ट अनिवार्य। git सिंक वैकल्पिक है।

पूरा विवरण: [अंग्रेज़ी README](../../README.md)
