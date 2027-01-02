import { AREAS, BY_ID, WEIGHT } from "./catalog.mjs";

const gradeOf = (n) => (n >= 90 ? "A" : n >= 80 ? "B" : n >= 70 ? "C" : n >= 60 ? "D" : "F");
const known = (r) => r.status === "pass" || r.status === "fail";

function tally(results) {
  let got = 0, total = 0, applicable = 0, measured = 0;
  for (const r of results) {
    const w = WEIGHT[BY_ID.get(r.id)?.severity];
    if (!w || r.status === "na") continue;
    applicable++;
    if (!known(r)) continue;
    measured++;
    total += w;
    // A failure on some pages earns up to half credit, so progress shows before it is finished.
    got += r.status === "pass" ? w : w * 0.5 * (r.share ?? 0);
  }
  const critical = results.some((r) => r.status === "fail" && BY_ID.get(r.id)?.severity === "critical");
  const raw = total ? Math.round((got / total) * 100) : null;
  const score = raw === null ? null : critical ? Math.min(raw, 69) : raw;
  return { score, grade: score === null ? "n/a" : gradeOf(score), coverage: applicable ? Math.round((measured / applicable) * 100) : 0, measured, applicable };
}

export function scoreResults(results) {
  const areas = {};
  for (const a of Object.keys(AREAS)) areas[a] = tally(results.filter((r) => r.id.startsWith(`${a}.`)));
  return { ...tally(results), areas };
}

export function compareReports(before, after) {
  const was = new Map(before.results.map((r) => [r.id, r]));
  const out = { fixed: [], regressed: [], newlyMeasuredFailures: [], noLongerMeasured: [], stillFailing: [] };
  const shared = [];
  for (const r of after.results) {
    const b = was.get(r.id);
    if (r.status === "fail") (b?.status === "pass" ? out.regressed : b?.status === "fail" ? out.stillFailing : out.newlyMeasuredFailures).push(r.id);
    else if (b?.status === "fail") (r.status === "pass" ? out.fixed : out.noLongerMeasured).push(r.id);
    if (b && known(b) && known(r)) shared.push(r.id);
  }
  const like = (rep) => tally(rep.results.filter((r) => shared.includes(r.id)));
  return { ...out, sharedChecks: shared.length, before: like(before), after: like(after) };
}

const ORDER = ["critical", "high", "medium", "low"];
export function gate(report, { failOn, minScore, baseline } = {}) {
  const reasons = [];
  if (failOn && failOn !== "none") {
    const cut = ORDER.slice(0, ORDER.indexOf(failOn) + 1);
    const bad = report.results.filter((r) => r.status === "fail" && cut.includes(BY_ID.get(r.id)?.severity));
    if (bad.length) reasons.push(`${bad.length} failed check(s) at ${failOn} or above: ${bad.map((r) => r.id).join(", ")}`);
  }
  if (minScore !== undefined) {
    const { score } = scoreResults(report.results);
    if (score === null || score < minScore) reasons.push(`score ${score ?? "n/a"} is below ${minScore}`);
  }
  if (baseline) {
    const { regressed } = compareReports(baseline, report);
    if (regressed.length) reasons.push(`regressed since baseline: ${regressed.join(", ")}`);
  }
  return { ok: !reasons.length, reasons };
}
