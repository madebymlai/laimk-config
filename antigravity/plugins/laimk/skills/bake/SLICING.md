# Multi-Window Slicing

Use when context isolation beats a single window. Cut along context into the fewest self-contained vertical slices (tracer bullets), each verifiable end to end in one fresh window. When a repo-wide change cannot stay green slice by slice, sequence it as expand-contract (add the new form beside the old, migrate call sites in green batches, remove the old form once unused).

1. File a `beads` epic as a container and one child task per slice. Wire blocking edges with `bd dep add` only where one slice genuinely gates another (shared contracts or prefactoring first), leaving independent slices unblocked so `bd ready` exposes parallel work.
2. When slices share unfamiliar groundwork, dispatch one `scout` subagent to write notes outside the repository so workers skip redundant discovery.
3. Launch one `worker` subagent per `bd ready` slice in parallel, each in its own git worktree and branch off the topic branch. Create each worktree first and tell the subagent to work in that directory. Pass pointers only, such as the epic id, ticket id, note path, and topic branch tip, so workers read the source directly rather than lossy summaries. Instruct each worker to commit its work and merge the topic branch tip into its branch before reporting done.
4. As each worker finishes, merge its branch into the topic branch inside the topic worktree, remove the slice worktree and branch, close its ticket, and dispatch any newly `bd ready` slices until every child ticket is closed. Settle a blocked worker before launching downstream dependents.
