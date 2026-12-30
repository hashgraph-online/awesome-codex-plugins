// Lists what a page shows, so that two versions of it can be compared. compare_visit.py runs it and pins this file by its digest.
// The first call in a page gives every element. Later ones give those in sight that are new or no longer as they were then. `wrote` is what `design_wrote.js` holds, and `source` and `stale`
// are what that asks for. `base` is what the site's address has after its host. A call for the `opening` of a page, before anybody scrolls it, does not count as the first. One for its `ending` comes last.
(wrote, source = "", stale = [], meant = [], base = "", opening = false, ending = false) => {
  const INHERITED =
      "color font-family font-size font-weight font-style font-stretch font-variant font-feature-settings font-variation-settings line-height letter-spacing word-spacing " +
      "text-transform text-align text-indent text-shadow text-wrap text-underline-offset white-space word-break overflow-wrap hyphens list-style-type list-style-position list-style-image " +
      "border-collapse border-spacing direction writing-mode tab-size color-scheme accent-color",
    OWN =
      "background-color background-image border border-radius outline box-shadow opacity filter backdrop-filter mix-blend-mode clip-path mask-image rotate scale " +
      "text-decoration text-overflow object-fit object-position display position float flex-direction flex-wrap flex-grow flex-shrink order justify-content align-items align-content " +
      "justify-items align-self justify-self grid-auto-flow grid-area overflow z-index box-sizing vertical-align aspect-ratio column-count column-width column-rule column-span clear zoom appearance " +
      "table-layout border-image -webkit-line-clamp shape-outside picture ink rows cols title options besides rest",
    // As they are written, for a share of the page or `auto` says more than the pixels it comes to.
    WRITTEN = "transform translate padding margin inset width height min-width min-height max-width max-height flex-basis row-gap column-gap grid-template-columns grid-template-rows",
    SIDES = ["top", "right", "bottom", "left"],
    SKIP = ["script", "style", "noscript", "template", "link", "meta", "title", "base", "br", "wbr", "source", "track", "param", "map", "head"],
    DRAWN = ["img", "svg", "canvas", "video", "iframe", "object", "embed", "input", "select", "textarea", "meter", "progress"],
    INK = "fill stroke stroke-width stroke-linecap stroke-linejoin fill-opacity stroke-opacity stop-color stop-opacity font-size font-family font-weight".split(" "),
    SHAPE = "stroke-dasharray stroke-dashoffset opacity fill-rule display visibility transform text-anchor filter clip-path mask offset-distance d x y width height cx cy r rx ry".split(" "),
    SIZED = /^(?:c?[xy]|r[xy]?|width|height)$/,  // Which a chart gives as a share of its room.
    LENT = ["filter", "backdrop-filter", "clip-path", "mask-image"],  // What an element may take from a definition elsewhere on the page.
    MUTE = /^(class|id|style|role|focusable|tabindex|(data|aria|xmlns)\b.*)$/;
  const names = [INHERITED, OWN, WRITTEN].map(list => list.split(" "));
  // What earlier calls found stays with the page, in the world this runs in.
  const kept = (globalThis.nicodeenSeen ??= { numbers: new WeakMap(), count: 0, from: new Map(), looks: new Map(), first: null, known: new Set(), wrote: wrote(source, stale, names.flat()), told: 0 }),
    first = !kept.first, { stir, digest, its } = kept.wrote;
  if (first) kept.first = new Map();
  kept.wrote.begin();
  const root = document.documentElement,
    scroller = document.scrollingElement ?? root, // A page of the old kind may name none.
    READER = [document.body, ...document.querySelectorAll("body *")]
      .filter(el => el && el.scrollHeight > el.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(el).overflowY) && el.clientHeight > innerHeight * 0.5 && el.clientWidth > innerWidth * 0.4)
      .sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0],
    reader = scroller.scrollHeight > innerHeight + 2 || !READER ? scroller : READER;
  const kids = el => [...its(el, "children")], clean = text => String(text ?? "").replace(/\s+/g, " ").trim(),
    fits = el => meant.reduce((bits, one, index) => el.closest(one) ? bits + 2 ** index : bits, 0);
  const cut = text => (text.length <= 600 ? text : `${text.slice(0, 600)}… ${digest(location.port ? text.replaceAll(location.host, "") : text)}`);
  const here = address => String(address ?? "").replaceAll(location.origin + base, "").replaceAll(location.origin, "").replace(/blob:[^"') ]*/g, "blob:"); // Two versions may lie at two addresses.
  const round = value => Math.round(value * 100) / 100;
  const shorthand = ([t, r, b, l]) => (r === l ? (t === b ? (t === r ? t : `${t} ${r}`) : `${t} ${r} ${b}`) : `${t} ${r} ${b} ${l}`);
  const drawn = el => DRAWN.includes(el.localName);
  const typed = el => {
    if (el.type === "password") return "•".repeat(el.value.length);
    if (["checkbox", "radio"].includes(el.type)) return el.checked ? "✓" : "";
    if (el.localName === "select") return [...el.selectedOptions].map(one => one.label).join(", ");
    return el.type === "range" ? share((el.value - (el.min || 0)) / ((el.max || 100) - (el.min || 0))) : ["file", "hidden"].includes(el.type) ? "" : (el.value || el.placeholder).replace(/\n/g, " ↵ ");
  };
  const share = part => (Number.isFinite(part) ? `${round(part * 100)}%` : ""), gauge = el => (el.localName === "meter" ? share((el.value - el.min) / (el.max - el.min)) : el.position < 0 ? "" : share(el.position));
  // Where somebody has words go on in the next line is part of them, and so is a space that holds two together, or a thinner one. An empty line before or after them, or where there are none, only makes room.
  const keeps = el => getComputedStyle(el).getPropertyValue("white-space-collapse") !== "collapse",
    spaced = text => { const all = text.replace(/[ \t\n\r\f]+/g, " ").replace(/^ | $/g, ""); return /\S/.test(all) ? all : ""; },
    all = el => spaced([...el.childNodes].map((node, _, { length }) => (node.nodeType === 3 ? (length === 1 && /^\s*\u00a0\s*$/.test(node.data) ? "↵" : node.data.includes("\n") && keeps(el) ? node.data.replace(/\n/g, " ↵ ") : node.data) : node.localName === "br" && getComputedStyle(node).display !== "none" ? " ↵ " : " ")).join("")),
    text = el => all(el).replace(/^(?:↵ ?)+|(?: ?↵)+$/g, ""), empty = el => all(el).split("↵").length - text(el).split("↵").length;
  const words = el =>
    cut(["input", "select", "textarea"].includes(el.localName) ? clean(typed(el))
      : el.localName === "svg" ? clean([...el.querySelectorAll("text")].map(one => one.textContent).join(" "))
        : ["progress", "meter"].includes(el.localName) ? gauge(el) : drawn(el) ? clean(here(el.currentSrc || el.src || el.data)) : text(el));
  // What no rule says of an element: how many cells it takes up, from where it counts, and the empty lines in it.
  const besides = el => [...["td", "th", "ol", "li"].includes(el.localName) ? ["colspan", "rowspan", "start", "value", "reversed"].filter(name => el.hasAttribute(name)).map(name => `${name}: ${el.getAttribute(name) || "yes"}`) : [], ...!drawn(el) && empty(el) ? [`empty lines: ${empty(el)}`] : []];
  // What an element draws by its own account: the parts of a drawing with their ink, but not what they take from the text around it, or the size of a picture before anything stretches it.
  // A part that holds a piece of page is read as one.
  const address = part => part.getAttribute("href") ?? part.getAttribute("xlink:href") ?? "", whole = href => { try { return here(new URL(href, document.baseURI)); } catch { return href; } };
  const parts = (el, known = new Set([el])) => [...el.querySelectorAll("*")].filter(part => !part.closest("foreignObject")).flatMap(part => {
    const other = part.localName === "use" && document.getElementById(address(part).replace("#", ""));
    return other && !known.has(other) ? [part, ...parts(other, known.add(other))] : [part];
  });
  // A part's shape, its ink with whatever else a rule gives it but what is as in the text around, and all of that ink: first that of its lines, then that of its letters.
  // What it takes from a definition, such as a gradient, goes to the set of what was `lent`.
  const strokes = (part, around, lent) => {
    const s = getComputedStyle(part), shape = [part.localName], ink = [[], []], all = [[], []], given = name => (/^(fill|stroke|stop-color)$/.test(name) ? s.color : name.startsWith("font-") && around.getPropertyValue(name));
    for (const name of [...INK, ...SHAPE]) {
      const own = part.getAttribute(name) ?? "", value = SIZED.test(name) ? written(s, part.computedStyleMap(), name) : s.getPropertyValue(name), says = value.replace(/url\((?:"#(.*?)")?.*?\)/g, (_, id) => { if (id) lent.add(id); return "url"; }), inked = INK.includes(name) || !(part.hasAttribute(name) || part.style?.getPropertyValue(name));
      if (!inked) { shape.push(says); continue; }
      const kind = Number(name.startsWith("font-"));
      ink[kind].push(value === given(name) ? "" : says);
      all[kind].push(says);
    }
    // An id is another one after the next build, and what lies behind it is among the parts.
    for (const { name, value } of part.attributes) if (!MUTE.test(name) && !INK.includes(name)) shape.push(`${name}=${name.endsWith("href") ? value.replace(/^#.*|^[^#]*(?=#)/, "") : value}`);
    if (part.localName !== "use" && address(part)[0] === "#") lent.add(address(part).slice(1));
    return [shape, ink[0], all[0], ink[1], all[1]].map(one => one.join());
  };
  // How the definitions look that were `lent`, with those that these take something from, but for what an element holds itself.
  const borrowed = (lent, around, el) => {
    const found = [];
    for (const id of lent) { const one = document.getElementById(id); if (one && !el?.contains(one)) for (const part of [one, ...parts(one)]) found.push(strokes(part, around, lent)); }
    return found;
  };
  // Whether a part is put away for now. What others draw with is never in sight itself.
  const away = (part, el) => {
    if (part.closest("defs, symbol, clipPath, mask, marker, pattern, linearGradient, radialGradient, filter")) return false;
    if (getComputedStyle(part).visibility !== "visible") return true;
    for (let one = part; one && one !== el; one = one.parentElement) if (getComputedStyle(one).display === "none") return true;
    return false;
  };
  // A canvas by the very dots on it, where a page lets us read them. A graphics card may set those of WebGL a shade apart, and one without any may not be drawn yet: nobody knows about these.
  const dots = el => {
    try {
      const pen = new OffscreenCanvas(el.width, el.height).getContext("2d", { willReadFrequently: true });
      pen.drawImage(el, 0, 0);
      const found = new Uint32Array(pen.getImageData(0, 0, el.width, el.height).data.buffer);
      let sum = found.length;
      for (const one of found) sum = stir(sum, one);
      return found.every(one => one === found[0]) || !el.getContext("2d") ? "?" : (sum >>> 0).toString(36);
    } catch { return "?"; }
  };
  const picture = (el, lent) => {
    if (el?.localName === "svg") {
      const every = parts(el), all = every.length > 4000 ? every : every.filter(part => !away(part, el)), around = getComputedStyle(el), files = all.filter(part => ["image", "feImage", "use"].includes(part.localName)).map(address).filter(href => !/^(#|data:|$)/.test(href));
      const drawn = all.length > 4000 ? [[el.innerHTML]] : all.map(part => strokes(part, around, lent)).concat(borrowed(lent, around, el));
      const inks = which => { const all = drawn.map(part => part[which]); return `${digest([...new Set(all)].sort().join("\n"))}+${digest(all.join("\n"))}`; };  // Which there are, and which part has which.
      return [[digest([el.getAttribute("viewBox"), el.getAttribute("preserveAspectRatio"), ...drawn.map(([shape]) => shape)].join("\n")), ...new Set(files.map(whole))].join(" "), `${inks(1)}/${inks(2)};${inks(3)}/${inks(4)}`];
    }
    const [w, h] = { img: [el?.naturalWidth, el?.naturalHeight], video: [el?.videoWidth, el?.videoHeight], canvas: [el?.width, el?.height] }[el?.localName] ?? [];
    return [[...(w === undefined ? [] : [`${w} × ${h}`]), ...(el?.localName === "canvas" ? [dots(el)] : el?.localName === "video" && el.poster ? [cut(here(el.poster))] : el?.localName === "iframe" && el.srcdoc ? [digest(el.srcdoc)] : el?.localName === "input" && el.type === "image" ? [cut(here(el.src))] : []), ...(lent.size ? [digest(borrowed(lent, getComputedStyle(root)).map(([shape, lines, , letters]) => `${shape},${lines},${letters}`).join("\n"))] : [])].join(" "), ""];
  };
  // On how many lines an element's own words stand, where along them, how far down in its box, how wide each line is, and how far they stick out beside the box, and above or below it.
  const lines = (el, box, s) => {
    const range = document.createRange(), tops = [], ends = [], along = [], down = [], out = [0, 0];
    for (const node of el.childNodes)
      if (node.nodeType === 3 && node.data.trim()) {
        range.selectNodeContents(node);
        for (const r of range.getClientRects()) if (r.width) {
          let on = tops.findIndex(top => Math.abs(top - r.top) < r.height / 2);
          if (on < 0) { on = tops.push(r.top) - 1; ends.push([r.left, r.right]); }
          ends[on] = [Math.min(ends[on][0], r.left), Math.max(ends[on][1], r.right)];
          along.push(Math.round((r.left - box.left) * 10), Math.round(r.width * 10));
          down.push(Math.round((r.top - box.top) * 10));
          if (s.overflowX === "visible") out[0] = Math.max(out[0], box.left - r.left, r.right - box.right);
          if (s.overflowY === "visible") out[1] = Math.max(out[1], box.top - r.top, r.bottom - box.bottom);
        }
      }
    return [tops.length, digest(along.join()), digest(down.join()), ends.map(([from, to]) => round(to - from)).join(" "), ...out.map(round)];
  };
  // Where a part lies that a rule adds. One that is placed by hand says how far it is from the nearest box that was placed itself. Of any other nobody knows more than that it is where its holder is,
  // and how far it is moved from there.
  const PLACED = ["position", "transform", "translate", "rotate", "scale", "perspective", "filter", "backdrop-filter"];
  const lies = (el, s, r) => {
    const px = name => parseFloat(s.getPropertyValue(name)) || 0, turn = s.transform === "none" ? new DOMMatrix() : new DOMMatrix(s.transform);
    if (!/absolute|fixed/.test(s.position) || !/px/.test(s.left + s.top)) {
      const [x, y] = [["left", turn.e], ["top", turn.f]].map(([side, by]) => (s.position === "relative" ? px(side) : 0) + Math.min(0, px(`margin-${side}`)) + by);
      return [r.left + Math.min(0, x), r.top + Math.min(0, y), r.width + Math.abs(x), r.height + Math.abs(y)];
    }
    let home = el;
    while (home && !PLACED.some(name => !["none", "static"].includes(getComputedStyle(home).getPropertyValue(name)))) home = its(home, "parentElement") ?? home.getRootNode().host;
    const page = s.position === "fixed" || !home, around = page ? new DOMRect(s.position === "fixed" ? 0 : -scrollX, s.position === "fixed" ? 0 : -scrollY) : home.getBoundingClientRect(), by = (!page && around.width / home.offsetWidth) || 1;
    const [wide, high] = [["width", "left", "right"], ["height", "top", "bottom"]].map(([size, ...sides]) => px(size) + (s.boxSizing === "border-box" ? 0 : sides.reduce((sum, side) => sum + px(`padding-${side}`) + px(`border-${side}-width`), 0)));
    const [x, y] = [["left", "clientLeft"], ["top", "clientTop"]].map(([side, edge]) => px(side) + px(`margin-${side}`) + (page ? 0 : home[edge] ?? 0)), [a, b] = s.transformOrigin.split(" ").map(parseFloat);
    const spots = [[0, 0], [wide, 0], [0, high], [wide, high]].map(([i, j]) => turn.transformPoint({ x: i - a, y: j - b })), [left, right] = [Math.min, Math.max].map(end => x + a + end(...spots.map(spot => spot.x))), [top, bottom] = [Math.min, Math.max].map(end => y + b + end(...spots.map(spot => spot.y)));
    return [around.left + left * by, around.top + top * by, (right - left) * by, (bottom - top) * by];
  };

  // What comes before or after an element gives away only what its lengths come to, and how far it is moved without a unit.
  const written = (s, map, name) => {
    let value;
    try { value = map?.get(name)?.toString(); } catch { /* A length that cannot be written down as it is. */ }
    return value ?? s.getPropertyValue(name).replace(/^(matrix\((?:[^,]+, ){4})([^,]+), ([^)]+)\)$/, "$1$2px, $3px)");
  };
  const lengths = (s, map) => names[2].map(name =>
    name === "inset" ? (s.position === "static" ? "" : shorthand(SIDES.map(side => written(s, map, side))))
      : name === "padding" || name === "margin" ? shorthand(SIDES.map(side => written(s, map, `${name}-${side}`))) : written(s, map, name));
  // Everything that decides how an element looks, but what is the same without effect, such as the colour of no border, is left out.
  const look = (s, rest, map, el) => {
    const get = name => { const value = s.getPropertyValue(name); return value.includes("url(") ? here(value) : value; }, ink = get("color"), edge = (kind, side) => {
      const on = `${kind}${side && `-${side}`}`, style = get(`${on}-style`), width = get(`${on}-width`), colour = get(`${on}-color`);
      return style === "none" || style === "hidden" || width === "0px" ? "none" : `${width} ${style} ${colour === ink ? "currentcolor" : colour}${kind === "outline" && get("outline-offset") !== "0px" ? ` ${get("outline-offset")} away` : ""}`;
    };
    // Without a picture the only one of its properties that shows is how far a plain ground reaches.
    const painted = (kind, usual) => {
      const image = get(`${kind}-image`), even = kind === "background" && get("background-color") !== "rgba(0, 0, 0, 0)" ? ["clip"] : [], counts = Object.entries(usual).filter(([part]) => image !== "none" || even.includes(part));
      return [image, ...counts.map(([part, value]) => [get(`${kind}-${part}`), value]).filter(([own, value]) => own !== value).map(([own]) => own)].join(" ");
    };
    const shown = picture(el, new Set([...LENT.map(get).join(" ").matchAll(/url\("#(.*?)"\)/g)].map(([, id]) => id))), special = {
      border: () => { const all = SIDES.map(side => edge("border", side)); return new Set(all).size === 1 ? all[0] : all.map((one, i) => `${SIDES[i]} ${one}`).join(", "); },
      outline: () => edge("outline", ""), "column-rule": () => edge("column-rule", ""),
      "text-decoration": () => (get("text-decoration-line") === "none" ? "none" : ["line", "style", "thickness"].map(part => get(`text-decoration-${part}`)).join(" ") + (get("text-decoration-color") === ink ? "" : ` ${get("text-decoration-color")}`)),
      "aspect-ratio": () => get("aspect-ratio").replace(/^auto .*/, "auto"),  // The width and height a picture is given say it too.
      "background-image": () => painted("background", {size: "auto", position: "0% 0%", repeat: "repeat", clip: "border-box", attachment: "scroll", origin: "padding-box", "blend-mode": "normal"}),
      "mask-image": () => painted("mask", {size: "auto", position: "0% 0%", repeat: "repeat", clip: "border-box", origin: "border-box", mode: "match-source", composite: "add"}),
      "font-family": () => kept.wrote.family(s),
      picture: () => shown[0], ink: () => shown[1], besides: () => (el ? besides(el).join("\n") : ""), rest: () => here(rest),
      rows: () => String(el?.localName === "textarea" ? el.rows : el?.localName === "select" ? el.size : ""),
      cols: () => String(el?.localName === "textarea" ? el.cols : el?.localName === "input" ? el.size : ""),
      title: () => (el === root ? clean(document.title) : ""),
      options: () => (el?.localName === "select" ? cut([...el.options].map(one => clean(one.label)).join(", ")) : ""),
    };
    const value = [...names[0].map(name => (name === "line-height" ? written(s, map, name) : special[name]?.() ?? get(name))), ...names[1].map(name => special[name]?.() ?? get(name)), ...lengths(s, map)], key = value.join("\n");
    if (!kept.looks.has(key)) { kept.looks.set(key, kept.looks.size); looks.push(value); }
    return kept.looks.get(key);
  };

  const looks = [], kin = [], rows = [], box = r => [r.left, r.top, r.right, r.bottom], meet = (a, b) => (a && b ? [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])] : a || b);
  const number = (el, part = "") => {
    let own = kept.numbers.get(el);
    if (!own) kept.numbers.set(el, (own = {}));
    if (own[part] === undefined) kept.from.set((own[part] = kept.count++), el);
    return own[part];
  };
  // How the lengths of a part that a rule adds are written, whichever rule says so, the browser tells once nothing takes up any room.
  if (ending) {
    const parts = [...kept.from].filter(([, el]) => el.isConnected).flatMap(([at, el]) => Object.entries(kept.numbers.get(el)).filter(([part, own]) => part && own === at).map(([part]) => { const s = getComputedStyle(el, part); return [at, s, lengths(s)]; }));
    for (const name of ["transition", "display"]) root.style?.setProperty(name, "none", "important");
    return getComputedStyle(root).display === "none" ? parts.map(([at, s, laid]) => [at, laid, lengths(s)]) : [];
  }
  const tell = (at, up, row, about) => {
    const text = JSON.stringify(row);
    if (first) kept.first.set(at, { text, row });
    else if (kept.first.get(at)?.text === text) return;
    if (!kept.known.has(at)) { kept.known.add(at); kin.push([at, up, ...about()]); }
    rows.push([at, ...row]);
  };
  // Whether a reader who goes by how an element was first would look for it on this screen.
  const stood = ([see, pin, , y, , high]) => { const top = pin ? y : y - scrollY - (reader === scroller ? 0 : reader.scrollTop); return see && top < innerHeight && top + high > 0; };
  // What an animation without an end hides at its start, where it is held, such as words that take turns, is on the page all the same.
  const asleep = new Set(document.getAnimations().filter(one => one.playState === "paused" && one.effect?.getComputedTiming().endTime === Infinity).map(one => one.effect.target));
  // `held` is what an ancestor passes on: what cuts off its insides, and those of its own that are placed by hand; whether it stays put while the page scrolls; whether the reader scrolls it;
  // whether it can be seen, and whether such an animation hides it.
  (function read(el, up, held) {
    if (SKIP.includes(el.localName)) return;
    const s = getComputedStyle(el), r = el.getBoundingClientRect(), at = number(el), place = s.position, whole = el === root || el === document.body;
    const pin = held.pin || place === "fixed" || place === "sticky", away = place === "fixed" ? null : place === "absolute" ? held.placed : held.clip,
      insides = whole || (s.overflowX === "visible" && s.overflowY === "visible") ? away : meet(away, box(r)), left = away ? meet(away, box(r)) : box(r);
    // What was there at first and has no place any more was put away.
    const inSight = first || (r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth) || !r.width && !r.height && kept.first.get(at)?.row[0], shows = el.checkVisibility({ opacityProperty: true, visibilityProperty: true }),
      waits = held.waits || (held.shows && asleep.has(el)), [x, y] = pin ? [0, 0] : held.inner ? [reader.scrollLeft + scrollX, reader.scrollTop + scrollY] : [scrollX, scrollY], corner = [round(r.left + x), round(r.top + y)];
    if (inSight) {
      // Text kept for screen readers alone sits in a clipped box of a pixel or two.
      const see = !shows || r.width <= 2 && r.height <= 2 ? Number(waits && el.checkVisibility({ visibilityProperty: true }))
          : left[2] - left[0] > 0.5 && left[3] - left[1] > 0.5 && r.right + scrollX > 0 && r.bottom + scrollY > 0 ? 2 : 1,
        said = words(el), where = [...corner, round(r.width), round(r.height)], [way, rest] = kept.wrote.how(el, s);
      tell(at, up, [see, pin ? 1 : 0, ...where, ...(said && see && !drawn(el) ? lines(el, r, s) : [0, "", "", "", 0, 0]), look(s, rest, el.computedStyleMap(), el), said, way],
        () => [its(el, "localName"), el.getAttribute("id") ?? "", el.getAttribute("data-testid") ?? el.getAttribute("data-test") ?? "", clean(el.getAttribute("class")), clean(el.getAttribute("aria-label") ?? el.getAttribute("alt") ?? el.getAttribute("title")),
          fits(el)]);
      if (shows && !drawn(el)) for (const part of ["::before", "::after"]) {
        const own = getComputedStyle(el, part), content = own.content;
        if (content === "none" || content === "normal" || own.display === "none") continue;
        const [way, rest] = kept.wrote.how(el, own, part), [left, top, wide, high] = lies(el, own, r);
        tell(number(el, part), at, [see, pin ? 1 : 0, ...[left + x, top + y, wide, high].map(round), 0, "", "", "", 0, 0, look(own, rest), cut(here(clean(content.replace(/^"([^]*)"$/, "$1")))), way], () => [part, "", "", "", "", fits(el)]);
      }
    } else for (const one of Object.values(kept.numbers.get(el))) {  // A scene that was pinned scrolls away in the end, and others slide out at the side.
      const { row } = kept.first.get(one) ?? {};
      if (row && stood(row)) rows.push([one, 3, pin ? 1 : 0, ...corner, ...row.slice(4)]);
    }
    const own = { pin, clip: insides, placed: place !== "static" || s.transform !== "none" ? insides : held.placed, inner: held.inner || (el === reader && reader !== scroller), shows, waits };
    if (drawn(el)) { for (const piece of el.localName === "svg" ? el.querySelectorAll("foreignObject") : []) if (piece.parentNode.closest("svg") === el) read(piece, at, own); return; }
    if (el.shadowRoot) for (const kid of kids(el.shadowRoot)) read(kid, at, own);
    for (const kid of kids(el)) read(kid, at, own);
  })(root, -1, { pin: false, clip: null, placed: null, inner: false, shows: true, waits: false });
  // What was there at first and went since is told where a reader would look for it.
  if (!first) for (const [at, { row }] of kept.first) if (!kept.from.get(at).isConnected && stood(row)) rows.push([at, 0, ...row.slice(1)]);
  if (opening) kept.first = null;
  const { ways, placed } = kept.wrote;
  return { names, looks, kin, rows, ways: ways.slice(kept.told, (kept.told = ways.length)), placed, scripts: first ? kept.wrote.scripts() : "", width: scroller.scrollWidth, height: Math.round(reader === scroller ? scroller.scrollHeight : reader.scrollHeight - reader.clientHeight + innerHeight), top: reader === scroller ? scrollY : reader.scrollTop,
    screen: innerHeight, scale: visualViewport.scale }; // A phone shrinks a page that is wider than its screen.
}
