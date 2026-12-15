# M3-B3B1 — RF-DETR Nano isolated installation / offline inference benchmark

**RF-DETR Nano offline inference benchmark PASS.**
**CARLA vehicle detection accuracy NOT_VERIFIED.**

측정일: 2026-09-22, benchmark process 23:59:15.390080–23:59:32.308664 KST. 문서·보존 검사 마감은 2026-09-23 KST다. 이번 actual CARLA/API/actor/new scene/Behavior/Notion 실행은 0회다. M2 COMPLETE, mild curve actual 1회 PASS, B2B raw actual PASS, B2D offline PASS는 유지한다.

## 1. 승인 범위 / checkpoint / 변경

B3B0 후보 선택 Markdown 4개만 선별하여 `9e939361c2600a5ec62b5c5f68dcb450ed61ebf1` (`Select RF-DETR Nano as primary detector candidate`) commit/push했고 당시 실제 remote main 일치를 확인했다. 포함: NEXT_ACTIONS.md, docs/DECISIONS.md, docs/DEVELOPMENT_LOG.md, docs/M3_B3B0_DETECTOR_SELECTION_2026-09-22.md.

이번 B3B1은 미commit/미push·staged 0. 새 코드:
- [m3_rfdetr.py](../src/autonomy/m3_rfdetr.py): optional predictor의 output 배열 → B3A RawDetection, ML import 없는 경계.
- [test_m3_rfdetr.py](../tests/test_m3_rfdetr.py): dependency-free 22 tests.
- [benchmark_m3_rfdetr.py](../scripts/benchmark_m3_rfdetr.py): 별도 WSL 환경에서만 실행하는 명시적 offline integration/benchmark.

기존 source/config/script/test 114개 hash 불변. Localization/Controller/Route/Behavior/기존 B3A 검증과 sensor 계약 변경 없음. 기존 unrelated modified 1개·untracked 52개, 총53개 hash 불변. B2B 최초 BLOCKED16개, diagnostic BLOCKED16개, actual 성공42개 hash 불변. 대용량 weight/venv/raw 결과는 Git에 넣지 않는다.

## 2. 설치 / 라이선스 / provenance

| 항목 | 실제 값 |
|---|---|
| OS / Python | WSL Ubuntu 22.04.5 / Python 3.10.12 |
| 전용 venv | `/home/taeho/.venvs/m3-perception-rfdetr` |
| 기존 runtime | `/home/taeho/.venvs/carla-project`, 설치 전후 `pip freeze --all` 동일 |
| RF-DETR | `rfdetr==1.10.1`, selected Nano only |
| torch / torchvision | `2.10.0+cu128 / 0.25.0+cu128` |
| CUDA runtime / cuDNN | PyTorch bundled CUDA 12.8 / cuDNN 9.10.2 |
| transformers / supervision | `5.17.0 / 0.30.5` |
| GPU | RTX 4060 Ti, 8GB급, CUDA device `cuda:0` |
| driver | 591.86; nvidia-smi의 CUDA 13.1은 driver 지원 표기이며 실행 runtime 12.8과 다름 |
| installed code license | wheel metadata Apache License 2.0 및 LICENSE hash 보존 |
| pretrained Nano weights | 공식 detection Nano Apache-2.0 범위; Plus/XL/2XL 제외 |

공식 [PyPI 1.10.1 metadata](https://pypi.org/pypi/rfdetr/1.10.1/json)의 요구사항: Python >=3.10, torch >=2.2, torchvision >=0.17, transformers >=5.1,<6, pydantic >=2,<3, supervision >=0.29, pyDeprecate >=0.9,<0.10. 실제 설치는 상기 exact version으로 resolve 후 고정했다. CUDA wheel 조합은 [PyTorch 공식 이전 버전 안내](https://pytorch.org/get-started/previous-versions/)를 확인했다.

[공식 repository의 license 구분](https://github.com/roboflow/rf-detr/blob/e3fc28795f2a4303069c6b72e80431e5ed716030/README.md)과 [LICENSE](https://github.com/roboflow/rf-detr/blob/e3fc28795f2a4303069c6b72e80431e5ed716030/LICENSE), [공식 inference API](https://rfdetr.roboflow.com/latest/learn/run/detection/)를 확인했다. GitHub 조사 ref와 설치 wheel을 동일 hash라고 가정하지 않는다. 실제 실행된 wheel version/download hash 및 설치 source file SHA256은 `pip-installed.json`, `environment-after.json`으로 별도 보존한다.

Training extras(lightning/PEFT 등), TensorRT, ONNX, fallback model 설치 없음. 패키지명/버전 전체는 결과 폴더의 `inference-freeze.txt`, `requirements-resolved.txt`; `pip check` PASS. 시스템 Python/기존 project venv 변경 없음.

### Nano weight 단 하나

- filename: `rf-detr-nano.pth`
- [공식 다운로드](https://storage.googleapis.com/rfdetr/nano_coco/checkpoint_best_regular.pth)
- 저장: `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`
- bytes: **366,287,238** (약349.319 MiB)
- SHA256: `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`
- 공식 MD5: `fb6504cce7fbdc783f7a46991f07639f`, 실제 일치.
- 정확한 URL/Content-Length/MD5로 범위를 고정하고 payload SHA256까지 기록. inference에서는 명시적 weight path, HF offline 설정, socket.connect audit 차단으로 추가 다운로드 방지.
- Nano model 실제 parameter count 30,467,298(공식 반올림30.5M). parameter FP32 크기와 checkpoint 파일 크기는 동일하지 않다.

## 3. 입력과 B3A 연결

기존 `m3b2b-20260922-front-empty-geometry-03`의 BGRA **22장 전체**를 원 inventory 순서로 고정했다. frame13470/13471 및13520–13539; 원본 81,100,800 bytes, 각 file size/SHA256/measurement frame/time 확인.

`BGRA 1280×720 → B3A 별도 immutable RGB buffer → RF-DETR predict → B3A RawDetection → 기존 validation → VehicleCandidate`.

- Predictor에는 uint8 RGB 1280×720 HWC를 전달한다. wrapper 내부 resize/normalization을 재구현하지 않았다.
- 실제 forward hook: **[1,3,384,384], CUDA:0, float32, inference_mode=True**.
- 실제 postprocess target_sizes: **[[720,1280]]**. RF-DETR이 이미 원영상 좌표로 복원하므로 adapter는 추가 scale/letterbox/clipping/NMS를 하지 않는다.
- bbox는 B3A의 원영상 반열림 [x1,x2)×[y1,y2), finite/positive area/in-bounds 검증 그대로. malformed 하나라도 있으면 전체 FAILURE, zero candidate와 구분한다.
- 실제 sparse COCO ID: **3=car / 4=motorcycle / 6=bus / 8=truck** → VEHICLE. person/bicycle 등은 raw로 기록하고 차량 후보에서 제외한다.
- Camera의 원 SENSOR frame/time/config/image reference 보존, detection 결과는 DERIVED. 추론 monotonic duration을 sensor timestamp로 사용하지 않는다.
- **collection threshold=0.05**, production confidence threshold **NOT_DEFINED**. 후처리된 wrapper 출력이 여기서의 raw detections이며 모든 network logits를 뜻하지 않는다.
- 모델/장면 선택 후 좋아 보이는 frame만 재선택하지 않았다. mock tests는 실제 패키지나 weight 없이도 실행된다.

## 4. CUDA load / latency

CPU model instantiate+weight load **2.211981s**, 명시적 CUDA 이동·동기화 **0.198819s**, 합계 **2.410800s**. RF-DETR 1.10.1의 생성 직후 parameter는 CPU이며 CUDA로 옮긴 뒤 모든 parameter device를 확인했다. eval mode, FP32 tensor, 라이브러리 기본 float32 matmul precision `high`; FP16/TensorRT/compile 최적화는 하지 않았다.

최초 end-to-end inference **1517.785ms**, backend **1514.245ms**. 이후 명시적 warm-up10회, 같은 이미지50회, 22장×2pass=44회. 총 model calls105회, inference exception0.

단위 ms; 모든 timing은 perf_counter와 CUDA synchronize 경계다.

| 구간 / 포함 범위 | N | mean | P50 | P95 | max |
|---|---:|---:|---:|---:|---:|
| warm-up / 전체 | 10 |16.234|16.413|18.508|18.807|
| warm-up / backend |10|13.362|13.309|15.793|16.064|
| 같은 frame 반복 / 전체 |50|18.439|16.044|36.986|51.594|
| 같은 frame 반복 / backend |50|15.706|13.277|34.299|48.842|
| 22장×2 / 전체 |44|24.200|17.082|50.042|58.044|
| 22장×2 / backend |44|21.122|13.887|47.329|54.644|

전체는 BGRA→RGB 및 B3A validation을 포함한다. backend는 RGB NumPy 입력 준비, wrapper preprocessing/model/postprocess/array변환을 포함한다. 기존 파일은 미리 읽어두었으며 disk IO, CARLA callbacks, 결과 JSON/PNG 저장 시간은 이 수치에 포함하지 않는다. 첫22장 overlay/JSON 저장은 timed call 밖에서 수행했다. 동일 OS의 짧은 표본이고 serialization/GUI/background 작업이 일부 jitter에 영향을 줄 수 있으나 원인을 수치만으로 단정하지 않는다.

## 5. GPU memory

| 측정 | allocated MiB | reserved MiB |
|---|---:|---:|
| 모델 전, CUDA init 이후 |0|0|
| model load+CUDA 이동 후 |117.050|134|
| inference peak |160.441|186|

nvidia-smi 전체 GPU 사용량: 설치 전917MiB, model 전925MiB, model 후1177MiB, inference 후1259MiB /8188MiB. PyTorch allocator와 드라이버 전체 사용량은 서로 다른 범위다. 데스크톱/WSL GPU 상태를 포함한 전체값에서 detector만의 총 VRAM을 단정하지 않는다. **CARLA+detector 동시 VRAM/latency=NOT_VERIFIED**.

## 6. 저장 empty-road 결과 / 시각 증거

22/22 decode, CUDA inference, B3A conversion, source identity 유지 PASS. 첫22장 기준 wrapper raw detections2,517 / VEHICLE candidates253 / nonvehicle reject2,264. 각 영상의 차량 후보3–28개, 차량 confidence 범위0.050054–0.262711. 253개는 frame별 후보 합계이며 서로 다른 실제 차량 수가 아니다.

대표 frame13470/13520/13539 overlay를 직접 확인했다. 나무·배경을 car/truck/bus 등으로 표시한 명백한 오탐 사례가 있으며, 전체253개를 사람이 독립 라벨링한 FP 개수라고 주장하지 않는다. 가장 높은 차량 후보는 frame13470, car ID3, confidence0.262711, bbox [106.0274,352.2264,176.6595,367.4120]이다.

- 전체 raw/candidate/confidence: 로컬 결과의 `detections/<frame>.json`.
- 색상: 빨강=차량 class, 노랑=nonvehicle.
- [대표 frame13470](../results/m3/m3b3b1-rfdetr-20260922/overlays/13470.png)
- [후보가 가장 많은 frame13520](../results/m3/m3b3b1-rfdetr-20260922/overlays/13520.png)
- [마지막 frame13539](../results/m3/m3b3b1-rfdetr-20260922/overlays/13539.png)

위 results 링크는 로컬 evidence이며 Git에는 binary/raw 전체를 추가하지 않았다. 낮은 수집 threshold의 출력으로 production confidence를 역으로 정하지 않는다. positive lead-car가 없는 이 자료에서는 recall/lead accuracy를 평가할 수 없다.

## 7. 오류 / 경고 / 최초 기록 보존

- 준비 script 최초 exit1: 임시200MB 상한보다 공식 Nano checkpoint366,287,238bytes가 컸다. 당시 HEAD metadata까지만 읽었고 payload/model0. parameter 크기 추정과 실제 checkpoint 크기 차이를 확인해 동일 공식Nano의 정확한 size/MD5 bound로 정정했다. `plan.json`의 최초 추정 및 `weight-plan-correction.json`을 함께 보존한다. 추가 모델은0.
- 설치/모델 load/inference/코어 테스트 실패0. pip check exit0, benchmark exit0.
- 환경 보존 보조 검사 최초 exit1: before는 `pip freeze --all`, after는 기본 `freeze`여서 pip/setuptools가 after에서 빠졌다. 기존 환경 변경이 아니었다. 원 script/after 출력 보존 후 별도 `check_environment_after_all.py`로 동일 옵션 재조회하여 불변 PASS. expectation을 느슨하게 하지 않았다.
- RF-DETR 경고: Nano positional encoding/patch16이 DINOv2 기본patch14와 달라 별도 backbone weights를 받지 않는다는 안내. 전체Nano checkpoint는 검증 후 로딩됨.
- supervision: OpenCV 미설치로 NumPy fallback 사용 경고. 이번 output container/검증은 PASS; 성능 수치는 이 설치 조건에 해당한다. OpenCV 추가설치 안 함.
- unoptimized eager inference 경고. 권장 FP16 등의 추가 최적화/다른 모델은 이번에 실행하지 않았다.
- 제한된 권한에서 Windows process CIM 조회 한 번이 access denied였고, read-only Get-Process로 CARLA/ScenarioRunner 없음 확인. CARLA 연결은 하지 않았다.
- 일부 문서 확인 tool 출력은 JSON 길이/escaping으로 재조회했다. 프로젝트 또는 inference FAIL로 집계하지 않는다.

## 8. 오프라인 회귀 / 보존

| 검증 | collected / executed | 결과 |
|---|---:|---|
| 신규 RF-DETR adapter |22 /22|PASS|
| B3A/B2D/B2*/M3-A 및 관련 sensor/capture |424 /424|PASS|
| Windows Python3.12.14 전체 |770 /770,5.837s|PASS exit0|
| WSL 기존 project Python3.10.12 전체 |770 /770,41.437s|PASS exit0|
| 실제 inference venv / 저장RGB |22 unique /105 calls|PASS exit0|

신규22개는 원좌표/원stamp, RGB순서, 차량4종/nonvehicle, emptySUCCESS, mapping/array길이, NaN/Inf/범위/면적/score/class invalid, partial batch withholding, exception/timeout, 의존성 경계를 확인한다. 기존 테스트 기대값 수정 없음. 전체 core 회귀는 RF-DETR가 없는 Windows 및 기존 WSL project 환경에서 수행했다. benchmark script의 실제 패키지 실행은 별도 통합검증이다.

로컬 증거 root: `results/m3/m3b3b1-rfdetr-20260922/`.
- frozen plan / weight correction / weight.json
- install logs, resolved requirements, freeze, pip-check / environment before-after
- benchmark-result.json, model-load.json, timings.json, benchmark.log / exit
- 22 detections JSON /22 overlays, input-manifest
- new/related/windows/wsl test collection/execution logs
- preservation-and-regression.json: source114 / unrelated53 / evidence16+16+42 hash불변.

## 9. 판단과 다음 결정 하나

RF-DETR Nano는 **Primary candidate를 계속 유지할 근거가 생겼다**. 설치·CUDA·interface·latency·memory가 성립했으므로 fallback 설치가 당장 필요하지 않다. 아직 production detector 확정이나 차량 인식 정확도 검증은 아니다.

20Hz50ms는 평균상 여유가 있지만 steady images P95≈50.04ms/max58.04ms이며 최초 추론은1.52s다. CARLA 동시 부하, positive scene, live image transport·freshness·timeout을 측정하지 않았으므로 every-frame20Hz를 보장하지 않는다. 첫 single-lead Shadow에는 **warm-up 완료 후 detector10Hz + latest-frame(최신1장만 대기) 처리 정책**을 검토하는 것이 보수적이다. 10Hz100ms 역시 현재 단독 stored-image에서만 여유가 관측된 것이며 보장값이 아니다. backlog를 쌓아 모든 과거 frame을 늦게 처리하는 방식을 추천하지 않는다.

**다음 결정 하나: single-lead Shadow에 사용할 detector 처리 주기/최신 frame 처리 정책을 승인한다.** 구현·actual scene은 이번에 시작하지 않는다. production confidence는 positive/negative Shadow calibration 이후 결정하며 0.5 등을 지금 채택하지 않는다. Fallback SSDLite는 계속 후보이고 미설치다.
