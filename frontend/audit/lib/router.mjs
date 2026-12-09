const IGNORED = new Set(["Layout", "AdminLayout"]);

export function collectRouterComponents(source) {
  const found = new Set();
  for (const m of source.matchAll(/component:\s*([A-Za-z0-9_]+)/g)) {
    found.add(m[1]);
  }
  return found;
}

function componentName(path) {
  return path.split("/").pop().replace(/\.vue$/, "");
}

export function validateRouterCoverage(pages, routerSource) {
  const errors = [];
  const router = collectRouterComponents(routerSource);
  for (const name of [...router]) {
    if (IGNORED.has(name)) continue;
    if (!pages.some((page) => componentName(page.component) === name)) {
      errors.push(`router component ${name} is missing from routes.json`);
    }
  }
  for (const page of pages) {
    const name = componentName(page.component);
    if (!router.has(name)) {
      errors.push(`routes.json component ${name} is missing from router.js`);
    }
  }
  return errors;
}
