# 자동 RGB 영역·저장 자세 평가 — 2026-10-01

**A — 자동 영상 정보가 특정 가설 구분에 실제 도움. 보장구간/후면 식별/live FOLLOW 준비 완료 아님.** 공식 유효구간0·sensor-only확정선택0, 기존외곽·수치gap범위 그대로 유지. actual/새센서/모델추론/격자재탐색/학습/다운로드/Controller/live/commit/push/Notion0.

## 사람이 확인한 원본과 알고리즘 입력 분리

straight6017/front,entry6927/left,middle7855/left,difficult8790/left의 전체원본PNG를 직접 열었다. 사람시각평가: 모두전체차체가frame안에있고straight는후면,entry/middle은후측면,difficult는작은후측면이다. 차체와직접겹치는다른차량은보이지않지만차량/나무그림자,밝은도로,연석/담장배경이있다. difficult는후면픽셀이적다. 이것은수동진단이지자동후면관측이아니다. 수동mask/GTbbox/후면점입력0.

자동입력은원RGB와저장된전체적격detector후보35개(대표4장),이후188개(20장),저장point identity·공통자세만이다. GT-best선택0/GT입력0. 원source/frame/time과sensor별intrinsic/extrinsic보존. 첫4개는개발자료로독립holdout아님. 유용성이확인된후같은방법으로나머지16장에1회적용했고첫4개추출결과는재사용했다.20영상/10동일frame scene/5배치다.

## 도구·한 가지 추출법

기존WSL perception환경과Windows client환경에는cv2/OpenCV가없었다(ModuleNotFoundError). 새설치대신기존SciPy1.15.3 ndimage.watershed_ift 사용. RGB Sobel gradient를고정스케일로uint8변환,detector 기반중앙ellipse를foreground seed,ROI2pixel테두리를background seed로초기화했다. Radar점seed0,모델변경0,frame별threshold조정0.

부분bbox의90%이상을포함하는기존적격bbox중가장큰것을문맥donor로사용하고각축max(8px,15%)만큼여유를둔다. 중앙ellipse반경은donor가로/세로의5%. 이는가까운물체들을합치는규칙이아니며identity_proven=False다. 문맥bbox가다른물체를포함할가능성은남는다. 원영상좌표로mask/경계를복원하고ROI잘림을따로기록했다. 영역비율<1%는EXTRACTION_COLLAPSED,>85%는BACKGROUND_LEAK_SUSPECT라는진단값이며검증된품질threshold아님.

전체188후보/중복ROI재사용후136추출: REGION_CANDIDATE_UNVERIFIED120,EXTRACTION_COLLAPSED16. ROI잘림14. 120개가차량정답mask라는뜻아님. 대표차량영역은자동으로차체대부분을포함했지만,사람검토에서straight연석/도로경계일부혼입,entry/middle 창문·지붕/바퀴일부누락,difficult작은윤곽누락이보였다. 자동상태가후보라고해도이한계를함께보존한다. 모든결과 REAR_NOT_IDENTIFIED,occlusion UNKNOWN.

## 자세 비교의 의미와 새 진단 가정

z=0 footprint와mask IoU를비교하지않는다. 저장된실행가능공통자세의3D직육면체8꼭짓점을해당camera로투영하고그convex hull 안에 **자동mask픽셀이얼마나포함되는지** 계산한다. mask가상자안에있기만하면상자빈공간·지붕형태차이는벌점주지않는다. silhouette IoU/실제mesh정답/불가능증명아님.

기존폭2.2m는실측값이아니다. 각저장pose·길이·동일point residual에서가능한최소폭을유도하고그폭/2.2m두끝값을비교했다. 새진단높이범위1.2–2.2m,도로면z=0±.15m를명시했으며GT에서가져오지않았다. 저장camera pose는yaw-only이고pitch/roll미확인이다. 두높이×두도로면×두가능폭=8끝값민감도검사이며연속범위전부를증명하지않는다. 높이·도로면가정을넘는실제조건은미평가다. 가려져서mask에없는픽셀은벌점주지않지만mask오분류를해결하는occlusion모델은없다.

## 핵심A — difficult8790 후보8

자동mask3346pixels,donor0. 같은seed/방법의결과로:

|저장자세 gap|mask coverage 끝값 범위|폭2.2/높이2.2/z+.15에서누락|누락pixel범위|
|---|---|---|---|
|15.414944m|30.155–41.482%|1958px|x606–688,y390–422|
|20.277861m|74.836–98.984%|34px|x745–749,y398–409|

동일민감도조합에서먼자세점수가44.680–58.099 percentage points높았다. 대표큰상자조합차이57.501pp. 관측차체의영상왼쪽영역을가까운자세가대량놓치며먼자세는대부분포함한다. 끝값조합에서순위역전없음. 하지만mask/높이/도로면/가림가정밖에서도확정불가능이라고판정하지않았다. 나머지미탐색pose제거0,간격범위축소0. 실제수치탐색/후면식별문제는별개다.

## 핵심B — 전체bbox와부분bbox

difficult8790 후보8의원bbox point10개는후보0의41개와10/10동일ID를공유한다. 두bbox는포함관계이고자동ROI donor0을공유하며20.278m자세가자동차체영역과더잘맞는다. 이는같은차체의일부검출이라는설명을지지한다. 그러나mask동일성은donor재사용으로만들어진것이므로독립증거가아니다. point공유도동일actor증명이아니고근접별도물체가능성을강제로없애지않는다. live중복합치기/selector정책변경0.

## 전체 결과표

아래는sensor-only원index순첫후보를대표로표시한것이며GT-best/확정선택이아니다. 모든후보의추출상태/초기화/score/시간은all-candidates.csv와records.json에있다. 자동area는그림자/배경을포함할수있다.

|source/direction|후보/ROI donor|자동영역 px / 잘림|저장자세 gap→coverage 범위|gap변경|
|---|---|---|---|---|
|straight6017/front|0/13|11520 / False|5.729m→67.9–100.0%; 7.471m→73.5–100.0%|없음|
|entry6927/left|0/0|12309 / False|9.560m→74.1–97.9%; 11.701m→79.6–100.0%|없음|
|middle7855/left|0/0|14509 / False|4.848m→69.2–93.8%; 7.612m→80.6–100.0%|없음|
|difficult8790/left|0/0|3346 / False|18.689m→77.6–100.0%; 20.242m→85.4–100.0%|없음|
|straight6037/front|0/14|11536 / False|3.896m→58.7–100.0%; 7.515m→76.8–99.9%|없음|
|straight6017/left|0/0|1010 / True|지원 자세 없음|없음|
|straight6037/left|0/15|570 / True|지원 자세 없음|없음|
|entry6927/front|0/0|8831 / False|지원 자세 없음|없음|
|entry6947/front|0/0|10208 / False|지원 자세 없음|없음|
|entry6947/left|0/0|12313 / False|9.129m→70.1–94.8%; 11.701m→79.6–100.0%|없음|
|middle7855/front|0/0|5191 / True|지원 자세 없음|없음|
|middle7875/front|0/0|5426 / True|지원 자세 없음|없음|
|middle7875/left|0/0|12999 / False|5.232m→77.0–95.7%; 7.628m→86.4–100.0%|없음|
|difficult8790/front|0/0|4420 / True|지원 자세 없음|없음|
|difficult8810/front|0/0|4364 / True|지원 자세 없음|없음|
|difficult8810/left|0/11|4544 / False|20.203m→65.2–100.0%; 20.203m→65.2–100.0%|없음|
|exit9704/front|0/0|11835 / False|5.729m→66.1–100.0%; 7.471m→73.0–100.0%|없음|
|exit9724/front|0/21|11868 / False|3.896m→57.1–100.0%; 7.515m→74.3–99.9%|없음|
|exit9704/left|0/0|2011 / True|지원 자세 없음|없음|
|exit9724/left|0/17|855 / True|지원 자세 없음|없음|

straight/entry/middle의많은자세coverage범위는겹친다. 모든거리모호성이해결됐다고하지않는다. difficult8810의기존1개격자해20.202730m는coverage가좋아도정확단일해/폭0보장으로승격하지않았다. 후면자동식별0,공식유효구간0/확정선택0유지.

## 시간·검사

원RGB1280×720 기준실제1회처리. ROI시간 min/median/max .006/.027/.082ms,unique영역추출5.363/6.955/15.020ms. 저장두자세의8조합평가+overlay/PNG저장은535.803/594.042/628.968ms/candidate. **마지막시간에는artifact IO가포함돼있으며순수투영계산시간은별도NOT_RECORDED**다. 수치pose search는다시하지않았고,기존.103–1.283초검색을live매관측구조로연결하지않았다. 별도benchmark/전체성능시험없고livefreshness보장아님.

기존WSL에서새경계6/6 PASS:부분bbox문맥/identity비확정,ROI잘림·원좌표복원,방향별투영/intrinsics,상자빈공간비벌점·빈mask미평가,가능폭계산,실제JSON writer/재로딩·GT없는입력. 테스트로그는대표4장결과폴더tests.log. 새모듈m3_image_region.py와probe/render경로만추가했으며기존센서·정책·제어불변.

## 다음판단·보존

결론A는특정저장자세의분석용순위구분에한정된다. 다음필요기능한가지는 **자동영역의부분누락·배경혼입을판단하는품질/신뢰도표현**이다. 검증되지않은mask를즉시hardgate로바꾸지않는다. 후면방향이나제어gap을측정했다고하지않으며point-only격자정밀화로돌아가지않는다.

대표원본/자동mask/region overlay/pose비교이미지: results/m3/urban-image-probe-20261001/. 예 difficult-8790-left-original.png, difficult-8790-left-donor0-mask.png, difficult-8790-left-donor0-region.png, difficult-8790-c8-pose0.png 및pose1.png. 원본4장과대표자동영역overlay4장,핵심후보8의두가설비교이미지를직접열어확인했으며시각검토와자동계산을구분했다. 후속16장자료/전체기록은 results/m3/urban-image-probe-full-20261001/. 원본raw/기존외곽/pose기록/성공설정/unrelated불변,기존serverexit0미충족보존. commit/push/Notion0,staged0.
