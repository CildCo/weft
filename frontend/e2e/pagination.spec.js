import { expect, test } from "@playwright/test";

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

const PAGES = [
  ["/ui/#/datasources", "datasources"],
  ["/ui/#/users", "admin-users"],
  ["/ui/#/members", "members"],
  ["/ui/#/grants", "grants"],
  ["/ui/#/files", "files"],
  ["/ui/#/webhooks", "webhooks"],
  ["/ui/#/engines", "engines"],
  ["/ui/#/cdc", "cdc"],
  ["/ui/#/dependencies", "dependencies"],
  ["/ui/#/changes", "changes"],
  ["/ui/#/governance", "governance"],
  ["/ui/#/admin/projects", "admin-projects"],
  ["/ui/#/admin/audit", "admin-audit"],
  ["/ui/#/ops", "ops"],
  ["/ui/#/quality", "quality"],
  ["/ui/#/catalog", "catalog"],
];

for (const [url, name] of PAGES) {
  test(`${url} renders without a page error`, async ({ page }) => {
    await login(page);
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(url);
    await expect(page.locator(`[data-page='${name}']`).first())
      .toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(600);
    expect(errors).toEqual([]);
  });
}


test("catalog asset view renders without a page error", async ({ page }) => {
  await login(page);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/ui/#/catalog");
  await page.locator(".el-radio-button").filter({ hasText: "资产目录" })
    .click();
  await expect(page.locator(".asset-catalog")).toBeVisible();
  await page.waitForTimeout(600);
  expect(errors).toEqual([]);
});
