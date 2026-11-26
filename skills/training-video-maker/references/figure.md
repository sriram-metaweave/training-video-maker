# Drawing the machine

## Contents
1. The look
2. How the figure works
3. Modelling from the source's drawings
4. Scenes, state and timing
5. Camera, labels and the frame
6. Tests first
7. Stills and the review loop
8. Lessons from earlier videos

## 1. The look

Isometric (orthographic) line art: flat light/mid/dark tones per face, a heavy ink outline, thin inner lines, a flat blue
cast shadow on a pale deck plate, warm paper background, cream label pills with a straight leader, a yellow pill for the part
that is active now. It reads well at phone size and keeps every part's shape honest.

- **Straight lines stay straight.** The engine (assets/core.js) has the hand-drawn wobble turned off (`scale="0"`); the
  figure test checks it. Curves only where the part curves (pipe bends, round parts).
- Parts in believable colours: cast bronze, painted steel, stainless, blue motors, black rubber gaskets. A part that is
  being talked about may turn orange (gaskets to renew) or get a yellow pill.
- No maker lettering, logos or cast names on the model when brand names are banned.
- See-through (ghosted shell) to show the inside working; cutaways only where the source has a section drawing.

## 2. How the figure works

`figure/figure.html` is created from the template: the engine plus a toolkit kept from the earlier videos, a demo scene and
the hook. `build_figure.py` inlines the engine and `timeline.json` into `figure/build.html`; the recorder calls
`window.fig.setScene(name)` and `setTime(t)` for every frame.

Coordinates are centimetres, z up, the deck at z = 0. The toolkit (all in the template, read it there):

| Need | Use |
|---|---|
| A part in its own axes (z = its axis) | frames: `FR0`, `mv(F, x, y, z)`, `shift(F, v)`, `spin(F, deg)` (about its axis), `tip(o, deg)` (tilt about x: 90 = on its side, 180 = upside down) |
| Round solids | `rodF(F, x, y, z0, z1, r, mat)` (cylinder/cone along the axis), `ringF/arcF/polF` points |
| Hollow round parts with contents | `tubeF(F, ro, ri, z0, z1, mat, matInside, { inside, body, ghost })`: far inner wall, then `body`, then near wall (ghosted when `ghost` > 0) |
| Boxes in a frame | `boxF(F, x0, y0, z0, x1, y1, z1, mat)` |
| Outlines | `sideInk`, `nearInk`, `ringInk` (heavier silhouette, lighter inner lines) |
| Painter's order | `order([[depth, svg], ...])` with `depth = dot(CAM_V, point)` (far first) |
| Deck, shadows | `deck(...DECK)`, `onDeck(shadowCyl(F, r, z0, z1))`, `castShadow(points)`, `wood(...)` blocks |
| Overlay in frame pixels (1920 x 1080) | `hud(svg)`, `pill(x, y, text, {on, op, fs})`, `labelAt(p3, dx, dy, text, {op})`, `rect2`, `text2`, `tick2` |
| Fades | `op(opacity, svg)`, eased ramps `E(t, a, b)` |

Materials are `{l, m, d}` tone triples (see the top of the template); add your own.

## 3. Modelling from the source's drawings

1. Find the general arrangement, section and exploded drawings, the parts list (quantities) and the dimension drawing.
2. Measure proportions on the page image: pick one known dimension (overall height, flange diameter) to get mm per pixel,
   then read off the rest. Note them in the figure's header comment with the page.
3. Build each part as a function `xxxPart(F, opts)` in its own frame, so the same part can stand assembled, hang from a
   hook, lie on its side or float in an exploded view without new code.
4. Counts come from the parts list (bolts, screws, lugs), exported as `COUNTS` and checked by a test.
5. Interiors: draw them only when visible (see-through, or the cover off), back to front inside `tubeF`'s `body`.
6. Keep detail where the camera goes: fasteners, gaskets, handles and anything the narration names.

### People (drills and procedures)

The template has no person model yet. For drills, draw crew as simple, faceless isometric figures (boxes and rods in a
frame: torso, head, arms, legs, a hard hat and lifejacket in clear colours), posed per state (standing, walking, hands on a
lever). Keep proportions consistent (about 175 cm tall), keep motion slow and readable, and colour-code roles if it helps
(one colour per team). Reuse one `personPart(F, pose)` function for everyone.

## 4. Scenes, state and timing

- One scene function per `scene` in script.json, in `SCN`: `name(t, S, { D, c, e })` returns SVG.
  `D` is the shot length, `c[i]`/`e[i]` the start/end of line i in seconds. Start an action on its sentence
  (`E(t, c[1], c[1] + 1.5)`), finish it before the next.
- Everything that moves lives in `stateAt(scene, t)`: a pure function returning numbers (bolts 0..1, lift height, valve
  opening). Scenes only draw the state. This is what makes order-of-operations tests possible.
- Carry state across scenes: a later scene starts from where the earlier one ended (motor already off, cover already out).
- A procedure's physical logic matters: parts bolted together move together; nothing passes through anything; a lifted part
  hangs from slings; a part set down rests on blocks above the deck.

## 5. Camera, labels and the frame

- `camPath(t, [[time, {yaw, pitch, c:[x,y,z], w}], ...])` eases between keys. `w` is the view width in cm (smaller = closer);
  keep a slow drift (a few degrees of yaw over the shot) so no frame is frozen.
- Frame layout (1920 x 1080): the bottom 16 % belongs to captions, the top-left (900 x 118 px) to the chapter chip. Frame
  the machine in the middle band; put pills to the side of the part, not on it.
- One idea per moment: show 1-4 pills at a time, fade them with the sentence that names them.
- Labels use the source's part names in capitals ("SHAFT SUPPORT"), or short instructions ("NO FORCE").

## 6. Tests first

`tests/figure.test.mjs` already checks: every scene draws at every moment without errors or NaN, no placeholder scenes,
straight lines, banned words, labels inside the frame and clear of captions and the chip, no overlapping labels.
Before drawing the scenes, add the machine's own checks with `state(scene, t)`, for example:
- isolation order (valves closed, then power off, then air off);
- fasteners out before a part moves; a lift is one continuous movement;
- counts equal the parts list;
- the reverse order on reassembly.

## 7. Stills and the review loop

Render stills at a few moments of each scene (e.g. 25 %, 60 %, 95 %) with puppeteer through `record.mjs`'s `launch()`,
combine them into contact sheets with Pillow, and look at every one: proportions against the source drawing, parts in the
right state for the sentence, nothing floating or intersecting, labels readable and not covering the subject, nothing under
the captions. Fix, rebuild, re-render. Show the user the sheets at checkpoint 2.

## 8. Lessons from earlier videos

- Hand-drawn wobble was the first complaint: keep the patched engine; never swap in another copy of core.js.
- Zoom in on joints and bends before calling lines clean: notches at pipe joints and faceted circles also count.
- Parts lying upside down or tipped can poke through the deck: raise them on blocks.
- A label's leader must touch the part it names; re-aim labels when the camera moves.
- When the source text is silent, its photos often show the real sequence (e.g. the element was already empty when the
  screws came out); use them and note the inference in PLAN.md.
- Parts bolted together (cover + element + support) go back in as one unit; animate the reverse of how they came out.
