import test from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const execFileAsync = promisify(execFile);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const renderScript = path.resolve(
  __dirname,
  "../skills/improve-codebase-architecture/render.mjs",
);

const { validateReport, renderHtml } = await import(renderScript);

function makeValidReport() {
  return {
    repo: "acme/checkout",
    date: "2026-12-14",
    scope: {
      summary: "Scoped via git hotspots and change coupling across orders, pricing, and billing.",
      signals: [
        "orders/intake.ts + pricing/quote.ts co-changed in 14/18 commits",
        "billing/pipeline.ts: 5 pass-through wrappers averaging 16 LOC",
      ],
    },
    topRecommendation: {
      candidateId: "order-intake",
      reason: "Consolidates four shallow modules behind one deep interface and stops pricing leakage across the seam.",
    },
    candidates: [
      {
        id: "order-intake",
        title: "Collapse the Order intake pipeline",
        strength: "strong",
        dependencyCategory: "remote-owned",
        problem: "Order intake splits one invariant across four shallow modules while pricing leaks across the persistence seam.",
        deepening: "Merge validation, mapping, and persistence behind one deep OrderIntake module with a single PricingPort seam.",
        wins: [
          "Locality: pricing rules stay inside one module",
          "Leverage: one interface serves 7 call sites",
          "Delete 3 shallow modules and their unit tests",
        ],
        evidence: {
          files: [
            "src/orders/handler.ts",
            "src/orders/validator.ts",
            "src/orders/repo.ts",
            "src/pricing/client.ts",
          ],
          callers: "7 HTTP handlers and 1 CLI importer call submitOrder(); none depend on Validator or Repo directly.",
          testingSeam: "Inject in-memory PricingAdapter at PricingPort; replace per-wrapper unit tests with OrderIntake tests.",
          explanation: "Git history shows 14 of the last 18 edits to order intake also touched pricing quote serialization.\n\nMoving quote lookup behind PricingPort keeps the domain invariant atomic and lets tests swap the remote pricing service cleanly.",
        },
        diagram: {
          type: "graph",
          before: {
            summary: "Callers traverse three shallow modules while OrderRepo leaks into PricingClient.",
            direction: "LR",
            nodes: [
              { id: "caller", label: "HTTP Routes", subtitle: "7 callers", kind: "caller" },
              { id: "handler", label: "OrderHandler", subtitle: "pass-through", kind: "shallow", absorbedInto: "deep-intake" },
              { id: "validator", label: "OrderValidator", subtitle: "field checks", kind: "shallow", absorbedInto: "deep-intake" },
              { id: "repo", label: "OrderRepo", subtitle: "SQL + glue", kind: "shallow", absorbedInto: "deep-intake" },
              { id: "pricing", label: "PricingClient", subtitle: "HTTP service", kind: "external" },
            ],
            edges: [
              { from: "caller", to: "handler", label: "submit()", step: 1 },
              { from: "handler", to: "validator", label: "validate()", step: 2 },
              { from: "validator", to: "repo", label: "persist()", step: 3 },
              { from: "repo", to: "pricing", label: "fetchQuote()", kind: "leak", step: 4 },
            ],
          },
          after: {
            summary: "One deep OrderIntake module absorbs the wrappers and isolates pricing behind PricingPort.",
            direction: "LR",
            nodes: [
              { id: "caller", label: "HTTP Routes", subtitle: "7 callers", kind: "caller" },
              {
                id: "deep-intake",
                label: "OrderIntake",
                subtitle: "submit(draft) -> Order",
                kind: "deep",
                children: [
                  { id: "int-val", label: "validation", kind: "internal" },
                  { id: "int-map", label: "mapping", kind: "internal" },
                  { id: "int-store", label: "persistence", kind: "internal" },
                ],
              },
              { id: "port", label: "PricingPort", subtitle: "seam", kind: "seam" },
              { id: "http-adapter", label: "HttpPricing", subtitle: "prod adapter", kind: "adapter" },
              { id: "mem-adapter", label: "InMemoryPricing", subtitle: "test adapter", kind: "test" },
            ],
            edges: [
              { from: "caller", to: "deep-intake", label: "submit(draft)", step: 1 },
              { from: "deep-intake", to: "port", label: "quote()", kind: "seam", step: 2 },
              { from: "port", to: "http-adapter", kind: "adapter" },
              { from: "port", to: "mem-adapter", kind: "test" },
            ],
          },
        },
      },
      {
        id: "billing-layers",
        title: "Flatten the invoice export pass-through stack",
        strength: "strong",
        dependencyCategory: "local-substitutable",
        problem: "Every invoice export traverses five thin modules that only re-wrap the same DTO.",
        deepening: "Collapse the pass-through layers into one InvoiceExporter module tested against local SQLite.",
        wins: [
          "Depth: five wrappers become one interface",
          "Locality: schema changes edit one file",
          "Internal DB seam stays hidden from callers",
        ],
        evidence: {
          files: [
            "src/billing/controller.ts",
            "src/billing/facade.ts",
            "src/billing/service.ts",
            "src/billing/mapper.ts",
            "src/billing/dao.ts",
          ],
          testingSeam: "Test InvoiceExporter against in-memory SQLite; keep the storage seam internal.",
        },
        diagram: {
          type: "layers",
          before: {
            summary: "Five forwarding wrappers re-wrap the same DTO on every export.",
            caller: "Export CLI & Cron",
            target: "SQLite / Postgres",
            layers: [
              { name: "BillingController", role: "Forwards request args unchanged", kind: "shallow", file: "controller.ts" },
              { name: "BillingFacade", role: "Delegates to BillingService", kind: "shallow", file: "facade.ts" },
              { name: "BillingService", role: "Calls Mapper then DAO", kind: "shallow", file: "service.ts" },
              { name: "InvoiceMapper", role: "Renames 4 camelCase fields", kind: "shallow", file: "mapper.ts" },
              { name: "InvoiceDAO", role: "Runs one SELECT query", kind: "shallow", file: "dao.ts" },
            ],
          },
          after: {
            summary: "One deep InvoiceExporter owns query, projection, and retry invariants behind an internal seam.",
            caller: "Export CLI & Cron",
            target: "SQLite / Postgres (internal seam)",
            layers: [
              {
                name: "InvoiceExporter",
                role: "Owns query, projection, formatting, and retry invariants behind exportInvoice(id)",
                kind: "deep",
                file: "src/billing/exporter.ts",
                absorbed: ["Controller glue", "Facade", "Service", "DTO Mapper", "DAO query"],
              },
            ],
          },
        },
      },
      {
        id: "tax-calculator",
        title: "Deepen the tax rules interface",
        strength: "worth-exploring",
        dependencyCategory: "in-process",
        problem: "Callers must supply six configuration flags and invoke three helpers in a strict sequence to compute tax.",
        deepening: "Replace the flag-heavy helpers with one pure calculateTax(order) interface that hides jurisdiction lookup.",
        wins: [
          "Interface shrinks from 6 inputs to 1 domain value",
          "Ordering invariant enforced by implementation",
          "Pure in-process module: test directly without adapters",
        ],
        evidence: {
          files: ["src/tax/jurisdiction.ts", "src/tax/rates.ts", "src/tax/rounding.ts"],
          testingSeam: "In-process pure module: assert calculateTax(order) outcomes directly.",
        },
        diagram: {
          type: "mass",
          before: {
            summary: "Callers must learn six flags and ordering constraints for thin tax helpers.",
            modules: [
              {
                name: "TaxHelpers (3 shallow modules)",
                kind: "shallow",
                interface: [
                  "resolveJurisdiction(zip, country)",
                  "loadRateTable(year, isB2B)",
                  "applyRounding(cents, mode)",
                  "Caller enforces call order",
                  "Caller handles null VAT fallback",
                  "Caller passes currency precision",
                ],
                implementation: [
                  "Map zip prefix to region",
                  "Look up static rate entry",
                  "Half-even cent rounding",
                ],
              },
            ],
          },
          after: {
            summary: "One pure calculateTax(order) interface hides all jurisdiction and rounding rules.",
            modules: [
              {
                name: "TaxEngine",
                kind: "deep",
                interface: ["calculateTax(order) -> TaxBreakdown"],
                implementation: [
                  "Jurisdiction resolution from shipping address",
                  "B2B VAT exemption rules",
                  "Effective-date rate table selection",
                  "Jurisdiction-specific rounding modes",
                  "Zero-rate fallback for digital goods",
                  "Line-item allocation without penny drift",
                ],
              },
            ],
          },
        },
      },
      {
        id: "cart-checkout",
        title: "Collapse chatty checkout reservation round-trips",
        strength: "worth-exploring",
        dependencyCategory: "true-external",
        problem: "Checkout orchestrates four sequential round-trips across Cart, Inventory, and Stripe from the route handler.",
        deepening: "Move reservation and payment coordination into CheckoutSession behind one external PaymentPort.",
        wins: [
          "Route handler drops from 6 hops to 1 call",
          "Partial-reservation rollback lives inside one seam",
          "Mock only the third-party Stripe adapter",
        ],
        evidence: {
          files: ["src/routes/checkout.ts", "src/inventory/hold.ts", "src/payments/stripe.ts"],
          testingSeam: "Inject a mock PaymentAdapter at PaymentPort for third-party Stripe calls.",
        },
        diagram: {
          type: "sequence",
          before: {
            summary: "The route handler coordinates six sequential hops and leaks rollback handling.",
            participants: [
              { id: "route", label: "CheckoutRoute", kind: "caller" },
              { id: "cart", label: "CartStore", kind: "shallow" },
              { id: "inv", label: "InventoryHold", kind: "shallow" },
              { id: "stripe", label: "StripeAPI", kind: "external" },
            ],
            steps: [
              { from: "route", to: "cart", label: "loadItems(cartId)" },
              { from: "cart", to: "route", label: "items[]", kind: "return" },
              { from: "route", to: "inv", label: "reserve(items)" },
              { from: "route", to: "stripe", label: "charge(total)", kind: "leak", note: "leaks rollback on failure" },
              { from: "route", to: "inv", label: "releaseOnError()", kind: "leak" },
              { from: "route", to: "cart", label: "markPurchased()" },
            ],
          },
          after: {
            summary: "One call into CheckoutSession handles reservation rollback internally behind PaymentPort.",
            participants: [
              { id: "route", label: "CheckoutRoute", kind: "caller" },
              { id: "session", label: "CheckoutSession", subtitle: "deep module", kind: "deep" },
              { id: "port", label: "PaymentPort", subtitle: "seam", kind: "seam" },
              { id: "stripe", label: "StripeAdapter", kind: "adapter" },
            ],
            steps: [
              { from: "route", to: "session", label: "complete(cartId)" },
              { from: "session", to: "session", label: "reserve + rollback guard", note: "internal" },
              { from: "session", to: "port", label: "charge(amount)", kind: "seam" },
              { from: "port", to: "stripe", label: "POST /charges" },
              { from: "session", to: "route", label: "Receipt", kind: "return" },
            ],
          },
        },
      },
    ],
  };
}

test("validateReport accepts a complete report covering all four diagram types", () => {
  const result = validateReport(makeValidReport());
  assert.equal(result.ok, true, `Expected valid report, got errors: ${result.errors?.join("; ")}`);
  assert.deepEqual(result.errors, []);
});

test("validateReport rejects non-canonical DEEPENING.md dependencyCategory", () => {
  const report = makeValidReport();
  report.candidates[0].dependencyCategory = "ports & adapters";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("dependencyCategory")),
    `Expected dependencyCategory error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects topRecommendation pointing to unknown candidateId", () => {
  const report = makeValidReport();
  report.topRecommendation.candidateId = "does-not-exist";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("topRecommendation.candidateId")),
    `Expected topRecommendation.candidateId error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects dangling graph edge endpoints", () => {
  const report = makeValidReport();
  report.candidates[0].diagram.before.edges.push({ from: "handler", to: "ghost-node" });
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("ghost-node")),
    `Expected dangling edge error mentioning ghost-node, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects absorbedInto referencing a missing after-node", () => {
  const report = makeValidReport();
  report.candidates[0].diagram.before.nodes[1].absorbedInto = "missing-deep";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("absorbedInto")),
    `Expected absorbedInto error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects duplicate nested node ids in graph diagrams", () => {
  const report = makeValidReport();
  report.candidates[0].diagram.after.nodes[1].children.push({
    id: "caller",
    label: "Duplicate",
    kind: "internal",
  });
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.toLowerCase().includes("duplicate")),
    `Expected duplicate id error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects sequence step referencing unknown participant", () => {
  const report = makeValidReport();
  report.candidates[3].diagram.before.steps.push({
    from: "route",
    to: "unknown-actor",
    label: "oops",
  });
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("unknown-actor")),
    `Expected unknown participant error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects mass module with empty interface or implementation", () => {
  const report = makeValidReport();
  report.candidates[2].diagram.before.modules[0].interface = [];
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("interface")),
    `Expected empty interface error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport enforces node budget per graph side", () => {
  const report = makeValidReport();
  report.candidates[0].diagram.before.nodes = Array.from({ length: 25 }, (_, i) => ({
    id: `n${i}`,
    label: `Module ${i}`,
    kind: "module",
  }));
  report.candidates[0].diagram.before.edges = [];
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("24")),
    `Expected node budget error mentioning 24, got: ${result.errors.join("; ")}`,
  );
});

test("renderHtml produces self-contained HTML and safely escapes script-breaking payloads", async () => {
  const report = makeValidReport();
  report.repo = "acme/<script>alert(1)</script>";
  report.candidates[0].problem = "Breaks </script><!-- if unescaped.";
  const html = await renderHtml(report);

  assert.ok(html.startsWith("<!doctype html>"), "HTML should begin with doctype");
  assert.ok(!html.includes("acme/<script>alert(1)</script>"), "Title must escape raw HTML");
  assert.ok(!html.includes("Breaks </script>"), "Embedded JSON must escape </script>");
  assert.ok(html.includes("elk.bundled.js"), "Template must load pinned elkjs UMD bundle");
  assert.ok(!html.includes("cdn.tailwindcss.com"), "Template must not depend on Tailwind Play CDN");
});

test("CLI writes report HTML to specified output path and prints absolute path", async () => {
  const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "arch-report-test-"));
  const inputPath = path.join(tmpDir, "input.json");
  const outputPath = path.join(tmpDir, "out.html");
  await fs.writeFile(inputPath, JSON.stringify(makeValidReport()), "utf8");

  try {
    const { stdout } = await execFileAsync(process.execPath, [renderScript, inputPath, outputPath]);
    assert.equal(stdout.trim(), outputPath);
    const html = await fs.readFile(outputPath, "utf8");
    assert.ok(html.includes("Collapse the Order intake pipeline"));
  } finally {
    await fs.rm(tmpDir, { recursive: true, force: true });
  }
});

test("CLI exits non-zero and prints actionable errors on invalid JSON input", async () => {
  const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "arch-report-bad-"));
  const inputPath = path.join(tmpDir, "bad.json");
  const bad = makeValidReport();
  bad.candidates = [];
  await fs.writeFile(inputPath, JSON.stringify(bad), "utf8");

  try {
    await assert.rejects(
      execFileAsync(process.execPath, [renderScript, inputPath, "--validate-only"]),
      (err) => {
        assert.equal(err.code, 1);
        assert.ok(err.stderr.includes("candidates"), `Expected stderr to mention candidates, got: ${err.stderr}`);
        return true;
      },
    );
  } finally {
    await fs.rm(tmpDir, { recursive: true, force: true });
  }
});

test("CLI accepts JSON via stdin ('-') and defaults output path into OS tmpdir", async () => {
  const { spawn } = await import("node:child_process");
  const child = spawn(process.execPath, [renderScript, "-"], {
    stdio: ["pipe", "pipe", "pipe"],
  });
  let stdout = "";
  let stderr = "";
  child.stdout.on("data", (d) => {
    stdout += d.toString();
  });
  child.stderr.on("data", (d) => {
    stderr += d.toString();
  });
  child.stdin.end(JSON.stringify(makeValidReport()));

  const exitCode = await new Promise((resolve) => child.on("close", resolve));
  assert.equal(exitCode, 0, `Expected exit 0, got ${exitCode}: ${stderr}`);
  const outPath = stdout.trim();
  assert.ok(
    outPath.startsWith(os.tmpdir()) && outPath.endsWith(".html"),
    `Expected path inside tmpdir ending with .html, got: ${outPath}`,
  );
  try {
    const html = await fs.readFile(outPath, "utf8");
    assert.ok(html.includes("acme/checkout"));
  } finally {
    await fs.rm(outPath, { force: true });
  }
});

test("validateReport rejects candidate.id containing spaces or SVG-breaking characters", () => {
  const report = makeValidReport();
  report.candidates[0].id = "order intake (v2)";
  report.topRecommendation.candidateId = "order intake (v2)";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("candidates[0].id")),
    `Expected candidate.id error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport accepts scope with signals only (summary omitted)", () => {
  const report = makeValidReport();
  delete report.scope.summary;
  const result = validateReport(report);
  assert.equal(result.ok, true, `Expected valid report, got: ${result.errors.join("; ")}`);
});

test("validateReport rejects empty before.summary when provided", () => {
  const report = makeValidReport();
  report.candidates[0].diagram.before.summary = "  ";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("before.summary")),
    `Expected before.summary error, got: ${result.errors.join("; ")}`,
  );
});

test("validateReport rejects empty evidence.explanation when provided", () => {
  const report = makeValidReport();
  report.candidates[0].evidence.explanation = "   ";
  const result = validateReport(report);
  assert.equal(result.ok, false);
  assert.ok(
    result.errors.some((e) => e.includes("evidence.explanation")),
    `Expected evidence.explanation error, got: ${result.errors.join("; ")}`,
  );
});

test("CLI executes when invoked through a symlinked skill directory", async () => {
  const tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), "arch-report-symlink-"));
  const skillDir = path.dirname(renderScript);
  const linkDir = path.join(tmpDir, "linked-skill");
  const inputPath = path.join(tmpDir, "input.json");
  const outputPath = path.join(tmpDir, "out.html");
  await fs.symlink(skillDir, linkDir);
  await fs.writeFile(inputPath, JSON.stringify(makeValidReport()), "utf8");

  try {
    const { stdout } = await execFileAsync(process.execPath, [
      path.join(linkDir, "render.mjs"),
      inputPath,
      outputPath,
    ]);
    assert.equal(stdout.trim(), outputPath);
    const html = await fs.readFile(outputPath, "utf8");
    assert.ok(html.includes("acme/checkout"));
  } finally {
    await fs.rm(tmpDir, { recursive: true, force: true });
  }
});
