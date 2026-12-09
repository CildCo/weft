import test from "node:test";
import assert from "node:assert/strict";
import { summarize } from "./summarize.mjs";

test("counts errors and warnings", () => {
  const out = summarize([
    { page: "/a", issues: [
      { level: "error", rule: "R1" },
      { level: "warning", rule: "R7" },
    ]},
    { page: "/b", issues: [] },
  ]);
  assert.deepEqual(out, { pages: 2, errors: 1, warnings: 1 });
});
