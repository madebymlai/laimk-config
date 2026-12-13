# Shared instructions for the projects in ~/git

## Git

Stay on the current branch unless asked to switch. Follow the repo's branch flow: if it uses pull requests (per its guidelines, PR merges in recent `git log`, or branch protection), push a new branch and open a PR when done; otherwise keep it local, merge it into the base branch when done, and leave pushing to the user.

## bd (beads)

bd (beads) is ephemeral agent-to-agent handoff state. Run `bd prime` before the first beads action in a session and again after context compaction, and follow what it prints.

Initialize a workspace with `setup-bd init`.

Never name bd issues in comments, branch names or commits.

## Workflow

Review findings are claims, not instructions. Before making review-driven edits, freeze the findings into a closed docket and classify each as FIX or WONTFIX against the governing spec, the documented standards, and the changed lines. Address only FIX items. A finding whose fix adds complexity without fixing a defect is WONTFIX. A follow-up review verifies those fixes and any regression they introduced; it does not expand into unchanged code.

Keep subagent briefs blind whenever you want independent findings or judgment: pass only task-relevant inputs, leaving the search and solution space open. Withhold your reasoning, conclusions, and priming cues (such as unrequested examples, categories, or candidate options) so the subagent does not anchor on your priors.

## Design

Design for the current and next contract version, with no backward-compatibility shims or legacy code paths.

Parse raw values into domain types at the boundary.

Define special cases and errors out of existence where the semantics allow.

## Glossary

**Complexity** is anything about the structure of a system that makes it hard to understand or modify. It shows as **change amplification** (one conceptual change has to be made in many places), **cognitive load** (how much a developer must hold in mind to make a change) and **unknown unknowns** (you cannot tell which code a change must touch, or what you needed to know), the worst of the three, because nothing announces it. Its causes are **dependencies**, where code cannot be understood in isolation, and **obscurity**, where important information is not obvious. It is not a line count: a longer version that lowers what the next reader must hold in mind is the simpler one. No single change makes a system complex; it accumulates in small increments, which is why each one is worth refusing.
