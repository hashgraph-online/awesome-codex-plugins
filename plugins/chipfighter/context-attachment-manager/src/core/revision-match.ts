// Detect a request for one value from several captures of one business record.
// No OCR, persistence or image access: only return IDs from the supplied scope.
type Capture = { id: string; note: string; digest: string };
type Reference = { key: string; kind?: string };

const kinds = [
  ["order", /(?:订单|\border)$/],
  ["ticket", /(?:工单|\b(?:ticket|issue))$/],
  ["invoice", /(?:发票|\binvoice)$/],
  ["shipment", /(?:运单|快递单|\b(?:shipment|tracking|waybill))$/],
  ["booking", /(?:预订|预约|\b(?:reservation|booking))$/],
] as const;
const nonRecord = /(?:\b(?:sku|pin|password|code|phone|token)|货号|商品编号|验证码|密码|电话|发货码)\s*[:#]?\s*$/;
const normalize = (s: string) => s.normalize("NFKC").toLowerCase();

// Keep the entire identifier, including leading zeroes, separators and suffixes.
// A bare number could be a price, a date or a PIN. Require its own field label.
function references(text: string): Reference[] {
  const found: Reference[] = [];
  for (const m of text.matchAll(/[a-z0-9_-]+/g)) {
    const key = m[0];
    // A slash or period can be internal to a structured reference. Do not
    // silently shorten an unsupported identifier to another record's ID.
    const end = m.index + key.length;
    if (/^[./][a-z0-9]/.test(text.slice(end, end+2)) ||
        /[a-z0-9][./]$/.test(text.slice(Math.max(0,m.index-2), m.index))) continue;
    if (key.length < 4 || key.length > 40 || !/\d/.test(key) || /^[-_]|[-_]$|^\d+-digits?$/.test(key)) continue;
    const before = text.slice(Math.max(0, m.index - 40), m.index);
    if (nonRecord.test(before)) continue;
    const label = before.replace(/\s*(?:编号|号码?|详情|id|number|no\.?|details)?\s*[:#]?\s*$/, "");
    const kind = kinds.find(([, pattern]) => pattern.test(label))?.[0];
    if (kind || /[a-z]/.test(key)) found.push({ key, kind });
  }
  return found;
}

const detail = /码|数字|金额|总额|状态|编号|数量|价格|\b(?:pin|code|digits?|amount|total|status|number|quantity|price)\b/;
const editing = /修改|改成|改为|重写|翻译|文案|按钮|\b(?:edit|rewrite|translate|shorten|button|label)\b/;
const compare = /比较|对比|前后|分别|各版|每一?[张版批]|所有|是否相同|变化|变过|\b(?:compare|comparison|both|each|every|all|changed?|different|same|pins|codes)\b/;
const time = /\b(?:\d{1,2}:\d{2}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|yesterday|today|morning|afternoon|evening)\b|昨天|今天|上午|下午|晚上|\d{1,2}\s*[月日点]/;
const versionZh = /第\s*[一二三四五六七八九十百两\d]+\s*[张幅版批次组轮]|(?:图稿?|图片|版本|批次)\s*#?\s*\d+|最新|最早|最后一?[张版批次组轮]|刚才|上次|上一?[张版批轮]|首[张版批]|初版|原版|旧版|新版|定稿/;
const versionEn = /\b(?:latest|earliest|newest|oldest|previous|original|final|current|v\d+|img-\d+)\b/;
const ordinal = /\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|\d+(?:st|nd|rd|th))\s+(?:one|batch|image|screenshot|version|upload)\b/;
const numbered = /\b(?:batch|image|screenshot|version|upload)\s*#?\s*(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b/;
const relative = /\b(?:more recent|newer|older|earlier|later)\s+(?:one|batch|image|screenshot|version|upload)\b|较早|较晚|较新|较旧|最近上传|后来发的/;

// A field name or generic page label may occur in just one description even
// when all the captures show it. These words alone cannot select a revision.
const generic = new Set((
  "the for and from with was what shown only digit four read order details screen screenshot image version page " +
  "dispatch shipping delivery ticket invoice shipment booking"
).split(" "));
const fieldNames = /订单|工单|发票|运单|预订|预约|单号|详情|截图|图片|页面|界面|发货码|数字|状态|编号/g;

function clues(text: string): Set<string> {
  const terms = new Set<string>();
  // Overlap adjacent Han characters so 已取消 is found in 已取消那张 without
  // requiring spaces. Use whole English words (packed must not match unpacked).
  for (const [, word] of text.replace(fieldNames, " ").matchAll(/(?=(\p{Script=Han}{2}|\b[a-z]{3,}\b))/gu)) {
    if (!generic.has(word) && !detail.test(word)) terms.add(word);
  }
  return terms;
}

function selectsOne(text: string, matches: Capture[]): boolean {
  const wanted = clues(text);
  const candidates = matches.map(m => ({ digest: m.digest, terms: clues(normalize(m.note)) }));
  const shared = [...wanted].filter(word => candidates.some(c => c.terms.has(word)));
  if (!shared.length) return false;
  const consistent = candidates.filter(c => shared.every(word => c.terms.has(word)));
  return new Set(consistent.map(c => c.digest)).size === 1;
}

export function ambiguousRevisions(prompt: string, images: readonly Capture[]): string[] {
  if (images.length < 2) return [];
  const text = normalize(prompt);
  if (/歧义|不唯一|多个匹配|\b(?:ambiguous|ambiguity|multiple matches|more than one|if uncertain)\b/.test(text)) return [];
  if (!detail.test(text) || [editing, compare, time, versionZh, versionEn, ordinal, numbered, relative].some(re => re.test(text))) return [];
  const refs = references(text);
  if (refs.length !== 1) return [];
  const [target] = refs;
  const matches: Capture[] = [];
  const types = new Set<string>();
  for (const image of images) {
    const note = normalize(image.note);
    if (!note.includes(target.key)) continue;
    // Prefer the labeled record over unlabelled product or other secondary
    // codes. The feature line normally leads with the distinguishing ID.
    const records = references(note);
    const ref = records.find(r => r.kind) ?? records[0];
    if (ref?.key !== target.key || (target.kind && ref.kind && target.kind !== ref.kind)) continue;
    if (ref.kind) types.add(ref.kind);
    matches.push(image);
  }
  // Different record types may reuse a number, as can duplicate uploads.
  if (types.size > 1 || new Set(matches.map(m => m.digest)).size < 2) return [];
  if (selectsOne(text, matches)) return [];
  return matches.map(m => m.id);
}
