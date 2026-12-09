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

test("visual dataset joins compile and preview", async ({ page }) => {
  await login(page);
  const token = await page.evaluate(() => localStorage.getItem("odf_token"));
  const headers = { Authorization: `Bearer ${token}` };
  const dataset = await (await page.request.get("/api/v1/datasets/2",
                                              { headers })).json();
  const content = {
    mode: "visual",
    query: {
      datasource_id: 1,
      table: "demo_src",
      alias: "t",
      joins: [{ type: "inner", table: "demo_dst", alias: "d",
                left: "t.id", right: "d.id" }],
      select: [{ column: "t.id" },
               { column: "t.v" },
               { column: "d.v", as: "target_v" }],
      filters: [], group_by: [], order_by: [], limit: 100,
    },
    params: [], sql: null, auth: null,
  };
  const saved = await page.request.put("/api/v1/datasets/2/draft", {
    headers,
    data: { content, base_version: dataset.draft_version },
  });
  expect(saved.ok()).toBeTruthy();

  await page.goto("/ui/#/datasets/2");
  await expect(page.locator(".visual")).toContainText("关联表");
  await page.getByRole("button", { name: "预览" }).click();
  await expect(page.locator(".right pre")).toContainText("INNER JOIN");
  await expect(page.locator(".right pre")).toContainText('"t"."id" = "d"."id"');
  await expect(page.locator(".right .el-table__row").first())
    .toContainText("a");
});
