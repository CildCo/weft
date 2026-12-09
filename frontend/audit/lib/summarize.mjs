export function summarize(results) {
  let errors = 0;
  let warnings = 0;
  for (const result of results) {
    for (const issue of result.issues || []) {
      if (issue.level === "error") errors += 1;
      else warnings += 1;
    }
  }
  return { pages: results.length, errors, warnings };
}
