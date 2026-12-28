// Browser-only previews share the same renderer as authorized project reads.
// The controller owns media URLs and cancels work when a pane changes.
export function createPreview({api, t, el, row, meta, hint, button, options, field, input, rangeText, size, claudeAudio}) {
  const mb = 1024 ** 2;
  return function mount(v, body, parentSignal, alignScope) {
    const workspace = el("div","viewer");
    const limited = !!v.sharing.limit;
    const scope = options(el("select","scope"),t("预览范围","Preview scope"), [
      ["shared", t("共享范围 · ","Shared range · ") + rangeText(v)],
      ["owner",t("管理员 · 完整版本","Owner · Full version")],
    ], limited ? "shared" : "owner", renderView);
    if (limited) body.append(scope);
    else if (alignScope) {
      body.append(el("div","meta full", t("管理员 · 完整版本","Owner · Full version")));
    }
    body.append(workspace);
    let request;
    function renderView() {
      request?.abort();
      request = new AbortController();
      const signal = AbortSignal.any([parentSignal,request.signal]);
      const shared = scope.value === "shared";
      const frame = el("div","frame");
      workspace.replaceChildren(frame);
      if (v.kind === "audio" || v.kind === "video") excerpt(v, workspace, signal, shared);
      else if (v.kind === "pdf" || v.kind === "log") paged(v, workspace, frame, signal, shared);
      else {
        const show = () => loadImage(frame, v, signal);
        if (v.bytes <= 16 * mb) show();
        else frame.append(button(t("加载预览","Load preview") + " · " + size(v.bytes), show));
      }
    }
    renderView();
  };
  function objectUrl(blob, signal) {
    const url = URL.createObjectURL(blob);
    signal.addEventListener("abort", () => URL.revokeObjectURL(url), {once:true});
    return url;
  }
  function partUrl(part, signal) {
    const bytes = typeof Uint8Array.fromBase64 === "function" ? Uint8Array.fromBase64(part.data)
      : Uint8Array.from(atob(part.data), c => c.charCodeAt(0));
    return objectUrl(new Blob([bytes],{type:part.mimeType}),signal);
  }
  function showPreviewError(frame, retry) {
    frame.replaceChildren(hint(t("无法预览。可重试或导出后查看。","Preview unavailable. Retry or export the file.")), button(t("重试","Retry"), retry));
  }
  async function loadImage(frame, v, signal) {
    const fail = () => showPreviewError(frame, () => loadImage(frame, v, signal));
    frame.replaceChildren(t("正在加载…","Loading…"));
    try {
      const result = await api("preview", {id:v.id}, signal);
      if (signal.aborted) return;
      const image = el("img");
      zoomable(image, frame, v.title);
      image.onerror = fail;
      image.src = partUrl(result.parts[0],signal);
      frame.replaceChildren(image);
    } catch { if (!signal.aborted) fail(); }
  }
  function zoomable(image, frame, label) {
    frame.classList.remove("zoom");
    image.alt = label;
    image.tabIndex = 0;
    image.ariaLabel = label + t("，按回车切换缩放", ", press Enter to zoom");
    image.onclick = () => frame.classList.toggle("zoom");
    image.onkeydown = e => { if (e.key === "Enter") image.click(); };
  }

  // Keep the owner's full view separate from the range the server applies
  // to shared requests. Never fetch the full movie to sample a few frames.
  function excerpt(v, workspace, signal, shared) {
    const video = v.kind === "video", limit = shared ? v.sharing.limit : null;
    const start = input("number", limit?.start ?? 0), end = input("number");
    start.min = String(limit?.start ?? 0);
    end.min = ".001";
    if (limit) {
      start.max = String((Math.round(limit.end*1000)-1)/1000);
      end.max = String(limit.end);
    }
    start.step = end.step = ".001";
    end.required = false;
    end.placeholder = t("自动","Auto");
    const times = row(field(t("起点（秒）","Start (s)"),start),field(t("终点（秒，不含）","End (s, exclusive)"),end));
    const controls = el("form","clip", times);
    const frames = input("number",8);
    frames.min = "1";
    frames.max = "8";
    const track = options(el("select"),t("音轨","Audio"),[
      ["auto",t("自动","Auto")], ["none",t("仅画面","No audio")],
      ...Array.from({length:16},(_,i) => [String(i), t("音轨 ","Stream ") + i]),
    ],"auto", () => {});
    if (video) controls.append(row(field(t("画面数（1–8）","Frames (1–8)"),frames), field(t("音轨","Audio stream"),track)));
    const run = button(t("预览片段","Preview clip"), null);
    run.type = "submit";
    const actions = row(run);
    const result = el("div","excerpt");
    result.setAttribute("aria-live","polite");
    controls.append(hint(video ? t("每次最多 15 秒。多音轨视频请指定流编号。","Up to 15 seconds. Select a stream for multi-track video.") : t("每次最多 15 秒。","Up to 15 seconds per preview.")), actions);
    workspace.replaceChildren(controls,result);
    let request;
    function reset() {
      request?.abort();
      result.replaceChildren();
      run.disabled = false;
    }
    controls.oninput = reset;
    controls.onsubmit = e => {
      e.preventDefault();
      const view = {start:start.valueAsNumber};
      if (end.value) {
        view.end = end.valueAsNumber;
        if (view.end <= view.start || Math.round(1000 * (view.end-view.start)) > 15000) {
          result.replaceChildren(hint(t("终点须晚于起点，间隔不超过 15 秒。","Choose a positive interval of up to 15 seconds.")));
          return;
        }
      }
      if (video) {
        view.frames = frames.valueAsNumber;
        if (track.value === "none") view.sound = false;
        else if (track.value !== "auto") view.track = Number(track.value);
      }
      load(view);
    };
    async function load(view) {
      reset();
      request = new AbortController();
      const pending = AbortSignal.any([signal,request.signal]);
      run.disabled = true;
      result.replaceChildren(row(hint(t("正在生成预览…","Preparing preview…")), button(t("取消","Cancel"), reset, "quiet")));
      try {
        const data = await api("preview",{id:v.id,view,shared},pending);
        if (pending.aborted) return;
        result.replaceChildren();
        const {times = [], start:from, end:to} = data.media;
        if (limit && (times.some(n => n < limit.start || n >= limit.end) || from < limit.start || to > limit.end)) {
          result.append(hint(t("共享范围有变化，请刷新后核对。","Sharing changed. Refresh to review the new range.")));
          return;
        }
        presentClip(v, data, result, pending);
        if (data.next?.start !== undefined && (!limit || data.next.start < limit.end)) result.append(button(t("下一段","Next clip"), () => {
          start.value = data.next.start;
          end.value = "";
          controls.requestSubmit();
        }));
      } catch (error) {
        if (pending.aborted) return;
        if (error?.tracks?.length) {
          result.replaceChildren(hint(t("选择可用音轨","Select an available stream")),row(...error.tracks.map(i =>
            button(t("音轨 ","Stream ") + i, () => { track.value = i; controls.requestSubmit(); }))));
        } else result.replaceChildren(hint(video
          ? t("无法预览。请检查时间、音轨编号和 FFmpeg，或选择「仅画面」。","Check the interval, stream index and FFmpeg, or select No audio.")
          : t("无法试听。请检查时间和音频格式。MP3 需要 FFmpeg。","Check the interval and audio format. MP3 requires FFmpeg.")));
      } finally {
        if (!pending.aborted) run.disabled = false;
      }
    }
  }
  function presentClip(v, data, result, signal) {
    const pictures = data.parts.filter(p => p.type === "image");
    const sound = data.parts.find(p => p.type === "audio");
    const {times = [], stream, start, end, rate, channels} = data.media;
    if (pictures.length !== times.length || (!pictures.length && !sound)) throw "unavailable";
    if (pictures.length) {
      const grid = el("div","stills");
      for (const [index, part] of pictures.entries()) {
        const image = el("img");
        const time = times[index] + " s";
        const frame = el("div","frame",image);
        zoomable(image, frame, v.title + " · " + time);
        image.src = partUrl(part, signal);
        grid.append(el("figure","",frame,el("figcaption","meta",time)));
      }
      result.append(grid);
    }
    if (sound) {
      const player = el("audio");
      player.controls = true;
      player.ariaLabel = v.title;
      signal.addEventListener("abort", () => player.pause(), {once:true});
      player.src = partUrl(sound,signal);
      result.append(meta(t("音轨 ","Stream ") + stream + " · " + start + "–" + end + " s · " + rate + " Hz · " + channels + t(" 声道"," ch")),player);
      if (v.sharing.hosts.includes("claude")) result.append(hint(claudeAudio()));
    } else result.append(hint(t("本次预览不含声音。","No audio in this preview.")));
  }
  function paged(v, body, frame, signal, shared) {
    const pdf = v.kind === "pdf", step = pdf ? 1 : 200;
    const limit = shared ? v.sharing.limit : null;
    const first = limit?.page ?? limit?.firstLine ?? 1, last = limit?.page ?? limit?.lastLine;
    const position = input("number", first);
    position.min = String(first);
    if (last) position.max = String(last);
    position.ariaLabel = pdf ? t("页码", "Page") : t("起始行","First line");
    const prev = button(pdf ? t("上一页","Previous") : t("上一段","Previous"), () => load(position.valueAsNumber - step));
    const next = button(pdf ? t("下一页","Next") : t("下一段","Next"), () => load(position.valueAsNumber + step));
    let request;
    async function load(n) {
      if (!Number.isSafeInteger(n)) return;
      n = Math.max(first,n);
      request?.abort();
      request = new AbortController();
      const pending = AbortSignal.any([request.signal, signal]);
      position.value = n;
      prev.disabled = n === first;
      next.disabled = true;
      frame.replaceChildren(t("正在加载…","Loading…"));
      try {
        const view = pdf ? {page:n} : {firstLine:n};
        const result = await api("preview", {id:v.id,view,shared}, pending);
        if (pending.aborted) return;
        const part = result.parts[0];
        if (pdf && part?.type === "image") {
          const image = el("img");
          zoomable(image, frame, v.title + " · " + n);
          image.src = partUrl(part,pending);
          frame.replaceChildren(image);
        } else if (!pdf && part?.type === "text") {
          // Do not present a wider range as a restricted preview if another
          // owner edit changed the grant after this page fetched its state.
          if (last && part.text.replace(/\n$/,"").split("\n").length > last-n+1) {
            frame.replaceChildren(hint(t("共享范围有变化，请刷新后核对。","Sharing changed. Refresh to review the new range.")));
            return;
          }
          frame.replaceChildren(el("pre","", part.text));
        }
        else throw "unsupported";
        next.disabled = !pdf && (!result.next || (last && result.next.firstLine > last));
      } catch { if (!pending.aborted) showPreviewError(frame, () => load(n)); }
    }
    position.onchange = () => { if (position.reportValidity()) load(position.valueAsNumber); };
    if (!pdf || !shared) body.append(row(prev, el("label","row", position.ariaLabel, position), next));
    if (v.bytes <= 16 * mb) load(first);
    else frame.append(button(t("加载预览","Load preview"), () => load(first)));
  }
}
