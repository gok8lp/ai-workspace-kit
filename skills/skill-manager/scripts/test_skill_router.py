"""Tests for skill_router.py. Run: python3 -m pytest scripts  (or python3 -m unittest discover scripts)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "skill_router.py"
sys.path.insert(0, str(SCRIPT.parent))
from skill_router import matching_skills  # noqa: E402


def skills_for(message):
    return matching_skills(message)[0]


def run_hook(harness, data):
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--harness", harness],
            input=json.dumps(data), capture_output=True, text=True, timeout=10,
            env={**os.environ, "HOME": home})
    return json.loads(result.stdout)


class MatchingTest(unittest.TestCase):
    def test_bug_english(self):
        self.assertIn("systematic-debugging", skills_for("the login page crashes with an error"))

    def test_bug_turkish(self):
        self.assertIn("systematic-debugging", skills_for("uygulama açılmıyor hata veriyor"))

    def test_turkish_capital_letters(self):
        self.assertIn("systematic-debugging", skills_for("UYGULAMA ÇALIŞMIYOR"))

    def test_ui(self):
        skills = skills_for("redesign the main screen of the app")
        self.assertIn("original-work", skills)
        self.assertIn("unslop", skills)

    def test_mobile_ui(self):
        self.assertIn("unslop-anything", skills_for("review the android screen layout"))

    def test_mobile_ui_false_positive(self):
        self.assertNotIn("unslop-anything", skills_for("write android tests"))

    def test_code_ponytail(self):
        self.assertIn("ponytail", skills_for("implement a function that parses dates"))

    def test_python(self):
        skills = skills_for("write a Python script with pytest tests")
        self.assertIn("modern-python", skills)
        self.assertIn("python-testing", skills)

    def test_python_test_false_positive(self):
        self.assertNotIn("python-testing", skills_for("tell me about python history"))

    def test_kotlin(self):
        skills = skills_for("Kotlin coroutine with StateFlow code")
        self.assertIn("kotlin-patterns", skills)
        self.assertIn("kotlin-coroutines-flows", skills)

    def test_docker(self):
        self.assertIn("docker-patterns", skills_for("create a Dockerfile for this app"))

    def test_docker_false_positive(self):
        self.assertNotIn("docker-patterns", skills_for("book a doctor appointment"))

    def test_security(self):
        self.assertIn("security-audit", skills_for("run a security audit on the repo"))

    def test_team_request(self):
        self.assertIn("ai-team", skills_for("ask codex to review this function"))

    def test_team_statement_is_not_request(self):
        self.assertNotIn("ai-team", skills_for("codex and claude subscriptions are off today"))

    def test_board(self):
        self.assertIn("team-board", skills_for("leave a message on the team board"))

    def test_action_adds_verification(self):
        self.assertIn("verification-before-completion", skills_for("fix this file please"))

    def test_chat_is_empty(self):
        self.assertEqual(skills_for("how is the weather today"), [])

    def test_limit(self):
        skills = skills_for("docker error, ui design slides paper python codex ask, fix it")
        self.assertLessEqual(len(skills), 5)

    def test_rules_have_no_removed_skills(self):
        import skill_rules
        names = {s for _, _, skills, _ in skill_rules.RULES for s in skills}
        for removed in ("sunucu-ordusu", "whatsapp-oku", "sosyal-medya", "ai-ekibi"):
            self.assertNotIn(removed, names)


class HookTest(unittest.TestCase):
    def test_claude(self):
        out = run_hook("claude", {"prompt": "the login screen crashes, fix it"})
        text = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("systematic-debugging", text)
        self.assertIn("Skill tool", text)

    def test_codex_path(self):
        out = run_hook("codex", {"prompt": "new feature: make a plan for it"})
        self.assertIn("~/.codex/skills/brainstorming/SKILL.md", out["hookSpecificOutput"]["additionalContext"])

    def test_no_match(self):
        self.assertEqual(run_hook("claude", {"prompt": "thank you very much"}), {})

    def test_bad_input(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--harness", "claude"], input="bad{",
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.stdout.strip(), "{}")

    def test_agy_transcript(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
            handle.write(json.dumps({"source": "USER_EXPLICIT", "content":
                                     "<USER_REQUEST>\nprepare a presentation\n</USER_REQUEST>\n<X>y</X>"}) + "\n")
        try:
            out = run_hook("antigravity", {"invocationNum": 0, "transcriptPath": handle.name})
        finally:
            os.unlink(handle.name)
        self.assertIn("frontend-slides", out["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_agy_later_turn(self):
        self.assertEqual(run_hook("antigravity", {"invocationNum": 2, "transcriptPath": "/nope"}), {})


if __name__ == "__main__":
    unittest.main()
