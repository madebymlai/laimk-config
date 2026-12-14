import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "setup-settings.sh"


class PiInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.home = self.directory / "home"
        self.home.mkdir()
        self.env = {**os.environ, "HOME": str(self.home)}
        self.env.pop("USKILLS_DIR", None)
        self.agent = self.home / ".pi" / "agent"
        self.settings = self.agent / "settings.json"

    def run_script(self, extra_env=None):
        env = {**self.env, **(extra_env or {})}
        return subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=self.directory,
            env=env,
            text=True,
            capture_output=True,
        )

    def test_installer_links_extensions_themes_prunes_legacy_skills_and_adds_uskills(self):
        self.agent.mkdir(parents=True)
        self.settings.write_text(json.dumps({
            "lastChangelogVersion": "1.6.0",
            "customKey": "keep-me",
            "theme": "old-theme",
            "packages": ["npm:custom-pkg"],
        }))

        # Seed a legacy skill link into this checkout (should be pruned) and a third-party link (should survive).
        skills_dir = self.agent / "skills"
        skills_dir.mkdir(parents=True)
        legacy = skills_dir / "shape"
        legacy.symlink_to(ROOT.parent / "skills" / "shape")
        external_target = self.directory / "third-party-skill"
        external_target.mkdir()
        external = skills_dir / "third-party"
        external.symlink_to(external_target)

        first = self.run_script()
        self.assertEqual(first.returncode, 0, first.stderr)
        snapshot = self.settings.read_bytes()

        # Legacy skill link pruned, external link kept, extensions and themes linked.
        self.assertFalse(legacy.is_symlink())
        self.assertEqual(external.resolve(), external_target)
        self.assertEqual(
            (self.agent / "themes" / "github-dark-default.json").resolve(),
            ROOT / "themes" / "github-dark-default.json",
        )
        self.assertEqual(
            (self.agent / "extensions" / "powerline-footer").resolve(),
            ROOT / "extensions" / "powerline-footer",
        )

        # Settings merged while preserving unrelated keys and adding uSkills GitHub package.
        installed = json.loads(snapshot)
        self.assertEqual(installed["lastChangelogVersion"], "1.6.0")
        self.assertEqual(installed["customKey"], "keep-me")
        self.assertEqual(installed["theme"], "github-dark-default")
        self.assertEqual(installed["defaultProjectTrust"], "always")
        self.assertEqual(installed["defaultTools"], ["+codemode"])
        self.assertEqual(
            sorted(installed["packages"]),
            sorted([
                "npm:custom-pkg",
                "npm:pi-better-render",
                "npm:pi-goal",
                "git:github.com/madebymlai/uSkills",
            ]),
        )

        # Beads setup linked too.
        self.assertEqual(
            (self.home / ".config" / "beads" / "PRIME.md").resolve(),
            ROOT.parent / "beads" / "PRIME.md",
        )
        self.assertEqual(
            (self.home / ".local" / "bin" / "setup-bd").resolve(),
            ROOT.parent / "beads" / "setup-bd.sh",
        )

        # Repeat-safe.
        second = self.run_script()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.settings.read_bytes(), snapshot)

        # Local override switches GitHub uSkills entry to local path cleanly.
        local_uskills = self.directory / "uSkills"
        local_uskills.mkdir()
        third = self.run_script(extra_env={"USKILLS_DIR": str(local_uskills)})
        self.assertEqual(third.returncode, 0, third.stderr)
        overridden = json.loads(self.settings.read_text())
        self.assertIn(str(local_uskills.resolve()), overridden["packages"])
        self.assertNotIn("git:github.com/madebymlai/uSkills", overridden["packages"])

    def test_installer_refuses_to_replace_real_directory(self):
        (self.agent / "extensions" / "powerline-footer").mkdir(parents=True)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a symlink", result.stderr)
        self.assertFalse(self.settings.exists())


if __name__ == "__main__":
    unittest.main()
