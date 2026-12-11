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
| Collision monitor (AEB) | Cruises up to 25 km/h on the lab course. Front semantic and depth images supply pedestrian positions and motion estimates for yielding and emergency braking. |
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

Signal plans use the CARLA episode clock. Four-way junctions with two pairs
of opposing entrances and equal approach lane counts use the paired plan.
Each axis gets 28 s through green, 6 s amber, 10 s red with a protected left
arrow, then 2 s red with amber before the other axis starts. Other four-way
junctions serve one entrance at a time with 28 s green plus a left arrow and
6 s amber, then 2 s red with amber. Three-way junctions use 40 s green,
6 s amber, 2 s red, a 12 s protected left interval during red and 2 s red with amber.
Each entrance shows its left arrow only when an incoming driving lane connects
to a left exit. Approaches served together share a clock. If neither can turn
left, the controller omits their protected-left interval and keeps two seconds
of all-red clearance after yellow.
Only the through color is sent to native CARLA actors. The chase view shows
all four lenses. Entrances without native actors have world-positioned heads
and stop lines used by the ego driver. CARLA Traffic Manager recognizes native
actors. Normal acceleration and braking ramp with the simulator clock, so the
pedal rate is independent of how fast the simulation is displayed. The red-light
approach slows down before the line. Pedestrian emergency braking takes priority
over the comfort limits.

### One-run Town01 course

Start a fresh lab session with `bash tools/start.sh`. After
`All objects spawned.`, run this in a second Bash terminal in the repository:

    source tools/env.sh
    python3 tools/run_race.py

The runner sends a single RViz goal and keeps the same ego vehicle on the route.
The runner observes the junction's normal phases and reports the stop-line
gap and subsequent movement when it encounters red. A continuous speed
profile eases braking before both corners. The pedestrian walks across the
whole road and remains on the far side until the run finishes.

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

### Town05 traffic and lane-change course

Start the low-graphics stack with `bash tools/start_lane_course.sh`. Once it
prints `All objects spawned`, run the following in a second terminal.

```bash
source tools/env.sh
python3 tools/run_lane_course.py --traffic 4
```

The demo finds a right turn, a legal left lane change and a left turn from
the loaded map's lane connections. It uses the same driver and gap checks as
RViz. The requested traffic count includes the faster rear car. Set
`CARLA_TOWN` before starting the stack to use another installed map.
The selector reports when the map lacks a suitable course.

Use `--merge-only` to finish after a verified yield, pass and lane change.
Use `--rear-acceleration` to require that sequence before arrival or
`--all-events` to verify a signal stop and release and stage a pedestrian crossing. The
normal signal phases govern the route. A collision sensor monitors the ego throughout.

For destination driving, start the lane-course stack above or use
`bash tools/start.sh use_bridge_route:=false` on another map. In a second
terminal, source `tools/env.sh` and run `python3 tools/drive_to.py`.
In RViz, select **2D Goal Pose** and click a lane to drive there from the
vehicle's current position. Drag along the lane to specify a direction.
An arrow pointing right in the default map view means east (+X). A click
that publishes the same orientation also selects east. Where lanes overlap,
the picker compares the lanes at both endpoints and prefers a connected
through route when both arrows point toward the destination.
The red line shows the active path. Choose a new goal during a drive to
reroute from the vehicle's current position, or after arrival to drive again.
To change the starting point as well, use **2D Pose Estimate** first. The
vehicle pauses until you select a reachable goal and then starts from the
chosen lane. To drive from the current vehicle position to CARLA coordinates
in metres, use `python3 tools/drive_to.py X Y --z Z`. Run one route publisher at a time.
This mode uses the map topology and current traffic. On a planned right turn,
the ego can pass its approach light on red when the turn path is clear.
It yields to vehicles and pedestrians whose projected motion crosses that path. On a planned left turn,
the arrow authorizes the ego's entry while the through signal stays red.
The car checks for vehicles and pedestrians and enters once the path has been
clear for two simulated seconds. In the third-person view, one compact signal head for the current approach shows four horizontal
lenses (red, amber, left arrow, through green). The highlighted face stays at its
signal head's world position, and the forward camera and mirrors keep their
original fields of view. The Town05 demonstration runner remains a separate scenario.

On junction approaches, white pavement arrows and separate overhead lane-use signs
show the exits connected to each incoming lane. Both use the same connector
headings. The controller draws nearby markings in the CARLA world, so they
appear in RGB camera images, including the chase view.

RViz displays the selected route through to the goal. While the ego checks a gap,
the local controller follows the current lane and reserves room to merge before
the junction. Once the vehicle changes lanes it rejoins the selected route.

During destination driving, the front semantic and depth cameras measure
vehicle and pedestrian surfaces against the planned path and the width of
the ego vehicle. A nearby parked car outside this path can be passed at low
speed. For a stationary car blocking the path, the driver checks lane-change
permissions and opens two low-resolution depth cameras on the candidate side.
It checks the visible gap and rear closing speed throughout the maneuver.
Pedestrians crossing the path take priority.
The driver matches visible pedestrian positions across camera frames to estimate
whether their motion intersects the route as the ego approaches. A close
intrusion can trigger emergency braking on its first observation. Emergency braking
activates both hazard lamps. Hard braking for a camera-detected pedestrian also
activates them when ordinary yielding causes the stop. The lamps hold for four
simulated seconds after hard braking ends, then restore the current turn request.
For left and right turns, the car signals up to 200 m before the junction measured
along the route. If another junction comes first, the signal starts after its exit.

To repeat the clearance trials, start the Town05 lane-course stack and run
`python3 tools/drive_to.py --no-random-events` after sourcing `tools/env.sh`.
From another sourced terminal run `python3 tools/check_camera_clearance.py`.
Use `python3 tools/check_pedestrian_course.py` for a single drive with
parallel sidewalk walking, an approaching pedestrian and a sudden crossing.

The trials select RViz starts and goals, add temporary obstacles, monitor
contacts and remove their actors afterward. To run a subset, supply case
names such as `center boxed walker`. Normal RViz driving uses
`python3 tools/drive_to.py` with route traffic enabled.

The lab RViz driver adds up to four moving cars along the selected route or
its parallel lanes. Their free-flow target is 21–25 km/h. They follow the
junction signals and slow for other traffic. The driver refills empty slots
ahead as the ego moves and removes its actors when the route changes or ends.

A fifth slot is reserved for a passing vehicle. The driver chooses a random
point on a planned lane-change approach with enough road to pass and merge.
The rear vehicle starts 18–24 m behind in the target lane and accelerates
as traffic permits. Actual gaps and closing speeds govern the ego's response.
The ego continues in its lane, checks for two continuous seconds of clearance,
then merges and keeps checking traffic. A route event counts as complete only
after an observed yield, pass and subsequent merge. Routes without a suitable
lane change or sufficient room can finish without this event.
Use `--no-random-events` to disable the extra route traffic and pedestrian.
