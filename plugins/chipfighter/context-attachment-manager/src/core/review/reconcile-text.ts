import { aspects, performed } from "./parse-tasks.ts";
import { norm } from "./parse-text.ts";
import type { ReviewItem } from "./types.ts";

// Matching keys only. Never translate or summarize a stored request.
const aliases = new Map([
  ["按钮", "button"], ["标题", "title"], ["字", "text"], ["文字", "text"], ["文案", "copy"],
  ["字体", "font"], ["边距", "margin"], ["间距", "spacing"], ["图标", "icon"], ["标志", "logo"],
  ["边框", "border"], ["阴影", "shadow"], ["颜色", "color"], ["colour", "color"], ["背景", "background"],
  ["插画", "illustration"], ["头像", "avatar"], ["标签", "label"], ["邮票", "stamp"], ["箭头", "arrow"],
  ["日期", "date"], ["水印", "watermark"], ["对比度", "contrast"], ["布局", "layout"],
  ["副标题", "subtitle"], ["小标题", "subheading"], ["进度条", "progress bar"],
  ["电话", "phone number"], ["电话号码", "phone number"], ["二维码", "qr code"],
  ["地址", "address"], ["价格", "price"],
]);

export function keys(text: string) {
  return aspects(text).map(word => {
    const singular = word.replace(/^addresses$/, "address").replace(/(?<!s)s$/, "");
    return aliases.get(singular) ?? singular;
  });
}

// "Keep the logo" can cancel a request to remove it. Neither this nor
// "the logo is gone" says anything conclusive about a resize or recolor.
function removal(item: ReviewItem) {
  const source = norm(item.text);
  return /删|去掉|去除|移除|拿掉|\b(?:remove|delete|erase|drop|lose)\b/.test(source) &&
    !/不|别|保留|\b(?:never|don't|not|keep)\b/.test(source);
}

// A named component alone cannot prove that the requested operation was
// performed. Only compare explicit actions. "It looks good" needs no verb.
const operations = [
  /移除|删掉?|去掉|去除|拿掉|\b(?:remove[ds]?|delete[ds]?|erase[ds]?|took .+ off)\b/,
  /放大|调大|改大|\b(?:enlarge[ds]?|bigger|larger)\b/,
  /缩小|调小|改小|\b(?:shrink|shrunk|smaller)\b/,
  /调亮|提亮|\b(?:brighten(?:ed)?|lighten(?:ed)?|lighter|brighter)\b/,
  /调暗|压暗|\b(?:darken(?:ed)?|darker)\b/,
  /挪|[上下左右]移|移动|\b(?:move[ds]?|nudge[ds]?|shift(?:ed)?)\b/,
];

function operation(text: string) {
  const s = norm(text);
  const matches = operations.filter(re => re.test(s));
  return matches.length === 1 ? matches[0] : undefined;
}

export function conflictingAction(item: ReviewItem, report: string) {
  const requested = operation(item.text);
  const actual = operation(report);
  return !!requested && !!actual && actual !== requested;
}

// For free-form image subjects outside the aspect vocabulary, accept an
// actual noun phrase occurring in the request. A completion verb or a count
// on its own is never a match.
function names(part: string, original: string): boolean {
  const phrase = norm(part);
  const source = norm(original);
  const subject = phrase
    .replace(/^(?:我|已经?|把|处理了|改好了|撤回|撤销|取消|放弃)+/u, "")
    .replace(/(?:[这那][一二三四五六七八九十\d]*[项处条点]|[都也还已]|还是|没|不用|通过|算了|没问题|改好|补好|好了|完成|处理|解决|确认).*$/u, "")
    .replace(performed, "").trimStart()
    .replace(/^(?:(?:but|and|(?:i|we)(?:'ve)?|the|a|an|have|has|fixed|updated|removed|changed|addressed|drop|forget|cancel|reopen|please|keep|took|still (?:need|want)) )+/, "")
    .replace(/ (?:is|are|was|were|has been|have been|still|needs?|looks?|myself|done|fixed|approved|resolved|to be|off$)\b.*$/, "")
    .replace(/ (?:change|request|issue|feedback|item)$/, "")
    .trim();
  const words = new Set(source.split(/\W+/));
  const wanted = keys(phrase);
  if (wanted.length) {
    const present = keys(source);
    if (!wanted.every(word => present.includes(word))) return false;
    // The same component name can occur in different tasks. A qualified
    // confirmation ("the save button") cannot approve the cancel button.
    for (const qualifier of phrase.match(/(?:主|副)标题|(?:登录|取消|保存|提交|确认|返回|删除)按钮|\d+(?:\.\d+)?(?:px|pt|%)/g) ?? []) {
      if (!source.includes(qualifier)) return false;
    }
    if (/^[a-z -]+$/.test(subject)) {
      return subject.split(/\s+/).every(word => keys(word).length || words.has(word) ||
        wanted.some(key => key.split(" ").includes(word)));
    }
    return true;
  }
  if (!subject || /^(?:it|this|that|all|both|everything|[一二三四五六七八九十\d]+[处个项条]?)$/.test(subject)) return false;
  if (/\p{Script=Han}/u.test(subject)) return source.includes(subject);
  return subject.split(/\s+/).every(word => words.has(word));
}

export function named(items: ReviewItem[], text: string): ReviewItem[] | null {
  if (/^(?:please )?keep\b|\b(?:is|are) (?:now )?gone$|\btook .+ off$/.test(norm(text))) items = items.filter(removal);
  const exact = items.filter(item => sameRequest(item.text, text));
  if (exact.length === 1) return exact;
  const targets = new Set<ReviewItem>();
  const parts = text.split(/\s*(?:和|以及|、|[,，](?:\s+and\b)?|\band\b|&)\s*/i);
  // A singular acknowledgement after a comma refers back to the only
  // named item. A second object or an unresolved list still needs a match.
  if (parts.length === 2 && /[,，]\s*(?:这一?[条项点]我确认(?:已(?:经)?)?)?(?:完成|通过|改好|没问题|可以)了?$/.test(text)) parts.pop();
  for (const part of parts) {
    const candidates = items.filter(item => names(part, item.text));
    const active = candidates.filter(item => item.status !== "dropped");
    const matches = active.length ? active : candidates;
    if (matches.length !== 1) return null;
    targets.add(matches[0]);
  }
  return [...targets];
}

// "Still remove the title" repeats the same request. Preserve the first
// wording, its source and its number. Keep negatives, quantities and units.
export function sameRequest(a: string, b: string) {
  const key = (s: string) => norm(s).replace(/^still (?=(?:drop|delete|remove|keep|move|make|change|add|fix|reduce|enlarge|shrink|align) )/, "")
    .replace(/还是(?:要|得)(?=删|去掉|移除|保留)/, "").replace(/删掉$/, "删");
  return key(a) === key(b);
}

// Only retire an old request if both its subject and the value being
// replaced can be checked. Keep the complete correction as user evidence.
export function replaced(items: ReviewItem[], text: string): ReviewItem | null | undefined {
  const s = norm(text);
  const zh = /^(.+?)(?:别|不要|不用)(?:再)?(?:用)?(.+?)了?[, ]+(?:换|改)(?:成|为).+/.exec(s);
  const en = /^(.+?) \S+ instead of (.+)$/.exec(s);
  if (!zh && !en) return;
  const matches = items.filter(item => {
    if (item.status !== "open" && item.status !== "verify") return false;
    const source = norm(item.text);
    if (zh) return source.startsWith(zh[1]) && source.endsWith(zh[2]) && !/不|别/.test(source);
    return en && source === en[1] + " " + en[2];
  });
  return matches.length === 1 ? matches[0] : null;
}
