import { readFileSync } from "node:fs";

export const ARCHETYPES = [
  "overview", "list", "detail", "form",
  "canvas", "run", "admin", "standalone",
];

export function validateManifest(data) {
  const errors = [];
  const seen = new Set();
  const pages = Array.isArray(data?.pages) ? data.pages : [];
  if (!pages.length) errors.push("manifest: pages must not be empty");
  pages.forEach((page, index) => {
    const at = `pages[${index}]`;
    if (!page.route || !page.route.startsWith("/")) {
      errors.push(`${at}: route must start with /`);
    } else if (seen.has(page.route)) {
      errors.push(`${at}: duplicate route ${page.route}`);
    } else {
      seen.add(page.route);
    }
    if (!page.component) errors.push(`${at}: component is required`);
    if (!ARCHETYPES.includes(page.archetype)) {
      errors.push(`${at}: unknown archetype ${page.archetype}`);
    }
    if (!Array.isArray(page.roles) || !page.roles.length) {
      errors.push(`${at}: roles must not be empty`);
    }
    if (page.archetype === "standalone"
        && !(page.exceptions || []).length) {
      errors.push(`${at}: standalone requires an exception reason`);
    }
  });
  return errors;
}

export function loadManifest(path) {
  const data = JSON.parse(readFileSync(path, "utf8"));
  return { pages: data.pages || [], errors: validateManifest(data) };
}
