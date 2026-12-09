let slot = { kind: "", items: [] };

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

export function putClipboard(kind, items) {
  slot = { kind, items: clone(items || []) };
}

export function readClipboard(kind) {
  if (slot.kind !== kind) return [];
  return clone(slot.items);
}

export function clipboardCount(kind) {
  return slot.kind === kind ? slot.items.length : 0;
}

export function clearClipboard() {
  slot = { kind: "", items: [] };
}

let counter = 0;

export function nextId(prefix) {
  counter += 1;
  return `${prefix}_${Date.now().toString(36)}_${counter}`;
}

export function cloneWidget(widget, { columns = 12, bottom = 0 } = {}) {
  const copy = clone(widget);
  copy.id = nextId("w");
  copy.x = Math.min(copy.x || 0, Math.max(0, columns - (copy.w || 1)));
  copy.y = Math.max(copy.y || 0, bottom);
  return copy;
}

export function cloneWidgets(widgets, options = {}) {
  return (widgets || []).map(
    (widget, index) => cloneWidget(widget, {
      ...options,
      bottom: (options.bottom || 0) + index * (options.step || 0),
    }));
}

export function cloneComponent(component, { columns = 12, bottom = 0 } = {}) {
  const copy = clone(component);
  copy.id = nextId(copy.type || "c");
  if (copy.layout) {
    copy.layout.x = Math.min(copy.layout.x || 0,
                             Math.max(0, columns - (copy.layout.w || 1)));
    copy.layout.y = Math.max(copy.layout.y || 0, bottom);
  }
  if (Array.isArray(copy.children)) {
    copy.children = copy.children.map(
      (child) => cloneComponent(child, { columns, bottom: 0 }));
  }
  if (Array.isArray(copy.tabs)) {
    copy.tabs = copy.tabs.map((tab) => {
      const next = clone(tab);
      next.id = nextId("tab");
      next.components = (next.components || []).map(
        (child) => cloneComponent(child, { columns, bottom: 0 }));
      return next;
    });
  }
  return copy;
}

export function cloneComponents(components, options = {}) {
  return (components || []).map(
    (component, index) => cloneComponent(component, {
      ...options,
      bottom: (options.bottom || 0) + index * (options.step || 0),
    }));
}
