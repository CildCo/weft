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

test("dashboard uses the page shell contract", async ({ page }) => {
  await login(page);
  const shell = page.locator("[data-archetype='overview']");
  await expect(shell).toBeVisible();
  await expect(shell).toHaveAttribute("data-page", "dashboard");
  await expect(page.locator("h1")).toHaveCount(1);
  await expect(page.locator("h1")).toHaveText("概览");
  const box = await shell.evaluate((el) => {
    const style = getComputedStyle(el);
    return {
      paddingTop: style.paddingTop,
      paddingLeft: style.paddingLeft,
      overflow: document.documentElement.scrollWidth
        - document.documentElement.clientWidth,
    };
  });
  expect(box.paddingTop).toBe("22px");
  expect(box.paddingLeft).toBe("26px");
  expect(box.overflow).toBeLessThanOrEqual(1);
});

const LIST_PAGES = [
  ["/ui/#/datasources", "datasources"],
  ["/ui/#/catalog", "catalog"],
  ["/ui/#/pipelines", "pipelines"],
  ["/ui/#/apis", "apis"],
  ["/ui/#/tools", "tools"],
  ["/ui/#/governance", "governance"],
  ["/ui/#/lakehouse", "lakehouse"],
  ["/ui/#/datasets", "models"],
  ["/ui/#/dashboards", "dashboards"],
  ["/ui/#/apps", "apps"],
  ["/ui/#/data-products", "products"],
  ["/ui/#/dependencies", "dependencies"],
  ["/ui/#/engines", "engines"],
  ["/ui/#/cdc", "cdc"],
  ["/ui/#/grants", "grants"],
  ["/ui/#/webhooks", "webhooks"],
  ["/ui/#/files", "files"],
  ["/ui/#/members", "members"],
  ["/ui/#/quality", "quality"],
  ["/ui/#/alerts", "alerts"],
  ["/ui/#/changes", "changes"],
];

for (const [url, name] of LIST_PAGES) {
  test(`${name} uses ListPage`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    const shell = page.locator(`[data-archetype='list'][data-page='${name}']`);
    await expect(shell).toBeVisible();
    await expect(page.locator("h1")).toHaveCount(1);
    const overflow = await page.evaluate(() =>
      document.documentElement.scrollWidth
      - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);
  });
}

test("ops uses the overview shell", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/ops");
  const shell = page.locator("[data-archetype='overview'][data-page='ops']");
  await expect(shell).toBeVisible();
  await expect(page.locator("h1")).toHaveCount(1);
});

for (const [url, name, archetype] of [
  ["/ui/#/workspace", "workspace", "detail"],
  ["/ui/#/security", "security", "detail"],
  ["/ui/#/workbench", "workbench", "detail"],
  ["/ui/#/datasets/2", "dataset-editor", "form"],
]) {
  test(`${name} uses the ${archetype} shell`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    const shell = page.locator(
      `[data-archetype='${archetype}'][data-page='${name}']`);
    await expect(shell).toBeVisible();
    await expect(page.locator("h1")).toHaveCount(1);
  });
}

test("admin overview uses the admin shell", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/admin/overview");
  await expect(page.locator("[data-archetype='admin']")).toBeVisible();
  await expect(page.locator("h1")).toHaveCount(1);
});

for (const [url, name] of [
  ["/ui/#/pipelines/1", "pipeline-editor"],
  ["/ui/#/dashboards/3", "dashboard-editor"],
  ["/ui/#/apps/4", "app-editor"],
]) {
  test(`${name} uses StudioShell`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    const shell = page.locator(
      `[data-archetype='canvas'][data-page='${name}']`);
    await expect(shell).toBeVisible();
    await expect(page.locator("h1")).toHaveCount(1);
  });
}

for (const [url, name] of [
  ["/ui/#/apps/4/run", "app-run"],
  ["/ui/#/dashboards/3/run", "dashboard-run"],
]) {
  test(`${name} uses RunShell`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    const shell = page.locator(`[data-archetype='run'][data-page='${name}']`);
    await expect(shell).toBeVisible();
    await expect(page.locator("h1")).toHaveCount(1);
  });
}

test("dashboard editor stacks at 640px", async ({ page }) => {
  await login(page);
  await page.setViewportSize({ width: 640, height: 800 });
  await page.goto("/ui/#/dashboards/3");
  await expect(page.locator("[data-page='dashboard-editor']")).toBeVisible();
  const metrics = await page.evaluate(() => ({
    overflow: document.documentElement.scrollWidth
      - document.documentElement.clientWidth,
    canvasWidth: document.querySelector(".dash-editor .canvas")
      ?.getBoundingClientRect().width || 0,
  }));
  expect(metrics.overflow).toBeLessThanOrEqual(1);
  expect(metrics.canvasWidth).toBeGreaterThan(300);
});

for (const [url, name] of [
  ["/ui/#/apps/4/run", "app-run"],
  ["/ui/#/dashboards/3/run", "dashboard-run"],
]) {
  test(`${name} renders the published canvas`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    await expect(page.locator(".empty")).toHaveCount(0);
    await expect(page.locator("main.canvas")).toBeVisible();
  });
}

test("file upload is keyboard reachable", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/files");
  const button = page.getByRole("button", { name: "上传" });
  await expect(button).toBeVisible();
  await button.focus();
  const chooser = page.waitForEvent("filechooser");
  await page.keyboard.press("Enter");
  await chooser;
});
