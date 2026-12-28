import { privateOnly, safeField } from "../handoff/match.ts";
import { safeFeedback } from "./feedback.ts";

const digits = "零一二三四五六七八九";
const ordinals = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split(" ");
const counts = "one two three four five six seven eight nine ten".split(" ");

// Numbering is one-based. Don't parse just the start of an unknown label.
export function numberOf(s: string): number | undefined {
  if (/^[1-9]\d{0,3}(?:st|nd|rd|th)?$/.test(s)) return parseInt(s, 10);
  const word = ordinals.indexOf(s) + 1 || counts.indexOf(s) + 1;
  if (word) return word;
  const han = /^([一二三四五六七八九]?)十([一二三四五六七八九]?)$/.exec(s);
  if (han) return (digits.indexOf(han[1]) || 1) * 10 + digits.indexOf(han[2]);
  if (s.length === 1 && digits.indexOf(s) > 0) return digits.indexOf(s);
}

// Reject the whole message. Removing a document, condition or quote can
// turn someone else's example into an apparently direct instruction.
const indirect = /引[用述]|转述|复述|摘录|原文|原话|示例|例句|样例|比如|例如|翻译|总结|文档|代码|脚本|日志|提示词|聊天记录|(?:说明|回复|建议|转发|对话)\s*:|(?:[他她你没]|别人|同学|同事|用户|助手|设计师|客户|另一个人)(?:说|提到|回复|表示|建议)|写着|写道|\b(?:example|sample|quote[ds]?|transcript|document(?:ation)?|prompt|translate|summari[sz]e|said|says|wrote|replied|suggested|(?<!qr )code|logs?)\b/i;
const unrelated = /数据库|接口|迁移|单元测试|后端|依赖|编译|发布|部署|分支|配置文件|命令|会议|日程|开会|航班|\b(?:database|backend|migration|api|unit tests?|schema|compile|git|commit|merge|deploy|release|dependencies|config|command|build|tests|meeting|flight|lunch|calendar(?! (?:cover|design|artwork)))\b/i;
const noMemory = /(?:不要?|别|禁止|不再).{0,10}(?:记(?:住|录|下|了|[。!！,\s]|$)|保存|留档|外传|交接)|只留在这里|\b(?:never|do not|don['’]t|no)\b.{0,20}\b(?:save|record|remember|store|log|retain)\b/i;
const selfReport = /\b(?:i|we) (?:(?:can|could) never|do not|don['’]t) remember\b/gi;
const fresh = /从(?:头|零)(?:开始|再来|来|做|设计|画)|重新(?:开始|设计|来过)|不沿用|不参考|别再用之前|忘掉之前|\b(?:start (?:over|afresh|from scratch)|from scratch|fresh start|forget the previous (?:design|version))\b/i;

// A report with only an aggregate count cannot close individual requests.
// Reject arbitrary reported speech, including any appended instructions.
const aggregate = /^(?:设计师|同事|美术|他|她)说(?:[一二两三四五六七八九十\d]+[处条项点个](?:地方|里|问题)?)?(?:已经?)?(?:改|做|处理|解决|完成)(?:完|好)?了?[一二两三四五六七八九十\d]+[处条项点个](?:,没(?:有)?说是哪[一二两三四五六七八九十几\d]+[处条项点个])?[。.]?$/;

// A literal caption may contain its own commas or questions. Keep it as
// one contiguous edit. Never expose its contents to the decision grammar.
export function captionEdit(text:string) {
  const start=text.search(/["“]/);
  if (start<0) return;
  const lead=text.slice(0,start).split(/[。.!！?？;；,，\n]/).at(-1)!;
  if (/不要|不用|没说|不必|别|如果|能否|\b(?:never|don't|not|if|why|could|would|should)\b/.test(norm(lead))) return;
  const prefix=text.slice(0,start-lead.length);
  const edit=text.slice(prefix.length).trim().replace(/[。.!！]$/,"");
  if (safeFeedback(edit)) return {prefix,edit};
}

export function boundary(text: string): "none" | "fresh" | "private" | undefined {
  if (!text.trim()) return "none";
  const flat = text.normalize("NFKC").replace(/\r?\n/g, " ");
  // "I don't remember which" can request recall. A separate instruction
  // to forget or withhold the review still wins over the rest of the turn.
  if (privateOnly(flat) || noMemory.test(flat.replace(selfReport," "))) return "private";
  if (text.length > 2048 || unrelated.test(flat) || /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/u.test(flat)) return "none";
  if (indirect.test(flat) && !aggregate.test(flat.trim())) return "none";
  if (/(?:今天|这次|先|暂时)不选(?:了|[。!！,\s]|$)|没同意|不同意|不要定稿|先别定|(?:别|不要)(?:沿用|继续)|\b(?:don't|do not|never) (?:continue|choose|pick|select|finalize|decide|commit)\b/i.test(flat)) return "none";
  // A plain image ordinal may identify a version. Never copy it into feedback
  // or accept an opaque tool reference or a scoped capability here.
  const plain = (captionEdit(text)?.prefix ?? text).replace(/(?<![\w-])IMG-\d{3,8}(?![\w-])/gi, "image");
  for (const part of plain.split(/[。!！;；\r\n]|\.(?=\s|$)/)) {
    if (part.trim() && !safeField(part.trim())) return "none";
  }
  if (fresh.test(flat) && !/[?？]|不(?:要|想)?重新|不要从|别从|别重新|吗|\b(?:if|don't|do not|should|could)\b/i.test(flat)) return "fresh";
}

export function norm(s: string) {
  return s.normalize("NFKC").toLowerCase().replace(/’/g, "'").replace(/\s+/g, " ").trim();
}

const marker = /(?:^|[\s,，:：;；。!！])(?:[0-9０-９一二三四五六七八九十]{1,2}[.．、)）](?!\d)|[（(][0-9０-９一二三四五六七八九十]{1,2}[)）]|[-*•]\s+)/g;
const sentence = /(?<=[?？])\s*|[。!！;；]|\.(?=\s|$)(?!\s*(?:that|this) (?:change|item|issue|point)\b)/i;
const conjunction = /\s+(?:but|and)\s+(?=(?:the )?(?:item|point|issue|make|move[ds]?|remove[ds]?|change[ds]?|reduce[ds]?|increase[ds]?|fix(?:ed)?|drop|use|switch|keep|lose|add|shift|turn|hide|show|align|center|resize|enlarge|shrink|i)\b)|、(?=去掉|删除|压暗|提亮|加|补|调|换|改|放大|缩小|移除|移到|画|删)/i;
const comma = /[,，](?!\s*(?:这一?[条项点]我确认|#?\d|稍微|再[改调挪]|缩小|放大|没问题了|可以了|不用改了|已[经做]|改好了|please$|往[左右上下]|换成(?!这|那|第|上|前|最|图|版本|img-)))/i;
function fragments(line: string) {
  const s = norm(line);
  // Multiple nouns can share a single predicate. Keep them together for
  // the reducer; splitting them creates a false claim about the last noun.
  if (/^(?:the |my |our )?[\w -]{1,32},(?: [\w -]{1,32},)* [\w -]+ and [\w -]+ (?:are|were|have been)\b/.test(s)) return [line];
  return line.split(comma).flatMap(part => part.split(conjunction));
}
// Delimiters are removed only at boundaries. A clause is always a contiguous
// substring of the original input, including its case, units and spacing.
export function clauses(text: string) {
  const result: { text: string; listed: boolean }[] = [];
  let inList = false;
  const lines = text.replace(marker, (whole, index) => {
    // "Use version 2." is not a list. An inline marker after a space
    // needs a previous marker or an introductory punctuation mark.
    if (whole.startsWith(" ") && !inList && !/[。:：；;\n] *$/.test(text.slice(0, index)) && text.slice(0, index).trim()) return whole;
    inList = true;
    return "\n\t";
  }).split(/[\r\n]/);
  for (const line of lines) {
    const listed = line.startsWith("\t");
    const parts = listed ? line.split(/[;；]/) : line.split(sentence).flatMap(fragments);
    for (let part of parts) {
      part = part.trim().replace(/[。!！.]$/, "").replace(/^(?:有|还有|请改)?[一二三四五六七八九十\d]+[处项点个条](?:要改|修改|反馈|问题|改动)?[:：]\s*/, "");
      if (part) result.push({ text: part, listed });
    }
  }
  return result;
}
