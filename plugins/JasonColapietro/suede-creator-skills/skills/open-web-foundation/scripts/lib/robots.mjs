// RFC 9309 matching: most specific group, longest rule, allow wins a tie.
export function parseRobots(text) {
  const groups = [];
  const sitemaps = [];
  let cur = null;
  let naming = false;
  for (const line of text.replace(/^\uFEFF/, "").split(/\r\n|\r|\n/)) {
    const m = /^\s*([a-z-]+)\s*:\s*(.*)$/i.exec(line.replace(/#.*$/, ""));
    if (!m) continue;
    const key = m[1].toLowerCase();
    const value = m[2].trim();
    if (key === "sitemap") { sitemaps.push(value); continue; }
    if (key === "user-agent") {
      if (!naming) groups.push((cur = { agents: [], rules: [] }));
      cur.agents.push(value.toLowerCase());
      naming = true;
    } else {
      naming = false;
      if (cur && value && (key === "allow" || key === "disallow")) cur.rules.push({ allow: key === "allow", path: value });
    }
  }
  return { groups, sitemaps };
}

export const namesAgent = (robots, agent) => robots.groups.some((g) => g.agents.includes(agent.toLowerCase()));

export function isAllowed(robots, agent, path) {
  const name = namesAgent(robots, agent) ? agent.toLowerCase() : "*";
  const rules = robots.groups.filter((g) => g.agents.includes(name)).flatMap((g) => g.rules);
  let best = null;
  for (const r of rules) {
    const end = r.path.endsWith("$");
    const body = (end ? r.path.slice(0, -1) : r.path).split("*").map((s) => s.replace(/[.+?^${}()|[\]\\]/g, "\\$&")).join(".*");
    if (!new RegExp(`^${body}${end ? "$" : ""}`).test(path)) continue;
    if (!best || r.path.length > best.path.length || (r.path.length === best.path.length && r.allow)) best = r;
  }
  return best ? best.allow : true;
}
