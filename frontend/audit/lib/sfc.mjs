import { parse, compileTemplate } from "@vue/compiler-sfc";
import postcss from "postcss";

const ELEMENT = 1;
const ATTRIBUTE = 6;
const DIRECTIVE = 7;

function walk(node, visit) {
  if (!node) return;
  visit(node);
  if (node.children) node.children.forEach((child) => walk(child, visit));
  if (node.branches) node.branches.forEach((branch) => walk(branch, visit));
}

function directiveKeys(exp) {
  const names = new Set();
  const visit = (node) => {
    if (!node) return;
    if (node.type === "ObjectExpression") {
      for (const property of node.properties) {
        if (property.type !== "ObjectProperty" || property.computed) continue;
        if (property.key?.type === "Identifier") names.add(property.key.name);
        if (property.key?.type === "StringLiteral") names.add(property.key.value);
      }
      return;
    }
    if (node.type === "ArrayExpression") {
      node.elements.forEach(visit);
      return;
    }
    if (node.type === "StringLiteral") {
      names.add(node.value);
      return;
    }
    if (node.type === "ConditionalExpression") {
      visit(node.consequent);
      visit(node.alternate);
      return;
    }
    if (node.type === "LogicalExpression") {
      visit(node.left);
      visit(node.right);
    }
  };
  visit(exp?.ast);
  return names;
}

export function collectTemplateClasses(source, filename) {
  const { descriptor } = parse(source, { filename });
  const found = new Map();
  if (!descriptor.template) return found;
  const offset = descriptor.template.content.startsWith("\n")
    ? 0
    : descriptor.template.loc.start.line - 1;
  const { ast } = compileTemplate({
    source: descriptor.template.content,
    filename,
    id: "layout-audit",
  });
  walk(ast, (node) => {
    if (node.type !== ELEMENT) return;
    const line = node.loc.start.line + offset;
    for (const prop of node.props) {
      if (prop.type === ATTRIBUTE && prop.name === "class" && prop.value) {
        prop.value.content.split(/\s+/).filter(Boolean)
          .forEach((name) => found.set(name, line));
      }
      if (prop.type === DIRECTIVE && prop.name === "bind"
          && prop.arg?.content === "class") {
        for (const name of directiveKeys(prop.exp)) {
          found.set(name, line);
        }
      }
    }
  });
  return found;
}

export function collectStyleClasses(source) {
  const { descriptor } = parse(source, { filename: "audit.vue" });
  const found = new Set();
  for (const style of descriptor.styles) {
    const root = postcss.parse(style.content);
    root.walkRules((rule) => {
      for (const selector of rule.selectors) {
        for (const m of selector.matchAll(/\.([A-Za-z0-9_-]+)/g)) {
          found.add(m[1]);
        }
      }
    });
  }
  return found;
}

export function missingClasses(source, filename, globalClasses, allowed) {
  const template = collectTemplateClasses(source, filename);
  const local = collectStyleClasses(source);
  const missing = [];
  for (const [name, line] of template) {
    if (local.has(name) || globalClasses.has(name) || allowed.has(name)) continue;
    if (/^(el|is|v|router-link)-/.test(name)) continue;
    missing.push({ name, line });
  }
  return missing.sort((a, b) => a.line - b.line || a.name.localeCompare(b.name));
}
