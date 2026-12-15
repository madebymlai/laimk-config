#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["rich"]
# ///
"""Global idempotent installer for laimk-config (Claude Code, Antigravity, Pi, Beads)."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

try:
    from rich.console import Console
    from rich.markup import escape as markup_escape

    HAS_RICH = True
except ImportError:
    HAS_RICH = False


REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_USKILLS_REPO = "https://github.com/madebymlai/uSkills"
DEFAULT_USKILLS_GITHUB_SLUG = "madebymlai/uSkills"
DEFAULT_USKILLS_PI_GIT = "git:github.com/madebymlai/uSkills"
ALL_TARGETS = ("claude", "antigravity", "pi", "beads", "uskills")
STATUSLINE_TARGETS = ("claude", "antigravity")
LOG_PACE_SECONDS = 0.06


class InstallError(RuntimeError):
    """Expected installation error reported cleanly without a traceback."""


class Outcome(str, Enum):
    UPDATED = "updated"
    LINKED = "linked"
    INSTALLED = "installed"
    PRUNED = "pruned"
    UNCHANGED = "unchanged"
    SKIPPED = "skipped"
    WOULD_CHANGE = "would change"


OUTCOME_STYLE: dict[Outcome, str] = {
    Outcome.UPDATED: "green",
    Outcome.LINKED: "cyan",
    Outcome.INSTALLED: "green",
    Outcome.PRUNED: "yellow",
    Outcome.UNCHANGED: "dim",
    Outcome.SKIPPED: "yellow",
    Outcome.WOULD_CHANGE: "magenta",
}


@dataclass(frozen=True)
class InstallOptions:
    repo_root: Path
    home: Path
    claude_config_dir: Path
    targets: tuple[str, ...]
    statusline_only: bool
    install_deps: bool
    uskills_dir: Path | None
    uskills_repo: str
    dry_run: bool
    verbosity: int  # -1 quiet, 0 normal, 1 verbose
    pace_seconds: float = 0.0


@dataclass
class InstallReport:
    counts: Counter[Outcome] = field(default_factory=Counter)

    def record(self, outcome: Outcome, amount: int = 1) -> None:
        self.counts[outcome] += amount

    def summary(self) -> str:
        order = (
            Outcome.UPDATED,
            Outcome.LINKED,
            Outcome.INSTALLED,
            Outcome.PRUNED,
            Outcome.WOULD_CHANGE,
            Outcome.UNCHANGED,
            Outcome.SKIPPED,
        )
        parts = [f"{self.counts[o]} {o.value}" for o in order if self.counts[o] > 0]
        return ", ".join(parts) if parts else "nothing to do"


LEVEL_STYLE: dict[int, str] = {
    logging.DEBUG: "dim",
    logging.INFO: "cyan",
    logging.WARNING: "yellow",
    logging.ERROR: "bold red",
    logging.CRITICAL: "bold red",
}


class RichStreamHandler(logging.Handler):
    """Emit each Python log record as a single flushed Rich line without table wrapping."""

    def __init__(self, console: Any, pace_seconds: float = 0.0) -> None:
        super().__init__()
        self.console = console
        self.pace_seconds = pace_seconds
        self.setFormatter(logging.Formatter("%(asctime)s", datefmt="%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            ts = self.format(record)
            level_style = LEVEL_STYLE.get(record.levelno, "white")
            level_name = f"{record.levelname:<7}"
            message = record.getMessage()
            self.console.print(
                f"[dim]{ts}[/dim] [{level_style}]{level_name}[/{level_style}] {message}",
                soft_wrap=True,
                crop=False,
            )
            self.console.file.flush()
            if self.pace_seconds > 0 and getattr(record, "pace", True):
                time.sleep(self.pace_seconds)
        except Exception:
            self.handleError(record)


class PacedStreamHandler(logging.StreamHandler):
    """Plain StreamHandler with optional per-record pacing for interactive terminals."""

    def __init__(self, stream: Any, pace_seconds: float = 0.0) -> None:
        super().__init__(stream)
        self.pace_seconds = pace_seconds

    def emit(self, record: logging.LogRecord) -> None:
        super().emit(record)
        if self.pace_seconds > 0 and getattr(record, "pace", True):
            time.sleep(self.pace_seconds)


def configure_logging(verbosity: int, pace_seconds: float = 0.0) -> tuple[logging.Logger, bool]:
    level = logging.WARNING if verbosity < 0 else logging.DEBUG if verbosity > 0 else logging.INFO
    logger = logging.getLogger("laimk-config")
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    use_rich = HAS_RICH and sys.stdout.isatty()
    if use_rich:
        console = Console(stderr=False, highlight=False, soft_wrap=True)
        handler: logging.Handler = RichStreamHandler(console, pace_seconds=pace_seconds)
    else:
        handler = PacedStreamHandler(sys.stdout, pace_seconds=pace_seconds)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S"))

    handler.setLevel(level)
    logger.addHandler(handler)
    return logger, use_rich


_USE_RICH = False


def styled(text: str, style: str | None = None) -> str:
    if not _USE_RICH:
        return text
    escaped = markup_escape(text)
    return f"[{style}]{escaped}[/{style}]" if style else escaped


def scope_tag(scope: str, style: str = "cyan") -> str:
    return styled(f"{f'[{scope}]':<13}", style)


def display_path(path: Path, home: Path) -> str:
    try:
        rel = path.relative_to(home)
        return f"~/{rel}"
    except ValueError:
        return str(path)


def log_step(
    logger: logging.Logger,
    report: InstallReport,
    scope: str,
    outcome: Outcome,
    detail: str,
    *,
    level: int = logging.INFO,
) -> None:
    report.record(outcome)
    badge = styled(f"{outcome.value:<12}", OUTCOME_STYLE[outcome])
    logger.log(level, "%s %s %s", scope_tag(scope), badge, styled(detail))


def run_wrapped_command(
    cmd: list[str],
    *,
    scope: str,
    tool_label: str,
    display_cmd: str,
    logger: logging.Logger,
) -> None:
    logger.info("%s %s %s", scope_tag(scope), styled(f"{'run':<12}", "blue"), styled(display_cmd))
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    lines = [line.rstrip("\r\n") for line in (result.stdout or "").splitlines() if line.strip()]
    for line in lines:
        logger.debug("%s %s", scope_tag(f"{scope}:{tool_label}", "dim"), styled(line), extra={"pace": False})
    if result.returncode != 0:
        detail = "\n".join(lines[-20:]) or f"exit status {result.returncode}"
        raise InstallError(f"{tool_label} failed ({result.returncode}): {detail}")


def deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge dicts (matching jq's `. * $overlay` semantics)."""
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def unique_preserve(items: list[Any]) -> list[Any]:
    seen: list[Any] = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


def read_json_object(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InstallError(f"expected JSON object in {path}")
    return data


def merge_json_file(
    path: Path,
    transform: Callable[[dict[str, Any]], dict[str, Any]],
    *,
    scope: str,
    mode: int | None,
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> Outcome:
    existing_bytes = path.read_bytes() if path.exists() else None
    existing_mode = (path.stat().st_mode & 0o777) if path.exists() else None
    current = read_json_object(path)
    updated = transform(current)
    rendered = (json.dumps(updated, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    content_same = existing_bytes == rendered
    mode_same = mode is None or existing_mode == mode
    label = display_path(path, options.home)

    if content_same and mode_same:
        log_step(logger, report, scope, Outcome.UNCHANGED, label)
        return Outcome.UNCHANGED

    if options.dry_run:
        log_step(logger, report, scope, Outcome.WOULD_CHANGE, label)
        return Outcome.WOULD_CHANGE

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(rendered)
        if mode is not None:
            os.chmod(tmp_path, mode)
        elif existing_mode is not None:
            os.chmod(tmp_path, existing_mode)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    log_step(logger, report, scope, Outcome.UPDATED, label)
    return Outcome.UPDATED


def ensure_not_real_file(link: Path) -> None:
    if link.exists() and not link.is_symlink():
        raise InstallError(f"{link} exists and is not a symlink; move it aside first")


def ensure_symlink(
    link: Path,
    target: Path,
    *,
    scope: str,
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> Outcome:
    ensure_not_real_file(link)
    target_str = str(target)
    link_label = display_path(link, options.home)
    arrow_label = f"{link_label} -> {display_path(target, options.home)}"

    if link.is_symlink() and os.readlink(link) == target_str:
        log_step(logger, report, scope, Outcome.UNCHANGED, link_label)
        return Outcome.UNCHANGED

    if options.dry_run:
        log_step(logger, report, scope, Outcome.WOULD_CHANGE, arrow_label)
        return Outcome.WOULD_CHANGE

    link.parent.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        link.unlink()
    link.symlink_to(target_str)
    log_step(logger, report, scope, Outcome.LINKED, arrow_label)
    return Outcome.LINKED


def statusline_command(repo_root: Path, default_name: str) -> str:
    script = repo_root / "shared" / "statusline.py"
    return f"python3 {shlex.quote(str(script))} --default-name {shlex.quote(default_name)}"


def load_template(repo_root: Path, relative_path: str) -> dict[str, Any]:
    return read_json_object(repo_root / relative_path)


def is_uskills_pi_package(pkg: str, uskills_pkg: str) -> bool:
    if pkg in (DEFAULT_USKILLS_PI_GIT, uskills_pkg):
        return True
    return Path(pkg).name.lower() == "uskills"


def install_claude(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> None:
    scope = "claude"
    settings_path = options.claude_config_dir / "settings.json"
    statusline = {
        "type": "command",
        "command": statusline_command(options.repo_root, "Claude"),
        "padding": 0,
    }

    if options.statusline_only:
        merge_json_file(
            settings_path,
            lambda current: {**current, "statusLine": statusline},
            scope=scope,
            mode=None,
            options=options,
            logger=logger,
            report=report,
        )
        return

    ours = load_template(options.repo_root, "claude/settings.json")

    def transform(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, ours)
        merged["statusLine"] = statusline
        return merged

    merge_json_file(
        settings_path,
        transform,
        scope=scope,
        mode=None,
        options=options,
        logger=logger,
        report=report,
    )


def install_antigravity(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> None:
    scope = "antigravity"
    cli_settings_path = options.home / ".gemini" / "antigravity-cli" / "settings.json"
    app_config_path = options.home / ".gemini" / "config" / "config.json"
    statusline = {
        "type": "command",
        "command": statusline_command(options.repo_root, "Antigravity"),
    }

    if options.statusline_only:
        merge_json_file(
            cli_settings_path,
            lambda current: {**current, "statusLine": statusline},
            scope=scope,
            mode=0o600,
            options=options,
            logger=logger,
            report=report,
        )
        return

    cli_template = load_template(options.repo_root, "antigravity/cli-settings.json")
    cli_allow = list((cli_template.get("permissions") or {}).get("allow") or [])
    cli_base = {k: v for k, v in cli_template.items() if k != "permissions"}

    def transform_cli(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, cli_base)
        merged["statusLine"] = statusline
        permissions = dict(merged.get("permissions") or {})
        existing_allow = list(permissions.get("allow") or [])
        permissions["allow"] = sorted(set(existing_allow + cli_allow))
        merged["permissions"] = permissions
        return merged

    merge_json_file(
        cli_settings_path,
        transform_cli,
        scope=scope,
        mode=0o600,
        options=options,
        logger=logger,
        report=report,
    )

    app_template = load_template(options.repo_root, "antigravity/app-config.json")
    merge_json_file(
        app_config_path,
        lambda current: deep_merge(current, app_template),
        scope=scope,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )


def install_pi(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> None:
    scope = "pi"
    if options.statusline_only:
        log_step(logger, report, scope, Outcome.SKIPPED, "pi uses the bundled powerline-footer extension")
        return

    pi_root = options.repo_root / "pi"
    agent_dir = options.home / ".pi" / "agent"
    settings_path = agent_dir / "settings.json"

    # Pre-flight: verify no target path is occupied by a real file or directory before mutating anything.
    for kind in ("extensions", "themes"):
        src_root = pi_root / kind
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.iterdir()):
            ensure_not_real_file(agent_dir / kind / src.name)

    if options.install_deps:
        npm_dirs = [pi_root]
        ext_root = pi_root / "extensions"
        if ext_root.is_dir():
            npm_dirs.extend(sorted(d for d in ext_root.iterdir() if d.is_dir() and (d / "package.json").is_file()))
        for directory in npm_dirs:
            rel = str(directory.relative_to(options.repo_root))
            if options.dry_run:
                log_step(logger, report, scope, Outcome.WOULD_CHANGE, f"npm install ({rel})")
                continue
            npm = shutil.which("npm")
            if npm is None:
                raise InstallError("npm is required when passing --deps")
            run_wrapped_command(
                [npm, "install", "--prefix", str(directory)],
                scope=scope,
                tool_label="npm",
                display_cmd=f"npm install --prefix {rel}",
                logger=logger,
            )
            log_step(logger, report, scope, Outcome.INSTALLED, f"npm deps ({rel})")

    for kind in ("extensions", "themes"):
        src_root = pi_root / kind
        dst_root = agent_dir / kind
        if dst_root.is_dir():
            prefix = f"{src_root}/"
            for entry in sorted(dst_root.iterdir()):
                if entry.is_symlink() and not entry.exists() and os.readlink(entry).startswith(prefix):
                    if options.dry_run:
                        log_step(logger, report, scope, Outcome.WOULD_CHANGE, f"prune {display_path(entry, options.home)}")
                    else:
                        entry.unlink()
                        log_step(logger, report, scope, Outcome.PRUNED, display_path(entry, options.home))

        for src in sorted(src_root.iterdir()):
            ensure_symlink(
                dst_root / src.name,
                src,
                scope=scope,
                options=options,
                logger=logger,
                report=report,
            )

    # Prune legacy skill symlinks that pointed into this checkout (skills now come from uSkills).
    skills_dir = agent_dir / "skills"
    if skills_dir.is_dir():
        legacy_prefix = f"{options.repo_root / 'skills'}/"
        for entry in sorted(skills_dir.iterdir()):
            if entry.is_symlink() and os.readlink(entry).startswith(legacy_prefix):
                if options.dry_run:
                    log_step(logger, report, scope, Outcome.WOULD_CHANGE, f"prune {display_path(entry, options.home)}")
                else:
                    entry.unlink()
                    log_step(logger, report, scope, Outcome.PRUNED, display_path(entry, options.home))

    template = load_template(options.repo_root, "pi/settings.json")
    base_packages = list(template.get("packages") or [])
    ours = {k: v for k, v in template.items() if k != "packages"}

    def transform_pi(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, ours)
        merged["packages"] = unique_preserve(list(current.get("packages") or []) + base_packages)
        return merged

    merge_json_file(
        settings_path,
        transform_pi,
        scope=scope,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )


def install_beads(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> None:
    scope = "beads"
    if options.statusline_only:
        log_step(logger, report, scope, Outcome.SKIPPED, "beads has no statusline")
        return

    beads_root = options.repo_root / "beads"
    prime_link = options.home / ".config" / "beads" / "PRIME.md"
    cli_link = options.home / ".local" / "bin" / "setup-bd"

    # Pre-flight both links before mutating either.
    ensure_not_real_file(prime_link)
    ensure_not_real_file(cli_link)

    ensure_symlink(prime_link, beads_root / "PRIME.md", scope=scope, options=options, logger=logger, report=report)
    ensure_symlink(cli_link, beads_root / "setup-bd.sh", scope=scope, options=options, logger=logger, report=report)


def install_uskills(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
) -> None:
    scope = "uskills"
    if options.statusline_only:
        log_step(logger, report, scope, Outcome.SKIPPED, "uskills has no statusline")
        return

    # 1. Claude Code marketplace + plugin enablement
    claude_settings_path = options.claude_config_dir / "settings.json"
    if options.uskills_dir is not None:
        marketplace = {"uskills": {"source": {"source": "directory", "path": str(options.uskills_dir)}}}
    else:
        marketplace = {"uskills": {"source": {"source": "github", "repo": DEFAULT_USKILLS_GITHUB_SLUG}}}

    def transform_claude_uskills(current: dict[str, Any]) -> dict[str, Any]:
        merged = dict(current)
        marketplaces = dict(merged.get("extraKnownMarketplaces") or {})
        marketplaces.update(marketplace)
        marketplaces.pop("laimk-config", None)
        merged["extraKnownMarketplaces"] = marketplaces
        enabled = dict(merged.get("enabledPlugins") or {})
        enabled["uskills@uskills"] = True
        enabled.pop("laimk@laimk-config", None)
        merged["enabledPlugins"] = enabled
        return merged

    merge_json_file(
        claude_settings_path,
        transform_claude_uskills,
        scope=scope,
        mode=None,
        options=options,
        logger=logger,
        report=report,
    )

    # 2. Antigravity plugin enablement + install/symlink
    config_dir = options.home / ".gemini" / "config"
    app_config_path = config_dir / "config.json"

    def transform_ag_uskills(current: dict[str, Any]) -> dict[str, Any]:
        merged = dict(current)
        plugins = dict(merged.get("plugins") or {})
        plugins["uskills"] = {"enabled": True}
        plugins.pop("laimk", None)
        merged["plugins"] = plugins
        return merged

    merge_json_file(
        app_config_path,
        transform_ag_uskills,
        scope=scope,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )

    legacy_link = config_dir / "plugins" / "laimk"
    if legacy_link.is_symlink() and os.readlink(legacy_link) == str(options.repo_root):
        if options.dry_run:
            log_step(logger, report, scope, Outcome.WOULD_CHANGE, f"prune {display_path(legacy_link, options.home)}")
        else:
            legacy_link.unlink()
            log_step(logger, report, scope, Outcome.PRUNED, display_path(legacy_link, options.home))

    plugin_path = config_dir / "plugins" / "uskills"
    if options.uskills_dir is not None:
        ensure_symlink(plugin_path, options.uskills_dir, scope=scope, options=options, logger=logger, report=report)
    else:
        agy = shutil.which("agy")
        if agy is None:
            log_step(
                logger,
                report,
                scope,
                Outcome.SKIPPED,
                f"agy not found; install manually: agy plugin install {options.uskills_repo}",
                level=logging.WARNING,
            )
        elif options.dry_run:
            log_step(logger, report, scope, Outcome.WOULD_CHANGE, f"agy plugin install {options.uskills_repo}")
        else:
            if plugin_path.is_symlink():
                plugin_path.unlink()
            run_wrapped_command(
                [agy, "plugin", "install", options.uskills_repo],
                scope=scope,
                tool_label="agy",
                display_cmd=f"agy plugin install {options.uskills_repo}",
                logger=logger,
            )
            log_step(
                logger,
                report,
                scope,
                Outcome.INSTALLED,
                f"{display_path(plugin_path, options.home)} ({options.uskills_repo})",
            )

    # 3. Pi package registration
    pi_settings_path = options.home / ".pi" / "agent" / "settings.json"
    uskills_pkg = str(options.uskills_dir) if options.uskills_dir is not None else DEFAULT_USKILLS_PI_GIT

    def transform_pi_uskills(current: dict[str, Any]) -> dict[str, Any]:
        merged = dict(current)
        existing_packages = [
            pkg for pkg in (current.get("packages") or [])
            if not is_uskills_pi_package(pkg, uskills_pkg)
        ]
        merged["packages"] = unique_preserve(existing_packages + [uskills_pkg])
        return merged

    merge_json_file(
        pi_settings_path,
        transform_pi_uskills,
        scope=scope,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )


HANDLERS: dict[str, Callable[[InstallOptions, logging.Logger, InstallReport], None]] = {
    "claude": install_claude,
    "antigravity": install_antigravity,
    "pi": install_pi,
    "beads": install_beads,
    "uskills": install_uskills,
}


def parse_args(argv: list[str] | None = None) -> InstallOptions:
    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Idempotently install or update laimk-config across Claude Code, Antigravity, Pi, and Beads.",
    )
    parser.add_argument(
        "targets",
        nargs="*",
        choices=[*ALL_TARGETS, "all"],
        metavar="TARGET",
        help="Targets to install (claude, antigravity, pi, beads, uskills, all). Defaults to all.",
    )
    parser.add_argument(
        "--statusline-only",
        action="store_true",
        help="Install only the shared Catppuccin Mocha Powerline statusline (Claude Code & Antigravity).",
    )
    parser.add_argument(
        "--deps",
        action="store_true",
        help="Also run `npm install` in pi/ and pi/extensions/*/.",
    )
    parser.add_argument(
        "--uskills-dir",
        default=os.environ.get("USKILLS_DIR") or None,
        help="Path to a local uSkills checkout for live editing (defaults to USKILLS_DIR env var or GitHub).",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Show planned changes without modifying files or running external commands.",
    )
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument("-v", "--verbose", action="store_true", help="Enable verbose debug logs.")
    verbosity.add_argument("-q", "--quiet", action="store_true", help="Only print warnings and errors.")
    parser.add_argument(
        "--no-pace",
        action="store_true",
        help="Disable interactive per-log sleep pacing.",
    )

    args = parser.parse_args(argv)

    if not args.targets:
        resolved_targets = STATUSLINE_TARGETS if args.statusline_only else ALL_TARGETS
    elif "all" in args.targets:
        resolved_targets = ALL_TARGETS
    else:
        resolved_targets = tuple(dict.fromkeys(args.targets))

    uskills_dir: Path | None = None
    if args.uskills_dir:
        candidate = Path(args.uskills_dir).expanduser().resolve()
        if not candidate.is_dir():
            raise InstallError(f"USKILLS_DIR does not exist or is not a directory: {candidate}")
        uskills_dir = candidate

    home = Path(os.environ.get("HOME") or Path.home()).resolve()
    claude_dir_env = os.environ.get("CLAUDE_CONFIG_DIR")
    claude_config_dir = Path(claude_dir_env).expanduser() if claude_dir_env else home / ".claude"
    interactive = sys.stdout.isatty() and not os.environ.get("CI")
    verbosity_level = -1 if args.quiet else 1 if args.verbose else 0
    pace_seconds = LOG_PACE_SECONDS if (interactive and verbosity_level >= 0 and not args.no_pace) else 0.0

    return InstallOptions(
        repo_root=REPO_ROOT,
        home=home,
        claude_config_dir=claude_config_dir,
        targets=resolved_targets,
        statusline_only=args.statusline_only,
        install_deps=args.deps,
        uskills_dir=uskills_dir,
        uskills_repo=os.environ.get("USKILLS_REPO") or DEFAULT_USKILLS_REPO,
        dry_run=args.dry_run,
        verbosity=verbosity_level,
        pace_seconds=pace_seconds,
    )


def run(options: InstallOptions) -> InstallReport:
    global _USE_RICH
    logger, _USE_RICH = configure_logging(options.verbosity, pace_seconds=options.pace_seconds)
    report = InstallReport()

    mode = "dry-run" if options.dry_run else "statusline-only" if options.statusline_only else "install"
    uskills_label = (
        display_path(options.uskills_dir, options.home)
        if options.uskills_dir is not None
        else "github"
    )
    logger.info(
        "%s mode=%s targets=%s uskills=%s",
        scope_tag("install", "bold"),
        styled(mode, "cyan"),
        styled(",".join(options.targets)),
        styled(uskills_label),
    )

    for target in options.targets:
        HANDLERS[target](options, logger, report)

    logger.info("%s %s %s", scope_tag("install", "bold"), styled("Done:", "bold green"), styled(report.summary()))
    return report


def main(argv: list[str] | None = None) -> int:
    try:
        options = parse_args(argv)
        run(options)
    except InstallError as exc:
        global _USE_RICH
        logger = logging.getLogger("laimk-config")
        if not logger.handlers:
            logger, _USE_RICH = configure_logging(0)
        logger.error("%s %s", styled("error:", "bold red"), styled(str(exc)))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
