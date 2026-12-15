# M3-B3B0 — Lightweight pretrained vehicle detector selection

기록일: 2026-09-22 KST. 공식 자료 조사·최종 확인 기준: 이날 23:38 KST. **선정/설계 보고이며 설치·weights 다운로드·inference·CARLA 실행은 하지 않았다.**

**추천 Primary: RF-DETR Nano. Fallback: torchvision SSDLite320 MobileNetV3 Large COCO_V1.** Fallback의 weights 이용조건은 별도 확인이 필요한 조건부 추천이다. 모델 채택과 설치 실행 승인은 구분한다. Actual vehicle detector inference = **NOT_IMPLEMENTED / NOT_RUN**.

## 1. B3A checkpoint와 근거

| 분류 | 포함 파일 | checkpoint |
|---|---|---|
| 코드/테스트 | `src/autonomy/m3_vehicle_detection.py`, `tests/test_m3_vehicle_detection.py` | `107c1c8b071dfb6d909d6f6fa07a23d7df53d902` — Add M3-B3A vehicle detection interface foundation |
| 문서/상태 | `STATUS.md`, `NEXT_ACTIONS.md`, `docs/DECISIONS.md`, `docs/DEVELOPMENT_LOG.md`, `docs/M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md` | `9d4c932a68dd5fda717ce48949de930c3df25de1` — Record M3-B3A offline vehicle detection contract |

두 commit 모두 main push 완료, 실제 remote main과 일치 확인. 기존 unrelated modified1/untracked52 및 raw evidence 제외. 기존 검증기록 `results/m3/m3b3a-offline-20260922/verification.json`과 source hash를 대조했다. 신규55/관련369/Windows748/WSL748 PASS, BGRA22개 input-contract PASS는 **기존 실행 결과**이며 이번에는 테스트를 재실행하지 않았다. 기존 source112개와 unrelated53개 보존도 확인했다.

## 2. 이번에 고정하는 프로젝트 요구사항

| 항목 | 요구 / 경계 |
|---|---|
| 역할 | Front RGB → 2D vehicle candidate만. depth/3D/gap/relative speed/lane/lead 판정/Behavior 생성 금지 |
| 클래스 | car 필수, truck/bus/motorcycle desired. bicycle/pedestrian은 첫 lead 범위 밖 |
| 구현 방식 | pretrained inference. custom training/대량 annotation은 기본 경로에서 제외 |
| 우선순위 | 완성·통합 가능성 → 직접 구현할 preprocessing/좌표/association/시간 정합 설명 가능성 → 시각·정량 결과 |
| 원본 | 1280×720 BGRA immutable, 원측정 sensor identity/frame/timestamp 보존 |
| 출력 | 원본 영상 xyxy 반열림 bbox, class/confidence/provenance. 거리나 GT actor ID 없음 |
| 실패 | 정상 빈 검출과 failure/timeout/미처리 frame 구분; 이전 결과에 새 frame 부착 금지 |
| runtime | RTX4060Ti8GB, Windows11 CARLA, WSL2 Ubuntu22.04/Python3.10 우선 후보; Windows3.12 회귀 환경 유지 |
| rate | Camera20Hz 고정과 detector 처리 주기 분리. canonical rate·latency 허용치 미확정 |
| 평가 | 저장 빈 도로 자료는 입력·FP·지연 확인용. 차량 검출 성능은 이후 positive CARLA Shadow 필요 |
| 배포 | code / weight / dataset 조건을 분리. weights/raw dataset은 Git checkpoint에 넣지 않음 |

## 3. 공식 후보 비교

아래 비용은 공식 공개 지표 또는 설계 추정이다. **이 PC에서 측정한 값은 없다.** COCO mAP는 데이터셋에서의 검출 정확도 지표로 CARLA 성능을 보장하지 않는다.

| 비교 | Ultralytics YOLO26n | torchvision SSDLite320 MobileNetV3 Large | RF-DETR Nano |
|---|---|---|---|
| 구조 | 경량 YOLO detection | MobileNetV3 + SSD 계열 | DINOv2 기반 DETR 계열 |
| 지원 상태 | 현행 공식 모델 목록/문서에 포함 | 현행 공식 builder/COCO weights 제공; detection API Beta | 공식 Nano 제공; stable rfdetr1.10.1 확인, develop 사용 안 함 |
| weights/data | COCO pretrained | COCO_V1 pretrained | COCO pretrained Nano |
| 차량 범위 | car/truck/bus/motorcycle | 동일 | 동일 |
| params | fused 2.4M | 3,440,060 | 30.5M |
| 모델 크기 | FP32 params만 약9.6MB 계산값; 실제 artifact 미확인 | 공식 weights13.4MB | FP32 params만 약122MB 계산값; 실제 artifact 미확인 |
| 기본 입력 | 640 계열 | 320×320 | 384×384 |
| 공식 비용 지표 | 5.5GFLOPs, T4 TensorRT FP16 1.7ms | 0.58GFLOPs | T4 TensorRT FP16 2.3ms; 같은 기준 GFLOPs 미확인 |
| COCO mAP 참고 | 40.9(non-E2E)/40.1(E2E) | 21.3 | 48.4 |
| 예상 부담(추론) | 작은 모델, 도구 많음 | 최소 계산/메모리 후보, 작은 원거리 차량 손실 위험 | 셋 중 params 가장 큼, 작은 입력과 정확도 여유 후보; GPU 공유 시 검증 필요 |
| 설치/통합 추정 | 쉬움, 라이선스 판단 부담 | torch/vision 중심으로 가장 단순 | 중간: transformers/pydantic/supervision 추가 의존 |

근거: [YOLO26 공식 모델 표](https://docs.ultralytics.com/models/yolo26), [SSDLite 모델/weights 표](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html), [RF-DETR 공식 모델 표](https://github.com/roboflow/rf-detr), [RF-DETR stable 배포](https://pypi.org/project/rfdetr/).

TensorRT 수치는 다른 GPU·precision·runtime의 모델 benchmark다. RTX4060Ti PyTorch end-to-end 지연으로 환산하지 않는다. weight 파일크기와 GPU peak memory도 같지 않다. RF-DETR의 Nano는 **해당 family에서의 소형**이며 YOLO/SSDLite보다 작은 모델이라는 뜻이 아니다.

| 인터페이스 / 실행 | YOLO26n | SSDLite320 | RF-DETR Nano |
|---|---|---|---|
| Python3.10/3.12 | package 범위 내, 종속 torch 조합 확인 필요 | 호환 torch/vision pair를 선택하면 범위 내 | 1.10.1에서 >=3.10, 3.10/3.12 classifier 명시 |
| Windows / WSL2 | PyTorch CUDA 경로 후보, 프로젝트 미검증 | PyTorch CUDA 경로 후보, 프로젝트 미검증 | WSL/Linux 우선; Windows 패키지 설치 가능성은 있으나 공식 OS matrix/프로젝트 보장 미확인 |
| RTX4060Ti CUDA | 지원 가능한 torch CUDA wheel/driver 조합 필요 | 동일 | 동일; 실제 8GB 여유 미검증 |
| dependencies | ultralytics + torch/vision 등 | torch + torchvision; ONNX 첫 단계 불필요 | rfdetr + torch/vision + transformers + pydantic + supervision 등 |
| single frame | 가능 | 한 tensor를 담은 list 가능 | 단일 RGB 입력 가능 |
| 출력 | boxes.xyxy / conf / cls | boxes / scores / labels | supervision Detections.xyxy / confidence / class_id |
| resize | 모델 wrapper의 letterbox/rect 설정 기록 | 내부 fixed320 resize/postprocess | 기본 square384 resize/postprocess |
| 좌표 | 공식 wrapper 원영상 좌표 제공; 재역변환 금지 | 원래 image size로 postprocess | orig_sizes로 postprocess |
| export | 공식 ONNX/TensorRT 등 | 모델별 ONNX compatibility 별도 검증 필요 | 공식 ONNX/TensorRT 경로; 첫 설치 extras 제외 |

환경 근거: [Ultralytics package](https://github.com/ultralytics/ultralytics/blob/main/pyproject.toml), [torch/vision 호환표](https://github.com/pytorch/vision), [RF-DETR1.10.1 의존성](https://raw.githubusercontent.com/roboflow/rf-detr/e3fc28795f2a4303069c6b72e80431e5ed716030/pyproject.toml), [PyTorch 공식 설치 선택](https://pytorch.org/get-started/locally/), [NVIDIA WSL CUDA](https://docs.nvidia.com/cuda/wsl-user-guide/index.html).

출력/전처리 근거: [YOLO predict](https://docs.ultralytics.com/modes/predict), [SSDLite builder](https://docs.pytorch.org/vision/stable/_modules/torchvision/models/detection/ssdlite.html), [SSD postprocess](https://docs.pytorch.org/vision/stable/_modules/torchvision/models/detection/ssd.html), [RF-DETR1.10.1 predict L2141~2553](https://github.com/roboflow/rf-detr/blob/e3fc28795f2a4303069c6b72e80431e5ed716030/src/rfdetr/detr.py#L2141), [RF export](https://rfdetr.roboflow.com/latest/learn/export/).

## 4. 라이선스: code / weights / data

| 후보 | Code | 지정 pretrained weights | 공개·재배포 영향 |
|---|---|---|---|
| YOLO26n | AGPL-3.0 또는 Enterprise | 공식 배포정책도 AGPL/Enterprise | Copyleft 의무 검토 필요. 단순 상업금지 라이선스는 아니지만, 수업/private라고 자동 면제되지 않음. repository 공개만으로 모든 의무 충족이라고 단정하지 않음 |
| SSDLite320 | BSD-3-Clause | torchvision이 weights별 별도 조건/훈련데이터 조건 확인 책임을 명시. 이번 지정 artifact의 독립 허가범위 **UNCERTAIN** | 코드 BSD를 weights/data의 자유로운 재배포 허가로 해석하지 않음. fallback 설치 전 확인 gate |
| RF-DETR Nano | Apache-2.0 | 공식 표에서 Nano weights Apache-2.0 | 고지·라이선스 및 해당 NOTICE 조건 유지 후 코드 공유에 비교적 단순. XL/2XL/Plus의 별도 PML 조건과 혼동 금지 |

[Ultralytics 공식 licensing](https://www.ultralytics.com/license), [torchvision code/weights 구분](https://github.com/pytorch/vision#pre-trained-models), [RF-DETR weights별 license 표](https://github.com/roboflow/rf-detr#model-variants), [Apache-2.0 원문](https://raw.githubusercontent.com/roboflow/rf-detr/develop/LICENSE).

세 후보의 COCO pretrained라는 사실은 COCO 이미지·annotation을 같은 code license로 재배포할 수 있다는 뜻이 아니다. COCO 사이트의 이용조건 본문은 이번 조회에서 충분히 확보하지 못했으므로 **data 재배포 범위는 UNCERTAIN**, 다운로드·포함하지 않는다. [COCO 이용조건 진입점](https://cocodataset.org/#termsofuse). RF-DETR weights의 명시적 허가는 그대로 구분하되, 이후 정확한 weight artifact URL/version/hash와 동봉 license를 기록한다. 모델·데이터 원본을 GitHub에 올리는 방식은 추천하지 않는다.

## 5. Primary / fallback 선택 이유

**Primary RF-DETR Nano, rfdetr1.10.1을 설치 검토 기준으로 추천한다.** code/해당 weights의 명시적 permissive 조건, single-image RGB→원영상 bbox API, 현재 공식 유지보수와 COCO 차량 coverage를 함께 고려했다. 높은 mAP만으로 선택하지 않았다. 추후 Radar projection/association은 bbox와 provenance를 받으므로 모델 family와 독립적이며, DETR를 직접 학습했다는 기여 주장은 하지 않는다.

**Fallback SSDLite320 MobileNetV3 Large COCO_V1.** RF의 의존성 해결·메모리·지연 부담이 실제로 커지면 작은 모델과 단순 API가 완성 가능성에 유리하다. weights 사용조건 확인과 positive CARLA 검증을 통과하기 전 자동 대체하지 않는다. YOLO26n은 계산/통합 면에서 좋은 후보지만 향후 팀 코드 공유의 라이선스 의사결정 부담 때문에 이번 primary/fallback에서 제외했다.

비교 축의 판단(프로젝트 추론): integration/debug는 SSDLite가 단순하고 YOLO의 도구가 풍부하다. RF는 추가 의존성을 감수하되 license와 공개 inference 경로의 균형을 택한다. CARLA 적합성은 셋 모두 **미측정**이다. 시각화·confidence·Radar 연결·발표에서 직접 설명할 영역은 세 모델 모두 가능하다.

## 6. 권고 runtime와 입력 전략

첫 실제 backend는 **WSL2 Python3.10의 별도 inference 가상환경**을 추천한다. 기존 CARLA runtime 환경에 torch를 바로 추가하지 않는다. 처음에는 저장 packet으로 offline 연결하고, 추후 live 연결 방식은 별도 결정한다. Windows inference는 CARLA와 가까운 장점이 있지만 WSL collector와 이미지 이동/프로세스 경계를 추가하므로 우선안이 아니다. 두 OS 모두 같은 RTX4060Ti8GB를 공유하므로 VRAM을 별도8GB처럼 계산하면 안 된다.

RF1.10.1의 선언은 torch>=2.2/vision>=0.17, transformers5.x, pydantic2.x, supervision>=0.29 등이다. 이는 하한이지 검증된 최종 lock이 아니다. 승인 후 Windows driver에 맞는 공식 torch/vision/CUDA wheel pair를 먼저 고정한다. 첫 단계 train/ONNX/TensorRT extras·compile·FP16 최적화는 넣지 않는다. Python3.10 ONNX 확장에는 공식 패키지가 onnxruntime<1.24 분기를 둔다. Windows regression 환경에는 모델 import를 강제하지 않는 B3A의 경계를 유지한다.

해상도 권고는 raw1280×720 보존 + **Nano native384×384**다. [고정 release Nano config](https://github.com/roboflow/rf-detr/blob/e3fc28795f2a4303069c6b72e80431e5ed716030/src/rfdetr/config.py#L730). 원본 크기 직접 inference는 계산/지원 shape 확인 부담이 있고, 640 letterbox는 YOLO의 편리한 기본안이지 RF에 그대로 복사할 전처리가 아니다. native384에서 작은 차량 손실 여부를 먼저 평가하며 임의640 변경은 하지 않는다.

별도 RGB 버퍼→모델 공식 resize/normalize→bbox 원좌표 복원 순서다. 직접 square 변환한다면 x에는1280/384, y에는720/384를 적용한다. letterbox를 쓰는 모델은 padding 제거 후 실제 scale 역변환한다. 공식 wrapper가 이미 원좌표를 반환하면 두 번째 역변환은 금지한다. 변환정보·원본/처리 크기·채널·model/weights hash를 기록한다. B3A의 finite/positive area/in-bounds/반열림 검사는 유지한다. 라이브러리의 clipping 유무를 adapter에 명시해야 하며 out-of-bounds를 조용히 정상화하는 정책을 이번에 승인하지 않는다.

## 7. class mapping과 confidence

세 후보 모두 이름 기반 car/truck/bus/motorcycle→프로젝트 VEHICLE 매핑이 가능하다. 이름/원시ID는 함께 보존한다. YOLO COCO ID는 car2/motorcycle3/bus5/truck7, torchvision 및 RF pretrained COCO의 sparse category ID는 car3/motorcycle4/bus6/truck8이다. custom 모델의 연속 ID와 혼동하지 않는다. [YOLO mapping](https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/datasets/coco.yaml), [torchvision mapping](https://raw.githubusercontent.com/pytorch/vision/main/torchvision/models/_meta.py), [RF COCO mapping](https://raw.githubusercontent.com/roboflow/rf-detr/develop/src/rfdetr/assets/coco_classes.py). 설치 시 선택 weight의 실제 metadata로 다시 대조한다.

**Production confidence 미정.** unittest0.5와 RF API default0.5는 합격 기준이 아니다. RF1.10.1 predict는 threshold를 받아 score>threshold로 출력하므로 낮은 수집 threshold를 명시할 수 있다. 이것은 모든 neural logits 보존과 다르며 top-k/query cap 등도 기록해야 한다. YOLO도 conf와 후처리 설정, SSDLite도 score_thresh/NMS/top-k가 있으므로 기본값을 숨기지 않는다.

후속 calibration set에서 낮은 수집 threshold로 model raw class/score/bbox를 보존하고, confidence별 precision/recall·거리/가림 조건을 분석한다. 허용 latency·FP/FN tradeoff를 정한 후 canonical threshold를 freeze하고 별도 positive holdout에 한 번 적용한다. 결과에 맞춰 holdout 기준을 바꾸지 않는다. empty-road22장으로 FN/recall/검출 정확도를 주장하지 않는다.

## 8. Camera20Hz와 detector scheduling 후보

아직 scheduler 구현이나 rate 확정은 없다. every-frame20Hz는 처리율뿐 아니라 tail latency/queue age까지 충족해야 한다. 우선 비교 후보는20Hz 전수와10Hz 선택이다. 10Hz라면 선택하지 않은 원본 frame도 수집 provenance에 남기고 검출 실패로 세지 않는다.

live 후보는 단일 inference worker + bounded pending latest1이다. 이는 raw ingress/증거 보존 정책을 바꾸는 제안이 아니라 detector 입력 작업 대기에만 적용하는 후보다. SKIPPED_BY_SCHEDULE / DROPPED_FOR_BACKPRESSURE / inference FAILURE / SUCCESS-with-zero를 구분하는 orchestration 기록이 필요하다. 현재 B3A SUCCESS/FAILURE enum을 이미 확장한 것처럼 표현하지 않는다.

측정 frame/time은 추론 완료시각으로 바꾸지 않는다. 새 결과가 없으면 unobserved/stale로 유지한다. timeout 이후 오래 실행되는 backend의 취소/격리도 별도 구현사항이며 B3A의 TimeoutError 정규화가 실제 watchdog은 아니다. sync CARLA에서 tick을 늦추면 simulation20Hz여도 wall-clock real-time은 아닐 수 있어 둘을 별도 보고한다. 20/10Hz 어느 쪽도 이번에 달성했다고 주장하지 않는다.

## 9. 첫 benchmark 계획과 acceptance 미결정

| 범주 | 이후 측정 항목 / 방법 |
|---|---|
| Function | decoding/shape/channel, single-frame success, 원좌표 bbox, class mapping/confidence, valid empty와 failure 구분 |
| Cold | 모델 load 시간, 최초 inference, warm-up 횟수와 각 sample을 별도 기록 |
| Steady | backend duration 및 전체 decode→preprocess→H2D→infer→postprocess mean/P50/P95/max; CUDA 완료 동기화 또는 event를 사용해 enqueue시간과 구분 |
| 자원 | CPU와 가능한 GPU allocated/reserved/peak; Windows CARLA 동시 VRAM과 측정 한계 별도 |
| Shadow | raw detection/accepted vehicle count, failure rate, frame age/queue wait/drop count |
| Accuracy | visible GT box와 사전고정 matching/IoU·가림 규칙으로 FP/FN; GT는 evaluator 전용, detector 입력 금지 |
| 재현 | package/weights hash, input image hash, precision/device/resolution/threshold/postprocess/cap/scheduling 기록 |

처음 기능 smoke는 저장22장을 사용하되 성능 안정분포용 반복 횟수·warm-up 제외 기준은 실행 전 고정한다. 이는 정확도 표본을22개 이상으로 만드는 것이 아니다. positive lead Shadow에서 가까움/원거리·부분가림의 관측 가능 범위를 먼저 정한다. 정량 accuracy/latency acceptance는 아직 미정이며 다음 코드 착수 시 benchmark 계획과 함께 동결 절차를 정한다.

## 10. 실세계 자료의 위치

KITTI는 optional real-world RGB sanity check일 뿐 이번 설치/선택/폐루프 통과의 필수조건이 아니다. 공식 KITTI 자료는 CC BY-NC-SA3.0 조건이며 code license와 구분한다. [KITTI 공식 copyright](https://www.cvlibs.net/datasets/kitti/). RGB+Radar fusion을 보려면 Radar 자료를 제공하는 nuScenes 같은 후보가 더 적합하다. [nuScenes 공식 devkit](https://github.com/nutonomy/nuscenes-devkit). 다운로드/재배포 조건은 그 단계에서 별도 검토하며 이번에는 dataset을 받지 않는다. 실세계 검출 sanity는 CARLA 제어 검증이나 실차 안전 검증을 대신하지 않는다.

## 11. 승인 후 진행할 순서와 남은 확인

1. Primary/설치환경·license·정확한 weights URL/hash·torch/vision/CUDA pair·용량·모델 자동다운로드 경계를 검토하고 설치 범위를 승인한다.
2. 승인된 환경에만 설치/다운로드하고 offline single-image smoke를 수행한다.
3. B2B 저장22장에서 입력·bbox/FP·지연 경로를 확인한다. positive accuracy는 아직 NOT_VERIFIED다.
4. 별도 승인된 single-lead CARLA Shadow에서 positive 자료를 확보한다. Behavior/제어 연결은 하지 않는다.
5. GT 평가, confidence/latency calibration, threshold freeze와 holdout 확인 후 detector acceptance를 판단한다.

남은 주요 위험: synthetic/real domain gap, 작은 원거리 차량, square resize 영향, 추가 의존성 충돌, CARLA와8GB GPU 공유, tail latency, backend bbox clipping, class ID 혼동, GT visible-box 평가 정의. Fallback weights 조건도 미결정이다. Custom training/filter/association은 이 문제를 보지 않고 자동 추가하지 않는다.

현재 상태: **M3-B3B0 detector requirements / candidate selection documented; actual detector installation / inference NOT_RUN.** B3A offline PASS, M2 COMPLETE, curve1회PASS, B2B actual raw PASS는 유지한다. 이번 새 설계 Markdown은 사용자 검토 전 미commit/미push·staged0이다.
