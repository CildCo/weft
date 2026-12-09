import test from "node:test";
import assert from "node:assert/strict";
import { collectRouterComponents, validateRouterCoverage } from "./router.mjs";

const ROUTER = `
import Dashboard from "./views/Dashboard.vue";
import Datasources from "./views/Datasources.vue";
const routes = [
  { path: "/login", component: Login },
  { path: "/", component: Layout, children: [
    { path: "dashboard", component: Dashboard },
    { path: "datasources", component: Datasources },
  ]},
];
`;

const pages = [
  { route: "/dashboard", component: "views/Dashboard.vue" },
  { route: "/datasources", component: "views/Datasources.vue" },
  { route: "/login", component: "views/Login.vue", archetype: "standalone" },
];

test("collects router components", () => {
  const found = collectRouterComponents(ROUTER);
  assert.ok(found.has("Dashboard"));
  assert.ok(found.has("Datasources"));
  assert.ok(found.has("Layout"));
});

test("reports components missing from the manifest", () => {
  const errors = validateRouterCoverage(
    pages.filter((page) => page.route !== "/login"), ROUTER);
  assert.ok(errors.some((e) => e.includes("Login")));
});

test("reports manifest components missing from router", () => {
  const errors = validateRouterCoverage(
    [...pages, { route: "/tools", component: "views/ToolCatalog.vue" }],
    ROUTER,
  );
  assert.ok(errors.some((e) => e.includes("ToolCatalog")));
});
