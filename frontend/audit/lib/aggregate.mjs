import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { summarize } from "./summarize.mjs";
import { renderReport } from "./report.mjs";

const OUT = join(process.cwd(), "audit-report");
const resultsDir = join(OUT, "results");
const results = readdirSync(resultsDir)
  .filter((name) => name.endsWith(".json"))
  .map((name) => JSON.parse(readFileSync(join(resultsDir, name), "utf8")))
  .sort((a, b) => a.page.localeCompare(b.page));

const summary = summarize(results);
writeFileSync(join(OUT, "report.json"),
  JSON.stringify({ summary, results }, null, 2));
writeFileSync(join(OUT, "index.html"), renderReport(results, {
  generatedAt: new Date().toISOString(),
}));
console.log(`audit: ${summary.pages} pages, ${summary.errors} error(s), `
  + `${summary.warnings} warning(s)`);
