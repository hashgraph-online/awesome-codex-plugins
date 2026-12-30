// A transport retry repeats an existing receipt. Only newly delivered
// groups count toward the user's current turn, regardless of client.
import { readLoop, READ_HISTORY } from "../read-loop.ts";

export class ReferenceReads {
  private calls=new Map<string,string>();
  private history:string[]=[];

  allow(call:string,marker:string,refs:readonly string[],uniqueMarker=false) {
    const prior=this.calls.get(call);
    if (prior!==undefined) return prior===marker;
    if (this.calls.size>=20 || uniqueMarker && [...this.calls.values()].includes(marker)) return false;
    return !readLoop(this.history,refs.join(","));
  }

  record(call:string,marker:string,refs:readonly string[]) {
    if (this.calls.has(call)) return;
    this.calls.set(call,marker);
    this.history.push(refs.join(","));
    if (this.history.length>READ_HISTORY) this.history.shift();
  }
}
