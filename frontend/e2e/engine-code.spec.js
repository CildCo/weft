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

const ENVELOPE = { items: [], total: 0, page: 1, page_size: 20 };

test("a Spark SQL job is written in the console", async ({ page }) => {
  await login(page);
  let posted = null;
  await page.route("**/api/v1/engine/profiles", (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      lakehouse_enabled: false,
      spark: { image: "apache/spark:3.5.1", spark_conf: {} },
      flink: { sql_gateway: false, rest: false },
    }),
  }));
  await page.route("**/api/v1/engine/jobs**", async (route) => {
    const request = route.request();
    if (request.method() === "POST") {
      posted = request.postDataJSON();
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          id: 1, name: posted.name, engine: "spark",
          status: "running", spec: posted.spec,
        }),
      });
      return;
    }
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(ENVELOPE),
    });
  });

  await page.goto("/ui/#/engines");
  await expect(page.locator("[data-page='engines']")).toBeVisible();
  await page.getByRole("button", { name: "提交作业" }).click();

  const dialog = page.getByRole("dialog", { name: "提交计算作业" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText("SQL 脚本")).toBeVisible();
  await expect(dialog.getByText("计算资源")).toBeVisible();
  await expect(dialog.locator(".cm-content")).toBeVisible();

  await dialog.locator(".el-form-item").filter({ hasText: "作业名称" })
    .locator("input").fill("e2e-spark-code");
  await dialog.locator(".cm-content").click();
  await page.keyboard.type("SELECT 1;");
  await dialog.getByRole("button", { name: "提交", exact: true }).click();

  await expect.poll(() => posted).not.toBeNull();
  expect(posted.name).toBe("e2e-spark-code");
  expect(posted.spec.language).toBe("sql");
  expect(posted.spec.code).toContain("SELECT 1");
  expect(posted.spec.main_application_file).toBe("");
  expect(posted.spec.executor_instances).toBe(1);
});

test("job configuration is shown as fields, not raw JSON", async ({ page }) => {
  await login(page);
  await page.route("**/api/v1/engine/profiles", (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({ spark: { image: "apache/spark:3.5.1" },
                           flink: {} }),
  }));
  await page.route("**/api/v1/engine/jobs**", (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      items: [{
        id: 7, name: "daily-orders", engine: "spark", status: "succeeded",
        attempts: 1, submitted_by: "e2eadmin",
        created_at: "2026-12-09T00:00:00Z",
        spec: {
          language: "sql", code: "INSERT INTO demo.orders SELECT 1",
          image: "apache/spark:3.5.1", driver_cores: 1,
          driver_memory: "2g", executor_cores: 2, executor_instances: 2,
          executor_memory: "2g",
          spark_conf: { "spark.sql.adaptive.enabled": "true" },
        },
      }],
      total: 1, page: 1, page_size: 20,
    }),
  }));

  await page.goto("/ui/#/engines");
  await page.getByRole("button", { name: "详情" }).first().click();
  await page.locator(".el-drawer .el-tabs__item")
    .filter({ hasText: "运行配置" }).click();

  const drawer = page.locator(".el-drawer").filter({ hasText: "daily-orders" });
  await expect(drawer.getByText("SQL 脚本")).toBeVisible();
  await expect(drawer.getByText("驱动")).toBeVisible();
  await expect(drawer.getByText("Executor", { exact: true })).toBeVisible();
  await expect(drawer.getByText("作业代码")).toBeVisible();
  await expect(drawer.getByText("Spark 配置")).toBeVisible();
  await expect(drawer.getByText("查看原始 JSON")).toBeVisible();
});
