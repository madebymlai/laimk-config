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
        self.agent = self.home / ".pi" / "agent"
        self.settings = self.agent / "settings.json"

    def run_script(self):
        return subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=self.directory,
            env=self.env,
            text=True,
            capture_output=True,
        )

    def test_installer_links_assets_merges_settings_prunes_stale_and_is_repeat_safe(self):
        self.agent.mkdir(parents=True)
        self.settings.write_text(json.dumps({
            "lastChangelogVersion": "1.6.0",
            "customKey": "keep-me",
            "theme": "old-theme",
        }))

        # Seed a stale link into this checkout (should be pruned) and a third-party link (should survive).
        skills_dir = self.agent / "skills"
        skills_dir.mkdir(parents=True)
        stale = skills_dir / "retired-skill"
        stale.symlink_to(ROOT.parent / "skills" / "retired-skill")
        external_target = self.directory / "third-party-skill"
        external_target.mkdir()
        external = skills_dir / "third-party"
        external.symlink_to(external_target)

        first = self.run_script()
        self.assertEqual(first.returncode, 0, first.stderr)
        snapshot = self.settings.read_bytes()

        # Stale link pruned, external link kept, checkout skills/extensions/themes linked.
        self.assertFalse(stale.is_symlink())
        self.assertEqual(external.resolve(), external_target)
        self.assertEqual((skills_dir / "shape").resolve(), ROOT.parent / "skills" / "shape")
        self.assertEqual((skills_dir / "bake").resolve(), ROOT.parent / "skills" / "bake")
        self.assertEqual(
            (self.agent / "themes" / "github-dark-default.json").resolve(),
            ROOT / "themes" / "github-dark-default.json",
        )
        self.assertEqual(
            (self.agent / "extensions" / "powerline-footer").resolve(),
            ROOT / "extensions" / "powerline-footer",
        )

        # Settings merged while preserving unrelated keys.
        installed = json.loads(snapshot)
        self.assertEqual(installed["lastChangelogVersion"], "1.6.0")
        self.assertEqual(installed["customKey"], "keep-me")
        self.assertEqual(installed["theme"], "github-dark-default")
        self.assertEqual(installed["defaultProjectTrust"], "always")
        self.assertEqual(installed["defaultTools"], ["+codemode"])
        self.assertEqual(
            installed["enabledModels"],
            [
                "deepseek/deepseek-flash",
                "openai-codex/gpt-6.2-sol",
                "openai-codex/gpt-6.2-astra",
            ],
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

    def test_installer_refuses_to_replace_real_directory(self):
        (self.agent / "skills" / "shape").mkdir(parents=True)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a symlink", result.stderr)
        self.assertFalse(self.settings.exists())


if __name__ == "__main__":
    unittest.main()
