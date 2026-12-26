// @ts-check
/**
 * Gate-record block inside proposal.md.
 * The block is excluded from artifact_revision, so writing an approval does not
 * move the revision. Anything other than the two gate lines is an error.
 */

export const GATE_START = "<!-- delivery:gate-record:start -->";
export const GATE_END = "<!-- delivery:gate-record:end -->";

/** @typedef {{status:"pending"|"n/a"|"approved",approvedBy:string|null,approvedAt:string|null,revision:string|null,
 * acceptedWarnings:string[],note:string|null,basis?:string,recordedAt?:string,delegateImpl?:boolean,scopeRevision?:string}} Gate */
const KIND_LABEL = { spec: "规格闸门", impl: "实现闸门" };
const LABEL_KIND = { 规格闸门: "spec", 实现闸门: "impl" };
const LINE_RE = /^- (规格闸门|实现闸门)[:：][ \t]*(.*)\r?$/;

/**
 * @param {string} text
 * @returns {Array<{ text: string, nl: boolean }>}
 */
function splitKeep(text) {
  if (text === "") return [];
  const raw = text.split("\n");
  /** @type {Array<{ text: string, nl: boolean }>} */
  const rows = [];
  for (let i = 0; i < raw.length; i++) {
    if (i === raw.length - 1 && raw[i] === "" && text.endsWith("\n")) break;
    const nl = i < raw.length - 1 || text.endsWith("\n");
    rows.push({ text: raw[i], nl });
  }
  return rows;
}

/** @param {Array<{ text: string, nl: boolean }>} rows */
function joinKeep(rows) {
  return rows.map((row) => row.text + (row.nl ? "\n" : "")).join("");
}

/**
 * @param {string} text
 * @returns {{ rows: Array<{ text: string, nl: boolean }>, block: { start: number, end: number } | null }}
 */
function scan(text) {
  const rows = splitKeep(text);
  /** @type {number[]} */
  const starts = [];
  /** @type {number[]} */
  const ends = [];
  rows.forEach((row, index) => {
    const trimmed = row.text.trim();
    if (trimmed === GATE_START) starts.push(index);
    if (trimmed === GATE_END) ends.push(index);
  });
  if (starts.length === 0 && ends.length === 0) return { rows, block: null };
  if (starts.length === 0 || ends.some((end) => end < starts[0])) {
    throw new Error("gate-record: end without start");
  }
  if (ends.length === 0) throw new Error("gate-record: start without end");
  if (starts.length > 1 || ends.length > 1) throw new Error("gate-record: more than one block");
  const start = starts[0];
  const end = ends[0];
  /** @type {Record<"spec" | "impl", number>} */
  const seen = { spec: 0, impl: 0 };
  for (let i = start + 1; i < end; i++) {
    const line = rows[i].text;
    if (line.trim() === "") continue;
    const match = line.match(LINE_RE);
    if (!match) throw new Error(`gate-record: unexpected line`);
    const kind = LABEL_KIND[/** @type {"规格闸门" | "实现闸门"} */ (match[1])];
    seen[kind] += 1;
    if (seen[kind] > 1) throw new Error(`gate-record: duplicate ${kind} gate`);
  }
  return { rows, block: { start, end } };
}

/** @returns {{ status: "pending", approvedBy: null, approvedAt: null, revision: null, acceptedWarnings: string[], note: null }} */
function blankGate() {
  return {
    status: "pending",
    approvedBy: null,
    approvedAt: null,
    revision: null,
    acceptedWarnings: [],
    note: null,
  };
}

/**
 * @param {string} rest
 * @returns {Gate}
 */
function parseRest(rest) {
  const trimmed = rest.trim();
  if (trimmed === "待批准") return blankGate();
  const notApplicable = trimmed.match(/^不适用（([\s\S]*)）$/);
  if (notApplicable) {
    return { ...blankGate(), status: "n/a", note: notApplicable[1] };
  }
  const parts = trimmed.split(" | ");
  if (parts[0] !== "已批准" || parts.length < 6) {
    throw new Error("gate-record: unrecognized gate line");
  }
  const warningField = parts[4];
  // Legacy notes may contain pipes. Only the reserved, ordered suffix is metadata.
  const first = parts.findIndex((part, i) => i > 5 && /^(依据|记录时间|委托实施|范围修订)：/.test(part));
  const noteField = parts.slice(5, first < 0 ? undefined : first).join(" | ");
  const extra = first < 0 ? [] : parts.slice(first);
  /** @type {Partial<Gate>} */
  const meta = { basis: "live" };
  if (extra.length) {
    const basis = extra[0].match(/^依据：(live|request|delegated)$/)?.[1];
    const at = extra[1]?.match(/^记录时间：(\S+)$/)?.[1];
    if (!basis || !at || !Number.isFinite(Date.parse(at)) || ![2,4].includes(extra.length)) {
      throw new Error("gate-record: invalid approval metadata");
    }
    Object.assign(meta, {basis, recordedAt:at});
    if (extra.length === 4) {
      const delegation = extra[2].match(/^委托实施：(是|否)$/)?.[1];
      const scope = extra[3].match(/^范围修订：(sha256:[a-f0-9]{64})$/)?.[1];
      if (!delegation || !scope || basis !== "live") throw new Error("gate-record: invalid scope metadata");
      Object.assign(meta, {delegateImpl:delegation === "是", scopeRevision:scope});
    }
  }
  if (!warningField.startsWith("接受警告：") || !noteField.startsWith("备注：")) {
    throw new Error("gate-record: unrecognized gate line");
  }
  const warningBody = warningField.slice("接受警告：".length);
  const noteBody = noteField.slice("备注：".length);
  return {
    status: "approved",
    ...meta,
    approvedBy: parts[1],
    approvedAt: parts[2],
    revision: parts[3],
    acceptedWarnings: warningBody === "无" ? [] : warningBody.split(",").filter((id) => id.length > 0),
    note: noteBody === "无" ? null : noteBody,
  };
}

/** @param {string} text */
export function stripGateRecord(text) {
  const { rows, block } = scan(text);
  if (!block) return text;
  return joinKeep(rows.slice(0, block.start).concat(rows.slice(block.end + 1)));
}

/** @param {string} text */
export function parseGateRecord(text) {
  const { rows, block } = scan(text);
  /** @type {{ spec: Gate | null, impl: Gate | null }} */
  const parsed = { spec: null, impl: null };
  if (!block) return parsed;
  for (let i = block.start + 1; i < block.end; i++) {
    const line = rows[i].text;
    if (line.trim() === "") continue;
    const match = line.match(LINE_RE);
    if (!match) continue;
    const kind = LABEL_KIND[/** @type {"规格闸门" | "实现闸门"} */ (match[1])];
    const gate = parseRest(match[2]);
    if (gate.status === "approved" && (kind === "spec" ? gate.basis !== "live" ||
        (gate.recordedAt && !gate.scopeRevision) : gate.scopeRevision)) throw new Error("gate-record: wrong metadata for gate");
    parsed[kind] = gate;
  }
  return parsed;
}

/**
 * @param {"spec" | "impl"} kind
 * @param {Gate} gate
 */
export function formatGateLine(kind, gate) {
  const label = KIND_LABEL[kind];
  if ([gate.note,gate.approvedBy,...gate.acceptedWarnings].some(v => v && /[\r\n|\u2028\u2029]/.test(v))) {
    throw new Error("gate-record: unsafe delimiter in approval");
  }
  if (gate.status === "pending") return `- ${label}：待批准`;
  if (gate.status === "n/a") return `- ${label}：不适用（${gate.note ?? ""}）`;
  const warnings = gate.acceptedWarnings.length > 0 ? gate.acceptedWarnings.join(",") : "无";
  const note = gate.note ? gate.note : "无";
  let suffix = gate.recordedAt ? ` | 依据：${gate.basis ?? "live"} | 记录时间：${gate.recordedAt}` : "";
  if (kind === "spec" && gate.scopeRevision) suffix += ` | 委托实施：${gate.delegateImpl ? "是" : "否"} | 范围修订：${gate.scopeRevision}`;
  return `- ${label}：已批准 | ${gate.approvedBy} | ${gate.approvedAt} | ${gate.revision} | 接受警告：${warnings} | 备注：${note}${suffix}`;
}

/**
 * @param {string} text
 * @param {"spec" | "impl"} kind
 * @param {Gate} gate
 */
export function upsertGateLine(text, kind, gate) {
  const { rows, block } = scan(text);
  if (!block) throw new Error("gate-record: block missing");
  const formatted = formatGateLine(kind, gate);
  let replaced = false;
  for (let i = block.start + 1; i < block.end; i++) {
    const match = rows[i].text.match(LINE_RE);
    if (!match) continue;
    if (LABEL_KIND[/** @type {"规格闸门" | "实现闸门"} */ (match[1])] !== kind) continue;
    rows[i] = { text: formatted, nl: rows[i].nl };
    replaced = true;
    break;
  }
  if (!replaced) rows.splice(block.end, 0, { text: formatted, nl: true });
  return joinKeep(rows);
}

export function emptyGateBlock() {
  return `${GATE_START}\n- 规格闸门：待批准\n- 实现闸门：待批准\n${GATE_END}\n`;
}
