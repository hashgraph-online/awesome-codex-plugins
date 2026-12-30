import type { TaskUpdate } from "./types.ts";
import { norm, numberOf } from "./parse-text.ts";
import { reportedCount } from "./remarks.ts";

const aspect = /按钮|标题|文案|字号|字体|文字|边距|间距|留白|对齐|圆角|图标|颜色|色彩|配色|背景|阴影|边框|对比度|布局|排版|行距|行高|列表|导航|卡片|顶栏|底栏|页脚|页眉|水印|插画|头像|封面|主图|Logo|标志|角标|标签|输入框|边栏|底色|质感|画面|字幕|亮度|透明度|右上角|左上角|右下角|左下角|\b(?:buttons?|cta|titles?|headings?|headlines?|copy|text|font|margin|padding|rows?|spacing|gap|whitespace|alignment|corners?|icons?|colou?rs?|palette|background|shadows?|borders?|contrast|layout|navigation|cards?|headers?|footers?|watermark|illustration|avatar|cover|logo|badge|labels?|sidebar|opacity|captions?|brightness)\b/i;
const edit = /太|偏[大小暗亮高低]|有点|不够|看不清|挤|糊|挡|遮|溢出|重叠|错位|没对齐|不对|不齐|调|改|换|加|减|缩|放大|增大|去掉|移|删|去除|收窄|拉开|靠[左右上下]|[上下左右]挪|对齐|居中|加粗|突出|保留|不要|别|[大小高低多宽窄短长亮暗淡粗细深浅]一点|[大小高低多宽窄短长亮暗淡粗细深浅]点|\b(?:too|not enough|hard to|off|wrong|blurry|cropped|overlap\w*|misaligned|turn|move|fix|change|make|add|adjust|reduce|increase|enlarge|shrink|remove|delete|hide|show|keep|use|replace|switch|align|cent(?:er|re)|shorten|lighten|darken|bigger|smaller|larger|darker|lighter|wider|narrower|lower|raise|more|less|brighter|needs?)\b/;
// A concrete visual edit may refer to an object that only appears in the
// artwork. Don't require a UI dictionary entry for "darken the sky".
const visualEdit = /调[亮暗高低]|缩小|放大|加粗|压暗|提亮|[左右上下里]挪|[左右上下]移|往[左右上下].{0,3}放|裁[掉剪一]|换白|改[红绿蓝黑白]|再[大小宽窄淡深亮暗]一?[点些]|要醒目|\b(?:nudge|enlarge|shrink|darken|lighten|crop|resize|align|cent(?:er|re)|brighten|recolou?r|rotate)\b/;
const action = /去掉|删掉|删除|补[上全个]|补.{1,8}名称|加上|加一[个条]|加英文|挪|裁|改成|改为|换成|^(?:please |and |still )?(?:move|shift|erase|remove|add|label|lose|drop|make|replace|change) (?:it |the |a |an |our |my )[\w-]|^fix the spelling of \w/;
const drop = /撤销|取消|撤回|作废|收回|放弃|砍掉|(?:不用|不必|不要|别|无需)(?:再)?(?:改|做|处理|修|管|加)?了?$|算了$|不要了$|\b(?:drop|cancel|withdraw|discard|skip|forget|no longer (?:needed|necessary)|don't need)\b/;
const reopen = /重开|重新打开|重新处理|退回|恢复|打回|(?:没(?:有)?|未)(?:改|修|做|处理|解决|完成|好|通过|生效|动)|改错|不对|不行|不(?:能)?算(?:好|完成)|仍[然旧]?|还(?:在改|有点问题)|还是(?:太|有|没|不)|又出现|\b(?:reopen|undo|revert|still|again|not (?:yet )?(?:done|fixed|resolved|right|working|addressed|complete)|isn't (?:done|fixed|right|working)|didn't (?:work|fix)|unresolved|wrong|came back)\b/;
const hold = /待验证|待验收|(?:没(?:有)?|未)(?:看|验)|等我(?:看|验)|\b(?:needs? (?:checking|verification|review)|pending (?:verification|review)|not (?:yet )?(?:verified|reviewed)|haven't (?:checked|verified|reviewed))\b/;
const claim = /(?:已(?:经)?|刚刚?)\s*(?:把.{1,30})?(?:改|调|修|处理|解决|完成|做|更新|删|去掉|缩小|放大|移|加|替换|换)|(?:改好|修好|做好|解决|修复|完成|处理好|处理完|改完|做完|调整好|更新|调整|修正|处理|改|删掉|去掉|缩小|放大|移除|换|加粗)了|\b(?:fixed|resolved|addressed|completed|finished|added|done|updated|adjusted|reduced|increased|moved|removed|changed|aligned|resized|replaced|made|enlarged|shortened)\b/;
const accept = /通过(?:了)?$|确认完成|已验收|验收完毕|没问题了?$|(?:可以|好了|对了|行了|没事了|满意了?|搞定了?|确认过了|ok)(?:了|啦|吧)?$|\b(?:approved|accepted|verified|looks? (?:good|right|fine)|works? (?:now|for me)|(?:is |are )?(?:good|fine|ok|okay) now|all good)\b/;
const future = /准备|计划|打算|将要?|我会|稍后|接下来|还要|需要|请(?:你|把|帮)?|^帮我|不要撤|别撤|\b(?:will|going to|plan|intend|need to|please|should|could|would|might|can|want to)\b|'ll\b/;

const landmarks = /(?<!文|数|小)字(?!体|号)|邮票|年份|英文|二维码|箭头|日期|价格|票价|作者名|署名|时间|底图|左边|右边|副标题|小标题|进度条|电话(?:号码)?|地址|\b(?:stamp|date|barcode|qr codes?|arrow|outline|sky|lettering|prices?|byline|names?|phone numbers?|addresses|address|frames?|subtitles?|subheadings?|progress bars?)\b/;
const visualTerms = new RegExp(aspect.source + "|" + landmarks.source, "gi");
export function aspects(s: string): string[] {
  return norm(s).match(visualTerms) ?? [];
}

// Only treat a past participle as an action report with an actor or a
// passive verb. "I want the photo cropped" still requests work.
const editVerbs = /brightened|darkened|lightened|cropped|rotated|nudged|bolded|centered|centred|deleted/;
export const performed = new RegExp("^(?:i|we)(?:'ve| have)? (?:already |just )?(?:" + editVerbs.source + ")\\b");
const passive = new RegExp("^.{1,56} (?:was|were|has been|have been) (?:" + editVerbs.source + ")\\b");

// Only references with a point/item marker identify a task. In particular
// "fixed three issues" doesn't identify the first three tasks.
type Target = Pick<TaskUpdate,"items"|"scope">;
function targetOf(s: string): Target {
  const first = s.match(/前\s*([一二三四五六七八九十两\d]+)\s*[项条点个]|\bfirst (\w+) (?:items|points|issues|changes)\b/);
  if (first) {
    const n = numberOf((first[1] || first[2]).replace("两","二"));
    return n && n <= 64 ? {items:Array.from({length:n},(_,i) => i+1)} : {scope:"ambiguous"};
  }
  const labels = /第\s*([一二三四五六七八九十\d]+(?:\s*[、和及,与]\s*第?\s*[一二三四五六七八九十\d]+)*)\s*[项条点个]|\b(?:items?|points?|issues?|changes?|requests?)\s*#?(\d+(?:\s*(?:,|and|&)\s*#?\d+)*)\b|#(\d{1,2})\b|\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|[a-z]+teenth|twentieth|\d+(?:st|nd|rd|th)) (?:item|point|issue|change|request)\b/g;
  const indices: number[] = [];
  for (const match of s.matchAll(labels)) {
    for (const label of match.slice(1).find(Boolean)!.split(/\s*(?:[、和及,与&]|and)\s*第?#?\s*/)) {
      const n = numberOf(label);
      if (n) indices.push(n);
    }
  }
  if (indices.length) return {items:[...new Set(indices)]};
  if (/(?:最后|刚才|上)[一那][项条点个]|(?:last|previous) (?:item|point|issue|change)/.test(s)) return {scope:"last"};
  if (/剩下|剩余|其他|其余|\b(?:remaining|rest|others|the other (?:two|three|four|five|ones))\b/.test(s)) return {scope:"remaining"};
  if (/^(?:我|我们|已经|这些|刚才的|上面的|之前的|反馈|问题|要求|修改|修改意见)*(?:全部|全都|所有|都(?:已|确认|验收|改|处理|做|通过|修|完成|好|没问题))|\b(?:all (?:the |of )?(?:items|issues|points|changes|feedback|requests)|everything|all done|all good)\b/.test(s)) return {scope:"all"};
  if (/(?:这|那)一?[项条点个](?:反馈|要求|问题)?|\b(?:this|that) (?:issue|item|point|change)\b/.test(s)) return {scope:"ambiguous"};
  return {};
}

export function task(text: string, assistant: boolean, anchored: boolean, reversal = false): TaskUpdate | undefined {
  const s = norm(text);
  if (!assistant && s === "scratch that") return {op:"drop",text,scope:"ambiguous"};
  if (/^(?:再|请)?改[一二两三四五六七八九十\d]+[处项条点个]$|^(?:保留|别加|不要加)|\b(?:first|second|third|last) (?:one|image|version) is too\b/.test(s)) return;
  const target = targetOf(s);
  const completion = claim.test(s) || performed.test(s) || passive.test(s) ||
    /补好了|处理过了|(?:is|are) (?:[a-z]+er|red|blue|green|white|black) now$|^(?:i|we) took .{1,48} off$/.test(s);
  // A count without identities never means the first N (or every) item.
  const counted = completion || /(?:改|做|完成|处理|解决)(?:完|好|了)/.test(s);
  if (counted && !target.items && reportedCount(s) && !future.test(s) && !/没|未|不|\b(?:not|never|only if)\b|n't\b/.test(s)) {
    return assistant ? undefined : {op:"done",scope:"ambiguous",text};
  }
  const named = aspects(s).length || /、|那条|这[一二两三四五六七八九十\d]+处|^[\p{Script=Han}]{1,8}补好了$|^(?:the .+ (?:is|are|needs?) |(?:i|we)(?:'ve)? (?:fixed|updated|adjusted|removed) |forget the )/u.test(s);
  if (named && (target.scope === "all" || target.scope === "ambiguous")) delete target.scope;
  const specific = target.items || target.scope;
  if (assistant) {
    const another = /(?:用户|客户|你|他|她)(?:已经?|刚刚?)?(?:改|调|完成|解决|处理)|\b(?:you|they|she|he|client|user)\b/.test(s);
    if (completion && (specific || named) && !another && !future.test(s) && !reopen.test(s) && !drop.test(s) &&
        !/没|不|未|无|失败|\b(?:not|no|failed|never)\b|n't\b/.test(s)) return {op:"verify", text, ...target};
    return;
  }
  if (specific || named) {
    if (/别(?:撤|取消)|不要(?:撤|取消)|\bdon't (?:drop|cancel|undo)\b/.test(s)) return;
    if (/(?:先)?不(?:再)?改了$/.test(s) && !/不是|并非/.test(s)) return {op:"drop",text,...target};
    // "Keep the logo" can reverse a removal only with an explicit
    // correction and a matching removal request in the reducer.
    if (/^keep the [a-z-]+(?: [a-z-]+)?$/.test(s)) return reversal ? {op:"drop",text,...target} : undefined;
    if (drop.test(s) && (specific || /要求|反馈|那条|这个改动|不用(?:改|加)了|算了|\b(?:request|change|issue|forget|no longer needed)\b/.test(s))) return {op:"drop",text,...target};
    if (hold.test(s)) return {op:"verify",text,...target};
    if (!specific && /(?:\bneeds? to be \w+er still$|^still (?:make|move|remove|add|change|drop|delete) the \w)/.test(s)) return {op:"add",text};
    if (reopen.test(s) || /(?:没(?:有)?|未)(?:加|挪|删|移|去掉|去除|拿掉|调|换|缩小|放大|加粗)|还是要改|还在(?:原地|原位|原来的位置|那里)?(?:啊|呢|呀)?$/.test(s)) return {op:"reopen",text,...target};
    // A failed fix can still contain "done" or "通过". Check the entire
    // clause for negation, except for the affirmative 没问题.
    const denied = /没(?!问题)|不|未|失败|\b(?:not|never|failed)\b|n't\b/.test(s);
    const accepted = accept.test(s.replace(/\bapproved \w+/g, "").replace(/ok 了$/, "ok了")) || /\b(?:is|are) gone$/.test(s);
    if ((completion || accepted) && !future.test(s) && !denied) return {op:"done",text,...target};
  }
  if (/别动|不用动|保持不变|不要改|不需要修改|\b(?:keep|leave) (?:that|it|this|the same)\b/.test(s)) return;
  if (!specific && /\b(?:put|split|wrap|break|fit|arrange|set) .{1,64} (?:on|into|over|across|in) (?:a separate|a new|one|two|three|four|\d+) (?:lines?|rows?|columns?)$/.test(s)) return {op:"add", text};
  if (!specific && (named && edit.test(s) || (named || anchored) && action.test(s) || visualEdit.test(s))) return {op:"add", text};
}

export function editList(text: string): boolean {
  return visualEdit.test(norm(text)) && /[,，、;；\n]|\band\b/i.test(text);
}
