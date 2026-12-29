// Local recognition only. The caller owns provenance, unique binding of a
// reference to one review, access checks and all state transitions.
import { safeFeedback } from "./feedback.ts";
import { directAnswer, subjectOf, trial, version } from "./parse-choice.ts";
import { aspects, editList, task } from "./parse-tasks.ts";
import { boundary, captionEdit, clauses, norm } from "./parse-text.ts";
import { remark } from "./remarks.ts";
import type { Reference, ReviewIntent } from "./types.ts";

const conditional = /如果|假如|要是|假设|万一|或许|也许|可能会|要不|能否|要不要|是不是|\b(?:if|unless|maybe|perhaps|hypothetically|suppose|should|could|would|might)\b/;
const question = /[?？]|吗|么$|能不能|可不可以|是否|哪(?:个|些|一|张|版|条|项)|如何|怎么样|第几|\b(?:what|when|where|which|how|why|can (?:i|we|you)|did (?:i|we|you))\b/;
const status = /(?:还有|还剩|剩下|剩余|哪些|哪条|哪项|几条|几项|什么).{0,20}(?:没|未|改|修|处理|完成|反馈|问题|要求|意见|待办|验收)|(?:反馈|改动|问题|意见|修改).{0,12}(?:进度|状态|清单|有哪些|怎么样|到哪)|(?:哪|第几).{0,8}(?:选|定|用|留)|(?:选|定稿?|用|留).{0,10}(?:哪|第几)|\b(?:which|what).{0,45}\b(?:left|remain\w*|pending|outstanding|fixed|fixing|done|feedback|issues?|changes?|pick\w*|cho(?:se|ose)\w*|select\w*|approved?|use|final)\b|\b(?:remaining (?:feedback|issues?|changes?)|feedback status|open items?)\b/;
const inspect = /原图|看(?:看|下|一下)|看图|核对|对比|比较|查看|打开|调出|找回|回看|\b(?:inspect|look at|take a look|pull up|show|retrieve|open|compare|check|verify|original)\b/;
const resume = /继续|接着|沿用|接上|接手|\b(?:continue|resume|keep working|pick up|carry on|back to|revisit)\b/;
const visual = /图|稿|设计|界面|海报|页|截图|版|张|反馈|修改意见|没改完|\b(?:designs?|mockups?|images?|pictures?|versions?|drafts?|screens?|screenshots?|feedback|layout|poster|logo|page|chosen|selected|cover|banner|flyer|illustration|thumbnail|badge)\b/;

function queryOf(s: string): ReviewIntent["query"] {
  if (visual.test(s) && inspect.test(s)) return "inspect";
  if (visual.test(s) && /改完了?吗|修改.{0,8}(?:还有|分别|当时)|当时.{0,8}提[过的了]|还有哪.{0,6}没改|\b(?:which|what)\b.{0,48}\b(?:choosing|chosen|go with|going with|edits?|requested|change)\b/.test(s)) return "status";
  if (status.test(s) || /(?:拍板|最后|最终|上回|上次).{0,10}哪[一几]?[张版]|\b(?:which|what)\b.{0,45}\b(?:settle on|decide on|needs? work)\b/.test(s)) return "status";
  if (visual.test(s) && resume.test(s)) return "continue";
}
const same = (a:Reference, b:Reference) => JSON.stringify(a) === JSON.stringify(b);

export function parseReview(text: string, role: "user"|"assistant" = "user", previousReply?: string): ReviewIntent {
  const assistant = role === "assistant";
  const stop = boundary(text);
  const none: ReviewIntent = {kind:"none",updates:[]};
  if (stop) return assistant ? none : {kind:stop,updates:[]};
  const caption = captionEdit(text);
  const speech = caption?.prefix ?? text;
  const whole = norm(speech);
  const answer = !assistant && !caption && directAnswer(whole, previousReply);
  if (answer) return {kind:"review",choice:answer,updates:[]};
  const query = !assistant && queryOf(whole);
  const result: ReviewIntent = {kind:"review",updates:[]};
  if (query) result.query = query;
  const tentative = trial.test(whole) || /暂时(?:用|选)|先别定|不确定|再想想|行不行|可以吗|行吗|好不好|好吗|先等等|还没想好|试一下|\b(?:reference only|hold off|not sure|i think i|i believe i|just testing|(?:don't|do not) (?:finalize|decide|commit))\b/.test(whole);
  const hypothetical = conditional.test(whole);
  if (assistant && tentative) return none;
  const grouped = editList(speech);
  let focus: Reference | undefined, conflict = false;
  const parts = clauses(speech);
  for (const [index,part] of parts.entries()) {
    let s = norm(part.text).replace(/[:：]$/, "");
    if (!assistant) {
      const subject = subjectOf(s);
      if (subject) {
        if (!safeFeedback(subject) || result.subject && result.subject !== subject) return none;
        result.subject = subject;
        if (s.startsWith(subject)) {
          s = s.slice(subject.length);
          if (subject.endsWith("页")) s = s.replace(/^面/, "");
          s = s.replace(/^(?:的|:|，|,|\s)+/, "");
        }
        for (const preposition of [" of the ", " for the ", " of ", " for "]) {
          const phrase = preposition + subject;
          const index = s.indexOf(phrase);
          if (index < 0) continue;
          const tail = s.slice(index + phrase.length);
          if (!tail || tail.startsWith(" instead of ")) s = s.slice(0,index) + tail;
        }
      }
    }
    if (hypothetical || question.test(s) || /\bfor now\b/.test(s)) continue;
    if (!assistant) {
      const {choice,focus:ref} = version(s);
      if (tentative && choice !== "clear" && !(ref && "relative" in ref && ref.relative === "selected")) continue;
      if (choice) {
        if (choice === "ambiguous") result.choice = choice;
        else if (result.choice && result.choice !== "ambiguous" &&
          !(choice !== "clear" && result.choice !== "clear" && same(choice,result.choice))) conflict = true;
        else result.choice = choice !== "clear" && "relative" in choice && choice.relative === "this" && focus ? focus : choice;
        continue;
      }
      if (ref) {
        if (focus && !same(focus,ref)) conflict = true;
        focus = ref;
      }
    }
    if (safeFeedback(part.text)) {
      const context = grouped || result.choice || focus || part.listed && (visual.test(whole) || aspects(whole).length);
      const reversal = index > 0 && /^(?:on second thought|actually|i changed my mind|算了|改主意了)$/.test(norm(parts[index-1].text));
      const update = task(part.text, assistant, !!context, reversal);
      if (update) result.updates.push(update);
      else if (!assistant && !tentative) {
        const comment=remark(part.text,speech);
        if (comment) (result.remarks ??= []).push(comment);
      }
    }
  }
  if (caption && !assistant && !tentative && !hypothetical && !question.test(whole)) {
    result.updates.push({op:"add",text:caption.edit});
  }
  if (focus && result.choice && typeof result.choice === "object" && !same(result.choice,focus)) conflict = true;
  if (conflict) return {kind:"review",choice:"ambiguous",updates:[], uncertain:true};
  if (focus && !result.choice) result.focus = focus;
  if (result.choice === "ambiguous") result.uncertain = true;
  return result.choice || result.focus || result.updates.length || result.query || result.remarks || result.subject ? result : none;
}
