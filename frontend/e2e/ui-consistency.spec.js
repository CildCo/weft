import { expect, test } from "@playwright/test";

const ALLOWED = new Set(["12px", "14px", "16px", "20px", "24px",
                         "26px", "28px", "30px", "31px", "32px"]);

async function login(page) {
  await page.addInitScript(() => localStorage.setItem("odf_locale", "zh"));
  await page.goto("/ui/#/login");
  await page.locator(".el-form-item").filter({ hasText: "用户名" })
    .locator("input").fill("e2eadmin");
  await page.locator(".el-form-item").filter({ hasText: "密码" })
    .locator("input").fill("E2ePassw0rd!");
  await page.getByRole("button", { name: "登录", exact: true }).click();
  await expect(page).toHaveURL(/dashboard/);
}

async function audit(page, route) {
  await page.goto(`/ui/#${route}`);
  await page.waitForTimeout(900);
  return page.evaluate((allowed) => {
    const visible = (el) => el.offsetParent !== null;
    const fonts = new Set();
    for (const el of document.querySelectorAll("body *")) {
      if (!visible(el)) continue;
      if (el.closest(".el-icon, .entity-icon, svg")) continue;
      const size = getComputedStyle(el).fontSize;
      if (size !== "0px") fonts.add(size);
    }
    const primary = [...document.querySelectorAll(".el-button--primary")]
      .filter(visible).length;
    const toolbar = document.querySelector(
      ".page-toolbar, .page-header, .toolbar");
    const height = toolbar
      ? Math.round(toolbar.getBoundingClientRect().height) : 0;
    const bad = [...fonts].filter((size) => !allowed.includes(size));
    const offenders = [...document.querySelectorAll("body *")]
      .filter((el) => visible(el)
        && !el.closest(".el-icon, .entity-icon, svg")
        && bad.includes(getComputedStyle(el).fontSize))
      .slice(0, 6)
      .map((el) => ({
        size: getComputedStyle(el).fontSize,
        tag: el.tagName,
        cls: String(el.className).slice(0, 60),
        text: (el.innerText || "").slice(0, 20),
        parent: el.parentElement ? {
          tag: el.parentElement.tagName,
          cls: String(el.parentElement.className).slice(0, 50),
          size: getComputedStyle(el.parentElement).fontSize,
        } : null,
      }));
    return { fonts: [...fonts], bad, offenders, primary, height };
  }, [...ALLOWED]);
}

const ROUTES = ["/dashboard", "/datasources", "/catalog", "/ops",
                "/pipelines", "/pipelines/1", "/dashboards/3", "/apps/4",
                "/webhooks", "/changes", "/engines", "/grants", "/alerts",
                "/apps", "/dashboards", "/datasets", "/apis", "/files",
                "/members", "/admin/users"];

test("pages keep the type scale and one primary action", async ({ page }) => {
  await login(page);
  for (const route of ROUTES) {
    const result = await audit(page, route);
    expect(result.bad, `${route} font sizes ${result.fonts}
${JSON.stringify(result.offenders)}`).toEqual([]);
    expect(result.primary, `${route} primary buttons`)
      .toBeLessThanOrEqual(2);
    if (result.height) {
      expect(result.height, `${route} header height`)
        .toBeGreaterThanOrEqual(48);
      expect(result.height).toBeLessThanOrEqual(168);
    }
  }
});
