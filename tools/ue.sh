#!/usr/bin/env bash
# Headless Unreal Engine 5.8 driver for FINAL CUT.
#
# Everything here runs without opening the editor window: compile, run editor
# logic, execute Python inside the engine, cook a build. The GUI editor stays
# available through `./tools/ue.sh editor` when a human is at the machine.
set -euo pipefail

UE_ROOT="${UE_ROOT:-/mnt/cold/UnrealEngine/UE_5.8}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPROJECT="$(ls -1 "$PROJECT_ROOT"/*.uproject 2>/dev/null | head -1 || true)"
LOG_DIR="$PROJECT_ROOT/Saved/Logs"

BUILD="$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh"
UAT="$UE_ROOT/Engine/Build/BatchFiles/RunUAT.sh"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Linux/UnrealEditor-Cmd"
EDITOR="$UE_ROOT/Engine/Binaries/Linux/UnrealEditor"

# Flags shared by every headless invocation. -nullrhi skips GPU init entirely so
# these run over SSH, in CI, or with no compositor at all.
HEADLESS=(-unattended -nopause -nosplash -nullrhi -nosound -stdout)

die() { printf 'error: %s\n' "$*" >&2; exit 1; }

need_project() {
	[[ -n "$UPROJECT" ]] || die "no .uproject in $PROJECT_ROOT (create the project first)"
}

need_engine() {
	[[ -x "$EDITOR_CMD" ]] || die "engine not found at $UE_ROOT (set UE_ROOT)"
}

usage() {
	cat <<'EOF'
Usage: tools/ue.sh <command> [args...]

  info                    Print engine, project and toolchain status
  editor                  Open the GUI editor (needs a display)
  build-editor            Compile the editor target (C++ changes)
  build-game              Compile the standalone game target
  python <file.py>        Run a Python script inside the engine
  cmd <Commandlet> [args] Run an engine commandlet
  cook [Platform]         Build a packaged game (default Linux)
  run                     Launch the game binary headless (logic only)
  logs                    Tail the newest log
EOF
}

cmd_info() {
	printf 'engine      : %s\n' "$UE_ROOT"
	printf 'engine ver  : %s\n' "$(grep -oP '"MajorVersion":\s*\K\d+|"MinorVersion":\s*\K\d+|"PatchVersion":\s*\K\d+' "$UE_ROOT/Engine/Build/Build.version" | paste -sd.)"
	printf 'project     : %s\n' "${UPROJECT:-<none>}"
	printf 'clang       : %s\n' "$("$UE_ROOT"/Engine/Extras/ThirdPartyNotUE/SDKs/HostLinux/Linux_x64/*/x86_64-unknown-linux-gnu/bin/clang++ --version | head -1)"
	printf 'cores       : %s\n' "$(nproc)"
	printf 'hdd free    : %s\n' "$(df -h "$PROJECT_ROOT" | awk 'NR==2{print $4}')"
}

cmd_editor() {
	need_project; need_engine
	exec "$EDITOR" "$UPROJECT" "${@:-}"
}

cmd_build_editor() {
	need_project
	"$BUILD" "$(basename "${UPROJECT%.uproject}")Editor" Linux Development \
		-Project="$UPROJECT" -WaitMutex "$@"
}

cmd_build_game() {
	need_project
	"$BUILD" "$(basename "${UPROJECT%.uproject}")" Linux Development \
		-Project="$UPROJECT" -WaitMutex "$@"
}

cmd_python() {
	need_project; need_engine
	local script="${1:?usage: ue.sh python <file.py>}"; shift
	mkdir -p "$LOG_DIR"
	"$EDITOR_CMD" -project="$UPROJECT" -run=pythonscript -script="$script" \
		"${HEADLESS[@]}" "$@"
}

cmd_cmd() {
	need_project; need_engine
	local commandlet="${1:?usage: ue.sh cmd <Commandlet> [args]}"; shift
	"$EDITOR_CMD" -project="$UPROJECT" -run="$commandlet" \
		"${HEADLESS[@]}" "$@"
}

cmd_cook() {
	need_project
	local platform="${1:-Linux}"
	"$UAT" BuildCookRun -project="$UPROJECT" -noP4 -platform="$platform" \
		-clientconfig=Development -build -cook -stage -pak -archive \
		-archivedirectory="$PROJECT_ROOT/Build/$platform" -unattended -nopause
}

cmd_run() {
	need_project
	local binary="$PROJECT_ROOT/Binaries/Linux/$(basename "${UPROJECT%.uproject}")"
	[[ -x "$binary" ]] || die "game binary missing, run: tools/ue.sh build-game"
	exec "$binary" "${HEADLESS[@]}" "$@"
}

cmd_logs() {
	local newest
	newest="$(ls -1t "$LOG_DIR"/*.log 2>/dev/null | head -1 || true)"
	[[ -n "$newest" ]] || die "no logs in $LOG_DIR"
	tail -n 60 -f "$newest"
}

main() {
	local command="${1:-}"; shift || true
	case "$command" in
		info) cmd_info ;;
		editor) cmd_editor "$@" ;;
		build-editor) cmd_build_editor "$@" ;;
		build-game) cmd_build_game "$@" ;;
		python) cmd_python "$@" ;;
		cmd) cmd_cmd "$@" ;;
		cook) cmd_cook "$@" ;;
		run) cmd_run "$@" ;;
		logs) cmd_logs ;;
		*|help|-h|--help) usage; [[ -z "$command" || "$command" == help || "$command" == -h || "$command" == --help ]] ;;
	esac
}

main "$@"
