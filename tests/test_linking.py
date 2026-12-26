"""Regression tests for migration linking and file classification.

Run: python -m unittest discover tests
The corpus tests need the clones in data/repos and are skipped without them.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_coevolution import GitError, analyze_repo, find_origin, read_history
from classify_files import classify_file

REPOS = ROOT / "data" / "repos"
MIGRATION = """from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [("app", "{dep}")]
    operations = [migrations.AddField(model_name="thing", name="{field}",
                                      field=models.IntegerField(null=True))]
"""


class SyntheticRepo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        return subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=self.repo,
                              env=env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message, **files):
        for path, content in files.items():
            p = self.repo / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, newline="\n")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def origin(self, path):
        return find_origin(read_history(self.repo)[0], path)

    def test_similar_migration_is_not_followed(self):
        self.commit("root", **{"README": "x"})
        first = self.commit("one", **{"app/migrations/0001_a.py": MIGRATION.format(dep="0", field="a")})
        second = self.commit("two", **{"app/migrations/0002_b.py": MIGRATION.format(dep="0001_a", field="b")})
        self.assertEqual(self.origin("app/migrations/0001_a.py")[0], first)
        self.assertEqual(self.origin("app/migrations/0002_b.py")[0], second)

    def test_exact_move_is_followed(self):
        self.commit("root", **{"README": "x"})
        first = self.commit("one", **{"app/migrations/0001_a.py": MIGRATION.format(dep="0", field="a")})
        self.git("mv", "app", "newapp")
        self.commit("move")
        sha, flags, _ = self.origin("newapp/migrations/0001_a.py")
        self.assertEqual(sha, first)
        self.assertIn("renamed", flags)

    def test_readded_file_uses_last_life(self):
        path = "app/migrations/0001_a.py"
        self.commit("one", **{path: MIGRATION.format(dep="0", field="a")})
        self.git("rm", "-q", path)
        self.commit("delete")
        again = self.commit("again", **{path: MIGRATION.format(dep="0", field="zzz")})
        sha, flags, _ = self.origin(path)
        self.assertEqual(sha, again)
        self.assertIn("readded", flags)

    def test_renumbered_migration_is_flagged(self):
        self.commit("one", **{"app/migrations/0002_a.py": MIGRATION.format(dep="0001", field="a")})
        (self.repo / "app/migrations/0002_a.py").unlink()
        self.commit("fix conflict", **{
            "app/migrations/0003_a.py": MIGRATION.format(dep="0002_b", field="a")})
        self.assertIn("renumbered", analyze_repo(self.repo)["migrations"][0]["flags"])

    def test_root_commit_files_are_counted_and_flagged(self):
        self.commit("import", **{"app/migrations/0001_a.py": MIGRATION.format(dep="0", field="a"),
                                 "app/models.py": "x = 1\n"})
        result = analyze_repo(self.repo)
        self.assertEqual(result["migrations"][0]["flags"], ["root_commit"])
        self.assertIn("app/models.py", result["commits"][0]["files"])

    def test_git_failure_raises(self):
        with self.assertRaises(GitError):
            analyze_repo(self.repo)  # repository without commits


@unittest.skipUnless((REPOS / "bookwyrm-social__bookwyrm").exists(), "corpus not cloned")
class KnownCommits(unittest.TestCase):
    CASES = {
        "bookwyrm-social__bookwyrm": {
            "bookwyrm/migrations/0001_initial.py": "6b02d779f",
            "bookwyrm/migrations/0012_attachment.py": "88e470571",
        },
        "healthchecks__healthchecks": {
            "hc/api/migrations/0085_ping_object_size.py": "05bb8013",
        },
    }

    def test_known_commits(self):
        for repo, cases in self.CASES.items():
            events, _ = read_history(REPOS / repo)
            for path, sha in cases.items():
                with self.subTest(path=path):
                    self.assertTrue(find_origin(events, path)[0].startswith(sha))


class Classifier(unittest.TestCase):
    CASES = {
        "app/migrations/0001_initial.py": "migration",
        "migrations/0001_initial.py": "migration",
        "app/models.py": "model",
        "app/models/user.py": "model",
        "app/tests/models/test_user.py": "test",
        "tests/views/x.py": "test",
        "tests/app/models.py": "test",
        "app/latest.py": "other_python",
        ".github/workflows/test.yml": "other",
        "tcms/testcases/actions.py": "other_python",
        "api/viewsets.py": "view",
        "frontend/views/Home.vue": "frontend",
        "templates/mail/body.txt": "template",
        "app/admin.py": "admin",
        "app/urls.py": "url",
        "doc/tests_draft.py": "test",
        "doc/views_ballot.py": "view",
        "examples/demo/app/forms.py": "form",
        "locale/pt_BR/LC_MESSAGES/django.po": "locale",
        "CHANGELOG.md": "other",
    }

    def test_cases(self):
        for path, layer in self.CASES.items():
            with self.subTest(path=path):
                self.assertEqual(classify_file(path), layer)


if __name__ == "__main__":
    unittest.main()
