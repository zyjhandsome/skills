#!/usr/bin/env node
// @ts-check
/**
 * Repository-wide SKILL.md frontmatter & metadata governance check.
 *
 * Enforces Agent Skills (agentskills.io) compliance plus repository engineering gates:
 *   1. Allowed top-level frontmatter keys only (no root-level version/author/category/triggers).
 *   2. `name` matches directory name, <= 64 chars, lowercase kebab-case.
 *   3. `description` is non-empty, <= 500 chars (well within 1024 spec max), single paragraph
 *      without embedded Markdown bullet lists, and includes explicit trigger cues.
 *   4. `metadata` defines flat string keys `author`, quoted numeric `version`, and controlled
 *      `category` enum aligned with README.md sections.
 *   5. Prevents version drift between `delivery-*` family-contract.md, `content-structuring`,
 *      and `README.md`.
 *
 * Usage:
 *   node docs/tests/test_skills_frontmatter.mjs          # checks the 17 repo-tracked skills
 *   node docs/tests/test_skills_frontmatter.mjs --all    # audits all skills in workspace root
 */

import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import process from "node:process";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..", "..");

const TRACKED_SKILLS = [
  "delivery-explore",
  "delivery-frame-spec",
  "delivery-plan-tasks",
  "delivery-execute-verify",
  "frontend-dependency-upgrade-impact-analysis",
  "java-dependency-upgrade-impact-analysis",
  "vue2-to-vue3-upgrade-impact-analysis",
  "spring-boot-4-upgrade",
  "vue2-pages-to-vue3-host-migration",
  "angularjs-to-vue3-host-migration",
  "frontend-parity-check",
  "frontend-ui-stack-visual-parity",
  "content-structuring",
  "ai-agent-update-brief",
  "github-repo-usage-article",
  "md2html-lecture",
  "md2wechat",
];

const ALLOWED_TOP_KEYS = new Set([
  "name",
  "description",
  "license",
  "compatibility",
  "metadata",
  "allowed-tools",
  "disable-model-invocation",
  "argument-hint",
]);

const ALLOWED_CATEGORIES = new Set([
  "delivery",
  "upgrade-analysis",
  "migration",
  "parity-qa",
  "content-publishing",
  "communication",
]);

const MAX_DESCRIPTION_CHARS = 500;
const SPEC_MAX_DESCRIPTION_CHARS = 1024;

/**
 * Minimal deterministic YAML frontmatter parser for SKILL.md files.
 * @param {string} fmText
 */
function parseFrontmatter(fmText) {
  const lines = fmText.split(/\r?\n/);
  /** @type {Record<string, any>} */
  const data = {};
  /** @type {Record<string, string>} */
  const rawMetadataValues = {};
  /** @type {string[]} */
  const topKeys = [];

  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim() || line.trim().startsWith("#")) {
      i += 1;
      continue;
    }
    const m = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(line);
    if (!m) {
      i += 1;
      continue;
    }
    const key = m[1];
    const rest = m[2].trim();
    topKeys.push(key);

    if (rest === ">" || rest === ">-" || rest === "|" || rest === "|-") {
      const fold = rest.startsWith(">");
      /** @type {string[]} */
      const buf = [];
      i += 1;
      while (
        i < lines.length &&
        (lines[i].startsWith("  ") || lines[i].startsWith("\t") || lines[i].trim() === "")
      ) {
        buf.push(fold ? lines[i].trim() : lines[i].replace(/^  /, ""));
        i += 1;
      }
      if (fold) {
        /** @type {string[]} */
        const paras = [];
        /** @type {string[]} */
        let cur = [];
        for (const item of buf) {
          if (item === "") {
            if (cur.length) {
              paras.push(cur.join(" "));
              cur = [];
            }
          } else {
            cur.push(item);
          }
        }
        if (cur.length) paras.push(cur.join(" "));
        data[key] = paras.join("\n");
      } else {
        data[key] = buf.join("\n").trim();
      }
    } else if (rest === "") {
      /** @type {Record<string, string>} */
      const sub = {};
      i += 1;
      while (
        i < lines.length &&
        (lines[i].startsWith("  ") || lines[i].startsWith("\t") || lines[i].trim() === "")
      ) {
        const rawSub = lines[i];
        const s = rawSub.trim();
        if (!s || s.startsWith("#")) {
          i += 1;
          continue;
        }
        const indent = rawSub.length - rawSub.trimStart().length;
        const colonIdx = s.indexOf(":");
        if (indent === 2 && colonIdx > 0) {
          const sk = s.slice(0, colonIdx).trim();
          const svRaw = s.slice(colonIdx + 1).trim();
          if (key === "metadata") rawMetadataValues[sk] = svRaw;
          sub[sk] = svRaw.replace(/^["']|["']$/g, "");
        }
        i += 1;
      }
      data[key] = sub;
    } else {
      let val = rest;
      i += 1;
      while (i < lines.length && (lines[i].startsWith("  ") || lines[i].startsWith("\t"))) {
        val += " " + lines[i].trim();
        i += 1;
      }
      if (
        (val.startsWith('"') && val.endsWith('"') && val.length >= 2) ||
        (val.startsWith("'") && val.endsWith("'") && val.length >= 2)
      ) {
        val = val.slice(1, -1);
      }
      data[key] = val;
    }
  }

  return { data, topKeys, rawMetadataValues };
}

function main() {
  const checkAll = process.argv.includes("--all");
  const skillDirs = checkAll
    ? readdirSync(ROOT, { withFileTypes: true })
        .filter((d) => existsSync(join(ROOT, d.name, "SKILL.md")))
        .map((d) => d.name)
        .sort()
    : TRACKED_SKILLS;

  /** @type {string[]} */
  const errors = [];
  let totalDescChars = 0;

  const familyContractPath = join(ROOT, "delivery-frame-spec", "references", "family-contract.md");
  const familyContract = existsSync(familyContractPath)
    ? readFileSync(familyContractPath, "utf8")
    : "";
  const familyMatch = /family_version:\s*delivery-family\/(\d+\.\d+)/.exec(familyContract);
  const expectedDeliveryMinor = familyMatch ? familyMatch[1] : null;

  for (const dir of skillDirs) {
    const skillPath = join(ROOT, dir, "SKILL.md");
    if (!existsSync(skillPath)) {
      errors.push(`${dir}: missing SKILL.md`);
      continue;
    }
    const text = readFileSync(skillPath, "utf8").replace(/^\uFEFF/, "");
    const fmMatch = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text);
    if (!fmMatch) {
      errors.push(`${dir}: missing valid YAML frontmatter block`);
      continue;
    }

    const { data, topKeys, rawMetadataValues } = parseFrontmatter(fmMatch[1]);

    for (const k of topKeys) {
      if (!ALLOWED_TOP_KEYS.has(k)) {
        errors.push(`${dir}: non-standard top-level frontmatter key '${k}' (move extensions under metadata:)`);
      }
    }

    const name = String(data.name || "");
    if (!name) {
      errors.push(`${dir}: missing required 'name'`);
    } else {
      if (name !== dir) errors.push(`${dir}: frontmatter name '${name}' must match directory name`);
      if (name.length > 64 || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(name)) {
        errors.push(`${dir}: invalid skill name '${name}'`);
      }
    }

    const desc = String(data.description || "").trim();
    totalDescChars += desc.length;
    if (!desc) {
      errors.push(`${dir}: missing required 'description'`);
    } else {
      if (desc.length > SPEC_MAX_DESCRIPTION_CHARS) {
        errors.push(`${dir}: description (${desc.length} chars) exceeds 1024-char Agent Skills spec limit`);
      } else if (desc.length > MAX_DESCRIPTION_CHARS) {
        errors.push(`${dir}: description (${desc.length} chars) exceeds ${MAX_DESCRIPTION_CHARS}-char repository budget`);
      }
      if (/\n/.test(desc)) {
        errors.push(`${dir}: description contains multi-paragraph newlines or bullet lists; use a single folded paragraph`);
      }
      if (!/\b(Use when|Use for|Route|Activate)\b|触发|用于/i.test(desc)) {
        errors.push(`${dir}: description lacks explicit trigger cues ('Use when' / 'Use for' / 'Route')`);
      }
    }

    const meta = data.metadata;
    if (!meta || typeof meta !== "object" || Array.isArray(meta)) {
      errors.push(`${dir}: missing required 'metadata' block`);
      continue;
    }

    if (!meta.author || typeof meta.author !== "string") {
      errors.push(`${dir}: missing 'metadata.author'`);
    }

    const rawVer = rawMetadataValues.version || "";
    const ver = meta.version || "";
    if (!ver) {
      errors.push(`${dir}: missing 'metadata.version'`);
    } else {
      if (!/^["'].+["']$/.test(rawVer)) {
        errors.push(`${dir}: metadata.version (${rawVer}) must be quoted in YAML to prevent float coercion`);
      }
      if (!/^\d+\.\d+(?:\.\d+)?$/.test(ver)) {
        errors.push(`${dir}: metadata.version '${ver}' must follow MAJOR.MINOR or MAJOR.MINOR.PATCH`);
      }
      if (dir.startsWith("delivery-") && expectedDeliveryMinor && !ver.startsWith(`${expectedDeliveryMinor}.`) && ver !== expectedDeliveryMinor) {
        errors.push(`${dir}: metadata.version '${ver}' drifts from family-contract.md (${expectedDeliveryMinor})`);
      }
    }

    const cat = meta.category || "";
    if (!cat) {
      errors.push(`${dir}: missing 'metadata.category'`);
    } else if (!ALLOWED_CATEGORIES.has(cat)) {
      errors.push(
        `${dir}: invalid metadata.category '${cat}' (allowed: ${Array.from(ALLOWED_CATEGORIES).join(", ")})`
      );
    }

    if (!checkAll) {
      // Package hygiene: no root-level auxiliary README/CHANGELOG, no hidden dotfiles/dot-dirs
      for (const aux of ["README.md", "CHANGELOG.md", "INSTALLATION_GUIDE.md", "QUICK_REFERENCE.md"]) {
        if (existsSync(join(ROOT, dir, aux))) {
          errors.push(`${dir}: unexpected root auxiliary doc '${aux}' inside skill package`);
        }
      }
      const walkHidden = (curDir, relPrefix) => {
        for (const ent of readdirSync(curDir, { withFileTypes: true })) {
          const rel = `${relPrefix}/${ent.name}`;
          if (ent.name.startsWith(".")) {
            errors.push(`${dir}: hidden file or directory '${rel}' violates clean skill package hygiene`);
            continue;
          }
          if (ent.isDirectory() && ent.name !== "__pycache__" && ent.name !== "node_modules") {
            walkHidden(join(curDir, ent.name), rel);
          }
        }
      };
      walkHidden(join(ROOT, dir), dir);

      // Cross-client UI metadata: agents/openai.yaml
      const openaiPath = join(ROOT, dir, "agents", "openai.yaml");
      if (!existsSync(openaiPath)) {
        errors.push(`${dir}: missing 'agents/openai.yaml'`);
      } else {
        const oyText = readFileSync(openaiPath, "utf8");
        if (!oyText.includes(`$${dir}`)) {
          errors.push(`${dir}: agents/openai.yaml default_prompt must reference '$${dir}'`);
        }
        const sdMatch = /short_description:\s*"([^"]+)"/.exec(oyText);
        if (!sdMatch) {
          errors.push(`${dir}: agents/openai.yaml missing quoted short_description`);
        } else if (sdMatch[1].length < 25 || sdMatch[1].length > 64) {
          errors.push(
            `${dir}: agents/openai.yaml short_description length (${sdMatch[1].length}) must be 25..64 chars`
          );
        }
      }

      // Runtime CLI invocations to python/node scripts/ must anchor to <skill-dir>/
      const bareScriptCmd = /(?:python3?|node)\s+(?:-[A-Za-z0-9]+\s+)*["']?(?:\.\/)?scripts\//;
      const bodyLines = text.split(/\r?\n/);
      for (let idx = 0; idx < bodyLines.length; idx += 1) {
        const ln = bodyLines[idx];
        if (
          bareScriptCmd.test(ln) &&
          !ln.includes("在 `<skill-dir>` 下") &&
          !ln.includes("inside <skill-dir>")
        ) {
          errors.push(
            `${dir}:L${idx + 1}: bare runtime script invocation without "<skill-dir>/" anchor: ${ln.trim()}`
          );
        }
      }
    }
  }

  // Verify README.md version references stay synced with content-structuring metadata.version
  const csSkillPath = join(ROOT, "content-structuring", "SKILL.md");
  const readmePath = join(ROOT, "README.md");
  if (!checkAll && existsSync(csSkillPath) && existsSync(readmePath)) {
    const csFm = /^---\r?\n([\s\S]*?)\r?\n---/.exec(readFileSync(csSkillPath, "utf8"));
    const csMeta = csFm ? parseFrontmatter(csFm[1]).data.metadata : null;
    const csVer = csMeta && csMeta.version ? csMeta.version : null;
    if (csVer) {
      const readme = readFileSync(readmePath, "utf8");
      for (const line of readme.split(/\r?\n/)) {
        if (line.includes("content-structuring") || line.includes("加载器（v")) {
          const m = /v(\d+\.\d+(?:\.\d+)?)/.exec(line);
          if (m && m[1] !== csVer) {
            errors.push(`README.md: content-structuring version 'v${m[1]}' drifts from SKILL.md '${csVer}'`);
          }
        }
      }
      const treeMatch = /## 目录结构\s+```\r?\n([\s\S]*?)```/.exec(readme);
      const treeBody = treeMatch ? treeMatch[1] : "";
      for (const s of TRACKED_SKILLS) {
        if (!treeBody.includes(`${s}/`)) {
          errors.push(`README.md: '## 目录结构' tree is missing '${s}/'`);
        }
      }
    }
  }

  if (errors.length > 0) {
    for (const err of errors) console.error(`FAIL: ${err}`);
    console.error(`\nFrontmatter check failed with ${errors.length} error(s).`);
    process.exit(1);
  }

  console.log(
    `PASS: ${skillDirs.length} skills validated (max <= ${MAX_DESCRIPTION_CHARS} chars, total = ${totalDescChars} chars, avg = ${Math.round(
      totalDescChars / skillDirs.length
    )} chars)`
  );
}

main();
