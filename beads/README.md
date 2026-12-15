# Beads

Global Beads prompt ([`PRIME.md`](PRIME.md)) and workspace initializer ([`setup-bd.sh`](setup-bd.sh)) for ephemeral multi-window handoff state.

## Install

Installed automatically by the root installer (or individually):

```sh
../install.py beads
```

This symlinks:

- `~/.config/beads/PRIME.md` -> `beads/PRIME.md`
- `~/.local/bin/setup-bd` -> `beads/setup-bd.sh`

## Initialize a workspace

```sh
setup-bd init [dir]
```

Initializes a stealth `.beads` workspace and configures required validation sections for epics (`Context, Decisions, Testing Seams`) and tasks (`What to Build`). Safe to run again.
