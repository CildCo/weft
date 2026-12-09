import { expect } from "@playwright/test";

export async function login(page, username, password) {
  const user = username || process.env.AUDIT_USERNAME || "e2eadmin";
  const pass = password || process.env.AUDIT_PASSWORD || "E2ePassw0rd!";
  await page.addInitScript(() => localStorage.setItem("odf_locale", "zh"));
  await page.goto("/ui/#/login");
  await page.locator(".el-form-item").filter({ hasText: "用户名" })
    .locator("input").fill(user);
  await page.locator(".el-form-item").filter({ hasText: "密码" })
    .locator("input").fill(pass);
  await page.getByRole("button", { name: "登录", exact: true }).click();
  await expect(page).toHaveURL(/dashboard/);
}

export async function settle(page) {
  await page.waitForLoadState("networkidle", { timeout: 15000 }).catch(() => {});
  await page.evaluate(() => document.fonts
    ? document.fonts.ready.then(() => true) : true).catch(() => {});
  await page.waitForFunction(
    () => [...document.querySelectorAll(".el-loading-mask")].every(
      (el) => getComputedStyle(el).display === "none"
        || el.offsetParent === null),
    null, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(300);
}

export async function resolveRoute(page, def) {
  if (!def.route.includes(":")) return def.route;
  if (!def.resolve) return null;
  const data = await page.evaluate(async ({ list, key }) => {
    const token = localStorage.getItem("odf_token");
    const r = await fetch(`/api/v1${list}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!r.ok) return null;
    const body = await r.json();
    return key.split(".").reduce((acc, part) => acc?.[part], body);
  }, def.resolve);
  if (data == null) return null;
  return def.route.replace(":id", String(data));
}
