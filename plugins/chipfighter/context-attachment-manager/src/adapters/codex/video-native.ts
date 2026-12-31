// Presence is a veto on extra media, never evidence of support, permission,
// complete coverage, or a downloadable file. Ignore prose and tool source.
type Json = Record<string, any>;

// Request and rollout readers can leave URLs and large strings on getters.
const field = (row: Json, key: string | number) => Object.getOwnPropertyDescriptor(row, key)?.value;
const videoType = /(?:^|_)video(?:_|$)/;
const videoReader = /^(?:(?:mcp__)?(?:codex_apps__)?video_understanding__?)?(?:video_read|read_video|video_view)$/;

function nativeRow(row: Json, mixed = true) {
  const kind = field(row, "type");
  if (kind === "function_call" || kind === "custom_tool_call" || kind === "mcp_call") {
    const name = field(row, "name");
    if (typeof name === "string" && videoReader.test(name)) return true;
  }
  // A flat host result can expose both modalities without a video type.
  // Keep the whole result together. Independent screenshots in other rows
  // are still images, including when their bytes match one of these frames.
  let picture = false, sound = false;
  const pending = [row];
  while (pending.length) {
    const part = pending.pop()!;
    const type = field(part, "type");
    if (typeof type === "string" && videoType.test(type)) return true;
    if (Object.hasOwn(part, "video_url") || Object.hasOwn(part, "video_id")) return true;
    if (Object.hasOwn(part, "frames") && (Object.hasOwn(part, "audio") || Object.hasOwn(part, "tracks"))) return true;
    if (type === "input_file") {
      const data = field(part, "file_data");
      if (typeof data === "string" && /^data:video\//i.test(data)) return true;
    }
    for (const key of ["mime_type", "mimeType", "media_type", "content_type"]) {
      const mime = field(part, key);
      if (typeof mime === "string" && /^video\//i.test(mime)) return true;
    }
    if (type === "input_image" || type === "output_image" || type === "image" || Object.hasOwn(part, "image_url")) {
      if (Object.hasOwn(part, "timestamp_seconds")) return true;
      picture = true;
    }
    if (type === "input_audio" || type === "output_audio" || type === "audio" || Object.hasOwn(part, "audio_url")) sound = true;
    if (mixed && picture && sound) return true;
    for (const key of ["content", "output", "frames", "audio", "tracks", "pages"]) {
      const child = field(part, key);
      if (Array.isArray(child)) {
        for (let i = 0; i < child.length; i++) {
          const value = field(child, i);
          if (value && typeof value === "object") pending.push(value);
        }
      } else if (child && typeof child === "object") pending.push(child);
    }
  }
  return false;
}

// Preserve the existing policy for an explicit sequence of independent
// Code Mode image()/audio() outputs. Only bare calls on separate values,
// in exactly the recorded order, qualify. No evaluation or media access.
function separateDisplays(call: Json | undefined, row: Json) {
  if (!call || typeof call!=="object" || field(call,"type")!=="custom_tool_call" ||
      field(call,"name")!=="exec" || field(row,"type")!=="custom_tool_call_output" ||
      !field(call,"call_id") || field(call,"call_id")!==field(row,"call_id")) return false;
  const source=field(call,"input"), output=field(row,"output");
  if (typeof source!=="string" || source.length>8192 || !Array.isArray(output) || nativeRow(row,false)) return false;
  const actions=source.trim().replace(/;$/,"").split(";");
  let count=0;
  for(let i=0;i<output.length;i++){
    const part=field(output,i);
    if(!part||typeof part!=="object")return false;
    const type=field(part,"type");
    if(type==="input_text")continue;
    const match=/^\s*(audio|image)\s*\(\s*[$a-zA-Z_][$\w]*\s*\)\s*$/.exec(actions[count++]??"");
    if(!match||type!=="input_"+match[1])return false;
  }
  return count>1&&count===actions.length;
}

export function containsNativeVideo(input: Json[]): boolean {
  for (let i = 0; i < input.length; i++) {
    const row = field(input, i);
    if (row && typeof row === "object" && nativeRow(row)) return true;
  }
  return false;
}

// Include every page, even a text-only continuation, and the original call.
// Missing, conflicting or repeated IDs do not authorize splitting an output.
export function nativeVideoPositions(input: Json[]) {
  const positions = new Set<number>(), calls = new Set<string>();
  for (let i = 0; i < input.length; i++) {
    const row = field(input, i);
    if (!row || typeof row !== "object" || !nativeRow(row) ||
        (i>0 && separateDisplays(field(input,i-1),row))) continue;
    positions.add(i);
    const id = field(row, "call_id");
    if (typeof id === "string" && id) calls.add(id);
  }
  if (calls.size) for (let i = 0; i < input.length; i++) {
    const row = field(input, i);
    if (row && typeof row === "object" && calls.has(field(row, "call_id"))) positions.add(i);
  }
  return positions;
}

// Trust either side to veto splitting a result. A replay may omit a call or
// drop a field. Only occurrence keys carry across the two sets of positions.
export function nativeVideoImageKeys(input: Json[], refs: { item: number; key: string }[], recorded?: ReadonlySet<string>) {
  if (!refs.length) return recorded;
  const positions = nativeVideoPositions(input);
  if (!positions.size) return recorded;
  const keys = new Set(recorded);
  for (const ref of refs) if (positions.has(ref.item)) keys.add(ref.key);
  return keys.size ? keys : undefined;
}
