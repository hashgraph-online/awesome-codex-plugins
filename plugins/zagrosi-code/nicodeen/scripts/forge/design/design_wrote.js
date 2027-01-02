// Tells how each property of an element is written: by which rules, or by a script, and what both go by. Where that is as it was and something it goes by was measured to be another one,
// a property that differs only follows that.
// `design_seen.js` is given it and asks it about each element; compare_visit.py pins this file by its digest. `source` is the page as its server sent it, or nothing where nobody knows,
// `stale` the typeface files that are others now, and `looks` the properties that are asked for.
(source, stale, looks) => {
  const NAMED = [
      [/^(?:top|right|bottom|left|inset-.+)$/, "inset"], [/^(padding|margin)-.+$/, "$1"], [/^(min-|max-)?inline-size$/, "$1width"], [/^(min-|max-)?block-size$/, "$1height"], [/^border-.*radius$/, "border-radius"],
      [/^border-image-.+$/, "border-image"], [/^border-(?!collapse|spacing|radius|image).+$/, "border"], [/^outline-.+$/, "outline"], [/^background-(?!color|image).+$/, "background-image"], [/^(?:-webkit-)?mask-.+$/, "mask-image"],
      [/^(text-decoration|text-wrap|white-space|font-variant|column-rule)-.+$/, "$1"], [/^overflow-(?:x|y|inline|block)$/, "overflow"], [/^grid-(?:row|column)-(?:start|end)$/, "grid-area"],
    ],
    // What a value takes from an element besides: a custom property, one that it asks about, and an attribute. And what comes to something only there, such as a function of the page's own.
    USED = /\bvar\(\s*(--[^\s,)]+)|\bstyle\([^()]*?(--[^\s,():<>=]+)/g, READ = /\battr\(\s*([\w-]+)/g, CALLS = /(?:^|[^\w-])--[^\s,():;]+\(/, LATER = /(?:^|[^\w-])(?:var|attr|env|if)\(/,
    // What fits an element by its place among others. A rule that asks what an element holds is one like any other, for that may be an edit of its own.
    PLACED = /:(?:nth-|only-|(?:first|last)-(?:child|of-type))|[+~]/, HOLDS = /:(?:has\(|empty\b)/, ESCAPED = /\\(?:[0-9a-f]{1,6}\s?|[^])/gi,
    // What a value goes by besides its own words, a letter each: the type size, the letters themselves, both at the top of the page, a box around it, the ink, light or dark, what holds it, another element, and the room.
    UNITS = [["e", /\dem\b/i], ["f", /\d(?:ex|ch|cap|ic|lh)\b/i], ["r", /\drem\b/i], ["g", /\dr(?:ex|ch|cap|ic|lh)\b/i], ["c", /\dcq\w/i], ["i", /\bcurrentcolor\b|-shadow:/i],
      ["s", /\blight-dark\(|\b(?:canvas|linktext|field|graytext|button(?:face|text|border)|(?:canvas|field|highlight|mark|accentcolor)text|highlight|accentcolor)\b/i],
      ["h", /\binherit\b/i], ["a", /\banchor(?:-size)?\(/i], ["p", /%|\b(?:auto|stretch|(?:min|max|fit)-content|-webkit-fill-available|larger|smaller)\b/i]],
    // Properties without a name of their own here that no picture shows, whatever they say. Any other is told under `rest`.
    UNSEEN = /^(?:transition|animation|cursor|pointer-events|touch-action|scroll|overscroll|user-select|caret|view-t|timeline|page|print|overflow-anchor|interpolate|interactivity|speak|-webkit-(?:tap|user|touch|app|print))/,
    // Which elements have a part that a rule may name, besides what comes before and after them.
    BEARS = [[/^marker$/, (el, s) => s.display.includes("list-item")], [/^first-(?:letter|line)$/, (el, s) => s.display !== "inline" && s.display !== "none"],
      [/^(?:file-selector-button|-webkit-file-upload-button)$/, el => el.type === "file"], [/^(?:-webkit-input-)?placeholder$/, el => el.placeholder],
      [/^(?!selection|backdrop|target|highlight|spelling|grammar|cue|view|scroll|-webkit-scrollbar|-webkit-resizer)/, el => /^(?:input|textarea|select|option|button|progress|meter|details|video|audio)$/.test(el.localName)]],
    KEPT = new Set([...looks, "content", "visibility"]);
  // The next step of a sum that no two texts or pictures are likely to share. It stirs each number through all of it: a black dot differs from a clear one in the highest bits alone, which would never reach the others.
  const stir = (sum, one) => { const all = Math.imul(sum ^ one, 0x9E3779B1); return all ^ all >>> 15; },
    digest = text => { let sum = text.length; for (let i = 0; i < text.length; i++) sum = stir(sum, text.charCodeAt(i)); return `${text.length} ${(sum >>> 0).toString(36)}`; },
    short = text => digest(text).split(" ")[1];
  // A form hands out its fields by their names, even one called `style`.
  const its = (el, name) => Reflect.get(Object.getPrototypeOf(el), name, el), holder = el => el.assignedSlot ?? its(el, "parentElement") ?? el.getRootNode().host;
  const seen = new Map(), named = name => {
    if (!seen.has(name)) {
      const [from, to] = NAMED.find(([from]) => from.test(name)) ?? [], one = from ? name.replace(from, to) : name;
      seen.set(name, name.startsWith("--") || KEPT.has(one) ? one : UNSEEN.test(name) ? "" : "rest");
    }
    return seen.get(name);
  };
  const vars = text => [...text.matchAll(USED)].map(([, name, asked]) => name ?? asked), taken = text => [...vars(text), ...[...text.matchAll(READ)].map(([, name]) => name)];
  const spoken = new Map(), units = text => {
    if (!spoken.has(text)) { const bare = text.replace(/--[\w-]+|url\([^)]*\)|"[^"]*"/g, " "); spoken.set(text, UNITS.filter(([, says]) => says.test(bare)).map(([letter]) => letter).join("")); }
    return spoken.get(text);
  };

  // ---- The page as it was sent, and what scripts put on its elements since.
  const every = home => [...home.querySelectorAll("*")].flatMap(el => (el.localName === "template" ? [el, ...every(el.content)] : [el]));
  let sent = [];
  try { sent = source ? every(new DOMParser().parseFromString(source, "text/html")) : []; } catch { /* A page may forbid that. */ }
  const values = style => [...style].map(name => [name, style.getPropertyValue(name) || open(style), style.getPropertyPriority(name)]);
  // A shorthand that goes by a custom property, or by anything else that comes later, keeps its words to itself.
  const open = style => split(style.cssText, ";").filter(one => !one.startsWith("--") && (LATER.test(one) || CALLS.test(one))).join(";");
  const inline = el => [...(el.hasAttribute("style") && its(el, "style") ? values(its(el, "style")) : []),
    ...(/^(?:svg|canvas|img|video|iframe)$/.test(el.localName) ? ["width", "height"].filter(name => el.hasAttribute(name)).map(name => [name, el.getAttribute(name), "attribute"]) : [])];
  const known = new Set(sent.flatMap(el => [...inline(el).map(one => one.join(":")), ...(el.localName === "svg" ? [el.innerHTML] : [])]));
  const worked = one => sent.length > 0 && !known.has(one.join(":"));

  // ---- The style sheets.
  function split(text, at = ",") { // Where no bracket holds it, and no quotes.
    const found = [""];
    let deep = 0, quote = "";
    for (let i = 0; i < text.length; i++) {
      const one = text[i];
      if (one === "\\") { found[found.length - 1] += one + (text[++i] ?? ""); continue; }
      if (quote) quote = one === quote ? "" : quote;
      else if (one === '"' || one === "'") quote = one;
      else deep += "([{".includes(one) ? 1 : ")]}".includes(one) ? -1 : 0;
      if (one === at && !deep && !quote) found.push("");
      else found[found.length - 1] += one;
    }
    return found.map(one => one.trim()).filter(Boolean);
  }
  const counts = media => !media?.mediaText || matchMedia(media.mediaText).matches;
  const sheets = home => [...home.styleSheets, ...home.adoptedStyleSheets].filter(one => !one.disabled && counts(one.media));
  const many = home => sheets(home).map(one => { try { return one.cssRules.length; } catch { return "-"; } }).join();
  const bare = name => name.trim().replace(/^["']|["']$/g, ""), plainly = name => name.replace(/\\([0-9a-f]{1,6}) ?|\\([^])/gi, (_, code, one) => (code ? String.fromCodePoint(parseInt(code, 16)) : one));
  const face = style => {
    const get = name => style.getPropertyValue(name), [low, high = low] = (get("font-weight") || "400").replace("normal", "400").replace("bold", "700").split(" ").map(Number);
    const from = ["src", "size-adjust", "ascent-override", "descent-override", "line-gap-override", "unicode-range"].map(get).filter(Boolean).join(" ").replaceAll(location.origin, "").replace(/\?[^"')]*/g, "");
    return { name: bare(get("font-family")), low, high, slanted: /italic|oblique/.test(get("font-style")), from: stale.some(file => from.includes(`/${file.split("/").pop()}"`)) ? `${from} as it was` : from };
  };
  // Every rule that counts on this screen, in their order, with what it stands in: a layer, or a box whose size it asks for.
  const flat = home => {
    const found = { rules: [], closed: [], layers: [], frames: new Map(), faces: [], functions: [] };
    const walk = (one, own, held, boxes) => {
      let rules;
      try { rules = [...one.cssRules]; } catch { found.closed.push(one.href); return; } // A sheet of another site is closed to us.
      for (const rule of rules) {
        const kind = rule.constructor.name;
        if (kind === "CSSStyleRule" || kind === "CSSNestedDeclarations") {
          const whom = !rule.selectorText || !own ? rule.selectorText || own : split(rule.selectorText).map(one => (one.includes("&") ? one : `& ${one}`).replaceAll("&", `:is(${own})`)).join();
          if (rule.style.length) found.rules.push({ whom, style: rule.style, held, boxes });
          if (rule.cssRules?.length) walk(rule, whom, held, boxes);
        } else if (kind === "CSSImportRule") { if (rule.styleSheet && counts(rule.media)) walk(rule.styleSheet, own, `${held} ${rule.layerName ?? ""}`, boxes); }
        else if (kind === "CSSMediaRule") { if (counts(rule.media)) walk(rule, own, held, boxes); }
        else if (kind === "CSSSupportsRule") { if (CSS.supports(rule.conditionText)) walk(rule, own, held, boxes); }
        else if (kind === "CSSKeyframesRule") {
          const moved = new Map();
          for (const [name, value] of [...rule.cssRules].flatMap(({ style }) => values(style))) moved.set(named(name), `${moved.get(named(name)) ?? ""}${value};`);
          found.frames.set(rule.name, { id: short(rule.cssText), moved });
        }
        else if (kind === "CSSFontFaceRule") found.faces.push(face(rule.style));
        else if (kind === "CSSLayerStatementRule") found.layers.push(...rule.nameList);
        else if (kind === "CSSFunctionRule") found.functions.push(rule.cssText);
        // Whom a rule in here is about lies between two others, of which each element says itself whether they are around it.
        else if (kind === "CSSScopeRule") walk(rule, "", `${held} ${kind} ${rule.start} ${rule.end}`, [...boxes, ["", "", asks(`${rule.start ?? ""} ${rule.end ?? ""}`)]]);
        else if (rule.cssRules && kind !== "CSSPageRule" && kind !== "CSSStartingStyleRule") {
          if (kind === "CSSLayerBlockRule") found.layers.push(rule.name);
          walk(rule, own, `${held} ${[kind, rule.name, rule.containerName, rule.conditionText].filter(Boolean).join(" ")}`, kind === "CSSContainerRule" ? [...boxes, [rule.containerName, rule.containerQuery]] : boxes);
        }
      }
    };
    for (const one of sheets(home)) walk(one, "", "", []);
    return found;
  };
  // The last part of a selector, which says whom it is about.
  const subject = whom => {
    let from = 0, deep = 0;
    for (let i = 0; i < whom.length; i++) {
      if (whom[i] === "\\") i += whom.slice(i, i + 8).match(ESCAPED)[0].length - 1;
      else if ("([".includes(whom[i])) deep++;
      else if (")]".includes(whom[i])) deep--;
      else if (!deep && " >+~|".includes(whom[i])) from = i + 1;
    }
    return whom.slice(from);
  };
  // What that asks for, by which a rule is found that may fit: a class, an id or a tag.
  const key = whom => {
    const last = subject(whom).replace(/(\\[^])|\([^]*\)|\[[^]*\]/g, (_, kept) => kept ?? ""), [, sort, name] = /([.#])((?:\\[^]|[^.#:\\])+)/.exec(last) ?? [];
    return sort ? sort + plainly(name) : /^[a-z][\w-]*/i.exec(last)?.[0].toLowerCase() ?? "*";
  };
  // Whom a rule is about that reaches into a component or out of it, or that goes by the root of its scope, of which nobody can ask whether it fits: the element that holds the component, what the page
  // puts in it, a part of it, or what is inside. Outside of one, `:host` is nobody.
  const reach = (whom, home) => {
    if (whom.includes("::part")) return "part";
    if (/:scope|&/.test(whom)) return "inside";
    return home === document || !/:host|::slotted/.test(whom) ? "" : /::slotted/.test(subject(whom)) ? "slotted" : /:host/.test(subject(whom)) ? "host" : "inside";
  };
  // What a rule asks for besides a place among others: each class, state or attribute that it names.
  const asks = whom => [...new Set(whom.replace(/::part\(([^()]*)\)/g, (_, names) => names.trim().split(/\s+/).map(name => `[part~="${name}"]`).join(""))
    .replace(/:(?:(?:nth|first|last|only)-[\w-]+(?:\([^()]*?(?:\bof\b|\)))?|(?:is|where|not|matches|-webkit-any|host|host-context|slotted)\()/gi, " ")
    .match(/\[(?:"[^"]*"|'[^']*'|[^\]"'])*\]|[.#](?:\\[0-9a-f]{1,6}\s?|\\[^]|[^\s.#:[\](),>+~*|\\])+|:[a-z-]+(?:\([^()]*\))?/gi) ?? [])];
  const top = getComputedStyle(document.documentElement), atTop = new Map(), token = name => {
    if (!atTop.has(name)) atTop.set(name, top.getPropertyValue(name).trim());
    return atTop.get(name);
  };
  const homes = new Map(), sheet = home => {
    if (homes.has(home)) return homes.get(home);
    const { rules, closed, layers, frames, faces, functions } = flat(home), ours = name => name.startsWith("--"), full = words => (CALLS.test(words) ? words + functions.join("") : words);
    // Custom properties that a rule by place gives as well. Any other tells by its value alone that an element has one of its own.
    const turned = new Set(rules.filter(({ whom }) => PLACED.test(whom)).flatMap(({ style }) => [...style].filter(ours))), found = { many: many(home), closed: closed.length ? short(closed.join()) : "", frames, faces, full, custom: [], named: new Set(), through: { host: [], slotted: [], part: [], inside: [] }, parts: [], "": new Map(), "::before": new Map(), "::after": new Map(), placed: new Map() };
    rules.forEach(({ whom, style, held, boxes }, order) => {
      const said = new Map(), rest = [], all = values(style), text = style.cssText;
      for (const [, name] of whom.matchAll(/\.((?:\\[0-9a-f]{1,6}\s?|\\[^]|[\w-]|[^\x00-\x7f])+)/gi)) found.named.add(plainly(name));
      for (const [name, value, weight] of all) {
        const one = named(name);
        if (one === "rest") rest.push(name);
        if (one) said.set(one, `${said.get(one) ?? ""}${name}:${value}${weight};`);
        if (ours(name)) found.custom.push([name, value]);
      }
      if (!said.size) return;
      const about = `${held}${held.includes("Layer") ? [...new Set(layers)].join() : ""}`, gives = [...said].map(([look, own]) => { const words = full(own), used = [...new Set((look === "content" ? vars : taken)(words))]; return { look, words, used, by: units(words) }; });
      for (const one of split(whom)) {
        const [, who, own, old] = /^([^]*?)(?:::([a-z-]+)|:(before|after|first-letter|first-line))?$/.exec(one), part = own ?? old ?? "", plain = who.replace(ESCAPED, "x"), bare = plain.replace(/\[[^\]]*\]/g, ""), placed = PLACED.test(bare) && !HOLDS.test(bare);
        const rule = { whom: !who || /[\s>+~]$/.test(who) ? `${who}*` : who, order, placed, rest, boxes, gives: gives.filter(({ look }) => placed || !ours(look) || turned.has(look))
          .map(({ look, words, used, by }) => ({ look, used, by, id: `${placed ? ":" : ""}${short([about, plain.replace(/([.#[])[\w-]+/g, "$1"), words, ...used.map(token)].join("|"))}` })) };
        if (placed) for (const { id } of rule.gives) found.placed.set(id, [...(found.placed.get(id) ?? []), asks(who)]);
        const through = found.through[reach(who, home)];
        if (through) { through.push({ ...rule, boxes: [...boxes, ["", "", asks(who)]] }); continue; }
        if (part && !/^(?:before|after)$/.test(part)) {
          const [, bears] = BEARS.find(([name]) => name.test(part)) ?? [], shown = all.map(([name]) => name).filter(name => !ours(name) && !UNSEEN.test(name));
          if (bears && shown.length) found.parts.push({ ...rule, part: `::${part}`, bears, rest: shown, said: new Map(all), by: units(text), id: `${placed ? ":" : ""}${short([about, plain, text].join("|"))}` });
          continue;
        }
        const index = found[part && `::${part}`], last = key(rule.whom);
        index.has(last) ? index.get(last).push(rule) : index.set(last, [rule]);
      }
    });
    homes.set(home, found);
    return found;
  };
  const fits = (el, rule) => { try { return el.matches(rule.whom); } catch { return false; } };
  const fitting = (el, part) => {
    const home = sheet(el.getRootNode()), index = home[part], found = [];
    for (const last of new Set(["*", el.localName, `#${el.id}`, ...[...el.classList].map(name => `.${name}`)])) for (const rule of index.get(last) ?? []) if (fits(el, rule)) found.push(rule);
    found.sort((a, b) => a.order - b.order);
    const { inside } = home.through, { host = [] } = el.shadowRoot ? sheet(el.shadowRoot).through : {}, { slotted = [] } = el.assignedSlot ? sheet(el.assignedSlot.getRootNode()).through : {}, parts = [];
    if (el.part?.length) for (let { host: one } = el.getRootNode(); one; one = one.getRootNode().host) parts.push(...sheet(one.getRootNode()).through.part);  // A component may hand on the parts of one in it.
    return [...found, ...inside, ...host, ...slotted, ...parts];
  };

  // Custom properties whose value a script gives, or that go by one that does, with what is written of them; what scripts move; the boxes whose size a rule may ask for, the nearest first;
  // and, for each element, the conditions that rules by place have besides the place and that it meets.
  let made = new Map(), run = new Map(), around = new Map(), met = new Map(), near = new Map();
  const boxes = el => {
    if (!el) return [];
    if (!around.has(el)) {
      const s = getComputedStyle(el), type = s.getPropertyValue("container-type"), size = /size/.test(type) && el.getBoundingClientRect();
      around.set(el, [...(size ? [{ names: s.getPropertyValue("container-name").split(" "), type, wide: Math.round(size.width * 10) / 10, high: Math.round(size.height * 10) / 10 }] : []), ...boxes(holder(el))]);
    }
    return around.get(el);
  };
  // The box that answers a question about its size: its kind, and then how large it is.
  const box = (all, name, asked) => {
    const tall = /height|block|ratio|orientation/.test(asked), one = all.find(({ names, type }) => (!name || names.includes(name)) && (!tall || /(?:^| )size/.test(type)));
    return `@${name}~${one ? `${one.type.replaceAll(" ", "+")}~${one.wide}x${tall ? one.high : 0}` : "none~0x0"}`;
  };
  const meets = (home, el) => {
    if (!met.has(home)) {
      const found = new Map(), every = new Map();
      for (const [id, lists] of sheet(home).placed) for (const [index, one] of lists.flat().entries()) {
        if (!every.has(one)) try { every.set(one, [...home.querySelectorAll(one)]); } catch { every.set(one, []); }
        for (const at of every.get(one)) found.has(at) ? found.get(at).push(`${id}/${index}`) : found.set(at, [`${id}/${index}`]);
      }
      met.set(home, found);
    }
    return met.get(home).get(el);
  };
  // Whether an element or anything around it, in a component or out of it, is what a rule asks for.
  const within = (el, one) => {
    if (!el) return false;
    if (!near.has(one)) near.set(one, new Map());
    const known = near.get(one);
    if (!known.has(el)) known.set(el, fits(el, { whom: one }) || within(holder(el), one));
    return known.get(el);
  };
  const ways = [], count = new Map();
  return {
    stir, digest, its, ways,
    // The rules that fit by the place of an element among others.
    get placed() { return [...homes.values()].flatMap(home => [...home.placed.keys()]); },
    // The same for two pages that give their scripts the same to go by: all that was sent but how it looks, the classes that no rule names, and every custom property, for a script may read any of these.
    // Two versions may lie at two addresses, a server adds a number to the address of a file that is another one after each build, and what guards a form is another word on each visit.
    scripts() {
      const { custom, named } = sheet(document), says = el => [el.localName, ...[...its(el, "attributes")].filter(({ name }) => !/^(?:class|style|nonce)$/.test(name)).map(({ name, value }) => `${name}="${value}"`),
        ...[...el.classList].filter(name => !named.has(name)), ...inline(el).filter(([name]) => name.startsWith("--")).map(String), ...[...(el.localName === "template" ? el.content : el).childNodes].filter(node => node.nodeType === 3).map(node => node.data.replace(/\s+/g, " ").trim())].join(" ");
      return digest([...sent.filter(el => !["style", "link"].includes(el.localName)).map(says).filter(one => !/^(?:meta|input) .*(?:csrf|xsrf|authenticity_token)/i.test(one)), ...custom.map(String).sort()].join("\n")
        .replaceAll(location.host, "").replace(/(["'][^"'\s?]*)\?[tv]=[\w.-]+(?=\\?["'&])/g, "$1"));
    },
    // Before each reading, for scripts may have put more on the page.
    begin() {
      for (const [home, { many: before }] of homes) if (many(home) !== before) homes.delete(home);
      const { custom } = sheet(document), says = name => short(custom.filter(([one]) => one === name).join());
      made = new Map([...document.querySelectorAll("[style*='--']")].flatMap(el => inline(el).filter(one => one[0].startsWith("--") && worked(one)).map(([name]) => [name, says(name)])));
      [run, around, met, near] = [new Map(), new Map(), new Map(), new Map()];
      for (let more = made.size > 0; more;) {
        more = false;
        for (const [name, value] of custom) if (!made.has(name) && vars(value).some(one => made.has(one))) { made.set(name, says(name)); more = true; }
      }
      for (const { effect, constructor } of document.getAnimations()) if (effect?.target && !/^CSS/.test(constructor.name)) run.set(effect.target, [...(run.get(effect.target) ?? []), ...effect.getKeyframes().flatMap(Object.keys)]);
    },
    // The number of the way in which an element, or what comes before or after it, is written: for each property the rules in one, those that fit it by its place, the custom properties
    // that have another value here than at the top of the page, a star where a script put it, the boxes whose size it goes by, and a letter for whatever else it does. Under no name stand the
    // conditions that an element meets. Beside it stands what rules say of the element that has no name here, a line each.
    how(el, s, part = "") {
      const home = sheet(el.getRootNode()), held = boxes(part ? el : holder(el)), found = new Map(), said = new Map(), rest = new Map();
      // Where a turn has its middle comes in pixels of the size there is, but from the map as it is written.
      const value = name => (!part && /^(?:transform|perspective)-origin$/.test(name) && el.computedStyleMap().get(name)?.toString()) || s.getPropertyValue(name);
      const of = look => { if (!found.has(look)) found.set(look, { plain: [], other: new Set(), by: new Set() }); return found.get(look); };
      const put = (look, kind, id, by = "") => {
        const one = of(look);
        if (!kind) one.plain.push(id); else if (id) one.other.add(id);
        for (const letter of by) one.by.add(letter);
        if (by.includes("c")) one.other.add(box(held, "", "height")).add(box(held, "", "width"));
      };
      const goesBy = (look, name, from = s) => {
        const own = (name.startsWith("--") ? from.getPropertyValue(name) : el.getAttribute(name) ?? "").trim(), key = from === s ? name : ` ${name}`;
        if (!said.has(key)) said.set(key, made.has(name) ? `${name}~!${made.get(name)}` : own === token(name) ? "" : `${name}~${short(own)}`);
        put(look, true, said.get(key), units(own));
      };
      for (const { gives, placed, rest: others, boxes: asked } of fitting(el, part)) {
        const stands = asked.flatMap(([, , wants = []]) => wants).map(one => Number(within(el, one))).join("");
        for (const { look, used, id, by } of gives) {
          put(look, placed, id, by);
          if (stands) put(look, true, `?${stands}${id}`);
          for (const [name, query] of asked) {
            if (/width|height|size|ratio|orientation/.test(query.replace(/style\([^()]*\)/g, ""))) put(look, true, box(held, name, query), units(query));
            for (const one of vars(query)) goesBy(look, one, part || !holder(el) ? s : getComputedStyle(holder(el)));  // Which it asks the box about.
          }
          for (const name of used) goesBy(look, name);
        }
        for (const name of others) rest.set(name, value(name));
      }
      if (!part) for (const one of home.parts) if (one.bears(el, s) && fits(el, one)) {
        const own = getComputedStyle(el, one.part), inner = one.part.startsWith("::-webkit-");
        put("rest", one.placed, one.id, one.by);
        for (const name of one.rest) {
          const says = one.said.get(name), worth = own.getPropertyValue(name);  // Which is all that the browser tells of its own parts. What a part has from its element is told of that, and its ink of the ink.
          rest.set(`${one.part} ${name}`, inner || says === "inherit" ? says.replace(/var\(\s*(--[^\s,)]+)[^)]*\)/g, (_, token) => s.getPropertyValue(token).trim()) : /^(?:initial|currentcolor)$/i.test(says) && worth === own.color ? "currentcolor" : worth);
        }
      }
      if (!part) for (const one of inline(el)) {
        const look = named(one[0]);
        if (!look || look.startsWith("--")) continue;
        if (look === "rest") rest.set(one[0], value(one[0]));
        worked(one) ? put(look, true, "*", units(one[1])) : put(look, false, short(one.join(":")), units(one[1]));
        for (const name of taken(one[1])) goesBy(look, name);
      }
      if (!part && sent.length && (el.localName === "canvas" || (el.localName === "svg" && !known.has(el.innerHTML)))) put("picture", true, "*");
      for (const name of (one => (one === "none" ? [] : one.split(", ")))(s.getPropertyValue("animation-name"))) {
        const { id, moved } = home.frames.get(name) ?? sheet(document).frames.get(name) ?? { id: name, moved: [] }, said = one => s.getPropertyValue(`animation-${one}`);
        // Of one that stands still, when it began says how far it has come.
        const goes = ["timeline", "range-start", "range-end", "direction", "iteration-count", "timing-function", ...(said("play-state").includes("paused") ? ["delay", "duration"] : [])].map(said);
        for (const [look, own] of moved) if (look) {
          const words = home.full(own);
          put(look, false, short([id, words, ...goes].join()), units(words) + (/^auto(?:, auto)*$/.test(goes[0]) ? "" : "t"));
          for (const name of taken(words)) goesBy(look, name);
        }
      }
      if (!part) for (const one of ["[hidden]", "[open]", ":popover-open"]) if (fits(el, { whom: one })) put("display", false, one);  // By which the browser itself shows it or not.
      if (!part) for (const name of run.get(el) ?? []) { const look = named(name.replace(/[A-Z]/g, one => `-${one.toLowerCase()}`)); if (look) put(look, true, "*"); }
      const way = [...found].map(([look, { plain, other, by }]) => [look, [plain.length ? short([home.closed, ...plain].join()) : "", ...other, ...(by.size ? [`^${[...by].sort().join("")}`] : [])].join(" ")]);
      const meant = part ? null : meets(el.getRootNode(), el);
      if (meant) way.push(["", ["", ...meant].join(" ")]);
      const text = JSON.stringify(way);
      if (!count.has(text)) { count.set(text, count.size); ways.push(way); }
      return [count.get(text), [...rest].map(([name, value]) => `${name}: ${value}`).sort().join("\n")];
    },
    // The typefaces of an element with the files they come from.
    family(s) {
      const value = s.getPropertyValue("font-family"), weight = Number(s.getPropertyValue("font-weight")), slanted = s.getPropertyValue("font-style") !== "normal", { faces } = sheet(document);
      return split(value).map(one => {
        const all = faces.filter(face => face.name === bare(one)), near = all.filter(face => face.low <= weight && weight <= face.high && face.slanted === slanted);
        const from = [...new Set((near.length ? near : all).map(face => face.from))].join(" ");
        return `${one}${from && ` ${from.length > 160 ? `${from.slice(0, 120)}… ${digest(from)}` : from}`}`;
      }).join(", ");
    },
  };
}
