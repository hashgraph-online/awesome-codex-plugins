import { AREAS, BY_ID } from "./catalog.mjs";

// Evidence can quote the scanned site. Escape it so it renders as text.
const safe = (s) => String(s).replace(/[\u0000-\u001f]+/g, " ").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/([\\`*_[\]|])/g, "\\$1").replace(/:\/\//g, ":\u200b//").replace(/@/g, "@\u200b");
const RANK = { critical: 0, high: 1, medium: 2, low: 3 };
const pts = (s) => (s.score === null ? "not measured" : `${s.score}/100 (${s.grade})`);

export function toMarkdown(rep) {
  const t = rep.target;
  const L = [`# The Open Web Foundation report`, "", `**${pts(rep.score)}**, with ${rep.score.coverage}% of applicable checks measured.`, "",
    `Target: ${[t.url, t.dir, t.repo].filter(Boolean).map((x) => `\`${String(x).replace(/`/g, "")}\``).join(" + ")}. Generated ${rep.generatedAt}.`, ""];
  if (rep.pages) L.push(`${rep.pages.length} page(s) sampled.${rep.framework ? ` Framework: ${rep.framework}.` : ""}`, "");
  L.push("| Area | Score | Measured |", "|---|---|---|");
  for (const [k, name] of Object.entries(AREAS)) { const a = rep.score.areas[k]; if (a) L.push(`| ${name} | ${pts(a)} | ${a.measured} of ${a.applicable} |`); }
  const pick = (st) => rep.results.filter((r) => r.status === st).sort((a, b) => RANK[BY_ID.get(a.id).severity] - RANK[BY_ID.get(b.id).severity]);
  const fails = pick("fail");
  L.push("", `## Fix first (${fails.length})`, "");
  if (!fails.length) L.push("Every measured check passed.");
  for (const r of fails) {
    const c = BY_ID.get(r.id);
    L.push(`### ${c.title}`, "", `\`${r.id}\` · ${c.severity}`, "", `Found: ${safe(r.evidence)}`, "", `Fix: ${safe(c.fix)}`, "");
    if (r.urls?.length > 1) L.push(...r.urls.map((u) => `- ${safe(u)}`), "");
  }
  const open = pick("unknown");
  if (open.length) L.push("", `## Still to verify (${open.length})`, "", ...open.map((r) => `- **${BY_ID.get(r.id).title}** (\`${r.id}\`): ${safe(r.evidence)}`));
  if (rep.notes?.length) L.push("", "## Notes", "", ...rep.notes.map((n) => `- ${safe(n)}`));
  L.push("", `## Passed (${pick("pass").length})`, "", pick("pass").map((r) => `\`${r.id}\``).join(", ") || "None.", "");
  return L.join("\n");
}

export function compareMarkdown(c) {
  const row = (label, ids) => (ids.length ? [`**${label} (${ids.length})**`, "", ...ids.map((i) => `- ${BY_ID.get(i)?.title ?? safe(i)} (\`${safe(i)}\`)`), ""] : []);
  return [`# Before and after`, "", `| | Before | After |`, `|---|---|---|`, `| Score on the ${c.sharedChecks} checks measured in both runs | ${pts(c.before)} | ${pts(c.after)} |`, "",
    ...row("Fixed", c.fixed), ...row("Regressed", c.regressed), ...row("Still failing", c.stillFailing), ...row("Newly measured failures", c.newlyMeasuredFailures), ...row("No longer measured", c.noLongerMeasured)].join("\n");
}
