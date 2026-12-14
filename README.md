# 🚗 CARLA-ROS2-DataAcquisition

A self-driving car stack on **CARLA 0.9.16** + **ROS 2 Jazzy**: waypoint navigation with
collision avoidance (AEB), goal selection from RViz, keyboard manual control, NPC traffic,
and a **YOLOPX dataset recorder** (images + detection / drivable-area / lane-line annotations).

Originally based on [asujaykk/Self-Driving-Car-CARLA-ROS2](https://github.com/asujaykk/Self-Driving-Car-CARLA-ROS2),
migrated from CARLA 0.9.15 to 0.9.16 with the ROS bridge switched to the
[ika-rwth-aachen fork](https://github.com/ika-rwth-aachen/carla-ros-bridge).

## RViz에서 경로를 고르는 센서 기반 자율주행

출발지와 목적지를 RViz에서 정하면 자차가 연결된 차로를 따라 주행하고 목적지에서 정차합니다. 출발 전에 지도에서 경로, 회전 방향, 차로 연결을 결정합니다. 주행 중에는 자차 GNSS와 IMU로 위치와 방향을 추정하고, 전방 RGB와 차체에 장착한 깊이 카메라로 신호와 장애물을 관측합니다. NPC의 정답 좌표·속도나 신호 시간표는 이 RViz 주행기의 인지 입력에 들어가지 않습니다. CARLA는 센서 영상 생성, 주변 교통 구성, 차량 제어 명령 실행과 결과 측정을 담당합니다.

| 상황 | 자차의 동작 |
|---|---|
| 직진과 신호 대기 | 일반 주행 목표 속도는 최대 25km/h입니다. 전방 RGB에서 신호와 흰 정지선을 찾고, 빨간불에 정지선이나 앞차 앞에서 멈춥니다. 초록불에도 앞차가 서 있으면 기다리고, 간격이 열리면 출발합니다. |
| 좌회전 | 경로의 좌회전 진입 차로를 따라 방향지시등을 켭니다. 보호 좌회전에서는 RGB 영상의 좌회전 화살표를 확인합니다. 빨간 원형등과 좌회전 화살표가 동시에 켜져도 화살표를 판독하며, 회전 경로에 장애물이 남으면 제동합니다. |
| 우회전 | 우측 차로에서 미리 우깜을 켭니다. 왼쪽에서 진출 차로로 합류할 수 있으면 회전 중에도 왼쪽 깊이 영상으로 접근 차량을 확인합니다. 본선에서 유일한 진입로를 따라 지선으로 빠지는 삼거리에서는 약 12km/h를 목표로 회전하면서 왼쪽 가장자리와 실제 회전 경로를 살핍니다. 시야가 가려지거나 물체가 들어오면 기다립니다. |
| 좌우 차선변경 | 경로에 필요한 차선변경을 준비하며 목표 차로 앞뒤의 여유 거리와 거리 변화를 측정합니다. 뒤차가 빠르게 접근하면 현재 차로를 유지합니다. 합류 도중 위험해지면 차체가 경계선을 완전히 벗어나기 전에 원래 차로의 여유도 확인해 복귀하고, 간격이 생기면 다시 시도합니다. |
| 보행자와 등화 | 깊이 영상에서 보행자 크기의 물체가 차도 쪽으로 접근하거나 주행 경로에 들어오는지 추적합니다. 급박하면 제동하고 주행 중 긴급제동에는 비상등을 켭니다. 이미 멈춘 상태에서 보행자가 지나가면 정지를 유지합니다. 브레이크등과 방향지시등은 함께 작동합니다. |
| 주변 교통과 도착 | 경로에 맞는 장소에 배경 차량, 횡단 보행자, 차선변경 시 접근하는 뒤차, 합류로의 교차 차량을 배치합니다. 등장 가능한 상황은 선택한 경로의 구조와 길이에 따라 달라집니다. 도착하면 브레이크를 유지하고 목표점 오차·속도·접촉 횟수를 출력합니다. |

### 다른 컴퓨터에서 같은 주행 모드 실행하기

검증 환경은 **Ubuntu 24.04 x86-64, ROS 2 Jazzy, Python 3.12, CARLA 0.9.16, Town05_Opt**입니다. 아래 Ubuntu 설치 절차로 ROS와 시뮬레이터를 준비한 뒤 두 터미널을 사용하세요. 첫 터미널의 CARLA와 ROS 프로세스는 주행 동안 열어 둡니다.

```bash
git clone https://github.com/76dot1/CARLA-ROS2-DataAcquisition.git
cd CARLA-ROS2-DataAcquisition
bash tools/setup.sh
bash tools/start_lane_course.sh
```

첫 터미널에 `All objects spawned`가 뜨면 두 번째 터미널에서 같은 저장소 디렉터리로 이동합니다.

```bash
source tools/env.sh
python3 tools/drive_to.py
```

RViz에서 **2D Pose Estimate**로 출발 차로를 누르고 진행 방향으로 드래그합니다. **2D Goal Pose**로 도착 차로와 방향을 같은 방식으로 정합니다. 빨간 경로가 표시되면 주행이 시작됩니다. 도착 여부는 터미널의 `RVIZ ARRIVED`에서 확인합니다. 이 모드는 영상을 녹화하지 않습니다.

최근 Town05 삼거리 검증에서는 같은 99개 경로점에서 진입 전 우깜 점등, 빈 우회전 구간 약 12km/h 통과, 이후 보행자 제동과 재출발을 확인했습니다. 이 주행의 최종 목표점 오차는 0.23m, 속도는 0.00km/h, 접촉은 0회였습니다. 다른 장비나 다른 경로에서 재검증할 때도 이 값들을 주행별로 비교할 수 있습니다.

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
The junction environment runs the lamps. It sends the through color to native
CARLA actors for background traffic and renders horizontal heads in the world.
The ego reads the original `rgb_front` camera frames directly. The ROS bridge
publishes the same exposures on `/carla/hero/rgb_front/image`. The detector searches the image for a horizontal four-lamp housing above
the forward driving corridor, using its outline, apparent size and position
relative to the camera axis and horizon. It decodes the four slots only when
a single candidate fits. It does not receive world coordinates or camera pose.
Map topology identifies the upcoming regulated approach. Ego braking ranges
the nearest continuous white transverse stripe in front RGB using the level
2 m camera calibration. It confirms the stripe across exposures and uses ego
odometry to track it once it passes below the hood. Without a usable line
estimate the restrictive signal holds the brake. For through traffic, amber
requests a stop while the front bumper is at or before the near edge of the
paint. Once the bumper crosses that edge, the ego clears that approach even
if the light turns amber or red. Obstacle braking remains active. The ego controller loads
approach geometry without surveying the map's painted stop lines. At the two
Town05 approaches with a zebra crossing and no continuous stop bar, the
intersection environment renders a white bar across the incoming lanes.
Their installation coordinates stay in the environment process.
An unreadable or stale image withholds permission at the stop line. A green
through lamp or left arrow requires confirmation in two distinct exposures.
Normal acceleration and braking ramp with the simulator clock, so the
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

To review signals in this RViz window, zoom in on a junction. Cyan dots
show the signal heads from the chase view when that camera is available.
Choose **Publish Point** and click a dot or a nearby green lane. A pink
pin marks the clicked location. The map label and driver terminal show the
map name and CARLA X/Y in metres, already converted from RViz coordinates.
Each click replaces the previous pin. To report a signal issue, send the
label and the direction you approached from. Picking a point leaves the
route and vehicle controls alone.

Junctions with no legal left turn from any entrance operate without signals.
The scenery uses the map to place an inverted yield triangle and a blue
supplemental plate facing each unsigned approach. During an RViz drive, the
car identifies this sign in successive front RGB frames. To go straight it
checks its front and both side depth views throughout the crossing. A visible
signal takes precedence on approach, and the car keeps waiting if that head
is later obscured. On right turns the left depth cameras monitor the joining
lane. If they repeatedly observe a continuous stationary barrier across its
extension, they check the visible space up to the barrier and keep watching
for approaching traffic and pedestrians as the car turns. Run
`python3 tools/demo_unsigned_turns.py` with the lane-course stack to see
each available unsignalized turn followed by a protected left where available.
To watch cross traffic at both unsigned merges, run
`python3 tools/demo_right_turn_stream.py --all-sites`. Each approach gets
one to four cars, with a fresh interval of 3.5–9.5 simulation seconds between
spawns. Each NPC follows the through lane and brakes downstream. The demo
checks the ego and each NPC for contact.

The red line shows the active path. Choose a new goal during a drive to
reroute from the vehicle's current position, or after arrival to drive again.
To change the starting point as well, use **2D Pose Estimate** first. The
vehicle pauses until you select a reachable goal and then starts from the
chosen lane. To drive from the current vehicle position to CARLA coordinates
in metres, use `python3 tools/drive_to.py X Y --z Z`. Run one route publisher at a time.
This mode uses the map topology and current traffic. On a planned right turn,
the ego can pass its approach light on red when the turn path is clear.
It yields to vehicles and pedestrians whose projected motion crosses that path.
On a protected left, the forward RGB camera must see the green arrow. A pair
of front-left cameras captures synchronized semantic labels and depth. The
controller projects those pixels onto the planned curve using ego odometry and
waits if a vehicle or pedestrian occupies or approaches the swept path, or if
the camera cannot confirm visibility. Entry requires the arrow and two simulated
seconds of clear observations. The camera keeps checking during the turn.
With the lane-course stack running and the interactive route publisher closed,
`python3 tools/demo_protected_left.py` demonstrates a remaining vehicle and
a crossing pedestrian in successive runs without recording images.
The front and chase cameras see the same signal in the world. The horizontal
slots are red, amber, left arrow and through green, in that order.
With the interactive route publisher closed, run
`python3 tools/check_rgb_signals.py straight --site virtual` or
`python3 tools/check_rgb_signals.py left --site native` (add `--show` for live front RGB detection) to verify a full stop,
permitted entry and the correct exit against the raw RGB stream in Town05_Opt.
Add `--measure-paint` to measure the bumper-to-paint gap independently with
a downward RGB camera during the test. The measurement is never sent to the driver.

With the lane-course stack, **LEFT CROSS TRAFFIC** in the right margin of the
driving window shows an unmirrored view from the front-left corner of the car.
The RGB camera looks 74° left and updates every 0.2 seconds of simulation time.
The right-turn controller still uses its depth cameras to decide when to yield.

On junction approaches, white pavement arrows and separate overhead lane-use signs
show the exits connected to each incoming lane. Both use the same connector
headings. The junction environment draws nearby markings in the CARLA world, so they
appear in RGB camera images, including the chase view.

RViz displays the selected route through to the goal. While the ego checks a gap,
the local controller follows the current lane and reserves room to merge before
the junction. Once the vehicle changes lanes it rejoins the selected route.

The RViz driver freezes the selected directed path before departure. Onboard GNSS
and compass measurements locate the ego on that path. The forward RGB camera
reads the traffic signal and painted stop line. Depth cameras measure occupied
space in the driving corridor. A crossing pedestrian triggers braking when it
enters that corridor. Both indicators can illuminate for up to three simulated
seconds during emergency braking and clear when propulsion resumes.

Before and during a right turn, the driver checks the left-side depth views
for approaching traffic. During a lane change it measures front and rear
bumper clearance in the destination lane and estimates closing speed from
successive depth exposures. Before the car clears the divider, a closing rear
vehicle can cancel the merge. The driver checks the space in the original lane
before steering back. Once the whole car is in the destination lane, it stays
there. If the following junction needs another lane change, the driver first
finishes the turn and clears the exit. At the selected destination it holds the brake.
The terminal reports the camera decisions, arrival distance and measured speed.

To repeat the clearance trials, start the Town05 lane-course stack and run
`python3 tools/drive_to.py --no-random-events` after sourcing `tools/env.sh`.
From another sourced terminal run `python3 tools/check_camera_clearance.py`.
Use `python3 tools/check_pedestrian_course.py` for a single drive with
parallel sidewalk walking, an approaching pedestrian and a sudden crossing.

The trials select RViz starts and goals, add temporary obstacles, monitor
contacts and remove their actors afterward. To run a subset, supply case
names such as `center boxed walker`. Normal RViz driving uses
`python3 tools/drive_to.py` with route traffic enabled.

The RViz scene keeps up to two background vehicles near the route. A legal
lane-change approach with sufficient room can receive an accelerating rear
vehicle. A right turn that merges with a connected through lane can receive
cross traffic. A pedestrian crossing is placed on suitable pavement clear
of planned turns and lane changes. The simulator stages the actors and
independently checks the result. The ego controller receives the preplanned
path and onboard sensor observations. It treats an obstructed view as a
reason to wait at the merge.

Use `--no-random-events` to disable the extra route traffic and pedestrian.
