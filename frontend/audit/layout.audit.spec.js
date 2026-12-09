import { test, expect } from "@playwright/test";
import { readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { login, resolveRoute, settle } from "./lib/auth.js";

const manifest = JSON.parse(
  readFileSync(new URL("./routes.json", import.meta.url), "utf8"));
const OUT = join(process.cwd(), "audit-report");
mkdirSync(join(OUT, "screens"), { recursive: true });
mkdirSync(join(OUT, "results"), { recursive: true });

function writeResult(result) {
  const key = `${result.page.replace(/[^\w]+/g, "_")}-${result.viewport}`;
  writeFileSync(join(OUT, "results", `${key}.json`),
    JSON.stringify(result, null, 2));
}

const VIEWPORTS = {
  "1440": { width: 1440, height: 900 },
  "1280": { width: 1280, height: 900 },
  "1024": { width: 1024, height: 768 },
};

function issue(rule, level, message, selector = "") {
  return { rule, level, message, selector };
}

for (const def of manifest.pages) {
  for (const width of def.viewports || ["1440", "1280", "1024"]) {
  test(`${def.route} layout @${width}`, async ({ page }) => {
    await page.setViewportSize(VIEWPORTS[width]);
    const consoleErrors = [];
    page.on("console", (m) => {
      if (m.type() === "error") consoleErrors.push(m.text());
    });
    await page.clock.install({ time: new Date("2026-01-01T09:00:00+08:00") });
    if (def.archetype !== "standalone") await login(page);
    const route = await resolveRoute(page, def);
    if (!route) {
      writeResult({ page: def.route, component: def.component,
        viewport: width, archetype: def.archetype,
        issues: [issue("R0", "warning", "no sample record; skipped")] });
      return;
    }
    await page.goto(`/ui/#${route}`);
    await settle(page);
    if (def.ready && def.ready !== "main") {
      await page.locator(def.ready).first().waitFor({ timeout: 15000 });
    }

    const issues = [];
    const metrics = await page.evaluate(() => {
      const visible = (el) => {
        const r = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return r.width > 0 && r.height > 0 && s.display !== "none"
          && s.visibility !== "hidden";
      };
      const overlay = (el) => el.closest(
        ".el-overlay, .el-popper, .el-dialog, .el-drawer, .el-message-box");
      const shell = document.querySelector("[data-archetype]");
      const scope = shell || document.body;
      const h1s = [...document.querySelectorAll("h1")].filter(visible);
      const controls = [...scope.querySelectorAll(
        ".el-button, .el-input__wrapper, .el-select__wrapper")]
        .filter((el) => visible(el)
          && !el.classList.contains("is-link")
          && !el.classList.contains("is-text"));
      const bare = [...scope.querySelectorAll("input, select, button")]
        .filter((el) => visible(el) && !overlay(el)
          && !el.closest('[class^="el-"], [class*=" el-"]')
          && !el.closest(".vue-flow"));
      const cards = [...scope.querySelectorAll(
        ".section-card, .el-card")].filter(visible);
      const candidates = [...scope.querySelectorAll(
        "button, a[href], .el-input__wrapper, .el-select__wrapper")]
        .filter((el) => visible(el) && !overlay(el)
          && !el.closest(".vue-flow") && !el.closest(".layout-btn"));
      const interactive = candidates
        .filter((el) => !candidates.some(
          (other) => other !== el && other.contains(el)))
        .slice(0, 300);
      let overlaps = 0;
      const overlapSample = [];
      for (let i = 0; i < interactive.length; i += 1) {
        for (let j = i + 1; j < interactive.length; j += 1) {
          const a = interactive[i].getBoundingClientRect();
          const b = interactive[j].getBoundingClientRect();
          const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
          const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
          if (w > 0 && h > 0 && w * h > 4) {
            overlaps += 1;
            if (overlapSample.length < 3) {
              overlapSample.push(
                `${interactive[i].className}|${interactive[j].className}`);
            }
          }
        }
      }
      const clipped = [...scope.querySelectorAll("*")]
        .filter((el) => visible(el) && el.scrollWidth > el.clientWidth + 1
          && getComputedStyle(el).textOverflow !== "ellipsis")
        .length;
      const style = shell ? getComputedStyle(shell) : null;
      const doc = document.documentElement;
      const actionCells = [...scope.querySelectorAll(".actions-cell .cell")]
        .filter(visible)
        .map((cell) => {
          const kids = [...cell.children].filter(visible);
          const boxes = kids.map((el) => {
            const r = el.getBoundingClientRect();
            const s = getComputedStyle(el);
            return { h: r.height, center: (r.top + r.bottom) / 2,
                     left: r.left, right: r.right,
                     border: s.borderTopColor === "rgba(0, 0, 0, 0)"
                       ? 0 : (parseFloat(s.borderTopWidth) || 0) };
          });
          return {
            heights: boxes.map((b) => b.h),
            centers: boxes.map((b) => b.center),
            gaps: boxes.slice(1).map((b, i) => b.left - boxes[i].right),
            bordered: boxes.filter((b) => b.border > 0).length,
            links: kids.filter((el) => el.classList.contains("is-link")).length,
            overflow: cell.scrollWidth - cell.clientWidth,
          };
        });
      const tabMultiline = [...document.querySelectorAll(".el-tabs__item")]
        .some((el) => el.innerText.includes("\n"));
      const controlRows = [".filter-bar", ".toolbar", ".page-toolbar",
                           ".section-head", ".card-head"]
        .flatMap((selector) => [...scope.querySelectorAll(selector)])
        .filter(visible)
        .map((row) => [...row.querySelectorAll(
          "button:not(.is-link):not(.is-text),"
          + " .el-button:not(.is-link):not(.is-text),"
          + " .el-input__wrapper, .el-select__wrapper,"
          + " .el-switch, .el-upload")]
          .filter(visible)
          .map((el) => Math.round(el.getBoundingClientRect().height)))
        .filter((heights) => heights.length > 1);
      const radii = {
        card: (() => {
          const el = scope.querySelector(".section-card, .el-card");
          return el ? getComputedStyle(el).borderRadius : "";
        })(),
        input: (() => {
          const el = scope.querySelector(
            ".el-input__wrapper, .el-select__wrapper");
          return el ? getComputedStyle(el).borderRadius : "";
        })(),
        tag: (() => {
          const el = scope.querySelector(".el-tag");
          return el ? getComputedStyle(el).borderRadius : "";
        })(),
      };
      const primaryCount = [...document.querySelectorAll(
        ".page-header .el-button--primary, .page-toolbar .el-button--primary,"
        + " .filter-bar .el-button--primary")].filter(visible).length;
      return {
        archetype: shell?.dataset.archetype || "",
        paddingTop: style?.paddingTop || "",
        paddingLeft: style?.paddingLeft || "",
        h1Count: h1s.length,
        h1Top: h1s[0]?.getBoundingClientRect().top ?? -1,
        h1Size: h1s[0] ? getComputedStyle(h1s[0]).fontSize : "",
        overflow: doc.scrollWidth - doc.clientWidth,
        bareControls: bare.length,
        bareSample: bare.slice(0, 5).map(
          (el) => `${el.tagName.toLowerCase()}.${(el.className || "").toString().slice(0, 40)}`),
        controlHeights: [...new Set(controls.map(
          (el) => Math.round(el.getBoundingClientRect().height)))],
        cardRadii: [...new Set(cards.map(
          (el) => getComputedStyle(el).borderRadius))],
        overlaps,
        overlapSample,
        clipped,
        actionCells,
        tabMultiline,
        controlRows,
        radii,
        primaryCount,
      };
    });

    if (metrics.overflow > 1) {
      issues.push(issue("R1", "error",
        `horizontal overflow ${metrics.overflow}px`));
    }
    if (def.archetype !== "standalone"
        && (metrics.paddingTop !== "22px" || metrics.paddingLeft !== "26px")) {
      issues.push(issue("R2", "error",
        `page padding ${metrics.paddingTop} ${metrics.paddingLeft}`));
    }
    if (def.archetype !== "standalone" && metrics.h1Count !== 1) {
      issues.push(issue("R3", "error",
        `expected one h1, found ${metrics.h1Count}`));
    }
    if (def.archetype !== "standalone" && metrics.h1Top > 120) {
      issues.push(issue("R3", "error",
        `h1 is ${Math.round(metrics.h1Top)}px from the viewport top`));
    }
    if (def.archetype !== "standalone" && metrics.h1Size !== "26px") {
      issues.push(issue("R3", "error",
        `h1 font-size ${metrics.h1Size}, expected 26px`));
    }
    if (def.archetype !== "standalone"
        && metrics.archetype !== def.archetype) {
      issues.push(issue("R4", "error",
        `archetype ${metrics.archetype || "missing"} != ${def.archetype}`));
    }
    if (metrics.bareControls > 0) {
      issues.push(issue("R5", "error",
        `${metrics.bareControls} bare controls ${metrics.bareSample.join(",")}`));
    }
    if (metrics.overlaps > 0) {
      issues.push(issue("R6", "error",
        `${metrics.overlaps} overlapping interactive elements `
        + `${metrics.overlapSample.join(",")}`));
    }
    if (metrics.clipped > 0) {
      issues.push(issue("R7", "warning",
        `${metrics.clipped} clipped text elements`));
    }
    const badHeights = metrics.controlHeights
      .filter((h) => ![24, 28, 32, 36].includes(h));
    if (badHeights.length) {
      issues.push(issue("R8", "warning",
        `unexpected control heights ${badHeights.join(",")}`));
    }
    const badRadii = metrics.cardRadii
      .filter((r) => !["0px", "6px", "8px", "12px"].includes(r));
    if (badRadii.length) {
      issues.push(issue("R9", "warning",
        `unexpected card radii ${badRadii.join(",")}`));
    }
    if (consoleErrors.length) {
      issues.push(issue("R10", "error",
        `console errors: ${consoleErrors.slice(0, 3).join(" | ")}`));
    }
    let axeBuilder = new AxeBuilder({ page });
    if (def.archetype !== "standalone" && metrics.archetype) {
      axeBuilder = axeBuilder.include("[data-archetype]");
    }
    axeBuilder = axeBuilder.exclude(".el-pagination")
      .exclude(".el-select__input[disabled]");
    let axe = { violations: [] };
    try {
      axe = await axeBuilder.analyze();
    } catch (error) {
      issues.push(issue("R11", "warning", `axe failed: ${error.message}`));
    }
    const severe = axe.violations.filter(
      (v) => v.impact === "critical" || v.impact === "serious");
    if (severe.length) {
      issues.push(issue("R11", "error",
        `axe: ${severe.map((v) => {
          const node = v.nodes[0];
          return `${v.id} ${node?.target?.join(" ")} `
            + `${node?.html?.slice(0, 160)} `
            + `${node?.failureSummary?.replace(/\s+/g, " ")}`;
        }).join(", ")}`));
    }

    const shot = join(OUT, "screens",
      `${def.component.replace(/[\\/]/g, "_")}-${width}.png`);
    await page.screenshot({ path: shot, fullPage: true,
      animations: "disabled", caret: "hide" });
    writeResult({
      page: def.route, component: def.component, viewport: width,
      archetype: def.archetype, issues, metrics,
      screenshot: shot.replace(process.cwd() + "/", ""),
    });
    for (const cell of metrics.actionCells) {
      if (cell.heights.length > 1
          && Math.max(...cell.heights) - Math.min(...cell.heights) > 6) {
        issues.push(issue("C1", "error",
          `action heights ${cell.heights.map(Math.round).join("/")}`));
      }
      if (cell.centers.length > 1
          && Math.max(...cell.centers) - Math.min(...cell.centers) > 3) {
        issues.push(issue("C1", "error", "action centers are not aligned"));
      }
      if (cell.gaps.some((gap) => gap < 4)) {
        issues.push(issue("C1", "error", "action controls are too close"));
      }
      if (cell.bordered > 0 && cell.links > 0) {
        issues.push(issue("C1", "error",
          "bordered button mixed with link actions"));
      }
      if (cell.overflow > 1) {
        issues.push(issue("C5", "error",
          `action cell overflows by ${cell.overflow}px`));
      }
    }
    if (metrics.tabMultiline) {
      issues.push(issue("C2", "error",
        "tab label mixes group text with the menu item"));
    }
    if (metrics.controlRows.some(
      (heights) => Math.max(...heights) - Math.min(...heights) > 8)) {
      issues.push(issue("C3", "error",
        "control row has mixed control heights"));
    }
    if (metrics.radii.card && metrics.radii.card !== "8px") {
      issues.push(issue("C4", "error",
        `card radius ${metrics.radii.card}, expected 8px`));
    }
    if (metrics.radii.input && metrics.radii.input !== "6px") {
      issues.push(issue("C4", "error",
        `input radius ${metrics.radii.input}, expected 6px`));
    }
    if (metrics.radii.tag && metrics.radii.tag !== "6px") {
      issues.push(issue("C4", "error",
        `tag radius ${metrics.radii.tag}, expected 6px`));
    }
    if (metrics.primaryCount > 1) {
      issues.push(issue("C6", "warning",
        `${metrics.primaryCount} primary buttons in one region`));
    }

    expect(issues.filter((i) => i.level === "error"),
      `${def.route} layout errors`).toEqual([]);
  });
  }
}
