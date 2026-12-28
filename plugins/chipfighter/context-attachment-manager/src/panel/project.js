// Local project management. No browser storage, history state, or calls to an agent.
import { createPreview } from "./project-preview.js";

const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
history.replaceState(null, "", "/");
const dialog = document.querySelector("dialog");
const form = dialog.querySelector("form");
const scheme = matchMedia("(prefers-color-scheme: dark)");
let zh = navigator.language.startsWith("zh");
let theme = null;
let state, busy = false, page = "library", selected = "", compare = "";
let expiryTimer;
let syncedAt;
let transfer;
let preview = new AbortController();
const t = (cn, en) => zh ? cn : en;
const kinds = ["image", "audio", "video", "pdf", "log"];
const kindName = kind => ({
  image: t("图片", "Images"), audio: t("音频", "Audio"), video: t("视频", "Video"),
  pdf: "PDF", log: t("日志", "Logs"),
})[kind];
const hosts = ["codex", "antigravity", "claude", "sdk"];
const hostName = key => ({
  codex: "Codex", antigravity: "Gemini · Antigravity", claude: "Claude Code",
  sdk: t("自建 Agent · SDK", "Custom agent · SDK"), owner: t("管理员", "Owner"),
})[key];
const date = ms => new Date(ms).toLocaleString(zh ? "zh-CN" : "en", {dateStyle:"medium", timeStyle:"short"});
const version = v => t("第 " + v.version + " 版", "v" + v.version);
let catalog = new Map();
const byId = id => catalog.get(id);
const current = slot => state.decisions.find(d => d.slot === slot);
const reviews = () => state.reviews || [];
const reviewsFor = id => reviews().filter(review => review.id === id);
const draft = r => t("聊天第 " + r.version + " 稿", "Chat draft " + r.version);
const mb = 1024 ** 2;
function size(n) {
  const i = n < 1024 ? 0 : Math.min(3, Math.floor(Math.log2(n) / 10));
  return Number((n / 1024 ** i).toFixed(i ? 2 : 0)) + " " + ["B","KiB","MiB","GiB"][i];
}
function rangeText(v) {
  const r = v.sharing.limit;
  if (!r) return t("完整版本", "Full version");
  if ("page" in r) return t("第 " + r.page + " 页", "Page " + r.page);
  if ("start" in r) return r.start + "–" + r.end + " s";
  return t("第 " + r.firstLine + "–" + r.lastLine + " 行", "Lines " + r.firstLine + "–" + r.lastLine);
}

// Use only fixed SVG geometry. Even project names and filenames are text nodes.
const icons = {
  library:"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  decisions:"M5 3h14v18l-7-4-7 4z M9 9l2 2 4-4",
  access:"M12 2l9 4v5q-1 7-9 11Q4 18 3 11V6z M8 11l3 3 5-5",
  usage:"M6 4h12l4 11v5H2v-5z M2 15h20 M6 18h2",
  folder:"M2 6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z M2 10h20",
  reload:"M20 9a8 8 0 1 0 0 6 M20 3v6h-6",
  dark:"M20 14A9 9 0 0 1 10 3 9 9 0 1 0 20 14Z",
  light:"M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1 1 M18 18l1 1 M5 19l1-1 M18 6l1-1",
  search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6",
  close:"M6 6l12 12 M6 18 18 6",
  plus:"M5 12h14 M12 5v14",
  export:"M4 16v4h16v-4 M12 3v12 M7 10l5 5 5-5",
  compare:"M9 5H3v14h6 M15 5h6v14h-6 M12 2v20",
  image:"M3 4h18v16H3z M3 17l5-5 3 3 4-4 6 6 M10 9a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0",
  audio:"M3 10v4 M7 6v12 M11 3v18 M15 8v8 M19 6v12 M23 10v4",
  video:"M3 4h18v16H3z M9 8l7 4-7 4z",
  pdf:"M5 2h9l5 5v15H5z M14 2v6h5 M8 12h8 M8 16h5",
  log:"M3 4h18v16H3z M6 9l3 3-3 3 M12 15h5",
};
function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  for (const [k,v] of Object.entries({
    viewBox:"0 0 24 24", "aria-hidden":"true", fill:"none", stroke:"currentColor",
    "stroke-width":"1.8", "stroke-linecap":"round", "stroke-linejoin":"round",
  })) svg.setAttribute(k,v);
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", icons[name]);
  svg.append(path);
  return svg;
}
function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children);
  return node;
}
const row = (...children) => el("div", "row", ...children);
const meta = (...children) => el("div", "meta", ...children);
const hint = text => el("p", "hint", text);
const title = text => el("h2", "grow", text);
const empty = (name, label, ...children) => el("div", "empty", icon(name), el("h2", "", label), ...children);
function button(label, run, cls = "", name) {
  const b = el("button", cls, label);
  b.type = "button";
  if (name) b.prepend(icon(name));
  b.onclick = run;
  return b;
}
function labelIcon(b, name, label) {
  b.replaceChildren(icon(name));
  b.title = b.ariaLabel = label;
}
function options(select, label, items, value, change) {
  select.ariaLabel = label;
  select.replaceChildren(...items.map(([id, text]) => new Option(text, id)));
  select.value = value;
  select.onchange = () => change(select.value);
  return select;
}

function message(code) {
  const messages = new Map([
    ["unauthorized", t("面板会话已结束。请重新运行 cam project。", "Session ended. Run cam project again.")],
    ["conflict", t("记录已变化。请刷新并核对最新决定和反馈。", "The record changed. Refresh and check the latest decisions and feedback.")],
    ["quota", t("已达到项目上限。请检查空间、版本或决定数量。", "Check project storage and limits on versions and decisions.")],
    ["unavailable", t("文件或目录不可用，请核对位置和格式。", "File or folder unavailable. Check the location and format.")],
    ["disabled", t("协作已关闭。请刷新后检查项目状态。", "Sharing is off. Refresh to check the project status.")],
    ["unsupported", t("暂不支持此文件或格式。", "This file or format is unsupported.")],
    ["tooLarge", t("文件太大，无法导入。", "The file exceeds the import limit.")],
    ["invalid", t("请检查文件、名称和范围。", "Check the file, name and range.")],
    ["missing", t("找不到这个版本。请刷新。", "Version unavailable. Refresh the panel.")],
    ["offline", t("无法连接本机服务。请检查 cam project 是否仍在运行。", "Cannot connect. Check that cam project is still running.")],
  ]);
  return messages.get(code) || t("操作未完成。请核对设置并刷新后重试。", "Could not complete this action. Review your settings, refresh and try again.");
}
async function api(path, body, signal, headers = {}) {
  if (!token) throw "unauthorized";
  const init = {headers:{...headers, Authorization:"Bearer " + token}, signal,
    credentials:"omit", mode:"same-origin", referrerPolicy:"same-origin", cache:"no-store", redirect:"error"};
  if (body !== undefined) {
    init.method = "POST";
    if (body instanceof File) init.body = body;
    else {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
  }
  const response = await fetch("/api/" + path, init).catch(() => { throw "offline"; });
  if (!response.ok) {
    if (response.status === 401) throw "unauthorized";
    const {code,error} = await response.json().catch(() => ({}));
    if (path === "preview" && code === "unavailable") {
      // Only the renderer's bounded numeric choices are suitable for display.
      const indices = /Available indices: (\d{1,2}(?:, \d{1,2}){0,15})\.$/.exec(error)?.[1];
      if (indices) throw {tracks:indices.split(", ").map(Number).filter(i=>i<16)};
    }
    throw code;
  }
  return path.startsWith("file/") ? response : response.json();
}
function notice(text = "", error = false) {
  $("notice").classList.toggle("error", error);
  $("notice").textContent = text;
}
async function update(action, job) {
  if (busy) return;
  busy = true;
  transfer = job;
  const fromDialog = dialog.open;
  const area = fromDialog ? $("problem") : $("notice");
  const pending = t("处理中…", "Working…");
  if (fromDialog) area.textContent = pending;
  else notice(pending);
  $("reload").disabled = true;
  if (fromDialog) {
    form.inert = !job;
    $("fields").inert = true;
    $("footer").lastElementChild.disabled = true;
    area.classList.add("pending");
  }
  try {
    const next = await action();
    if (fromDialog) dialog.close();
    if (next) syncedAt = new Date();
    if (next && next !== state) {
      state = next;
      catalog = new Map(state.versions.map(v => [v.id, v]));
      render();
    }
    notice(job?.summary || "");
    if (next) showTime(fromDialog);
    if (fromDialog && document.activeElement === document.body) $("pages").querySelector("[aria-current]").focus({preventScroll:true});
  } catch (code) {
    if (code?.name === "AbortError") notice();
    else if (fromDialog) {
      area.textContent = (job?.progress || "") + message(code);
      area.scrollIntoView({block:"nearest"});
    }
    else notice(message(code), true);
  } finally {
    area.classList.remove("pending");
    form.inert = false;
    $("fields").inert = false;
    if (fromDialog) $("footer").lastElementChild.disabled = false;
    transfer = undefined;
    $("reload").disabled = false;
    busy = false;
  }
}
// Manual refresh checks for other agents' changes. No polling keeps an idle
// owner session alive, and unchanged snapshots leave media controls intact.
const refresh = () => update(async () => {
  const next = await api("state");
  if (state && JSON.stringify(next) === JSON.stringify(state)) {
    return state;
  }
  return next;
});
const manage = payload => update(() => api("action", payload));
function showTime(saved = false) {
  const stamp = syncedAt.toLocaleTimeString(zh ? "zh-CN" : "en",{hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false});
  $("synced").textContent = (saved ? t("已保存 ","Saved ") : t("已刷新 ","Refreshed ")) + stamp;
}
function applyTheme() {
  const dark = theme ?? scheme.matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  labelIcon($("theme"), dark ? "light" : "dark", dark ? t("切换到浅色", "Light theme") : t("切换到深色", "Dark theme"));
}
function render() {
  applyTheme();
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = t("CAM 项目素材", "CAM project library");
  labelIcon($("reload"), "reload", t("刷新素材、决定、反馈和申请", "Refresh files, decisions, feedback and access requests"));
  $("reload").append(el("span","",t("刷新","Refresh")));
  labelIcon($("close"), "close", t("关闭", "Close"));
  $("language").textContent = zh ? "EN" : "中文";
  $("language").ariaLabel = zh ? "English" : "简体中文";
  if (!state) return;
  $("heading").hidden = false;
  $("project").textContent = state.name;
  clearTimeout(expiryTimer);
  $("local").replaceChildren(icon("folder"), t("本机项目", "Local project"), " · ",
    state.enabled ? t("协作已开启", "Sharing on") : t("协作已关闭", "Sharing off"));
  const stamp = el("span");
  stamp.id = "synced";
  stamp.setAttribute("role","status");
  $("local").append(stamp);
  showTime();
  const labels = {
    library:t("素材库", "Library"), decisions:reviews().length ? t("项目进度","Progress") : t("当前决定", "Decisions"),
    access:t("访问权限", "Access"), usage:t("存储用量", "Storage"),
  };
  $("pages").ariaLabel = t("项目管理", "Project");
  const pending = state.peers.filter(p => !p.access).length;
  $("pages").replaceChildren(...Object.entries(labels).map(([key, text]) => {
    const b = button(text, () => navigate(key), "", key);
    if (key === "access" && pending) {
      b.append(el("span","pending-count", String(pending)));
      b.ariaLabel = text + t("，" + pending + " 项待批准",", " + pending + " pending");
    }
    if (key === page) b.setAttribute("aria-current", "page");
    $(key).hidden = key !== page;
    return b;
  }));
  $("actions").replaceChildren();
  preview.abort();
  if (page !== "library") $("detail").replaceChildren();
  if (page === "library") library();
  else if (page === "decisions") decisions();
  else if (page === "access") access();
  else usage();
  scheduleExpiry();
}
function scheduleExpiry() {
  const now = Date.now();
  const nearest = Math.min(...state.peers.map(p => p.access?.expires).filter(x => x > now));
  if (!Number.isFinite(nearest)) return;
  function checkExpiry() {
    if (dialog.open || busy) {
      expiryTimer = setTimeout(checkExpiry,1000);
      return;
    }
    // Expired contributions can also remove a review and privatize its image.
    if (nearest <= Date.now() && reviews().length && state.peers.some(p => p.access?.review && p.access.expires === nearest)) {
      // Re-rendering a changed snapshot schedules the next expiry itself.
      const prior = state;
      refresh().then(() => { if (state === prior) scheduleExpiry(); });
      return;
    }
    if (page === "access") {
      $("actions").replaceChildren();
      access();
    }
    if (page === "library" && $("audience") && byId(selected)) $("audience").replaceWith(audience(byId(selected)));
    scheduleExpiry();
  }
  expiryTimer = setTimeout(checkExpiry,Math.min(86400000, Math.max(1,nearest-now+5)));
}
function navigate(target) {
  page = target;
  notice();
  render();
  $("pages").querySelector("[aria-current]").focus();
  window.scrollTo(0, 0);
}

// Keep navigation local to this page. A search for a previous title should
// reveal the matching revision, even when a newer one has another name.
function library() {
  $("library").classList.toggle("new", !state.versions.length);
  $("library").querySelector("aside").hidden = !state.versions.length;
  if (!mac) $("actions").append(button(state.watch ? t("自动收录中","Auto-import on") : t("自动收录","Auto-import"),
    () => {
      navigate("access");
      $("inbox").scrollIntoView({block:"center"});
      const buttons = $("inbox").querySelectorAll("button");
      (buttons[1]?.disabled ? buttons[0] : buttons[1]).focus({preventScroll:true});
    }, state.watch ? "ok" : "", "folder"));
  $("actions").append(button(t("导入素材", "Import"), () => upload(), "primary", "plus"));
  $("search").placeholder = $("search").ariaLabel = reviews().length ? t("查找素材、决定或反馈","Search library and feedback") : t("查找素材或决定", "Search library");
  options($("kind"), t("素材类型", "Media type"),
    [["",t("全部类型","All types")], ...kinds.map(k => [k, kindName(k)])], $("kind").value, filter);
  options($("source"), t("素材来源", "Source"),
    [["",t("全部来源","All sources")], ...["owner",...hosts].map(h => [h, hostName(h)])], $("source").value, filter);
  filter();
}
function filter() {
  if (!busy) notice();
  const list = $("files");
  const q = $("search").value.trim().toLowerCase(), kind = $("kind").value, source = $("source").value;
  const groups = new Map(), choices = new Map();
  for (const d of state.decisions) {
    if (!d.id) continue;
    if (!choices.has(d.id)) choices.set(d.id, []);
    choices.get(d.id).push(d.slot, d.note);
  }
  for (const r of reviews()) {
    if (!choices.has(r.id)) choices.set(r.id, []);
    choices.get(r.id).push(r.subject, draft(r), ...r.items.map(i=>i.text));
  }
  for (const v of [...state.versions].sort((a,b) => b.at - a.at || b.version - a.version)) {
    if (kind && kind !== v.kind) continue;
    if (source && source !== v.source) continue;
    const text = [v.title, v.id, v.asset, version(v), hostName(v.source), ...(choices.get(v.id) || [])];
    if (q && !text.join(" ").toLowerCase().includes(q)) continue;
    if (!groups.has(v.asset)) groups.set(v.asset, []);
    groups.get(v.asset).push(v);
  }
  $("count").textContent = t(groups.size + " 项素材", groups.size + (groups.size === 1 ? " asset" : " assets"));
  const match = byId(selected);
  if (!groups.get(match?.asset)?.includes(match)) {
    selected = groups.values().next().value?.[0].id || "";
    compare = "";
  }
  list.replaceChildren();
  if (!groups.size) {
    if (q || kind || source) list.append(empty("search", t("没有找到素材","No results"),
      button(t("清空筛选","Clear filters"), () => jump(""))));
    else list.append(empty("library", t("还没有素材","No assets yet"), hint(t("可导入图片、音视频、PDF 和日志。","Import images, audio, videos, PDFs or logs."))));
  }
  const assets = [...groups.keys()];
  const pageSize = 100;
  const start = Math.max(0, Math.floor(assets.indexOf(byId(selected)?.asset) / pageSize) * pageSize);
  if (assets.length > pageSize) {
    const move = index => {
      selected = groups.get(assets[index])[0].id;
      compare = "";
      filter();
      list.scrollTop = 0;
      list.firstElementChild.focus();
    };
    const previous = button(t("上一页","Previous"), () => move(start-pageSize));
    const next = button(t("下一页","Next"), () => move(start+pageSize));
    previous.disabled = !start;
    next.disabled = start+pageSize >= assets.length;
    $("count").append(previous, String(start/pageSize+1), next);
  }
  for (const asset of assets.slice(start,start+pageSize)) {
    const versions = groups.get(asset);
    const v = versions[0], count = versions.length;
    const info = el("span", "meta", kindName(v.kind), " · ", t(count + " 个版本", count + (count === 1 ? " version" : " versions")));
    const chosen = versions.filter(i => choices.has(i.id));
    if (chosen.length) {
      const label = chosen.length > 1 ? t(chosen.length + " 版已选定",chosen.length + " chosen")
        : t("已选定第 " + chosen[0].version + " 版","v" + chosen[0].version + " chosen");
      info.append(el("span","ok",label));
    }
    const b = button(el("span", "grow", v.title, info), event => {
      selected = v.id;
      compare = "";
      selectFile();
      if (event.detail && matchMedia("(max-width: 760px)").matches) $("detail").focus();
    }, "file");
    b.dataset.asset = asset;
    b.prepend(el("span", "tile " + v.kind, icon(v.kind)));
    list.append(b);
  }
  selectFile();
}
function jump(id) {
  selected = id;
  compare = "";
  $("search").value = $("kind").value = $("source").value = "";
  navigate("library");
  $("files").querySelector('[aria-pressed="true"]')?.scrollIntoView({block:"nearest"});
  $("detail").focus();
}
function selectFile(focus) {
  const detail = $("detail"), v = byId(selected);
  preview.abort();
  preview = new AbortController();
  detail.replaceChildren();
  if (!v) {
    if (!state.versions.length) {
      const guide = empty("folder", t("把素材放进项目","Add files to your project"),
        hint(t("手动导入的文件只在本机保存副本，选好共享对象后才对获授权的 Agent 可见。",
          "Imported files stay private until you share them with authorized agents.")));
      if (!mac) guide.append(hint(state.watch
        ? t("自动收录已开启。将文件放进 CAM-Inbox 后，刷新查看最新版本。",
          "Auto-import is on. Place files in CAM-Inbox and refresh to check for new versions.")
        : t("想自动保存新版本？开启自动收录，再将文件保存到项目的 CAM-Inbox 文件夹。",
          "To keep new versions automatically, set up auto-import and save files to CAM-Inbox.")));
      guide.append(hint(t("首次建库后请重启已打开的客户端。点「连接 Agent」查看首次授权步骤。",
        "Restart open clients after first setup. Choose Connect agents to approve access.")),
        button(t("连接 Agent","Connect agents"), () => navigate("access"), "", "access"));
      detail.append(guide);
    }
    return;
  }
  for (const file of $("files").querySelectorAll(".file")) file.ariaPressed = String(file.dataset.asset === v.asset);
  const versions = state.versions.filter(i => i.asset === v.asset).sort((a,b) => b.version-a.version);
  const alternatives = [...versions, ...state.versions.filter(i => i.asset !== v.asset && i.kind === v.kind)].filter(i => i.id !== v.id);
  if (!alternatives.some(i => i.id === compare)) compare = "";
  const controls = row(title(v.title));
  if (alternatives.length) {
    const toggle = button(compare ? t("结束对比","End comparison") : t("对比","Compare"), () => {
      compare = compare ? "" : alternatives[0].id;
      selectFile("toggle");
    }, "", "compare");
    toggle.id = "toggle";
    toggle.ariaPressed = String(!!compare);
    controls.append(toggle);
  }
  const save = v.sharing.limit ? (compare ? t("导出 A 完整版","Export full A") : t("导出完整版本","Export full version"))
    : compare ? t("导出 A","Export A") : t("导出","Export");
  controls.append(button(save, () => download(v), "", "export"));
  const views = el("div", compare ? "views split" : "views", pane(v, versions, false));
  if (compare) views.append(pane(byId(compare), alternatives, true));
  const records = reviewsFor(v.id);
  const share = el("div","grow", el("h3","",t("共享范围","Shared with"),
    v.sharing.hosts.length ? el("small",""," · " + rangeText(v)) : ""), audience(v));
  const actions = row(button(t("删除此版本","Delete version"), () => forget(v), "quiet danger"));
  detail.append(controls, views);
  if (compare) detail.append(hint(t("以下操作仅影响 A 版。","Actions below apply to A only.")));
  for (const r of records) {
    const summary = el("div","grow",el("h3","",r.subject + " · " + draft(r)),hint(reviewSummary(r)));
    detail.append(row(summary, button(t("查看选稿和反馈","View feedback"), () => {
      navigate("decisions");
      $("review-" + r.key).focus();
    }, "", "decisions")));
  }
  if (!v.reviewOnly) {
    const choices = state.decisions.filter(d => d.id === v.id);
    const decision = el("div", "grow", el("h3","", records.length ? t("手动决定","Manual decision") : t("当前决定","Current decision")));
    if (choices.length) for (const d of choices) decision.append(hint(d.slot + (d.note ? " · " + d.note : "")));
    else if (!records.length) decision.append(hint(t("此版本尚未选定","This version has not been chosen.")));
    const choose = records.length ? t("另存决定","Save separate decision") : t("选定此版", "Choose version");
    detail.append(row(decision, button(choose, () => decide(v), records.length ? "" : "primary", "decisions")));
    actions.prepend(button(t("添加版本","Add version"), () => upload(v), "quiet", "plus"));
  }
  if (v.reviewOnly && !records.length) detail.append(hint(t("聊天选稿已撤回，此副本仅管理员可见。","Chat selection withdrawn. Only the owner can access this copy.")));
  else detail.append(row(share, button(t("设置共享","Edit sharing"), () => sharing(v), "", "access")));
  detail.append(actions);
  if (focus) $(focus).focus();
}
function pane(v, candidates, second) {
  const picker = options(el("select", "grow"), second ? t("对比版本","Compare with") : t("当前版本","Active version"),
    candidates.map(i => [i.id, version(i) + " · " + i.title]), v.id, id => {
      if (second) compare = id;
      else {
        if (compare === id) compare = selected;
        selected = id;
      }
      selectFile(picker.id);
    });
  picker.id = second ? "second" : "first";
  const head = row(picker);
  if (compare) head.prepend(el("b", "letter", second ? "B" : "A"));
  const info = meta(size(v.bytes), " · ", hostName(v.source), " · ", date(v.at));
  const body = el("div","pane", head, info);
  mountPreview(v, body, preview.signal, compare && byId(second ? selected : compare).sharing.limit);
  return body;
}

function input(type, value = "") {
  const node = el("input");
  node.type = type;
  node.value = value;
  node.required = true;
  return node;
}
const field = (text, control) => el("label", "field grow", text, control);
function check(text, checked) {
  const box = el("input");
  box.type = "checkbox";
  box.checked = checked;
  box.ariaLabel = text;
  return box;
}
function modal(label, fields, submit, run, risky = false) {
  if (busy) return;
  $("dialog-title").textContent = label;
  $("fields").replaceChildren(...fields);
  $("problem").textContent = "";
  const save = button(submit, null, risky ? "danger" : "primary");
  save.type = "submit";
  $("footer").replaceChildren(button(t("取消","Cancel"), cancel, "quiet"), save);
  form.onsubmit = event => {
    event.preventDefault();
    if (!busy) run();
  };
  dialog.showModal();
  dialog.scrollTop = 0;
  if (!risky) $("fields").querySelector("input,select")?.focus();
}
function cancel() {
  if (transfer) transfer.controller.abort();
  else if (!busy) dialog.close();
}
function confirmChange(label, copy, payload) {
  modal(label, [el("p","",copy)], label, () => manage(payload), true);
}

function upload(v) {
  const files = input("file");
  files.multiple = !v;
  files.accept = ".png,.jpg,.jpeg,.gif,.webp,.mp4,.wav,.mp3,.pdf,.log,.txt";
  const fields = [field(v ? v.title : t("选择一个或多个文件","Select one or more files"), files),
    hint(t("支持 PNG、JPEG、WebP、GIF、MP4、WAV、MP3、PDF 和文本日志。新版本仅管理员可见。","PNG, JPEG, WebP, GIF, MP4, WAV, MP3, PDF and text logs. New versions are private."))];
  const completed = new Set();
  let dirty = false;
  async function start() {
    const job = {controller:new AbortController()};
    await update(() => importFiles(job), job);
  }
  async function importFiles(job) {
    const list = [...files.files];
    const signal = job.controller.signal;
    for (const [i, file] of list.entries()) {
      if (completed.has(file)) continue;
      const index = (i+1) + " / " + list.length;
      job.progress = index + " · " + file.name + " · ";
      $("problem").textContent = t("正在导入 ","Importing ") + index;
      const headers = {"Content-Type":"application/octet-stream", "X-CAM-Name":encodeURIComponent(file.name)};
      if (v) headers["X-CAM-Asset"] = encodeURIComponent(v.asset);
      try {
        dirty = true;
        const result = await api("upload", file, signal, headers);
        completed.add(file);
        selected = result.id;
        if (v && byId(result.id)) job.summary = t("文件内容未变化，沿用已有版本。","File unchanged. Kept the existing version.");
      } catch (error) {
        if (!signal.aborted) throw error;
        job.summary = t("导入已停止，已保存的版本会保留。","Import stopped. Already saved versions were kept.");
        break;
      }
    }
    $("search").value = $("kind").value = $("source").value = compare = "";
    const next = await api("state");
    dirty = false;
    return next;
  }
  modal(v ? t("添加版本","Add version") : t("导入素材","Import assets"), fields, t("导入","Import"), start);
  dialog.addEventListener("close", () => { if (dirty) refresh(); }, {once:true});
}
async function download(v) {
  // Force a known extension even if the display title has a different suffix.
  const ext = {"image/jpeg":"jpg","audio/mpeg":"mp3","text/plain":"txt"}[v.mime] || v.mime.split("/")[1];
  const name = v.title.replace(/[<>:"/\\|?*]/g,"_").replace(/\.(png|jpe?g|gif|webp|mp4|wav|mp3|pdf|log|txt)$/i, "") + "." + ext;
  await update(async () => {
    const handle = window.showSaveFilePicker && await window.showSaveFilePicker({suggestedName:name});
    const response = await api("file/" + encodeURIComponent(v.id));
    if (handle) await response.body.pipeTo(await handle.createWritable());
    else {
      const a = el("a");
      a.download = name;
      a.href = URL.createObjectURL(await response.blob());
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    }
  });
}
function forget(v) {
  const choices = state.decisions.filter(d => d.id === v.id);
  if (choices.length) {
    modal(t("此版本有当前决定","Version in use"), [
      hint(t("请先改选或取消以下决定。","Change or clear these decisions first.")), ...choices.map(d => el("b","", d.slot)),
    ], t("查看决定","View decisions"), () => { dialog.close(); navigate("decisions"); });
    return;
  }
  const feedback = reviewsFor(v.id).length ? t(" 同时撤回此版的选稿和反馈。"," This also withdraws the selection and feedback for this version.") : "";
  confirmChange(t("删除此版本","Delete version"),
    v.title + " · " + version(v) + " · " + t("永久删除本机保存的版本。原文件和已发送的内容不受影响。","Permanently delete this saved version. Source files and previously sent content are unaffected.") + feedback,
    {op:"forget",id:v.id});
}

function sharing(v) {
  const boxes = hosts.map(h => check(hostName(h), v.sharing.hosts.includes(h)));
  const fields = [el("b","", v.title + " · " + version(v)),
    hint(t("所选端中拥有相应权限的身份可以查阅此版本。内容可能发送到对方的模型服务，已发送的内容无法收回。",
      "Authorized identities on the selected clients may access this version. Their model providers may receive it. Already sent content cannot be recalled.")),
    el("div","boxes", ...boxes.map(b => el("label","row",b,b.ariaLabel)))];
  if (reviewsFor(v.id).length) fields.push(hint(v.reviewOnly
    ? t("此图和反馈仅对获准接续选稿且能读取图片的身份可见。","Only identities with access to both chat reviews and images can see this image and its feedback.")
    : t("只有获准接续选稿且能读取此图的身份可见关联反馈。","Only identities with access to chat reviews and this image can see its feedback.")));
  if (v.kind === "audio" || v.kind === "video") fields.push(hint(claudeAudio()));
  const limit = v.sharing.limit;
  const limited = check(t("限制可读范围","Restrict content"), !!limit);
  const slice = {};
  if (v.kind !== "image") {
    if (v.kind === "pdf") slice.page = [t("页码","Page"),1];
    else if (v.kind === "log") {
      slice.firstLine = [t("起始行","First line"),1];
      slice.lastLine = [t("结束行","Last line"),1];
    } else {
      slice.start = [t("起点（秒）","Start (s)"),0];
      slice.end = [t("终点（秒，不含）","End (s, exclusive)"),0.001];
    }
    const controls = row();
    for (const [key, [name,min]] of Object.entries(slice)) {
      const control = input("number", limit?.[key] ?? min);
      control.min = min;
      if (key === "start" || key === "end") control.step = ".001";
      slice[key] = control;
      controls.append(field(name,control));
    }
    limited.onchange = () => {
      controls.hidden = !limited.checked;
      for (const c of Object.values(slice)) c.disabled = !limited.checked;
    };
    limited.onchange();
    fields.push(el("label","row",limited,limited.ariaLabel), controls);
  }
  modal(t("设置共享","Edit sharing"), fields, t("保存","Save"), () => {
    const sharing = {hosts:hosts.filter((_,i) => boxes[i].checked)};
    if (limited.checked) sharing.limit = Object.fromEntries(Object.entries(slice).map(([k,c]) => [k,c.valueAsNumber]));
    manage({op:"share", id:v.id, sharing});
  });
}

function decide(v) {
  const slot = input("text");
  let editedNote = false;
  slot.maxLength = 60;
  slot.placeholder = t("如「首页主图」", "e.g. Home page banner");
  const slots = el("datalist");
  slots.id = "slots";
  slots.append(...state.decisions.map(d => new Option(d.slot, d.slot)));
  slot.setAttribute("list","slots");
  slot.value = state.decisions.find(d => d.id === v.id)?.slot || v.title.slice(0,60);
  const note = input("text");
  note.required = false;
  note.maxLength = 240;
  note.oninput = () => { editedNote = true; };
  const prior = hint("");
  slot.oninput = () => {
    const old = current(slot.value.trim().normalize("NFC"));
    const priorVersion = old?.id && byId(old.id);
    prior.textContent = priorVersion ? t("将替换 ","Replaces ") + priorVersion.title + " · " + version(priorVersion)
      : t("输入已有名称可改选，使用新名称可另存决定。","Use an existing name to change a decision, or enter a new name.");
    if (!editedNote) note.value = old?.note || "";
  };
  slot.oninput();
  modal(t("选定此版","Choose version"), [
    el("b","",v.title + " · " + version(v)), field(t("决定名称","Decision name"),slot), slots, prior,
    field(t("备注（可选）","Note (optional)"),note),
    hint(t("获准查看此版的 Agent 可读名称和备注。","Agents with listing access to this version can read the name and note.")),
  ], t("确认选定","Confirm choice"), () => {
    const key = slot.value.trim().normalize("NFC");
    manage({op:"decide", slot:key, id:v.id, base:current(key)?.revision ?? 0, note:note.value.trim()});
  });
}
function reviewSummary(r) {
  const count = status => r.items.filter(i => i.status === status).length;
  const open = count("open"), verify = count("verify");
  if (!r.items.length) return t("已选定 · 暂无反馈","Selected · No feedback yet");
  if (!open && !verify) return t("没有待处理的反馈","No outstanding feedback");
  return [open && t(open + " 项待处理",open + " open"), verify && t(verify + " 项待核对",verify + " to verify")].filter(Boolean).join(" · ");
}
function reviewCard(r) {
  const v = byId(r.id);
  const open = button(t("查看此稿","View draft"), () => jump(r.id), "", "image");
  open.disabled = !v;
  const clear = t("撤回选稿和反馈","Withdraw selection and feedback");
  const withdraw = button(clear, () => {
    const effect = v?.reviewOnly
      ? t("自动保存的图片将仅管理员可见。","Only the owner will retain access to the automatically saved image.")
      : t("此图原有的共享设置保持不变。","Existing sharing settings for the image will stay in place.");
    confirmChange(clear, r.subject + " · " + draft(r) + " · " + effect +
      t(" 项目中将不再显示这条选稿及全部反馈，已发送的内容无法收回。"," This removes the project selection and all its feedback. Already sent content cannot be recalled."),
      {op:"clearReview", key:r.key, base:r.revision});
  }, "quiet danger");
  const card = el("div","card review",
    row(title(r.subject),open), meta(el("b","ok",t("已选定","Selected")), draft(r), " · ", hostName(r.by), " · ", date(r.at)),
    el("h3","",reviewSummary(r)));
  card.id = "review-" + r.key;
  card.tabIndex = -1;
  const statuses = {open:t("待处理","Open"), verify:t("待核对","To verify"), done:t("已完成","Done"), dropped:t("已取消","Canceled")};
  const pending = el("ul","feedback"), closed = el("ul","feedback");
  for (const item of r.items) {
    const list = item.status === "done" || item.status === "dropped" ? closed : pending;
    list.append(el("li","",el("span",item.status,statuses[item.status]),el("b","","#" + item.number),el("span","",item.text)));
  }
  if (pending.childElementCount) card.append(pending);
  if (closed.childElementCount) card.append(el("details","",el("summary","",
    t("已完成和已取消","Done and canceled") + " (" + closed.childElementCount + ")"),closed));
  card.append(row(el("small","grow",v ? v.title + " · " + t("素材库","Library ") + version(v) : t("版本不可用","Version unavailable")), withdraw));
  return card;
}
function decisions() {
  const list = $("decisions");
  list.replaceChildren();
  if (reviews().length) {
    list.append(title(t("聊天选稿和反馈","Chat selections and feedback")));
    for (const r of [...reviews()].sort((a,b) => b.at - a.at)) list.append(reviewCard(r));
    if (state.decisions.some(d => d.id)) list.append(title(t("其他决定","Other decisions")));
  }
  for (const d of state.decisions) {
    if (!d.id) continue;
    const v = byId(d.id);
    const open = button(v ? v.title + " · " + version(v) : t("版本不可用","Version unavailable"), () => jump(d.id));
    open.disabled = !v;
    const clear = button(t("取消决定","Clear choice"), () => confirmChange(t("取消决定","Clear choice"), d.slot,
      {op:"decide", slot:d.slot, id:"", base:d.revision}), "quiet danger");
    list.append(el("div","card",row(title(d.slot), clear), el("p","",d.note),
      meta(hostName(d.by), " · ", date(d.at)), open));
  }
  if (!list.children.length) list.append(empty("decisions", t("还没有当前决定","No current decisions"),
    button(t("去素材库选定版本","Choose a version in the library"), () => navigate("library"))));
  if (state.history.length) {
    const history = el("details", "card", el("summary","",t("决定历史","Decision history")));
    for (const d of state.history) {
      const v = byId(d.id);
      const choice = v ? v.title + " · " + version(v) : d.id ? t("已删除","Deleted") : t("已取消","Cleared");
      history.append(row(el("b","",d.slot),choice,meta(hostName(d.by)," · ",date(d.at)),hint(d.note)));
    }
    list.append(history);
  }
}

const mac = /mac/i.test(navigator.userAgentData?.platform || navigator.platform);
const claudeAudio = () => t("Claude Code 会把 WAV 存为本机附件，引用本身不含原声。",
  "Claude Code saves WAV clips as local attachments. The reference alone contains no audio.");
function capabilities(host) {
  return ({
    codex:t("在 Code Mode 中查看图片、视频画面和音频片段。","Code Mode can return images, video frames and audio clips."),
    antigravity:t("在同一项目的 Gemini 主会话中按需查阅。","Request media in the main Gemini session for this project."),
    claude:claudeAudio(),
    sdk:t("调用 list() 申请接入。未设范围限制的版本可按读取权限导出原件。","Call list() to request access. Read access allows original exports for unrestricted versions."),
  })[host];
}
// A client in a version's sharing policy may have no active, entitled
// identity. Match both levels, including the per-media catalog permission.
function permission(peer, v) {
  const rights = peer.access;
  if (!state.enabled || !rights || rights.expires <= Date.now() || !rights.list.includes(v.kind) ||
      !v.sharing.hosts.includes(peer.host) ||
      v.reviewOnly && (!rights.review || !rights.read.includes("image"))) return 0;
  return rights.read.includes(v.kind) ? 2 : 1;
}
function audience(v) {
  const box = el("div","audience");
  box.id = "audience";
  if (!v.sharing.hosts.length) box.append(t("仅管理员可见","Owner only"));
  for (const host of v.sharing.hosts) {
    const rights = state.peers.filter(p => p.host === host).map(p => permission(p,v));
    const read = rights.filter(level => level === 2).length, list = rights.filter(level => level === 1).length;
    const status = [];
    if (read) status.push(t(read + " 个身份可读", read + " can read"));
    if (list) status.push(t(list + " 个仅目录",list + " list only"));
    if (!status.length) status.push(t("暂无授权","No access"));
    box.append(el("span",read ? "ok" : "",hostName(host) + " · " + status.join(" / ")));
  }
  return box;
}
function visibleVersions(peer) {
  const visible = state.versions.filter(v => permission(peer,v));
  const readable = visible.filter(v => permission(peer,v) === 2).length;
  const summary = t("可读 " + readable + " 版 · 仅目录 " + (visible.length-readable) + " 版",
    readable + " readable · " + (visible.length-readable) + " list only");
  if (!visible.length) return hint(t("尚无符合授权的共享版本。","No shared versions match this grant."));
  const versions = el("div","versions");
  const details = el("details","",el("summary","",summary),versions);
  let count = 0;
  function more() {
    const chunk = visible.slice(count,count+40);
    versions.querySelector(".more")?.remove();
    for (const v of chunk) {
      const label = permission(peer,v) === 2 ? rangeText(v) : t("仅目录","List only");
      const b = button(el("span","", v.title + " · " + version(v)),() => jump(v.id),"quiet");
      b.append(el("small","",label));
      versions.append(b);
    }
    count += chunk.length;
    if (count < visible.length) versions.append(button(t("显示更多","Show more"),more,"more"));
  }
  details.ontoggle = () => { if (details.open && !count) more(); };
  return details;
}
const watchOff = () => t("自动收录会停止，收录设置会清除。保留已收录的版本。",
  "Auto-import will stop and its settings will be cleared. Imported versions stay in the library.");
function editWatch() {
  const current = state.watch;
  function group(title, keys, name, selected) {
    const inputs = keys.map(k => check(name(k), selected?.includes(k) || false));
    const group = el("fieldset","",el("legend","",title),
      el("div","boxes",...inputs.map(b => el("label","row",b,b.ariaLabel))));
    return {group, checked:() => keys.filter((_,i)=>inputs[i].checked)};
  }
  const files = group(t("收录哪些类型","File types"),kinds,kindName,current?.kinds);
  const clients = group(t("共享给哪些端","Share with"),hosts,hostName,current?.hosts);
  files.group.onchange = clients.group.onchange = () => {
    if (files.checked().length && clients.checked().length) $("problem").textContent = "";
  };
  modal(t("自动收录","Auto-import"),[
    el("p","",t("只收录 CAM-Inbox 第一层已有和以后保存的文件。文件写入稳定后收录，同名文件内容变化会新增版本。",
      "Import existing and future files directly inside CAM-Inbox once writes settle. Changes create new versions. Subfolders are skipped.")),
    files.group, clients.group,
    hint(t("接收端仍需相应访问权限。获准的 Agent 可查阅收录的版本，内容可能发送给模型服务。请先检查文件夹中的内容。",
      "Recipients still need access. Authorized agents may send content to model providers. Check the folder before enabling auto-import.")),
  ],current ? t("保存设置","Save changes") : t("开启自动收录","Enable auto-import"),() => {
    const settings = {kinds:files.checked(),hosts:clients.checked()};
    if (!settings.kinds.length || !settings.hosts.length) {
      $("problem").textContent = t("请至少选择一种素材类型和一个接收端。","Select at least one file type and one client.");
      return;
    }
    manage({op:"watch",settings});
  });
}
function inboxCard() {
  const {inbox,watch} = state;
  const toggle = inbox ? t("关闭收件箱","Disable inbox") : t("启用收件箱","Enable inbox");
  const explain = mac ? t("收件箱和自动收录仅支持 Windows 和 Linux。在 macOS 上，请从素材库手动导入。",
    "The inbox and auto-import are available on Windows and Linux only. On macOS, import files from the library.")
    : inbox ? t("获准的 Agent 可从本项目的 CAM-Inbox 文件夹发布文件。",
      "Agents with publishing access can publish files from this project's CAM-Inbox folder.")
    : t("确认后，CAM 会在项目根目录创建或复用 CAM-Inbox 文件夹。获准的 Agent 可从中发布文件。自动收录需单独开启。",
      "After confirmation, CAM creates or reuses CAM-Inbox at the project root. Authorized agents can publish files from it. Auto-import is separate.");
  const closeText = t("停止从 CAM-Inbox 发布，不影响已发布版本。","Stop publishing from CAM-Inbox. Existing versions remain available.");
  const toggleButton = button(toggle, () => {
    if (inbox) confirmChange(toggle, closeText + (watch ? " " + watchOff() : ""),{op:"inbox",enabled:false});
    else modal(toggle,[el("p","",explain),hint(t("已有文件会保留在原处。请先检查文件夹内容。",
      "Existing files stay in place. Review the folder contents first."))],toggle,
      () => manage({op:"inbox",enabled:true,create:true}));
  });
  toggleButton.hidden = mac && !inbox;
  const card = el("div","card",row(title(t("项目收件箱","Project inbox")),toggleButton),hint(explain));
  card.id = "inbox";
  if (mac) return card;
  const details = el("div","grow",el("h3","",t("自动收录","Auto-import"),
    el("span",watch ? "ok" : "hint",watch ? t(" · 已开启"," · On") : t(" · 已关闭"," · Off"))));
  const options = row(details);
  if (watch) {
    details.append(hint(watch.kinds.map(kindName).join(" · ")),hint(watch.hosts.map(hostName).join(" · ")));
    options.append(button(t("编辑设置","Edit settings"), editWatch),
      button(t("停止收录","Stop importing"), () => confirmChange(t("停止收录","Stop importing"),
        watchOff(),{op:"watch",settings:null}),"danger"));
  } else {
    const open = button(t("设置自动收录","Set up auto-import"),editWatch);
    open.disabled = !state.enabled || !inbox;
    details.append(hint(!state.enabled ? t("请先开启项目协作。","Turn on project sharing first.")
      : !inbox ? t("启用收件箱后，选择要收录的文件类型和接收端。","Enable the inbox to choose file types and clients.")
      : t("收录已有和新保存的文件，同名更新会保留版本。","Import existing files and keep new versions when files change.")));
    options.append(open);
  }
  card.append(options,hint(t("持续收录请保持 CAM 引擎运行。仅用终端面板时，面板空闲 30 分钟后停止收录。下次启动会检查现有文件，两次检查之间被覆盖的版本可能丢失。",
    "Keep the CAM engine running for continuous import. If only the terminal panel is open, collection stops after 30 idle minutes. The next launch picks up current files. Overwritten changes between checks can be missed.")));
  return card;
}
function access() {
  const enabled = state.enabled;
  const action = enabled ? t("关闭协作并撤销全部授权","Turn off sharing and revoke all access") : t("开启协作","Turn on sharing");
  $("actions").append(button(action, () => confirmChange(action, enabled
    ? t("所有 Agent 都将失去访问权限。再次开启协作后，需要重新授权。原件和已发送内容不受影响。","All agents lose access. If you turn sharing on again, you must grant access again. Source files and previously sent content are unaffected.") +
      (reviews().length ? t(" 所有聊天选稿和反馈都将撤回。"," All chat selections and feedback will be withdrawn.") : "") + (state.watch ? " " + watchOff() : "")
    : t("允许本机 Agent 申请访问。仍需指定身份、权限和可见的素材版本。","Local agents can request access. Grant an identity permission and choose which versions to share."),
    {op:"enable",enabled:!enabled}), enabled ? "danger" : "primary"));
  const intro = el("div", "card", row(title(t("连接 Agent","Connect agents")), button(t("刷新申请","Check requests"), refresh, "", "reload")),
    el("p", "", t("首次建库后请重启已打开的客户端。在同一项目里，让 Agent 调用 ",
      "After first setup, restart open clients. In this project, ask each agent to call "),
      el("code","","cam_project_list"), t(" 并显示指纹。点「刷新申请」，核对指纹后授权。日常使用可关闭面板。",
      " and show its fingerprint. Check requests and verify each fingerprint before granting access. You can close the panel afterward.")));
  const list = el("div","clients");
  for (const host of hosts) {
    const card = el("div","card",title(hostName(host)),hint(capabilities(host)));
    const peers = state.peers.filter(p => p.host === host);
    if (!peers.length) card.append(hint(t("尚未收到接入申请","No access requests yet")));
    for (const p of peers) {
      const a = p.access;
      const active = enabled && a && a.expires > Date.now();
      const status = !a ? t("待批准","Pending") : active ? t("已授权","Active") : t("已失效","Expired");
      const edit = button(active ? t("编辑权限","Edit access") : t("授权","Grant access"), () => grant(p));
      edit.disabled = !enabled;
      const actions = row(edit);
      if (a) actions.append(button(t("撤销","Revoke"), () => confirmChange(t("撤销授权","Revoke access"),
        hostName(host) + " · " + p.fingerprint + " · " + t("撤销后不能取回已发送的内容。","Previously sent content cannot be recalled.") +
          (a.review && a.decide ? " " + withdrawalNotice() : ""),
        {op:"access", key:p.key, access:null}),"quiet danger"));
      const info = el("div","peer",row(el("code","grow",p.fingerprint),el("b",active ? "ok" : "",status)),
        meta(a ? t("到期时间","Expires") : t("申请时间","Requested"), " · ", date(a?.expires ?? p.requested)));
      info.append(actions);
      if (active) {
        info.append(visibleVersions(p));
        const permissions = [a.decide ? t("可改选","Can decide") : t("不可改选","Cannot decide")];
        if (a.review) permissions.push(reviewMode(a.decide,a.publish.includes("image")));
        if (a.publish.length) {
          if (!state.inbox || mac) permissions.push(t("收件箱发布已关闭","Inbox publishing off"));
          else {
            if (p.publishable.length) permissions.push(t("可发布 ","Publish ") + p.publishable.map(kindName).join(" / "));
            if (p.publishable.length < a.publish.length) permissions.push(
              t("收件箱不允许发布未选作接收端的类型","Inbox publishing excludes auto-import types that omit this client"));
          }
        }
        info.append(hint(permissions.join(" · ")));
      }
      card.append(info);
    }
    list.append(card);
  }
  $("access").replaceChildren(intro,list,inboxCard());
}
const withdrawalNotice = () => t("该身份参与写入的选稿和反馈将一并撤回。","This also withdraws selections and feedback this identity helped write.");
function reviewMode(write,publish) {
  if (!write) return t("仅接收选稿和反馈","Receive selections and feedback only");
  return publish ? t("接收和更新选稿、反馈，自动发布选中原图","Receive and update reviews and auto-publish selected originals")
    : t("接收和更新已有共享图片的选稿与反馈","Receive and update reviews of existing shared images");
}
function grant(peer) {
  const a = peer.access;
  const table = el("table");
  const columns = ["list","read","publish"];
  table.append(el("thead","", el("tr","", ...[t("类型","Type"),t("查目录","List"),t("读内容","Read"),t("发布","Publish")].map(s=>el("th","",s)))));
  const rows = el("tbody");
  const permissions = {};
  for (const kind of kinds) {
    const boxes = columns.map((key,i) => {
      const b = check(kindName(kind) + " · " + table.rows[0].cells[i+1].textContent, a?.[key].includes(kind) || false);
      b.disabled = mac && key === "publish" && kind !== "image";
      b.onchange = () => {
        for (const [j, box] of boxes.entries()) {
          if (b.checked && j < i) box.checked = true;
          if (!b.checked && j > i) box.checked = false;
        }
        if (kind === "image") syncReview();
      };
      return b;
    });
    permissions[kind] = boxes;
    rows.append(el("tr","",el("th","",kindName(kind)),...boxes.map(b => el("td","",el("label","",b)))));
  }
  table.append(rows);
  const decide = check(t("允许改选决定","Allow changing decisions"), a?.decide || false);
  const renewing = a?.review === true && a.expires > Date.now();
  const review = check(t("自动接续选稿和反馈","Carry selections and feedback across chats"), renewing);
  review.id = "review-access";
  const mode = el("b","ok"), revoke = hint("");
  const effect = hint(t("此项目的获准身份可自动接收选稿、反馈原文和进度，内容可能发给模型服务。勾选「允许改选决定」可写入，再勾选图片「发布」可自动共享选中原图，无需收件箱。",
    "Approved recipients can receive selections, exact feedback and progress automatically. Model providers may receive this content. Allow decision changes to write updates. Add image publishing to share selected originals without the inbox."));
  const terms = el("div","review-access",el("label","row",review,review.ariaLabel),
    hint(t("需读取图片。请逐个授权接收身份。旧版插件看不到自动共享的原图和反馈。","Requires image read access. Approve each recipient separately. Older plugins cannot retrieve automatically shared originals or feedback.")),
    mode, effect, revoke);
  terms.setAttribute("aria-live","polite");
  function syncReview() {
    const [,read,publish] = permissions.image;
    review.disabled = !read.checked;
    if (review.disabled) review.checked = false;
    if (mac) publish.disabled = !publish.checked && !(review.checked && decide.checked);
    mode.hidden = effect.hidden = !review.checked;
    mode.textContent = reviewMode(decide.checked,publish.checked);
    revoke.hidden = !(renewing && a.decide && (!review.checked || !decide.checked || a.publish.includes("image") && !publish.checked));
    revoke.textContent = !review.checked || !decide.checked ? withdrawalNotice()
      : t("该身份自动发布原图的选稿和反馈将撤回。","Reviews with originals auto-published by this identity will be withdrawn.");
  }
  review.onchange = decide.onchange = syncReview;
  syncReview();
  const expiry = input("datetime-local");
  const now = Date.now(), day = 86400000;
  const local = ms => new Date(ms - new Date(ms).getTimezoneOffset()*60000).toISOString().slice(0,16);
  expiry.min = local(now);
  expiry.max = local(now + 365*day);
  expiry.value = local(a?.expires > now ? a.expires : now + 7*day);
  modal(t("访问权限","Access permissions"), [
    row(el("b","",hostName(peer.host)),el("code","",peer.fingerprint)),
    hint(t("查目录会显示共享版本的名称与决定。读内容可能将素材发给模型服务。手动发布需要启用收件箱。","Listing reveals shared names and decisions. Reading may send content to model providers. Manual publishing requires the inbox.")),
    hint(capabilities(peer.host)),
    table, el("label","row",decide,decide.ariaLabel), terms,
    field(t("到期时间（本地时间，最长 365 天）","Expires (local time, up to 365 days)"),expiry),
  ], t("保存授权","Save access"), () => {
    const rights = {decide:decide.checked, expires:new Date(expiry.value).getTime()};
    if (review.checked && !review.disabled) rights.review = true;
    columns.forEach((key,i) => { rights[key] = kinds.filter(kind => permissions[kind][i].checked); });
    manage({op:"access",key:peer.key,access:rights});
  });
}

function usage() {
  const limit = input("number", state.quota / mb);
  limit.min = 64;
  limit.max = 256*1024;
  const edit = () => modal(t("调整存储上限","Storage limit"), [
    field(t("存储上限（MiB）","Storage limit (MiB)"), limit), hint("64 MiB – 256 GiB"),
  ], t("保存","Save"), () => manage({op:"quota", bytes:limit.valueAsNumber * mb}));
  const bar = el("progress");
  bar.max = state.quota;
  bar.value = state.used;
  bar.ariaLabel = t("已用空间","Storage used");
  const summary = el("div","card",row(title(size(state.used) + " / " + size(state.quota)),button(t("调整上限","Change limit"),edit)),bar);
  for (const k of kinds) {
    const versions = state.versions.filter(v=>v.kind===k);
    summary.append(row(el("span","tile "+k,icon(k)),el("b","grow",kindName(k)),
      meta(t(versions.length + " 个版本",versions.length + (versions.length === 1 ? " version" : " versions"))," · ",size(versions.reduce((n,v)=>n+v.bytes,0)))));
  }
  summary.append(hint(t("分类按每个版本的大小合计。相同内容可能复用存储。","Category totals count each version. Identical content may share storage.")));
  const cleanup = t("清理未引用的副本","Clean up unused copies");
  const explain = t("回收删除或导入中断后遗留的副本。保留素材库中的所有版本和原始文件。","Remove leftovers from deletions or interrupted imports. All listed versions and original files remain intact.");
  $("usage").replaceChildren(summary,el("div","card",row(title(t("空间清理","Free up space")),
    button(cleanup,() => confirmChange(cleanup,explain,{op:"gc"}))),hint(explain)));
}

const mountPreview = createPreview({api, t, el, row, meta, hint, button, options, field, input, rangeText, size, claudeAudio});
$("language").onclick = () => {
  zh = !zh;
  notice();
  render();
  if (!state) refresh();
};
$("theme").onclick = () => { theme = !(theme ?? scheme.matches); applyTheme(); };
scheme.addEventListener("change",applyTheme);
$("reload").onclick = refresh;
$("close").onclick = cancel;
dialog.oncancel = e => { if (busy) { e.preventDefault(); cancel(); } };
dialog.onclose = () => {
  if (!dialog.open) {
    form.onsubmit = null;
    $("fields").replaceChildren();
  }
};
$("find").prepend(icon("search"));
$("search").oninput = filter;
document.addEventListener("keydown", e => {
  if (dialog.open || !state || page !== "library" || e.altKey || e.metaKey || e.ctrlKey || e.target.matches("input, select, textarea")) return;
  if (e.key === "/") {
    e.preventDefault();
    $("search").focus();
  }
  if (e.target.matches(".file") && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
    e.preventDefault();
    const next = e.key === "ArrowUp" ? e.target.previousElementSibling : e.target.nextElementSibling;
    next?.focus();
    next?.click();
  }
});
window.addEventListener("pagehide", () => preview.abort());
render();
refresh();
