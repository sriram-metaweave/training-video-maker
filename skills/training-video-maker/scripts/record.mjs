// record.mjs — deterministic frame capture of a figure page through its time hook, with an installed Chrome.
//   node record.mjs <project_dir> [workers=6]          reads <project_dir>/shots.json, writes <project_dir>/rec/<shot>/#####.jpg
// For each frame: window[api].setTime(t), wait two animation frames, screenshot. A shot whose frames are all there with the same
// settings (and an unchanged page) is skipped, so an interrupted run can simply be started again.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
export function loadPuppeteer() {
  const home = process.env.MEX_HOME || path.join(os.homedir(), ".training-video-maker");
  for (const base of [path.join(here, "..", "..", "..", "package.json"), path.join(home, "recorder", "package.json")]) {
    try { return createRequire(base)("puppeteer-core"); } catch {}
  }
  throw new Error("puppeteer-core is not installed: run setup_check.py --install");
}
export function chromePath() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const c = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"];
  const p = c.find((x) => fs.existsSync(x)); if (!p) throw new Error("Chrome not found: install Google Chrome or set CHROME_PATH"); return p;
}
export const launch = () => loadPuppeteer().launch({ executablePath: chromePath(), headless: true, protocolTimeout: 120000,
  args: ["--allow-file-access-from-files", "--hide-scrollbars", "--force-color-profile=srgb"] });

async function shot(browser, s, page, out) {
  fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const tab = await browser.newPage();
  await tab.setViewport({ width: s.w, height: s.h, deviceScaleFactor: 1 });
  const errs = []; tab.on("pageerror", (e) => errs.push(String(e)));
  await tab.goto(pathToFileURL(page).href + (s.query ? "?" + s.query : ""), { waitUntil: "load" });
  await tab.waitForFunction((a) => window[a] && typeof window[a].setTime === "function", { timeout: 20000 }, s.api);
  await tab.evaluate((a, n) => window[a].setScene(n), s.api, s.scene);
  const n = Math.round((s.t1 - s.t0) * s.fps);
  for (let i = 0; i < n; i++) {
    await tab.evaluate(async (a, t) => { window[a].setTime(t); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); }, s.api, s.t0 + i / s.fps);
    await tab.screenshot({ path: path.join(out, `${String(i).padStart(5, "0")}.jpg`), type: "jpeg", quality: 96 });
  }
  await tab.close();
  if (errs.length) throw new Error(`${s.name}: page errors: ${errs.slice(0, 3).join(" | ")}`);
  return n;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const [dir, workers = "6"] = process.argv.slice(2);
  const shots = JSON.parse(fs.readFileSync(path.join(dir, "shots.json"), "utf8"));
  const queue = [...shots].sort((a, b) => (b.t1 - b.t0) - (a.t1 - a.t0));
  const work = async () => {
    const browser = await launch();
    try {
      for (let s; (s = queue.shift());) {
        const page = path.join(dir, s.page), out = path.join(dir, "rec", s.name), mark = path.join(out, "_done.json");
        const key = JSON.stringify({ ...s, _page: fs.statSync(page).mtimeMs });
        if (fs.existsSync(mark) && fs.readFileSync(mark, "utf8") === key) { console.log("KEEP", s.name); continue; }
        const n = await shot(browser, s, page, out); fs.writeFileSync(mark, key); console.log("SHOT", s.name, n, "frames", `(${queue.length} queued)`);
      }
    } finally { await browser.close().catch(() => {}); }
  };
  try { await Promise.all(Array.from({ length: +workers }, work)); console.log("RECORDED"); process.exit(0); }   // exit explicitly: a lingering Chrome must not hang the run
  catch (e) { console.error(String(e)); process.exit(1); }
}
