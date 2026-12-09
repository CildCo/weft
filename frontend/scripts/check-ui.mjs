import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";

const ROOT = new URL("../src/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const ALLOWED_FONTS = new Set([
  "var(--text-xs)", "var(--text-sm)", "var(--text-md)",
  "var(--text-lg)", "var(--text-xl)",
]);
const ALLOWED_LITERALS = new Set(["26px", "28px", "30px", "31px", "32px"]);
const STYLE = /<style[^>]*>([\s\S]*?)<\/style>/g;
const problems = [];

function walk(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    const stat = statSync(path);
    if (stat.isDirectory()) walk(path);
    else if (name.endsWith(".vue")) check(path);
  }
}

function check(path) {
  const text = readFileSync(path, "utf8");
  let match;
  while ((match = STYLE.exec(text))) {
    const body = match[1];
    for (const hit of body.matchAll(/font-size:\s*([^;}\n]+)/g)) {
      const value = hit[1].trim();
      if (ALLOWED_FONTS.has(value) || ALLOWED_LITERALS.has(value)
          || value.startsWith("clamp(")) continue;
      problems.push(`${relative(ROOT, path)}: font-size ${value}`);
    }
  }
}

walk(ROOT);
if (problems.length) {
  console.error("UI token violations:");
  for (const problem of problems.slice(0, 60)) console.error("  " + problem);
  console.error(`\n${problems.length} violation(s). Use --text-* tokens.`);
  process.exit(1);
}
console.log("UI tokens OK");
