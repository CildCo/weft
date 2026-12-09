import { defineConfig } from "@playwright/test";

const python = process.env.PYTHON
  || (process.platform === "win32"
    ? "../impl/.venv/Scripts/python.exe" : "python");

export default defineConfig({
  testDir: "./audit",
  testMatch: "visual.spec.js",
  timeout: 120000,
  workers: 1,
  expect: {
    toHaveScreenshot: {
      pathTemplate: "{testDir}/baselines/{arg}{ext}",
      animations: "disabled",
      caret: "hide",
      threshold: 0.2,
      maxDiffPixelRatio: 0.002,
    },
  },
  reporter: [["list"], ["html", { outputFolder: "visual-report/html" }]],
  use: {
    baseURL: "http://127.0.0.1:18091",
    viewport: { width: 1440, height: 900 },
    locale: "zh-CN",
    timezoneId: "Asia/Shanghai",
    trace: "retain-on-failure",
  },
  webServer: {
    command: `"${python}" ../scripts/e2e_server.py`,
    url: "http://127.0.0.1:18091/livez",
    reuseExistingServer: true,
    timeout: 120000,
  },
});
