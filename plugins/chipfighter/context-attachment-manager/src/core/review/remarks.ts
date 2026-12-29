// Some visual feedback is a constraint or a reason for rejecting a draft.
// Keep it separate from edits. Never add these remarks to shared projects.
import { safeField } from "../handoff/match.ts";
import { norm, numberOf } from "./parse-text.ts";
import { safeFeedback } from "./feedback.ts";
import type { ReviewIntent, ReviewState } from "./types.ts";

const visual = /色|画面|光线|风格|笔触|留白|边框|圆角|金边|纹理|颗粒|阴影|字体|背景|排版|构图|标题|图标|按钮|标志|插画|\b(?:grain|texture|colou?rs?|palette|style|lighting|layout|font|logo|contrast|typeface|composition|background|border|shadow|icon|button|title|spacing|corners?)\b/i;
const preserve = /^(?:请|就)?(?:保留|别加|不要加|别动|不要改|别改)|(?:别动|别改|保持不变|不要动)(?:了|哈|吧)?$|^(?:please )?(?:keep |preserve |leave .{1,48} (?:alone|as is|unchanged)|do not (?:add|change|move) |don't (?:add|change|move) )/i;
const favorable = /喜欢|很好|挺好|很棒|好看|舒服|\b(?:love|like|great|lovely|perfect|beautiful)\b/i;
const rejection = /^(?:第([一二三四五六七八九十\d]+)[张版幅](?:图)?(?:太|很|有点|有些|过于)(?:花|空|乱|挤|杂|暗|亮|淡|艳|重|密|复杂|单调)|(?:the )?(first|second|third|fourth|fifth) (?:one|image|version|draft|design) (?:looks|is) (?:too |a bit |very )(?:busy|dark|bright|empty|crowded|cluttered|plain|dull|noisy|saturated|flat)\b)/;
const sensitive = /(?:\d[\s().+-]*){7}|姓名|身份证|地址|电话|微信|邮箱|联系人|住址|\b(?:e-?mail|phone|address|contact|ssn|passport|private|file)\b/iu;

export function remark(text:string, original:string) {
  const normalized=norm(text);
  if (!safeField(text) || text.length>96 || sensitive.test(normalized)) return;
  const reason=normalized.match(rejection);
  if (reason) {
    const version=numberOf(reason[1] || reason[2]);
    if (version) return {text,version};
  }
  if (!visual.test(normalized)) return;
  if (preserve.test(normalized)) return {text};
  if (favorable.test(normalized)) {
    const start=original.indexOf(text);
    if (start>=0 && start===original.lastIndexOf(text)) {
      const continuation=original.slice(start+text.length).match(/^[。.,，!！]\s*(?:保留|留着|别动|keep it|keep that|leave it alone)(?:[.!。！]|(?=$|\s|[，。]))/i)?.[0];
      if (continuation && safeField(text+continuation)) return {text:text+continuation};
    }
    return {text};
  }
}

export function addRemarks(state:ReviewState,user:ReviewIntent,uploads=0) {
  if (!user.remarks || state.cleared || state.uncertain && !state.taskUncertain) return;
  for (const note of user.remarks) {
    // Ordinals are ambiguous if there are multiple separate batches.
    if (!safeFeedback(note.text)) continue;
    const source=note.version ? note.version-1 : !user.choice && !user.focus && uploads
      ? (uploads===1 ? state.pictures.length-1 : null) : state.focus ?? state.choice;
    if (source===null || !state.pictures[source]?.supported ||
        note.version && state.lastBatch && state.lastBatch!==state.pictures.length ||
        state.remarks?.some(r=>r.origin===source && r.text===note.text)) continue;
    state.remarks=[...state.remarks ?? [],{text:note.text,origin:source}].slice(-12);
  }
}

// A count is useful for a recap but cannot identify which tasks are open.
export function reportedCount(text:string) {
  const s=norm(text);
  const match = s.match(/(?:改|做|完成|处理|解决)(?:完|好)?了?([一二两三四五六七八九十\d]+)[处条项点个]|\b(?:fixed|completed|resolved|finished) (\d+|one|two|three|four|five|six|seven|eight|nine|ten) (?:items?|issues?|changes?|of)\b/);
  return match && numberOf((match[1] || match[2]).replace("两","二"));
}
