#!/usr/bin/env bash
# Prepare a clone of this repository (Linux x86_64). Safe to run again: parts already present are skipped.
#   usage: setup.sh [--validators] [--no-venv] [--no-pypy]
#     (always)       check system tools; .venv with the audio stack (Python 3.12, CPU torch); PyPy in .toolchain/pypy
#     --validators   also build the three map validators from pinned sources into .toolchain
#     --no-venv      do not create or touch .venv
#     --no-pypy      do not install PyPy
# Nothing is installed outside the repository, apart from the usual uv and npm download caches.
# To repeat one part, delete it first: .venv, .toolchain/pypy, .toolchain/jre, .toolchain/dotnet or .toolchain/validators/<name>.
# Optional environment, to avoid two large downloads: JDK_HOME (a JDK 21) and DOTNET_SDK_HOME (a .NET 10 SDK).
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
T=$ROOT/.toolchain           # durable binaries, git-ignored
V=$T/validators
SRC=$ROOT/scripts/validators # the small sources we add to the upstream projects
BUILD=$T/build               # temporary, deleted at the end

# Pinned upstream sources
MAPCHECK_REPO=https://github.com/KivalEvan/BeatSaber-MapCheck.git
MAPCHECK_COMMIT=f515c3025ca5f05019e09384911fe56f0a39e557   # MIT
BSCOMMON_REPO=https://github.com/beatmaps-io/beatsaver-common-mp.git
BSCOMMON_COMMIT=6f975c54a8485b2d1a28c56cb36cd8983444b5a9   # GPL-3.0
BSMAIN_RAW=https://raw.githubusercontent.com/beatmaps-io/beatsaver-main/23ed790b626030b13d99f2f2fe729b4307b06c5c   # GPL-3.0
BSMAIN_ZIPKT_SHA256=ef61ddb0588b427d4c5c8dad0ce37c31be0384261ab2d7b3309606711cf93d94
BSMAIN_MESSAGES_SHA256=8514738a0704a74473c9680336fcc5c5993b9326bbec456f4f5ec1a0a745ab0a
ANALYZER_REPO=https://github.com/BeatLeader/beatleader-analyzer.git
ANALYZER_COMMIT=9f6e6f12473298b5093917e7f1b6af8d6eab12e7   # MIT; its Parser submodule is pinned by this commit
# Pinned build tools
JDK_URL=https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz
JDK_SHA256=bb8a93f9ae6e7a693b2b721e85dbeff26ae1a77447985a8d7afcdd9c7cf6222e
DOTNET_URL=https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-linux-x64.tar.gz
DOTNET_SHA512=04194d97c08e371b9a91fa0617ad23dc6b228d3f7c776201c01af1433d569f95f3f30c88c6617c3bbc70f54eb8b4c4333a8b02bdb3ec80fb684dce54e2a37da5
# Java modules the BeatSaver validator needs (checked with accepted and rejected maps)
JRE_MODULES=java.base,java.desktop,java.logging,java.management,java.naming,java.sql,jdk.crypto.ec,jdk.unsupported,jdk.zipfs

say() { printf '==> %s\n' "$*"; }
die() { printf 'setup: %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

validators=0 venv=1 pypy=1
for a in "$@"; do
  case $a in
    --validators) validators=1 ;;
    --no-venv) venv=0 ;;
    --no-pypy) pypy=0 ;;
    -h|--help) sed -n '2,11s/^# \{0,1\}//p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) die "unknown option: $a (try --help)" ;;
  esac
done

check_tools() {
  local c missing=()
  [[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || die "only Linux x86_64 is supported (this is $(uname -s) $(uname -m))"
  for c in ffmpeg ffprobe node; do have "$c" || missing+=("$c"); done
  if (( venv || pypy )); then have uv || missing+=(uv); fi
  if (( validators )); then for c in git curl tar npm; do have "$c" || missing+=("$c"); done; fi
  (( ${#missing[@]} == 0 )) || die "missing: ${missing[*]}
  ffmpeg and ffprobe: your package manager (apt install ffmpeg)
  node and npm: Node.js 22.12 or newer, https://nodejs.org
  uv: https://docs.astral.sh/uv/getting-started/installation/"
  node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 12) ? 0 : 1)' \
    || die "Node.js 22.12 or newer is needed (found $(node --version))"
  say "system tools: ok"
}

setup_venv() {
  local py=$ROOT/.venv/bin/python
  if [[ -x $py ]] && "$py" -c 'import sys, importlib.util as u
sys.exit(any(u.find_spec(m) is None for m in "bsagent numpy scipy torch torchaudio demucs beat_this librosa soundfile".split()))'; then
    say ".venv: already complete"; return
  fi
  [[ -x $py ]] || uv venv --python 3.12 "$ROOT/.venv"
  say ".venv: installing the audio stack (about 1.5 GB)"
  # +cpu builds live only in the PyTorch index; everything else comes from PyPI
  (cd "$ROOT" && UV_HTTP_TIMEOUT=${UV_HTTP_TIMEOUT:-300} uv pip install --python "$py" \
    --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cpu \
    -e ".[audio]" "torch==2.8.0+cpu" "torchaudio==2.8.0+cpu")
}

setup_pypy() {
  if [[ -x $T/pypy/bin/pypy3 ]] && "$T/pypy/bin/pypy3" -c ''; then say "PyPy: already present"; return; fi
  [[ ! -e $T/pypy ]] || die ".toolchain/pypy exists but does not run: delete it and try again"
  say "PyPy: installing"
  local tmp; tmp=$(mktemp -d "$T/pypy-install.XXXXXX")
  # INSTALL_BIN=0: no launcher in ~/.local/bin
  UV_PYTHON_INSTALL_DIR=$tmp UV_PYTHON_INSTALL_BIN=0 uv python install pypy3.11
  mv "$(find "$tmp" -mindepth 1 -maxdepth 1 -type d -name 'pypy-3.11*' | head -n 1)" "$T/pypy"
  rm -rf "${tmp:?}"
  "$T/pypy/bin/pypy3" -c '' || die "PyPy was installed but does not run"
}

# fetch <url> <file> <sha256|sha512> <hash>: download once, verify always
fetch() {
  if [[ -f $2 ]] && "$3sum" -c --status <<<"$4  $2"; then return; fi
  curl -fsSL --retry 3 -o "$2.part" "$1" || die "download failed: $1"
  "$3sum" -c --status <<<"$4  $2.part" || die "checksum mismatch: $1"
  mv "$2.part" "$2"
}

# unpack <tar.gz> <folder> [tar options]: the folder appears only when complete
unpack() {
  local dir=$2; rm -rf "${dir:?}.part"; mkdir "$dir.part"
  tar -xzf "$1" -C "$dir.part" "${@:3}"; mv "$dir.part" "$dir"
}

# checkout <repo> <commit> <folder>: shallow clone of exactly that commit
checkout() {
  rm -rf "${3:?}"; git init -q "$3"
  git -C "$3" fetch -q --depth 1 "$1" "$2" || die "cannot fetch $1 at $2"
  git -C "$3" -c advice.detachedHead=false checkout -q FETCH_HEAD
}

# get_jdk / get_dotnet: set JDK / SDK, downloading only when needed
get_jdk() {
  JDK=${JDK_HOME:-$BUILD/jdk}
  if [[ ! -x $JDK/bin/jlink ]]; then
    [[ -z ${JDK_HOME:-} ]] || die "JDK_HOME has no bin/jlink: $JDK_HOME"
    say "downloading JDK 21 (200 MB)"
    fetch "$JDK_URL" "$BUILD/jdk.tar.gz" sha256 "$JDK_SHA256"
    unpack "$BUILD/jdk.tar.gz" "$JDK" --strip-components 1
  fi
}
get_dotnet() {
  SDK=${DOTNET_SDK_HOME:-$BUILD/dotnet-sdk}
  if [[ ! -x $SDK/dotnet ]]; then
    [[ -z ${DOTNET_SDK_HOME:-} ]] || die "DOTNET_SDK_HOME has no dotnet: $DOTNET_SDK_HOME"
    say "downloading .NET SDK 10 (230 MB)"
    fetch "$DOTNET_URL" "$BUILD/dotnet.tar.gz" sha512 "$DOTNET_SHA512"
    unpack "$BUILD/dotnet.tar.gz" "$SDK"
  fi
}

build_mapcheck() {
  if [[ -f $V/mapcheck-cli.mjs ]]; then say "MapCheck: already present"; return; fi
  say "MapCheck: building"
  local d=$BUILD/mapcheck
  checkout "$MAPCHECK_REPO" "$MAPCHECK_COMMIT" "$d"
  mkdir "$d/headless"; cp "$SRC/mapcheck/cli.ts" "$SRC/mapcheck/vite.config.mjs" "$d/headless/"
  (cd "$d" && npm ci --ignore-scripts --no-audit --no-fund && node node_modules/vite/bin/vite.js build --config headless/vite.config.mjs)
  mv "$d/headless/dist/mapcheck-cli.mjs" "$V/mapcheck-cli.mjs"
}

build_beatsaver() {
  if [[ -d $V/beatsaver-lib ]]; then say "BeatSaver validator: already present"; return; fi
  say "BeatSaver validator: building"
  local d=$BUILD/beatsaver cli=src/jvmMain/kotlin/cli
  get_jdk
  checkout "$BSCOMMON_REPO" "$BSCOMMON_COMMIT" "$d"
  git -C "$d" apply "$SRC/beatsaver/build.gradle.kts.patch"
  mkdir -p "$d/$cli"; cp "$SRC/beatsaver/Main.kt" "$d/$cli/"
  # the site's own upload steps and error texts come from the backend repository
  fetch "$BSMAIN_RAW/src/jvmMain/kotlin/io/beatmaps/controllers/upload/zip.kt" "$BUILD/zip.kt" sha256 "$BSMAIN_ZIPKT_SHA256"
  fetch "$BSMAIN_RAW/src/jvmMain/resources/messages_en.properties" "$BUILD/messages_en.properties" sha256 "$BSMAIN_MESSAGES_SHA256"
  sed 's/^package .*/package cli/' "$BUILD/zip.kt" > "$d/$cli/uploadZip.kt"
  cp "$BUILD/messages_en.properties" "$d/src/jvmMain/resources/"
  # upstream ships the wrapper jar without its launcher script
  (cd "$d" && JAVA_HOME=$JDK GRADLE_USER_HOME=$BUILD/gradle "$JDK/bin/java" -cp gradle/wrapper/gradle-wrapper.jar \
    org.gradle.wrapper.GradleWrapperMain --no-daemon --max-workers 2 --console plain \
    -Dorg.gradle.jvmargs=-Xmx2g -Pkotlin.compiler.execution.strategy=in-process validatorLib)
  mv "$d/build/validator-lib" "$V/beatsaver-lib"
}

build_jre() {
  if [[ -x $T/jre/bin/java ]]; then say "Java runtime: already present"; return; fi
  say "Java runtime: building a minimal one"
  get_jdk
  rm -rf "${BUILD:?}/jre"
  "$JDK/bin/jlink" --module-path "$JDK/jmods" --add-modules "$JRE_MODULES" \
    --strip-java-debug-attributes --no-man-pages --no-header-files --compress zip-6 --output "$BUILD/jre"
  mv "$BUILD/jre" "$T/jre"
}

build_analyzer() {
  if [[ -f $V/blrate/BlRate.dll ]]; then say "BeatLeader analyzer: already present"; return; fi
  say "BeatLeader analyzer: building"
  local d=$BUILD/analyzer bin=$BUILD/analyzer/BlRate/bin/Release/net10.0
  get_dotnet
  checkout "$ANALYZER_REPO" "$ANALYZER_COMMIT" "$d"
  git -C "$d" submodule --quiet update --init --depth 1
  mkdir "$d/BlRate"; cp "$SRC/blrate/BlRate.csproj" "$SRC/blrate/Program.cs" "$d/BlRate/"
  DOTNET_ROOT=$SDK DOTNET_CLI_HOME=$BUILD/dotnet-home NUGET_PACKAGES=$BUILD/nuget DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 \
    "$SDK/dotnet" build "$d/BlRate" -c Release -maxcpucount:2 --disable-build-servers -v quiet -clp:ErrorsOnly
  # only this platform's native library, no debug symbols
  rm -rf "${BUILD:?}/blrate"; mkdir -p "$BUILD/blrate/runtimes"
  cp "$bin"/*.dll "$bin"/*.json "$BUILD/blrate/"; cp -r "$bin/runtimes/linux-x64" "$BUILD/blrate/runtimes/"
  mv "$BUILD/blrate" "$V/blrate"
}

copy_dotnet_runtime() {
  if [[ -x $T/dotnet/dotnet ]]; then say ".NET runtime: already present"; return; fi
  say ".NET runtime: copying (runtime only)"
  get_dotnet
  rm -rf "${BUILD:?}/dotnet"; mkdir -p "$BUILD/dotnet/shared"
  cp -r "$SDK/dotnet" "$SDK/host" "$SDK/LICENSE.txt" "$SDK/ThirdPartyNotices.txt" "$BUILD/dotnet/"
  cp -r "$SDK/shared/Microsoft.NETCore.App" "$BUILD/dotnet/shared/"
  mv "$BUILD/dotnet" "$T/dotnet"
}

# every validator prints its usage and exits 2 when called without a map
smoke() {
  local name=$1 rc=0; shift
  "$@" >/dev/null 2>&1 || rc=$?
  (( rc == 2 )) || die "$name does not run (exit $rc): $*"
}

setup_validators() {
  mkdir -p "$V" "$BUILD"
  build_mapcheck
  build_beatsaver; build_jre
  build_analyzer; copy_dotnet_runtime
  smoke MapCheck node "$V/mapcheck-cli.mjs"
  smoke "BeatSaver validator" "$T/jre/bin/java" -cp "$V/beatsaver-lib/*" cli.MainKt
  smoke "BeatLeader analyzer" env DOTNET_ROOT="$T/dotnet" "$T/dotnet/dotnet" "$V/blrate/BlRate.dll"
  rm -rf "${BUILD:?}"
  say "validators: ok (bash scripts/check-map.sh <map.zip>)"
}

check_tools
mkdir -p "$T"
if (( pypy )); then setup_pypy; fi
if (( venv )); then setup_venv; fi
if (( validators )); then setup_validators; fi
say "done. Next: source .venv/bin/activate && python -m bsagent doctor"
