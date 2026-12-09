import { readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import postcss from "postcss";
import { loadManifest } from "../audit/lib/manifest.mjs";
import { checkPage } from "../audit/lib/static-rules.mjs";
import { validateRouterCoverage } from "../audit/lib/router.mjs";

const ROOT = resolve(new URL("..", import.meta.url).pathname
  .replace(/^\/([A-Za-z]:)/, "$1"));
const SRC = join(ROOT, "src");

function collectClasses(css) {
  const found = new Set();
  const root = postcss.parse(css);
  root.walkRules((rule) => {
    for (const selector of rule.selectors) {
      for (const m of selector.matchAll(/\.([A-Za-z0-9_-]+)/g)) {
        found.add(m[1]);
      }
    }
  });
  return found;
}

const manifest = loadManifest(join(ROOT, "audit", "routes.json"));
const errors = [...manifest.errors];
const globalClasses = collectClasses(
  readFileSync(join(SRC, "styles.css"), "utf8"));
const allowed = new Set(JSON.parse(
  readFileSync(join(ROOT, "audit", "allowed-classes.json"), "utf8"),
));
const issues = [];

for (const page of manifest.pages) {
  const file = join(SRC, page.component);
  try {
    statSync(file);
  } catch {
    errors.push(`${page.route}: component not found ${page.component}`);
    continue;
  }
  const source = readFileSync(file, "utf8");
  for (const item of checkPage({
    source, filename: file, page, globalClasses, allowedClasses: allowed,
  })) {
    issues.push({ ...item, file: relative(ROOT, file) });
  }
}

const routerSource = readFileSync(join(SRC, "router.js"), "utf8");
errors.push(...validateRouterCoverage(manifest.pages, routerSource));

const all = [...errors.map((message) => ({
  rule: "S9", level: "error", message,
})), ...issues];
const errorCount = all.filter((item) => item.level === "error").length;
const warnCount = all.length - errorCount;

for (const item of all) {
  const where = item.file
    ? `${item.file}${item.line ? `:${item.line}` : ""}: ` : "";
  console.log(`${item.level.toUpperCase()} ${item.rule} ${where}${item.message}`);
}
console.log(`\n${errorCount} error(s), ${warnCount} warning(s)`);
process.exitCode = errorCount ? 1 : 0;
