// Pure aggregation. Callers supply de-identified counts for one project.
export function rank(rows) {
  const seen = new Map(), groups = new Map();
  for (const [i, row] of rows.entries()) {
    if (!Array.isArray(row) || row.length !== 6 ||
        !Array.from(row).every((n,k) => Number.isSafeInteger(n) && n >= (k < 3 ? 1 : 0)))
      throw new Error('Invalid row ' + (i+1));
    const [pattern, incident, day, corrections, failures, fixes] = row;
    if (seen.has(incident)) {
      if (seen.get(incident) !== row.join(',')) throw new Error('Conflict at row ' + (i+1));
      continue;
    }
    seen.set(incident, row.join(','));
    if (!corrections && !failures && !fixes) continue;
    if (!groups.has(pattern)) groups.set(pattern,
      {pattern, incidents:0, days:new Set(), corrections:0, failures:0, fixes:0});
    const group = groups.get(pattern);
    group.incidents++;
    group.days.add(day);
    group.corrections += corrections;
    group.failures += failures;
    group.fixes += fixes;
  }
  return [...groups.values()].filter(g => g.incidents >= 2)
    .map(g => ({...g, days:g.days.size}))
    .sort((a,b) => b.corrections-a.corrections || b.failures-a.failures ||
      b.fixes-a.fixes || b.days-a.days || a.pattern-b.pattern);
}
