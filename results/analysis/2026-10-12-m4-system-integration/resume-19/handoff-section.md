## 2026-10-13 — M4 재개19: 정상 명령 readback 실제 PASS / 선행차 소실로 FOLLOW NOT_PASSED

새 Run `m4sr-20261013-town02-follow-19`, 승인·dispatch 사전검사12Python PASS + PowerShell/공식parser PASS 후 서버1/FOLLOW1, Apply1/Restore1 각exit0. M4Town02·동일World·warmup0을 새FOLLOW ID에 연결한 최소 선택 수정만 했다. Controller/센서/안전/공식SR·원본XOSC 불변, 추가실행0.

- 정상 센서 명령64개(유효lead CRUISE40/FOLLOW24), 양의throttle64, 다음 SR frame readback64/64 PASS. 요청114156~114219→확인114157~114220, 불일치0·확인 전 다음 명령0. 불일치 안전중단 actual은 미발생·미검증.
- FOLLOW_ACTIVE frame114156/270.168692s → frame114220/273.368692s, **3.20s에서 `READINESS_LOST_AFTER_START` 안전중단**. 다음frame114221 마지막 fullbrake readback 확인 후 정상정지 아닌 NOT_PASSED로 종료. FOLLOW시계 원점·중단연결은 확인, 18초 만료·정상완료 actual은 미도달. XOSC 세 hold조건 parserPASS/레거시 조기종료 관측없음.
- 중단 frame114220: 추론SUCCESS/0.079336s, 최대 차량confidence0.071740<기존연결0.1, 후보0·Radar70점·유효한 `exists=false`. 직전114218 confidence0.582010. callback/측위오류·STALE·timeout으로 단정하지 않는다. 신뢰도 급락 원인OPEN. 실제추론33회/첫1.521784s, 저장warmup0.
- 초기gap9.997271m, 마지막 정상전진4.954606m/제동확인 시5.024568m. FOLLOW GT최고8.736363km/h·센서8.704471km/h. 최종/최소관측GTgap4.966257m로 허용2.5~4.5 밖, 정상연속정지0s. 제동확인 GT0.019453m/s이지만 센서속도·1s유지 미검증. 충돌0/GTgap<2m0/GTveto0. **정상FOLLOW·전체시험 NOT_PASSED**, runtime·상위exit1.
- Actor안정화1.30s PASS, 4종callback 각67. worker426 EOF/exit0·kill0. friction116 단일destroytrue→부재, 초기111=최종111 ID/type동일/신규0·누락0. A~E World`7627392895731390231`/Town02 동일, load/reload0, settings/weather/view복원PASS. 서버PID21872/exit0·강제종료false·프로세스/포트0·새충돌관측없음. 방화벽2규칙·WER 독립원복PASS.

다음 하나: **저장 frame114218→114220의 RGB 검출 신뢰도·Radar 연결·선행차 소실 경계를 오프라인 분석**. 이번 추가구현·추론·재실행 없음. 다음 작업은 사용자 지시 후. M4전체/ROS2–CARLA 통합 미완료, 재개12RGBtimeout·06/08Unreal 근본원인OPEN 및 속도제어PAUSED 유지.

근거: [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-19/actual-assessment-final.json`, raw `results/m4/m4sr-20261013-town02-follow-19/`와 `-checks/`, `-server/`. 첫 파생집계의FOLLOW24는 CRUISE40 누락이므로 최종64집계를 사용한다. 원본194파일 SHA256과 첫집계 모두보존. V1·과거V2·실제원본·미커밋보존, commit/push/Notion0.

---

