#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["rich"]
# ///
"""Global idempotent installer for laimk-config (Claude Code, Antigravity, Pi, Beads)."""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

try:
    from rich.console import Console
    from rich.logging import RichHandler
    from rich.markup import escape as markup_escape

    HAS_RICH = True
except ImportError:
    HAS_RICH = False


REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_USKILLS_REPO = "https://github.com/madebymlai/uSkills"
DEFAULT_USKILLS_GITHUB_SLUG = "madebymlai/uSkills"
DEFAULT_USKILLS_PI_GIT = "git:github.com/madebymlai/uSkills"
ALL_TARGETS = ("claude", "antigravity", "pi", "beads")
STATUSLINE_TARGETS = ("claude", "antigravity")
SECTION_PACE_SECONDS = 0.08
STEP_PACE_SECONDS = 0.045

MARKUP_TAG_RE = re.compile(r"\[/?[a-zA-Z0-9_ ]+\]")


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
    stream_pace: bool = False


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


class PlainFormatter(logging.Formatter):
    """Fallback formatter when Rich is not installed."""

    def format(self, record: logging.LogRecord) -> str:
        rendered = super().format(record)
        return MARKUP_TAG_RE.sub("", rendered)


def configure_logging(verbosity: int) -> tuple[logging.Logger, Any]:
    level = logging.WARNING if verbosity < 0 else logging.DEBUG if verbosity > 0 else logging.INFO
    logger = logging.getLogger("laimk-config")
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    console: Any = None
    if HAS_RICH:
        console = Console(stderr=False, highlight=False)
        handler: logging.Handler = RichHandler(
            console=console,
            show_time=True,
            show_level=True,
            show_path=False,
            markup=True,
            rich_tracebacks=True,
            log_time_format="%H:%M:%S",
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(PlainFormatter("%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S"))

    handler.setLevel(level)
    logger.addHandler(handler)
    return logger, console


def pace(options: InstallOptions, seconds: float) -> None:
    if options.stream_pace and seconds > 0:
        sys.stdout.flush()
        time.sleep(seconds)


def status_spinner(console: Any, options: InstallOptions, message: str) -> Any:
    if HAS_RICH and console is not None and options.stream_pace:
        return console.status(f"[cyan]{message}[/cyan]", spinner="dots")
    return nullcontext()


def escape_text(text: str) -> str:
    return markup_escape(text) if HAS_RICH else text


def display_path(path: Path, home: Path) -> str:
    try:
        rel = path.relative_to(home)
        return f"~/{rel}"
    except ValueError:
        return str(path)


def log_step(
    logger: logging.Logger,
    report: InstallReport,
    outcome: Outcome,
    detail: str,
    *,
    options: InstallOptions | None = None,
    level: int = logging.INFO,
) -> None:
    report.record(outcome)
    style = OUTCOME_STYLE[outcome]
    badge = f"[{style}]{outcome.value:<12}[/{style}]"
    logger.log(level, f"  {badge} {detail}")
    if options is not None:
        pace(options, STEP_PACE_SECONDS)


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
    label = escape_text(display_path(path, options.home))

    if content_same and mode_same:
        log_step(logger, report, Outcome.UNCHANGED, label, options=options)
        return Outcome.UNCHANGED

    if options.dry_run:
        log_step(logger, report, Outcome.WOULD_CHANGE, label, options=options)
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

    log_step(logger, report, Outcome.UPDATED, label, options=options)
    return Outcome.UPDATED


def ensure_not_real_file(link: Path) -> None:
    if link.exists() and not link.is_symlink():
        raise InstallError(f"{link} exists and is not a symlink; move it aside first")


def ensure_symlink(
    link: Path,
    target: Path,
    *,
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
    log_unchanged: bool = True,
) -> Outcome:
    ensure_not_real_file(link)
    target_str = str(target)
    label = f"{escape_text(display_path(link, options.home))} -> {escape_text(display_path(target, options.home))}"

    if link.is_symlink() and os.readlink(link) == target_str:
        if log_unchanged:
            log_step(logger, report, Outcome.UNCHANGED, escape_text(display_path(link, options.home)), options=options)
        else:
            report.record(Outcome.UNCHANGED)
            logger.debug("  [dim]unchanged   [/dim] %s", escape_text(display_path(link, options.home)))
        return Outcome.UNCHANGED

    if options.dry_run:
        log_step(logger, report, Outcome.WOULD_CHANGE, label, options=options)
        return Outcome.WOULD_CHANGE

    link.parent.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        link.unlink()
    link.symlink_to(target_str)
    log_step(logger, report, Outcome.LINKED, label, options=options)
    return Outcome.LINKED


def statusline_command(repo_root: Path, default_name: str) -> str:
    script = repo_root / "shared" / "statusline.py"
    return f"python3 {shlex.quote(str(script))} --default-name {shlex.quote(default_name)}"


def load_template(repo_root: Path, relative_path: str) -> dict[str, Any]:
    return read_json_object(repo_root / relative_path)


def install_claude(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
    console: Any,
) -> None:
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
            mode=None,
            options=options,
            logger=logger,
            report=report,
        )
        return

    ours = load_template(options.repo_root, "claude/settings.json")
    if options.uskills_dir is not None:
        marketplace = {"uskills": {"source": {"source": "directory", "path": str(options.uskills_dir)}}}
    else:
        marketplace = {"uskills": {"source": {"source": "github", "repo": DEFAULT_USKILLS_GITHUB_SLUG}}}

    def transform(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, ours)
        merged["statusLine"] = statusline
        marketplaces = dict(merged.get("extraKnownMarketplaces") or {})
        marketplaces.update(marketplace)
        marketplaces.pop("laimk-config", None)
        merged["extraKnownMarketplaces"] = marketplaces
        enabled = dict(merged.get("enabledPlugins") or {})
        enabled.pop("laimk@laimk-config", None)
        merged["enabledPlugins"] = enabled
        return merged

    merge_json_file(
        settings_path,
        transform,
        mode=None,
        options=options,
        logger=logger,
        report=report,
    )


def install_antigravity(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
    console: Any,
) -> None:
    cli_settings_path = options.home / ".gemini" / "antigravity-cli" / "settings.json"
    config_dir = options.home / ".gemini" / "config"
    app_config_path = config_dir / "config.json"
    statusline = {
        "type": "command",
        "command": statusline_command(options.repo_root, "Antigravity"),
    }

    if options.statusline_only:
        merge_json_file(
            cli_settings_path,
            lambda current: {**current, "statusLine": statusline},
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
        mode=0o600,
        options=options,
        logger=logger,
        report=report,
    )

    app_template = load_template(options.repo_root, "antigravity/app-config.json")

    def transform_app(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, app_template)
        plugins = dict(merged.get("plugins") or {})
        plugins.pop("laimk", None)
        merged["plugins"] = plugins
        return merged

    merge_json_file(
        app_config_path,
        transform_app,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )

    # Remove legacy laimk plugin symlink if it pointed at this checkout.
    legacy_link = config_dir / "plugins" / "laimk"
    if legacy_link.is_symlink() and os.readlink(legacy_link) == str(options.repo_root):
        if options.dry_run:
            log_step(
                logger,
                report,
                Outcome.WOULD_CHANGE,
                f"prune {escape_text(display_path(legacy_link, options.home))}",
                options=options,
            )
        else:
            legacy_link.unlink()
            log_step(logger, report, Outcome.PRUNED, escape_text(display_path(legacy_link, options.home)), options=options)

    # Wire uSkills plugin: symlink USKILLS_DIR or install from GitHub via `agy`.
    plugin_path = config_dir / "plugins" / "uskills"
    if options.uskills_dir is not None:
        ensure_symlink(plugin_path, options.uskills_dir, options=options, logger=logger, report=report)
        return

    agy = shutil.which("agy")
    if agy is None:
        log_step(
            logger,
            report,
            Outcome.SKIPPED,
            f"agy not found; install manually: agy plugin install {escape_text(options.uskills_repo)}",
            options=options,
            level=logging.WARNING,
        )
        return

    if options.dry_run:
        log_step(
            logger,
            report,
            Outcome.WOULD_CHANGE,
            f"agy plugin install {escape_text(options.uskills_repo)}",
            options=options,
        )
        return

    if plugin_path.is_symlink():
        plugin_path.unlink()
    with status_spinner(console, options, f"Installing uSkills via agy ({options.uskills_repo})..."):
        result = subprocess.run(
            [agy, "plugin", "install", options.uskills_repo],
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise InstallError(f"agy plugin install failed: {detail}")
    if result.stdout.strip():
        logger.debug("  agy: %s", escape_text(result.stdout.strip()))
    log_step(logger, report, Outcome.INSTALLED, f"uskills plugin ({escape_text(options.uskills_repo)})", options=options)


def install_pi(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
    console: Any,
) -> None:
    if options.statusline_only:
        log_step(logger, report, Outcome.SKIPPED, "pi uses the bundled powerline-footer extension", options=options)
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
            rel = escape_text(str(directory.relative_to(options.repo_root)))
            if options.dry_run:
                log_step(logger, report, Outcome.WOULD_CHANGE, f"npm install ({rel})", options=options)
                continue
            npm = shutil.which("npm")
            if npm is None:
                raise InstallError("npm is required when passing --deps")
            with status_spinner(console, options, f"Running npm install in {rel}..."):
                result = subprocess.run([npm, "install", "--prefix", str(directory)], capture_output=True, text=True)
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip()
                raise InstallError(f"npm install failed in {rel}: {detail}")
            log_step(logger, report, Outcome.INSTALLED, f"npm deps ({rel})", options=options)

    for kind in ("extensions", "themes"):
        src_root = pi_root / kind
        dst_root = agent_dir / kind
        if dst_root.is_dir():
            prefix = f"{src_root}/"
            for entry in sorted(dst_root.iterdir()):
                if entry.is_symlink() and not entry.exists() and os.readlink(entry).startswith(prefix):
                    if options.dry_run:
                        log_step(
                            logger,
                            report,
                            Outcome.WOULD_CHANGE,
                            f"prune {escape_text(display_path(entry, options.home))}",
                            options=options,
                        )
                    else:
                        entry.unlink()
                        log_step(logger, report, Outcome.PRUNED, escape_text(display_path(entry, options.home)), options=options)

        unchanged_count = 0
        for src in sorted(src_root.iterdir()):
            outcome = ensure_symlink(
                dst_root / src.name,
                src,
                options=options,
                logger=logger,
                report=report,
                log_unchanged=False,
            )
            if outcome == Outcome.UNCHANGED:
                unchanged_count += 1
        if unchanged_count:
            noun = "link" if unchanged_count == 1 else "links"
            logger.info(
                "  [dim]unchanged   [/dim] %s (%d %s)",
                escape_text(display_path(dst_root, options.home)),
                unchanged_count,
                noun,
            )
            pace(options, STEP_PACE_SECONDS)

    # Prune legacy skill symlinks that pointed into this checkout (skills now come from uSkills).
    skills_dir = agent_dir / "skills"
    if skills_dir.is_dir():
        legacy_prefix = f"{options.repo_root / 'skills'}/"
        for entry in sorted(skills_dir.iterdir()):
            if entry.is_symlink() and os.readlink(entry).startswith(legacy_prefix):
                if options.dry_run:
                    log_step(
                        logger,
                        report,
                        Outcome.WOULD_CHANGE,
                        f"prune {escape_text(display_path(entry, options.home))}",
                        options=options,
                    )
                else:
                    entry.unlink()
                    log_step(logger, report, Outcome.PRUNED, escape_text(display_path(entry, options.home)), options=options)

    template = load_template(options.repo_root, "pi/settings.json")
    base_packages = list(template.get("packages") or [])
    ours = {k: v for k, v in template.items() if k != "packages"}
    uskills_pkg = str(options.uskills_dir) if options.uskills_dir is not None else DEFAULT_USKILLS_PI_GIT

    def transform_pi(current: dict[str, Any]) -> dict[str, Any]:
        merged = deep_merge(current, ours)
        existing_packages = [
            pkg for pkg in (current.get("packages") or [])
            if pkg not in (DEFAULT_USKILLS_PI_GIT, uskills_pkg)
        ]
        merged["packages"] = unique_preserve(existing_packages + base_packages + [uskills_pkg])
        return merged

    merge_json_file(
        settings_path,
        transform_pi,
        mode=0o644,
        options=options,
        logger=logger,
        report=report,
    )


def install_beads(
    options: InstallOptions,
    logger: logging.Logger,
    report: InstallReport,
    console: Any,
) -> None:
    if options.statusline_only:
        log_step(logger, report, Outcome.SKIPPED, "beads has no statusline", options=options)
        return

    beads_root = options.repo_root / "beads"
    prime_link = options.home / ".config" / "beads" / "PRIME.md"
    cli_link = options.home / ".local" / "bin" / "setup-bd"

    # Pre-flight both links before mutating either.
    ensure_not_real_file(prime_link)
    ensure_not_real_file(cli_link)

    ensure_symlink(prime_link, beads_root / "PRIME.md", options=options, logger=logger, report=report)
    ensure_symlink(cli_link, beads_root / "setup-bd.sh", options=options, logger=logger, report=report)


HANDLERS: dict[str, Callable[[InstallOptions, logging.Logger, InstallReport, Any], None]] = {
    "claude": install_claude,
    "antigravity": install_antigravity,
    "pi": install_pi,
    "beads": install_beads,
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
        help="Targets to install (claude, antigravity, pi, beads, all). Defaults to all.",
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
        help="Disable interactive line-by-line log pacing.",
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
        stream_pace=interactive and verbosity_level >= 0 and not args.no_pace,
    )


def run(options: InstallOptions) -> InstallReport:
    logger, console = configure_logging(options.verbosity)
    report = InstallReport()

    mode = "dry-run" if options.dry_run else "statusline-only" if options.statusline_only else "install"
    uskills_label = (
        escape_text(display_path(options.uskills_dir, options.home))
        if options.uskills_dir is not None
        else "github"
    )
    logger.info(
        "[bold]laimk-config[/bold] · mode=[cyan]%s[/cyan] · targets=%s · uSkills=%s",
        mode,
        ", ".join(options.targets),
        uskills_label,
    )
    pace(options, SECTION_PACE_SECONDS)

    total = len(options.targets)
    for index, target in enumerate(options.targets, start=1):
        logger.info("[bold cyan](%d/%d) %s[/bold cyan]", index, total, target)
        pace(options, STEP_PACE_SECONDS)
        HANDLERS[target](options, logger, report, console)
        if index < total:
            pace(options, SECTION_PACE_SECONDS)

    logger.info("[bold green]Done:[/bold green] %s", report.summary())
    return report


def main(argv: list[str] | None = None) -> int:
    try:
        options = parse_args(argv)
        run(options)
    except InstallError as exc:
        logger = logging.getLogger("laimk-config")
        if not logger.handlers:
            logger, _ = configure_logging(0)
        logger.error("[bold red]error:[/bold red] %s", escape_text(str(exc)))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
