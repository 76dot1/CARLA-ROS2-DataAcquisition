#!/usr/bin/env bash
set -eo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
project_root="${CARLA_PROJECT_ROOT:-$HOME/carla_project}"
carla_root="${CARLA_ROOT:-$project_root/CARLA_0.9.16}"
workspace="${CARLA_LAB_WORKSPACE:-$HOME/carla_project/jazzy_ws}"
bridge="$workspace/src/ros-bridge"

source /opt/ros/jazzy/setup.bash
if [[ ! -x "$carla_root/CarlaUE4.sh" ]]; then
    printf 'Extract CARLA 0.9.16 to %s or set CARLA_ROOT.\n' "$carla_root" >&2
    exit 1
fi
mkdir -p -- "$workspace/src"
if [[ ! -d "$bridge/.git" ]]; then
    git clone --recurse-submodules --branch v0.9.16 \
        https://github.com/ika-rwth-aachen/carla-ros-bridge.git "$bridge"
fi
git -C "$bridge" submodule update --init --recursive

if ! ros2 pkg prefix derived_object_msgs >/dev/null 2>&1 && [[ ! -d "$workspace/src/derived_object_msgs/.git" ]]; then
    git clone --depth 1 --branch release/jazzy/derived_object_msgs/4.0.0-4 \
        https://github.com/ros2-gbp/astuff_sensor_msgs-release.git "$workspace/src/derived_object_msgs"
fi

sed -i 's/numpy\.bool)/numpy.bool_)/' "$bridge/carla_ros_bridge/src/carla_ros_bridge/camera.py"
sed -i 's/if carla_world.get_map().name != parameters\["town"\]:/if not carla_world.get_map().name.endswith(parameters["town"]):/' \
    "$bridge/carla_ros_bridge/src/carla_ros_bridge/bridge.py"

# An RViz start may coincide exactly with the first waypoint. The zero
# vector has no heading and must not enter the lateral PID's error history.
pid_file="$bridge/carla_ad_agent/src/carla_ad_agent/vehicle_pid_controller.py"
if ! grep -q 'np.linalg.norm(w_vec) < 1e-6' "$pid_file"; then
    sed -i '/^        _dot = math.acos(np.clip(np.dot(w_vec, v_vec)/i\        if np.linalg.norm(w_vec) < 1e-6:\n            return 0.0' "$pid_file"
fi

# Pygame can report no named monospace fonts. Font(None, size) uses its bundled font.
sed -i 's/mono = default_font if default_font in fonts else fonts\[0\]/mono = default_font if default_font in fonts else next(iter(fonts), None)/;s/mono = pygame.font.match_font(mono)$/mono = pygame.font.match_font(mono) if mono else None/' \
    "$bridge/carla_manual_control/src/carla_manual_control/carla_manual_control.py"

wheel="$carla_root/PythonAPI/carla/dist/carla-0.9.16-cp312-cp312-manylinux_2_31_x86_64.whl"
if [[ -f "$wheel" ]]; then
    python3 -m pip install --target "$workspace/python" --upgrade "$wheel" -r "$repo_root/requirements.txt"
else
    python3 -m pip install --target "$workspace/python" --upgrade -r "$repo_root/requirements.txt"
fi

# Build only the packages used by this stack and their workspace dependencies.
cd -- "$workspace"
colcon build --base-paths "$workspace/src" "$repo_root/src" --symlink-install \
    --packages-up-to task_launch navigation collision_avoidance_system \
    carla_ros_bridge carla_spawn_objects carla_manual_control carla_waypoint_publisher carla_ad_agent
