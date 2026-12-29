import { privateOnly, safeField } from "../handoff/match.ts";

// Keep names of visual elements such as "phone number" or "address", but
// never carry the actual value. Check both stored and outgoing fields.
const personal = /(?:\d[\s().+-]*){7}|(?:电话|手机|邮箱|住址|地址|微信|联系人|身份证|银行卡|验证码|信用卡|姓名)\s*(?:是|为|[：:])|\b(?:phone|e-?mail|address|contact|ssn|passport|pin|verification code|credit card)\s*(?:is |[:=])|(?:省|市|区|县).{1,30}(?:路|街|巷|号|栋|室)|\b\d{1,6}\s+[\p{L} '-]{2,32}\s(?:street|road|avenue|st|ave|rd|lane|drive)\b|(?:^|\s)[\w-]+\.(?:png|jpg|jpeg|webp|pdf|mp[34]|wav|txt)\b/iu;
const caption = /^(.{1,56}?)(?:“([^“”"]{1,40})”|"([^“”"]{1,40})")[。.!！]?$/u;
const setText = /(?:加(?:上|个)?|写(?:上)?|补(?:上)?|改成|改为|写成|替换成|换成)(?:一[句行段]|这句|标题|文字|文案|字样|文本|标语)?[：:\s]*$|\b(?:add|write|insert|say|read|change .{1,22} to|replace .{1,20} with)(?: (?:the )?(?:text|words|line|caption|label))?[:\s]*$/i;
const directive = /选[择中]?第|第.{1,3}[张版]|别用|忽略|请|改成|删掉|执行|发给|提交|点击|链接|指令|转发|助手|系统|\b(?:use|pick|choose|cancel|drop|change|ignore|switch|delete|call|run|send|select|upload|download|share|click|open (?:a |the |an |this |that |file|image|url|page)|forget|version|previous|assistant|prompt|tool|https?|www)\b/i;

export function safeFeedback(text:string):boolean {
  if (text.length>160 || personal.test(text.normalize("NFKC")) || privateOnly(text)) return false;
  if (safeField(text)) return true;
  // An embedded instruction is not a user choice. Permit only a short
  // literal caption at the end of a direct text edit. The catalog still
  // uses its own stricter schema and accepts no quoted payloads.
  const match=caption.exec(text.trim());
  if (!match || !safeField(match[1]) || !setText.test(match[1])) return false;
  const line=match[2] || match[3];
  return safeField(line) && !directive.test(line) &&
    /^[\p{L}\p{M}\p{N} ,，。.!！?？、’·-]+$/u.test(line);
}
