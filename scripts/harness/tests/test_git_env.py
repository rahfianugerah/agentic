"""Regression: the fixtures must never run git against a repository named by inherited git variables.

Git exports an absolute GIT_DIR and GIT_INDEX_FILE to a pre-commit hook run from a linked worktree. The hook runs these tests, so every test
process inherits them, and a sandbox `git init` or `git commit` would act on the real repository. Here the variables name a decoy repository in
a temporary folder, never the real one.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import HAVE_GIT, HERE, git

CHILD = """
import sys
sys.path.insert(0, sys.argv[1])
import fixtures

sandbox = sys.argv[2]
fixtures.git(sandbox, "init")
(fixtures.Path(sandbox) / "note.txt").write_text("sandbox\\n", encoding="utf-8")
fixtures.git(sandbox, "add", "note.txt")
fixtures.git(sandbox, "commit", "-m", "sandbox commit")
"""


def clean_env():
    """The environment of this process without any git variable, so a command the test runs itself never sees an inherited repository."""
    return {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}


@unittest.skipUnless(HAVE_GIT, "git is not installed")
class FixturesIgnoreInheritedGitEnv(unittest.TestCase):
    def test_fixture_git_stays_in_its_sandbox_when_git_dir_is_inherited(self):
        env = clean_env()
        with tempfile.TemporaryDirectory() as temp:
            decoy, sandbox = Path(temp) / "decoy", Path(temp) / "sandbox"
            decoy.mkdir()
            sandbox.mkdir()
            git(decoy, "init", env=env)
            (decoy / "seed.txt").write_text("seed\n", encoding="utf-8")
            git(decoy, "add", "seed.txt", env=env)
            git(decoy, "commit", "-m", "seed", env=env)
            head = git(decoy, "rev-parse", "HEAD", env=env)

            inherited = dict(env, GIT_DIR=str(decoy / ".git"), GIT_INDEX_FILE=str(decoy / ".git" / "index"))
            child = subprocess.run([sys.executable, "-c", CHILD, str(HERE), str(sandbox)], env=inherited, capture_output=True)

            self.assertEqual(git(decoy, "rev-parse", "HEAD", env=env), head, "the decoy gained a commit from the sandbox")
            self.assertEqual(len(git(decoy, "log", "--format=%H", env=env).splitlines()), 1)
            self.assertEqual(git(decoy, "config", "--bool", "core.bare", env=env), "false")

            self.assertEqual(child.returncode, 0, child.stderr.decode())
            self.assertTrue((sandbox / ".git").is_dir(), "the sandbox holds no repository of its own")
            self.assertEqual(git(sandbox, "log", "--format=%s", env=env), "sandbox commit")


if __name__ == "__main__":
    unittest.main()
