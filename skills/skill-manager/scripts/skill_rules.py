"""Keyword table that maps a user message to skills.

Source: the "Task -> required skill" table in skill-manager/SKILL.md. If you change the table,
update this file too and run the tests (python3 -m pytest scripts).

Each rule: (name, pattern, skills, short reason). The pattern is searched in the lower-cased
message. Patterns hold English and Turkish words; Turkish word stems are kept short on purpose so
that suffixes still match. Add words for your own language the same way.
"""

import re

RULES = [
    ("bug",
     r"\b(bug\b|error|exception|crash|broken|not working|doesn'?t work|fails?\b|failing|"
     r"hata|çalışmıyor|calismiyor|bozul|patlıyor|patliyor|çök|başarısız|basarisiz|açılmıyor|acilmiyor)",
     ["systematic-debugging"], "find the root cause before fixing"),
    ("code",
     r"\b(write (the )?code|implement|refactor|add (a )?feature|write tests?|tdd|unit tests?|"
     r"kod(u|unu|a)? yaz|fonksiyon|özellik ekle|ozellik ekle|test yaz)",
     ["test-driven-development", "ponytail"], "failing test first; lean code"),
    ("lean",
     r"\b(yagni|over.?engineer|keep it simple|simplify the code|ponytail|"
     r"gereksiz karmaşık|gereksiz karmasik|basit tut)",
     ["ponytail"], "lean code, only what is needed"),
    ("idea",
     r"\b(new feature|idea|brainstorm|how should we|what could we|design (a|the) |architecture|"
     r"yeni özellik|yeni ozellik|fikir|tasarla|nasıl yapal|nasil yapal|öneri|oneri|mimari)",
     ["brainstorming"], "clarify the options, then plan"),
    ("plan",
     r"\b(make a plan|write a plan|roadmap|step by step|"
     r"plan(la|ı|i)?\b|yol haritası|yol haritasi|adım adım|adim adim)",
     ["writing-plans"], "written plan before building"),
    ("run-plan",
     r"\b(execute (the )?plan|follow the plan|run the plan|planı uygula|plani uygula|plana göre|plana gore)",
     ["subagent-driven-development", "executing-plans"], "carry out the plan step by step"),
    ("parallel",
     r"\b(parallel|at the same time|independent tasks|paralel|aynı anda|ayni anda|bağımsız iş|bagimsiz is)",
     ["dispatching-parallel-agents"], "split the independent parts"),
    ("mobile-ui",
     r"\b(android|compose|ios|flutter|mobile|mobil)\b.*\b(ui\b|screen|layout|design|ekran|arayüz|arayuz|tasarım|tasarim|slop)"
     r"|\b(ui|screen|ekran|arayüz|arayuz)\w* (review|audit|incele|denetle)",
     ["unslop-anything"], "mobile UX slop review"),
    ("ui",
     r"\b(\bui\b|ux\b|user interface|screen|frontend|css|website|landing page|poster|logo|theme|"
     r"arayüz|arayuz|ekran|tasarım|tasarim|web ?sitesi|afiş|afis|tema)",
     ["original-work", "frontend-design", "unslop", "ui-ux-pro-max"], "avoid template look; unslop before delivery"),
    ("unslop",
     r"\b(unslop|slop|vibe.?cod|looks like ai|ai.?looking|polish the ui|redesign|"
     r"ai gibi duru|yapay duru|cilala|yeniden tasarla)",
     ["unslop"], "fix AI-looking UI"),
    ("slides",
     r"\b(slides?|deck|presentation|sunum|slayt)",
     ["original-work", "frontend-slides"], "original slides"),
    ("creative",
     r"\b(creative|original|free ?style|make it (nice|beautiful)|yaratıcı|yaratici|özgün|ozgun|serbest takıl|serbest takil)",
     ["original-work"], "AI slop check"),
    ("security-audit",
     r"\b(security audit|pentest|pen test|vulnerab|güvenlik denetimi|guvenlik denetimi|zafiyet|güvenlik açığı|guvenlik acigi)",
     ["security-audit"], "findings are checked independently"),
    ("security-diff",
     r"\b(pr\b|pull request|commit|diff)\b.*\b(security|güvenlik|guvenlik)|\b(security|güvenlik|guvenlik)\b.*\b(pr\b|diff|commit)",
     ["differential-review"], "change-focused security review"),
    ("scan",
     r"\b(semgrep|static analysis|scan the code|statik analiz|kodu tara)",
     ["static-analysis-semgrep"], "rule based scan"),
    ("dependencies",
     r"\b(dependenc|supply.?chain|lockfile|bağımlılık|bagimlilik)",
     ["supply-chain-risk-auditor"], "dependency risk"),
    ("review",
     r"\b(code review|review (my|the|this) (code|pr|change)|kod inceleme|kodu incele|gözden geçir|gozden gecir)",
     ["requesting-code-review"], "independent review"),
    ("web-test",
     r"\b(playwright|e2e|end.to.end test|test (it )?in (the )?browser|tarayıcıda test|tarayicida test|uçtan uca test|uctan uca test)",
     ["webapp-testing"], "real browser test"),
    ("android-test",
     r"\b(android|kotlin|compose)\b.*\btests?\b|\btests?\b.*\b(android|kotlin)\b",
     ["testing-setup", "kotlin-testing"], "Android test setup"),
    ("android-perf",
     r"\b(anr\b|freez|janky|jank\b|r8\b|proguard|recomposition|donuyor|donma|takılıyor|takiliyor|kasıyor|kasiyor)",
     ["anr-audit-and-fix", "r8-analyzer", "jetpack-compose-performance"], "Android performance"),
    ("android-security",
     r"\b(android|apk)\b.*\b(permission|intent|security|izin|güvenlik|guvenlik)",
     ["android-permissions-security", "android-intent-security"], "Android security"),
    ("android-migration",
     r"\b(agp ?9|android gradle plugin|java.?(to|dan|den) ?kotlin|edge.?to.?edge)",
     ["agp-9-upgrade", "kotlin-tooling-agp9-migration", "kotlin-tooling-java-to-kotlin"], "official migration guide"),
    ("rust",
     r"\b(rust|tauri|cargo)\b.*\b(review|audit|security|incele|denetle)|\b(review|incele)\b.*\b(rust|tauri)",
     ["rust-review"], "Rust review"),
    ("mcp",
     r"\b(mcp server|write an? mcp|mcp sunucu)",
     ["mcp-builder"], "writing an MCP server"),
    ("diagram",
     r"\b(architecture diagram|stack diagram|infra diagram|mimari diyagram|mimari çiz|mimari ciz)",
     ["stack-diagram"], "architecture diagram"),
    ("python",
     r"\b(python|\.py\b|pip\b|uv\b|pyproject)",
     ["modern-python", "python-patterns"], "modern Python setup with uv/ruff"),
    ("python-test",
     r"\b(pytest|python.*tests?|tests?.*python)\b",
     ["python-testing"], "pytest patterns"),
    ("kotlin",
     r"\b(kotlin|coroutine|stateflow|sharedflow|clean architecture|usecase)",
     ["kotlin-patterns"], "Kotlin patterns"),
    ("kotlin-coroutines",
     r"\b(coroutine|kotlin flow|stateflow|sharedflow)",
     ["kotlin-coroutines-flows"], "coroutines and Flow"),
    ("docker",
     r"\b(dockerfile|docker.?compose|compose\.ya?ml|container image|konteyner)",
     ["docker-patterns"], "Docker and Compose patterns"),
    ("search-first",
     r"\b(new library|add a (library|package|dependency)|is there a tool|npm package|pypi|"
     r"yeni kütüphane|yeni kutuphane|paket ekle|hazır araç var mı|hazir arac var mi)",
     ["search-first"], "look for existing tools first"),
    ("team",
     r"\b(codex|gemini|agy|claude)\S*\s+(ask|review|check|sor|yaptır|yaptir|danış|danis)"
     r"|\b(ask|let|have) (codex|gemini|agy|claude)\b"
     r"|\b(sub.?agents?|second opinion|orchestrat|leader mode|lead the team|alt ajan|ikinci görüş|ikinci gorus|orkestr|lider mod)",
     ["ai-team", "agent-orchestration"], "send work to the right model"),
    ("board",
     r"\b(team board|message (the|another) agent|inbox|ekip panosu|panoya yaz|mesaj bırak|mesaj birak)",
     ["team-board"], "shared message board"),
    ("paper",
     r"\b(paper|manuscript|literature review|makale|literatür|literatur)",
     ["scientific-writing"], "source traceability"),
    ("skill",
     r"\b((install|find|add|update) (a |the )?skill|new skill|skill (kur|bul|ekle|güncelle|guncelle)|yeni skill)",
     ["skill-manager"], "source and license check"),
]

# If the message asks for a change, verification before "done" is required.
ACTION = re.compile(
    r"\b(fix|install|build|make|add|change|write|update|remove|delete|optimi[sz]e|"
    r"düzelt|duzelt|kur\b|yap\b|ekle|değiştir|degistir|yaz\b|güncelle|guncelle|kaldır|kaldir)")
VERIFY = "verification-before-completion"

COMPILED = [(name, re.compile(pattern), skills, reason) for name, pattern, skills, reason in RULES]
