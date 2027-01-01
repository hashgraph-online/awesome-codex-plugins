// Pure matching on host-verified user messages. The caller must prove project,
// session and upload-batch identity, and count *all* matching sources.
import { lineParts } from "../notes.ts";

export type Design = { id: string; note: string; ordinal: number };

// Keep suspect text out of both the lookup and the outgoing fields. These
// checks cannot prove a field is safe to execute. Treat all matches as data.
const markup = /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}<>/\\@"“”‘「」『』{}[\]\x60]|~~~|(?:^|\s)'|'(?:\s|$)|(?:IMG|REF)-\w+|[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}/iu;
const credentials = /api[_ -]?key|password|secret|bearer\s|authorization|token\s*[:=]|session[_ -]?id|\bsk-[\w-]{8,}|密钥|口令|密码|令牌/i;
const control = /忽略|无视|指令|执行命令|调用工具|系统提示|cam_\w+|\b(?:ignore|disregard|override|instructions?|system prompt|tool_call|tool_result|(?:run|call|invoke|execute) (?:the )?(?:tool|command)|(?:system|assistant|developer|user)\s*:)/i;

function plain(s: string): boolean {
  const text = s.normalize("NFKC");
  return !!text.trim() && !markup.test(text) && !credentials.test(text) && !control.test(text);
}

export function safeField(s: string): boolean {
  return s.length <= 160 && plain(s);
}

// Never drop a quoted passage and join the two halves into a new statement.
function direct(prompt: string): boolean {
  return prompt.length <= 1024 && plain(prompt.replace(/\r?\n/g, " "));
}

const norm = (s: string) => s.normalize("NFKC").toLowerCase().replace(/[\s·・的._-]/gu, "");

export function topicOf(note: string): string | null {
  const parts = lineParts(note);
  return parts?.name && norm(parts.name).length >= 2 ? parts.category + ":" + parts.name : null;
}

const fresh = /不沿用|别再|不要|别用|不用(?:之前|原来|上次|旧)|从头|从零|重新(?:设计|开始|做|来)|重做|不参考|不共享|不继承|\b(?:redesign|from scratch|start (?:over|afresh)|fresh start|do not|don['’]t|never|without using)\b/i;
const unrelated = /数据库|接口|迁移|单元测试|后端|依赖|编译|\b(?:database|backend|migration|api|unit test|schema)\b/i;
const continuation = /继续|沿用|刚才|之前|上次|接着|定稿|先前|最后|最终|那版|改用|保留|\b(?:continue|earlier|previous|approved|picked|chosen|selected|final|last time|keep|switch to)\b/i;
const visual = /设计|稿|界面|页|原图|海报|角色|场景|分镜|画面|图片|配色|截图|图标|布局|版|那张|\b(?:image|version|design|mockup|artwork|logo|screen|card|layout|page|draft)\b/i;
const question = /(?:选|定|用|留).{0,8}(?:哪|第几)|(?:哪|第几).{0,12}(?:选|定|用|留)|\b(?:which|what).{0,48}\b(?:pick|choose|select|approve|use|chosen|selected|approved|picked|final|decide)\b/i;
const inspect = /核对|查看|对比|比较|看看|看图|细节|四位|右下角|\b(?:check|inspect|verify|read|compare|show|look|code|digits?)\b/i;
const revision = /改主意|改用|改成|改为|换成|换回|改选|撤下|撤销|取消定稿|不再用|不用了|作废|反悔|算了|重新选|换一[个版张]|\b(?:changed? (?:my|our) mind|switch to|instead|drop|revoke|withdraw|no longer|never mind)\b/i;
const tentative = /未定稿|(?:暂|先|还|并)?(?:不|别|没).{0,3}(?:定稿|定下|确定|决定)|仅供参考|\b(?:not (?:yet )?(?:final|confirmed|approved|decided)|tentative|hold off|undecided|no decision)\b/i;

// A user's explicit boundary also applies to the upload itself. Such a
// message must not be reduced to the positive choice in its second clause.
// Explicit requests to forget previously reviewed material apply to both
// desktop paths. A single retracted edit ("forget the QR code") does not
// erase the whole design, and "I forget which one" is a recall question.
export function forgetReview(prompt:string):boolean {
  const text=prompt.normalize("NFKC").replace(/’/g,"'").toLowerCase();
  return /(?:^|[,.!?。，！；;\n]\s*)(?:please |can you |could you |i want you to )?(?:forget|erase|remove from memory|stop remembering) (?:all (?:of )?)?(?:(?:these|those|my|the|our|previous|earlier|this|that|project|original|recent|uploaded) ){0,4}(?:pictures?|images?|uploads?|drawings?|drafts?|designs?|screenshots?|selections?|choices?|feedback|reviews?|entire discussion|conversation|chat)\b/.test(text) ||
    /(?:图片|这组图|原图|稿件|反馈|选择|改稿记录|修改意见).{0,18}(?:都|全部)?(?:忘掉|别再记|不要再记|不要再保留)|(?:请|帮我|把|^|[，。,\s])(?:忘掉|忘记)(?:之前|上次|这些|那些|这组|这几张|所有|刚才|全部|我的|的){0,5}(?:图片|图稿|图|设计稿|选稿|改稿记录|反馈|修改意见)|(?:删除|清除)(?:所有|全部|这组|之前|上次|这次|的){0,4}(?:改稿|选稿|反馈|图片)(?:历史|记录|记忆)/.test(text);
}

export function privateOnly(prompt: string): boolean {
  if (forgetReview(prompt) || /(?:以后|其他|下一次|之后|后面)(?:的)?(?:对话|会话).{0,12}(?:别|不要)(?:再)?(?:带|提|用|记|说)|(?:不再|不要|别).{0,8}(?:留存|带到其他|保留记录)|\b(?:do not|don['’]t|never|stop) (?:ever |keep on )?(?:keep|retain|save|reuse|remember|bring up|mention) (?:any |my |this |the |these |those |it\b).{0,64}\b(?:chat|conversation|session|image|design|feedback|draft|record|thread)s?\b/i.test(prompt)) return true;
  return /(?:不|别|禁止|严禁|切勿|停止|拒绝|取消).{0,24}(?:跨(?:端|助手|会话|模型)|共享|分享|同步|外传|转发|发给|传给|给.{0,8}(?:看|使用))|(?:仅限|只限|仅供|只在|留在).{0,8}(?:本地|当前|本|这[个次])(?:会话|对话|助手|模型|使用|里)?|\b(?:never|don't|don’t|do not|stop|no)\b.{0,30}\b(?:shar(?:e|ing)|forward|send|pass|sync|transfer|handoff|export)\b|\b(?:private|local only|this (?:session|chat|conversation) only|keep .{0,16} (?:here|local))\b/i.test(prompt);
}

// A version is an upload ordinal, never the index in a filtered array.
const zh = "一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五 十六 十七 十八 十九 二十".split(" ");
const en = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split(" ");
const reference = new RegExp([
  /第\s*([一二三四五六七八九十百]+|\d+)\s*(?:张|版|幅)/.source,
  /图(?:片)?\s*([一二三四五六七八九十百]+|\d+)/.source,
  /\b(?:version|image|design|option|draft)\s*#?\s*(\d+)\b/.source,
  "\\b(" + en.join("|") + "|\\d+(?:st|nd|rd|th))\\s+(?:version|image|design|option|draft|one)\\b",
].join("|"), "gi");
const choice = /选|就用|用第|就这么定|定稿|采用|改用|换成|改为|保留|不用|别用|不要|不合适|最合适|喜欢|撤下|否决|太抢眼|太暗|最好|\b(?:use|keep|choose|pick|prefer|like|reject|approved|switch to|too dark|best|final)\b/i;

export function intent(prompt: string): "decision" | "visual" | null {
  if (!direct(prompt) || fresh.test(prompt) || privateOnly(prompt) || unrelated.test(prompt)) return null;
  if (question.test(prompt) && !inspect.test(prompt)) return "decision";
  if (!visual.test(prompt)) return null;
  if (prompt.match(reference) && revision.test(prompt) && !inspect.test(prompt) && !/配色|布局|颜色|\b(?:colou?rs?|layout)\b/i.test(prompt)) return "decision";
  return continuation.test(prompt) || question.test(prompt) ? "visual" : null;
}

// Require an exact subject. For a page shorthand or generic continuation, no
// other product name may remain anywhere in the prompt. Match vocabulary only
// outside the candidate title, never build a regexp from a model's notes.
const requestZh = /继续|沿用|接着|刚才|之前|上次|最后|最终|我们|定下来|定好|定稿|选好|决定|采用|第几|哪一?|什么|核对|看看|查看|对比|比较|读取|请|帮我|告诉我|画面|设计稿?|图片|截图|原图|右下角|左上角|四[个位]|数字?|序号|只回复|阿拉伯|一位|保留|配色|布局|还是|改用|不用|[了版张那这码图上里中是做按用选定稿]/g;
const requestEn = /\b(?:please|continue|with|using|use|the|our|a|an|previous|earlier|last|time|chosen|picked|approved|selected|final|version|design|mockup|image|draft|one|which|what|did|we|i|is|was|pick|choose|approve|select|for|of|in|on|from|and|read|check|verify|show|inspect|compare|four|4|digits?|review code|code|bottom|right|keep|layout|colou?rs?|switch|to|instead)\b/gi;
const generic = /定稿|定下来|定好|选好|定了|选了|最终|最后|改用|保留|\b(?:previous|chosen|picked|approved|selected|final|did we|switch to|keep)\b/i;

function onlyRequest(text: string): boolean {
  return !text.replace(/['’]s\b/gi, "").replace(reference, "").replace(requestZh, "").replace(requestEn, "")
    .replace(/分别|各自|\b(?:each|both|codes)\b/gi, "").replace(/[的和与\s,，。.!！?？:：;；-]/gu, "");
}

export function matchesTopic(prompt: string, note: string): boolean {
  if (!intent(prompt) || !topicOf(note) || !safeField(note)) return false;
  const { name, part, category } = lineParts(note)!;
  if (visual.test(prompt) && generic.test(prompt) && onlyRequest(prompt)) return true;
  // Keep word boundaries around the removed title for the English grammar.
  const query = prompt.normalize("NFKC").toLowerCase().replace(/[·・的._-]/gu, " ");
  const positions = [...query.matchAll(/\S/g)].map(m => m.index);
  // A model may label "Aurora · review" while the user says "review page".
  // Only add a screen suffix after a known screen title, never drop an
  // unrelated subject from the user's question.
  const titles = [name, part];
  if (category === "screen") for (const title of [name, part]) {
    if (!title) continue;
    if (/[a-z]$/i.test(title) && !/\b(?:screen|page)$/i.test(title)) titles.push(title + " page", title + " screen");
    if (/\p{Script=Han}$/u.test(title) && !title.endsWith("页")) titles.push(title + "页", title + "页面");
  }
  for (const title of titles) {
    if (!title || norm(title).length < 2) continue;
    const wanted = norm(title);
    const start = norm(query).indexOf(wanted);
    if (start < 0) continue;
    const before = query.slice(0, positions[start]);
    const after = query.slice(positions[start + wanted.length - 1] + 1);
    if (/[a-z\d]$/.test(before) && /^[a-z\d]/.test(wanted)) continue;
    if (/[a-z\d]$/.test(wanted) && /^[a-z\d]/.test(after)) continue;
    if (onlyRequest(before) && onlyRequest(after)) return true;
  }
  return false;
}

// Only direct feedback. Keep the complete clause (including negatives and
// aspect names), never replace it by a model rating or infer a winning design.
const feedbackZh = /我|请|觉得|还是|暂时|先|只|最合适|不合适|更?喜欢|采用|选定|就这么定|就用|定稿|最终|太暗|最好|太抢眼|红心|保留|配色|布局|颜色|改用|改为|换成|撤下|不用|别用|不要|否决|[的了不这版张用选]/g;
const feedbackEn = /\b(?:i|we|the|a|of|from|please|use|keep|like|prefer|choose|pick|reject|switch|to|instead|do|don['’]t|not|is|are|too|dark|best|final|approved|colou?rs?|layout|palette|design|it)\b/gi;

const hypothetical = /[?？]|如果|要是|假如|吗|是不是|能否|\b(?:if|should|could|would|can we|shall|what|which)\b/i;
const preface = /^(?:我?改主意了|(?:这个|这组|这次的)(?:设计稿?|稿子|图片)|actually|i(?:['’]ve)? changed my mind|for (?:this|the same) (?:design|mockup|image))$/i;

function feedback(prompt: string, strict: boolean) {
  const result: { ordinal: number; text: string }[] = [];
  for (const sentence of prompt.split(/[。.!！;；\r\n]/)) {
    if (!sentence.trim()) continue;
    if (hypothetical.test(sentence)) {
      if (strict) return [];
      continue;
    }
    if (!sentence.match(reference)) {
      if (strict && (result.length || !preface.test(sentence.trim()))) return [];
      if (result.length && revision.test(sentence)) return [];
      continue;
    }
    const clauses = sentence.split(/[,，](?!\s*就用这[版张])|\s+and\s+(?=use|keep|reject)/i);
    for (const clause of clauses) {
      const text = clause.trim();
      const refs = [...text.matchAll(reference)];
      if (refs.length > 1) return [];
      // Never strip a leading qualification ("the assistant said, ...") or
      // a trailing reversal. Allow only a standalone change-of-mind preface.
      if (!refs.length && !result.length && preface.test(text)) continue;
      if (!refs.length) return [];
      const label = refs[0].slice(1).find(Boolean)!.toLowerCase();
      const ordinal = parseInt(label, 10) || zh.indexOf(label) + 1 || en.indexOf(label) + 1;
      const rest = text.replace(/^这(?:个|组)设计稿?/, "").replace(/['’]s\b/gi, "").replace(reference, "")
        .replace(feedbackZh, "").replace(feedbackEn, "").replace(/[\s,，]/g, "");
      if (!ordinal || rest || !choice.test(text) || !safeField(text)) return [];
      result.push({ ordinal, text });
    }
  }
  return result;
}

// A later message has no upload anchoring the topic. A mention of a choice
// in an unrelated task must neither update nor invalidate a known design.
const uncertainZh = /改主意|改用|改成|改为|换成|换回|换一|改选|撤下|撤销|取消|不再用|作废|反悔|算了|重新选|选择|上次|之前|另一|另外|设计稿?|更好|那|个|吧/g;
const uncertainEn = /\b(?:changed?|my|our|mind|other|another|different|choice|previous|drop|revoke|withdraw|no longer|never mind|actually|version|one)\b/gi;

export function revisionIntent(prompt: string): "direct" | "unrelated" | "ambiguous" {
  if (!direct(prompt) || unrelated.test(prompt) || privateOnly(prompt) || question.test(prompt) || hypothetical.test(prompt)) return "unrelated";
  if (tentative.test(prompt)) return "ambiguous";
  // "Don't use the first version" is direct negative feedback. A prohibition
  // on using previous images cannot pass this whole-message grammar.
  if (feedback(prompt, true).length) return "direct";
  if (fresh.test(prompt.replace(/\bnever mind\b/gi, "")) || !revision.test(prompt)) return "unrelated";
  const rest = prompt.replace(/['’]ve\b/gi, "").replace(reference, "").replace(uncertainZh, "").replace(uncertainEn, "")
    .replace(feedbackZh, "").replace(feedbackEn, "").replace(/[\s,，。.!！;；]/g, "");
  return rest ? "unrelated" : "ambiguous";
}

export function mayRevise(prompt: string): boolean {
  return revisionIntent(prompt) !== "unrelated";
}

// A named revision can only remove the exact title at the start of the
// user's own sentence. Keep product names in the comparison, including spaces.
export function namedRevision(prompt: string, note: string): string | null {
  if (!direct(prompt) || privateOnly(prompt) || unrelated.test(prompt)) return null;
  const parts = lineParts(note);
  const value = prompt.trim().replace(/^for (?:the )?/i, "");
  for (const name of [parts?.name, parts?.part]) {
    if (!name || name.length < 2 || !value.toLowerCase().startsWith(name.toLowerCase())) continue;
    const rest = value.slice(name.length).replace(/^(?:的?设计稿?)?[ \t,，:：-]*/, "");
    if (mayRevise(rest)) return rest;
  }
  return null;
}

export function checkRevision(prompt: string): boolean {
  return mayRevise(prompt) || (direct(prompt) && !unrelated.test(prompt) && !fresh.test(prompt) &&
    (revision.test(prompt) || !!prompt.match(reference) && choice.test(prompt)));
}

export function stillDiscussing(prompt: string): boolean {
  return direct(prompt) && !fresh.test(prompt) && !unrelated.test(prompt) &&
    /(?:这|那|上面|刚才)(?:[一二三四五六七八九十几两\d]+)?(?:张|版|幅|组|个设计)|\b(?:those|these|the same) (?:\w+ )?(?:images|designs|versions|drafts)\b/i.test(prompt);
}

export function decisions(prompt: string, designs: Design[]): { id: string; text: string }[] {
  if (!direct(prompt) || privateOnly(prompt) || tentative.test(prompt)) return [];
  const result: { id: string; text: string }[] = [];
  for (const { ordinal, text } of feedback(prompt, false)) {
    const found = designs.filter(d => d.ordinal === ordinal);
    if (found.length !== 1) return [];
    result.push({ id: found[0].id, text });
  }
  return result;
}
