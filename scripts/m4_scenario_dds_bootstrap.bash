#!/bin/bash
# File invocation through wsl --exec; never a command string or eval.
set -e
[[ $# == 16 ]] || { printf '%s\n' 'ENTRY_ARGUMENT_COUNT' >&2; exit 64; }
[[ $1 == --python && $3 == --script && $5 == --project-root && $7 == --output &&
   $9 == --approval && ${11} == --entry-session && ${13} == --setup && ${15} == --mode ]] || {
    printf '%s\n' 'ENTRY_ARGUMENT_ORDER' >&2; exit 64;
}
readonly entry_python=$2 entry_script=$4 entry_root=$6 entry_output=$8
readonly entry_approval=${10} entry_session=${12} entry_setup=${14} entry_mode=${16}
if [[ $entry_mode == approved-live3 ]]; then
    [[ $entry_session =~ ^m4sr-live3-[0-9a-f]{32}$ &&
       $entry_python == /home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python &&
       $entry_setup == /opt/ros/humble/setup.bash &&
       $entry_script == "$entry_root/scripts/run_m4_scenario.py" &&
       $entry_output == "$entry_root/results/m4/$entry_session" ]] || exit 64
    for entry_path in "$entry_python" "$entry_script" "$entry_root" "$entry_output" "$entry_approval" "$entry_setup"; do
        [[ $entry_path == /* && $entry_path != *$'\n'* && $entry_path != *$'\r'* ]] || exit 64
    done
    [[ -x $entry_python && -f $entry_script && ! -L $entry_script && -d $entry_root &&
       -f $entry_approval && -f $entry_setup && ! -e $entry_output &&
       $(cd -P -- "$entry_root" && pwd -P) == "$entry_root" ]] || exit 66
    readonly live3_checks="$entry_root/results/m4/$entry_session-checks"
    [[ -f "$live3_checks/runtime-dispatch.json" && ! -e "$live3_checks/runtime-consumed.json" ]] || exit 73
    source "$entry_setup"
    cd -- "$entry_root"
    exec "$entry_python" -u -B "$entry_script" --execute --approval "$entry_approval" \
        --output "$entry_output" --preparation-receipt "$live3_checks/runtime-dispatch.json"
fi
[[ $entry_mode == approved-smoke && $entry_session =~ ^m4dds-entry-[a-zA-Z0-9-]+$ ]] || exit 64
for entry_path in "$entry_python" "$entry_script" "$entry_root" "$entry_output" "$entry_approval" "$entry_setup"; do
    [[ $entry_path == /* && $entry_path != *$'\n'* && $entry_path != *$'\r'* ]] || exit 64
done
[[ -f $entry_python && -x $entry_python && -f $entry_script && -d $entry_root &&
   -d $entry_output && -f $entry_approval && -f $entry_setup ]] || {
    printf '%s\n' 'ENTRY_FILE_OR_EXECUTABLE_INVALID' >&2; exit 66;
}
[[ ! -L $entry_script && $(cd -P -- "${entry_script%/*}" && pwd -P)/${entry_script##*/} == "$entry_script" &&
   $(cd -P -- "$entry_root" && pwd -P) == "$entry_root" &&
   $entry_script == "$entry_root/scripts/run_m4_scenario_dds_environment.py" &&
   $entry_script != "$entry_root" && $entry_approval == "$entry_output/approval.json" ]] || exit 66
[[ ! -e "$entry_approval.used.json" && ! -e "$entry_output/phase2-entered.json" ]] || exit 73
printf 'ENTRY_BEFORE_SETUP python=%q script=%q root=%q session=%q\n' "$entry_python" "$entry_script" "$entry_root" "$entry_session" >&2
# Positional parameters may be changed by sourced code: execution uses frozen variables.
source "$entry_setup"
[[ -f $entry_script && -x $entry_python && -f $entry_approval ]] || exit 66
printf 'ENTRY_EXEC python=%q options=-u,-B script=%q session=%q\n' "$entry_python" "$entry_script" "$entry_session" >&2
exec "$entry_python" -u -B "$entry_script" --output "$entry_output" --approval "$entry_approval" --entry-session "$entry_session"
