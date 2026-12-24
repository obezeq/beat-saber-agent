#!/usr/bin/env bash
# Local QA of a Beat Saber map zip with three independent validators, run in parallel and printed in order.
#   1) BeatSaver server validation: the real upload check, authoritative
#   2) MapCheck: mapping errors, warnings and per-difficulty stats
#   3) BeatLeader analyzer: pass/tech rating and a second opinion on parity
# usage: check-map.sh <map.zip> [Default|Beginner|BeatLeader|ScoreSaber]   (MapCheck preset, default BeatLeader)
# exit:  0 BeatSaver accepts and every validator ran   1 rejected, or something failed to load   2 bad usage or missing tools
# MapCheck findings do not change the exit code ("mapcheck=1" in the last line means it reported errors: read them).
set -euo pipefail

T=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/.toolchain
V=$T/validators
die() { echo "check-map: $*" >&2; exit 2; }
usage() { sed -n '2,8s/^# //p' "${BASH_SOURCE[0]}"; }

case "${1:-}" in -h|--help) usage; exit 0 ;; '') usage >&2; exit 2 ;; esac
zip=$1; preset=${2:-BeatLeader}
[[ -f $zip && -r $zip ]] || die "not a readable zip file: $zip"
case $preset in Default|Beginner|BeatLeader|ScoreSaber) ;; *) die "unknown MapCheck preset: $preset (Default, Beginner, BeatLeader, ScoreSaber)" ;; esac
for f in "$T/jre/bin/java" "$T/dotnet/dotnet" "$V/beatsaver-lib" "$V/mapcheck-cli.mjs" "$V/blrate/BlRate.dll"; do
  [[ -e $f ]] || die "missing ${f#"$T"/}; run: bash scripts/setup.sh --validators"
done
for c in node ffprobe; do command -v "$c" >/dev/null || die "$c not found in PATH (MapCheck needs it)"; done

out=$(mktemp -d "${TMPDIR:-/tmp}/check-map.XXXXXX")
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "${out:?}"' EXIT

"$T/jre/bin/java" -Djava.awt.headless=true -cp "$V/beatsaver-lib/*" cli.MainKt "$zip" >"$out/a" 2>"$out/a.err" & pa=$!
node "$V/mapcheck-cli.mjs" "$zip" --preset "$preset" >"$out/b" 2>"$out/b.err" & pb=$!
DOTNET_ROOT=$T/dotnet DOTNET_CLI_TELEMETRY_OPTOUT=1 "$T/dotnet/dotnet" "$V/blrate/BlRate.dll" "$zip" >"$out/c" 2>"$out/c.err" & pc=$!

failed=0
problem() { echo "check-map: $1" >&2; failed=1; }

a=0; wait "$pa" || a=$?
echo "##### BeatSaver server validation"; cat "$out/a"
# its stderr is only logger noise, unless there is no verdict
if ! grep -qE '^  (ACCEPT|REJECT)' "$out/a"; then cat "$out/a.err" >&2; problem "the BeatSaver validator gave no verdict (exit $a)"; fi

b=0; wait "$pb" || b=$?
echo; echo "##### MapCheck ($preset)"; cat "$out/b"; cat "$out/b.err" >&2
# exit 1 means "findings" or "crashed": only a complete run prints the summary line
grep -q '^worst severity: ' "$out/b" || problem "MapCheck could not load the map (exit $b)"

c=0; wait "$pc" || c=$?
echo; echo "##### BeatLeader analyzer"; cat "$out/c"; cat "$out/c.err" >&2
(( c == 0 )) || problem "the BeatLeader analyzer could not load or rate the map (exit $c)"

echo; echo "exit codes: beatsaver=$a mapcheck=$b analyzer=$c"
(( a == 0 && failed == 0 )) || exit 1
