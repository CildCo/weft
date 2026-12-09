import { parse } from "@vue/compiler-sfc";
import postcss from "postcss";
import { missingClasses } from "./sfc.mjs";

export const SHELL_FOR = {
  overview: "page-shell",
  detail: "page-shell",
  form: "page-shell",
  list: "list-page",
  canvas: "studio-shell",
  run: "run-shell",
  admin: "admin-shell",
  standalone: null,
};

const FONT_TOKENS = new Set([
  "var(--text-xs)", "var(--text-sm)", "var(--text-md)",
  "var(--text-lg)", "var(--text-xl)",
]);
const RADIUS_TOKENS = new Set([
  "var(--radius-sm)", "var(--radius-md)", "var(--radius-lg)",
  "0", "0px", "50%",
]);
const FONT_LITERALS = new Set(["26px", "28px", "30px", "31px", "32px"]);
const ROOT_PROPS = ["padding", "margin", "min-height", "background"];

function issue(rule, level, message, line) {
  return { rule, level, message, line };
}

function identifiers(text) {
  return [...text.matchAll(/[A-Za-z_$][\w$]*/g)].map((m) => m[0]);
}

function declaredNames(script) {
  const names = new Set();
  for (const m of script.matchAll(/\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)/g)) {
    names.add(m[1]);
  }
  for (const m of script.matchAll(/\b(?:const|let|var)\s*[\[{]([^}\]]*)[\]}]/g)) {
    identifiers(m[1]).forEach((name) => names.add(name));
  }
  for (const m of script.matchAll(/\b(?:function|class)\s+([A-Za-z_$][\w$]*)/g)) {
    names.add(m[1]);
  }
  for (const m of script.matchAll(/\bimport\s+([^;]+?)\s+from\s/g)) {
    identifiers(m[1]).forEach((name) => names.add(name));
  }
  for (const m of script.matchAll(/\bfunction[^(]*\(([^)]*)\)/g)) {
    identifiers(m[1]).forEach((name) => names.add(name));
  }
  for (const m of script.matchAll(/\(([^()]*)\)\s*=>/g)) {
    identifiers(m[1]).forEach((name) => names.add(name));
  }
  for (const m of script.matchAll(/\bcatch\s*\(([^)]*)\)/g)) {
    identifiers(m[1]).forEach((name) => names.add(name));
  }
  return names;
}

function undeclaredRefAssignments(descriptor) {
  const script = descriptor.scriptSetup;
  if (!script) return [];
  const declared = declaredNames(script.content);
  const issues = [];
  for (const m of script.content.matchAll(
    /(?<![\w$.])([A-Za-z_$][\w$]*)\.value\s*(?:[+\-*/]?=|\+\+|--)/g)) {
    if (declared.has(m[1])) continue;
    const line = script.loc.start.line
      + (script.content.slice(0, m.index).match(/\n/g) || []).length;
    issues.push(issue("S10", "error",
      `state "${m[1]}" is assigned but never declared`, line));
  }
  return issues;
}

function shellPattern(shell) {
  const pascal = shell.split("-")
    .map((part) => part[0].toUpperCase() + part.slice(1)).join("");
  return new RegExp(`<(${shell}|${pascal})[\\s>]`);
}

export function checkPage({
  source, filename, page, globalClasses, allowedClasses,
}) {
  const issues = [];
  const shell = SHELL_FOR[page.archetype];

  if (shell && !shellPattern(shell).test(source)) {
    issues.push(issue("S1", "error",
      `${page.archetype} page must use <${shell}>`, 1));
  }
  if (page.archetype === "standalone" && !(page.exceptions || []).length) {
    issues.push(issue("S1", "error", "standalone page needs a reason", 1));
  }

  for (const missing of missingClasses(
    source, filename, globalClasses, allowedClasses,
  )) {
    issues.push(issue("S2", "error",
      `class "${missing.name}" has no style definition`, missing.line));
  }

  const { descriptor } = parse(source, { filename });
  issues.push(...undeclaredRefAssignments(descriptor));
  for (const style of descriptor.styles) {
    const root = postcss.parse(style.content);
    root.walkRules((rule) => {
      const selectors = rule.selectors.map((selector) => selector.trim());
      const pageRoot = selectors.some((selector) =>
        /^\.[A-Za-z0-9_-]+$/.test(selector)
        && (selector === ".page" || selector.endsWith("-page")));
      if (page.archetype !== "standalone" && pageRoot) {
        rule.walkDecls((decl) => {
          if (ROOT_PROPS.includes(decl.prop)
              || (decl.prop === "height" && decl.value.includes("100vh"))) {
            issues.push(issue("S3", "error",
              `page shell style ${decl.prop}: ${decl.value}`,
              decl.source?.start?.line));
          }
        });
      }
      if (rule.toString().includes("!important")) {
        issues.push(issue("S7", "warning",
          "!important should be removed with the shell migration",
          rule.source?.start?.line));
      }
    });
    root.walkDecls((decl) => {
      if (decl.prop === "font-size") {
        const value = decl.value.trim();
        if (!FONT_TOKENS.has(value) && !FONT_LITERALS.has(value)
            && !value.startsWith("clamp(")) {
          issues.push(issue("S6", "error", `font-size ${value}`,
            decl.source?.start?.line));
        }
      }
      if (decl.prop === "border-radius") {
        const value = decl.value.trim();
        if (!RADIUS_TOKENS.has(value)) {
          issues.push(issue("S6", "error", `border-radius ${value}`,
            decl.source?.start?.line));
        }
      }
    });
  }

  if (page.archetype !== "standalone" && descriptor.template
      && /<h1[\s>]/.test(descriptor.template.content)) {
    issues.push(issue("S4", "error",
      "views must not render h1; the workspace or admin topbar provides it", 1));
  }

  if (descriptor.template) {
    for (const m of descriptor.template.content
      .matchAll(/<(input|select|button)(\s[^>]*)?>/g)) {
      const attrs = m[2] || "";
      if (m[1] === "input" && /type="file"/.test(attrs)) continue;
      issues.push(issue("S5", "error",
        `bare <${m[1]}> control; use an Element Plus component`, 1));
    }
  }

  return issues;
}
