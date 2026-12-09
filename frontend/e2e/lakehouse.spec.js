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

test("lakehouse loads tables for a trino datasource", async ({ page }) => {
  await login(page);
  let tablesRequested = 0;
  page.on("request", (req) => {
    if (req.url().includes("/lakehouse/tables")) tablesRequested += 1;
  });

  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: 1, name: "lake", kind: "trino" }]),
    }));
  await page.route(/\/api\/v1\/lakehouse\/schemas(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schemas: ["tpch"] }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schema: "tpch", tables: [] }),
    }));

  await page.goto("/ui/#/lakehouse");
  await expect(page.locator("[data-page='lakehouse']")).toBeAttached();
  await expect(page.locator(".el-table")).toBeVisible();

  await expect.poll(() => tablesRequested).toBe(1);
});

test("lakehouse query handoff opens the workbench with SQL", async ({ page }) => {
  await login(page);
  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: 1, name: "lake", kind: "trino" }]),
    }));
  await page.route(/\/api\/v1\/datasources\/1\/tables(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ schema: "tpch", table: "events",
                              columns: [{ name: "id", type: "bigint" }] }]),
    }));
  let query = null;
  await page.route(/\/api\/v1\/workbench\/query$/, (route) => {
    query = route.request().postDataJSON();
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ columns: ["id"], rows: [{ id: 1 }],
                             row_count: 1, ms: 2, truncated: false }),
    });
  });

  await page.goto("/ui/#/workbench?datasource_id=1&schema=tpch"
    + "&table=events&autorun=1");
  await expect.poll(() => query?.sql).toContain(
    'SELECT * FROM "tpch"."events"');
  await expect(page.getByText("1", { exact: true }).first()).toBeVisible();
});

test("workbench does not auto-run SQL from the URL", async ({ page }) => {
  await login(page);
  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: 1, name: "lake", kind: "trino" }]),
    }));
  let queried = false;
  await page.route(/\/api\/v1\/workbench\/query$/, (route) => {
    queried = true;
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ columns: [], rows: [], row_count: 0 }),
    });
  });
  await page.goto("/ui/#/workbench?datasource_id=1"
    + "&sql=select%201&autorun=1");
  await page.waitForTimeout(600);
  expect(queried).toBe(false);
});

test("lakehouse rolls back to the selected snapshot", async ({ page }) => {
  await login(page);
  await mockLakehouse(page);
  let rollback = null;
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/rollback$/,
    (route) => {
      rollback = route.request().postDataJSON();
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ schema: "tpch", table: "events",
                               snapshot_id: 1 }),
      });
    });
  await page.goto("/ui/#/lakehouse");
  await page.locator(".table-name").first().click();
  const drawer = page.locator(".el-drawer").filter({ hasText: "events" })
    .first();
  await page.locator(".el-tabs__item")
    .filter({ hasText: "快照与时间旅行" }).click();
  await expect(drawer.getByRole("button", { name: "回滚到快照" }))
    .toBeVisible();
  await drawer.getByRole("button", { name: "回滚到快照" }).click();
  await page.locator(".el-message-box__btns .el-button--primary").click();
  await expect.poll(() => rollback?.snapshot_id).toBe("1");
});

async function mockLakehouse(page) {
  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: 1, name: "lake", kind: "trino" }]),
    }));
  await page.route(/\/api\/v1\/lakehouse\/schemas(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schemas: ["tpch"] }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        schema: "tpch",
        tables: [{
          table: "events",
          dataset_id: 9,
          columns: [{ name: "id", type: "bigint" },
                    { name: "name", type: "varchar" }],
        }],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/health(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "ok", files: 3, size_bytes: 2048, small_files: 1,
        snapshots: 2, partitions: 1, issues: [],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/columns(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        columns: [{ name: "id", type: "bigint" },
                  { name: "name", type: "varchar" }],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/preview(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        columns: ["id", "name"],
        rows: [{ id: 1, name: "alpha" }],
        row_count: 1,
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/snapshots(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        snapshots: [
          { snapshot_id: "2", committed_at: "2026-12-08T10:00:00Z",
            operation: "append", summary: "added-records=10" },
          { snapshot_id: "1", committed_at: "2026-12-07T10:00:00Z",
            operation: "append", summary: "added-records=5" },
        ],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/files(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        files: [{ file_path: "s3://lake/events/1.parquet",
                  file_size_in_bytes: 1024, record_count: 5 }],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables\/events\/partitions(\?.*)?$/,
    (route) => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        partitions: [{ partition: "day=2026-12-08", file_count: 1 }],
      }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/maintenance(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([]),
    }));
}

test("lakehouse table drawer shows health, columns and data", async ({ page }) => {
  await login(page);
  await mockLakehouse(page);
  await page.goto("/ui/#/lakehouse");
  await page.locator(".table-name").first().click();
  const drawer = page.locator(".el-drawer").filter({ hasText: "events" })
    .first();
  await expect(drawer).toBeVisible();
  await expect(page.locator(".drawer-title")).toHaveText("events");
  await expect(page.locator(".stat").filter({
    has: page.getByText("文件数", { exact: true }),
  })).toContainText("3");

  await page.locator(".el-tabs__item").filter({ hasText: "字段" }).click();
  await expect(drawer.getByText("bigint")).toBeVisible();

  await page.locator(".el-tabs__item").filter({ hasText: "数据" }).click();
  await expect(drawer.getByText("alpha")).toBeVisible();
});

test("lakehouse empty state points at the data source page", async ({ page }) => {
  await login(page);
  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: "[]",
    }));
  await page.goto("/ui/#/lakehouse");
  await expect(page.getByText("还没有 Trino 数据源")).toBeVisible();
  await expect(page.getByRole("button", { name: "去添加数据源" })).toBeVisible();
});

test("lakehouse maintenance dialog uses the cron builder", async ({ page }) => {
  await login(page);
  await mockLakehouse(page);
  await page.goto("/ui/#/lakehouse");
  await page.getByRole("button", { name: "维护计划" }).click();
  await expect(page.locator(".cron-builder")).toBeVisible();
});

test("lakehouse ingest creates a pipeline", async ({ page }) => {
  await login(page);
  await page.route(/\/api\/v1\/datasources(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        { id: 1, name: "lake", kind: "trino" },
        { id: 2, name: "source", kind: "postgres" },
      ]),
    }));
  await page.route(/\/api\/v1\/lakehouse\/schemas(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schemas: ["odf_p1"] }),
    }));
  await page.route(/\/api\/v1\/lakehouse\/tables(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schema: "odf_p1", tables: [] }),
    }));
  await page.route(/\/api\/v1\/datasources\/2\/tables(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{
        schema: "public", table: "orders",
        columns: [{ name: "id", type: "bigint" }],
      }]),
    }));
  let created = null;
  await page.route(/\/api\/v1\/pipelines$/, (route) => {
    created = route.request().postDataJSON();
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: 42 }),
    });
  });

  await page.goto("/ui/#/lakehouse");
  await page.getByRole("button", { name: "入湖" }).click();
  await expect(page.getByText("来源数据源")).toBeVisible();

  const sourceItem = page.locator(".el-form-item")
    .filter({ hasText: "来源数据源" });
  await sourceItem.locator(".el-select").click();
  await page.locator(".el-select-dropdown__item:visible")
    .filter({ hasText: "source" }).click();
  const tableItem = page.locator(".el-form-item")
    .filter({ hasText: "来源表" });
  await tableItem.locator(".el-select").click();
  await page.locator(".el-select-dropdown__item:visible")
    .filter({ hasText: "public.orders" }).click();
  await page.getByRole("button", { name: "下一步" }).click();
  await page.getByRole("button", { name: "下一步" }).click();
  await page.getByRole("button", { name: "创建管道" }).click();

  await expect.poll(() => created?.content?.nodes?.length).toBe(2);
  await expect(page).toHaveURL(/pipelines\/42/);
});
