import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "setup-bd.sh"


class SetupBdTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.home = self.directory / "home"
        self.home.mkdir()
        self.env = {**os.environ, "HOME": str(self.home)}

    def run_cmd(self, args, cwd=None):
        return subprocess.run(
            args,
            cwd=cwd or self.directory,
            env=self.env,
            text=True,
            capture_output=True,
        )

    def test_global_install_links_prime_and_cli_and_is_repeat_safe(self):
        first = self.run_cmd(["bash", str(SCRIPT)])
        self.assertEqual(first.returncode, 0, first.stderr)

        prime = self.home / ".config" / "beads" / "PRIME.md"
        cli = self.home / ".local" / "bin" / "setup-bd"
        self.assertEqual(prime.resolve(), ROOT / "PRIME.md")
        self.assertEqual(cli.resolve(), SCRIPT)

        second = self.run_cmd([str(cli)])
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(prime.resolve(), ROOT / "PRIME.md")
        self.assertEqual(cli.resolve(), SCRIPT)

    def test_global_install_refuses_to_replace_real_prime_file(self):
        prime = self.home / ".config" / "beads" / "PRIME.md"
        prime.parent.mkdir(parents=True)
        prime.write_text("custom")

        result = self.run_cmd(["bash", str(SCRIPT)])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a symlink", result.stderr)
        self.assertEqual(prime.read_text(), "custom")

    def test_init_configures_stealth_workspace_and_enforces_templates(self):
        workspace = self.directory / "repo"
        workspace.mkdir()
        self.assertEqual(self.run_cmd(["git", "init", "-q"], cwd=workspace).returncode, 0)

        install = self.run_cmd(["bash", str(SCRIPT)])
        self.assertEqual(install.returncode, 0, install.stderr)
        cli = self.home / ".local" / "bin" / "setup-bd"

        init = self.run_cmd([str(cli), "init", str(workspace)])
        self.assertEqual(init.returncode, 0, init.stderr)

        # Idempotent on repeat run
        again = self.run_cmd([str(cli), "init", str(workspace)])
        self.assertEqual(again.returncode, 0, again.stderr)

        # Epic validation rejects missing sections and accepts template sections
        bad_epic = self.run_cmd(
            ["bd", "create", "--type=epic", "--title=Bad", "--description=plain", "--validate"],
            cwd=workspace,
        )
        self.assertNotEqual(bad_epic.returncode, 0)
        for section in ("Success Criteria", "Context", "Decisions", "Testing Seams"):
            self.assertIn(section, bad_epic.stderr + bad_epic.stdout)

        good_epic = self.run_cmd(
            [
                "bd", "create", "--type=epic", "--title=Good", "--validate",
                "--description=## Context\nx\n## Decisions\ny\n## Testing Seams\nz\n## Success Criteria\n- [ ] ok",
            ],
            cwd=workspace,
        )
        self.assertEqual(good_epic.returncode, 0, good_epic.stderr)

        # Task validation rejects missing sections and accepts template sections
        bad_task = self.run_cmd(
            ["bd", "create", "--type=task", "--title=Bad", "--description=plain", "--validate"],
            cwd=workspace,
        )
        self.assertNotEqual(bad_task.returncode, 0)
        for section in ("Acceptance Criteria", "What to Build"):
            self.assertIn(section, bad_task.stderr + bad_task.stdout)

        good_task = self.run_cmd(
            [
                "bd", "create", "--type=task", "--title=Good", "--validate",
                "--description=## What to Build\nx\n## Acceptance Criteria\n- [ ] ok",
            ],
            cwd=workspace,
        )
        self.assertEqual(good_task.returncode, 0, good_task.stderr)


if __name__ == "__main__":
    unittest.main()
