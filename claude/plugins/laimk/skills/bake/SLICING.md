# Multi-Window Slicing

Use when **context isolation** beats a single window. Cut along context into the fewest self-contained **vertical slices** (**tracer bullets**), each verifiable end to end in one fresh window. For a **wide refactor** whose **blast radius** breaks call sites repo-wide, sequence it as **expand–contract** (add the new form beside the old, migrate call sites in green batches, remove the old form once unused).

1. **Track the graph.** File a `beads` epic as a container, create one child task per slice with its acceptance criteria, and wire blocking edges with `bd dep add`.
2. **Explore once.** When slices share unfamiliar groundwork, dispatch one `laimk:scout` to write notes outside the repository so workers skip redundant discovery.
3. **Work the frontier.** Launch one `laimk:worker` per `bd ready` slice in parallel, each in its own git worktree and branch off the topic branch. Create each worktree first and tell the subagent to work in that directory (or spawn it with `isolation: "worktree"`). Pass pointers only (epic id, ticket id, note path, topic branch tip) to prevent **lossy handoffs**. Instruct each worker to commit its work and merge the topic branch tip into its branch before reporting done.
4. **Integrate wave by wave.** As each worker finishes, merge its branch into the topic branch inside the topic worktree, remove the slice worktree and branch, close its ticket, and dispatch any newly `bd ready` slices until every child ticket is closed. Settle a blocked worker before launching downstream dependents.
