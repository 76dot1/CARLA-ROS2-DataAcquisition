# 환경 B — CARLA 서버 비정상 종료 진단 (2026-10-12)

**결론:** 추가 프로세스의 역할은 미확정. 원래 서버 PID12884의 `ucrtbase.dll` / `0xc0000409`, 예외 데이터7을 Windows Application Error와 WER에서 확인했다. 치명적 애플리케이션 종료(fast-fail) 기전까지 좁혔으나 이를 유발한 CARLA 내부 예외·호출 경로는 UNKNOWN이다. 정상 자식 프로세스 오탐으로 확인되지 않아 보호 게이트를 완화하지 않았다. 명령줄 기록 누락만 보완했으며 **무조건적인 Radar 시험 재개는 NOT_READY**다.

이번은 저장자료 및 해당시간대 Windows 이벤트 읽기·작은 로깅 보완·오프라인검사만 수행했다. 서버/Client/RPC/Actor/주행0, 방화벽·드라이버·전역설정변경0,commit/push/Notion0. 이전 실제승인·준비답변은종료됐으며다음실행에재사용하지않는다.

## 1. 정상 세션과 실행 경계 비교

대조한 정상 종료 세션은 `m3pi-20261012-candidate3-baseline-01`, `m3pi-20261012-candidate3-candidate-01`, `m3pi-20261011-candidate2-baseline-01`이다. 모두서버exit0이며준비관찰13회각각관련프로세스1개였다.

- 성공/실패 실행 파일 요청경로는 동일: `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`. 실패세션은 실제CIM및Application Error경로도같다. 작업폴더 `D:/CARLA/0.9.16` 동일. 과거서버바이너리SHA가없어경로동일을바이너리완전동일로확대하지않는다.
- 서버인자는실행별로그경로를제외하고완전히동일: `/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash -log -stdout -FullStdOutLogOutput -FORCELOGFLUSH -abslog=<각 실행 경로>`.
- 직접 Shipping.exe를한번시작하고소유supervisor가WaitForExit하는방식. 런처에서추가CARLA프로세스를시작하는코드나자동재시도/강제종료는없다. 성공/실패시점의 `start_m1_town02.ps1`, preparation caller/observer 소스는 C3실행사본과동일했다. 이번진단의observer로깅수정과구분한다.
- wrapper의차이는C4정책이름,정지scope/Run ID검증및서버예산1회분기뿐이다. 서버시작함수/인자는동일하다. 미실행Town06/Radar/Runner가충돌을발생시켰다는근거는없다.
- 별도 `Unreal.log`는실패뿐아니라위정상3세션에도없었다. 이번새회귀증거로삼지않는다. 실패stdout2783bytes는초기렌더링설정까지만,stderr0bytes다. 마지막설정행07:50:04.229UTC 이후예외직전호출기록은없다.

근거: 진단폴더 `successful-session-comparison.json`, `session-wrapper-difference.diff` 및각기존server-started/observation.json. OS/DLL/GPU의당시전체버전이성공세션에기록돼있지않아그조건동일여부는미확인이다.

## 2. 추가 프로세스와 실제 시각 관계

아래시각은KST이며오류이벤트기록시각을실제예외발생순간과동일하다고단정하지않는다.

| 항목 | PID12884 | PID12804 |
|---|---|---|
| 역할 | 이번 소유 서버 | **미확정** |
| executable | 위 Shipping.exe, CIM·WER확인 | CIM null, 사후 복구 불가 |
| 부모 PID | 소유 supervisor5400 | 12884 |
| 생성시각 | 16:49:58.675956 | 16:51:41.082348 |
| command line | Launcher의요청argv확인; 당시CIM명령줄미수집 | 미수집·미확정 |
| 종료 | 16:51:45.654592에WaitForExit결과기록 | 정확한시각/종료코드미수집;16:53:09사후목록에없음 |
| 소유권 | 시작영수증·경로·생성시각·부모가일치 | 부모연결만확인;정상소유자식승격불가 |

OS계정사용자/토큰소유권은기존자료에없으며추정하지않았다. PID값크기로순서를정하지않았다.

시간순서: 서버시작 →16:51:21.412 관찰까지프로세스1개 →추가프로세스생성16:51:41.082 →**Application Error16:51:41.162** →추가프로세스/연결관찰및게이트차단16:51:41.600 →WER16:51:44.938 →서버종료관찰16:51:45.655.

Application Error기록은차단관찰보다약0.437초앞선다. observer는읽기만수행하며차단시서버를죽이지않는다. 따라서“사전검사가정상자식을차단해원래서버를종료시켰다”는설명은근거가없다. 추가PID가오류보고/스냅샷과관련됐을가능성은가설일뿐이며명령줄·경로·스택이없어정상자식인지,같은충돌의부수현상인지,별개사건인지확정하지못한다.

원래서버신원은경로·부모·생성시각을검사하지만추가관련프로세스는개수>1이면차단한다. 정상자식을분류해허용하는로직은현재없다. 정상자식이라는증거가없는이번사례에서는이규칙을그대로유지한다.

## 3. Windows 오류 근거와 해석 한계

16:49~16:55 KST Application로그의1000/1001/1002범위를읽어관련2건을확보했다.

- Application Error1000, RecordId44517: faulting PID `0x3254`=12884, 생성FILETIME도서버영수증시각과일치. 앱버전4.26.2.0(Windows실행파일버전이며CARLA API0.9.16과다른필드),모듈 `C:/WINDOWS/System32/ucrtbase.dll`,버전10.0.26100.9444,오프셋0xa527e,예외c0000409.
- WER1001,RecordId44518: 같은Report ID `65c45a2a-d7a7-4271-9360-3db49de980f8`,EventName BEX64,P8=c0000409,P9=7. 정확한WER보관폴더의 `Report.wer` 79222bytes를프로젝트에복사했다. 이파일에도원인이되는호출스택이나추가PID명령줄은없다.
- 이벤트가기록한임시덤프와내부메타데이터2파일은이번조회시존재하지않았다. WER보관폴더에는Report.wer만있었다. 덤프/심볼분석이나설치를수행하지않았다.

Microsoft문서상0xC0000409는사용자모드fast-fail에도사용되고첫예외매개변수가종류를구분한다. 코드7은 `FAST_FAIL_FATAL_APP_EXIT`이며abort/terminate/내부오류종료등에쓰인다. **이사례의기전은그분류와일치하지만abort를호출한정확한CARLA함수는미확정**이다. 코드이름/BEX64만으로stack overflow·메모리침해·공격을확정하지않는다. ucrtbase가오류모듈이라는사실로DLL손상/Windows업데이트원인도확정하지않는다.

참조: [Microsoft __fastfail](https://learn.microsoft.com/en-us/cpp/intrinsics/fastfail?view=msvc-170), [Microsoft 코드7 설명](https://devblogs.microsoft.com/oldnewthing/20190108-00/?p=100655/).

GPU장치손실·드라이버충돌·메모리부족·DLL로드실패를직접가리키는메시지는확인한자료에없다. 없다는것이해당원인을배제한다는뜻은아니다. 예외직전로그/호출스택이없으므로구체근본원인은UNKNOWN으로남긴다.

## 4. 비로컬 TCP 연결

저장된16:51:41.599850KST관찰에서소유PID12884의TCP Established1건:

- 로컬 `218.150.138.222:2000`
- 원격 `156.225.1.109:44446`
- 같은PID의0.0.0.0:2000/2001/2002 Listen도존재.

직전16:51:21.412497관찰에는Established가없다. 따라서정확한연결시작시각/종료시각/내용은미확인이고,기록된표본에서처음나타난시각만확인했다. 이번프로젝트의Client/RPC미실행과구분한다. 원격측정체/목적이나이연결이예외를유발했는지는판정불가다. 네트워크설정·방화벽변경,원격주소접속/탐색은하지않았다.

## 5. 실제 수정·최소 검사

확인된자료공백인**CARLA 명령줄 미기록**만보완했다.

- `scripts/observe_m3_pi_preparation.ps1`: `ConvertTo-M3ProcessRecord` 추가,기존CIM조회결과에서CARLA프로세스의CommandLine·조회누락상태를함께저장. executable이null이면NOT_RETURNED_BY_CIM으로남기며부모경로로채우지않는다. 접근거부라고원인을단정하지도않는다. 무관한Python명령줄은수집하지않는다.
- `tests/test_m3_pi_preparation.ps1`: 새2검사추가. null/원문명령줄보존·범위제한과실패세션6표본재평가결과불변확인. 준비게이트의허용/차단함수는수정하지않았다.
- **68 PASS, FAIL/ERROR/SKIP0, exit0**. 준비관찰에직접관련된기존66+신규2이며프로젝트전체회귀아니다. 합성오류를의도적으로검사한stderr출력은테스트실패가아니다. 실제OS프로세스수집/서버/Client/RPC를테스트에서실행하지않았다.

```powershell
& 'C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe' -NoProfile -File tests/test_m3_pi_preparation.ps1 -OutputDirectory results/analysis/2026-10-12-lane-server-diagnosis/offline-preparation-tests
```

이수정은**진단자료보강**이지충돌해결패치가아니다. Radar/차선변경/Controller/센서배치/지도/판정기준은변경하지않았다. 과거29PASS와별도의PI역사해시1FAIL기록도그대로다.

## 6. 다음 실제 실행 전 필수 조건 / 재개 판단

**현재 즉시 Radar 시험 재개 불가.** 단순재시작으로해결됐다고확인할근거가없다. 다음최소조치는예외직전엔진로그또는호출스택을확보할구체적인방법/범위를정해별도로승인받는것이다. 기존abslog파일부재가성공시에도있었으므로단순경로변경을충돌해결책으로취급하지않는다. 새덤프도구설치·전역WER레지스트리설정을이번에추가하지않았다.

실행을다시승인받는경우에도다음모든조건을적용한다.

1. **새 승인·이번 화면관찰준비·새Run ID/manifest.** 과거1회예산/준비답변/영수증은재사용하지않는다. 이번로깅수정때문에과거manifest와다르며이를과거실험파일에소급반영하지않는다.
2. 사전관련CARLA/Python/CrashReport프로세스와2000~2002포트비어있음확인. 예상구조는소유supervisor→직접Shipping.exe1개. 추가동명/경로불명/부모불일치는그대로차단한다. 정상자식예외허용은별도증거가있을때만검토한다.
3. executable절대경로·시작시각·부모·요청argv·이번실제CommandLine을보존. stdout/stderr와초기화로그의실제생성/수집방식을시작전에확정하고,오류시해당Application/WER와일시파일을즉시보존할방법을정한다. 특정파일이생기지않으면성공로그로기록하지않는다.
4. 기존준비240초/300초deadline동안서버신원·생존·소유포트·추가프로세스·새오류파일을검사. 포트Listen은RPC성공이아니다. 비로컬연결은신원/인과관계미확정인교란조건으로기록하고,재현가능한접속범위관리방안을먼저합의한다. 방화벽자동변경이나임의의차단해제없음.
5. 모든게이트통과한뒤에만새승인범위내RPC의버전/지도/빈Actor확인→Town06정적기하확인→창표시→정지Runner1회. 비정상종료/추가프로세스/자료누락이면Runner진입금지,원본보존·남은소유프로세스/포트확인,자동재시도없음.
6. **정지시험내용은불변:** Ego road40/section0/lane−3/s60 full brake,기존오른쪽yaw45/135·FOV120·range60 Radar2개,dt.05. A빈공간/B목표lane−4s80/Cs60/Ds40,장면당준비20+관측60,기존RISK/UNKNOWN/NOT_DETECTED·GT독립평가/정리기준그대로다.

서버준비정상화는Radar기능성공이아니며,CLEAR/차선변경허용은계속NOT_READY다. 속도제어PAUSED,Baseline,C1~C3성능FAIL,C4actual미검증,overshootOPEN을유지한다. 추가연구/구현/실제실행없이이번진단으로종료한다.

근거폴더 `results/analysis/2026-10-12-lane-server-diagnosis/`: windows-application-events.json(원본XML포함),Report.wer,event-fields.json,process-network-timeline.json,successful-session-comparison.json,wer-attachment-availability.json,diagnosis.json,offline-preparation-tests/result.json. 기존actual증거hash는모두유지했다.
