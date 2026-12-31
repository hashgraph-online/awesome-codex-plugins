import { validateMetadataSnapshot } from './metadata-drift.mjs';
import { markdownText } from './offline-reports.mjs';

const isId = value => typeof value === 'string' && /^[a-zA-Z0-9_-]{1,40}$/.test(value);
const list = items => items.map(markdownText).join(', ') || 'none';

// Compare full URL identities in memory. Reports refer to input rows, never raw URLs.
export function reconcileSitemap(input, snapshot) {
  const { scope, pages } = validateMetadataSnapshot(snapshot);
  const { origin, files, expected = [], complete = false } = input ?? {};
  if (origin !== scope.origin || typeof complete !== 'boolean' ||
      !Array.isArray(files) || !files.length || files.length > 500 ||
      !Array.isArray(expected) || expected.length > 100000) {
    throw new Error('Invalid sitemap inventory, coverage or origin');
  }
  function check(url) {
    const parsed = typeof url === 'string' && URL.canParse(url) && new URL(url);
    if (!parsed || parsed.origin !== origin || !['https:', 'http:'].includes(parsed.protocol) ||
        parsed.username || parsed.password || url.includes('#') || url !== parsed.href) {
      throw new Error('Sitemap URLs must be normalized, credential-free, fragment-free and same-origin');
    }
  }
  const observed = new Map(pages.map(({url,metadata}, i)=>[url,{page:i+1,metadata}]));
  const seen = new Map(), ids = new Set();
  const duplicates = [], conflicts = [], unobserved = [], notSeen = [];
  const counts = {entries:0, unique:0, withinFile:0, acrossFiles:0, unobserved:0};
  for (const file of files) {
    if (!isId(file?.id) || ids.has(file.id) || !Array.isArray(file.urls) || file.urls.length > 50000) {
      throw new Error('Each sitemap needs a unique short ID and at most 50000 URLs');
    }
    ids.add(file.id);
    counts.entries += file.urls.length;
    if (counts.entries > 100000) throw new Error('Sitemap input exceeds 100000 entries');
    const local = new Map();
    for (const [i,url] of file.urls.entries()) {
      check(url);
      const entry = file.id + ':' + (i+1);
      const prior = local.get(url) ?? seen.get(url);
      if (prior) {
        const kind = local.has(url) ? 'withinFile' : 'acrossFiles';
        counts[kind]++;
        duplicates.push({entry, prior, kind});
      }
      if (!local.has(url)) local.set(url,entry);
      if (prior) continue;
      seen.set(url,entry);
      const page = observed.get(url);
      if (!page) { unobserved.push(entry); continue; }
      const { canonical, robots } = page.metadata;
      const restrictedAgents = [...new Set(robots
        .filter(r => /(?:^|[,;\s])(?:noindex|none)(?=$|[,;\s])/i.test(r.content))
        .map(r => ['robots','googlebot','googlebot-news','bingbot'].includes(r.agent) ? r.agent : 'other'))];
      const canonicalMismatch = canonical !== null && canonical !== url;
      if (canonicalMismatch || restrictedAgents.length) {
        conflicts.push({entry,page:page.page,canonicalMismatch,restrictedAgents});
      }
    }
  }
  counts.unique = seen.size;
  counts.unobserved = unobserved.length;
  if (new Set(expected).size !== expected.length) throw new Error('Duplicate expected sitemap URLs');
  for (const [i,url] of expected.entries()) {
    check(url);
    if (!seen.has(url)) notSeen.push(i+1);
  }
  return {complete, counts, duplicates, conflicts, unobserved, expectedCount:expected.length, notSeen};
}

export function renderSitemap(r) {
  const c = r.counts;
  return [
    '# Sitemap reconciliation', '',
    r.complete ? 'Complete inventory per supplier.' : 'Partial inventory. Omitted entries remain unverified.',
    '',
    '- '+c.entries+' entries cover '+c.unique+' distinct URLs.',
    '- Repeated entries — '+c.withinFile+' within files, '+c.acrossFiles+' across files.',
    '- HTML evidence covers '+(c.unique-c.unobserved)+' of '+c.unique+' URLs. '+r.conflicts.length+' need canonical or indexing review.',
    r.expectedCount ? '- '+r.notSeen.length+' of '+r.expectedCount+' expected URLs are '+
      (r.complete ? 'absent from supplied inventory.' : 'outside this sample.') : '- Expected public URL coverage unmeasured.',
    '', '## Review by file and one-based row', '',
    'First 25 per group. See JSON for all rows. Live status and indexing remain unverified.', '',
    '- Expected rows to verify — '+list(r.notSeen.slice(0,25)),
    '- Entries without HTML — '+list(r.unobserved.slice(0,25)),
    ...r.conflicts.slice(0,25).map(d=>'- '+markdownText(d.entry)+' (snapshot page '+d.page+') — '+
      [d.canonicalMismatch && 'different canonical', d.restrictedAgents.length && 'indexing restriction for '+list(d.restrictedAgents)].filter(Boolean).join(', ')),
    ...r.duplicates.slice(0,25).map(d=>'- '+markdownText(d.entry)+' repeats '+markdownText(d.prior)),
    '', 'Confirm which URLs should be public before editing the generator.', ''
  ].join('\n');
}

function validateGrid(g) {
  if (!['business','query','context','grid'].every(k=>typeof g?.[k] === 'string' && g[k].trim() && g[k].length<=500) ||
      !Number.isInteger(g.depth) || g.depth<3 || g.depth>100 ||
      typeof g.date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(g.date) || !Number.isFinite(Date.parse(g.date)) ||
      new Date(g.date).toISOString().slice(0,10)!==g.date ||
      !g.points || typeof g.points!=='object' || Array.isArray(g.points)) throw new Error('Invalid Maps scope, depth, date or grid');
  const points = new Map(Object.entries(g.points));
  if (!points.size || points.size>10000) throw new Error('Supply 1–10000 Maps points');
  for (const [id,rank] of points) {
    if (!isId(id) || (!['outside','failed'].includes(rank) && !(Number.isInteger(rank) && rank>=1 && rank<=g.depth))) {
      throw new Error('Invalid Maps point ID or rank');
    }
  }
  return points;
}

export function compareMaps({before,after} = {}) {
  const a = validateGrid(before), b = validateGrid(after);
  if (before.date >= after.date || ['business','query','grid','context','depth'].some(k=>before[k]!==after[k])) {
    throw new Error('Maps comparison needs matching scopes and increasing dates');
  }
  const ids = new Set([...a.keys(),...b.keys()]);
  const excluded = [], entered = [], left = [];
  let beforeTop3 = 0, afterTop3 = 0;
  for (const id of ids) {
    const x = a.get(id), y = b.get(id);
    if ([x,y].some(rank=>rank === undefined || rank === 'failed')) { excluded.push(id); continue; }
    const was = x !== 'outside' && x <= 3;
    const now = y !== 'outside' && y <= 3;
    if (was) beforeTop3++;
    if (now) afterTop3++;
    if (was && !now) left.push(id);
    if (!was && now) entered.push(id);
  }
  const matched = ids.size - excluded.length;
  return { dates:[before.date,after.date], depth:before.depth, total:ids.size, matched, excluded,
    beforeTop3, afterTop3, entered, left,
    deltaPoints: matched ? Number((100*(afterTop3-beforeTop3)/matched).toFixed(2)) : null };
}

export function renderMaps(r) {
  const share = n=> n+'/'+r.matched+' ('+(100*n/r.matched).toFixed(1)+'%)';
  return ['# Maps top-three coverage', '',
    r.dates.join(' to ')+' at depth '+r.depth+'. Matched '+r.matched+' of '+r.total+' distinct points.',
    r.matched ? share(r.beforeTop3)+' → '+share(r.afterTop3)+' ('+r.deltaPoints+' percentage points).' : 'Change unmeasured. No comparable points.',
    '', '- Entered top three — '+list(r.entered), '- Left top three — '+list(r.left),
    '- Missing or failed in either period — '+list(r.excluded),'',
    'Only matched locations count. This sample cannot establish area-wide rank, demand or revenue.', ''
  ].join('\n');
}
