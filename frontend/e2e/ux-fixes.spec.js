import { expect, test } from "@playwright/test";

async function firstId(page, path) {
  const token = await page.evaluate(() => localStorage.getItem("odf_token"));
  const data = await (await page.request.get(`/api/v1${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  })).json();
  return (data.items || data)[0].id;
}

async function login(page) {
  await page.addInitScript(() => localStorage.setItem("odf_locale", "zh"));
  await page.goto("/ui/#/login");
  await page.locator(".el-form-item").filter({ hasText: "用户名" })
    .locator("input").fill("e2eadmin");
  await page.locator(".el-form-item").filter({ hasText: "密码" })
    .locator("input").fill("E2ePassw0rd!");
  await page.getByRole("button", { name: "登录", exact: true }).click();
  await expect(page).toHaveURL(/dashboard/, { timeout: 15000 });
}

test("datasource dialog fits a 1366x768 laptop", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await login(page);
  await page.goto("/ui/#/datasources");
  await page.getByRole("button", { name: "新建数据源" }).click();
  const dialog = page.locator(".el-dialog:visible").first();
  await expect(dialog).toBeVisible();
  const box = await dialog.boundingBox();
  expect(box.height).toBeLessThanOrEqual(752);
  const save = dialog.getByRole("button", { name: "保存", exact: true });
  await expect(save).toBeVisible();
  const saveBox = await save.boundingBox();
  expect(saveBox.y + saveBox.height).toBeLessThanOrEqual(768);
});

test("dataset editor shows unsaved then saved state", async ({ page }) => {
  test.setTimeout(60000);
  await login(page);
  const id = await firstId(page, "/datasets");
  await page.goto(`/ui/#/datasets/${id}`);
  await page.getByText("SQL", { exact: true }).first().click();
  const editor = page.locator(".cm-content").first();
  await editor.click();
  await page.keyboard.type("select 1");
  const state = page.locator(".save-state");
  await expect(state).toBeVisible({ timeout: 5000 });
  await expect(state).toContainText(/未保存|保存中|已保存/, { timeout: 5000 });
  await expect(state).toContainText("已保存", { timeout: 15000 });
});

test("pipeline exposes validate and run in the toolbar", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/pipelines");
  await page.locator(".el-table__row").first().click();
  await expect(page).toHaveURL(/pipelines\/\d+/);
  await expect(page.getByRole("button", { name: "校验", exact: true }))
    .toBeVisible();
  await expect(page.getByRole("button", { name: "运行", exact: true }))
    .toBeVisible();
  await expect(page.locator(".action-menu-trigger"))
    .toHaveAttribute("aria-label", "更多操作");
});

test("operations navigation is grouped", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/ops");
  await expect(page.locator(".ops-nav-title")).toHaveCount(3);
  await expect(page.locator(".ops-nav-title").nth(0)).toHaveText("常用");
  await expect(page.locator(".ops-nav-title").nth(1)).toHaveText("运行分析");
  await expect(page.locator(".ops-nav-title").nth(2)).toHaveText("运维工具");
});

test("empty metrics state names the noun and offers an action",
     async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/metrics");
  await expect(page.locator(".empty-state")).toContainText("还没有指标");
  await expect(page.locator(".empty-state")).toContainText("时间粒度");
  await expect(page.locator(".empty-state")
    .getByRole("button", { name: "新建指标", exact: true })).toBeVisible();
});

test("keyboard and accessibility affordances are present", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/datasets");
  await expect(page.locator(".skip-link")).toHaveAttribute("href",
                                                          "#main-content");
  await expect(page.locator("#main-content")).toBeVisible();
  const search = page.locator("input[placeholder='搜索名称 / Key']");
  await search.focus();
  await page.waitForTimeout(200);
  const shadow = await search.locator("xpath=..")
    .evaluate((el) => getComputedStyle(el).boxShadow);
  expect(shadow).toContain("29, 78, 216");
  const pipeline = await firstId(page, "/pipelines");
  await page.goto(`/ui/#/pipelines/${pipeline}`);
  const control = page.locator(".vue-flow__controls-button").first();
  await expect(control).toHaveAttribute("aria-label",
                                        /放大|缩小|适应|锁定|画布/,
                                        { timeout: 15000 });
  await page.goto("/ui/#/admin/users");
  const radius = await page.locator(".admin-link").first()
    .evaluate((el) => getComputedStyle(el).borderRadius);
  expect(radius).toBe("6px");
});
