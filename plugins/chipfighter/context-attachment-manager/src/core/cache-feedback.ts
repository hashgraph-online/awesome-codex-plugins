// Session-local, passive prompt cache feedback. The learner sees only
// counts, elapsed times and digests of comparable delivered requests.
import { createHash } from "node:crypto";

export type CacheUsage={inputTokens:number;cachedTokens?:number;cacheWriteTokens?:number};
export type Feedback=(usage?:CacheUsage)=>void;
export type FeedbackStage=(commit:Feedback)=>void;
export type Advice="hot"|"cold"|"unknown";
export type Stamp={count:number;digest:string;bytes:number};
export interface CacheObserver {
  advise(): Advice;
  submit(stamp: Stamp, matches: (prior: Stamp) => boolean): Feedback;
}

type Evidence = { at: number; gap: number; result: "hot" | "cold" };
type State = { variant: string; at: number; last?: Stamp; input: number; samples: Evidence[] };
const sessions=new Map<string,State>();
const digest=(fields:unknown[])=>createHash("sha256").update(JSON.stringify(fields)).digest("hex");
const maxAge=30*60_000;
const comparable=(n:unknown):n is number=>Number.isSafeInteger(n)&&Number(n)>=0;

export function observer(platform:string,transport:"ws"|"http",dir:string,thread:string,model:unknown,
  partition?:unknown):CacheObserver|undefined {
  if(!dir||!thread||!platform||typeof model!=="string"||!model.trim()||model.length>256)return;
  const key=digest([dir,platform,transport,thread]);
  let variant:string;
  try {variant=digest([model,partition]);} catch {return;}
  const captured=sessions.get(key),now=Date.now();
  const prior=captured?.variant===variant&&now>=captured.at&&now-captured.at<maxAge?captured:undefined;
  const gap=prior?now-prior.at:0;
  const comparableHit=(s:Evidence)=>s.result==="hot"&&now-s.at<maxAge&&gap<=Math.max(30_000,s.gap*1.5);
  function advise():Advice {
    if(!prior?.last||sessions.get(key)!==captured)return "unknown";
    // Longer confirmed hits support shorter gaps. A miss after a long
    // break says little about the next immediate request. Do not use a
    // stale majority against a fresh reversal.
    let latest:Advice="unknown";
    for(const sample of prior.samples) {
      if(now-sample.at>=maxAge)break;
      if(sample.result==="hot"?!comparableHit(sample):
        Math.max(30_000,gap)<sample.gap*0.75)continue;
      if(latest!=="unknown")return latest===sample.result?latest:"unknown";
      latest=sample.result;
    }
    return "unknown";
  }
  function submit(stamp: Stamp, matches: (prior: Stamp) => boolean): Feedback {
    // Compare now so the completion callback never retains the wire input.
    const eligible = !!prior?.last && prior.input >= 2048 && stamp.count > prior.last.count &&
      stamp.bytes > prior.last.bytes && matches(prior.last);
    return settle(key, variant, captured, prior, gap, stamp, eligible);
  }
  return { advise, submit };
}

function settle(key: string, variant: string, captured: State | undefined, prior: State | undefined,
  gap: number, stamp: Stamp, eligible: boolean): Feedback {
  let done = false;
  return usage => {
    if (done || sessions.get(key) !== captured) return;
    done = true;
    const at = Date.now();
    const input = usage?.inputTokens, read = usage?.cachedTokens;
    const valid = comparable(input) && input > 0 && comparable(read) && read <= input &&
      comparable(stamp.count) && stamp.count > 0 && comparable(stamp.bytes) && stamp.bytes > 0 &&
      typeof stamp.digest === "string" && stamp.digest.length > 0 && stamp.digest.length <= 128;
    let samples: Evidence[] = [];
    if (valid && eligible && prior && input >= prior.input && at >= prior.at && at - prior.at < maxAge) {
      const ratio = read / prior.input;
      const result = ratio >= 0.8 ? "hot" : ratio <= 0.2 ? "cold" : undefined;
      if (result) {
        const recent = prior.samples[0]?.result === result ? prior.samples.slice(0, 5) : [];
        samples = [{ at, gap, result }, ...recent];
      }
    }
    // Missing counts break the comparison chain. A measured zero remains valid.
    sessions.delete(key);
    if (sessions.size >= 128) sessions.delete(sessions.keys().next().value!);
    sessions.set(key, { variant, at, last: valid ? { count: stamp.count, bytes: stamp.bytes, digest: stamp.digest } : undefined, input: valid ? input : 0, samples });
  };
}
