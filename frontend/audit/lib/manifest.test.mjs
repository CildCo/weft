import test from "node:test";
import assert from "node:assert/strict";
import { validateManifest } from "./manifest.mjs";

const page = (over = {}) => ({
  route: "/dashboard",
  component: "views/Dashboard.vue",
  archetype: "overview",
  title: "概览",
  ready: "[data-page='dashboard']",
  roles: ["viewer"],
  ...over,
});

test("accepts a valid manifest", () => {
  assert.deepEqual(validateManifest({ pages: [page()] }), []);
});

test("rejects duplicate routes", () => {
  const errors = validateManifest({ pages: [page(), page()] });
  assert.ok(errors.some((e) => e.includes("duplicate route")));
});

test("rejects unknown archetype", () => {
  const errors = validateManifest({ pages: [page({ archetype: "weird" })] });
  assert.ok(errors.some((e) => e.includes("unknown archetype")));
});

test("requires a reason for standalone pages", () => {
  const errors = validateManifest({
    pages: [page({ archetype: "standalone", exceptions: [] })],
  });
  assert.ok(errors.some((e) => e.includes("standalone requires")));
});

test("requires roles", () => {
  const errors = validateManifest({ pages: [page({ roles: [] })] });
  assert.ok(errors.some((e) => e.includes("roles")));
});
