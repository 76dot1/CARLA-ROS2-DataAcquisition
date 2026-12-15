# Sketch Town 실행 가이드

작전차량중대(G)에서 출발해 두 이글루에서 각각 한 번 승하차하고 G로 돌아오는 CARLA 시뮬레이션입니다. 먼저 **스테이션 알파 2 → 델타 3**을 실행하면 북단과 남단을 모두 확인할 수 있습니다.

## 1. 최초 준비

실습 환경은 Ubuntu 24.04 x86-64, Python 3.12, Linux용 CARLA 0.9.16입니다. 그래픽 드라이버와 창을 띄울 수 있는 데스크톱 환경이 필요합니다. CARLA 서버와 ROS 배포판은 저장소에 포함되지 않습니다. [CARLA 0.9.16](https://github.com/carla-simulator/carla/releases/tag/0.9.16)을 풀고 아래 경로를 실제 설치 위치에 맞추세요.

```bash
git clone https://github.com/thk0631/Programming-Project.git
cd Programming-Project/CARLA-ROS2-DataAcquisition
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

가상환경 생성이 안 되면 Ubuntu의 `python3-venv` 패키지를 설치하세요. 아래 독립 시연에는 ROS가 필요 없습니다. 이미 실습실에서 `bash tools/setup.sh`로 설치했다면 가상환경 대신 `source tools/env.sh`를 사용할 수 있습니다.

## 2. 첫 번째 터미널에서 서버 시작

```bash
export CARLA_ROOT="$HOME/carla_project/CARLA_0.9.16"
"$CARLA_ROOT/CarlaUE4.sh" -RenderOffScreen -quality-level=Low -nosound -ResX=640 -ResY=360
```

서버는 화면 없이 실행됩니다. 첫 터미널을 유지하고 서버가 준비되면 다음 단계로 넘어가세요. 같은 포트에서 ROS 실행 스크립트나 다른 CARLA 서버를 동시에 실행하지 마세요.

## 3. 두 번째 터미널에서 지도와 차량 실행

복제한 상위 디렉터리에서 시작합니다. **`--reset`은 localhost 2000번 서버의 현재 월드와 차량을 모두 교체**합니다. 다른 시연이 끝난 전용 서버에서만 실행하세요.

```bash
cd Programming-Project/CARLA-ROS2-DataAcquisition
source .venv/bin/activate
export PYTHONPATH="$PWD/src/collision_avoidance_system${PYTHONPATH:+:$PYTHONPATH}"
python3 tools/load_sketch_town.py --reset
python3 tools/preview_alpha_visit.py --mode station --alpha2-delta3 --seed 2655757914
```

`Loaded sketch_town_wide.xodr`가 출력되면 지도 준비가 끝납니다. 차량 창에서 주행을 보고 터미널에서 속도와 `Hazards True/False`를 확인하세요. 승하차 시 유턴 중 한 번 약 3초 정차하며 비상등이 켜집니다. 승하차는 정차 시간으로 표현합니다. 녹화는 하지 않습니다.

## 4. 다른 시연 선택

같은 두 번째 터미널에서 한 번에 한 명령만 실행하세요. ESC로 종료하고 이전 도형이 남으면 지도를 다시 불러오세요.

| 확인할 내용 | 명령 |
|---|---|
| 스테이션 알파 1 → 알파 2 | `python3 tools/preview_alpha_visit.py --mode station --second 2` |
| 랜딩 알파 1 → 알파 4 | `python3 tools/preview_alpha_visit.py --mode landing --second 4` |
| 랜딩 알파 2 → 델타 3 | `python3 tools/preview_alpha_visit.py --mode landing --alpha2-delta3` |
| 전체 지도와 명칭 | `python3 tools/preview_sketch_grass.py --overview` |
| 이글루 배치 | `python3 tools/preview_sketch_grass.py --hangars` |
| 부대입구에서 중대 방향 신호 | `python3 tools/preview_road_drive.py --start H_gate --repeat` |
| 중대 건물과 출발 구간 | `python3 tools/preview_g.py` |
| 도로 폭과 공터 | `python3 tools/preview_road_widths.py` 또는 `python3 tools/preview_f_lots.py` |
| 이동 모형 주차 및 측면 여유 | `python3 tools/preview_sketch_taxi.py --park-f` 또는 `python3 tools/preview_sketch_taxi.py --clearance` |

**스테이션**에서는 방문 대상 모형이 출구를 향해 이글루 안에 대기하고 다른 모형은 출발 방향으로만 움직입니다. **랜딩**에서는 모형이 이글루 입구 앞에 도착해 정차하면 차량이 방문합니다. `--seed`를 생략하면 매번 다른 난수로 일정을 만듭니다. `--second 2`와 `--second 4`는 알파 1 이후 목적지를 선택합니다. `--alpha2-delta3`와 동시에 사용할 수 없습니다. 현재 세 경로를 지원하며 RViz에서 임의의 경유지를 지정하는 기능은 이 시연에 포함되지 않습니다.

## 5. 돌발상황 시연 옵션

`preview_alpha_visit.py`에 아래 옵션을 붙이면 켜집니다. 옵션을 빼면 기존 시연과 똑같이 동작합니다.

| 옵션 | 동작 |
|---|---|
| `--click` | 시연 창 오른쪽 위 미니맵의 도로를 누르면 그 자리에 돌발상황을 만듭니다. 왼쪽 클릭은 도로를 가로지르는 전투기, 오른쪽 클릭은 반대 차로에서 마주 오는 전투기, 가운데 클릭은 길을 건너는 보행자입니다(보행자는 `--lidar` 필요). 자차가 가까이 오면 움직이기 시작합니다. |
| `--lidar` | 64채널 LiDAR를 답니다. 경로 통로 안 장애물까지의 거리로 감속·정지하고, 1.5초 뒤 위치를 예측해 끼어드는 물체를 미리 기다립니다. 물체 종류는 색이 아닌 크기와 높이로만 나눕니다(JET/CAR/PERSON). 마주 오는 전투기는 오른쪽 갓길로 4m 붙어 비상등을 켜고 정차한 뒤, 지나가면 원래 차로로 복귀합니다. 창 왼쪽 아래에 LiDAR 평면도와 판단을 표시합니다. |
| `--scenario` | 클릭 없이 돌발상황을 자동 배치합니다(`--lidar` 자동 포함). 전투기는 배경 교통과 같은 유도로(허브 중앙선 x=203, y=-21 유도로)로만 움직입니다. `--alpha-tour`에서는 알파 4로 북상할 때 허브를 내려오는 전투기, 알파 4에서 귀환할 때 유도로로 들어와 허브를 올라오는 전투기를 만나 갓길로 비켜 정차합니다. 귀환 도로에서는 보행자가 도로 폭 전체를 건넙니다. |
| `--alpha-tour` | 알파 1 → 알파 2 → 알파 4를 차례로 방문합니다. 알파 2에서 알파 4로 가는 허브 도로(차로 폭 10.5m, 갓길 6m)는 갓길 정차가 가능한 구간이라 `--scenario`의 마주 오는 전투기가 여기에 배치됩니다. |
| `--night` | 밤 조명과 전조등을 켭니다. 카메라 색 판단이 약해지므로 `--lidar`와 함께 쓰세요. |
| `--encounters` | 공용 교차로에서 전투기 통과 시간을 미리 피해 기다리지 않습니다. 배경 전투기와 마주칠 수 있습니다. |

```bash
python3 tools/preview_alpha_visit.py --mode station --alpha2-delta3 --seed 2655757914 --click --lidar
# 클릭 없이 자동 시연
python3 tools/preview_alpha_visit.py --mode station --alpha2-delta3 --seed 2655757914 --scenario
```

그려진 전투기는 충돌 형상이 없어 CARLA LiDAR 광선이 통과합니다. 그래서 `--lidar`를 켜면 그림에 맞춘 상자 24개(동체·조종석·날개·꼬리날개·수직꼬리·바퀴)로 전투기 형상을 정의하고, 같은 64채널 광선 배치로 이 형상과의 교차점을 계산해 실제 LiDAR 점에 더합니다. 전투기 뒤에 가려지는 실제 점은 지웁니다. 화면에는 추가 물체가 나타나지 않습니다. 인지 코드는 라벨 없는 점만 받으며, 판단에는 자차 GNSS·IMU와 LiDAR 점만 씁니다. 전투기의 정답 위치는 그리기, 광선 계산, 돌발상황 배치, 접촉 검사에만 씁니다.

## 지도와 구현 범위

- [현재 지도](maps/sketch_town_wide.xodr)와 [초기 지도](maps/sketch_town.xodr)를 구분합니다. A는 위에서부터 델타 1~4, F 주변은 알파 1~4입니다. G는 작전차량중대, H는 부대입구입니다.
- 차량은 델타로 갈 때 북단(B)이나 남단(I)을 이용합니다. 중앙 전용 구간 C·D는 차량 경로망에서 제외합니다. E는 알파 쪽 연결부입니다.
- 지도 파일은 도로 형상을 담습니다. 이글루, 건물, 간판, 신호등, 노면 표시와 잔디 질감은 Python 시연 코드와 저장소의 PNG를 함께 사용합니다. 잔디 질감은 화면 처리로 생성합니다.
- 차량은 사전 경로와 일정·도착 이벤트를 사용하며 GNSS·IMU로 경로를 따라가고 전방 RGB로 통행을 확인합니다. 이동 모형은 CARLA의 물리 차량이 아닌 그리기 객체입니다. 모형과의 겹침은 별도 기하 검사로 평가하므로 CARLA 충돌 센서만으로 판정할 수 없습니다.
- 서버 연결이 실패하면 첫 터미널의 서버 상태와 포트 2000을 확인하세요. 모듈을 찾지 못하면 두 번째 터미널에서 가상환경과 PYTHONPATH 설정을 다시 실행하세요. 종료 시 시연 창을 먼저 닫고 서버 터미널에서 Ctrl+C를 누르세요.

기존 Town05 RViz 주행은 [별도 실행 절차](README.md#실습실에서-실행하기)를 따르세요.
