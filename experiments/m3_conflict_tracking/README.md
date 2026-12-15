# R72 센서 연속성·명시적 이탈/자유공간 연결 (실제 비활성)

M4 종료 후 별도 영역에 구현했다. 운영 Runner/Controller/인지 모델을 변경하거나 활성화하지 않는다.

`producer.py: ContinuityProducer.collect/step`는 R71 `ConflictObservationAdapter`의 현재 RGB/Radar/센서Ego 입력을 재사용한다. 동일 class, bbox IoU, world 표면점 거리의 유일한 양방향 대응만 후보 ID를 이어 간다. 불일치·관측 누락·센서 오류·클래스 변경은 ID 연결 근거가 아니다. 이 ID는 **실제 정체성이 검증된 track이 아닌 잠정 센서 연결**이다. GT Actor ID는 입력하지 않는다.

표면점의 변화는 객체 중심 속도로 바꾸지 않는다. 별도 `Footprint` 생산자가 현재 measurement_id·frame/time·sensor 출처·전체 크기·위치오차·좌표계·근거ID를 제공하고 반사점을 포함하는지 확인한 뒤, 두 연속 footprint 중심의 차분으로만 Cartesian 이동을 산출한다. Radar radial 속도를 대신 넣지 않는다. 크기/위치오차 근거를 현재 RGB/Radar만으로 생산하는 기능은 아직 없다.

이탈은 같은 후보 ID의 전체 footprint와 오차범위가 구역 밖으로 관측됐을 때만 표기한다. 위험 ID가 소실되면 미해결로 유지하며 다른 객체나 빈 검출로 이탈을 대신하지 않는다. 별도 `FreeSpace` 생산자가 현재 stamp·명시적 전체 구역 coverage·가림 여부·예측 horizon·출처를 제공해야 자유공간 입력을 전달한다. 범위 부족·stale·GT·미등록 producer는 INVALID, 가림/근거 없음은 UNKNOWN 정지다.

합성 packet으로 기존 `ConflictCore`→Behavior 제약→Baseline Controller의 정지/이탈확인/clear hold/해제 연결만 확인했다. 새로운 실제 자유공간 인지 성공이나 안전 출발 PASS가 아니다. `require_actual_ready()`는 항상 차단한다. 실제 FrontPipeline/Runner에 등록하지 않았다. 매개변수 2m/.1은 합성 계약 검사 선택값이며 실제 추적 성능 튜닝 결과가 아니다.

남은 최소 기능: 실제 센서 기반 완전한 객체 footprint/불확실성 및 독립 자유공간 producer의 관측 근거, 후보 ID 연속성의 실제 검증. 그 전까지 실제 교차차량·보행자 출발은 NOT_READY.
