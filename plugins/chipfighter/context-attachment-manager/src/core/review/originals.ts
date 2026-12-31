// Pending comments keep their original ordinals even after a different
// draft wins. That alone never offers the old pictures to the model.
import { norm, numberOf } from "./parse-text.ts";
import type { ReviewState } from "./types.ts";

const compare = /对比|比较|并排|区别|差异|\b(?:compare|comparison|both|side by side|difference|versus|vs)\b/;
const ordinal = /第\s*([一二三四五六七八九十\d]+)\s*[张版稿幅]|\b(?:version|image|draft|picture|v)\s*#?([1-9]\d*)\b|\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th))(?= (?:one|image|version|picture|draft|design|and|vs)\b)/g;

export function reviewOriginals(state:ReviewState,text:string) {
  if (state.cleared || state.uncertain && !state.taskUncertain) return [];
  const s=norm(text);
  const ids=new Set<number>();
  for (const match of s.matchAll(ordinal)) {
    const n=numberOf(match.slice(1).find(Boolean)!);
    if (n) ids.add(n-1);
  }
  const selected=state.choice ?? state.focus;
  if (compare.test(s)) {
    if (selected!==null && (ids.size<2 || /定稿|选中|选的|\b(?:picked|selected|approved|chosen)\b/.test(s)))
      ids.add(selected);
    if (ids.size<2 && state.pictures.length===2) {ids.add(0);ids.add(1);}
  } else if (selected!==null && (!ids.size || /定稿|选中|选的|\b(?:picked|selected|approved|chosen)\b/.test(s))) {
    return state.pictures[selected]?.supported ? [selected] : [];
  } else if (ids.size>1) return [];
  if (ids.size>8 || [...ids].some(i=>!state.pictures[i]?.supported)) return [];
  return [...ids];
}
