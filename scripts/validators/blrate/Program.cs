using System;
using System.IO;
using System.Linq;
using System.Globalization;
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
if (args.Length == 0) { Console.Error.WriteLine("usage: blrate <map.zip|folder> [--swings N]"); return 2; }
int rc = 0; int show = 8;
var paths = args.ToList();
int si = paths.IndexOf("--swings"); if (si >= 0) { show = int.Parse(paths[si + 1]); paths.RemoveRange(si, 2); }
foreach (var p in paths)
{
    var parser = new beatleader_parser.Parse();
    var map = p.EndsWith(".zip", StringComparison.OrdinalIgnoreCase)
        ? parser.TryLoadZip(new MemoryStream(File.ReadAllBytes(p)))
        : parser.TryLoadPath(p);
    Console.WriteLine($"== {Path.GetFileName(p.TrimEnd('/'))}");
    if (map == null) { Console.WriteLine("  LOAD FAILED: " + parser.LastError); rc = 1; continue; }
    foreach (var set in map.Difficulties)
    {
        try
        {
            var r = new beatleader_analyzer.Analyze().GetRating(set.Data, set.Characteristic, set.Difficulty, map.Info._beatsPerMinute);
            if (r == null) { Console.WriteLine($"  {set.Characteristic}/{set.Difficulty}: no rating"); continue; }
            var s = r.Statistics;
            var bad = r.SwingData.Where(x => x.ParityErrors).Select(x => x.BpmTime.ToString("0.###")).ToList();
            Console.WriteLine($"  {set.Characteristic}/{set.Difficulty}: pass={r.PassRating:0.00} tech={r.TechRating:0.00} linear={r.LinearPercentage * 100:0}% multi={r.MultiPercentage * 100:0}% peakSustainedEBPM={r.PeakSustainedEBPM:0} swings={r.SwingData.Count} parityErrors={s.ParityErrors} bombAvoid={s.BombAvoidances} stacks={s.Stacks} sliders={s.Sliders} windows={s.Windows} inlines={s.Inlines}" + (bad.Count > 0 ? $" resets@beats {string.Join(" ", bad.Take(show))}{(bad.Count > show ? " ..." : "")}" : ""));
        }
        catch (Exception e) { Console.WriteLine($"  {set.Characteristic}/{set.Difficulty}: ERROR {e.Message}"); rc = 1; }
    }
}
return rc;
