import type { Reference, ReviewIntent } from "./types.ts";
import { norm, numberOf } from "./parse-text.ts";

// A number alone is meaningful only as the direct answer to an explicit
// picture choice. Do not mine quoted examples, assistant suggestions, or a
// previous list for a number. The ordinal must come entirely from the user.
export function directAnswer(s: string, previousReply?: string): Reference | undefined {
  if (!previousReply || previousReply.length > 160) return;
  const question = norm(previousReply);
  const zh = /^(?:你|您|我们)?(?:准备|想|想要|要|打算|决定)?(?:选(?:择)?|用|采用|保留|定)(?:第几|哪一?)[张版幅](?:图|图片|设计稿)?(?:呢|呀)?\?$/;
  const en = /^which (?:image|picture|version|design|draft|mockup|photo) (?:should we|shall we|would you like to|do you want to|do you) (?:choose|pick|use|go with|keep|select)\?$/;
  if (!zh.test(question) && !en.test(question)) return;
  const label = s.replace(/[。.!]$/, "").trim();
  const m = /^(?:(?:number |#)(\d+|[a-z]+)|(?:the )?([a-z]+)(?: one)?|第?\s*([一二三四五六七八九十\d]+)\s*[张版幅]?)$/.exec(label);
  const nth = m && numberOf(m[1] || m[2] || m[3]);
  return nth ? {nth} : undefined;
}

// Restrict ordinal choices to visual objects. An unrelated "first meeting"
// or "second issue" should never become the first or second picture.
const object = /version|image|photo|design|option|draft|mockup|screenshot|picture|spread|layout|banner|badge|poster|sign|logo|illustration|cover|card|postcard|ticket|thumbnail|flyer|package|carton|wrapper|label|artwork|invitation|menu|one/;
const ref = [
  /(?<![\w-])img-\d{3,8}(?![\w-])/,
  /(?<![\w.-])[a-z0-9\p{Script=Han}][a-z0-9_\p{Script=Han}-]{0,79}\.(?:png|jpe?g|webp)(?![\w.-])/u,
  /第\s*([一二三四五六七八九十\d]+)\s*(?:张|版|幅|稿|个)(?:图|方案|版本)?/,
  /(?:图(?:片)?|版本|方案|选项|稿|v)\s*#?\s*([一二三四五六七八九十\d]+)(?![\w.]|\s*条)/,
  /\b(?:the )?(?:version|image|design|option|draft|mockup|screenshot|picture)\s*#?\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b/,
  new RegExp("\\b(?:the )?(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|[a-z]+teenth|twentieth|previous|original|latest|newest|last|this|that|\\d+(?:st|nd|rd|th))\\s+(?:(?:new|revised|updated) )?(?:" + object.source + ")\\b"),
  /(?:最开始|最初|最新|最后|刚才|刚刚|上|前|这|那)(?:发的|的)?[一1这那]?(?:张|版|幅|稿|个)(?:图|方案|新版(?:本)?|版本)?/,
  /\b(?:this|that|it|the (?:last|previous|latest|newest|original))\b|它|初版|原版/,
];
const references = new RegExp(ref.map(r => r.source).join("|"), "gu");
function resolve(m: RegExpMatchArray): Reference | undefined {
  const label = m[0];
  if (/^img-\d+$/.test(label)) return {id:label.toUpperCase()};
  if (label.includes(".")) return {label};
  const token = m.slice(1).find(Boolean);
  const nth = token && numberOf(token);
  if (nth) return {nth};
  // "The original image" is a request for an unmodified copy, not the
  // first picture in the batch. Require an explicit version reference.
  if (/^(最初|最开始|原版|初版)|\boriginal (?:version|draft)\b/.test(label)) return {relative:"first"};
  if (/^最新|\b(latest|newest)\b/.test(label)) return {relative:"latest"};
  if (/^最后|\blast\b/.test(label)) return {relative:"last"};
  if (/^[上前]|\bprevious\b/.test(label)) return {relative:"previous"};
  if (/^(这|那|刚|它|this\b|that\b|it\b)/.test(label)) return {relative:"this"};
}

// The introduction belongs to the upload, not its title. Keep the original
// sentence for deciding whether there was an explicit selection.
const introZh = /^(?:(?:这|那)(?:些|个|[几一两二三四五六七八九十\d]+[张份个版])?(?:都|就)?是|(?:这里|下面|以上|以下)是|我(?:刚刚?|已经?)?(?:上传|发)(?:了|来的|的))\s*/;
const introEn = /^(?:here(?:'s| is| are)|this is|these are|i(?:'ve)? (?:attached|uploaded|sent)) (?:(?:our|the|my|a|two|three|four|five|\d+) )*/;
const timeZh = /^(?:上次|上回|昨天|前天|上周|之前|刚才|原来)(?:那[一两二三四五几\d]张|的)?/;
const requestZh = /^(?:请|帮我|继续|接着|看看|看一?下|我们|关于|把|这个|那个|沿用|按|还是|就用|用|给我|找回|打开|选(?:好|中)?的|定(?:好|下来|稿)?的)+/;
const topicEn = /page|homepage|screen|poster|banner|cover|logo|sign|lineup|invite|invitation|newsletter|window|thumbnail|flyer|card|advert|menu|website|packaging|ticket|badge|label|brochure|postcard/;
const priorEn = new RegExp("^(?:(?:do you )?remember |about |back to |let's revisit |(?:can you )?pull up )(?:the |those |our )?(?:(?:two|three|four|five|\\d+) )?((?:[a-z0-9-]+ ){0,3}(?:" + topicEn.source + "))s?(?:[?!.]?$| (?:we|i|design|from|that)\\b)");
const namedEn = new RegExp("\\b(?:for|on|of) (?:the |our |my )?((?:[a-z0-9-]+ ){0,3}(?:" + topicEn.source + "))\\b");

// Only remove a literal topic in the subject position. "Keep version 1's
// palette" must not become "Keep version 1" by stripping arbitrary nouns.
export function subjectOf(s: string) {
  // "Remember those two book covers?" may precede a correction in a
  // later conversation. Require the name, not just a count and a noun.
  const prior=s.match(priorEn);
  if (prior && !/\b(?:first|second|third|previous|other|these|those|last)\b/.test(prior[1])) return prior[1];
  const title = s.replace(introZh,"").replace(requestZh,"").replace(timeZh,"").replace(requestZh,"")
    .replace(/^给([\p{Script=Han}a-z0-9]{1,8})做的/u,"$1");
  const zh = title.match(/^([\p{Script=Han}a-z0-9]{0,12}(?:页|开屏(?:图|广告)?|海报|封面|主图|横幅|灯箱|菜单|年卡|贺卡|包装|礼盒|招牌|指引牌|标牌|桌牌|名片|价目表|(?:宣传|活动|广告|报名)图|主视觉|头像|banner))(?:面)?/u);
  if (zh && !/选|版|张|用|第|哪|改|做|查看|定稿|喜欢|不要|还是|换|图片|原图|刚才|昨天/.test(zh[1])) {
    // Component names can also be asset names. Don't infer a new topic
    // from "resize the avatar" in the middle of an existing review.
    const tail = title.slice(zh[0].length);
    if (!/^(?:头像|主图|封面)$/.test(zh[1]) || /^(?:$|[这那的]?[几两一二三四五\d]?[版张]|上次|上回|昨天|之前|最后|现在|是|就|定|用|选|换|改用|改选)/.test(tail)) return zh[1];
  }
  const en = s.match(namedEn)
    ?? s.replace(introEn,"").match(/^(?:the )?((?:[a-z0-9-]+ ){1,3}(?:page|screen|poster|banner|cover|logo))(?=$|:| (?:use|go|choose|pick|switch|mockups?|designs?|drafts?|versions?|screenshots?)\b)/);
  if (en && !/\b(?:the|make|move|enlarge|shrink|resize|keep|add|remove|change|first|second|third)\b/.test(en[1])) return en[1];
}

const choose = /^(?:我|我们|请|最终|就|还是|决定|确定|那|直接|这次)*(?:选(?:择|定)?|用|采用|留|保留|换(?:成|回|到)|改(?:用|成|为|选|回)|定(?:为|在)?|敲定|确认|要|按)$|^(?:(?:i|we|let's|please|actually|finally|just|i'll|we'll) )*(?:choose|use|take|pick|select|keep|go with|stick with|switch (?:back )?to|approve|settle on|make|want|chose|picked|selected)$/;
const final = /^(?:就(?:这么)?|是|作为?|做|当)?(?:可以|最终(?:版|稿)?|定稿|定下来|定|行|成交|没问题|好|为准|通过|定版|敲定)(?:了|吧|啦)?$|^(?:(?:is |as |the |our |my )*(?:final(?: choice| version)?|approved|winner|it is|works for me))$/;
const clear = /^(?:请|把|先|我)*(?:(?:撤销|取消|撤回|清除|作废|收回)(?:之前|刚才|上次|原来|当前)?的?(?:选[择定]|决定|定稿|定版|选版)|(?:之前|刚才|上次)?(?:选的|定稿|选择|决定)作废)(?:了|吧)?$|^(?:please )?(?:revoke|undo|cancel|withdraw|clear|unselect|drop) (?:the |my |our )?(?:last |previous |current |final )?(?:choice|selection|decision|approval|pick)$/;
const change = /改主意|换一[张版]|换个(?:版|图|方案)|重新选|改选|换成别|^(?:先|还)?(?:不|别|没)定稿|^算了$|反悔|\b(?:changed? (?:my|our) mind|another (?:version|one)|different (?:version|one)|undecided|not final|never mind|actually wait)\b/;
export const trial = /试稿|试一试|试试|先试|尝试|草稿|备选|暂用|暂定|(?:供|给你|用作|作为)参考|先看看|先用|先不定|还没定|不算定稿|\b(?:try|trial|experiment|tentative|for reference|just a draft|not (?:a )?decision)\b/;

export function version(s: string): Pick<ReviewIntent,"choice"|"focus"> {
  if (/^(?:刚才|之前|上次)?选的(?:那[张版])?先?(?:撤回|取消|作废)(?:吧|了)?$|^(?:i'm |we're )?taking back (?:my|our) (?:pick|choice|selection)$/.test(s)) return {choice:"clear"};
  if (/^(?:定稿|选中(?:的那[版张])?)上?的|\bon the (?:approved|chosen|selected) \w+/.test(s)) return {focus:{relative:"selected"}};
  s = s.replace(/, please$/, " please").replace(/^(?:其实|最后还是|那就|还是)(?=第)/, "").replace(/^(?:actually |correction: ?|更正(?:一下)?: ?|这[两三四五\d]张里)/,"")
    .replace(/^(第[一二三四五六七八九十\d]+[张版])就定这[张版]$/, "$1就定了");
  const correction = s.match(/^(.+) instead of (.+)$/);
  if (correction && (numberOf(correction[2].replace(/^the /, "")) || [...correction[2].matchAll(references)].some(m => m[0] === correction[2]))) s = correction[1];
  const parts = [...s.matchAll(references)];
  if (clear.test(s) && !parts.length) return {choice:"clear"};
  if (parts.length !== 1) {
    return change.test(s) || (parts.length > 1 && /选|用|\b(?:choose|use|pick|switch)\b/.test(s)) ? {choice:"ambiguous"} : {};
  }
  const [match] = parts;
  const target = resolve(match);
  if (!target) return {};
  const before = s.slice(0, match.index).trim();
  const after = s.slice(match.index + match[0].length).trim();
  const directive = choose.test(before.replace(/^(?:以后|今后|从现在起|之后)(?:都)?/, "")) ||
    /^(?:就|我说的是|我是说|我的意思是|i mean|i meant|we're going with|i'm going with|replace the (?:old|previous) (?:version|image|thumbnail|design|one) with)$/.test(before);
  if (/^(?:keep|retain)$/.test(before) && /^(?:it|this|that)$/.test(match[0])) return {};
  const suffix = /^(?:吧|了|啦|instead|please|as is|from now on|going forward|for the (?:[a-z-]+ )?(?:ad|sign|display|stop|billboard|campaign|flyer|adverts?|print|wall|brochure|event|postcard)|(?:做|当|作为)?[\p{Script=Han}]{0,5}(?:图|灯箱|海报|封面|横幅))$/u;
  const picked = final.test(after) || /^(?:吧|please|(?:is |'s )(?:my|the|our) (?:pick|choice|keeper))$/.test(after);
  if ((directive && (!after || suffix.test(after)) || (directive || !before) && picked) &&
    !(before === "按" && !after) && (before !== "make" || !!after)) return {choice:target};
  if (change.test(s)) return {choice:"ambiguous"};
  if (/不(?:想|要)?用|别|不选|不要|不合适|^太|\b(?:not|don't|reject|never|too)\b/.test(before + after)) return {};
  if ((!before || /^(?:看|看一下|看看|核对|按|用|保留|检查|for|on|keep|use|show|inspect|look at)$/.test(before)) &&
    !/^(?:it|this|that|它)$|个$/.test(match[0])) return {focus:target};
  return {};
}
