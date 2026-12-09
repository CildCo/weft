import { mkdirSync, rmSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

rmSync("audit-report", { recursive: true, force: true });
mkdirSync("audit-report/results", { recursive: true });

const cli = fileURLToPath(
  new URL("../node_modules/@playwright/test/cli.js", import.meta.url));
const run = spawnSync(process.execPath, [
  cli, "test", "--config", "playwright.audit.config.js",
  ...process.argv.slice(2),
], { stdio: "inherit" });
const aggregate = spawnSync(process.execPath,
  ["audit/lib/aggregate.mjs"], { stdio: "inherit" });
process.exit(run.status ?? aggregate.status ?? 1);
