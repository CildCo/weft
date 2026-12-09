import test from "node:test";
import assert from "node:assert/strict";
import {
  collectTemplateClasses, collectStyleClasses, missingClasses,
} from "./sfc.mjs";

const FIXTURE = `<template>
  <div class="page">
    <p class="intro missing">hi</p>
    <span :class="{ active: on, 'is-empty': empty }">x</span>
    <i :class="['tag', on && 'lit']">y</i>
  </div>
</template>
<style scoped>
.page { padding: 0; }
.intro { color: red; }
.active { color: blue; }
.is-empty { color: grey; }
.tag { border: 0; }
.lit { color: green; }
</style>`;

test("collects static and bound template classes", () => {
  const found = collectTemplateClasses(FIXTURE, "Fixture.vue");
  for (const name of ["page", "intro", "missing", "active", "is-empty", "tag", "lit"]) {
    assert.ok(found.has(name), name);
  }
});

test("collects scoped style classes", () => {
  const found = collectStyleClasses(FIXTURE);
  assert.ok(found.has("intro"));
  assert.ok(!found.has("missing"));
});

test("reports missing classes with line numbers", () => {
  const missing = missingClasses(
    FIXTURE, "Fixture.vue", new Set(), new Set(),
  );
  assert.deepEqual(missing, [{ name: "missing", line: 3 }]);
});

test("ignores string literals used as conditions", () => {
  const source = `<template><div :class="{ alert: s.key === 'failed_24h' }" /></template>`;
  const found = collectTemplateClasses(source, "Fixture.vue");
  assert.ok(found.has("alert"));
  assert.ok(!found.has("failed_24h"));
});

