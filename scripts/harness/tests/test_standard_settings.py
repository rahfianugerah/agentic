"""Tests for scripts/harness/standard.py: The settings: standard.toml, the flags, the earlier record, and what a run may read. Every folder is temporary; nothing reads or writes the real home or report folder.

Run: python -m unittest test_standard_settings
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import standard  # noqa: E402
from fixtures import CANARY, StandardFixture  # noqa: E402


class StandardTomlTest(StandardFixture):
    def declared(self, text):
        self.put(self.project / "standard.toml", text)
        return standard.declared(standard.DiskTree(self.project))

    def test_valid_values_are_accepted(self):
        table, sha = self.declared('reply_language = "Bahasa Indonesia"\nai_attribution = "none"\n')
        self.assertEqual(table, {"reply_language": "Bahasa Indonesia", "ai_attribution": "none"})
        self.assertEqual(sha, hashlib.sha256((self.project / "standard.toml").read_bytes()).hexdigest())
        self.assertEqual(self.declared('reply_language = "Pt-BR"\n')[0], {"reply_language": "Pt-BR"})
        self.assertEqual(self.declared("")[0], {})

    def test_an_absent_file_gives_nothing(self):
        self.assertEqual(standard.declared(standard.DiskTree(self.project)), ({}, None))

    def test_refusals_never_carry_a_key_or_a_value(self):
        cases = {
            "other key": 'zzkey = "zzvalue-1"\n',
            "nested table": '[reply_language]\nzzkey = "zzvalue-1"\n',
            "non-string": "reply_language = 5\n",
            "digit in language": 'reply_language = "zzvalue-1"\n',
            "language too long": 'reply_language = "' + "a" * 41 + '"\n',
            "language with a newline": 'reply_language = "a\\nb"\n',
            "language with only hyphens": 'reply_language = "---"\n',
            "leading space": 'reply_language = " English"\n',
            "attribution other": 'ai_attribution = "zzvalue"\n',
            "attribution non-string": "ai_attribution = true\n",
            "invalid TOML": 'reply_language = "zzvalue-1\n',
            "over 64 KB": "# " + "zzvalue" * 12000 + "\n",
        }
        for label, text in cases.items():
            with self.subTest(label):
                message = self.refused(self.declared, text)
                for leaked in ("zzkey", "zzvalue"):
                    self.assertNotIn(leaked, message)

    def test_language_boundary(self):
        self.assertEqual(self.declared('reply_language = "' + "a" * 40 + '"\n')[0]["reply_language"], "a" * 40)

    def test_a_toml_value_is_the_source_for_the_setting(self):
        self.put(self.project / "standard.toml", 'reply_language = "English"\nai_attribution = "none"\n')
        result, _ = self.resolve()
        self.assertEqual(result["reply_language"]["source"], "toml")
        self.assertEqual(result["ai_attribution"]["value"], "none")
        self.assertEqual(result["ai_attribution"]["governs"], (self.project / "standard.toml").as_posix())


class FlagTest(StandardFixture):
    def setUp(self):
        super().setUp()
        self.own_standard(agent="language rule\n", commit="commit rule\n")

    def test_a_flag_is_recorded_as_read_with_the_governing_file_and_hash(self):
        result, _ = self.resolve(flags={"reply_language": "English", "ai_attribution": "none"})
        language = result["reply_language"]
        self.assertEqual((language["value"], language["source"]), ("English", "read"))
        self.assertEqual(language["governs"], (self.project / "rules" / "agent.rules.md").as_posix())
        self.assertEqual(language["sha256"], hashlib.sha256(b"language rule\n").hexdigest())
        self.assertEqual(result["ai_attribution"]["sha256"], hashlib.sha256(b"commit rule\n").hexdigest())

    def test_the_language_rule_falls_back_to_docs_rules(self):
        (self.project / "rules" / "agent.rules.md").unlink()
        self.own_standard(docs="docs rule\n")
        language = self.resolve(flags={"reply_language": "English"})[0]["reply_language"]
        self.assertEqual(language["governs"], (self.project / "rules" / "docs.rules.md").as_posix())

    def test_flag_values_follow_the_same_rules_as_the_file(self):
        for field, value in (("reply_language", "Eng1ish"), ("reply_language", "x" * 41), ("ai_attribution", "other")):
            with self.subTest(field=field, value=value):
                self.refused(self.resolve, flags={field: value})

    def test_a_flag_differing_from_standard_toml_is_refused_and_an_equal_one_is_fine(self):
        self.put(self.project / "standard.toml", 'reply_language = "English"\n')
        self.assertEqual(self.refused(self.resolve, flags={"reply_language": "Indonesian"}), "--reply-language conflicts with standard.toml")
        result, _ = self.resolve(flags={"reply_language": "English"})
        self.assertEqual(result["reply_language"]["source"], "toml")

    def test_a_flag_with_no_governing_file_is_refused(self):
        (self.project / "rules" / "commit.rules.md").unlink()
        self.assertEqual(
            self.refused(self.resolve, flags={"ai_attribution": "trailer"}), "no rule file governs ai_attribution, so the value cannot be recorded"
        )

    def test_with_no_flag_the_setting_is_null_but_names_its_governing_file(self):
        result, _ = self.resolve()
        self.assertEqual(result["reply_language"]["value"], None)
        self.assertEqual(result["reply_language"]["source"], None)
        self.assertEqual(result["reply_language"]["governs"], (self.project / "rules" / "agent.rules.md").as_posix())


class EarlierRecordTest(StandardFixture):
    def setUp(self):
        super().setUp()
        self.own_standard(agent="language rule\n", commit="commit rule\n")
        self.record = self.reports / "proj" / "run-smoke-run-standard.json"

    def save(self, **kwargs):
        result, folder = self.resolve(**kwargs)
        standard.write_atomic(folder / "run-smoke-run-standard.json", json.dumps(result))
        return result

    def test_a_value_is_kept_while_the_root_and_the_hash_are_unchanged(self):
        self.save(flags={"reply_language": "English"})
        language = self.resolve()[0]["reply_language"]
        self.assertEqual((language["value"], language["source"]), ("English", "read"))
        self.assertEqual(language["sha256"], hashlib.sha256(b"language rule\n").hexdigest())

    def test_a_value_is_dropped_when_the_governing_file_changes(self):
        self.save(flags={"reply_language": "English"})
        self.put(self.project / "rules" / "agent.rules.md", "a different rule\n")
        self.assertIsNone(self.resolve()[0]["reply_language"]["value"])

    def test_an_unrelated_file_change_keeps_the_value(self):
        self.save(flags={"reply_language": "English"})
        self.put(self.project / "rules" / "commit.rules.md", "changed\n")
        self.assertEqual(self.resolve()[0]["reply_language"]["value"], "English")

    def test_a_value_is_dropped_when_the_standard_root_changes(self):
        self.save(flags={"reply_language": "English"})
        other = self.home / "other"
        self.put(other / "rules" / "agent.rules.md", "language rule\n")
        self.assertIsNone(self.resolve(standard=other)[0]["reply_language"]["value"])

    def test_a_stored_value_that_is_invalid_is_dropped(self):
        self.save(flags={"reply_language": "English"})
        data = json.loads(self.record.read_text(encoding="utf-8"))
        data["reply_language"]["value"] = "Eng1sh!"
        self.record.write_text(json.dumps(data), encoding="utf-8")
        self.assertIsNone(self.resolve()[0]["reply_language"]["value"])

    def test_corrupt_or_odd_stored_json_is_dropped_without_an_error(self):
        self.save(flags={"reply_language": "English"})
        for text in ("{not json", "[]", "null", '{"standard_root": 5, "reply_language": 7}', ""):
            with self.subTest(text=text):
                self.record.write_text(text, encoding="utf-8")
                self.assertIsNone(self.resolve()[0]["reply_language"]["value"])

    def test_a_record_from_a_toml_source_is_not_trusted_as_a_read_value(self):
        self.save(flags={"reply_language": "English"})
        data = json.loads(self.record.read_text(encoding="utf-8"))
        data["reply_language"]["source"] = "toml"
        self.record.write_text(json.dumps(data), encoding="utf-8")
        self.assertIsNone(self.resolve()[0]["reply_language"]["value"])


class ReadingDisciplineTest(StandardFixture):
    def test_a_canary_inside_a_rule_file_appears_in_no_output(self):
        self.own_standard(agent=f"{CANARY}\n@{CANARY}\n", commit=f"{CANARY}\n", security=CANARY, docs=CANARY)
        self.put(self.project / "CLAUDE.md", f"{CANARY} plain text\n# {CANARY}\n")
        self.put(self.project / "AGENTS.md", f"{CANARY}\n")
        self.put(self.project / "standard.toml", 'reply_language = "English"\n')
        result, folder = self.resolve(flags={"ai_attribution": "trailer"})
        self.assertNotIn(CANARY, json.dumps(result))
        target = folder / "run-smoke-run-standard.json"
        standard.write_atomic(target, json.dumps(result))
        self.assertNotIn(CANARY, target.read_text(encoding="utf-8"))
        done = self.cli("--slug", "smoke-run", "--ai-attribution", "trailer")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn(CANARY, done.stdout + done.stderr)
        for written in (self.engine / "report").rglob("*.json"):
            self.assertNotIn(CANARY, written.read_text(encoding="utf-8"))

    def test_a_canary_in_a_bad_toml_is_never_in_the_message(self):
        self.put(self.project / "standard.toml", f'{CANARY} = "{CANARY}"\n')
        self.assertNotIn(CANARY, self.refused(self.resolve))
        self.put(self.project / "standard.toml", f'reply_language = "{CANARY}1"\n')
        self.assertNotIn(CANARY, self.refused(self.resolve))

    def test_only_the_expected_files_are_read(self):
        self.own_standard(agent="a\n", commit="c\n", security="s\n", docs="d\n", env="e\n")
        self.put(self.project / "CLAUDE.md", "plain\n")
        self.put(self.project / "AGENTS.md", "plain\n")
        seen = []
        genuine = standard.read_file

        def spy(path, cap):
            seen.append(Path(path).name)
            return genuine(path, cap)

        with mock.patch.object(standard, "read_file", spy):
            self.resolve(flags={"reply_language": "English", "ai_attribution": "none"})
        allowed = {"standard.toml", "CLAUDE.md", "AGENTS.md", "agent.rules.md", "commit.rules.md", "targets.toml", "run-smoke-run-standard.json"}
        self.assertLessEqual(set(seen), allowed)
        for name in ("security.rules.md", "docs.rules.md", "env.rules.md"):
            self.assertNotIn(name, seen)

    def test_a_planted_python_file_never_runs(self):
        marker = self.tmp / "ran.txt"
        planted = f'open({str(marker)!r}, "w").write("ran")\n'
        for rel in ("json.py", "rules/evil.py", "sitecustomize.py", "re.py"):
            self.put(self.project / rel, planted)
        self.own_standard(agent="a\n")
        done = self.cli("--slug", "smoke-run")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(marker.exists())

    def test_only_the_governing_files_bytes_are_hashed(self):
        self.own_standard(agent="governing\n", commit="other\n")
        before = self.resolve(flags={"reply_language": "English"})[0]["reply_language"]["sha256"]
        self.put(self.project / "rules" / "commit.rules.md", "changed\n")
        after = self.resolve(flags={"reply_language": "English"})[0]["reply_language"]["sha256"]
        self.assertEqual(before, after)
        self.assertEqual(before, hashlib.sha256(b"governing\n").hexdigest())


if __name__ == "__main__":
    unittest.main()
