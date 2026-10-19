# 팝업 대조 및 배포 점검 (1.1)

## 시작
신규 명세 양식은 `rules/methodology/popup-spec.md`에 있다. 기존 문서는 읽기 전용으로 조사하고
누락/차이/수정 초안을 보고한다. 선택된 보완 범위만 반영한다. 설치·검사 자체는 원본을 수정하지 않는다.
검사 목록은 명세의 사본이 아니라 원본 섹션과 관찰 증거를 연결하는 인덱스다.

1. 검사 대상 화면·권한·진입 경로·상태와 제외 범위를 선언한다.
2. 프로토타입 조작/소스 조사로 팝업 후보를 모으고 SCR·목업을 **양방향**으로 대조한다.
   프로토타입만 존재, 문서만 존재, 중복, 진입/권한별 변형 누락을 보고한다.
3. 실제 조작으로 공통 동작을 확인한다. 관찰과 문서 정의가 다르면 수정하지 않고 보고한다.
4. `_template.designspec-audit.json`을 참고해 `docs/designspec-audit.json`을 작성한다.
   기존 프로젝트에 이 파일이나 앵커가 없다고 자동 삽입하지 않는다. 승인된 보완 범위에서 작성한다.
5. `python3 scripts/check-designspec.py`를 실행한다. 결과는 불일치/정의 누락/검사 불가로 나뉜다.

## 검사 범위와 한계
자동 탐색은 명시한 sources의 정적 `<dialog>`, `role="dialog|alertdialog"`, `data-popup-key` 요소다.
스크립트 문자열·조건부 생성·iframe·권한별 미노출·브라우저 기본 대화상자는 자동 전수 발견하지 않는다.
따라서 scope.review에 수동 조사의 방법·시점·근거를 남긴다. 발견한 사용자 정의 팝업도 목록에 넣는다.
같은 팝업의 여러 변형은 서로 다른 key로 기록하되 동일 prototype 참조를 공유할 수 있다.
선언한 sources 밖의 파일은 검사하지 않는다. 미검사 범위를 전체 통과로 표현하지 않는다.
앵커 검사는 연결 여부만 확인한다. 내용 충실도·실제 목업 존재·정책 일치는 수동 검토 근거가 필요하다.

## 검사 목록 필드
- schemaVersion: 1. sources: 프로젝트 상대 경로의 프로토타입 HTML 배열.
- scope: targets(화면/권한/경로/상태), method, excluded(없으면 빈 배열), review(조사 증거).
- inputHashes: 조사한 프로토타입·SCR·목업 파일 경로 → SHA-256. 내용 변경 시 재조사 필요.
- popups: key, prototype/spec/mockup(`파일#명시적 HTML id`), definition의 entry/fields/buttons/
  validation/result/states(각각 SCR 섹션 참조), implementation, openQuestions, behaviors.
- implementation: status observed/unverified, environment, version, evidence. unverified는 성공이 아니다.
- behaviors: scroll/close/focus/duplicateSubmit/errorInput. 각 항목은 status pass/fail/unverified/na,
  policy(원본 정의 참조), evidence. na는 reason과 policy 필요.
- evidence/review: ref(검사 기록 파일#앵커), sha256(그 파일의 해시), method, checkedAt.
  검사 기록에 실행 대상·조건·기대/실제 결과를 적는다. 해시는 관찰의 진실성을 보증하지 않는다.
- openQuestions: 미결 사항 배열. 없으면 빈 배열.
- release: version, source(라이브 HTML), frozen(동결 HTML), pdf, receipt,
  revision(해당 버전 개정이력 `<tr id="...">` 참조), revisionReview(변경분↔개정이력 대조 증거).

SHA-256은 `shasum -a 256 <파일>`로 계산한다. 모든 경로는 프로젝트 내부 상대 경로다.
Markdown 앵커는 코드블록 밖의 `<a id="..."></a>`를 사용한다. 앵커 변경도 기존 문서 수정에 해당한다.

## 배포 준비
일상 검사는 지적이 있어도 종료 0이며 기존 `check-docs.sh`와 별도다. 신규 양식 미적용 프로젝트에
기존 검사 실패를 추가하지 않는다. `--release`는 지적/미확인이 있으면 종료 1이다.
명시한 배포 범위 안의 미확인을 해소한 후 실행한다. 단순히 체크 값을 바꿔 통과시키지 않는다.

```sh
python3 scripts/check-designspec.py --json
python3 scripts/build-designspec.py --source 'prototype/example.designspec.html' --pdf 'prototype/example_v1.1.pdf' --version v1.1
python3 scripts/check-designspec.py --release
```

새 빌드 래퍼는 기존 PDF 렌더러를 사용하고 입력/출력 해시를 `<PDF>.build.json`에 기록한다.
입력 폴더 안의 파일 해시도 함께 기록해 CSS·이미지 변경을 탐지한다. 입력 폴더의 관련 없는
파일 변경도 재확인을 요구할 수 있으므로 배포 입력 폴더를 작게 유지한다.
기존 PDF/기록을 덮어쓰지 않으므로 재시도는 새 후보 경로를 사용한다. 소스는 자체 포함 HTML 또는
같은 폴더 아래 자산을 사용해야 한다. 외부/상위 폴더 자산은 별도로 패키징·육안 확인한다.
PDF 시각 검토(잘림·빈 페이지·팝업 표시)는 별도로 실행해 revisionReview에 함께 남긴다.

개정이력 행의 버전과 연결 여부는 자동 검사하고, 실제 변경 누락은 변경분 대조로 확인한다.
개정이력 행을 자동 확정/추가하지 않는다. 배포 **직전** 원본과 동결본의 바이트 일치를 검사한다.
다음 버전 작업 개시 후 일상 검사에서는 그 차이를 실패로 보지 않는다. 과거 배포 검사에는
그 시점의 보존된 입력·근거·목록을 사용한다. 동결본/baseline 자동 복구는 검사에 포함하지 않는다.
기존 `release-cut.sh`는 별도로 요청한 다음 버전 개시 작업이며 읽기 전용 검사가 아니다.
