// Reads a rendered page and returns plain JSON. design_check.py runs it and pins this file by its digest.
// A finding is {rule, at, note, box}: which rule, a readable selector, what was measured, and where it is on the page.
(pass, given = []) => {
  const root = document.documentElement,
    view = { w: root.clientWidth, h: innerHeight };
  const cache = new WeakMap();
  const css = el => {
    let s = cache.get(el);
    if (!s) cache.set(el, (s = getComputedStyle(el)));
    return s;
  };
  const px = value => parseFloat(value) || 0;
  const clean = text => String(text).replace(/\s+/g, " ").trim();
  const short = (text, n = 48) => {
    const t = clean(text);
    return t.length > n ? t.slice(0, n - 1) + "…" : t;
  };
  const box = r => [r.left + scrollX, r.top + scrollY, r.width, r.height].map(Math.round);
  const outer = e => e.parentElement || e.parentNode?.host; // Out of a component too, to the element it hangs on.
  // A form hands out its fields by their names, even one called `children`.
  const own = Object.getOwnPropertyDescriptor(Element.prototype, "children").get,
    kids = e => [...(e instanceof Element ? own.call(e) : (e?.children ?? []))];
  // From an element outwards as it is drawn: what a page hands to a component lies inside the component's own parts.
  const up = function* (el) {
    for (let e = el; e && e !== document; e = e.assignedSlot || outer(e)) yield e;
  };
  const closest = (el, test) => {
    for (const e of up(el)) if (test(e)) return e;
    return null;
  };
  const findings = [];
  const say = (rule, el, note, rect) => findings.push({ rule, at: name(el), note, box: box(rect || el.getBoundingClientRect()) });

  // One step of a path. An id ends it, but not one a library counts out, which is another after the next change, or one that is used twice.
  const steps = new Map(),
    leads = [];
  const step = e => {
    if (steps.has(e)) return steps.get(e);
    const cls = [...e.classList].find(c => /^[a-z][\w-]{1,30}$/i.test(c));
    const twins = kids(e.parentNode).filter(x => x.localName === e.localName);
    const own = e.id && !/\d{3,}|[:«]r|_r_/.test(e.id) && all.filter(x => x.id === e.id).length < 2;
    steps.set(
      e,
      own ? "#" + e.id : e.localName + (cls ? "." + cls : "") + (twins.length > 1 ? `:nth-of-type(${twins.indexOf(e) + 1})` : ""),
    );
    return steps.get(e);
  };
  const path = (el, length) => {
    const parts = [];
    for (let e = el; e && e !== root && e !== document.body && parts.length < length && !parts[0]?.startsWith("#"); e = outer(e))
      parts.unshift(step(e));
    return parts.join(" > ") || el.localName;
  };
  // The shortest path from three steps on that leads to this element alone. What is on screen has no say in it, for findings merge by it over the widths.
  function name(el) {
    for (let length = 3, at = path(el, length); ; length++) {
      leads[length] ??= all.reduce((count, e) => count.set(path(e, length), (count.get(path(e, length)) ?? 0) + 1), new Map());
      const longer = path(el, length + 1);
      if (longer === at || (leads[length].get(at) ?? 0) < 2) return at;
      at = longer;
    }
  }
  const seen = el => el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const alpha = color => {
    const m = /[,/]\s*([\d.]+%?)\s*\)$/.exec(color);
    return color === "transparent" ? 0 : !m || !/rgba|\//.test(color) ? 1 : m[1].endsWith("%") ? px(m[1]) / 100 : px(m[1]);
  };
  const painted = el => {
    const s = css(el);
    return alpha(s.backgroundColor) > 0.05 || s.backgroundImage !== "none";
  };
  const edged = el => {
    const s = css(el);
    return ["Top", "Right", "Bottom", "Left"].filter(
      e => px(s[`border${e}Width`]) > 0 && s[`border${e}Style`] !== "none" && alpha(s[`border${e}Color`]) > 0.05,
    ).length;
  };
  // A stage holds a whole screen still while its scene plays; anything else that stays put is a bar.
  const holds = e =>
    css(e).position === "sticky" && e.offsetHeight >= view.h * 0.6 && (e.parentElement?.offsetHeight ?? 0) > e.offsetHeight * 1.4;
  const stage = el => closest(el, holds);
  const pinned = el => closest(el, e => ["fixed", "sticky"].includes(css(e).position) && !holds(e));
  const scrolled = el => !!closest(el, e => e.scrollTop > 0); // The page, or the box in it that scrolls.
  const decorative = el => !!closest(el, e => e.getAttribute("aria-hidden") === "true");
  const opacity = el => [...up(el)].reduce((o, e) => o * px(css(e).opacity), 1);
  const solid = e => alpha(css(e).backgroundColor) > 0.85 || css(e).backgroundImage !== "none" || e.matches("img, video, canvas");
  // Laid out where it will be, but not shown yet: what a reveal or a scene brings in later. A closed menu or a hint is neither.
  const waits = el => {
    if (seen(el) || !el.checkVisibility({ visibilityProperty: true })) return false;
    const veil = closest(el, e => px(css(e).opacity) === 0),
      move = veil && new DOMMatrix(css(veil).transform);
    return (
      !!veil &&
      (css(veil).pointerEvents !== "none" || !!stage(veil)) &&
      !closest(
        veil,
        e => e.matches("[role=tooltip], [role=menu], [role=dialog], dialog, [aria-hidden=true]") || css(e).position === "fixed",
      ) &&
      Math.abs(move.e) < 1 &&
      Math.abs(move.a - 1) < 0.01 &&
      Math.abs(move.b) < 0.01
    );
  };
  const laid = el => seen(el) || waits(el);
  // Text kept for screen readers alone sits in a clipped box of a pixel or two.
  const hiddenLabel = el =>
    closest(el, e => {
      const s = css(e);
      return (
        s.position === "absolute" &&
        s.display !== "contents" && // It has no box of its own.
        (((e.offsetWidth <= 2 || e.offsetHeight <= 2) && s.overflowX !== "visible") ||
          /inset\((50|100)%/.test(s.clipPath) ||
          /rect\((0px|1px)/.test(s.clip))
      );
    });

  // Every element, also those inside components that show their parts, in the order they are read.
  const trees = [document.body],
    all = [];
  (function read(tree) {
    for (const el of kids(tree)) {
      if (["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(el.tagName)) continue;
      all.push(el);
      if (el.shadowRoot) {
        trees.push(el.shadowRoot);
        read(el.shadowRoot);
      }
      read(el);
    }
  })(document.body);
  const chains = new WeakMap(),
    chain = el => chains.get(el) ?? chains.set(el, new Set(up(el))).get(el);
  const within = (box, el) => box.contains(el) || (trees.length > 1 && chain(el).has(box));
  /** The words on a control, whether they are its own or handed to it by the page. */
  const label = el =>
    clean(el.innerText || "") ||
    clean([...el.querySelectorAll("slot")].flatMap(slot => slot.assignedNodes({ flatten: true }).map(node => node.textContent)).join(" "));

  // Every visible run of text with the rectangle of each of its lines.
  function textRuns(which = seen) {
    const found = [],
      range = document.createRange(),
      nodes = trees.flatMap(tree => {
        const walker = document.createTreeWalker(tree, NodeFilter.SHOW_TEXT),
          own = [];
        while (walker.nextNode()) own.push(walker.currentNode);
        return own;
      });
    for (const node of nodes) {
      const el = outer(node),
        drawn = node.assignedSlot && outer(node.assignedSlot); // Words handed to a component may land in a part of it that is hidden.
      if (
        !clean(node.data) ||
        !el ||
        ["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "OPTION"].includes(el.tagName) ||
        !which(el) ||
        (drawn && !which(drawn)) ||
        hiddenLabel(el)
      )
        continue;
      range.selectNodeContents(node);
      const lines = [];
      for (const r of range.getClientRects()) {
        if (r.width < 1 || r.height < 1) continue;
        const last = lines.at(-1);
        if (last && Math.abs(last.top - r.top) < r.height / 2) {
          last.right = Math.max(last.right, r.right);
          last.left = Math.min(last.left, r.left);
          last.width = last.right - last.left;
        } else lines.push({ left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height });
      }
      if (lines.length) found.push({ node, el, from: node.assignedSlot ?? el, lines, text: clean(node.data) }); // `from` is where it takes its look from.
    }
    return found;
  }

  // Lines of a whole block, whose text may sit in several inline elements.
  function blockLines(el, runs) {
    const rows = [],
      holds = (a, b) => {
        const middle = (b.top + b.bottom) / 2;
        return middle > a.top && middle < a.bottom;
      };
    for (const run of runs)
      if (within(el, run.el))
        for (const l of run.lines) {
          const row = rows.find(r => holds(r, l) || holds(l, r)); // Boxes of tightly set lines overlap, but never as far as the middle.
          if (row) {
            row.left = Math.min(row.left, l.left);
            row.right = Math.max(row.right, l.right);
            row.top = Math.min(row.top, l.top);
            row.bottom = Math.max(row.bottom, l.bottom);
          } else rows.push({ ...l });
        }
    return rows.sort((a, b) => a.top - b.top);
  }

  // What its ancestors leave of an element: now, or at best, when a scroller may still bring the rest into view.
  const row = e => {
    const some = kids(e),
      [a, b] = some.length === 1 ? kids(some[0]) : some;
    return !!b && (b.offsetLeft >= a.offsetLeft + a.offsetWidth - 1 || b.offsetLeft + b.offsetWidth <= a.offsetLeft + 1);
  };
  function clip(el, now = false) {
    const area = { left: -Infinity, right: Infinity, top: -Infinity, bottom: Infinity, wide: null },
      free = { x: false, y: false };
    let slides = 0; // How wide a row of things is that a script or an animation moves along inside a box.
    for (const e of up(el)) {
      // The overflow of a body whose root sets none belongs to the window.
      if (e === root || (e === document.body && css(root).overflowX === "visible" && css(root).overflowY === "visible")) break;
      const s = css(e),
        inside = slides;
      if (s.display === "contents") continue; // It has no box of its own to cut anything with.
      if ((s.transform !== "none" || s.translate !== "none") && row(e)) slides = Math.max(slides, e.scrollWidth, e.offsetWidth || 0);
      if (s.overflowX === "visible" && s.overflowY === "visible") {
        if (s.position === "fixed") break; // No box around it cuts it.
        // The design kit's stage cuts nothing off on a phone. What hangs over it below the screen is never seen all the same: the stage stays put,
        // and when it leaves at last, its section cuts it off.
        if (holds(e) && css(e.parentElement).overflowY === "clip" && !free.y) {
          const { top, height } = e.getBoundingClientRect();
          area.bottom = Math.min(area.bottom, top + Math.max(height, view.h - px(s.top)));
        }
        continue;
      }
      const r = e.getBoundingClientRect();
      if (!now && ((["auto", "scroll"].includes(s.overflowX) && e.scrollWidth > e.clientWidth + 1) || inside > e.clientWidth + 1)) {
        free.x = true;
        area.wide ||= e;
      }
      if (!now && ["auto", "scroll"].includes(s.overflowY) && e.scrollHeight > e.clientHeight + 1) free.y = true;
      if (s.overflowX !== "visible" && !free.x) {
        area.left = Math.max(area.left, r.left);
        area.right = Math.min(area.right, r.right);
      }
      if (s.overflowY !== "visible" && !free.y) {
        area.top = Math.max(area.top, r.top);
        area.bottom = Math.min(area.bottom, r.bottom);
      }
      if (s.position === "fixed") break;
    }
    return area;
  }

  const controls = (which = seen) =>
    all.filter(
      el =>
        el.matches(
          "a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=link], [role=switch], [role=checkbox], [role=menuitem]",
        ) &&
        which(el) &&
        !hiddenLabel(el),
    );
  const heading = el => /^H[1-4]$/.test(el.tagName) || el.getAttribute("role") === "heading";

  // Cards that hide what is under them though the pointer goes through. A canvas or a grain does too, but is seen through.
  let cards;
  const ghosts = () =>
    (cards ??= all.filter(
      el => css(el).pointerEvents === "none" && alpha(css(el).backgroundColor) > 0.85 && seen(el) && opacity(el) > 0.9,
    ));
  // What lies at a point, the topmost first, as the eye has it: words and cards that let the pointer through count too.
  function stack(x, y, ...words) {
    const through = [...new Set([...words, ...ghosts()])].filter(el => el.style && css(el).pointerEvents === "none"),
      were = through.map(el => [el.style.getPropertyValue("pointer-events"), el.style.getPropertyPriority("pointer-events")]);
    for (const el of through) el.style.setProperty("pointer-events", "auto", "important");
    const tree = words[0]?.getRootNode(),
      found = (tree?.elementsFromPoint ? tree : document).elementsFromPoint(x, y); // As its own component sees it.
    through.forEach((el, i) => el.style.setProperty("pointer-events", ...were[i]));
    return found;
  }

  // Two texts drawn over each other with nothing solid between them. Half-faded words are coming or going. `whole` looks beyond this screen too.
  function overlaps(lines, whole) {
    const rows = lines
      .filter(({ run }) => opacity(run.el) >= 0.9)
      .map(({ run, l }) => ({
        run,
        top: l.top + l.height * 0.22,
        bottom: l.bottom - l.height * 0.22,
        left: l.left + 1,
        right: l.right - 1,
      }))
      .sort((a, b) => a.top - b.top);
    const clashed = new Set(),
      home = scrollY;
    for (let i = 0; i < rows.length; i++)
      for (let j = i + 1; j < rows.length && rows[j].top < rows[i].bottom; j++) {
        const [a, b] = [rows[i], rows[j]],
          w = Math.min(a.right, b.right) - Math.max(a.left, b.left),
          h = Math.min(a.bottom, b.bottom) - b.top;
        if (w < 4 || h < 3 || a.run === b.run || clashed.has(a.run) || clashed.has(b.run)) continue;
        if (a.run.text === b.run.text && Math.abs(a.left - b.left) < 2 && Math.abs(a.top - b.top) < 2) continue; // The same words twice, one as a halo.
        if (!pinned(a.run.el) !== !pinned(b.run.el) && scrolled(pinned(a.run.el) ? b.run.el : a.run.el)) continue;
        const x = Math.max(a.left, b.left) + w / 2,
          y = b.top + h / 2;
        if (x < 0 || x > view.w || (!whole && (y < 0 || y > view.h))) continue;
        if (whole) scrollTo({ top: y + home - view.h / 2, behavior: "instant" });
        const layers = stack(x, y + home - scrollY, a.run.el, b.run.el),
          is = e => e === a.run.el || e === b.run.el,
          first = layers.findIndex(is),
          last = layers.findLastIndex(is);
        if (first < 0 || first === last || layers.slice(first, last).some(solid)) continue;
        clashed.add(a.run).add(b.run);
        findings.push({
          rule: "text-overlap",
          at: name(b.run.el),
          note: `“${short(a.run.text, 32)}” and “${short(b.run.text, 32)}” are drawn over each other`,
          box: [Math.round(x - w / 2), Math.round(y + home - h / 2), Math.round(w), Math.round(h)],
        });
      }
    if (whole) scrollTo({ top: home, behavior: "instant" });
  }

  function layout() {
    const runs = textRuns(laid),
      touch = matchMedia("(pointer: coarse)").matches;

    const outermost = css(root).overflowX === "visible" ? document.body : root; // Whose overflow is the window's.
    if (root.scrollWidth > view.w + 1 && !/hidden|clip/.test(css(outermost).overflowX)) {
      const wide = all.filter(el => {
        const r = el.getBoundingClientRect();
        return (
          r.width &&
          r.right > view.w + 1 &&
          seen(el) &&
          !clip(el).wide &&
          css(el).position !== "fixed" &&
          !(outer(el) !== document.body && outer(el).getBoundingClientRect().right > view.w + 1)
        );
      });
      const at = wide.sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right)[0] || document.body;
      say("sideways-scroll", at, `page is ${root.scrollWidth - view.w} px wider than the screen`);
    }

    for (const run of runs) {
      const area = clip(run.el);
      if (decorative(run.el)) continue;
      if (!area.wide) {
        area.left = Math.max(area.left, 0);
        area.right = Math.min(area.right, view.w);
      }
      const s = css(run.el),
        ellipsis = closest(run.el, e => css(e).textOverflow === "ellipsis" || css(e).webkitLineClamp !== "none");
      for (const l of run.lines) {
        const over = Math.max(l.right - area.right, area.left - l.left);
        const gone = l.left >= area.right || l.right <= area.left || l.top >= area.bottom || l.bottom <= area.top;
        if (gone || ellipsis || css(run.el).position === "fixed") continue;
        if (over > 3) {
          say("cut-off", run.el, `“${short(run.text)}” loses ${Math.round(over)} px at the edge`, l);
          break;
        }
        // A sliver of the next line is the gap to a word that waits its turn, not a line somebody reads.
        if (l.bottom - area.bottom > l.height * 0.45 && area.bottom > l.top + l.height * 0.22) {
          say("cut-off", run.el, `“${short(run.text)}” is cut through by the bottom of its box`, l);
          break;
        }
      }
      const holder = closest(run.el, e => e !== document.body && e !== root && (painted(e) || edged(e) === 4));
      if (
        holder &&
        !ellipsis &&
        css(holder).overflowX === "visible" &&
        !(area.wide && within(holder, area.wide)) &&
        !["ABSOLUTE", "FIXED"].includes(s.position.toUpperCase())
      ) {
        const r = holder.getBoundingClientRect(),
          l = run.lines.find(l => (l.right > r.right + 2 && l.left < r.right) || (l.left < r.left - 2 && l.right > r.left));
        if (l && r.width > 8)
          say(
            "escapes-box",
            run.el,
            `“${short(run.text)}” runs ${Math.round(Math.max(l.right - r.right, r.left - l.left))} px past its box`,
            l,
          );
      }
    }

    const shown = run => {
      const area = clip(run.el, true);
      return run.lines.filter(
        l => l.left >= area.left - 1 && l.right <= area.right + 1 && l.top >= area.top - 1 && l.bottom <= area.bottom + 1,
      );
    };
    overlaps(
      runs.flatMap(run => (decorative(run.el) || pinned(run.el) ? [] : shown(run).map(l => ({ run, l })))),
      true,
    );

    const targets = controls(laid).map(el => ({ el, r: el.getBoundingClientRect() }));
    for (const { el } of targets) {
      const text = label(el);
      if (
        text &&
        text.length <= 28 &&
        !el.querySelector("p, h1, h2, h3, h4, img, svg + *, br, div + div") &&
        el.matches("button, [role=button], [role=tab], nav a, header a, a[class*=btn], a[class*=button]") &&
        runs.some(run => within(el, run.el) && run.lines.length > 1)
      )
        say("wrapped-label", el, `“${text}” wraps onto a second line`);
      if (!touch) continue;
      const r = el.getBoundingClientRect(),
        named = el.labels?.[0]?.getBoundingClientRect(),
        // A small box may be given a larger one to touch, laid over it unseen.
        more = ["::before", "::after"]
          .map(part => getComputedStyle(el, part))
          .filter(s => s.content !== "none" && s.position === "absolute" && s.pointerEvents !== "none");
      const w = Math.max(r.width, named?.width || 0, ...more.map(s => px(s.width))),
        h = Math.max(r.height, named?.height || 0, ...more.map(s => px(s.height))),
        x = r.left + r.width / 2,
        y = r.top + r.height / 2;
      const inText =
        css(el).display === "inline" && [...(el.parentElement?.childNodes || [])].some(n => n.nodeType === 3 && clean(n.data).length > 2);
      if (inText || !r.width || (w >= 24 && h >= 24)) continue;
      // A short line of text on its own is easy to hit; the same line beside another target is not (WCAG 2.5.8).
      const crowd = targets.find(
        o =>
          o.el !== el &&
          !pinned(o.el) === !pinned(el) &&
          !within(o.el, el) &&
          !within(el, o.el) &&
          Math.hypot(Math.max(o.r.left - x, 0, x - o.r.right), Math.max(o.r.top - y, 0, y - o.r.bottom)) < 12,
      );
      if (w < 24 || h < 15 || crowd)
        say(
          "tap-target",
          el,
          `${Math.round(w)} × ${Math.round(h)} px${text ? `, “${short(text, 24)}”` : ""}${crowd ? `, right beside “${short(crowd.el.innerText || name(crowd.el), 24)}”` : ""}; a fingertip needs 24 px, and 44 px for comfort`,
        );
    }

    for (const el of all) {
      if (!laid(el) || hiddenLabel(el)) continue;
      const s = css(el),
        size = px(s.fontSize),
        big =
          heading(el) ||
          (size >= 28 &&
            el.children.length < 3 &&
            clean(el.textContent).length > 3 &&
            [...el.childNodes].some(n => n.nodeType === 3 && clean(n.data)));
      const prose =
        el.matches("p, li, dd, blockquote, figcaption") &&
        !/flex|grid/.test(s.display) &&
        [...el.children].every(k => /^(inline|none)/.test(css(k).display));
      if ((!big && !prose) || closest(el.parentElement, e => heading(e)) || decorative(el)) continue;
      const lines = blockLines(el, runs),
        text = clean(el.innerText || "");
      if (lines.length < 2) continue;
      if (big) {
        for (const run of runs)
          if (within(el, run.el))
            for (const m of run.node.data.matchAll(
              /(?:(?![\p{sc=Hangul}\p{scx=Han}\p{scx=Hiragana}\p{scx=Katakana}\p{sc=Thai}\p{sc=Lao}\p{sc=Khmer}\p{sc=Myanmar}])[\p{L}\d]){4,}/gu,
            )) {
              const range = document.createRange();
              range.setStart(run.node, m.index);
              range.setEnd(run.node, m.index + m[0].length);
              const tops = new Set([...range.getClientRects()].filter(r => r.width > 1).map(r => Math.round(r.top / 4)));
              if (tops.size > 1 && css(run.el).hyphens !== "auto")
                say("broken-word", el, `“${m[0]}” is split across two lines without a hyphen`);
            }
        const widest = Math.max(...lines.map(l => l.right - l.left)),
          tail = lines.at(-1);
        if (text.split(" ").length > 3 && tail.right - tail.left < widest * 0.28)
          say("lonely-word", el, `“${short(text)}” leaves its last word alone on line ${lines.length}`);
        if (lines.length > 5 && size >= 28)
          say("long-heading", el, `“${short(text)}” takes ${lines.length} lines at ${Math.round(size)} px`);
      } else {
        const spans = lines.map(l => l.right - l.left),
          perLine = (text.length * Math.max(...spans)) / spans.reduce((a, b) => a + b, 0);
        if (perLine > 92) say("wide-text", el, `about ${Math.round(perLine)} characters a line; 45 to 75 read best`);
        if (lines.length >= 7 && perLine < 20)
          say("narrow-text", el, `about ${Math.round(perLine)} characters a line over ${lines.length} lines`);
        if (lines.length >= 3 && size < 28 && px(s.lineHeight) && px(s.lineHeight) / size < 1.25)
          say("tight-lines", el, `line height ${(px(s.lineHeight) / size).toFixed(2)} on ${lines.length} lines of text`);
      }
    }

    const cover = all
      .filter(el => css(el).position === "fixed" && seen(el) && painted(el) && !el.matches("dialog, [role=dialog]"))
      .map(el => {
        const r = el.getBoundingClientRect(); // As much of it as is on the screen: a sheet that waits below the edge hides nothing.
        return { el, w: Math.min(r.right, view.w) - Math.max(r.left, 0), h: Math.min(r.bottom, view.h) - Math.max(r.top, 0) };
      })
      .filter(({ w, h }) => w > view.w * 0.6 && h > view.h * 0.35 && h < view.h * 0.98);
    for (const { el, h } of cover) say("covers-page", el, `a fixed layer hides ${Math.round((100 * h) / view.h)}% of the screen`);

    return { findings, height: root.scrollHeight };
  }

  // Words that fade out under a mask are faint on purpose, and readable where the mask is open.
  const off = el => closest(el, e => e.matches(":disabled, [aria-disabled=true], [inert]") || (css(e).maskImage || "none") !== "none");
  // A line box is taller than its letters, and a mask is often as tight as they are, so only the letters have to be inside.
  const inside = (l, area) =>
    l.left >= Math.max(area.left, 0) - 2 &&
    l.right <= Math.min(area.right, view.w) + 2 &&
    l.top + l.height * 0.22 >= Math.max(area.top, 0) - 2 &&
    l.bottom - l.height * 0.22 <= Math.min(area.bottom, view.h) + 2;
  const covered = (el, l) => {
    for (const e of stack((l.left + l.right) / 2, (l.top + l.bottom) / 2, el)) {
      if (within(e, el) || within(el, e)) return false;
      if (solid(e) || (pinned(e) && !pinned(el) && scrolled(el))) return true; // Words pass under a pinned bar, but none may start there.
    }
    return false;
  };
  // The words that can be read on the screen now, line by line.
  function readable() {
    return textRuns().flatMap(run => {
      if (decorative(run.el) || off(run.el)) return [];
      const area = clip(run.from, true),
        lines = run.lines.filter(l => inside(l, area) && !covered(run.el, l)),
        fade = opacity(run.from);
      return !lines.length || (fade < 0.9 && stage(run.el)) ? [] : [{ run, lines, fade }]; // On a stage, half-faded words are coming or going.
    });
  }

  // The same words with the colour each should have, for a comparison with the pixels behind them.
  function texts() {
    // They keep their number from one look to the next, whatever class a script gives them.
    const rows = [],
      known = (globalThis[Symbol.for("nicodeen.words")] ??= { ids: new WeakMap(), next: 0 }),
      id = el => {
        if (!known.ids.has(el)) known.ids.set(el, known.next++);
        return known.ids.get(el);
      };
    // What is mixed with its ground or passes a filter is drawn in another colour than it names, and so is what is filled with a pattern.
    const ink = (el, fill) =>
      alpha(fill) < 0.05 ||
      !CSS.supports("color", fill) ||
      closest(el, e => css(e).mixBlendMode !== "normal" || /invert|brightness|contrast|hue|grayscale|sepia/.test(css(e).filter))
        ? null
        : fill;
    for (const { run, lines, fade } of readable()) {
      const s = css(run.from),
        drawn = run.el.namespaceURI.endsWith("svg"),
        at = drawn && run.el.getScreenCTM?.(), // A drawing is scaled with everything in it.
        size = Math.round(px(s.fontSize) * (at ? Math.hypot(at.a, at.b) : 1) * 10) / 10;
      rows.push({
        id: id(run.el),
        at: name(run.el),
        text: short(run.text, 36),
        color: ink(run.from, drawn ? s.fill : s.webkitTextFillColor),
        fade,
        size,
        large: size >= 24 || (size >= 18.66 && px(s.fontWeight) >= 700),
        bar: !!pinned(run.from),
        lines: lines.map(l => [l.left, l.top, l.width, l.height].map(Math.round)),
      });
    }
    // What stands in a field: its value, the choice of a list, the words on a button of the old kind, or the hint that waits there.
    const pen = document.createElement("canvas").getContext("2d");
    const fields =
      "select, textarea, input:is(:not([type]), [type=text], [type=email], [type=search], [type=tel], [type=url], [type=number], [type=submit], [type=reset], [type=button])";
    for (const el of all) {
      if (!el.matches(fields) || !seen(el) || decorative(el) || off(el)) continue;
      const old = el.matches("[type=submit], [type=reset], [type=button]"),
        typed = el.matches("select") ? el.selectedOptions[0]?.text : el.value,
        text = clean(typed || el.placeholder || "");
      if (!text) continue;
      const own = css(el),
        s = typed ? own : getComputedStyle(el, "::placeholder"),
        size = px(own.fontSize),
        r = el.getBoundingClientRect();
      pen.font = `${own.fontWeight} ${own.fontSize} ${own.fontFamily}`;
      const from = r.left + px(own.paddingLeft) + px(own.borderLeftWidth),
        room = r.width - px(own.paddingLeft) - px(own.paddingRight) - 4,
        wide = Math.min(room, pen.measureText(text).width),
        left = old ? r.left + (r.width - wide) / 2 : from,
        top = r.top + (el.matches("textarea") ? px(own.paddingTop) : r.height / 2 - size * 0.6);
      const line = { left, right: left + wide, top, bottom: top + size * 1.2, height: size * 1.2 };
      if (wide < 2 || !inside(line, clip(el, true)) || covered(el, line)) continue;
      rows.push({
        id: id(el),
        at: name(el),
        text: short(text, 36),
        color: ink(el, typed ? own.webkitTextFillColor : s.color),
        fade: typed ? opacity(el) : px(s.opacity),
        size,
        large: size >= 24,
        bar: !!pinned(el),
        lines: [[left, top, wide, size * 1.2].map(Math.round)],
      });
    }
    return rows;
  }

  /** The part of the screen between what is pinned to its top and to its bottom, shadows and all, in shares of its height. */
  function between() {
    const shadow = 12;
    const bars = all.filter(el => seen(el) && pinned(el) === el).map(el => el.getBoundingClientRect());
    const wide = bars.filter(r => r.width > view.w * 0.5 && r.height < view.h * 0.5);
    return [
      Math.max(0, ...wide.filter(r => r.top <= view.h * 0.1).map(r => r.bottom + shadow)) / view.h,
      Math.min(view.h, ...wide.filter(r => r.bottom >= view.h * 0.9).map(r => r.top - shadow)) / view.h,
    ];
  }

  const onScreen = e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < view.w && r.bottom > 0 && r.top < view.h;
  };
  /** The dialog that keeps everything else out of reach, if one is open. One that waits beyond the edge is shut, and one may be a box without a height around what is seen. */
  const modal = () => all.filter(e => e.matches("dialog:modal, [aria-modal=true]") && seen(e) && [e, ...kids(e)].some(onScreen)).at(-1);

  /** A walk by keyboard begins inside an open dialog, or before the page's first control; says which. It has met nothing yet. */
  function start() {
    globalThis[Symbol.for("nicodeen.focus")] = new WeakSet();
    scrollTo(0, 0);
    const open = modal();
    if (open) {
      // Hidden fields and disabled buttons can precede the first control a visitor can reach.
      for (const el of open.querySelectorAll("button, a[href], input, select, textarea, summary, [tabindex], [contenteditable]")) {
        if (el.tabIndex < 0 && !el.isContentEditable) continue;
        el.focus();
        if (document.activeElement === el) return true;
      }
      open.focus();
      return true;
    }
    const had = document.body.getAttribute("tabindex"); // From the top, wherever the focus was.
    document.body.tabIndex = -1;
    document.body.focus();
    if (had === null) document.body.removeAttribute("tabindex");
    else document.body.setAttribute("tabindex", had);
    document.activeElement?.blur();
    return false;
  }

  // What changes on the element that has keyboard focus, compared with the same element without it.
  function focus() {
    let el = document.activeElement;
    while (el?.shadowRoot?.activeElement) el = el.shadowRoot.activeElement; // Inside a component it is one of the component's parts.
    if (!el || el === document.body) return null;
    const here = {
      at: name(el),
      text: short(label(el) || el.getAttribute("aria-label") || el.value || el.tagName, 32),
      box: box(el.getBoundingClientRect()),
    };
    const open = modal();
    if (open && !within(open, el)) return { ...here, escapes: true };
    // A card may light up its title, and a dial that is drawn beside its field the ring around it.
    const parts = (e, most) => [...(e?.querySelectorAll("*") ?? [])].slice(0, most),
      near = [...new Set([el, ...[...up(el)].slice(1, 4), ...(el.labels || []), ...parts(el, 30), ...parts(el.parentElement, 120)])];
    const others = near.filter(e => !el.contains(e) && seen(e)); // What may show the focus for a control that is drawn by something else.
    const look = (some = near) =>
      some
        .flatMap(e =>
          [null, "::before", "::after"].map(part => {
            const s = getComputedStyle(e, part),
              ring = s.outlineStyle !== "none" && px(s.outlineWidth) > 0 && alpha(s.outlineColor) > 0.1;
            return [
              ring,
              ring && [s.outlineColor, s.outlineStyle, s.outlineWidth, s.outlineOffset].join(" "),
              s.boxShadow,
              s.backgroundColor,
              s.backgroundImage,
              s.color,
              s.borderColor,
              s.borderWidth,
              s.textDecorationLine,
              s.textDecorationColor,
              s.transform,
              s.opacity,
              s.filter,
              s.stroke,
              s.strokeWidth,
              s.fill,
            ].join("|");
          }),
        )
        .join("¦");
    const known = (globalThis[Symbol.for("nicodeen.focus")] ??= new WeakSet());
    if (known.has(el)) return el === globalThis[Symbol.for("nicodeen.last")] ? { same: true } : null;
    known.add(el);
    globalThis[Symbol.for("nicodeen.last")] = el;
    const on = [look(), look(others)];
    const freeze = new CSSStyleSheet(),
      homes = [document, el.getRootNode()].filter((home, i, both) => both.indexOf(home) === i);
    freeze.replaceSync("*,*::before,*::after{transition:none!important}");
    for (const home of homes) home.adoptedStyleSheets = [...home.adoptedStyleSheets, freeze];
    const still = [look(), look(others)];
    el.blur();
    const without = [look(), look(others)];
    el.focus({ focusVisible: true, preventScroll: true });
    // Where it is with the focus on it, once a link that skips to the words has slid into view.
    const r = el.getBoundingClientRect(),
      area = clip(el, true),
      shown = [0, 1].map(i => on[i] !== without[i] || still[i] !== without[i]),
      out =
        !seen(el) ||
        !!hiddenLabel(el) ||
        r.right <= Math.max(area.left, 0) ||
        r.left >= Math.min(area.right, view.w) ||
        r.bottom <= Math.max(area.top, 0) ||
        r.top >= Math.min(area.bottom, view.h);
    const top = document.elementFromPoint(
      Math.min(Math.max(r.left + r.width / 2, 0), view.w - 1),
      Math.min(Math.max(r.top + r.height / 2, 0), view.h - 1),
    );
    for (const home of homes) home.adoptedStyleSheets = home.adoptedStyleSheets.filter(sheet => sheet !== freeze);
    const over = top && !within(el, top) && !within(top, el) && !el.labels?.[0]?.contains(top) && pinned(top);
    return {
      ...here,
      shown: shown[0] || el.matches("iframe, object, embed"), // What is framed draws its own.
      hidden: !!over || (out && !shown[1]),
    };
  }

  // Elements that respond to a pointer but that a keyboard never reaches.
  function unreachable() {
    for (const el of all) {
      if (!seen(el) || el.shadowRoot || css(el).cursor !== "pointer" || css(el.parentElement || root).cursor === "pointer") continue;
      const native = "a[href], button, input, select, textarea, summary, label, option, [tabindex], [contenteditable]";
      // The options of a list may leave the focus in the field that opened it.
      const list = closest(el, e => e.matches("[role=listbox], [role=menu], [role=tree], [role=grid]"))?.id;
      if (list && all.some(e => e.matches(native) && [e.getAttribute("aria-controls"), e.getAttribute("aria-owns")].includes(list)))
        continue;
      const listens = typeof getEventListeners === "function" && getEventListeners(el).click?.length;
      if (!closest(el, e => e.matches(native)) && !el.querySelector(native) && (el.onclick || listens || el.hasAttribute("role")))
        say("no-keyboard", el, `“${short(el.innerText || name(el), 32)}” takes clicks but no keyboard focus`);
    }
  }

  function structure() {
    // A scene may have put its headings away by now; the page's outline still holds them.
    const heads = all.filter(el => heading(el) && el.checkVisibility() && clean(el.textContent)),
      level = el => +(el.getAttribute("aria-level") || el.tagName[1]);
    const tops = heads.filter(el => level(el) === 1);
    if (!root.lang) say("page-basics", root, "no language on the html element");
    if (!clean(document.title)) say("page-basics", root, "no title");
    if (!document.querySelector("meta[name=viewport]"))
      say("page-basics", root, "no viewport meta, so phones show a shrunken desktop page");
    if (/user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0*)?\b/.test(document.querySelector("meta[name=viewport]")?.content || ""))
      say("page-basics", root, "the viewport meta stops people zooming");
    if (!document.querySelector("main, [role=main]")) say("page-basics", root, "no main landmark");
    if (heads.length && tops.length !== 1) say("heading-order", tops[1] || heads[0], `${tops.length} level-one headings; a page has one`);
    heads.forEach((el, i) => {
      if (i && level(el) > level(heads[i - 1]) + 1)
        say("heading-order", el, `“${short(el.textContent, 32)}” jumps from level ${level(heads[i - 1])} to ${level(el)}`);
    });
    for (const el of all)
      if (
        el.matches(
          "img:not([alt]), svg[role=img]:not([aria-label]):not([aria-labelledby]):not(:has(> title)), input[type=image]:not([alt])",
        ) &&
        seen(el) &&
        !decorative(el)
      )
        say("no-name", el, "an image without a text alternative");
    for (const el of controls(laid)) {
      const named =
        (!el.matches("input, select, textarea") && label(el)) || // The words in a field are its value or its choices.
        el.getAttribute("aria-label") ||
        el.getAttribute("aria-labelledby") ||
        el.title ||
        el.querySelector("img[alt]:not([alt=''])") ||
        el.querySelector("svg title, [aria-label]:not([aria-label=''])") ||
        el.labels?.length ||
        (el.matches("[type=submit], [type=reset], [type=button]") && el.value);
      if (!named)
        say(
          "no-name",
          el,
          `${el.matches("input, select, textarea") ? "a field without a label" : "a control without a name"}${el.placeholder ? " (a placeholder is not one)" : ""}`,
        );
      const s = css(el);
      if (
        el.matches("input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]), select, textarea") &&
        px(s.fontSize) < 16 &&
        matchMedia("(pointer: coarse)").matches
      )
        say("input-zoom", el, `${px(s.fontSize)} px text makes an iPhone zoom in when the field gets focus`);
    }
    const ids = new Map();
    for (const el of document.querySelectorAll("[id]")) ids.set(el.id, (ids.get(el.id) || 0) + 1);
    for (const [id, n] of ids) if (n > 1 && id) say("page-basics", document.getElementById(id), `${n} elements share the id “${id}”`);
    unreachable();
    links();
    preloads();
    media();
    return { findings };
  }

  // On a return visit Safari takes what a page preloads as it fetched it before; only another address brings a newer file. A name made of words, counts and
  // sizes stays when the contents change, unless it has a query, a version, a hash (at its end or for a folder) or a folder that a bundler fills. Typefaces stay as they are.
  function preloads() {
    const written = /(^|\/)(([a-z]*([A-Z][a-z]+)*|[A-Z]+)(\d{1,4}([a-z]\d*)?)?([-_.@]|$))+$/;
    const marked = /\?|(^|\/)(_|[\da-f]{8,}\/)|\d\.\d|[-.](?!\d+x|[a-z\d]+-[a-z\d-]+\.)(?=[\w-]*[\dA-Z])[\w-]{8}(\.\w+){1,2}$/;
    const ours = file => Object.assign(document.createElement("a"), { href: file }).host === location.host;
    const files = [...document.querySelectorAll("link:is([rel~=preload], [rel~=modulepreload]):not([as=font])")].flatMap(link =>
      [link.getAttribute("href") || "", ...(link.getAttribute("imagesrcset") || "").split(/,\s+/)].map(one => one.trim().split(/\s/)[0]),
    );
    const bare = [...new Set(files)].filter(file => file && written.test(file) && !marked.test(file) && ours(file));
    if (bare.length)
      say(
        "unmarked-preload",
        root,
        `${bare.slice(0, 3).join(", ")}${bare.length > 3 ? ` and ${bare.length - 3} more` : ""}: the address stays when the contents change`,
      );
  }

  function links() {
    const there = id => {
      try {
        return document.getElementById(id) || document.getElementById(decodeURIComponent(id));
      } catch {
        return null; // A lone % spells nothing.
      }
    };
    for (const el of all)
      if (el.matches("a") && seen(el)) {
        const raw = el.getAttribute("href"),
          text = short(el.innerText || el.getAttribute("aria-label") || "", 32);
        if (raw === null ? css(el).cursor === "pointer" : raw === "" || raw === "#" || /^javascript:/i.test(raw))
          say("dead-link", el, `“${text}” leads nowhere (href ${raw === null ? "missing" : JSON.stringify(raw)})`);
        else if (/^#[^/!]/.test(raw || "") && !there(raw.slice(1)) && raw !== "#top")
          say("dead-link", el, `“${text}” points at ${raw}, which is not on the page`);
      }
  }

  function media() {
    for (const el of all)
      if (el.matches("img") && seen(el)) {
        const r = el.getBoundingClientRect(),
          s = css(el),
          svg = /\.svg(\W|$)|^data:image\/svg/.test(el.currentSrc);
        if (el.complete && !el.naturalWidth) {
          say("broken-image", el, `did not load: ${short(el.currentSrc || el.getAttribute("src") || "no source", 80)}`);
          continue;
        }
        if (!r.width || !el.naturalWidth || svg) continue;
        // The picture's own box before any turn, without its padding and border, and a pixel of rounding on a thin one.
        const bare = (size, ...sides) => sides.reduce((left, side) => left - px(s[`padding${side}`]) - px(s[`border${side}Width`]), size),
          wide = bare(el.offsetWidth, "Left", "Right"),
          tall = bare(el.offsetHeight, "Top", "Bottom"),
          ratio = el.naturalWidth / el.naturalHeight;
        if (
          s.objectFit === "fill" &&
          Math.abs(wide / tall / ratio - 1) > 0.04 &&
          Math.abs(wide - tall * ratio) > 1 &&
          Math.abs(tall - wide / ratio) > 1
        )
          say(
            "stretched-image",
            el,
            `drawn at ${Math.round(r.width)} × ${Math.round(r.height)} from ${el.naturalWidth} × ${el.naturalHeight}`,
          );
        const scale =
          s.objectFit === "contain"
            ? Math.min(r.width / el.naturalWidth, r.height / el.naturalHeight)
            : Math.max(r.width / el.naturalWidth, r.height / el.naturalHeight);
        if (scale > 1.3 && r.width > 80) say("soft-image", el, `${el.naturalWidth} px of picture stretched over ${Math.round(r.width)} px`);
      }
  }

  // Whether each face on the page is the one asked for, and whether sizes, colours and edges are chosen or accidental.
  // What marks a page as made by habit. Each of these is on thousands of generated pages, and nobody can say what it is for.
  function habits() {
    const heads = all.filter(el => heading(el) && laid(el) && px(css(el).fontSize) >= 24),
      runs = textRuns(laid);
    const told = (what, els, least) => {
      if (els.length >= least) say("worn-habit", els[0], els.length > 1 ? `${what}, ${els.length} times` : what);
    };
    const capitals = (text, s) =>
      s.textTransform === "uppercase" || (/\p{L}{3}/u.test(text) && text === text.toUpperCase() && text !== text.toLowerCase());
    const pill = el => closest(el, e => e.offsetHeight <= 44 && px(css(e).borderRadius) >= 10 && (painted(e) || edged(e) === 4));
    const over = heads.flatMap(head => {
      const h = head.getBoundingClientRect();
      return (
        runs.find(run => {
          const l = run.lines[0],
            s = css(run.el),
            size = px(s.fontSize);
          return (
            run.lines.length === 1 &&
            run.text.length <= 42 &&
            size <= 15.5 &&
            size < px(css(head).fontSize) * 0.6 &&
            !within(head, run.el) &&
            !closest(run.el, e => e.matches("a, button, nav, header")) &&
            l.bottom <= h.top + 6 &&
            h.top - l.bottom < 56 &&
            (Math.abs(l.left - h.left) < 40 || Math.abs(l.left + l.right - h.left - h.right) < 48) &&
            (capitals(run.text, s) || px(s.letterSpacing) >= size * 0.04 || /mono|courier|consolas/i.test(s.fontFamily) || pill(run.el))
          );
        }) ?? []
      );
    });
    told(
      `a small label such as “${over[0] ? short(over[0].text, 30) : ""}” stands over the headings`,
      over.map(run => run.el),
      3,
    );
    const face = el => `${css(el).fontFamily.split(",")[0]} ${css(el).fontStyle}`;
    told(
      "part of a heading turns italic or into another face",
      heads.filter(head => [...head.querySelectorAll("*")].some(el => clean(el.textContent) && face(el) !== face(head))),
      2,
    );
    told(
      "letters filled with a gradient",
      all.filter(
        el =>
          seen(el) &&
          px(css(el).fontSize) >= 24 &&
          clean(el.textContent) &&
          css(el).backgroundImage.includes("gradient") &&
          [css(el).backgroundClip, css(el).webkitBackgroundClip].includes("text"),
      ),
      1,
    );
    const tile = el => {
      const r = el.getBoundingClientRect();
      return (
        r.width >= 24 &&
        r.width <= 76 &&
        Math.abs(r.width - r.height) < 4 &&
        painted(el) &&
        px(css(el).borderRadius) >= 4 &&
        !!el.querySelector("svg, img") &&
        !el.matches("a, button")
      );
    };
    told(
      "icons in tinted tiles over short texts",
      all
        .filter(el => el.children.length > 2)
        .flatMap(el => {
          const cards = [...el.children].filter(
            card => laid(card) && card.querySelector("h2, h3, h4, strong, b") && [...card.querySelectorAll("*")].slice(0, 5).some(tile),
          );
          return cards.length > 2 ? cards : [];
        }),
      3,
    );
    told(
      "cards with one coloured edge",
      all.filter(el => {
        const s = css(el),
          left = px(s.borderLeftWidth);
        return left >= 2 && left <= 8 && edged(el) === 1 && painted(el) && el.offsetHeight >= 40 && seen(el);
      }),
      2,
    );
    told(
      "emoji in place of icons",
      runs.filter(run => /^\p{Emoji_Presentation}\uFE0F?$/u.test(run.text)).map(run => run.el),
      2,
    );
  }

  // A camera from kit/take.js says how large each pixel of its pictures gets where it rests.
  function rests() {
    for (const el of all) {
      const soft = (el.rests?.() ?? []).filter(one => one.blown > 1.8);
      if (soft.length)
        say(
          "soft-rest",
          el,
          `${soft.map(one => Math.round(one.at * 100)).join(", ")}% of the way in, one pixel of the picture fills up to ${Math.max(...soft.map(one => one.blown)).toFixed(1)} of a sharp laptop's`,
        );
    }
    return { findings, any: all.some(el => el.rests) };
  }

  function system() {
    habits();
    const runs = textRuns().filter(run => !decorative(run.el)),
      ruler = document.createElement("canvas").getContext("2d");
    const bare = family => family.trim().replace(/^["']|["']$/g, ""),
      faces = [...document.fonts];
    const generic =
      /^(serif|sans-serif|monospace|cursive|fantasy|system-ui|ui-[a-z-]+|math|emoji|-apple-system|BlinkMacSystemFont|SF (Pro|Mono|Compact).*|New York|Helvetica( Neue)?|Arial.*|Segoe UI.*|Menlo|Monaco|Consolas|Courier.*|Georgia|Times.*|Verdana|Tahoma|Trebuchet MS|Avenir.*|Palatino.*|Cambria|Calibri)$/i; // Present on some systems, with others behind them in the list.
    const drawn = family =>
      ["monospace", "serif"].some(other => {
        const width = font => {
          ruler.font = `40px ${font}`;
          return ruler.measureText("Hamburgefonstiv 0123").width;
        };
        return width(`"${family}", ${other}`) !== width(other);
      });
    const used = new Map();
    for (const run of runs) {
      const s = css(run.el),
        id = [bare(s.fontFamily.split(",")[0]), s.fontWeight, s.fontStyle].join("|");
      if (!used.has(id)) used.set(id, run);
    }
    const missing = new Set();
    for (const [id, run] of used) {
      const [family, weight, style] = id.split("|");
      if (generic.test(family) || missing.has(family)) continue;
      if (!drawn(family)) {
        missing.add(family);
        say("fallback-font", run.el, `“${family}” is not loaded, so visitors see the next face in the list`);
        continue;
      }
      const own = faces.filter(face => bare(face.family) === family);
      if (!own.length || css(run.el).fontSynthesis === "none") continue;
      const spans = own.map(face => face.weight.split(" ").map(w => ({ normal: 400, bold: 700 })[w] || +w)),
        heaviest = Math.max(...spans.flat());
      if (+weight >= 600 && heaviest < 600)
        say("faux-style", run.el, `“${family}” has no weight near ${weight}; the browser smears weight ${heaviest} to fake it`);
      if (style.startsWith("italic") && !own.some(face => face.style !== "normal"))
        say("faux-style", run.el, `“${family}” has no italic loaded; the browser slants the upright to fake it`);
    }
    const sizes = new Map();
    for (const run of runs) {
      const size = Math.round(px(css(run.el).fontSize) * 10) / 10,
        row = sizes.get(size) || { size, letters: 0, el: run.el };
      row.letters += run.text.length;
      sizes.set(size, row);
    }
    const scale = [...sizes.values()].sort((a, b) => a.size - b.size);
    scale.forEach((row, i) => {
      const next = scale[i + 1];
      if (next && next.size < 24 && next.size - row.size < 0.9)
        say("near-twins", next.el, `text at ${row.size} px and ${next.size} px: too close to read as a choice`);
    });
    centring(runs);
    if (scale.length > 12) say("many-sizes", scale[0].el, `${scale.length} text sizes: ${scale.map(r => r.size).join(", ")}`);
    if (view.w >= 1000) edges(runs);
    const buttons = new Set(
      controls()
        .filter(
          el =>
            el.matches("button, [role=button], input[type=submit], a") &&
            (painted(el) || edged(el) === 4) &&
            el.getBoundingClientRect().height <= 72 && // A taller one is a card or a block on a plan, as high as what it holds.
            clean(el.innerText || el.value || ""),
        )
        .map(el => {
          const s = css(el);
          return `${Math.round(el.getBoundingClientRect().height)} px tall, ${s.borderRadius} corners, ${s.fontSize} type`;
        }),
    );
    return {
      findings,
      sizes: scale.map(({ size, letters }) => ({ size, letters })),
      faces: [...new Set([...used.keys()].map(id => id.split("|")[0]))],
      buttons: [...buttons],
    };
  }

  // A label sits in the middle of its button by its capitals, not by the box its typeface claims.
  function centring(runs) {
    const pen = document.createElement("canvas").getContext("2d");
    for (const el of controls()) {
      const own = runs.filter(run => within(el, run.el)),
        s = css(el),
        r = el.getBoundingClientRect();
      if (
        !el.matches("button, [role=button], a") ||
        !(painted(el) || edged(el) === 4) ||
        own.length !== 1 ||
        own[0].lines.length !== 1 ||
        r.height > 90 ||
        el.children.length > 1
      )
        continue;
      const t = css(own[0].el),
        l = own[0].lines[0];
      pen.font = `${t.fontStyle} ${t.fontWeight} ${t.fontSize} ${t.fontFamily}`;
      const m = pen.measureText("H"),
        base = l.top + (l.height * m.fontBoundingBoxAscent) / (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent);
      const top = r.top + px(s.borderTopWidth),
        bottom = r.bottom - px(s.borderBottomWidth),
        off = base - m.actualBoundingBoxAscent / 2 - (top + bottom) / 2;
      if (Math.abs(off) > Math.max(1.6, r.height * 0.045))
        say("off-centre", el, `“${short(own[0].text, 24)}” sits ${Math.abs(off).toFixed(1)} px ${off < 0 ? "high" : "low"} in its button`);
    }
  }

  // The page with every text 40% longer, as another language, a real name or a busy day will make it.
  async function stretch() {
    for (const run of textRuns())
      if (!run.el.closest("script, style, svg, [aria-hidden=true]") && /\p{L}{2}/u.test(run.text))
        run.node.data = `${run.node.data.trimEnd()} ${run.text.slice(0, Math.ceil(run.text.length * 0.4))} `;
    dispatchEvent(new Event("resize")); // A page that measures its words measures them again.
    await new Promise(done => setTimeout(done, 200));
    layout();
    const broke = ["sideways-scroll", "cut-off", "text-overlap", "escapes-box"];
    return {
      findings: findings.filter(f => broke.includes(f.rule)).map(f => ({ ...f, rule: "long-text", note: `with 40% more text: ${f.note}` })),
    };
  }

  // Texts that can both be read now, one over the other: steps of a scene that share a moment, or an entrance the reader scrolled past.
  function clashes() {
    overlaps(readable().flatMap(({ run, lines }) => lines.map(l => ({ run, l }))));
    return { findings };
  }

  // Left edges that almost line up. Large type is left out: it is often moved by eye to look aligned.
  function edges(runs) {
    const rows = new Map(),
      note = (x, el) => {
        const at = Math.round(x * 2) / 2;
        if (!rows.has(at)) rows.set(at, []);
        rows.get(at).push(el);
      };
    const blocks = new Set(
      runs
        .filter(run => px(css(run.el).fontSize) < 40 && css(run.el).textAlign !== "center")
        .map(run => closest(run.el, e => /block|flex|grid|list-item|table-cell/.test(css(e).display))),
    );
    for (const el of blocks)
      if (el && el !== document.body) {
        const s = css(el),
          r = el.getBoundingClientRect();
        if (r.width > 40 && s.textAlign !== "center" && !s.justifyContent.includes("center"))
          note(r.left + px(s.paddingLeft) + px(s.borderLeftWidth), el);
      }
    // A picture without words of its own is scenery; only what the page shows has an edge to keep.
    for (const el of all)
      if (
        el.matches("img:not([alt='']), video, canvas, table, form, figure") &&
        seen(el) &&
        !decorative(el) &&
        el.getBoundingClientRect().width > 120
      )
        note(el.getBoundingClientRect().left, el);
    const lines = [...rows]
      .filter(([, els]) => els.length > 1 || els[0].matches("img, video, canvas, table, form, figure"))
      .sort((a, b) => a[0] - b[0]);
    let told = 0;
    lines.forEach(([x, els], i) => {
      const next = lines[i + 1];
      if (told < 4 && next && next[0] - x > 1 && next[0] - x <= 6 && Math.max(els.length, next[1].length) > 2) {
        told++;
        say(
          "near-miss",
          next[1][0],
          `its left edge is ${next[0] - x} px from ${els.length > 1 ? `${els.length} edges` : "the one"} at ${x} px (such as ${name(els[0])})`,
        );
      }
    });
  }

  /** The same element after the page has been opened again: its place among its neighbours, all the way down. */
  const way = el => {
    const steps = [];
    for (let e = el; e && e !== document.body; e = outer(e)) steps.unshift(kids(e.parentNode).indexOf(e));
    return steps.join(".");
  };

  /** From here on the page writes nothing, opens nothing and goes nowhere, whoever presses its buttons, and `hit` hears what it tried. */
  function hold(hit, pressed) {
    // Another window would be out of sight, so nothing opens one.
    const stay = (el, button) => {
      Element.prototype.setAttribute.call(el, "target", "_self");
      button?.setAttribute("formtarget", "_self");
    };
    for (const el of all) if (["form", "a", "area"].includes(el.localName)) stay(el);
    const rooms = place => [place, ...Array.from({ length: place.length }, (_, i) => place[i]).flatMap(rooms)]; // The page and the frames in it.
    for (const place of rooms(window))
      try {
        Object.assign(place[Symbol.for("nicodeen.held")] ?? {}, { on: true, hit });
        place.addEventListener(
          "submit",
          event => {
            hit();
            stay(event.target, event.submitter);
          },
          true,
        );
        place.addEventListener("click", event => event.composedPath().forEach(el => el.href && stay(el)), true);
      } catch {
        /* A frame of another site keeps to itself. */
      }
    for (const type of "reset invalid toggle command scroll input change focusin play pause fullscreenchange copy".split(" "))
      addEventListener(type, hit, true);
    addEventListener("click", event => !(pressed() && within(pressed(), event.composedPath()[0])) && hit(), true); // A button may press something for the visitor, such as a file field.
    window.navigation?.addEventListener("navigate", event => {
      hit();
      if (event.cancelable) event.preventDefault();
    });
    addEventListener("submit", event => event.preventDefault());
    for (const [on, key] of [
      [window, "fetch"],
      [XMLHttpRequest.prototype, "send"],
      [Storage.prototype, "setItem"],
      [Storage.prototype, "removeItem"],
      [Location.prototype, "reload"],
    ]) {
      const real = on[key];
      if (real)
        try {
          on[key] = function (...args) {
            hit();
            return real.apply(this, args);
          };
        } catch {
          /* As above. */
        }
    }
  }

  // Every button is pressed once, except those `given` that were pressed before. One that changes nothing, asks for nothing and goes nowhere is a drawing of a button.
  async function press() {
    let hits = 0,
      learning = true,
      pressing = null;
    const hit = () => {
        hits++;
      },
      pause = ms => new Promise(done => setTimeout(done, ms)),
      own = new WeakMap();
    const observer = new MutationObserver(records => {
      for (const { target, type, attributeName } of records) {
        // What a page changes by itself says nothing about a button.
        const what = attributeName ?? type;
        if (!own.has(target)) own.set(target, new Set());
        if (learning) own.get(target).add(what);
        if (!own.get(target).has(what)) hit();
      }
    });
    for (const tree of [document, ...trees.slice(1)])
      observer.observe(tree, { subtree: true, childList: true, attributes: true, characterData: true });
    hold(hit, () => pressing);
    await pause(1500);
    learning = false;
    const noise = hits;
    await pause(500);
    if (hits > noise + 2) return { findings, tried: [], dead: [], left: [], busy: true }; // The page changes on its own, so silence proves nothing.
    const chosen = el =>
      ["aria-selected", "aria-pressed", "aria-current", "aria-checked"].some(a => el.hasAttribute(a) && el.getAttribute(a) !== "false") ||
      el.matches(".active, .is-active, .selected, .is-selected, .current, .on");
    const open = modal(),
      buttons = controls().filter(
        el =>
          el.matches(
            "button, [role=button], [role=tab], [role=switch], summary, input[type=button], input[type=submit], input[type=reset]",
          ) &&
          !el.matches(":disabled, [aria-disabled=true]") &&
          !/^(?!#$|javascript:)./i.test(el.getAttribute("href") ?? "") && // A link that looks like a button goes somewhere.
          !chosen(el) &&
          (!open || within(open, el)), // What lies behind an open dialog nobody can press.
      ),
      ways = new Map(buttons.map(el => [el, way(el)])),
      left = buttons.filter(el => !given.includes(ways.get(el))).slice(0, 80);
    /** Wait until the page has been quiet for a while: a late answer to the last button says nothing about the next one. */
    const calm = async (quiet = 120) => {
      for (let was = -1, i = 0; was !== hits && i < 10; i++) {
        was = hits;
        await pause(quiet);
      }
    };
    // As a pointer does it: some components open on the way down and never listen for a click.
    const how = { bubbles: true, cancelable: true, composed: true, button: 0, pointerId: 1, pointerType: "mouse", isPrimary: true };
    const responds = async (el, patience) => {
      el.scrollIntoView({ block: "center", behavior: "instant" });
      await calm();
      const before = hits;
      pressing = el;
      for (const [Kind, type] of [
        [PointerEvent, "pointerdown"],
        [MouseEvent, "mousedown"],
        [PointerEvent, "pointerup"],
        [MouseEvent, "mouseup"],
      ])
        el.dispatchEvent(new Kind(type, how));
      if (el.click) el.click();
      else el.dispatchEvent(new MouseEvent("click", how));
      for (let i = 0; i < 9; i++) await null; // Only what the press itself did, and what was told of it: anything later may be another button's.
      const once = hits > before;
      for (let i = 0; i < patience && hits === before; i++) await pause(50);
      return once ? "at once" : hits > before ? "later" : "";
    };
    const tried = [],
      unsure = new Map(), // With whether they answered, but late.
      dead = [],
      over = performance.now() + 120_000; // What there is no time for waits for the next round.
    for (const el of left)
      if (performance.now() < over && el.isConnected && seen(el) && !chosen(el)) {
        tried.push(ways.get(el));
        const answer = await responds(el, 5);
        if (answer !== "at once") unsure.set(el, !!answer);
      }
    if (unsure.size) await calm(1000); // By then notices have gone, and a page that ignores quick second taps on purpose takes the next one.
    for (const [el, late] of unsure) {
      if (performance.now() > over) tried.splice(tried.indexOf(ways.get(el)), 1);
      else if (el.isConnected && seen(el) && !chosen(el) && !(await calm(400), await responds(el, 24)))
        dead.push({
          at: name(el),
          way: ways.get(el),
          late,
          text: short(label(el) || el.getAttribute("aria-label") || el.value || "", 32),
          box: box(el.getBoundingClientRect()),
        });
    }
    return { findings, tried, dead, left: [...ways.values()].filter(one => !given.includes(one) && !tried.includes(one)) };
  }

  /** Guard the page before scrolling or focusing. Let the pointer and focus settle before measuring the click itself. */
  async function aim() {
    const el = all.find(el => way(el) === given);
    if (!el || !seen(el)) return null;
    const heard = (globalThis[Symbol.for("nicodeen.heard")] = { times: 0 });
    hold(
      () => {
        heard.times++;
      },
      () => el,
    );
    el.scrollIntoView({ block: "center", behavior: "instant" });
    el.focus({ preventScroll: true });
    await new Promise(done => setTimeout(done, 150));
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  /** From here on words that change by themselves, such as a clock's, leave this disposable page: their next change would look like an answer. */
  function hush() {
    const el = all.find(el => way(el) === given);
    const own = new MutationObserver(records => {
      for (const { target } of records) {
        const words = target.nodeType === Node.TEXT_NODE ? target.parentElement : target;
        if (words?.style && !words.contains(el) && !el?.contains(words)) words.style.setProperty("visibility", "hidden", "important");
      }
    });
    for (const tree of [document, ...trees.slice(1)]) own.observe(tree, { subtree: true, childList: true, characterData: true });
  }
  /** How often the page has tried something since. */
  const heard = () => globalThis[Symbol.for("nicodeen.heard")].times;

  // Every block of words with its role, for checks on what the page says.
  function words() {
    const blocks = new Map(),
      data = "input, select, svg, canvas, output, code, pre, kbd, samp",
      lies = (el, inside) => !!closest(el, e => e.matches(inside)),
      quoted = e => e.localName === "q" && clean(e.textContent).length >= 24, // Somebody's words. A shorter one names a button.
      boundary = e =>
        quoted(e) ||
        e.matches(`${data}, [data-sample], blockquote cite, blockquote footer`) ||
        (/block|flex|grid|list-item|table/.test(css(e).display) &&
          (!/^inline-/.test(css(e).display) || e.matches("button, [role=button], a"))),
      touches = (one, next) => {
        const [a, b] = [one.lines.at(-1), next.lines[0]];
        return (
          !/\s$/.test(one.node.data) &&
          !/^\s/.test(next.node.data) &&
          Math.abs(b.left - a.right) < Math.min(a.height, b.height) * 0.12 &&
          Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0
        );
      };
    function kind(el) {
      if (lies(el, data)) return "data";
      if (quoted(el)) return "quote";
      if (closest(el, heading)) return "heading";
      const control = closest(el, e => e.matches("button, [role=button], a"));
      if (control && !control.querySelector("p, h1, h2, h3, h4, li, blockquote")) return "control"; // A card that is a link still says things.
      return lies(el, "blockquote, q") && !lies(el, "cite, footer, figcaption") ? "quote" : "text";
    }
    // Keep calculated values and samples separate from the prose that still needs a source.
    // What a closed answer holds is said as well, and is read without opening it.
    let last;
    for (const run of textRuns(el => el.checkVisibility() || lies(el, "details:not([open])"))) {
      const el = closest(run.el, boundary) || run.el;
      const row = blocks.get(el) || {
        at: name(el),
        text: "",
        prose: "",
        size: 0,
        box: box(el.getBoundingClientRect()),
        kind: kind(el),
        sample: lies(el, "[data-sample]"),
      };
      const seam = last && blocks.get(el) && touches(last, run) ? "" : " "; // A number whose parts are styled apart is one number.
      last = run;
      row.text = clean(`${row.text}${seam}${run.text}`);
      if (!run.el.closest("code, pre, kbd, samp")) row.prose = clean(`${row.prose}${seam}${run.text}`);
      row.size = Math.max(row.size, px(css(run.el).fontSize));
      blocks.set(el, row);
    }
    const unmarked = [...document.querySelectorAll("[data-sample]")].filter(
      el =>
        seen(el) &&
        !/\b(samples?|examples?|illustrat\w+|demo|made[- ]up|invented)\b/i.test(el.innerText + " " + (el.getAttribute("aria-label") || "")),
    );
    for (const el of unmarked) say("unmarked-sample", el, "holds sample data, but nothing the visitor can read says so");
    return { findings, blocks: [...blocks.values()] };
  }

  const passes = { layout, texts, between, clashes, start, focus, structure, system, rests, press, aim, hush, heard, words, stretch };
  return passes[pass]();
};
