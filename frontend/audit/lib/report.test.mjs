import test from "node:test";
import assert from "node:assert/strict";
import { renderReport } from "./report.mjs";

test("renders page, issue and screenshot", () => {
  const html = renderReport([{
    page: "/datasources", component: "views/Datasources.vue",
    viewport: "1440", archetype: "list",
    issues: [{ rule: "R1", level: "error", message: "overflow" }],
    metrics: { overflow: 12 }, screenshot: "screens/a.png",
  }], { generatedAt: "2026-12-04" });
  assert.match(html, /\/datasources/);
  assert.match(html, /R1/);
  assert.match(html, /screens\/a.png/);
});
