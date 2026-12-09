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

test("global card, input and tag radii follow the contract", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/datasources");
  await page.locator(".section-card").waitFor();
  const m = await page.evaluate(() => {
    const radius = (selector) => {
      const el = document.querySelector(selector);
      return el ? getComputedStyle(el).borderRadius : "";
    };
    const input = document.querySelector(".filter-bar .el-input__wrapper");
    const button = document.querySelector(".filter-bar .el-button");
    return {
      card: radius(".section-card"),
      input: radius(".filter-bar .el-input__wrapper"),
      inputHeight: input ? Math.round(input.getBoundingClientRect().height) : 0,
      filterButtonHeight: button
        ? Math.round(button.getBoundingClientRect().height) : 0,
    };
  });
  expect(m.card).toBe("8px");
  expect(m.input).toBe("6px");
  expect(m.inputHeight).toBe(28);
  expect(m.filterButtonHeight).toBe(28);
});

test("datasource row actions align", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/datasources");
  const cell = page.locator("[data-page='datasources'] .actions-cell .cell")
    .first();
  const m = await cell.evaluate((node) => {
    const visible = (el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    };
    const kids = [...node.children].filter(visible);
    const boxes = kids.map((el) => {
      const r = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      return { h: r.height, center: (r.top + r.bottom) / 2,
               left: r.left, right: r.right,
               border: style.borderTopColor === "rgba(0, 0, 0, 0)"
                 ? 0 : parseFloat(style.borderTopWidth) };
    });
    return {
      heights: boxes.map((b) => b.h),
      centers: boxes.map((b) => b.center),
      gaps: boxes.slice(1).map((b, i) => b.left - boxes[i].right),
      bordered: boxes.filter((b) => b.border > 0).length,
    };
  });
  expect(Math.max(...m.heights) - Math.min(...m.heights)).toBeLessThanOrEqual(6);
  expect(Math.max(...m.centers) - Math.min(...m.centers)).toBeLessThanOrEqual(3);
  expect(Math.min(...m.gaps)).toBeGreaterThanOrEqual(4);
  expect(m.bordered).toBe(0);
});

const ACTION_ROUTES = [
  "/ui/#/datasources", "/ui/#/pipelines", "/ui/#/apis", "/ui/#/datasets",
  "/ui/#/dashboards", "/ui/#/apps", "/ui/#/data-products",
  "/ui/#/dependencies", "/ui/#/engines", "/ui/#/cdc", "/ui/#/grants",
  "/ui/#/webhooks", "/ui/#/files", "/ui/#/members", "/ui/#/quality",
  "/ui/#/alerts", "/ui/#/changes", "/ui/#/lakehouse",
  "/ui/#/admin/projects", "/ui/#/governance", "/ui/#/ops",
];

for (const url of ACTION_ROUTES) {
  test(`${url} marks its action cell`, async ({ page }) => {
    await login(page);
    await page.goto(url);
    const cells = page.locator(".actions-cell");
    await expect(cells.first()).toBeAttached();
    const overflow = await cells.first().evaluate(
      (el) => el.scrollWidth - el.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);
  });
}

test("ops navigation is grouped and labels are single-line", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/ops");
  const groups = page.locator(".ops-nav-title");
  await expect(groups).toHaveText(["常用", "运行分析", "运维工具"]);
  const multiline = await page.locator(".el-tabs__item").evaluateAll(
    (items) => items.filter((el) => el.innerText.includes("\n")).length);
  expect(multiline).toBe(0);
  await page.locator(".ops-nav-item", { hasText: "任务" }).click();
  await expect(page.locator(".ops-nav-item.active")).toHaveText("任务");
});

test("ops hides the duplicate tab header", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/ops");
  const header = page.locator(".ops-tabs .el-tabs__header");
  await expect(header).toHaveCount(1);
  await expect(header).toBeHidden();
});

test("ops navigation is not clipped by the card", async ({ page }) => {
  await login(page);
  await page.goto("/ui/#/ops");
  const overflow = await page.locator(".ops-body").evaluate((el) => {
    const card = el.closest(".el-card");
    return getComputedStyle(card).overflow;
  });
  expect(overflow).toBe("visible");
});

