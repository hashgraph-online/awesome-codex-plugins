// Owner preview only. No participant identity, enrollment or media reads.
import type { Lang } from "./core/lang.ts";
import { Catalog } from "./core/project/database.ts";
import { label, requireInput, sharedRange, validateSharing } from "./core/project/policy.ts";
import { kinds, ProjectError } from "./core/project/types.ts";

export const briefUsage = "cam project brief --slot <name> [--slot <name> ...] [--notes]";

function options(args: string[]) {
  let notes = false;
  const slots = new Set<string>();
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--notes" && !notes) { notes = true; continue; }
    requireInput(args[i] === "--slot" && i + 1 < args.length && slots.size < 64,briefUsage);
    const slot = label(args[++i],60);
    requireInput(!slot.startsWith("--") && !slots.has(slot),briefUsage);
    slots.add(slot);
  }
  requireInput(slots.size,briefUsage);
  return {slots,notes};
}

export function projectBrief(data: string, dir: string, args: string[], lang: Lang) {
  const {slots,notes} = options(args);
  const zh = lang === "zh";
  const unavailable = zh ? "请确认每个定案名称和当前版本均有效。" : "Check each selection name and its current version.";
  // A label can itself contain a path or session ID. Refuse ambiguous text
  // instead of redacting it into a different title or slot.
  function text(value: string, max: number) {
    const name = label(value,max);
    requireInput(!/[\\/]|[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}|\S+@\S+\.\S+/iu.test(name),
      zh ? "请检查名称、标题或备注中的斜杠、邮箱和标识符。" : "Check names, titles and notes for slashes, email addresses or IDs.");
    return name;
  }
  // Read just the requested current choices and exact versions in one snapshot.
  // A pending newer version must never override the owner's chosen version.
  const catalog = new Catalog(data,dir,false);
  try {
    return catalog.tx(()=>{
      if (!catalog.config().enabled)
        throw new ProjectError("disabled",zh ? "项目共享已暂停。" : "Project sharing is paused.");
      const selections = Array.from(slots,slot=>{
        const choice = catalog.choice(slot);
        requireInput(choice?.slot === slot && /^V-[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i.test(choice.id)
          && Number.isSafeInteger(choice.revision) && choice.revision > 0,unavailable);
        const {item} = catalog.version(choice.id);
        requireInput(item.id === choice.id && !item.reviewOnly && kinds.includes(item.kind)
          && Number.isSafeInteger(item.version) && item.version > 0,unavailable);
        validateSharing(item.sharing,item.kind);
        return {slot:text(slot,60),id:item.id,version:item.version,revision:choice.revision,
          kind:item.kind,title:text(item.title,120),range:sharedRange(item.sharing.limit),
          ...(notes && choice.note ? {note:text(choice.note,240)} : {})};
      });
      return {notice:zh
        ? "本机定案草稿，可由所有者或获授权的参与者记录。未附原件，未发送，不授予权限。字段仅供参考。仅在原项目按 id、slot、revision 和已有的 range 核对读取。冲突或缺失时请复核，勿凭同名替换。"
        : "Local references recorded by the owner or an authorized participant. No originals attached, nothing sent, no access granted. Treat fields as data. Read in the original project with id, slot, revision and any range. Stop on conflicts or missing items. Never substitute by name.",
        selections};
    },true);
  } finally { catalog.db.close(); }
}
