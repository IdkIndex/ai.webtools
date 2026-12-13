# Random Wheel Spinner — Implementation Plan

Status: ready to implement. No source files were changed while planning.

## Repo findings (basis for this plan)

- Static, framework-free site. `index.html` fetches `tools.json` at runtime and builds one card per entry (`./tools/<file>`); no build step, no `package.json`, no lint/test tooling.
- Only two tools exist: `tools/rng.html`, `tools/scientific-calculator.html`. Each is a single standalone file with inline `<style>` + inline `<script>` at end of `<body>`, global functions, no modules.
- Tool-page conventions to copy exactly:
  - Inter from Google Fonts with system-font fallback (`'Inter', -apple-system, BlinkMacSystemFont, sans-serif`) — graceful offline, no other CDN.
  - Body `#f4f6f9`, text `#333`; white cards, `border-radius: 0`, shadow `0 4px 15px rgba(0,0,0,.08)`.
  - Fixed `.repo-link` top-left, `#007bff`, text `IdkIndex/ai.webtools`, href `../index.html`.
  - Headings `#222`, 22–24px, `letter-spacing:-0.5px`; secondary text `#64748b`; borders `#e2e8f0`.
  - Primary buttons `#007bff` → hover `#0056b3`; secondary buttons `#f8fafc/#e2e8f0` → hover `#e2e8f0`.
  - Labels 11px bold uppercase `#666`; inputs `#ccc` border, `#fafafa` bg, blue focus border.
  - Unobtrusive extras live in a `<details>` "More Options" block (see `rng.html`).
  - Mobile breakpoint `520px`, body top padding `54px` when stacked under the repo link.
  - Tool pages have **no** site header/footer — do not add one.
- `rng.html` already contains a reusable DOM confetti burst (45 pieces, CSS variables `--x/--y/--rotation`, cleanup on `animationend`). Reuse/adapt that pattern; do not import a library.
- `tools.json` is a plain array of `{name, file, description}`; the homepage needs **no** edit to list a new tool.

## Chosen defaults (implementer should not re-litigate these)

These were unspecified in the request; the defaults below keep v1 simple and are reversible before implementation if the owner disagrees:

1. **Persistence:** entries + option toggles persist in `localStorage` (key `ai-webtools:random-wheel:v1`), wrapped in `try/catch` with in-memory fallback. Samples load only when nothing valid is saved ("first opened"). Rotation/last-winner are not persisted.
2. **Color customization:** 3 preset themes (8 color pairs each), chosen from a `<select>` in Options. No per-entry color picker in v1.
3. **Reset semantics:** `Reset` restores the entry list as of the last *manual* edit (add/edit/remove/shuffle), undoing winner-removals and Clear-all made since; also zeroes rotation and clears the winner. See §4 snapshot rule.
4. **Limits:** max 100 entries, max 40 chars per entry (`maxlength`). Samples: `Alex, Jamie, Sam, Taylor, Jordan, Casey`.
5. **Sound/confetti default ON, remove-winner default OFF** (both are checkboxes in Options).

---

## 1. Files to create or modify

| File | Action |
|---|---|
| `tools/random-wheel.html` | **Create.** The whole tool: HTML, CSS, vanilla JS, inline like the other tools. Estimated 900–1,100 lines. |
| `tools.json` | **Modify.** Append one entry only: `{"name":"Random Wheel Spinner","file":"random-wheel.html","description":"Spin a colorful wheel to randomly pick a winner from your entries."}` Keep existing formatting/indent. |

Explicitly **not** modified: `index.html` (auto-renders from `tools.json`), `tools/rng.html`, `tools/scientific-calculator.html`, `LICENSE`.

## 2. Wheel layout and interface

Desktop (≥ 861px): header above a two-column grid; wheel left (hero), editor right.

```
<a class="repo-link">…</a>                     (copy from existing tools verbatim)
<main class="layout">                          max-width 1080px, margin auto
  <header class="page-head">                   index.html h1/p styles: 30px/#222 + 15px/#64748b
    <h1>Random Wheel Spinner</h1>
    <p>Enter names, spin the wheel, pick a winner.</p>
  </header>
  <div class="columns">                        grid minmax(0,1fr) 340px, gap 24px, align-items:start
    <section class="card wheel-card">
      <div class="wheel-stage">                position:relative; width:min(100%,560px); aspect-ratio:1; margin:auto
        <div class="pointer"></div>           top-center triangle, z-index above canvas
        <canvas id="wheel"></canvas>          the rotating element (CSS transform on the canvas itself)
        <button id="spinBtn" class="hub">SPIN</button>  absolute center hub
      </div>
      <p id="spinHint" role="status" aria-live="polite">…</p>
      <p id="lastWinner" hidden>Last winner: <strong></strong></p>
    </section>
    <aside class="card editor-card">
      <h2>Entries</h2> <span id="entryCount">
      <form id="addForm"><input id="newEntry" maxlength="40"><button>Add</button></form>
      <fieldset id="editorFieldset">
        <ul id="entryList"></ul>
        <div class="actions"> Shuffle | Reset | Clear all </div>
        <details> <summary>Options</summary> …checkboxes + theme select… </details>
        <p class="hint">Duplicates are separate entries. Add at least 2 to spin.</p>
      </fieldset>
    </aside>
  </div>
</main>
<dialog id="winnerDialog">…</dialog>
<script>…</script>
```

Key styling decisions:

- Hub SPIN button is the single obvious CTA (Wheel-of-Names style): circular, ~25% of wheel diameter (min 88px), white bg, 3px `#007bff` border, blue bold `SPIN`, shadow `0 4px 15px rgba(0,0,0,.15)`. `:disabled` grey. It covers the canvas center, so segment labels are drawn in the outer ~60% of the radius and never under the hub.
- Pointer: CSS triangle (`border-left/right:5px transparent` inverted / or a rotated square), `#111827`, positioned `top:-4px; left:50%`, `transform: translateX(-50%)`, `transform-origin: 50% 0`, `z-index:4`, drop shadow. Tick animation class rotates it −14° briefly.
- Cards, inputs, buttons, `.repo-link` copied from existing tools (see findings). Sharp corners everywhere (`border-radius:0` on cards/inputs/buttons; canvas and hub are the only circles).
- All editor touch targets ≥ 40px tall; remove buttons ≥ 36px.
- Editor list scrolls internally if long: `max-height: 320px; overflow-y:auto` (pattern already used for history tables).
- Native `<dialog>` for the winner (see §7) — no custom modal CSS/framework.

## 3. Entry management

State model — entries are objects so duplicates are distinct and colors survive shuffling:

```js
let entries = [];        // [{ id:number, label:string, colorIndex:number }]
let nextId = 1, nextColor = 0;
let rotation = 0;        // degrees, normalized to [0,360) after each spin
let spinning = false;
let winnerIndex = -1;    // index into entries at spin end
```

- **IDs** make duplicate handling testable: two `Sam` rows are separate objects; removing the 2nd `Sam` removes exactly that row.
- **Color:** `colorIndex` assigned at add time (`nextColor++`), drawn as `theme[colorIndex % theme.length]`. Colors travel with the entry across shuffle/removal. Row swatch dot shows the same color.
- **Add:** `<form>` submit (so Enter in the input works natively) → `preventDefault()`, trim, ignore empty (keep focus, set hint text "Enter a name first." briefly), enforce 100-entry cap (hint "Maximum 100 entries."), push entry, clear + refocus input, re-render list + wheel, save, refresh reset snapshot.
- **Edit:** each row is a text `<input>` (not double-click-to-edit — obviousness first). Commit on `change` (blur/Enter): trim; if empty, revert to previous label (safer than deleting on accidental clear); if unchanged, no-op; else update, re-render wheel + swatch, save, refresh snapshot. Do **not** re-render the list on commit (would lose focus); only update wheel canvas.
- **Remove:** per-row `×` button, `aria-label="Remove <label>"`. Splice by index, re-render list + wheel, save, refresh snapshot. Removing down to 0/1 entries is allowed (wheel draws placeholder/single segment, SPIN disabled).
- **List rendering:** build rows with `createElement`/`textContent`/`.value` only — **never `innerHTML` with user text** (a name like `<img onerror>` must display literally). Use event delegation on the `<ul>` for `click` (remove) and `change` (edit).
- **Shuffle:** Fisher–Yates on `entries`, re-render, save, refresh snapshot. No-op (but harmless) with < 2 entries.
- **Clear all:** `entries = []`, re-render, save, does **not** refresh snapshot (so Reset can undo it).
- **Reset snapshot:** `resetSnapshot = {entries: deepClone, nextId, nextColor}`, refreshed after add/edit/row-remove/shuffle (the manual edits), and initialized from loaded state. **Not** refreshed after winner-removal or Clear-all. `Reset` button: restore snapshot (deep clone again so later edits don't mutate it), `rotation = 0`, apply transform, clear winner highlight + last-winner, re-render, save.
- **Count/hint:** `#entryCount` text "`N entries`" (singular handled); `#spinHint` shows "Add at least 2 entries to spin." when `n < 2`, "Spinning…" during a spin, otherwise "Click SPIN when you're ready."
- **Persistence:** `save()` writes `{entries, nextId, nextColor, options}` JSON; `load()` validates (array, string labels, numeric indexes) and falls back to samples on any error. All wrapped in `try/catch` (file:// and private-mode safe). Save on every mutation and on option changes. No debounce needed at this scale, but a tiny `queueMicrotask`/timeout coalescing is fine.

## 4. Wheel rendering and segment generation

Canvas 2D (not DOM/conic-gradient): crisp rotated labels, DPR-aware, trivially redrawn on resize.

- **Size:** logical size = `canvas.clientWidth` (stage is square via `aspect-ratio:1`). On `ResizeObserver` of the stage (fallback: debounced `window resize`), set `canvas.width = size * devicePixelRatio`, `ctx.setTransform(dpr,0,0,dpr,0,0)`, redraw. Rotation is a CSS transform on the canvas element, so redraws never disturb the spin angle.
- **Geometry convention (critical, follow exactly):** angles measured **clockwise from top** in application code. Segment `i` of `n` occupies `[i*seg, (i+1)*seg)` where `seg = 360/n`. When drawing, canvas arc angle for a clockwise-from-top angle `θ` is `-π/2 + θ*π/180` (canvas arc with `anticlockwise=false` proceeds clockwise visually).
- **Draw steps:** clear; for each segment: path moveTo(center) → arc → closePath → fill `theme[colorIndex % len].bg`; stroke separators white 2px. Outer rim: circle stroke `#ffffff` 3px + CSS `box-shadow` on canvas (circle, `border-radius:50%`). Center: white circle under the hub button (cosmetic, mostly hidden).
- **Labels:** `ctx.save(); translate(cx,cy); rotate(midAngleRad); textAlign='right'; textBaseline='middle'; fillStyle = fg; fillText(label, radius-16, 0); restore()`. All labels radial along +x after rotation (standard wheel look; labels on the left half are upside-down — accepted for v1 simplicity, matches most simple wheels).
- **Label fit:** `maxTextPx = radius * 0.58`. Start font `bold ${clamp(radius*0.055, 11, 22)}px Inter, sans-serif`; while `measureText(label).width > maxTextPx` and font > 10px, decrease by 1px and re-measure. If still too wide at 10px, ellipsize: drop trailing chars + `…` until it fits. Editor rows and the winner dialog always show the full label. (For very large `n` labels will ellipsize heavily — acceptable; cap is 100.)
- **0 entries:** grey (`#e2e8f0`) full circle, `#64748b` centered text "Add entries to start" (horizontal, unrotated).
- **1 entry:** full circle in its color, label drawn horizontally across the middle (special-case the text rotation).
- **Winner highlight:** when `winnerIndex >= 0` and not spinning, redraw that segment with an extra `#111827` 4px inner stroke (arc + radial lines) so the winning segment is visibly marked before/after the dialog.
- **Themes** (8 `{bg, fg}` pairs each; foreground precomputed for contrast — white text except on amber/yellow):
  - *Default:* `#2563eb, #dc2626, #16a34a, #f59e0b(dark text), #9333ea, #0891b2, #db2777, #475569`.
  - *Ocean:* `#0c4a6e, #0369a1, #0891b2, #0f766e, #059669, #0284c7, #1d4ed8, #155e75` (all white text).
  - *Sunset:* `#dc2626, #ea580c, #f59e0b(dark), #eab308(dark), #db2777, #9333ea, #7c3aed, #991b1b`.
  - Changing theme re-renders wheel + all swatches. Store theme name in options.

## 5. Random winner selection algorithm

Equal probability per **entry occurrence** (duplicates included), pointer-accurate by construction.

```js
function pickWinnerIndex(n) { return Math.floor(Math.random() * n); }   // same RNG approach as rng.html

function winnerIndexAtPointer(rotDeg, n) {
  const seg = 360 / n;
  const local = ((-rotDeg) % 360 + 360) % 360;   // wheel-local angle at the top pointer
  return Math.floor(local / seg) % n;
}

function computeTargetRotation(current, winnerIdx, n, fullTurns) {
  const seg = 360 / n;
  const center = winnerIdx * seg + seg / 2;              // aim pointer at segment CENTER (never a boundary)
  const desired = ((360 - center) % 360 + 360) % 360;    // final rotation mod 360
  const curMod  = ((current % 360) + 360) % 360;
  const delta   = ((desired - curMod) % 360 + 360) % 360;
  return current + fullTurns * 360 + delta;
}
```

- `startSpin()`: guard `if (spinning || entries.length < 2) return;` → pick `winnerIndex` → `fullTurns = 5 + Math.floor(Math.random()*3)` (5–7) → target via above → animate (see §6) → on finish set `rotation = target % 360`, then **derive** the displayed winner as `winnerIndexAtPointer(rotation, n)` (authoritative, guarantees pointer/winner agreement even if the picked value ever diverged) and assert equality with the picked index during development.
- Because the target centers the pointer in the segment, floating-point error can never flip the result to a neighbour (margin is `seg/2`, ≥ 1.8° even at n=100).
- `winnerIndexAtPointer` and `computeTargetRotation` are top-level `function` declarations (global, like other tools) so QA can call them from the console.

## 6. Spinning animation and pointer behavior

- **JS `requestAnimationFrame`, not CSS transitions** — gives exact end-state control, tick detection, and timestamp-based progress (a hidden tab pauses rAF; on return the spin fast-forwards correctly instead of desyncing).
- Duration 6000ms, easing easeOutQuint `1-(1-t)^5` (fast launch, long suspenseful slow-down). Each frame: `t = clamp((now-start)/duration)`, `rot = startRot + (target-startRot)*ease(t)`, `canvas.style.transform = rotate(rotdeg)`.
- **Tick sound + pointer flick:** track `lastTickIndex = winnerIndexAtPointer(rot, n)` each frame; when it changes and sound is on, play a ~30ms tick (WebAudio oscillator, see §7) and add `.tick` to the pointer for 70ms (guard against stacking timers — remove/re-add class or use `animation` restart via `void el.offsetWidth`).
- **During spin:** `spinning = true`; hub button `disabled` (text stays "SPIN"); wrap all editor controls in `<fieldset id="editorFieldset">` and set `fieldset.disabled = true` (real form semantics, one property disables add-form? — note: the add form sits outside/inside deliberately: put add form **inside** the fieldset too, or disable it separately; simplest is fieldset wrapping add-form + list + actions + options). Also ignore clicks on hub/wheel (`startSpin` guard). Restore on finish.
- **Reduced motion:** if `matchMedia('(prefers-reduced-motion: reduce)')`: duration 1500ms, `fullTurns = 2`, skip pointer tick animation and confetti. Animation still ends at the computed target.
- **Resize mid-spin:** ResizeObserver redraws canvas pixels only; CSS rotation untouched — safe.
- No cancel button (Wheel-of-Names has none either); a spin is ~6s max.

## 7. Winner display and optional effects

On animation finish, in order:

1. Normalize `rotation`, set final transform, disable highlight redraw with winner segment marked (§4).
2. Re-enable editor fieldset and hub button, `spinning = false`.
3. Update `#lastWinner` ("Last winner: X", unhidden) — persists after dialog closes.
4. If **removeWinner** option is on: splice `entries[winnerIndex]` now (snapshot **not** refreshed), re-render list+wheel, save, and note "Removed from the wheel." in the dialog. (Editor was disabled during spin and the dialog is modal, so `winnerIndex` is still valid.)
5. Play win sound (if on), fire confetti (if on and not reduced-motion).
6. After a 450ms beat (so the user sees the pointer land on the segment first), `dialog.showModal()`.

**Dialog** (`<dialog id="winnerDialog">`, native — Esc and backdrop-click close, focus trapped by the platform):

- Heading: small label "Winner" + the label at 32px bold `#111827`, `overflow-wrap:anywhere` for long names.
- Note line when auto-removed (see above).
- Buttons: **Spin again** (primary blue; closes dialog then calls `startSpin()`; disabled if < 2 entries remain, with the hint updated), **Remove winner** (secondary; hidden if already auto-removed; splices, re-renders, saves, closes), **Close** (ghost/secondary).
- Fallback if `showModal` unavailable: set `open` attribute and handle Esc via `keydown`; still fully usable.

**Sound (WebAudio, no assets, fully offline):**

- Lazily create one `AudioContext` on first spin click (user gesture ⇒ starts running; call `resume()` if suspended). Wrap all audio code in `try/catch` — audio failure must never break a spin.
- Tick: oscillator `square`, 1400Hz, gain envelope 0.08 → 0 over 0.03s.
- Win: two sine notes (523Hz then 784Hz, 0.12s each, staggered 90ms), gain 0.12.
- Toggle: Options checkbox "Sound" (default checked), persisted.

**Confetti:** adapt `confettiBurst()` from `rng.html`: origin = wheel canvas center via `getBoundingClientRect()`, 60 pieces (divs, `.confetti` classes, `--x/--y/--rotation` vars), colors = current theme bgs + winner segment color, `pointer-events:none`, removed on `animationend` **plus** a 2000ms `setTimeout` sweep as a safety net. Toggle "Confetti" (default checked), persisted.

**Options block** (inside editor card `<details>`, mirroring `rng.html`):

- `[✓] Sound effects` · `[✓] Confetti` · `[ ] Remove winner after spin`
- `Color theme: [Default ▾]` (Default / Ocean / Sunset)
- All changes save immediately; theme change re-renders.

## 8. Edge cases and error handling

| Case | Handling |
|---|---|
| 0 entries | Grey placeholder wheel; SPIN disabled; hint "Add at least 2 entries to spin." |
| 1 entry | Single-color wheel; SPIN disabled; same hint. If reached via remove-winner, dialog's Spin again disabled too. |
| Empty / whitespace add | Ignored; input keeps focus; transient hint. |
| Empty edit commit | Revert to previous label (re-render that row's input value). |
| Duplicates | Separate objects/ids/segments; equal odds; hint text says so. |
| Long label (40 chars) | Canvas font shrinks then ellipsizes; editor + dialog show full text. |
| > 100 entries | Add blocked with hint. |
| HTML/`<>` in a name | `textContent` everywhere; canvas `fillText` — displays literally, no injection. |
| Double-click SPIN / Spin again spam | `spinning` guard + disabled controls; `startSpin()` early-returns. |
| Edit during spin | Fieldset disabled; snapshot frozen. |
| Tab hidden mid-spin | Timestamp-based rAF progress lands correctly on return. |
| AudioContext blocked/fails | `try/catch`; spin proceeds silently. |
| `localStorage` unavailable/corrupt | `try/catch` load → samples; save failures swallowed (in-memory session still works). |
| Exact boundary angles | Impossible by construction (pointer targets segment centers); `winnerIndexAtPointer` handles negatives/`%360`. |
| Dialog unsupported | `open`-attribute fallback + Esc handler. |
| Rapid resize | ResizeObserver redraw only; rotation is CSS transform, unaffected. |
| `prefers-reduced-motion` | Shorter spin, fewer turns, no tick flick, no confetti. |

## 9. Mobile responsiveness

- `> 860px`: two columns (wheel `1fr`, editor `340px`).
- `≤ 860px`: single column — wheel first (full width, `min(100%, 560px)`), editor card below. This breakpoint is wheel-driven, earlier than the existing 520px one; keep 520px rules for padding/font sizes (body top padding 54px for the repo link, h1 24px) matching existing tools.
- Wheel stage uses `width:100%` + `aspect-ratio:1` so it scales fluidly; canvas redraws at the new pixel size via ResizeObserver. Hub button min 88px keeps a fat tap target; pointer stays proportional (fixed px triangle is fine).
- Editor inputs `font-size:16px` (prevents iOS zoom-on-focus), buttons ≥ 44px tall, remove buttons ≥ 36px.
- Winner dialog: `width:min(92vw, 420px)`; buttons stack full-width on narrow screens.
- Verify at 375×667 and 360×740: no horizontal scroll, SPIN reachable without scrolling past the fold ideally (wheel + hub near top), editor reachable by scroll.

## 10. Testing strategy

No test framework exists in the repo; verification is manual browser QA + console invariants. Serve locally for the index check (`python -m http.server` or any static server — `index.html` fetches `tools.json`, which fails under `file://`); the tool page itself must also work opened directly as a file.

**Registration/regression**
- `tools.json` parses as valid JSON; homepage grid shows 3 tools; the new card's link opens the wheel.
- `git status`/`git diff` shows only `tools/random-wheel.html` (new) and `tools.json` (one entry added); existing tools untouched.
- Browser console: zero errors on load, add, spin, dialog.

**Math invariants (console, using the exposed global functions)**
- For every `n` in 2..60 and every winner index: `target = computeTargetRotation(137, i, n, 6)` ⇒ `winnerIndexAtPointer(target % 360, n) === i`.
- Random-start variant: 500 iterations with random current rotation.
- Live spins: for n = 2, 3, 6, 20 — run 10 spins each; modal winner text === label of the segment under the pointer at rest (observe during the 450ms beat before the dialog, and via the highlight ring).

**Functional matrix**
1. First load: 6 sample entries, colored segments, swatches match segment colors, count reads "6 entries".
2. Add via button and via Enter; whitespace-only add ignored; empty-edit reverts; duplicate names both appear and removing one leaves the other (check swatch color to confirm the right occurrence removed).
3. Remove down to 1 and 0: placeholder states correct, SPIN disabled, hints correct; add back to 2 re-enables.
4. Shuffle preserves the exact multiset of labels (and their colors travel with them).
5. Clear all → empty wheel; Reset restores pre-clear list. Spin + auto-remove-winner (option on) twice → Reset restores the original list; manual edits after that update the snapshot.
6. Double-click SPIN rapidly; click editor controls mid-spin (all disabled); Esc closes dialog; backdrop click closes.
7. Remove winner button in dialog (option off) removes exactly the winning occurrence; Spin again from dialog works; with 2 entries and remove-winner on, Spin again becomes disabled.
8. Toggles: sound off ⇒ no ticks/chime (spin unaffected); confetti off ⇒ no DOM confetti pieces; theme switch recolors wheel + swatches; reload page ⇒ entries and toggles persisted; corrupt the stored value in DevTools ⇒ falls back to samples without errors.
9. Name containing `<b>x</b>` and an emoji: renders literally in row, wheel, and dialog.
10. 40-char name: wheel ellipsizes, dialog shows full.
11. 100 entries: add blocked at cap with hint; wheel still renders/spins.
12. Audio: ticks audible during spin, chime at stop; if headless/no audio device, at minimum no exceptions and spin completes.

**Visual/responsive**
- 1280px desktop: wheel dominant left, editor right, no overlap of labels under hub.
- 768px: stacked layout kicks in, wheel centered.
- 375×667 / 360×740: no horizontal overflow, tap targets comfortable, input doesn't trigger iOS zoom.
- `prefers-reduced-motion` emulation (DevTools Rendering): shorter spin, no confetti.
- Keyboard only: Tab to add input → Enter adds; Tab to SPIN → Space spins; focus visible throughout.

## Implementation order for the executing agent

1. Append the `tools.json` entry; scaffold `tools/random-wheel.html` with copied base styles (repo link, fonts, cards, inputs, buttons) and the static layout from §2.
2. State + persistence + samples (§3); entry list rendering; add/edit/remove/shuffle/clear/reset.
3. Canvas rendering: themes, segments, labels, 0/1 states, resize (§4).
4. Selection math + rAF spin + tick/pointer (§5–§6), with console invariant check.
5. Finish flow: highlight, last-winner, auto-remove, dialog + its buttons, sound, confetti (§7).
6. Options wiring (toggles/theme persistence), responsive + reduced-motion polish (§9).
7. Run the §10 matrix; fix; confirm `git diff` scope is exactly the two files.
