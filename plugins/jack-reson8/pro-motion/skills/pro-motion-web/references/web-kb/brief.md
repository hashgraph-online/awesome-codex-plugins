# 从案例到可执行的动效规格

## Decide before coding

1. Describe one change the visitor should understand. Name a persistent subject and the exact event that resolves it. If a static image explains it equally well, keep the image and reserve motion for feedback.
2. Pick a primary mechanism and at most two supports. Write down one attractive effect you rejected and why. Use the award survey to compare implementations. Record the build identifier, observation date, viewport, frame rate and event boundaries. Distinguish [code], [recording], [inference] and [proposal]. Timings in JS may be scaled or interrupted.
3. Draw a silhouette strip at the entrance, first overlap, maximum occlusion, handoff and exit. Keep the same ID highlighted. Test the in-between frame before adding materials. Hide all overlays and check the choreography. Freeze motion and check typographic hierarchy independently.
4. Assign ownership. Scroll controls composition, velocity can add a bounded transient, wall time powers optional ambient motion. Give every state one writer. On seek, cancel easing and rebuild the base pose directly. On pointer release, decay residual effects with elapsed seconds. Never use a frame counter as scroll progress.
5. Specify one fallback per fragile dependency. Use DOM for text, navigation and forms. CSS transforms work for a few independent planes. Use a depth buffer for intersecting meshes and render targets only for effects crossing silhouettes. Avoid a perpetual GPU loop on a still frame.

## Copy into docs/site/technique-sheets.md alongside W0

- Product verb / subject ID / final user action
- Three relevant winners per mechanism, URLs, dated evidence, alternative rejected
- Original content, typography, material and composition choices
- Layer | coordinate space | input | key poses | easing | overlap | owner | fallback
- Progress interval | user action | subject pose | camera | type safe area | test
- Input interruption, keyboard equivalence, deep links, motion preference, resource disposal
- Maximum acceptable device cost, measured baseline, first simplification, retest

### Worked brief · Sound archive / 唱片档案（原创参数）

Build an archive where a visitor can locate one recording by year. Use twelve original sleeve designs and a stable record ID. Keep the year and play action in semantic HTML. A single amber sleeve provides the tracking target. Use one axial extraction plus a quiet type reveal. Reject pointer trails because they obscure the label. No autoplay.

| p | Blocking | Acceptance |
|---|---|---|
| 0–.18 | Offset stack, amber record third, title in left 34% | First record and year link work without JS |
| .18–.46 | Open a fan around a low pivot, delay each by .008 p | At least one thin edge, no mirrored type |
| .46–.62 | Pull selected sleeve 0.24 of the short side along its own radius | Selection clears adjacent sleeves before turning |
| .62–.87 | Match projected corners to the measured year grid, release label after .78 | Cover and DOM cell agree within 2 CSS px |
| .87–1 | Hold camera still, enable playback on explicit action | Keyboard activation and wheel continuation agree |

Use the **measured** sticky travel, not a fixed number of viewport heights. Example for a story with no extra vertical padding and sticky top zero:

```js
function measure(story, stage) {
  const top = scrollY + story.getBoundingClientRect().top
  const travel = Math.max(0, story.offsetHeight - stage.offsetHeight)
  const bound = v => Math.max(0, Math.min(1, v))
  return {
    read: () => travel ? bound((scrollY - top) / travel) : 1,
    seek: p => scrollTo({top: top + travel * bound(p), behavior: 'instant'})
  }
}
```

Recompute after fonts, media, orientation or content above the stage changes. Anchors call seek. Highlight from read. A native fallback presents a list, visible play controls and no sticky spacer. On portrait, reserve the lower quarter for the caption and change the fan to a shallow arc. Never shrink the desktop composition uniformly.

### Production adapter for study 01

```js
// CSS right/down/toward camera → Three right/up/toward camera.
// Centered plane, unit geometry, no parent transform. Camera at z = distance.
// fov = 2 * atan(stageHeight / (2 * distance)) in degrees.
function applyPose(mesh, a) {
  mesh.position.set(a.x, -a.y, a.z)
  mesh.rotation.set(-a.rx, a.ry, -a.rz, 'XYZ')
  mesh.scale.set(a.width, 1.3 * a.width, 1)
}
```

Use a designed back face for readable labels. When a card becomes a DOM tile, transfer focus only for user-initiated navigation. Dispose textures when the chapter unmounts.

## Run the same acceptance sequence for each proposal

At 1440×900, 390×844 and short landscape, record slow travel, a fast jump, release midway and reverse. Compare direct .37 with .85 → .37 after residuals settle. Inspect the same subject and four corners. Switch presets mid-scroll, resize while pinned, enter at a deep link, tab past the scene, throttle image decode, disable WebGL and enable reduced motion. Report measured results and anything untested separately. If the identity or reading order breaks, fix it before adding a shader.
