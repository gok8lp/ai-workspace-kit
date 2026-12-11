"""Tests for bin/ai-limits: --json everywhere, --pick only for installed CLIs, Gemini CSRF hint."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "bin" / "ai-limits"


def load():
    loader = importlib.machinery.SourceFileLoader("ai_limits", str(SCRIPT))
    spec = importlib.util.spec_from_loader("ai_limits", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


limits = load()
limits.MODELS_FILE = Path(__file__).with_name("no-such-models.json")  # defaults only


def which_only(*commands):
    return lambda name: f"/usr/bin/{name}" if name in commands else None


def state(**headlines):
    return {"providers": [{"key": k, "headline": v} for k, v in headlines.items()]}


def run(argv, which):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["ai-limits", *argv]), \
            mock.patch.object(limits.shutil, "which", which), contextlib.redirect_stdout(out):
        limits.main()
    return out.getvalue()


class PickTest(unittest.TestCase):
    def test_skips_provider_without_cli(self):
        models = limits.load_models()
        with mock.patch.object(limits.shutil, "which", which_only("codex")):
            # Claude has the most room, but only codex is installed.
            self.assertTrue(limits.pick(state(claude=5, codex=50, antigravity=5), "heavy", models).startswith("codex"))

    def test_gemini_via_agy(self):
        models = limits.load_models()
        with mock.patch.object(limits.shutil, "which", which_only("agy")):
            self.assertTrue(limits.pick(state(claude=5, codex=5, antigravity=5), "medium", models).startswith("gemini"))

    def test_no_cli_at_all(self):
        models = limits.load_models()
        with mock.patch.object(limits.shutil, "which", which_only()):
            self.assertTrue(limits.pick(state(claude=5), "simple", models).startswith("none: no AI CLI"))

    def test_team_without_claude_cli(self):
        models = limits.load_models()
        with mock.patch.object(limits.shutil, "which", which_only("codex")):
            self.assertEqual(limits.pick(state(claude=5), "team", models), "leader=this session, sub-agents=codex")


class UnreadableTest(unittest.TestCase):
    def test_json_without_codexbar(self):
        data = json.loads(run(["--json"], which_only("claude")))
        self.assertEqual(data["error"], "limits could not be read")
        self.assertFalse(data["codexbar"])
        self.assertIn("claude", data["usage_pages"])

    def test_json_pick_without_codexbar(self):
        data = json.loads(run(["--json", "--pick", "medium"], which_only("codex")))
        self.assertTrue(data["pick"].startswith("codex"))

    def test_pick_without_codexbar_skips_missing_claude(self):
        self.assertTrue(run(["--pick", "heavy"], which_only("gemini")).startswith("gemini"))


class CsrfHintTest(unittest.TestCase):
    def test_antigravity_csrf_error_gets_hint(self):
        output = json.dumps([{"error": {"message": "Antigravity CSRF token missing"}}])
        done = mock.Mock(stdout=output)
        with mock.patch.object(limits.subprocess, "run", return_value=done):
            result = limits.read_provider("antigravity")
            other = limits.read_provider("codex")
        self.assertEqual(result["hint"], limits.GEMINI_CSRF_HINT)
        self.assertNotIn("hint", other)

    def test_hint_is_printed(self):
        provider = {"key": "antigravity", "name": "Gemini", "error": "CSRF", "hint": limits.GEMINI_CSRF_HINT,
                    "windows": [], "headline": None, "plan": None}
        ok = {"key": "claude", "name": "Claude", "error": None, "plan": None, "headline": 10,
              "windows": [{"name": "5 hour", "percent": 10}]}
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["ai-limits"]), contextlib.redirect_stdout(out):
            limits.show({"providers": [ok, provider]}, limits.load_models())
        self.assertIn("hint: Gemini usage is read through the Antigravity app", out.getvalue())


if __name__ == "__main__":
    unittest.main()
