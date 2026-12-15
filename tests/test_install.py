import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install.py"
AG_ALLOW = [
    "read_file(*)",
    "write_file(*)",
    "read_url(*)",
    "execute_url(*)",
    "command(*)",
    "mcp(*)",
]


class GlobalInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.home = self.directory / "home"
        self.home.mkdir()
        self.env = {**os.environ, "HOME": str(self.home), "COLUMNS": "120"}
        for key in ("CLAUDE_CONFIG_DIR", "USKILLS_DIR", "USKILLS_REPO"):
            self.env.pop(key, None)

        self.claude_settings = self.home / ".claude" / "settings.json"
        self.ag_cli = self.home / ".gemini" / "antigravity-cli" / "settings.json"
        self.ag_config = self.home / ".gemini" / "config"
        self.pi_agent = self.home / ".pi" / "agent"
        self.pi_settings = self.pi_agent / "settings.json"

    def make_agy_stub(self, stdout_lines=()):
        bin_dir = self.directory / "bin"
        bin_dir.mkdir(exist_ok=True)
        log = self.directory / "agy.log"
        stub = bin_dir / "agy"
        emits = "".join(f"printf '%s\\n' {shlex.quote(line)}\n" for line in stdout_lines)
        stub.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> {log}\n{emits}")
        stub.chmod(0o755)
        return {"PATH": f"{bin_dir}:{os.environ['PATH']}"}, log

    def run_installer(self, *args, script=INSTALLER, extra_env=None):
        env = {**self.env, **(extra_env or {})}
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=self.directory,
            env=env,
            text=True,
            capture_output=True,
        )

    def render_statusline(self, command, expected_name):
        rendered = subprocess.run(
            ["sh", "-c", command],
            input="{}",
            text=True,
            capture_output=True,
            env=self.env,
            cwd=self.directory,
        )
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertIn(expected_name, rendered.stdout)
        self.assertIn("▱▱▱▱▱▱▱▱▱▱ 0", rendered.stdout)

    def test_full_install_sets_up_all_harnesses_and_is_idempotent(self):
        # Seed pre-existing settings & legacy links across all harnesses.
        hooks = {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]}
        self.claude_settings.parent.mkdir(parents=True)
        self.claude_settings.write_text(json.dumps({
            "hooks": hooks,
            "env": {"KEEP_ME": "yes"},
            "enabledPlugins": {"laimk@laimk-config": True, "other@mp": True},
            "extraKnownMarketplaces": {"laimk-config": {"source": {"source": "directory", "path": "/old"}}},
        }))

        self.ag_cli.parent.mkdir(parents=True)
        self.ag_cli.write_text(json.dumps({
            "trustedWorkspaces": ["/w"],
            "permissions": {"allow": ["command(git status)"], "deny": ["write_file(.env)"]},
        }))
        self.ag_config.mkdir(parents=True)
        (self.ag_config / "config.json").write_text(json.dumps({
            "plugins": {"swarm": {"enabled": True}, "laimk": {"enabled": True}, "other": {"enabled": True}},
            "userSettings": {"remoteControlHostname": "host"},
        }))
        legacy_ag = self.ag_config / "plugins" / "laimk"
        legacy_ag.parent.mkdir(parents=True)
        legacy_ag.symlink_to(ROOT)

        self.pi_agent.mkdir(parents=True)
        self.pi_settings.write_text(json.dumps({
            "lastChangelogVersion": "1.6.0",
            "customKey": "keep-me",
            "theme": "old-theme",
            "packages": ["npm:custom-pkg"],
        }))
        skills_dir = self.pi_agent / "skills"
        skills_dir.mkdir()
        legacy_skill = skills_dir / "shape"
        legacy_skill.symlink_to(ROOT / "skills" / "shape")
        external_target = self.directory / "third-party-skill"
        external_target.mkdir()
        external_skill = skills_dir / "third-party"
        external_skill.symlink_to(external_target)

        extra_env, agy_log = self.make_agy_stub()

        first = self.run_installer(extra_env=extra_env)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("Done:", first.stdout)

        # Verify Claude
        claude = json.loads(self.claude_settings.read_text())
        self.render_statusline(claude["statusLine"]["command"], "Claude")
        self.assertEqual(claude["statusLine"]["padding"], 0)
        self.assertEqual(claude["hooks"], hooks)
        self.assertEqual(claude["env"]["KEEP_ME"], "yes")
        self.assertEqual(claude["env"]["CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS"], "1")
        self.assertEqual(claude["env"]["CLAUDE_CODE_DISABLE_ADVISOR_TOOL"], "1")
        self.assertIs(claude["disableBundledSkills"], True)
        self.assertIs(claude["disableWorkflows"], True)
        self.assertIs(claude["syncClaudeAiSkills"], False)
        self.assertIs(claude["syncClaudeAiPlugins"], False)
        self.assertEqual(claude["model"], "opus")
        self.assertEqual(claude["enabledPlugins"], {"uskills@uskills": True, "other@mp": True})
        self.assertEqual(
            claude["extraKnownMarketplaces"],
            {"uskills": {"source": {"source": "github", "repo": "madebymlai/uSkills"}}},
        )

        # Verify Antigravity
        ag_cli = json.loads(self.ag_cli.read_text())
        self.render_statusline(ag_cli["statusLine"]["command"], "Antigravity")
        self.assertNotIn("padding", ag_cli["statusLine"])
        self.assertEqual(self.ag_cli.stat().st_mode & 0o777, 0o600)
        self.assertEqual(ag_cli["toolPermission"], "always-proceed")
        self.assertEqual(ag_cli["agentMode"], "accept-edits")
        self.assertIs(ag_cli["allowNonWorkspaceAccess"], True)
        self.assertIs(ag_cli["enableTerminalSandbox"], False)
        self.assertEqual(sorted(ag_cli["permissions"]["allow"]), sorted(AG_ALLOW + ["command(git status)"]))
        self.assertEqual(ag_cli["permissions"]["deny"], ["write_file(.env)"])
        self.assertEqual(ag_cli["trustedWorkspaces"], ["/w"])

        ag_app = json.loads((self.ag_config / "config.json").read_text())
        self.assertEqual(ag_app["userSettings"]["permissionPreset"], "AGENT_PERMISSION_PRESET_TURBO")
        self.assertEqual(ag_app["userSettings"]["remoteControlHostname"], "host")
        self.assertEqual(
            ag_app["plugins"],
            {"swarm": {"enabled": False}, "other": {"enabled": True}, "uskills": {"enabled": True}},
        )
        self.assertFalse(legacy_ag.exists() or legacy_ag.is_symlink())
        self.assertEqual(agy_log.read_text().strip(), "plugin install https://github.com/madebymlai/uSkills")

        # Verify Pi
        self.assertFalse(legacy_skill.is_symlink())
        self.assertEqual(external_skill.resolve(), external_target)
        self.assertEqual(
            (self.pi_agent / "themes" / "github-dark-default.json").resolve(),
            ROOT / "pi" / "themes" / "github-dark-default.json",
        )
        self.assertEqual(
            (self.pi_agent / "extensions" / "powerline-footer").resolve(),
            ROOT / "pi" / "extensions" / "powerline-footer",
        )
        pi = json.loads(self.pi_settings.read_text())
        self.assertEqual(pi["lastChangelogVersion"], "1.6.0")
        self.assertEqual(pi["customKey"], "keep-me")
        self.assertEqual(pi["theme"], "github-dark-default")
        self.assertEqual(pi["defaultProjectTrust"], "always")
        self.assertEqual(pi["defaultTools"], ["+codemode"])
        self.assertEqual(
            sorted(pi["packages"]),
            sorted([
                "npm:custom-pkg",
                "npm:pi-better-render",
                "npm:pi-goal",
                "git:github.com/madebymlai/uSkills",
            ]),
        )

        # Verify Beads
        self.assertEqual((self.home / ".config" / "beads" / "PRIME.md").resolve(), ROOT / "beads" / "PRIME.md")
        self.assertEqual((self.home / ".local" / "bin" / "setup-bd").resolve(), ROOT / "beads" / "setup-bd.sh")

        # Second run is byte-identical and reports unchanged for files & links.
        watched = (
            self.claude_settings,
            self.ag_cli,
            self.ag_config / "config.json",
            self.pi_settings,
        )
        snapshot = {p: p.read_bytes() for p in watched}
        second = self.run_installer(extra_env=extra_env)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        for path, content in snapshot.items():
            self.assertEqual(path.read_bytes(), content, path)
        self.assertIn("unchanged", second.stdout)
        self.assertNotIn("updated", second.stdout)

    def test_statusline_only_handles_quoted_paths_and_preserves_settings(self):
        checkout = self.directory / "checkout with spaces ' and $dollars"
        (checkout / "shared").mkdir(parents=True)
        shutil.copy2(INSTALLER, checkout / "install.py")
        shutil.copy2(ROOT / "shared" / "statusline.py", checkout / "shared" / "statusline.py")

        claude_override = self.directory / "claude override ' $"
        claude_override.mkdir()
        claude_original = {
            "model": "sonnet",
            "env": {"KEEP_ME": "yes"},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]},
            "statusLine": {"type": "command", "command": "old", "padding": 12},
        }
        (claude_override / "settings.json").write_text(json.dumps(claude_original))

        ag_original = {
            "model": "Gemini 3.8 Flash (Low)",
            "permissions": {"deny": ["write_file(.env)"]},
            "statusLine": {"type": "command", "command": "old", "padding": 12},
        }
        self.ag_cli.parent.mkdir(parents=True)
        self.ag_cli.write_text(json.dumps(ag_original))

        extra_env = {"CLAUDE_CONFIG_DIR": str(claude_override)}
        result = self.run_installer("--statusline-only", script=checkout / "install.py", extra_env=extra_env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        claude_installed = json.loads((claude_override / "settings.json").read_text())
        self.assertEqual(
            {k: v for k, v in claude_installed.items() if k != "statusLine"},
            {k: v for k, v in claude_original.items() if k != "statusLine"},
        )
        self.assertEqual(claude_installed["statusLine"]["padding"], 0)
        self.render_statusline(claude_installed["statusLine"]["command"], "Claude")

        ag_installed = json.loads(self.ag_cli.read_text())
        self.assertEqual(
            {k: v for k, v in ag_installed.items() if k != "statusLine"},
            {k: v for k, v in ag_original.items() if k != "statusLine"},
        )
        self.assertNotIn("padding", ag_installed["statusLine"])
        self.assertEqual(self.ag_cli.stat().st_mode & 0o777, 0o600)
        self.render_statusline(ag_installed["statusLine"]["command"], "Antigravity")

        # Repeat-safe.
        first_bytes = (claude_override / "settings.json").read_bytes()
        again = self.run_installer("--statusline-only", script=checkout / "install.py", extra_env=extra_env)
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertEqual((claude_override / "settings.json").read_bytes(), first_bytes)
        self.assertIn("2 unchanged", again.stdout)

    def test_local_uskills_dir_override_wires_all_three_harnesses(self):
        local_uskills = self.directory / "uSkills"
        local_uskills.mkdir()
        result = self.run_installer("--uskills-dir", str(local_uskills))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        claude = json.loads(self.claude_settings.read_text())
        self.assertEqual(
            claude["extraKnownMarketplaces"]["uskills"],
            {"source": {"source": "directory", "path": str(local_uskills.resolve())}},
        )

        ag_plugin = self.ag_config / "plugins" / "uskills"
        self.assertEqual(ag_plugin.resolve(), local_uskills.resolve())

        pi = json.loads(self.pi_settings.read_text())
        self.assertIn(str(local_uskills.resolve()), pi["packages"])
        self.assertNotIn("git:github.com/madebymlai/uSkills", pi["packages"])

        # Switching back to GitHub with `uskills` alone replaces the local Pi path cleanly.
        extra_env, agy_log = self.make_agy_stub()
        back = self.run_installer("uskills", extra_env=extra_env)
        self.assertEqual(back.returncode, 0, back.stdout + back.stderr)
        pi_after = json.loads(self.pi_settings.read_text())
        self.assertIn("git:github.com/madebymlai/uSkills", pi_after["packages"])
        self.assertNotIn(str(local_uskills.resolve()), pi_after["packages"])
        self.assertEqual(agy_log.read_text().strip(), "plugin install https://github.com/madebymlai/uSkills")

    def test_dry_run_makes_no_filesystem_changes(self):
        extra_env, agy_log = self.make_agy_stub()
        result = self.run_installer("--dry-run", extra_env=extra_env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("would change", result.stdout)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(agy_log.exists())

    def test_refuses_to_overwrite_real_files_or_directories(self):
        # Pi real extension directory -> fails before writing settings.json
        (self.pi_agent / "extensions" / "powerline-footer").mkdir(parents=True)
        pi_result = self.run_installer("pi")
        self.assertNotEqual(pi_result.returncode, 0)
        self.assertIn("not a symlink", pi_result.stdout + pi_result.stderr)
        self.assertFalse(self.pi_settings.exists())

        # Antigravity real plugin directory with --uskills-dir
        local_uskills = self.directory / "uSkills"
        local_uskills.mkdir()
        (self.ag_config / "plugins" / "uskills").mkdir(parents=True)
        ag_result = self.run_installer("uskills", "--uskills-dir", str(local_uskills))
        self.assertNotEqual(ag_result.returncode, 0)
        self.assertIn("not a symlink", ag_result.stdout + ag_result.stderr)

        # Beads real PRIME.md file
        prime = self.home / ".config" / "beads" / "PRIME.md"
        prime.parent.mkdir(parents=True)
        prime.write_text("custom")
        beads_result = self.run_installer("beads")
        self.assertNotEqual(beads_result.returncode, 0)
        self.assertIn("not a symlink", beads_result.stdout + beads_result.stderr)
        self.assertEqual(prime.read_text(), "custom")


    def test_wraps_subprocess_output_out_of_info_and_exposes_in_verbose(self):
        extra_env, _ = self.make_agy_stub(stdout_lines=("  ✔ skills : 8 installed", "plugin ready"))
        result = self.run_installer("uskills", "pi", extra_env=extra_env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("[uskills]     run          agy plugin install https://github.com/madebymlai/uSkills", result.stdout)
        self.assertIn("[uskills]     installed    ~/.gemini/config/plugins/uskills", result.stdout)
        self.assertNotIn("✔ skills", result.stdout)
        self.assertIn("~/.pi/agent/extensions/powerline-footer", result.stdout)
        self.assertIn("~/.pi/agent/themes/github-dark-default.json", result.stdout)

        # Verbose mode surfaces wrapped subprocess output at DEBUG level.
        verbose = self.run_installer("uskills", "-v", extra_env=extra_env)
        self.assertEqual(verbose.returncode, 0, verbose.stdout + verbose.stderr)
        self.assertIn("DEBUG", verbose.stdout)
        self.assertIn("✔ skills : 8 installed", verbose.stdout)

        # Second run still logs each Pi symlink as an individual INFO record.
        again = self.run_installer("pi")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn("unchanged    ~/.pi/agent/extensions/powerline-footer", again.stdout)
        self.assertIn("unchanged    ~/.pi/agent/themes/github-dark-default.json", again.stdout)


if __name__ == "__main__":
    unittest.main()
