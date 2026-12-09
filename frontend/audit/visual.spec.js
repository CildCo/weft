import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { login, resolveRoute, settle } from "./lib/auth.js";

const manifest = JSON.parse(
  readFileSync(new URL("./routes.json", import.meta.url), "utf8"));
const pages = manifest.pages.filter((page) => page.visual?.baseline);

for (const def of pages) {
  test(`visual ${def.route}`, async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.clock.install({ time: new Date("2026-01-01T09:00:00+08:00") });
    if (def.archetype !== "standalone") await login(page);
    const route = await resolveRoute(page, def);
    test.skip(!route, "no sample record for this route");
    await page.goto(`/ui/#${route}`);
    await settle(page);
    if (def.ready && def.ready !== "main") {
      await page.locator(def.ready).first().waitFor({ timeout: 15000 });
    }
    const masks = (def.visual?.masks || []).map((selector) =>
      page.locator(selector));
    const name = `${def.route.replace(/[^\w]+/g, "_")}.png`;
    await expect(page).toHaveScreenshot(name, {
      fullPage: false,
      animations: "disabled",
      caret: "hide",
      threshold: 0.2,
      maxDiffPixelRatio: 0.002,
      mask: masks,
    });
  });
}
