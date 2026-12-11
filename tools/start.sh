#!/usr/bin/env bash
set -eo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ "${CARLA_MEMORY_SCOPE:-0}" != 1 ]]; then
    exec systemd-run --user --scope --unit=carla-lab --collect --quiet -p MemoryMax=8G -p MemorySwapMax=512M \
        env CARLA_MEMORY_SCOPE=1 bash "$repo_root/tools/start.sh" "$@"
fi
source "$repo_root/tools/env.sh"

export CARLA_OBJECTS_FILE="${CARLA_OBJECTS_FILE:-car_definition_file_lab.json}"
if [[ "$CARLA_OBJECTS_FILE" == car_definition_file_lab.json ]]; then
    export CARLA_FIXED_DELTA="${CARLA_FIXED_DELTA:-0.1}"
    export TRAFFIC_LIMIT="${TRAFFIC_LIMIT:-off}"
fi

if (exec 3<>/dev/tcp/127.0.0.1/2000) 2>/dev/null; then
    echo "Port 2000 already has a listener. Stop the existing CARLA session first." >&2
    exit 1
fi

carla_pid=
stack_pid=
rviz_pid=
cleanup() {
    trap '' INT TERM
    if [[ -n "$rviz_pid" ]]; then
        kill -TERM "$rviz_pid" 2>/dev/null || true
    fi
    if [[ -n "$stack_pid" ]]; then
        kill -INT "$stack_pid" 2>/dev/null || true
    fi
    if [[ -n "$carla_pid" ]]; then
        kill -TERM -- "-$carla_pid" 2>/dev/null || true
        for ((attempt = 0; attempt < 20; attempt++)); do
            kill -0 -- "-$carla_pid" 2>/dev/null || break
            sleep 0.25
        done
        kill -KILL -- "-$carla_pid" 2>/dev/null || true
    fi
    wait || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

carla_args=(-prefernvidia -quality-level=Low -nosound -ResX=640 -ResY=360
    '-ExecCmds=t.MaxFPS 15,r.Streaming.PoolSize 512')
if [[ "${CARLA_WINDOW:-0}" != 1 ]]; then
    carla_args+=(-RenderOffScreen)
fi
setsid "$CARLA_ROOT/CarlaUE4.sh" "${carla_args[@]}" &
carla_pid=$!
echo "Waiting for the CARLA API on port 2000..."
python3 - "$carla_pid" <<'PY'
import os
import sys
import time

import carla

deadline = time.monotonic() + 240
while time.monotonic() < deadline:
    try:
        os.kill(int(sys.argv[1]), 0)
    except ProcessLookupError:
        sys.exit("CARLA exited before it was ready.")
    try:
        client = carla.Client("127.0.0.1", 2000)
        client.set_timeout(5.0)
        client.get_world()
        break
    except RuntimeError:
        time.sleep(1)
else:
    sys.exit("CARLA did not respond on port 2000 within 240 seconds.")
PY

setsid ros2 launch task_launch master_launch.py "$@" &
stack_pid=$!
if [[ "${CARLA_RVIZ:-0}" == 1 ]]; then
    rviz2 -d "$repo_root/carla_selfdrive.rviz" &
    rviz_pid=$!
fi
wait -n "$stack_pid" "$carla_pid"
