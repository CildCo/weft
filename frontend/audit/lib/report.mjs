import { summarize } from "./summarize.mjs";

function escape(value) {
  return String(value).replace(/[&<>"]/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;",
  }[c]));
}

export function renderReport(results, meta = {}) {
  const summary = summarize(results);
  const cards = [...results]
    .sort((a, b) => {
      const count = (result) =>
        result.issues.filter((issue) => issue.level === "error").length;
      return count(b) - count(a) || a.page.localeCompare(b.page);
    })
    .map((result) => `
      <section class="card">
        <header>
          <h2>${escape(result.page)}</h2>
          <span class="meta">${escape(result.component)} · ${escape(result.viewport)} · ${escape(result.archetype)}</span>
        </header>
        <div class="body">
          <img src="${escape(result.screenshot)}" alt="" />
          <ul>
            ${result.issues.map((issue) => `<li class="${issue.level}"><b>${escape(issue.rule)}</b> ${escape(issue.message)}</li>`).join("") || "<li class=\"ok\">无问题</li>"}
          </ul>
        </div>
      </section>`)
    .join("");
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>控制台布局巡检</title>
<style>
body{font:14px/1.5 system-ui,sans-serif;margin:24px;background:#f8f9fb;color:#111827}
h1{font-size:22px;margin:0 0 4px}.summary{color:#4b5563;margin-bottom:20px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:8px;margin:0 0 16px}
.card header{display:flex;gap:12px;align-items:baseline;padding:12px 16px;border-bottom:1px solid #e5e7eb}
.card h2{font-size:16px;margin:0}.meta{color:#6b7280;font-size:12px}
.body{display:grid;grid-template-columns:minmax(260px,1fr) 1fr;gap:16px;padding:16px}
img{width:100%;border:1px solid #e5e7eb;border-radius:6px}
li{margin:0 0 4px}li.error{color:#b91c1c}li.warning{color:#b45309}li.ok{color:#15803d}
</style></head><body>
<h1>控制台布局巡检</h1>
<p class="summary">${escape(meta.generatedAt || "")} · ${summary.pages} 页 · ${summary.errors} error · ${summary.warnings} warning</p>
${cards}
</body></html>`;
}
