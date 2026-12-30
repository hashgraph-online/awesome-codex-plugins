// Loaded only for explicit same-machine collaboration. The existing selection,
// proxy and pairwise PNG flow are independent of the shared catalog.
import { ProjectStore } from "./core/project/store.ts";
import { sharedRange } from "./core/project/policy.ts";
import { ProjectError, type ProjectIdentity } from "./core/project/types.ts";
import { projectIdentity } from "./project-identity-rpc.ts";
import type { Json } from "./mcp-core.ts";
import type { Desktop } from "./project-contract.ts";
export { projectTools, type Desktop } from "./project-contract.ts";

const text = (data: unknown) => ({type:"text",text:JSON.stringify(data)});
export async function runProjectTool(store: ProjectStore, who: ProjectIdentity, name: string, args: Json) {
  switch (name) {
    case "cam_project_list": {
      const listed = store.list(who,args);
      const selected = new Set(listed.decisions.map(d=>d.id));
      const versions = listed.versions.map(v=>v.limit && selected.has(v.id) ? {...v,range:sharedRange(v.limit)} : v);
      return {content:[text({...listed,versions})]};
    }
    case "cam_project_read": {
      const {id,...options} = args;
      const proof = who.host === "antigravity" ? store.audioProof(who,id,options) : null;
      const {parts,...info} = await store.read(who,id,options);
      if (proof && parts.some(p=>p.type === "audio")) {
        if (proof !== store.audioProof(who,id,options)) throw new ProjectError("access","Project access changed.");
        return {content:[text({id,...info,audioDelivery:"pending",projectAudio:proof}),...parts]};
      }
      if (who.host === "claude" && parts.some(p=>p.type === "audio")) {
        info.summary += " Claude Code saves the WAV as a local attachment. The reference alone contains no audible audio.";
        return {content:[text({id,...info,audioDelivery:"client-file"}),...parts]};
      }
      return {content:[text({id,...info}),...parts]};
    }
    case "cam_project_decide":
      return {content:[text(store.decide(who,args as Parameters<ProjectStore["decide"]>[1]))]};
    case "cam_project_publish": {
      const {sharing,...revision} = await store.publish(who,args as Parameters<ProjectStore["publish"]>[1]);
      return {content:[text(revision)]};
    }
    default: throw new ProjectError("invalid","Unknown project tool.");
  }
}

export async function callProjectTool(port: number, root: string, host: Desktop, name: string, args: Json, meta?: Json) {
  try {
    const who = await projectIdentity(port,root,host,name,args,meta);
    if (!who) throw new ProjectError("identity","A verified main session in a local project is required.");
    using store = new ProjectStore(root,who.project);
    return await runProjectTool(store,who,name,args);
  } catch (error) {
    const safe = error instanceof ProjectError ? error : new ProjectError("unavailable","The project operation could not be completed.");
    return {isError:true,content:[text({code:safe.code,message:safe.message})]};
  }
}
