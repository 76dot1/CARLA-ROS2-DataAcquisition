#!/usr/bin/env bash
# Source this file from Bash before running individual ROS nodes.
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export CARLA_PROJECT_ROOT="${CARLA_PROJECT_ROOT:-$HOME/carla_project}"
export CARLA_ROOT="${CARLA_ROOT:-$CARLA_PROJECT_ROOT/CARLA_0.9.16}"
export CARLA_LAB_WORKSPACE="${CARLA_LAB_WORKSPACE:-$HOME/carla_project/jazzy_ws}"
export ROS_DISTRO=jazzy

source /opt/ros/jazzy/setup.bash || return 1
if [[ ! -f "$CARLA_LAB_WORKSPACE/install/local_setup.bash" ]]; then
    echo "Run bash tools/setup.sh first." >&2
    return 1
fi
source "$CARLA_LAB_WORKSPACE/install/local_setup.bash" || return 1
export PYTHONPATH="$CARLA_LAB_WORKSPACE/python:$CARLA_ROOT/PythonAPI/carla${PYTHONPATH:+:$PYTHONPATH}"
