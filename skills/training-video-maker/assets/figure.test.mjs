// Generic figure checks for a training-video-maker project.   MEX_SCRIPTS=<skill>/scripts node --test tests/figure.test.mjs
// Add this machine's own sequence checks at the bottom (e.g. "bolts are out before the cover lifts"), using fig.stateAt(scene, t).
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const { launch } = await import(pathToFileURL(path.join(process.env.MEX_SCRIPTS, "record.mjs")).href);
const page = path.join(root, "figure/build.html"), TL = JSON.parse(fs.readFileSync(path.join(root, "timeline.json"), "utf8"));
const P = JSON.parse(fs.readFileSync(path.join(root, "project.json"), "utf8")), [W, H] = P.size || [1920, 1080];
let browser, tab; const errors = [];
test.before(async () => { browser = await launch(); tab = await browser.newPage(); await tab.setViewport({ width: W, height: H });
  tab.on("pageerror", (e) => errors.push(String(e))); await tab.goto(pathToFileURL(page).href + "?rec=1", { waitUntil: "load" }); await tab.waitForFunction(() => window.fig); });
test.after(() => browser.close());
const dur = (s) => s.end - s.start;
const steps = (s, n) => Array.from({ length: n + 1 }, (_, i) => (dur(s) - 0.001) * i / n);
const go = (s, t) => tab.evaluate((s, t) => { fig.setScene(s); fig.setTime(t); return document.getElementById("art").innerHTML; }, s, t);
const state = (s, t) => tab.evaluate((s, t) => fig.stateAt(s, t), s, t);

test("every scene in the timeline is drawn, at every moment, without errors or NaN", async () => {
  for (const s of TL.shots) for (const t of steps(s, 12)) {
    const h = await go(s.scene, t);
    assert.ok(!h.includes('data-todo="1"'), `scene ${s.scene} is not drawn yet`);
    assert.ok(h.length > 2000, `${s.scene} ${t}: almost nothing drawn`); assert.ok(!/NaN|undefined|Infinity/.test(h), `${s.scene} ${t}: NaN in the drawing`);
  }
  assert.deepEqual(errors, []);
});
test("straight lines stay straight (no hand-drawn displacement)", async () => {
  const sc = await tab.evaluate(() => [...document.querySelectorAll("feDisplacementMap")].map((e) => +e.getAttribute("scale")));
  assert.ok(sc.every((x) => x === 0), String(sc));
});
test("no banned words in the page", () => {
  const s = fs.readFileSync(path.join(root, "figure/figure.html"), "utf8").toLowerCase();
  for (const w of P.banned_words || []) assert.ok(!new RegExp("\\b" + w.toLowerCase().replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b").test(s), w);
});
test("labels stay in the frame, clear of the captions (bottom 16 %) and the chapter chip (top left)", async () => {
  for (const s of TL.shots) for (const t of steps(s, 8)) { await go(s.scene, t);
    const bad = await tab.evaluate((W, H) => [...document.querySelectorAll("#fig .tag rect")].map((r) => r.getBoundingClientRect())
      .filter((b) => b.left < 10 || b.right > W - 10 || b.bottom > H * .857 || b.top < 14 || (b.left < W * .47 && b.top < 118)).map((b) => [b.left, b.top, b.right, b.bottom].map(Math.round)), W, H);
    assert.deepEqual(bad, [], `${s.scene} ${t}`); }
});
test("labels never overlap each other", async () => {
  for (const s of TL.shots) for (const t of steps(s, 8)) { await go(s.scene, t);
    const n = await tab.evaluate(() => { const b = [...document.querySelectorAll("#fig .tag")].filter((g) => +(g.getAttribute("opacity") ?? 1) > .5).map((g) => g.querySelector("rect").getBoundingClientRect()); let k = 0;
      for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) if (b[i].left < b[j].right && b[j].left < b[i].right && b[i].top < b[j].bottom && b[j].top < b[i].bottom) k++; return k; });
    assert.equal(n, 0, `${s.scene} ${t}`); }
});

// ---- this machine's own checks (order of operations, counts from the parts list) ----
// test("cover bolts are out before the cover lifts", async () => { for (const t of steps(TL.shots[3], 200)) { const s = await state("lift", t); ... } });
