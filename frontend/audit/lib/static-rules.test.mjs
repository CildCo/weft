import test from "node:test";
import assert from "node:assert/strict";
import { checkPage } from "./static-rules.mjs";

const page = (over = {}) => ({
  route: "/demo",
  component: "views/Demo.vue",
  archetype: "list",
  title: "Demo",
  roles: ["viewer"],
  ...over,
});

function check(source, over = {}) {
  return checkPage({
    source,
    filename: "Demo.vue",
    page: page(over),
    globalClasses: new Set(["toolbar", "clock"]),
    allowedClasses: new Set(["mono"]),
  });
}

test("requires the declared shell", () => {
  const issues = check(`<template><div class="page">x</div></template>`);
  assert.ok(issues.some((i) => i.rule === "S1"));
});

test("accepts the declared shell", () => {
  const issues = check(`<template><list-page name="demo" /></template>`);
  assert.deepEqual(issues.filter((i) => i.rule === "S1"), []);
});

test("rejects page-level shell styles", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<style scoped>.page { padding: 24px; }</style>`);
  assert.ok(issues.some((i) => i.rule === "S3"));
});

test("rejects a second h1", () => {
  const issues = check(`<template><list-page name="demo"><h1>X</h1></list-page></template>`);
  assert.ok(issues.some((i) => i.rule === "S4"));
});

test("rejects bare controls", () => {
  const issues = check(`<template><list-page name="demo"><input /></list-page></template>`);
  assert.ok(issues.some((i) => i.rule === "S5"));
});

test("rejects non-token font sizes", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<style scoped>.x { font-size: 13px; }</style>`);
  assert.ok(issues.some((i) => i.rule === "S6"));
});

test("warns on !important", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<style scoped>.x { color: red !important; }</style>`);
  assert.ok(issues.some((i) => i.rule === "S7" && i.level === "warning"));
});

test("reports undefined classes", () => {
  const issues = check(`<template><list-page name="demo"><p class="ghost" /></list-page></template>`);
  assert.ok(issues.some((i) => i.rule === "S2" && i.message.includes("ghost")));
});

test("reports ref state assigned without a declaration", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<script setup>
async function load() { loading.value = true; }
</script>`);
  assert.ok(issues.some(
    (i) => i.rule === "S10" && i.message.includes("loading")));
});

test("accepts ref state that is declared", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<script setup>
import { ref } from "vue";
const loading = ref(false);
async function load() { loading.value = true; }
</script>`);
  assert.deepEqual(issues.filter((i) => i.rule === "S10"), []);
});

test("accepts value assignment on a function parameter", () => {
  const issues = check(`<template><list-page name="demo" /></template>
<script setup>
function reset(row) { row.value = null; }
</script>`);
  assert.deepEqual(issues.filter((i) => i.rule === "S10"), []);
});
