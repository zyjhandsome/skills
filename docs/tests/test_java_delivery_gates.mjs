import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const usage = readFileSync(
  new URL("../java-dependency-upgrade-impact-analysis-usage.md", import.meta.url),
  "utf8",
);
const prompts = usage.split(/\r?\n/).filter((line) => line.includes("按 delivery-frame-spec"));
assert.ok(prompts.length >= 2 && prompts.every((line) => line.includes("逐闸门确认")));
assert.match(usage, /Standard.*逐闸门确认/);
assert.match(usage, /实现闸门 \+ 显式 go 后改 pom/);
assert.ok(usage.includes("报告不能授权"));
console.log("PASS: Java analysis keeps separate delivery gates and explicit implementation authority");
