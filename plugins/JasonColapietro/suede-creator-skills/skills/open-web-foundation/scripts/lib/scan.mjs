import { CHECKS } from "./catalog.mjs";
import { collect } from "./collect.mjs";
import { repoChecks } from "./repo.mjs";
import { scoreResults } from "./score.mjs";
import { siteChecks } from "./site.mjs";

export async function scan({ url, dir, repo, origin, maxPages } = {}) {
  if (!url && !dir && !repo) throw new Error("give a url, a build dir or a repo");
  if (url && dir) throw new Error("use either a url or a build dir");
  const found = new Map();
  const notes = [];
  const report = { tool: "open-web-foundation", schema: 1, generatedAt: new Date().toISOString(), target: { url, dir, repo }, framework: null };
  const merge = (part) => { for (const r of part.results) found.set(r.id, r); notes.push(...part.notes); };
  if (url || dir) {
    const site = await collect({ url, dir, origin, maxPages: maxPages ?? (dir ? 200 : 25) });
    merge(siteChecks(site));
    report.pages = site.pages.map((p) => p.url);
  }
  if (repo) {
    const part = repoChecks(repo);
    merge(part);
    report.framework = part.framework;
  }
  const why = { manual: "Needs a person or another tool.", repo: "Source was not scanned.", site: "No site was scanned.", http: "No live site was scanned." };
  report.results = CHECKS.map((c) => found.get(c.id) ?? { id: c.id, status: "unknown", evidence: why[c.surface], urls: [] });
  report.notes = notes;
  report.score = scoreResults(report.results);
  return report;
}
