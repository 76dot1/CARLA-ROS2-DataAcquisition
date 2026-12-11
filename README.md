# 🚗 CARLA-ROS2-DataAcquisition

A self-driving car stack on **CARLA 0.9.16** + **ROS 2 Jazzy**: waypoint navigation with
collision avoidance (AEB), goal selection from RViz, keyboard manual control, NPC traffic,
and a **YOLOPX dataset recorder** (images + detection / drivable-area / lane-line annotations).

Originally based on [asujaykk/Self-Driving-Car-CARLA-ROS2](https://github.com/asujaykk/Self-Driving-Car-CARLA-ROS2),
migrated from CARLA 0.9.15 to 0.9.16 with the ROS bridge switched to the
[ika-rwth-aachen fork](https://github.com/ika-rwth-aachen/carla-ros-bridge).

## What runs

| Component | What it does |
|---|---|
| `master_launch.py` | One command: CARLA bridge, ego (Dodge Charger 2020) + sensors + 8 NPC cars, route planner, controller, collision monitor, navigation HMI, manual-control window |
| Collision monitor (AEB) | Camera-based (RGB + segmentation + depth): cruises up to 50 km/h (Indonesian urban limit), brakes behind obstacles, resumes when clear. Optional detection window shows speed and braking status |
| RViz config | Road network, vehicle boxes, planned route, third-person camera — set goals by clicking |
| `scripts/traffic_autopilot.py` | Makes NPC cars drive (CARLA Traffic Manager) |
| `dataset_recorder` | Press `r` → records YOLOPX training data from KITTI-mounted 720p cameras |

## Ubuntu 24.04 setup

Use ROS 2 Jazzy, the system Python 3.12, and the Linux x86-64 release of CARLA
0.9.16. Install [ROS 2 Jazzy Desktop](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
and the build tools if the lab image does not already include them:

    sudo apt install ros-jazzy-desktop ros-dev-tools python3-pip git wget

From the repository directory, download and extract the simulator if it is
missing. Skip this step if `~/carla_project/CARLA_0.9.16/CarlaUE4.sh` already exists.

    mkdir -p ~/carla_project/CARLA_0.9.16
    wget -c -P ~/carla_project https://carla-releases.s3.us-east-005.backblazeb2.com/Linux/CARLA_0.9.16.tar.gz
    tar -xzf ~/carla_project/CARLA_0.9.16.tar.gz -C ~/carla_project/CARLA_0.9.16

Run from a Bash terminal with the system Python active:

    bash tools/setup.sh

The script builds the v0.9.16 CARLA ROS bridge and this repository into
`~/carla_project/jazzy_ws/`, and installs the Python dependencies there. It uses the bundled
Python 3.12 CARLA wheel when available. If you override `CARLA_LAB_WORKSPACE`,
use a path without non-ASCII characters for ROS interface generation. If CARLA is installed elsewhere, export
`CARLA_ROOT` before setup and startup. The lab launcher uses `car_definition_file_lab.json` by default. The original
8-NPC and 24-NPC configurations are available for dataset collection.

## How to run

    bash tools/start.sh

The lab launcher defaults to one ego vehicle and one parked vehicle in Town01, low graphics, and
640-pixel-wide cameras. It runs CARLA and ROS under an 8 GiB memory limit
with a 512 MiB swap limit. The detection view and NPC traffic are disabled
in the lab profile. Press **Ctrl+C** or run `bash tools/stop.sh` to stop the session.

Wait for `All objects spawned.` before opening RViz in another Bash terminal.
RViz shows the rear-mounted camera and the route tools:

    source tools/env.sh
    rviz2 -d carla_selfdrive.rviz

Use the original 8-NPC configuration for dataset recording, which needs
the KITTI cameras:

    CARLA_OBJECTS_FILE=car_definition_file.json bash tools/start.sh

You can pass ROS launch arguments directly, for example `town:=Town02`.

Click **2D Goal Pose** in the toolbar, then click-drag anywhere on the green road network.
The red line is the planned route; the car drives it and the collision monitor handles
braking behind traffic.

Both RViz and the CARLA manual-control window show the chase camera.
The forward cameras still supply collision avoidance and dataset recording.
To start the collision monitor with the detection window, pass
`--ros-args -p show_detection:=true` when launching that node individually.

### Manual control

Click the **CARLA ROS manual control** window, press **`B`** to take over, drive with
**arrows/WASD**, press **`B`** again to hand control back to the autonomous stack.

### NPC traffic

When using the original 8-NPC configuration, the five NPCs closest to the ego
start the CARLA Traffic Manager by default. Set `TRAFFIC_LIMIT` to change that:

    CARLA_OBJECTS_FILE=car_definition_file.json TRAFFIC_LIMIT=8 bash tools/start.sh   # more cars driving (0 = all)
    CARLA_OBJECTS_FILE=car_definition_file.json TRAFFIC_LIMIT=off bash tools/start.sh  # everyone stays parked

(`scripts/traffic_autopilot.py` can still be run standalone, e.g. with the per-node startup.)

### Signal timing and ride comfort

The controller caps each intersection's scheduled phase sequence at 40 simulated
seconds. Normal acceleration and braking ramp with the simulator clock, so the
pedal rate is independent of how fast the simulation is displayed. The red-light
approach slows down before the line. Pedestrian emergency braking takes priority
over the comfort limits.

### One-run Town01 course

Start a fresh lab session with `bash tools/start.sh`. After
`All objects spawned.`, run this in a second Bash terminal in the repository:

    source tools/env.sh
    python3 tools/run_race.py

The runner sends a single RViz goal and keeps the same ego vehicle on the route.
It checks both turn directions, holds a selected red light until the car stops,
changes it to green, and stages a pedestrian crossing on a later straight.
It reports each check and whether the car reached the finish. Traffic-light
settings are restored when the run exits.

### Sudden pedestrian crossing

After the stack reports `All objects spawned.`, run this in a second Bash
terminal in the repository before setting the route goal in RViz:

    source tools/env.sh
    python3 tools/spawn_pedestrian.py 20 40

The script places one pedestrian 40 m ahead. The pedestrian starts crossing
when the ego vehicle comes within 20 m. Press **Ctrl+C** to remove the pedestrian.

### Dataset recorder (YOLOPX)

    source tools/env.sh
    ros2 run collision_avoidance_system dataset_recorder

Press **`r`** to start/stop recording. Output (flat, split train/val yourself later),
default `$CARLA_PROJECT_ROOT/yolopx_dataset/` (override with `DATASET_ROOT`):

    images/<id>.jpg               1280x720 RGB (KITTI camera mount: 1.65 m height)
    det_annotations/<id>.json     BDD/YOLOP format, boxes projected from CARLA 3D bounding
                                  boxes and tightened to segmentation pixels
    da_seg_annotations/<id>.png   drivable area mask (0/255)
    ll_seg_annotations/<id>.png   lane line mask (0/255)
    seg_images/<id>.png           CityScapes-colored segmentation frame
    depth_images/<id>.png         depth visualization (0-80 m grayscale)

## Notes

- Default town is Town01 (override: `ros2 launch task_launch master_launch.py town:=Town02`,
  or the older `CARLA_TOWN=Town02 ros2 launch ...`, still supported as the fallback default).
- Detailed per-node startup (instead of `master_launch.py`): see [MANUAL_LAUNCH.md](MANUAL_LAUNCH.md).
