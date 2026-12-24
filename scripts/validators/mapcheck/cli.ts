// Headless driver for KivalEvan/BeatSaber-MapCheck. Runs the app's own loader + checks in Node.
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync, statSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join, relative } from 'node:path';
import { unzipSync, zipSync } from 'fflate';
import { prepareMapArchive } from '../src/beatmap/loading/prepare.ts';
import { DEFAULT_MAP_PARSE_OPTIONS } from '../src/beatmap/loading/schemaCheck.ts';
import { analyzePreparedMap } from '../src/worker/analysisRuntime.ts';
import { buildStatsValues } from '../src/worker/stats.ts';
import { checkDefinitions } from '../src/checks/definitions.ts';
import { createParameterSnapshot } from '../src/checks/parameters.ts';
import { parsePresetName, resolvePresetInput } from '../src/core/settings/checkPresets.ts';

const args = process.argv.slice(2);
const opt = (name: string, fallback?: string) => {
   const i = args.indexOf(name);
   return i < 0 ? fallback : args.splice(i, 2)[1];
};
const flag = (name: string) => {
   const i = args.indexOf(name);
   if (i < 0) return false;
   args.splice(i, 1);
   return true;
};
const presetArg = opt('--preset', 'BeatLeader')!;
const jsonOut = opt('--json');
const failOn = opt('--fail-on', 'error')!;
const maxLoc = Number(opt('--max-locations', '12'));
const withParity = !flag('--no-parity');
const target = args[0];
if (!target) {
   console.error(
      'usage: node mapcheck-cli.mjs <map folder|zip> [--preset Default|Beginner|BeatLeader|ScoreSaber] [--json out.json] [--fail-on error|rank|warning|never] [--max-locations N] [--no-parity]',
   );
   process.exit(2);
}

const files: Record<string, Uint8Array> = {};
if (statSync(target).isDirectory()) {
   const walk = (dir: string) => {
      for (const e of readdirSync(dir, { withFileTypes: true })) {
         const p = join(dir, e.name);
         if (e.isDirectory()) walk(p);
         else if (e.isFile()) files[relative(target, p)] = new Uint8Array(readFileSync(p));
      }
   };
   walk(target);
} else Object.assign(files, unzipSync(new Uint8Array(readFileSync(target))));
const archive = statSync(target).isDirectory()
   ? (zipSync(files, { level: 1 }).slice().buffer as ArrayBuffer)
   : (new Uint8Array(readFileSync(target)).slice().buffer as ArrayBuffer);

const preset = parsePresetName(presetArg);
if (!preset || preset === 'Custom') throw new Error(`Unknown preset ${presetArg}`);
const input: Record<string, any> = { ...resolvePresetInput(preset, {}) };
// Ranking presets disable the parity check; keep it on by default for this pipeline.
if (withParity) input.parity = { ...(input.parity ?? {}), enabled: true };
const parameters = createParameterSnapshot(checkDefinitions, input);

const prepared = await prepareMapArchive(
   archive,
   { load: { audio: true, cover: true, contributor: false }, parse: { ...DEFAULT_MAP_PARSE_OPTIONS, dataError: false } },
   { onProgress() {}, onAudio() {} },
);

const lookup = (name: string) => {
   const k = Object.keys(files).find((f) => basename(f).toLowerCase() === name.toLowerCase());
   return k ? files[k] : undefined;
};
const probe = (name: string, entries: string): any => {
   const data = lookup(name);
   if (!data) return null;
   const dir = mkdtempSync(join(tmpdir(), 'mapcheck-'));
   try {
      const p = join(dir, 'f' + name.slice(name.lastIndexOf('.')));
      writeFileSync(p, data);
      return JSON.parse(
         execFileSync('ffprobe', ['-v', 'error', '-show_entries', entries, '-of', 'json', p], { encoding: 'utf-8' }),
      );
   } catch {
      return null;
   } finally {
      rmSync(dir, { recursive: true, force: true });
   }
};
const info = prepared.info;
const audioProbe = probe(info.audio.filename, 'format=duration,format_name:stream=codec_name,sample_rate,channels,bit_rate');
const coverProbe = probe(info.coverImageFilename, 'stream=codec_name,width,height');
const audioDuration = audioProbe ? Number(audioProbe.format.duration) : null;
const cover = coverProbe?.streams?.[0];

const run = { loadId: 'cli', runId: 'cli', scope: 'initial' as const };
const now = new Date();
const snapshot = await analyzePreparedMap(
   () => prepared,
   {
      parameters,
      scope: 'initial',
      run,
      audioDuration,
      load: {
         nestedZip: prepared.nested,
         audio: { requested: true, loaded: audioDuration !== null, source: info.audio.filename },
         cover: {
            requested: true,
            loaded: !!cover,
            source: info.coverImageFilename || null,
            ...(cover ? { decoded: { width: cover.width, height: cover.height } } : {}),
         },
      },
      facts: { date: { day: now.getDate(), month: now.getMonth() }, aprilFooled: 0 },
   } as any,
   new AbortController().signal,
);

const text = (r: any) => r.message.map((m: any) => m.text).join(' | ');
const order: Record<string, number> = { error: 3, rank: 2, warning: 1, info: 0 };
let worst = -1;
const show = (r: any) => {
   const sev = r.severity ?? 'warning';
   worst = Math.max(worst, order[sev]);
   const locs = [...(r.locations ?? []), ...(r.groupLocations ?? []).map((g: any) => g.item)];
   const list = locs
      .slice(0, maxLoc)
      .map((l: any) => `${+(l.adjustedBeat ?? l.beat).toFixed(3)}(${(l.seconds ?? 0).toFixed(2)}s)`)
      .join(' ');
   console.log(
      `  [${sev.toUpperCase().padEnd(7)}] ${r.checkId}/${r.code}: ${text(r)}` +
         (locs.length ? ` -- ${locs.length}x @ ${list}${locs.length > maxLoc ? ' ...' : ''}` : ''),
   );
};
console.log(`MapCheck headless | preset ${preset}${withParity ? ' + parity' : ''}`);
console.log(`Song: ${info.song.title} - ${info.song.author} | BPM ${info.audio.bpm} | audio ${audioDuration?.toFixed(3) ?? 'UNREADABLE'}s ${JSON.stringify(audioProbe?.streams?.[0] ?? null)} | cover ${cover ? `${cover.codec_name} ${cover.width}x${cover.height}` : 'UNREADABLE'}`);
for (const w of prepared.warnings ?? []) console.log('  [LOADER ]', w);
for (const s of prepared.schemaIssues ?? []) console.log('  [SCHEMA ]', s.filename, s.message);
console.log('General');
snapshot.general.forEach(show);
const statsOut: Record<string, any> = {};
for (const d of snapshot.difficulties) {
   const b = prepared.beatmaps.find((x) => x.info.characteristic === d.characteristic && x.info.difficulty === d.difficulty)!;
   const s = buildStatsValues(b, prepared.duration ?? audioDuration);
   const sa = b.swingAnalysis;
   statsOut[`${d.characteristic}/${d.difficulty}`] = { stats: s, sps: { total: sa.total.perSecond, peak: sa.total.peak, red: sa.red.perSecond, blue: sa.blue.perSecond } };
   const notes = b.stats.notes.red.total + b.stats.notes.blue.total;
   console.log(
      `\n${d.characteristic}/${d.difficulty} v${b.schemaVersion} env=${b.environment} notes=${notes} (R${b.stats.notes.red.total}/B${b.stats.notes.blue.total}) ` +
         `NPS=${audioDuration ? (notes / audioDuration).toFixed(2) : '?'} SPS=${sa.total.perSecond.toFixed(2)} peakSPS=${sa.total.peak.toFixed(2)} ` +
         `NJS=${b.njs.value} offset=${b.njs.offset} JD=${b.njs.jd.toFixed(2)} RT=${Math.round(b.njs.reactionTime * 1000)}ms range=${b.playableRange ? `${b.playableRange.first.toFixed(2)}-${b.playableRange.last.toFixed(2)}s` : 'none'}`,
   );
   d.results.forEach(show);
}
for (const f of snapshot.failures) console.log('  [CHECK FAILED]', f.checkId, f.message);
if (jsonOut) writeFileSync(jsonOut, JSON.stringify({ audioDuration, snapshot, stats: statsOut }, null, 1));
const threshold = failOn === 'never' ? 99 : order[failOn];
process.exitCode = snapshot.failures.length || worst >= threshold ? 1 : 0;
console.log(`\nworst severity: ${Object.keys(order).find((k) => order[k] === worst) ?? 'none'}; exit ${process.exitCode}`);
