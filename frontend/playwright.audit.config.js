import { defineConfig } from "@playwright/test";

const python = process.env.PYTHON
  || (process.platform === "win32"
    ? "../impl/.venv/Scripts/python.exe" : "python");
const external = process.env.AUDIT_BASE_URL;

export default defineConfig({
  testDir: "./audit",
  testMatch: "layout.audit.spec.js",
  timeout: 120000,
  workers: 1,
  reporter: [["list"], ["html", { outputFolder: "audit-report/html" }]],
  use: {
    baseURL: external || "http://127.0.0.1:18091",
    viewport: { width: 1440, height: 900 },
    locale: "zh-CN",
    timezoneId: "Asia/Shanghai",
    trace: "retain-on-failure",
  },
  webServer: external ? undefined : {
    command: `"${python}" ../scripts/e2e_server.py`,
    url: "http://127.0.0.1:18091/livez",
    reuseExistingServer: true,
    timeout: 120000,
  },
});
