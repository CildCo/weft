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

test("dashboard versions compare and publish impact preview", async ({ page }) => {
  await login(page);
  const token = await page.evaluate(() => localStorage.getItem("odf_token"));
  const headers = { Authorization: `Bearer ${token}` };
  const dashboard = await (await page.request.get("/api/v1/dashboards/3",
                                                { headers })).json();
  const content = JSON.parse(JSON.stringify(dashboard.draft));
  content.widgets[0].text = "changed for diff";
  const saved = await page.request.put("/api/v1/dashboards/3/draft", {
    headers,
    data: { content, base_version: dashboard.draft_version },
  });
  expect(saved.ok()).toBeTruthy();

  await page.goto("/ui/#/dashboards/3");
  await page.locator(".action-menu-trigger").click();
  await page.getByRole("menuitem", { name: "版本" }).click();
  const rows = page.locator(".el-drawer .el-table__row");
  await expect(rows.first()).toBeVisible();
  await rows.last().getByRole("button", { name: "对比" }).click();
  await expect(page.getByText("版本对比").last()).toBeVisible();
  await expect(page.locator(".diff-row").first()).toBeVisible();

  await page.keyboard.press("Escape");
  await page.waitForTimeout(400);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(400);
  await page.getByRole("button", { name: "发布", exact: true }).click();
  await expect(page.getByText("发布影响").last()).toBeVisible();
  await page.getByRole("button", { name: "取消", exact: true }).click();
});
