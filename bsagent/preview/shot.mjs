#!/usr/bin/env node
// Render frames of a Beat Saber map zip in a local copy of ArcViewer.
//
//   node bsagent/preview/shot.mjs --setup
//   node bsagent/preview/shot.mjs <map.zip> <out dir> --diff ExpertPlus --at 38.1,72.2
//   node bsagent/preview/shot.mjs --serve <map.zip>
//
// Needs Node 22.12+. Everything it downloads lives in <repo>/.toolchain (git-ignored).
// ArcViewer is driven through Unity's SendMessage and its own console log, so there are
// no blind clicks; the object names used below belong to the pinned ArcViewer commit.
// Notes, walls, arcs and light colours are exact; laser and ring angles are random in every
// run, as in the game, so do not compare those between two pictures.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import { createRequire } from 'node:module';
import os from 'node:os';
import path from 'node:path';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import zlib from 'node:zlib';

const TOOLCHAIN = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../.toolchain');
const NODE_DIR = path.join(TOOLCHAIN, 'node');
const VIEWER_DIR = path.join(TOOLCHAIN, 'arcviewer');
const PLAYWRIGHT_VERSION = '1.66.1';
// github.com/AllPoland/ArcViewer (GPL-3.0), branch "deploy", v0.8.1
const ARCVIEWER_COMMIT = 'c776256497b66f7c91a74162cfcd943b0f45ee2e';
const VIEWER_FILES = ['index.html', ...['data', 'framework.js', 'loader.js', 'wasm'].map((x) => `Build/ArcViewer.${x}`)];

const GPU_ARGS = ['--use-gl=angle', '--use-angle=gl-egl', '--enable-gpu', '--ignore-gpu-blocklist'];
const SOFTWARE_ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
const COMMON_ARGS = ['--autoplay-policy=no-user-gesture-required', '--mute-audio'];

const USAGE = `usage:
  shot.mjs --setup                          install playwright-core and ArcViewer into .toolchain
  shot.mjs <map.zip> <out dir> --at 38.1,72.2 [--diff ExpertPlus] [--mode Standard]
           [--width 1280] [--height 720] [--timeout 90] [--software]
  shot.mjs --serve <map.zip>                open the same local viewer in your own browser
Writes <out dir>/<diff>_<seconds>.png. Exit code: 0 all saved, 1 some time failed, 2 bad arguments.
Env: CHROMIUM=/path/to/chrome overrides the browser that is picked.`;

class UsageError extends Error {}
class PermanentError extends Error {} // retrying cannot help

// --- setup ------------------------------------------------------------------------------

function run(cmd, args) {
  const r = spawnSync(cmd, args, { stdio: ['ignore', 'inherit', 'inherit'] });
  if (r.error) throw new Error(`cannot run ${cmd}: ${r.error.message}`);
  if (r.status !== 0) throw new Error(`${cmd} failed with exit code ${r.status}`);
}

function hasPlaywright() {
  try {
    const pkg = path.join(NODE_DIR, 'node_modules/playwright-core/package.json');
    return JSON.parse(fs.readFileSync(pkg, 'utf8')).version === PLAYWRIGHT_VERSION;
  } catch {
    return false;
  }
}

function hasViewer() {
  const marker = path.join(VIEWER_DIR, 'COMMIT');
  return fs.existsSync(marker) && fs.readFileSync(marker, 'utf8').trim() === ARCVIEWER_COMMIT
    && VIEWER_FILES.every((f) => fs.existsSync(path.join(VIEWER_DIR, f)));
}

async function setup() {
  if (hasPlaywright()) console.log(`playwright-core ${PLAYWRIGHT_VERSION}: already installed`);
  else {
    fs.mkdirSync(NODE_DIR, { recursive: true });
    run('npm', ['install', '--prefix', NODE_DIR, '--no-audit', '--no-fund', '--save-exact', `playwright-core@${PLAYWRIGHT_VERSION}`]);
  }

  if (hasViewer()) console.log(`ArcViewer ${ARCVIEWER_COMMIT.slice(0, 7)}: already installed`);
  else {
    const url = `https://codeload.github.com/AllPoland/ArcViewer/tar.gz/${ARCVIEWER_COMMIT}`;
    console.log(`downloading ${url}`);
    fs.mkdirSync(TOOLCHAIN, { recursive: true });
    const tmp = fs.mkdtempSync(path.join(TOOLCHAIN, 'arcviewer-tmp-'));
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(600_000) });
      if (!res.ok) throw new Error(`download failed: HTTP ${res.status}`);
      const tgz = path.join(tmp, 'viewer.tgz');
      await pipeline(res.body, fs.createWriteStream(tgz));
      const tree = path.join(tmp, 'tree');
      fs.mkdirSync(tree);
      run('tar', ['-xzf', tgz, '-C', tree, '--strip-components=1']);
      const missing = VIEWER_FILES.filter((f) => !fs.existsSync(path.join(tree, f)));
      if (missing.length) throw new Error(`ArcViewer download is incomplete, missing: ${missing.join(', ')}`);
      fs.writeFileSync(path.join(tree, 'COMMIT'), `${ARCVIEWER_COMMIT}\n`);
      fs.rmSync(VIEWER_DIR, { recursive: true, force: true });
      fs.renameSync(tree, VIEWER_DIR);
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }
  console.log(`browser: ${findChromium()}`);
}

function findChromium() {
  if (process.env.CHROMIUM) {
    if (fs.existsSync(process.env.CHROMIUM)) return process.env.CHROMIUM;
    throw new Error(`CHROMIUM points to a missing file: ${process.env.CHROMIUM}`);
  }
  const cache = path.join(os.homedir(), '.cache/ms-playwright');
  const builds = (fs.existsSync(cache) ? fs.readdirSync(cache) : [])
    .filter((d) => /^chromium-\d+$/.test(d))
    .sort((a, b) => Number(b.slice(9)) - Number(a.slice(9)))
    .map((d) => path.join(cache, d, 'chrome-linux64/chrome'));
  const onPath = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser']
    .flatMap((n) => (process.env.PATH ?? '').split(path.delimiter).map((d) => path.join(d, n)));
  const found = [...builds, ...onPath].find((f) => fs.existsSync(f));
  if (!found) throw new Error('no Chromium found: install Google Chrome or Chromium, or set CHROMIUM=/path/to/chrome');
  return found;
}

// --- map zip ----------------------------------------------------------------------------

// Read Info.dat straight from the zip (central directory, stored or deflated entries).
function readInfo(zipFile) {
  const buf = fs.readFileSync(zipFile);
  const end = buf.lastIndexOf(Buffer.from('PK\x05\x06', 'latin1'));
  if (end < 0) throw new PermanentError(`not a zip file: ${zipFile}`);
  let p = buf.readUInt32LE(end + 16);
  for (let n = buf.readUInt16LE(end + 10); n > 0; n--) {
    const nameLen = buf.readUInt16LE(p + 28);
    if (buf.toString('utf8', p + 46, p + 46 + nameLen).toLowerCase() === 'info.dat') {
      const local = buf.readUInt32LE(p + 42);
      const start = local + 30 + buf.readUInt16LE(local + 26) + buf.readUInt16LE(local + 28);
      const raw = buf.subarray(start, start + buf.readUInt32LE(p + 20));
      const text = (buf.readUInt16LE(p + 10) === 0 ? raw : zlib.inflateRawSync(raw)).toString('utf8');
      const info = JSON.parse(text.replace(/^\uFEFF/, ''));
      const diffs = info.difficultyBeatmaps // format 4, else format 2
        ? info.difficultyBeatmaps.map((d) => ({ mode: d.characteristic, diff: d.difficulty }))
        : (info._difficultyBeatmapSets ?? []).flatMap((s) => s._difficultyBeatmaps
          .map((d) => ({ mode: s._beatmapCharacteristicName, diff: d._difficulty })));
      return { diffs, offset: info._songTimeOffset ?? 0 };
    }
    p += 46 + nameLen + buf.readUInt16LE(p + 30) + buf.readUInt16LE(p + 32);
  }
  throw new PermanentError(`no Info.dat at the root of ${zipFile}`);
}

// --- local server -----------------------------------------------------------------------

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.wasm': 'application/wasm', '.png': 'image/png', '.wav': 'audio/wav' };

// Serves ArcViewer at / and the map at /map.zip, on a free loopback port.
async function startServer(zipFile) {
  const server = http.createServer((req, res) => {
    const name = path.normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
    const file = name === '/map.zip' ? zipFile : path.join(VIEWER_DIR, name === '/' ? 'index.html' : name);
    const stat = fs.statSync(file, { throwIfNoEntry: false });
    if (!stat?.isFile()) return res.writeHead(404).end();
    res.writeHead(200, {
      'Content-Type': MIME[path.extname(file)] ?? 'application/octet-stream',
      'Content-Length': stat.size,
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'no-store',
    });
    return fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
  });
  await new Promise((ok, fail) => server.once('error', fail).listen(0, '127.0.0.1', ok));
  return { server, base: `http://127.0.0.1:${server.address().port}/` };
}

const viewerUrl = (base, extra) => `${base}?url=${base}map.zip&noProxy=true&${extra}`;

// --- browser ----------------------------------------------------------------------------

// Reject when a step hangs (page.evaluate has no timeout of its own).
function limit(promise, ms, what) {
  let timer;
  const late = new Promise((_, fail) => { timer = setTimeout(() => fail(new Error(`timed out after ${Math.round(ms / 1000)} s: ${what}`)), ms); });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}

async function newPage(browser, opts) {
  const page = await limit(browser.newPage({ viewport: { width: opts.width, height: opts.height }, locale: 'en-US' }), opts.timeout, 'opening a page');
  await page.addInitScript(instrument);
  return page;
}

// Launch on the GPU, or in software when the GPU gives no WebGL 2. Returns the only page.
async function openBrowser(opts, state) {
  const { chromium } = createRequire(path.join(NODE_DIR, 'package.json'))('playwright-core');
  const executablePath = findChromium();
  let reason;
  for (const software of opts.software ? [true] : [false, true]) {
    try {
      const args = [...(software ? SOFTWARE_ARGS : GPU_ARGS), ...COMMON_ARGS, '--headless=new'];
      state.browser = await chromium.launch({
        executablePath, args, headless: true, timeout: opts.timeout, handleSIGINT: false, handleSIGTERM: false, handleSIGHUP: false,
      });
      const page = await newPage(state.browser, opts);
      const renderer = await limit(page.evaluate(() => {
        const gl = document.createElement('canvas').getContext('webgl2');
        const ext = gl?.getExtension('WEBGL_debug_renderer_info');
        return gl && String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
      }), opts.timeout, 'WebGL check');
      if (!renderer) throw new Error('WebGL 2 is not available');
      console.log(`renderer: ${renderer}`);
      if (/SwiftShader|llvmpipe|softpipe/i.test(renderer)) {
        console.log('note: software rendering takes minutes per picture; --width 640 --height 360 helps. Timeouts are 5 times longer.');
        opts.timeout *= 5;
      }
      return page;
    } catch (e) {
      if (state.signal) throw e;
      const lines = e.message.split('\n');
      reason = [lines[0], ...lines.filter((l) => /ERROR|FATAL|error while loading/.test(l)).slice(0, 3)].join(' | ');
      if (!software) console.log(`GPU rendering unavailable (${reason}); trying software rendering`);
      await limit(state.browser?.close() ?? Promise.resolve(), 10_000, 'closing the browser').catch(() => {});
      state.browser = null;
    }
  }
  throw new PermanentError(`cannot start ${executablePath}: ${reason}`);
}

// Runs in the page before ArcViewer: keep its log and the length of the longest decoded sound.
function instrument() {
  window.shotLog = [];
  window.shotSong = 0;
  for (const level of ['log', 'warn', 'error']) {
    const original = console[level];
    console[level] = (...a) => { window.shotLog.push(a.join(' ').trim()); original.apply(console, a); };
  }
  const decode = BaseAudioContext.prototype.decodeAudioData;
  BaseAudioContext.prototype.decodeAudioData = function (data, ok, fail) {
    return decode.call(this, data, (b) => { window.shotSong = Math.max(window.shotSong, b.duration); ok?.(b); }, fail);
  };
}

class Viewer {
  constructor(page, base, opts) {
    Object.assign(this, { page, base, opts });
  }

  // Replace a page that failed; a crashed one cannot be reloaded.
  async reopen(browser) {
    await limit(this.page.close(), 10_000, 'closing the page').catch(() => {});
    this.page = await newPage(browser, this.opts);
  }

  // Call methods of Unity objects; returns the log lines printed meanwhile.
  send(...calls) {
    return limit(this.page.evaluate((list) => {
      const from = window.shotLog.length;
      for (const c of list) window.gameInstance.SendMessage(...c);
      return window.shotLog.slice(from);
    }, calls), this.opts.timeout, `calling ${calls[0].slice(0, 2).join('.')}`);
  }

  async mustSend(...calls) {
    const bad = (await this.send(...calls)).find((l) => l.startsWith('SendMessage:'));
    if (bad) throw new PermanentError(`${bad} (unexpected ArcViewer build; run --setup again)`);
  }

  // Let the viewer draw n frames.
  frames(n) {
    return limit(this.page.evaluate((k) => new Promise((ok) => {
      const next = () => (k-- > 0 ? requestAnimationFrame(next) : ok());
      next();
    }), n), this.opts.timeout, 'drawing frames');
  }

  // Close a popup and prove it: afterwards Unity must report that the object is gone.
  async dismiss(object, method) {
    await this.mustSend([object, method]);
    for (let i = 0; i < 20; i++) {
      await this.frames(2);
      if ((await this.send([object, method])).some((l) => l.includes(`object ${object} not found`))) return;
    }
    throw new Error(`${object} does not close`);
  }

  // Load ArcViewer, close the photosensitivity warning, then load the map (paused at 0).
  async boot() {
    const { page, base, opts } = this;
    page.on('dialog', (d) => { this.alert = d.message(); d.dismiss().catch(() => {}); });
    await page.goto(base, { timeout: opts.timeout });
    await page.waitForFunction(() => window.gameInstance && window.shotLog.includes('Environment loaded.'), null, { timeout: opts.timeout })
      .catch(async (e) => { throw new Error(`ArcViewer did not start: ${this.alert ?? e.message.split('\n')[0]}`); });
    await this.dismiss('StaticLightsWarningPanel', 'ClosePanel');
    await this.dismiss('DialogueBox(Clone)', 'Close');

    const from = await page.evaluate(() => { window.shotSong = 0; return window.shotLog.length; });
    await this.mustSend(['Objects', 'LoadMapFromShareableURL', viewerUrl(base, `mode=${opts.mode}&difficulty=${opts.diff}&uiOff=true`)]);
    const handle = await page.waitForFunction((start) => {
      const log = window.shotLog.slice(start);
      const error = log.find((l) => /^(Failed to load map file|Map loading failed|Failed to set map scene|Unhandled exception|Download failed|Error decoding audio)/.test(l));
      if (error) return { error };
      if (!log.includes('Loading complete.')) return null;
      const last = (re) => log.findLast((l) => re.test(l));
      const env = last(/^(Unloading old scene|Loading new environment|Environment loaded|Correct scene is already)/);
      if (!/^(Environment loaded|Correct scene)/.test(env ?? '')) return null;
      return { diff: last(/^Current diff is /), note: last(/^Found no scene match/), song: window.shotSong };
    }, from, { timeout: opts.timeout }).catch(() => { throw new Error(`the map did not load within ${opts.timeout / 1000} s`); });
    const map = await handle.jsonValue();
    if (map.error) throw new PermanentError(`ArcViewer cannot load the map: ${map.error}`);
    if (map.diff !== `Current diff is ${opts.mode}, ${opts.diff}`) throw new PermanentError(`ArcViewer shows another difficulty: ${map.diff}`);
    this.length = map.song - opts.offset;
    if (map.note && !this.noted) console.log(`note: ${map.note} The lights are drawn on another stage.`);
    this.noted = true;
  }

  async shoot(seconds, file) {
    if (seconds >= this.length) throw new PermanentError(`after the end of the song (${this.length.toFixed(1)} s)`);
    await this.mustSend(['TimeBar', 'set_value', seconds / this.length], ['TimeBar', 'Click'], ['TimeBar', 'UnClick']);
    const deadline = Date.now() + this.opts.timeout;
    let previous = null;
    let frame;
    // The map is paused, so a finished scene gives the same frame twice.
    for (;;) {
      await this.frames(3);
      const png = (await this.page.screenshot({ timeout: this.opts.timeout })).toString('base64');
      frame = await limit(this.page.evaluate(inspect, [previous, png]), this.opts.timeout, 'checking the frame');
      if (frame.still && !frame.blank) {
        fs.writeFileSync(file, Buffer.from(png, 'base64'));
        return frame.dark ? ' (almost black: lights off at this time?)' : '';
      }
      if (Date.now() > deadline) throw new Error(frame.blank ? 'the frame stays blank' : 'the picture never settles');
      previous = png;
    }
  }
}

// Runs in the page: compare two PNG screenshots at low resolution.
async function inspect([a, b]) {
  const [w, h] = [160, 90];
  const pixels = async (png) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${png}`)).blob());
    const ctx = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(image, 0, 0, w, h);
    return ctx.getImageData(0, 0, w, h).data;
  };
  const now = await pixels(b);
  const before = a && await pixels(a);
  let [min, max, maxScene, change] = [255, 0, 0, 0];
  for (let i = 0; i < now.length; i++) {
    if (i % 4 === 3) continue; // alpha
    min = Math.min(min, now[i]);
    max = Math.max(max, now[i]);
    if (i < w * (h - 5) * 4) maxScene = Math.max(maxScene, now[i]); // without the version label
    if (before) change = Math.max(change, Math.abs(now[i] - before[i]));
  }
  return { still: Boolean(before) && change < 16, blank: max - min < 8, dark: maxScene < 24 };
}

// --- main -------------------------------------------------------------------------------

function parse() {
  let parsed;
  try {
    parsed = parseArgs({
      allowPositionals: true,
      options: {
        setup: { type: 'boolean' }, serve: { type: 'boolean' }, software: { type: 'boolean' }, help: { type: 'boolean', short: 'h' },
        at: { type: 'string' }, diff: { type: 'string', default: 'ExpertPlus' }, mode: { type: 'string', default: 'Standard' },
        width: { type: 'string', default: '1280' }, height: { type: 'string', default: '720' }, timeout: { type: 'string', default: '90' },
      },
    });
  } catch (e) {
    throw new UsageError(e.message);
  }
  const { values, positionals } = parsed;
  if (values.help || values.setup) return values;
  const wanted = values.serve ? 1 : 2;
  if (positionals.length !== wanted) throw new UsageError(`expected ${values.serve ? '<map.zip>' : '<map.zip> <out dir>'}`);
  const opts = { ...values, zip: path.resolve(positionals[0]), out: positionals[1] && path.resolve(positionals[1]) };
  if (!fs.statSync(opts.zip, { throwIfNoEntry: false })?.isFile()) throw new UsageError(`no such map: ${opts.zip}`);
  if (values.serve) return opts;
  for (const k of ['width', 'height', 'timeout']) {
    opts[k] = Number(values[k]);
    if (!Number.isInteger(opts[k]) || opts[k] < 1) throw new UsageError(`--${k} must be a positive integer`);
  }
  opts.timeout *= 1000;
  opts.times = (values.at ?? '').split(',').map((s) => s.trim()).filter(Boolean);
  if (!opts.times.length) throw new UsageError('--at needs one or more times in seconds, e.g. --at 38.1,72.2');
  const bad = opts.times.filter((t) => !/^\d+(\.\d+)?$/.test(t));
  if (bad.length) throw new UsageError(`bad time: ${bad.join(', ')}`);
  return opts;
}

async function capture(opts, state) {
  const { diffs, offset } = readInfo(opts.zip);
  const same = (a, b) => a.toLowerCase() === b.toLowerCase();
  const found = diffs.find((d) => same(d.mode, opts.mode) && same(d.diff, opts.diff));
  if (!found) throw new UsageError(`the map has no ${opts.mode} ${opts.diff}; it has: ${diffs.map((d) => `${d.mode} ${d.diff}`).join(', ')}`);
  Object.assign(opts, found, { offset });
  fs.mkdirSync(opts.out, { recursive: true });

  // One private temp folder for the browser profile and everything Chromium leaves behind.
  // Chromium puts a socket in it and dies if that path passes 107 characters.
  const tmpRoot = os.tmpdir().length > 40 ? '/tmp' : os.tmpdir();
  state.tmp = fs.mkdtempSync(path.join(tmpRoot, 'bsagent-preview-'));
  process.env.TMPDIR = state.tmp;
  const { server, base } = await startServer(opts.zip);
  state.server = server;
  const viewer = new Viewer(await openBrowser(opts, state), base, opts);

  const failed = [];
  let ready = false;
  let bootFailures = 0;
  for (const t of opts.times) {
    const file = path.join(opts.out, `${opts.diff}_${t}.png`);
    fs.rmSync(file, { force: true }); // never leave an old picture under a time that fails
    let error;
    for (let attempt = 1; attempt <= 2; attempt++) {
      const began = Date.now();
      try {
        if (!ready) {
          if (bootFailures >= 2) throw state.bootError;
          try {
            if (state.stale) await viewer.reopen(state.browser);
            state.stale = true;
            await limit(viewer.boot(), opts.timeout * 2, 'loading the map');
          } catch (e) {
            bootFailures += e instanceof PermanentError ? 2 : 1;
            state.bootError = e;
            throw e;
          }
          ready = true;
          console.log(`map loaded in ${((Date.now() - began) / 1000).toFixed(1)} s`);
        }
        const shotBegan = Date.now();
        const note = await limit(viewer.shoot(Number(t), file), opts.timeout * 2, 'taking the picture');
        console.log(`saved ${file} in ${((Date.now() - shotBegan) / 1000).toFixed(1)} s${note}`);
        error = null;
        break;
      } catch (e) {
        if (state.signal) return state.signal;
        error = e;
        if (e instanceof PermanentError) break;
        ready = false; // reload the page before trying again
      }
    }
    if (error) failed.push(`${t} (${error.message.split('\n')[0]})`);
  }
  if (failed.length) {
    console.error(`error: could not capture ${opts.diff} at: ${failed.join('; ')}`);
    return 1;
  }
  return 0;
}

const state = { browser: null, server: null, tmp: null, signal: 0 };

async function cleanup() {
  state.server?.close();
  state.server?.closeAllConnections();
  // If closing hangs, process.exit still makes playwright kill the browser.
  await limit(state.browser?.close() ?? Promise.resolve(), 10_000, 'closing the browser').catch(() => {});
  if (state.tmp) fs.rmSync(state.tmp, { recursive: true, force: true, maxRetries: 5 });
}

async function main() {
  const opts = parse();
  if (opts.help) return console.log(USAGE) ?? 0;
  if (opts.setup) return await setup() ?? 0;
  if (!hasViewer() || (!opts.serve && !hasPlaywright())) throw new Error('preview tools are not installed; run: node bsagent/preview/shot.mjs --setup');
  if (opts.serve) {
    const { server, base } = await startServer(opts.zip);
    state.server = server;
    console.log(`open ${viewerUrl(base, 'mode=Standard')}\nCtrl+C stops the server`);
    return new Promise(() => {}); // until a signal
  }
  return capture(opts, state);
}

for (const [signal, code] of [['SIGINT', 130], ['SIGTERM', 143], ['SIGHUP', 129]]) {
  process.once(signal, () => {
    console.error(`interrupted by ${signal}`);
    state.signal = code;
    cleanup().finally(() => process.exit(code));
  });
}
let code = 1;
try {
  code = await main();
} catch (e) {
  if (!state.signal) console.error(`error: ${e.message}`);
  code = state.signal || code;
  if (e instanceof UsageError) {
    console.error('run with --help for usage');
    code = 2;
  }
} finally {
  await cleanup();
}
process.exit(code);
