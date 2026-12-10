# Beads

For existing work, use this order: `bd ready` -> `bd show <id>` -> `bd update <id> --claim` -> work -> `bd close <id>`.
For dependency graphs, create child tasks with `--parent <epic-id>`, then wire blockers with `bd dep add <blocked> <blocker>`; parent links group work, dependency links control execution order; verify with `bd children <epic-id> --pretty`.

Essential commands:
```bash
bd create --title="Summary" --description="..." --type=epic|task|bug|feature --priority=2 --validate
bd create --title="Child slice" --description="..." --type=task --parent <epic-id> --validate
bd update <id> --title="..." --description="..." --notes="..." --design="..."
bd close <id> --reason="explanation"
bd dep add <blocked> <blocker>
```
Priority is `0-4` or `P0-P4`; lower numbers mean higher priority.

Useful checks:
```bash
bd list --status=open
bd list --status=in_progress
bd blocked
bd lint
bd search <keyword> --status=all|open|closed
bd dep tree <id> --direction=both
bd children <epic-id> --pretty
```

Workflow:
- Beads holds ephemeral agent-to-agent handoff state: a handoff issue written when pausing `/prep`, or an epic and child slices created by `/bake` for multi-window work.
- Epics are containers; implement their child tasks along the `bd ready` frontier and close ephemeral items once the work lands.
- Use `bd supersede <id> --with=<new-id>` when replacing an issue with newer work.

Rules: use `--json` when parsing output; pass `--validate` on `bd create` so `bd` enforces the workspace's required sections; never use `bd edit`; only mutate or close beads for work actually completed.
