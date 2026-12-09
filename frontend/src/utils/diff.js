function flatten(value, prefix, out) {
  if (Array.isArray(value)) {
    value.forEach((item, index) => flatten(item, `${prefix}[${index}]`, out));
    return out;
  }
  if (value && typeof value === "object") {
    for (const [key, item] of Object.entries(value)) {
      flatten(item, prefix ? `${prefix}.${key}` : key, out);
    }
    return out;
  }
  out[prefix] = value;
  return out;
}

export function diffObjects(before, after, limit = 300) {
  const left = flatten(before, "", {});
  const right = flatten(after, "", {});
  const keys = [...new Set([...Object.keys(left), ...Object.keys(right)])]
    .sort();
  const changes = [];
  for (const key of keys) {
    const a = left[key];
    const b = right[key];
    if (JSON.stringify(a) === JSON.stringify(b)) continue;
    changes.push({ key, before: a, after: b });
    if (changes.length > limit) break;
  }
  return {
    changes,
    truncated: changes.length > limit,
  };
}
