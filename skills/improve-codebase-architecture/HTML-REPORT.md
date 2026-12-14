# HTML Report Format

Author the report as JSON and compile it with the sibling `render.mjs` script, which validates the schema and injects the data into `template.html` to produce one self-contained HTML file in the OS temp directory.

## Compile and open

Run `render.mjs` from the directory containing this file (passing `-` to pipe JSON over stdin, or a file path). It validates all IDs, edges, enums, and node budgets, writes `<tmpdir>/architecture-review-<timestamp>.html`, and prints the absolute path to stdout:

```sh
node <skill-dir>/render.mjs - <<'EOF'
{ ...report json... }
EOF
```

If validation exits non-zero, fix the reported paths and rerun. Open the printed path (`xdg-open`, `open`, or `start`) and print the absolute path for the user.

## Report JSON schema

```json
{
  "repo": "org/repo",
  "date": "YYYY-MM-DD",
  "scope": {
    "summary": "Optional: set only when scoped to a specific area or user-named direction.",
    "signals": ["hotspot or change-coupling signal from git log"]
  },
  "topRecommendation": {
    "candidateId": "must-match-a-candidate-id",
    "reason": "One sentence naming the highest-leverage deepening and why."
  },
  "candidates": [
    {
      "id": "kebab-case-id",
      "title": "Short imperative naming the deepening",
      "strength": "strong | worth-exploring | speculative",
      "dependencyCategory": "in-process | local-substitutable | remote-owned | true-external",
      "problem": "One sentence naming what hurts today.",
      "deepening": "One sentence naming what changes.",
      "wins": ["Concise glossary-grounded gain (<=8 words each)"],
      "evidence": {
        "files": ["relative/path/to/file.ts"],
        "callers": "Optional: verified callers and call-site count.",
        "testingSeam": "Optional: how the deepened module is tested across its seam.",
        "explanation": "Optional: free-form rationale, edge cases checked, or migration caveats (blank lines start new paragraphs)."
      },
      "diagram": {
        "type": "graph | layers | mass | sequence",
        "before": { "summary": "Optional one-sentence hover note for Before.", "...": "..." },
        "after": { "summary": "Optional one-sentence hover note for After.", "...": "..." }
      }
    }
  ]
}
```

Include 1 to 5 verified candidates ranked by leverage. Use the exact `dependencyCategory` values from [DEEPENING.md](DEEPENING.md).

## Choosing a diagram type

Pick the diagram type that matches the candidate's structural claim; choose for clarity, never for visual variety.

### `graph`: dependencies, seam leakage, call-graph collapse, test surface

Rendered via `elkjs` with compound boxes and orthogonal routing. Default `direction` is `"TB"` (use `"LR"` only for short 3–4 node chains). Cap each side at 24 nodes (prefer 4–10).

- Set `kind` on nodes: `caller`, `module`, `shallow`, `deep`, `seam`, `adapter`, `external`, `test`, `internal`.
- Show call-graph collapse by nesting faded `internal` nodes inside a `deep` container's `children`.
- Link before → after across panels by reusing `id` for preserved modules or setting `absorbedInto: "<after-node-id>"` on `before` modules absorbed into a deep module.
- Set `kind` on edges: `call` (default), `leak` (red), `seam`, `adapter`, `test`. Add integer `step` when order matters.

```json
"before": {
  "direction": "TB",
  "nodes": [
    { "id": "caller", "label": "HTTP Routes", "subtitle": "7 callers", "kind": "caller" },
    { "id": "handler", "label": "OrderHandler", "kind": "shallow", "absorbedInto": "intake" },
    { "id": "pricing", "label": "PricingClient", "kind": "external" }
  ],
  "edges": [
    { "from": "caller", "to": "handler", "label": "submit()", "step": 1 },
    { "from": "handler", "to": "pricing", "label": "quote()", "kind": "leak", "step": 2 }
  ]
},
"after": {
  "direction": "TB",
  "nodes": [
    { "id": "caller", "label": "HTTP Routes", "subtitle": "7 callers", "kind": "caller" },
    {
      "id": "intake",
      "label": "OrderIntake",
      "subtitle": "submit(draft) -> Order",
      "kind": "deep",
      "children": [
        { "id": "val", "label": "validation", "kind": "internal" },
        { "id": "store", "label": "persistence", "kind": "internal" }
      ]
    },
    { "id": "port", "label": "PricingPort", "subtitle": "seam", "kind": "seam" }
  ],
  "edges": [
    { "from": "caller", "to": "intake", "label": "submit(draft)", "step": 1 },
    { "from": "intake", "to": "port", "label": "quote()", "kind": "seam", "step": 2 }
  ]
}
```

### `layers`: layered pass-through shallowness

Use when a call passes through stacked forwarding wrappers. Each side takes optional `caller`, optional `target`, and `layers[]` (`name`, `role`, `kind`: `shallow | deep | seam | adapter | module`, optional `file`, optional `absorbed: string[]` on a `deep` layer).

### `mass`: interface nearly as wide as implementation

Use when callers must learn many flags, invariants, or ordering rules for thin hidden logic. Each side takes `modules[]` (1–4 items), each with `name`, `kind` (`shallow | deep | module`), `interface: string[]` (each item a concrete caller-visible obligation), and `implementation: string[]` (each item a concrete hidden responsibility). Heights scale from real item counts.

### `sequence`: chatty multi-hop round-trips

Use when a caller orchestrates repeated fine-grained hops across modules that collapse into one call. Each side takes `participants[]` (2–7 items: `id`, `label`, optional `subtitle`, `kind`) and `steps[]` (`from`, `to`, `label`, optional `kind`: `call | return | leak | seam`, optional `note`). Self-calls (`from === to`) render as internal loops.

## Tone and vocabulary

Keep prose sparse and plain; diagrams carry the structural weight. Use the exact glossary terms from [DEEPENING.md](DEEPENING.md): `module`, `interface`, `implementation`, `depth`, `deep`, `shallow`, `seam`, `adapter`, `leverage`, `locality`.

Phrase wins in glossary terms (*"Locality: pricing rules stay in one module"*, *"Leverage: one interface serves 7 call sites"*, *"Interface shrinks; implementation absorbs 4 wrappers"*) rather than generic praise.
