// Cross-conversation retrieval has a narrower scope than parsing. A status
// question about a package or an unrelated numbered list is not an image query.
import { safeField } from "../handoff/match.ts";
import { parseReview } from "./intent.ts";
import type { ReviewIntent, ReviewState, ReviewTurn } from "./types.ts";

const visual = /(?:图[片像稿]?|画面|海报|设计|稿件?|横幅|定稿|定版|界面|封面|样张|排版|配色|原画|草稿|截图|按钮|改图|页面|徽章|图标|反馈|改动意见|批注|未改完|改完的|哪[一几]?[张版稿幅]|第[一二三四五六七八九十\d ]+[张版稿幅])|\b(?:screenshots?|mock[ -]?ups?|pictures?|images?|illustrations?|designs?|drafts?|logos?|posters?|artwork|banner|screens?|covers?|badges?|layout|feedback|annotations?|visuals?|approved version|selected version|chosen version)\b/i;
const other = /午餐|晚餐|吃饭|外卖|航班|会议|火车票|单元测试|编译|发版|版本号|发布版本|依赖|运行时|数据库|服务器|报错|修复代码|命令行|\b(?:lunch|dinner|restaurant|vacation|flights?|meeting|packages? (?:manager|version|dependencies)|release|dependencies|version of (?:node|python|npm|git)|binary|database|backend|compile|unit tests?|shell command|server|git|http|sql|npm|node\.js)\b/i;
const artwork = /海报|横幅|画面|图片|图形|主图|配图|界面|图标|截图|设计|稿件|原图|封面|定稿|开屏|样张|徽章|哪[一几]?[张幅稿版]|第几[张版稿幅]|(?:上回|之前|上次|最后).{0,12}(?:选|定).{0,8}版|\b(?:photos?|images?|pictures?|illustrations?|artwork|mockups?|screenshots?|designs?|logos?|screens?|drafts?|posters?|covers?|headers?|banners?|postcards?|invitations?|flyers?|brochures?|ads?|layouts?|packaging|badges?|chosen version|approved version|selected version)\b/i;
const selection = /\b(?:which|what) (?:version|one|option).{0,22}(?:pick|settle|choos|chose|select|approve|decide)|\b(?:approved|chosen|selected) (?:picture|design|version)|选.{0,5}哪[一几]?[张稿版幅]/i;
const packagedDesign = /\bpackage\b.{0,40}\b(?:design|artwork|edits?|layout|color|colour|label)\b/i;
const printedDesign = /\b(?:signs?|labels?|menus?|stickers?|tickets?|invitations?|cards?)\b/i;
const pointsBack = /(?:定[下好稿版]|选[的好中了]|最后选|上次|上回|之前|昨天|剩下|还剩|没[改做]完|没处理|还有哪|改到哪|选.{0,5}哪[一几]?[张版稿]|第几版)|\b(?:settle[ds]? on|cho(?:se|sen)|select(?:ed)?|picked|approved|still pending|left to (?:do|change|fix)|outstanding (?:edits|changes)|last time|previously|remaining feedback)\b/i;
const unrelatedQuery = /(?:换个话题|不相关|说点别的|顺便问|换个问题)|\b(?:unrelated|different (?:subject|topic|question)|quick detour|by the way)\b/i;
const tidy = (s:string) => s.normalize("NFKC").toLowerCase().replace(/[\s·・._'’—-]/gu,"");
export function sameSubject(a:string,b:string) {
  if (!a || !b) return false;
  const subject = (s:string) => tidy(s.toLowerCase().replace(/\binvitations?$/, "invite")).replace(/^(?:the|our|my|这个|这张|那个)/,"");
  return subject(a)===subject(b);
}
export function relevant(prompt:string) {
  return !unrelatedQuery.test(prompt) && !other.test(prompt);
}
export function shortAnswer(text:string) {
  return /^(?:(?:number |#)?[a-z\d]+(?: one)?|第?\s*[一二三四五六七八九十\d]+\s*[张版幅]?)[。.!！]?$/i.test(text.trim()) &&
    /\d|[一二三四五六七八九十]|^(?:number |#|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth)/i.test(text.trim());
}
export function reviewPrompt(prompt:string, previousReply?:string):ReviewIntent {
  const input=parseReview(prompt,"user",previousReply);
  if (withdrawSharing(prompt)) return {kind:"private",updates:[]};
  if (input.kind==="private" || input.kind==="fresh") return input;
  if (!relevant(prompt)) return {kind:"none",updates:[]};
  return input;
}
export function recallQuestion(text:string, input:ReviewIntent) {
  if (input.kind!=="review" || !input.query || !relevant(text)) return false;
  return !!input.subject || pointsBack.test(text) || selection.test(text) || (visual.test(text) || artwork.test(text) || packagedDesign.test(text) || printedDesign.test(text)) && (
    input.query==="status" || /(?:上次|上回|之前|继续|接着|上一版|原稿|定稿|刚才|沿用|剩下|待办|还没|标记|圈[出选]|原图)|\b(?:previous|earlier|the original|same|continue|resume|last|again|that|left|chose|picked|settled|outstanding|pending)\b/i.test(text));
}
// Ordinary conversations may continue between two visual edits. Only a
// direct answer needs an uninterrupted local referent. Never interpret a
// bare "second one" in a new conversation as changing the selected image.
export function visualAnchor(text:string) {
  return relevant(text) && (artwork.test(text) || packagedDesign.test(text) ||
    /第[一二三四五六七八九十\d ]+[张幅稿]|(?:之前|上回|上次|昨天|还是|现在).{0,8}第[一二三四五六七八九十\d ]+版|\b(?:first|second|third) (?:image|design|version)\b/i.test(text));
}
// A generic question like "what's left?" is useful after a recap but
// cannot be the reason for searching private work in other conversations.
export function crossQuestion(text:string,input:ReviewIntent) {
  return recallQuestion(text,input) && (!!input.subject || visualAnchor(text) ||
    printedDesign.test(text) && /\b(?:decide[ds]?|settle[ds]?|pick(?:ed)?|choose|chose|approved?|edits?|designs?|artwork)\b/i.test(text) ||
    selection.test(text) && /\b(?:version|feedback|edits?|artwork)\b/i.test(text));
}
export function withdrawSharing(text:string) {
  return /^(?:请|麻烦)?(?:取消|撤回|停止)(?:这(?:一)?(?:张|版|份)(?:图片|稿件|设计稿)?的?)?(?:共享|分享|跨端同步)[。！!.\s]*$|^(?:please )?(?:revoke sharing|stop sharing|unshare)(?: (?:this|that|the)(?: (?:design|image|draft|review))?)?[.! ]*$/i.test(text.trim());
}
export function describesWork(state:ReviewState) {
  return state.choice!==null || !!state.items.length || !!state.remarks?.length || !!state.cleared || !!state.uncertain;
}
export function subjectMatches(name:string | undefined,state:ReviewState) {
  return !name || !!state.subject && sameSubject(name,state.subject) ||
    !state.subject && state.pictures.some(p=>p.note && safeField(p.note) && tidy(p.note).includes(tidy(name)) ||
      p.label && safeField(p.label) && sameSubject(name,p.label.replace(/\.(?:png|webp|jpe?g)$/i,"")));
}
export function hasChange(input:ReviewIntent) {
  return input.kind==="review" && (!!input.choice || !!input.updates.length || !!input.uncertain);
}
export function continuesAfter(turn:ReviewTurn) {
  if (!relevant(turn.prompt)) return false;
  const d=reviewPrompt(turn.prompt);
  if (d.kind==="private" || d.kind==="fresh") return false;
  return d.kind==="review" || !!turn.pictures.length || !!turn.outputs?.length || visual.test(turn.prompt) ||
    /^(?:好[的吧]?|对|嗯+|继续|ok(?:ay)?|thanks?)[！!。.\s]*$/i.test(turn.prompt.trim());
}
