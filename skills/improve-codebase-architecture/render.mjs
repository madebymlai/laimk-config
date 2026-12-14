#!/usr/bin/env node
import { realpathSync } from "node:fs";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const TEMPLATE_PATH = path.join(__dirname, "template.html");

const STRENGTHS = new Set(["strong", "worth-exploring", "speculative"]);
const DEPENDENCY_CATEGORIES = new Set([
  "in-process",
  "local-substitutable",
  "remote-owned",
  "true-external",
]);
const DIAGRAM_TYPES = new Set(["graph", "layers", "mass", "sequence"]);
const GRAPH_DIRECTIONS = new Set(["LR", "TB"]);
const NODE_KINDS = new Set([
  "caller",
  "module",
  "shallow",
  "deep",
  "seam",
  "adapter",
  "external",
  "test",
  "internal",
]);
const GRAPH_EDGE_KINDS = new Set(["call", "leak", "seam", "adapter", "test"]);
const LAYER_KINDS = new Set(["shallow", "deep", "seam", "adapter", "module"]);
const MASS_KINDS = new Set(["shallow", "deep", "module"]);
const SEQUENCE_STEP_KINDS = new Set(["call", "return", "leak", "seam"]);

const MAX_CANDIDATES = 5;
const MAX_GRAPH_NODES = 24;
const MAX_GRAPH_DEPTH = 4;
const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9_-]*$/;

function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function requireString(obj, field, pathPrefix, errors) {
  if (!isNonEmptyString(obj[field])) {
    errors.push(`${pathPrefix}.${field}: must be a non-empty string`);
  }
}

function requireEnum(obj, field, allowed, pathPrefix, errors) {
  if (typeof obj[field] !== "string" || !allowed.has(obj[field])) {
    errors.push(
      `${pathPrefix}.${field}: must be one of [${Array.from(allowed).join(", ")}]`,
    );
  }
}

function validateStringArray(value, pathLabel, errors, { allowEmpty = false } = {}) {
  if (!Array.isArray(value)) {
    errors.push(`${pathLabel}: must be an array of strings`);
    return;
  }
  if (!allowEmpty && value.length === 0) {
    errors.push(`${pathLabel}: must contain at least one item`);
    return;
  }
  value.forEach((item, index) => {
    if (!isNonEmptyString(item)) {
      errors.push(`${pathLabel}[${index}]: must be a non-empty string`);
    }
  });
}

function collectGraphNodes(nodes, pathPrefix, seenIds, errors, depth = 1) {
  let count = 0;
  if (!Array.isArray(nodes)) {
    errors.push(`${pathPrefix}: must be an array of nodes`);
    return count;
  }
  if (depth > MAX_GRAPH_DEPTH) {
    errors.push(`${pathPrefix}: nesting depth exceeds maximum of ${MAX_GRAPH_DEPTH}`);
    return count;
  }

  nodes.forEach((node, index) => {
    const nodePath = `${pathPrefix}[${index}]`;
    if (!isRecord(node)) {
      errors.push(`${nodePath}: must be an object`);
      return;
    }
    count += 1;
    requireString(node, "id", nodePath, errors);
    requireString(node, "label", nodePath, errors);
    if (node.subtitle !== undefined && !isNonEmptyString(node.subtitle)) {
      errors.push(`${nodePath}.subtitle: must be a non-empty string when provided`);
    }
    if (node.kind !== undefined) {
      requireEnum(node, "kind", NODE_KINDS, nodePath, errors);
    }
    if (isNonEmptyString(node.id)) {
      if (seenIds.has(node.id)) {
        errors.push(`${nodePath}.id: duplicate node id "${node.id}"`);
      } else {
        seenIds.set(node.id, node);
      }
    }
    if (node.children !== undefined) {
      if (!Array.isArray(node.children)) {
        errors.push(`${nodePath}.children: must be an array of nodes`);
      } else {
        count += collectGraphNodes(
          node.children,
          `${nodePath}.children`,
          seenIds,
          errors,
          depth + 1,
        );
      }
    }
  });

  return count;
}

function validateGraphSide(side, pathPrefix, errors) {
  const seenIds = new Map();
  if (!isRecord(side)) {
    errors.push(`${pathPrefix}: must be an object`);
    return seenIds;
  }
  if (side.direction !== undefined) {
    requireEnum(side, "direction", GRAPH_DIRECTIONS, pathPrefix, errors);
  }
  if (!Array.isArray(side.nodes) || side.nodes.length === 0) {
    errors.push(`${pathPrefix}.nodes: must be a non-empty array`);
  } else {
    const totalNodes = collectGraphNodes(
      side.nodes,
      `${pathPrefix}.nodes`,
      seenIds,
      errors,
    );
    if (totalNodes > MAX_GRAPH_NODES) {
      errors.push(
        `${pathPrefix}.nodes: contains ${totalNodes} nodes, exceeding maximum budget of ${MAX_GRAPH_NODES}`,
      );
    }
  }

  if (!Array.isArray(side.edges)) {
    errors.push(`${pathPrefix}.edges: must be an array`);
  } else {
    side.edges.forEach((edge, index) => {
      const edgePath = `${pathPrefix}.edges[${index}]`;
      if (!isRecord(edge)) {
        errors.push(`${edgePath}: must be an object`);
        return;
      }
      requireString(edge, "from", edgePath, errors);
      requireString(edge, "to", edgePath, errors);
      if (isNonEmptyString(edge.from) && !seenIds.has(edge.from)) {
        errors.push(`${edgePath}.from: references unknown node id "${edge.from}"`);
      }
      if (isNonEmptyString(edge.to) && !seenIds.has(edge.to)) {
        errors.push(`${edgePath}.to: references unknown node id "${edge.to}"`);
      }
      if (edge.label !== undefined && typeof edge.label !== "string") {
        errors.push(`${edgePath}.label: must be a string`);
      }
      if (edge.kind !== undefined) {
        requireEnum(edge, "kind", GRAPH_EDGE_KINDS, edgePath, errors);
      }
      if (
        edge.step !== undefined &&
        (!Number.isInteger(edge.step) || edge.step < 1)
      ) {
        errors.push(`${edgePath}.step: must be a positive integer`);
      }
    });
  }

  return seenIds;
}

function validateLayersSide(side, pathPrefix, errors) {
  if (!isRecord(side)) {
    errors.push(`${pathPrefix}: must be an object`);
    return;
  }
  if (side.caller !== undefined && !isNonEmptyString(side.caller)) {
    errors.push(`${pathPrefix}.caller: must be a non-empty string when provided`);
  }
  if (side.target !== undefined && !isNonEmptyString(side.target)) {
    errors.push(`${pathPrefix}.target: must be a non-empty string when provided`);
  }
  if (!Array.isArray(side.layers) || side.layers.length === 0) {
    errors.push(`${pathPrefix}.layers: must be a non-empty array`);
    return;
  }
  side.layers.forEach((layer, index) => {
    const layerPath = `${pathPrefix}.layers[${index}]`;
    if (!isRecord(layer)) {
      errors.push(`${layerPath}: must be an object`);
      return;
    }
    requireString(layer, "name", layerPath, errors);
    requireString(layer, "role", layerPath, errors);
    if (layer.kind !== undefined) {
      requireEnum(layer, "kind", LAYER_KINDS, layerPath, errors);
    }
    if (layer.file !== undefined && !isNonEmptyString(layer.file)) {
      errors.push(`${layerPath}.file: must be a non-empty string when provided`);
    }
    if (layer.absorbed !== undefined) {
      validateStringArray(layer.absorbed, `${layerPath}.absorbed`, errors, {
        allowEmpty: false,
      });
    }
  });
}

function validateMassSide(side, pathPrefix, errors) {
  if (!isRecord(side)) {
    errors.push(`${pathPrefix}: must be an object`);
    return;
  }
  if (!Array.isArray(side.modules) || side.modules.length === 0) {
    errors.push(`${pathPrefix}.modules: must be a non-empty array`);
    return;
  }
  if (side.modules.length > 4) {
    errors.push(`${pathPrefix}.modules: supports at most 4 modules per side`);
  }
  side.modules.forEach((mod, index) => {
    const modPath = `${pathPrefix}.modules[${index}]`;
    if (!isRecord(mod)) {
      errors.push(`${modPath}: must be an object`);
      return;
    }
    requireString(mod, "name", modPath, errors);
    if (mod.kind !== undefined) {
      requireEnum(mod, "kind", MASS_KINDS, modPath, errors);
    }
    validateStringArray(mod.interface, `${modPath}.interface`, errors);
    validateStringArray(mod.implementation, `${modPath}.implementation`, errors);
  });
}

function validateSequenceSide(side, pathPrefix, errors) {
  if (!isRecord(side)) {
    errors.push(`${pathPrefix}: must be an object`);
    return;
  }
  const participantIds = new Set();
  if (!Array.isArray(side.participants) || side.participants.length < 2) {
    errors.push(`${pathPrefix}.participants: must contain at least 2 participants`);
  } else {
    if (side.participants.length > 7) {
      errors.push(`${pathPrefix}.participants: exceeds maximum of 7 participants`);
    }
    side.participants.forEach((participant, index) => {
      const pPath = `${pathPrefix}.participants[${index}]`;
      if (!isRecord(participant)) {
        errors.push(`${pPath}: must be an object`);
        return;
      }
      requireString(participant, "id", pPath, errors);
      requireString(participant, "label", pPath, errors);
      if (
        participant.subtitle !== undefined &&
        !isNonEmptyString(participant.subtitle)
      ) {
        errors.push(`${pPath}.subtitle: must be a non-empty string when provided`);
      }
      if (participant.kind !== undefined) {
        requireEnum(participant, "kind", NODE_KINDS, pPath, errors);
      }
      if (isNonEmptyString(participant.id)) {
        if (participantIds.has(participant.id)) {
          errors.push(`${pPath}.id: duplicate participant id "${participant.id}"`);
        } else {
          participantIds.add(participant.id);
        }
      }
    });
  }

  if (!Array.isArray(side.steps) || side.steps.length === 0) {
    errors.push(`${pathPrefix}.steps: must be a non-empty array`);
  } else {
    side.steps.forEach((step, index) => {
      const sPath = `${pathPrefix}.steps[${index}]`;
      if (!isRecord(step)) {
        errors.push(`${sPath}: must be an object`);
        return;
      }
      requireString(step, "from", sPath, errors);
      requireString(step, "to", sPath, errors);
      requireString(step, "label", sPath, errors);
      if (isNonEmptyString(step.from) && !participantIds.has(step.from)) {
        errors.push(
          `${sPath}.from: references unknown participant id "${step.from}"`,
        );
      }
      if (isNonEmptyString(step.to) && !participantIds.has(step.to)) {
        errors.push(`${sPath}.to: references unknown participant id "${step.to}"`);
      }
      if (step.kind !== undefined) {
        requireEnum(step, "kind", SEQUENCE_STEP_KINDS, sPath, errors);
      }
      if (step.note !== undefined && !isNonEmptyString(step.note)) {
        errors.push(`${sPath}.note: must be a non-empty string when provided`);
      }
    });
  }
}

function validateDiagram(diagram, pathPrefix, errors) {
  if (!isRecord(diagram)) {
    errors.push(`${pathPrefix}: must be an object`);
    return;
  }
  requireEnum(diagram, "type", DIAGRAM_TYPES, pathPrefix, errors);
  if (isRecord(diagram.before) && diagram.before.summary !== undefined && !isNonEmptyString(diagram.before.summary)) {
    errors.push(`${pathPrefix}.before.summary: must be a non-empty string when provided`);
  }
  if (isRecord(diagram.after) && diagram.after.summary !== undefined && !isNonEmptyString(diagram.after.summary)) {
    errors.push(`${pathPrefix}.after.summary: must be a non-empty string when provided`);
  }

  switch (diagram.type) {
    case "graph": {
      const beforeIds = validateGraphSide(
        diagram.before,
        `${pathPrefix}.before`,
        errors,
      );
      const afterIds = validateGraphSide(
        diagram.after,
        `${pathPrefix}.after`,
        errors,
      );
      for (const [nodeId, node] of beforeIds.entries()) {
        if (node.absorbedInto !== undefined) {
          if (!isNonEmptyString(node.absorbedInto)) {
            errors.push(
              `${pathPrefix}.before node "${nodeId}".absorbedInto: must be a non-empty string`,
            );
          } else if (!afterIds.has(node.absorbedInto)) {
            errors.push(
              `${pathPrefix}.before node "${nodeId}".absorbedInto: references unknown after-node id "${node.absorbedInto}"`,
            );
          }
        }
      }
      break;
    }
    case "layers":
      validateLayersSide(diagram.before, `${pathPrefix}.before`, errors);
      validateLayersSide(diagram.after, `${pathPrefix}.after`, errors);
      break;
    case "mass":
      validateMassSide(diagram.before, `${pathPrefix}.before`, errors);
      validateMassSide(diagram.after, `${pathPrefix}.after`, errors);
      break;
    case "sequence":
      validateSequenceSide(diagram.before, `${pathPrefix}.before`, errors);
      validateSequenceSide(diagram.after, `${pathPrefix}.after`, errors);
      break;
    default:
      break;
  }
}

export function validateReport(data) {
  const errors = [];
  if (!isRecord(data)) {
    return { ok: false, errors: ["report: root value must be a JSON object"] };
  }

  requireString(data, "repo", "report", errors);
  requireString(data, "date", "report", errors);

  if (data.scope !== undefined) {
    if (!isRecord(data.scope)) {
      errors.push("report.scope: must be an object");
    } else {
      if (data.scope.summary !== undefined && !isNonEmptyString(data.scope.summary)) {
        errors.push("report.scope.summary: must be a non-empty string when provided");
      }
      if (data.scope.signals !== undefined) {
        validateStringArray(data.scope.signals, "report.scope.signals", errors, {
          allowEmpty: true,
        });
      }
    }
  }

  const candidateIds = new Set();
  if (!Array.isArray(data.candidates) || data.candidates.length === 0) {
    errors.push("report.candidates: must be a non-empty array (1 to 5 candidates)");
  } else {
    if (data.candidates.length > MAX_CANDIDATES) {
      errors.push(
        `report.candidates: contains ${data.candidates.length} candidates, exceeding maximum of ${MAX_CANDIDATES}`,
      );
    }
    data.candidates.forEach((candidate, index) => {
      const cPath = `report.candidates[${index}]`;
      if (!isRecord(candidate)) {
        errors.push(`${cPath}: must be an object`);
        return;
      }
      requireString(candidate, "id", cPath, errors);
      if (isNonEmptyString(candidate.id)) {
        if (!SAFE_ID_RE.test(candidate.id)) {
          errors.push(
            `${cPath}.id: "${candidate.id}" must contain only letters, digits, hyphens, or underscores (no spaces or special characters)`,
          );
        } else if (candidateIds.has(candidate.id)) {
          errors.push(`${cPath}.id: duplicate candidate id "${candidate.id}"`);
        } else {
          candidateIds.add(candidate.id);
        }
      }
      requireString(candidate, "title", cPath, errors);
      requireEnum(candidate, "strength", STRENGTHS, cPath, errors);
      requireEnum(
        candidate,
        "dependencyCategory",
        DEPENDENCY_CATEGORIES,
        cPath,
        errors,
      );
      requireString(candidate, "problem", cPath, errors);
      requireString(candidate, "deepening", cPath, errors);
      validateStringArray(candidate.wins, `${cPath}.wins`, errors);

      if (!isRecord(candidate.evidence)) {
        errors.push(`${cPath}.evidence: must be an object`);
      } else {
        validateStringArray(candidate.evidence.files, `${cPath}.evidence.files`, errors);
        if (
          candidate.evidence.callers !== undefined &&
          !isNonEmptyString(candidate.evidence.callers)
        ) {
          errors.push(
            `${cPath}.evidence.callers: must be a non-empty string when provided`,
          );
        }
        if (
          candidate.evidence.testingSeam !== undefined &&
          !isNonEmptyString(candidate.evidence.testingSeam)
        ) {
          errors.push(
            `${cPath}.evidence.testingSeam: must be a non-empty string when provided`,
          );
        }
        if (
          candidate.evidence.explanation !== undefined &&
          !isNonEmptyString(candidate.evidence.explanation)
        ) {
          errors.push(
            `${cPath}.evidence.explanation: must be a non-empty string when provided`,
          );
        }
      }

      validateDiagram(candidate.diagram, `${cPath}.diagram`, errors);
    });
  }

  if (!isRecord(data.topRecommendation)) {
    errors.push("report.topRecommendation: must be an object");
  } else {
    requireString(data.topRecommendation, "candidateId", "report.topRecommendation", errors);
    requireString(data.topRecommendation, "reason", "report.topRecommendation", errors);
    if (
      isNonEmptyString(data.topRecommendation.candidateId) &&
      !candidateIds.has(data.topRecommendation.candidateId)
    ) {
      errors.push(
        `report.topRecommendation.candidateId: "${data.topRecommendation.candidateId}" does not match any candidate id`,
      );
    }
  }

  return { ok: errors.length === 0, errors };
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function serializeJsonForScript(data) {
  return JSON.stringify(data)
    .replace(/</g, "\\u003c")
    .replace(/>/g, "\\u003e")
    .replace(/&/g, "\\u0026")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029");
}

export async function renderHtml(data) {
  const validation = validateReport(data);
  if (!validation.ok) {
    throw new Error(`Invalid architecture report:\n- ${validation.errors.join("\n- ")}`);
  }

  const template = await fs.readFile(TEMPLATE_PATH, "utf8");
  const title = escapeHtml(`Architecture review: ${data.repo}`);
  const payload = serializeJsonForScript(data);

  return template
    .replace("{{REPORT_TITLE}}", () => title)
    .replace("{{REPORT_DATA}}", () => payload);
}

function defaultOutputPath() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    "-",
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds()),
  ].join("");
  return path.join(os.tmpdir(), `architecture-review-${stamp}.html`);
}

async function readInput(inputArg) {
  if (inputArg === "-") {
    const chunks = [];
    for await (const chunk of process.stdin) {
      chunks.push(chunk);
    }
    return Buffer.concat(chunks).toString("utf8");
  }
  return fs.readFile(inputArg, "utf8");
}

async function main() {
  const args = process.argv.slice(2);
  const validateOnly = args.includes("--validate-only");
  const positional = args.filter((arg) => arg !== "--validate-only");

  if (positional.length === 0 || positional.includes("-h") || positional.includes("--help")) {
    console.error(
      "Usage: node render.mjs <input.json | -> [output.html] [--validate-only]",
    );
    process.exit(positional.length === 0 ? 1 : 0);
  }

  const [inputArg, outputArg] = positional;
  let rawText;
  try {
    rawText = await readInput(inputArg);
  } catch (err) {
    console.error(`Failed to read input "${inputArg}": ${err.message}`);
    process.exit(1);
  }

  let parsed;
  try {
    parsed = JSON.parse(rawText);
  } catch (err) {
    console.error(`Invalid JSON in "${inputArg}": ${err.message}`);
    process.exit(1);
  }

  const validation = validateReport(parsed);
  if (!validation.ok) {
    console.error("Report validation failed:");
    for (const err of validation.errors) {
      console.error(`  - ${err}`);
    }
    process.exit(1);
  }

  if (validateOnly) {
    console.log("OK");
    return;
  }

  const html = await renderHtml(parsed);
  const outPath = path.resolve(outputArg || defaultOutputPath());
  await fs.mkdir(path.dirname(outPath), { recursive: true });
  await fs.writeFile(outPath, html, "utf8");
  console.log(outPath);
}

function isCliEntry() {
  if (!process.argv[1]) return false;
  try {
    return (
      realpathSync(process.argv[1]) ===
      realpathSync(fileURLToPath(import.meta.url))
    );
  } catch {
    return (
      path.resolve(process.argv[1]) ===
      path.resolve(fileURLToPath(import.meta.url))
    );
  }
}

if (isCliEntry()) {
  main().catch((err) => {
    console.error(err.message || err);
    process.exit(1);
  });
}
