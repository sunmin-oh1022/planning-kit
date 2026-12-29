# Planning Kit ↔ Releasekit Studio 제품 계약

> 이 문서는 Planning Kit이 프로젝트 폴더에 남기고 Releasekit Studio가 소비하는 **외부 계약의 단일 진실**이다.
> Plugin 릴리스마다 이 문서의 계약 목록과 변경분을 대조해 Studio 영향도를 판정한다.

## 1. 제품명과 기술 ID

| 구분 | 값 | 규칙 |
| --- | --- | --- |
| 사용자-facing 제품명 | **Planning Kit** | 설치 안내·변경 이력·Studio UI에 쓴다. 2026-11-27 에 Releasekit Plugin(1.0.0~)에서 바꿨다. 지난 릴리스 기록의 옛 이름(Releasekit Plugin·PlanningKit Plugin)은 고치지 않는다. |
| 연동 제품명 | **Releasekit Studio** | Plugin 산출물을 읽는 데스크톱 제품을 가리킨다. |
| 기술 ID | `planning-kit` | 플러그인 매니페스트 `name`, `status.json` 의 `plugin.name`, 저장소·설치 호환성에서 유지한다. |
| 패키지 파일 | `planning-kit.plugin` | 기존 설치·업데이트 경로를 위해 이름을 바꾸지 않는다. |
| 설치본 내 계약 | `docs/PRODUCT-CONTRACT.md` | 1.0.0부터 패키지에 포함한다. 소스 문서와 같은 외부 계약·영향도 이력을 제공한다. |

**표시에는 Planning Kit, 기계 비교에는 `planning-kit`을 쓴다.** 제품명 변경을 기술 ID 마이그레이션으로 확대하지 않는다.

## 2. 계약 우선순위와 폴백

1. Studio는 **프로젝트 루트만** 읽는다. Plugin 설치 경로나 개발 저장소를 뒤지지 않는다.
2. `.planning/kit.json`은 설치 구성의 사실, `.planning/status.json`은 마지막 코치 브리핑의 관측값이다.
3. `status.json`이 없거나 깨졌거나 낡았으면 Studio는 문서로 폴백 판정한다. 이 파일의 실패는 Plugin 사용 흐름을 막지 않는다.
4. JSON의 알 수 없는 필드는 무시하고, 알 수 없는 enum은 `unknown`으로 다루며, 전체 프로젝트를 읽기 불가로 만들지 않는다.
5. Markdown의 fenced code block은 작성 예시이며 **실제 요건·기능·검증 산출물로 세지 않는다.**

## 3. Studio가 소비하는 외부 계약

### 3.1 `.planning/kit.json` — 설치 구성

`kit-install core|pack`이 각 작업을 성공한 뒤 원자적으로 교체한다. 프로젝트에 커밋하는 공유 파일이다.

| 필드 | 타입·값 | Studio 해석 |
| --- | --- | --- |
| `kitVersion` | semver 문자열 | Planning Kit 호환성 기준. |
| `installedAt` | UTC ISO-8601 문자열 | 마지막 core/pack 성공 기록 시각. |
| `packs` | 문자열 배열 | 설치된 **선택 팩**. `[]`는 누락이 아니라 “선택 팩 없음”인 정상값이다. `core`는 넣지 않는다. |
| `track` | `lite` / `standard` / `large` | 설치된 문서 세트 규모. |
| `codeLayer` | boolean | 코드 레이어 규칙의 설치 여부. |
| `baselines` | `{relativePath: digest}` | Plugin 파일의 사용자 수정·업그레이드 충돌 판정용. Studio는 내용을 수정하지 않는다. |
| `layout` (1.4.0~, 선택) | 구조 선언 객체, 계약 v1 | 프로젝트 구조의 1순위 출처. 없으면 킷 표준. 필드·규칙은 `rules/methodology/indexing.md` §1.5 와 Studio `decisions/구조-프로필-설계.md` §3 이 같은 내용이다. 계약에 맞지 않으면 양쪽 모두 전체를 기본값으로 읽고 오류를 보고한다. |

`kit-install` 은 위 관리 키 외의 키를 내용 검사 없이 보존한다(1.4.0~). 새 키를 추가할 때 Plugin 이 그 키를 지워 버리는 일이 없다.

안정 팩 ID: `automation-hooks`, `confluence-sync`, `decision-log`, `designspec`, `spec-verify`, `ux-review`.

### 3.2 `.planning/status.json` — 코치 브리핑

`planning-coach`만 쓰며 로컬 전용이다. `schemaVersion: 1`의 외부 필드는 다음과 같다.

| 필드 | 타입·값 | Studio 해석 |
| --- | --- | --- |
| `schemaVersion` | integer, 현재 `1` | 스키마 호환성 기준. |
| `recordedAt` | UTC ISO-8601 | 관측 시각·stale 판정 기준. |
| `stage.id` | `definition` / `requirements` / `screens` / `prototype` / `delivery` | Studio 단계 표시. |
| `stage.reason` | string | 해당 단계로 본 이유. |
| `nextAction.userText` | string | 버튼 라벨이자 코치에게 그대로 돌려보낼 명령형 완성 문장. |
| `nextAction.why` | string | 다음 행동의 이유. |
| `canDoNow` | string[], 최대 3개 권장 | 사용자가 바로 실행할 수 있는 명령형 문장. |
| `openDecisions` | non-negative integer | 미결 결정 수. |
| `session.endedAt`, `session.summary` | UTC ISO-8601, string | 마지막 세션 종료 기록. |
| `plugin.name` | 항상 `planning-kit` | 사용자 표시명이 아닌 기술 ID. |
| `plugin.version` | semver 문자열 | `kit.json.kitVersion`에서 읽는다. 추측하지 않는다. |

`stage`, `nextAction`, `canDoNow` 중 최소 하나는 있어야 쓸 수 있는 기록이다. 개별 옵션 필드가 없다고 전체 형식 오류로 보지 않는다.

### 3.3 Markdown 문서 구조·상태

| 계약 | 안정 규칙 |
| --- | --- |
| 요건 본문 | `docs/REQ.md`, 대규모는 `docs/domains/**/REQ*.md`. 실제 항목은 코드블록 밖 `### REQ-...` 헤더. |
| 요건 인덱스 | `docs/INDEX.md`. 실제 항목은 코드블록 밖 `| REQ-... |` 표 행. |
| 기능 목록 | `docs/FEAT.md`, 도메인 분할은 `docs/FEAT-*.md`. 실제 기능은 코드블록 밖 `| FEAT-... |` 표 행. |
| 화면 | `docs/screens/SCR-*.md` 또는 `docs/domains/**/SCR-*.md`. 파일명의 SCR ID가 식별자. |
| 검증 | `docs/TC.md`, 도메인 분할 TC 문서. 실제 항목은 코드블록 밖 TC 헤더·표 행. |
| 정책·플로우 | `docs/POL.md`, `docs/flows/FLOW-*.md`, 도메인 분할 문서. |
| 결정 로그 | `docs/DECISIONS.md`(1.4.1~ core 기본 문서, 모든 트랙). 실제 결정은 코드블록 밖 표의 `| DEC-... |` 행. 기울임(`*DEC-001*`) 예시 행은 결정이 아니다. |
| 게시 기록 | `docs/PUBLISH-LOG.md`(1.4.1~, 선택 — 처음 게시할 때 생김). 표 머리 `게시 일시 · 문서 · 게시처 · 링크 · 메모`, 일시 `YYYY-MM-DD[ HH:mm]`, 문서 칸은 파일 경로 또는 `/` 로 끝나는 폴더(여러 개는 `,`·`·`). 행은 지우지 않는다. 파일이 없으면 게시하지 않는 프로젝트다. |
| 파생 상태 | `ROADMAP.md`는 진척판이며 요건·일정의 단일 진실이 아니다. Studio는 REQ·INDEX·status를 우선한다. |

- ID: `REQ|POL|SCR|TC|FLOW-###` 또는 도메인형 `REQ-{DOMAIN}-####` 등. FEAT는 `FEAT-##` / `FEAT-{DOMAIN}-##` 로컬 ID다.
- `layout.id.order` 가 `domain-first` 면 ID는 `{DOMAIN}-REQ-###`(영역 한 칸 허용), 문서는 `domains.root` 패턴의 도메인 폴더(예: `docs/STR/REQ.md`·`docs/STR/INDEX.md`·`docs/STR/FEAT.md`·`docs/STR/screens/STR-SCR-001.md`)에 있다. 앞 접두사 없는 `REQ-001`·번호 뒤에 `-숫자` 가 이어지는 이름은 산출물이 아니며, `referenceOnly` 경로의 ID는 세지 않는다.
- REQ `status`: `draft`, `reviewed`, `approved`, `implementing`, `done`, `deprecated`.
- REQ `priority`: `must`, `should`, `could`, `won't`(MoSCoW).
- FEAT 상태: `확정`, `협의`, `보류`. 어휘를 Studio가 임의로 재정의하지 않는다.
- 빈 표 행·플레이스홀더·fenced code block은 0건으로 세고, 문서가 있다는 이유만으로 작성 완료로 판정하지 않는다.

### 3.4 검증 출력

| 명령 | 기계 계약 | 주의 |
| --- | --- | --- |
| `bash scripts/check-docs.sh` | exit `0` = 통과, exit `1` = 실패. 마지막 요약은 `ALL GREEN` 또는 `FAILED — N 항목 실패`. | warning은 초기 기획 진행 신호일 수 있으며 exit code를 실패로 바꾸지 않는다. ANSI 색상 코드를 의미로 파싱하지 않는다. |
| `kit-install doctor <project>` | exit `0` = 진단 실행 완료. | 표시 아이콘·한국어 문장은 사람용이며 안정 JSON API가 아니다. 설치 구성은 `kit.json`을 읽는다. |

검증 출력의 요약 문구·exit code·warning 의미를 바꾸면 외부 계약 변경이다.

## 4. Plugin 릴리스별 Studio 영향도

여러 조건이 겹치면 가장 높은 등급을 적용한다.

| 등급 | 판정 기준 | 필수 조치 |
| --- | --- | --- |
| **영향 없음** | 외부 계약 밖의 설명·내부 리팩터링·팩 내부 자산 변경. 경로·형식·상태·출력이 동일하다. | Plugin 단독 검증 + 영향도 기록. Studio 작업은 없다. |
| **교차 검증 필요** | 계약은 호환되지만 새 옵션 필드·팩·warning·문서가 추가되거나, 파서가 접하는 형식을 유지한 채 구조를 정리한다. | 신규 설치본 + 이전 운영 프로젝트를 Studio 호환성 스크립트로 검증하고 결과를 기록한다. |
| **Studio 수정 필요** | JSON 필드·타입·enum, 팩 ID, 문서 경로·표 행·헤더, 코드블록 제외 같은 파싱 의미, 단계 판정, 검증 exit·요약 의미가 바뀐다. | Studio가 구·신 Plugin 모두를 읽도록 수정한 뒤 교차 검증한다. 결과와 Studio 커밋·버전을 기록하고 배포 순서를 합의한다. |

## 5. Plugin 릴리스 체크리스트

버전을 올리거나 설치 파일을 만들기 **전**에 다음을 끝낸다.

- [ ] 직전 Plugin 릴리스 대비 변경 파일을 목록화했다.
- [ ] 변경이 §3의 `kit.json`, `status.json`, 문서 구조·상태, 팩 ID, 검증 출력에 닿는지 대조했다.
- [ ] `영향 없음 / 교차 검증 필요 / Studio 수정 필요` 중 하나를 판정했다.
- [ ] 신규 `kit-install core`로 `doctor`, `check-docs.sh`, 문서·상태 집계를 검증했다.
- [ ] 기존 프로젝트 업그레이드가 사용자 문서를 보존하는지 검증했다.
- [ ] `교차 검증 필요` 이상이면 Studio 호환성 스크립트를 신규·기존 픽스처에 실행했다.
  `python3 tests/verify-upgrade.py <직전 .plugin> <작업 폴더> [<새 패키지의 kit/tools/kit-install>]` 로 픽스처를 만든 뒤
  `node tests/verify-studio.mjs <작업 폴더> <버전> <Studio Next 소스 루트>`. 2026-11-27 부터 기준은 **Studio Next**(`core/scan.mjs`)다 —
  옛 Releasekit Studio 는 더 이상 업데이트하지 않는다. 1.4.2 까지의 이력은 옛 Studio 로 검증한 기록이다.
- [ ] `Studio 수정 필요`면 Studio 수정 상태·호환 범위·배포 순서를 확인했다.
- [ ] 아래 영향도 이력에 근거(검증 명령·결과·양쪽 커밋 또는 버전)를 남겼다.
- [ ] 영향도 판정과 교차 검증이 끝난 뒤에만 `VERSION` 상승·패키지 빌드·배포를 시작한다.

## 6. 영향도 이력

| Plugin | 판정 | 변경된 계약 | Studio 조치·교차 검증 | 결과·근거 |
| --- | --- | --- | --- | --- |
| 1.4.3 | **영향 없음** | designspec 팩의 화면설계서 템플릿·안내 문서·`pack.yaml` 플레이스홀더 목록만 변경(개요 페이지 삭제, 표지 인쇄 여백 수정). §3의 JSON·문서 구조·상태·팩 ID·`check-docs.sh` 출력은 1.4.2 와 같다. | Studio 수정 없음. Plugin 단독 검증. | 2026-11-30: 전체 자동 테스트 통과, verify-upgrade.py 1.4.2 → 1.4.3 사용자 파일 보존·신규 3트랙 통과. Plugin 소스 f6605fe. RELEASE-1.4.3.md 참조. |
| 1.4.4 | **영향 없음** | service-manual 팩 1.0.0 → 1.1.0: 스크립트 2종(`prepare-screenshots.py`·`bundle-manual.py`)·예시 1종 추가, 매뉴얼 config 선택 필드(`closing`, inventory `region`)와 예약 페이지 id 검사 추가. 팩 ID·`kit.json`·`status.json`·§3의 문서 구조·`check-docs.sh` 출력은 1.4.3 과 같다. 매뉴얼은 계속 별도 출력 디렉터리다. | Studio 수정 없음. Plugin 단독 검증. | 2026-12-16: 전체 자동 테스트 통과, verify-upgrade.py 1.4.3 → 1.4.4 사용자 파일 보존·신규 3트랙 통과. Plugin 소스 62a34dc. RELEASE-1.4.4.md 참조. |
| 1.5.0 | **영향 없음** | automation-hooks 팩 1.0.0 → 1.1.0(훅 `build-guard.py`·`.claude/build-guard.json`·`scripts/build-owner.sh`·`rules/methodology/parallel-sessions.md` 추가, `settings.json` 병합분에 PreToolUse 1건 추가), designspec 팩 1.1.0 → 1.2.0(`scripts/designspec-pagenum.py` 추가, 규칙·스킬 문구), core 규칙 문서(`behavior.md`·`templates.md`) 문구 추가. 선택 문서 `docs/SSOT-SYNC-YYYY-MM-DD.md`(동기화 기록)는 집계 계약에 넣지 않는다. 팩 ID·`kit.json`·`status.json`·§3의 문서 구조·`check-docs.sh` 출력은 1.4.4 와 같다. | Studio 수정 없음. Plugin 단독 검증. | 2026-12-29: 전체 자동 테스트 108 통과(신규 17), verify-upgrade.py 1.4.4 → 1.5.0 사용자 파일 34개 보존·신규 3트랙 통과. Plugin 소스 9b30b95. RELEASE-1.5.0.md 참조. |
| 1.4.2 | **교차 검증 필요** | 제품 계약 제목·§1 표시명을 Planning Kit 으로 변경(Studio 호환성 검사가 계약 제목을 확인). 구조 선언 프로젝트의 `build-index.sh` 가 킷 양식 표만 다시 그림. `kit.json`·`status.json`·Markdown 구조·팩 ID·`check-docs.sh` 출력은 1.4.1 과 같다. | Releasekit Studio 는 0740bb9(eda80b5)부터 새·옛 계약 제목을 모두 받음 — Studio 수정 없음. 그 이전 Studio 의 `verify:plugin` 은 이 패키지를 거부한다. Studio Next 는 계약 문서를 읽지 않는다. | 2026-11-27: 전체 자동 테스트 통과(신규 1건), verify-upgrade.py 1.4.1 → 1.4.2 사용자 파일 34개 보존, verify-studio.mjs(Studio 0740bb9) 신규 3트랙·업그레이드 통과, Studio Next(211c128) 신규 3트랙 판독 경고 0. Plugin 소스 b64f440·ebba3a4. RELEASE-1.4.2.md 참조. |
| 1.4.1 | **교차 검증 필요** | `docs/DECISIONS.md` 를 decision-log 팩에서 core 로 이동(모든 트랙에 존재, 팩 ID·팩의 나머지 파일 유지). 선택 문서 `docs/PUBLISH-LOG.md`(게시 기록) 형식 추가 — §3.3. `check-docs.sh` DEC 끊긴 참조 문구에서 '(의사결정 로그 팩 필요)' 제거 — 줄 머리·요약·exit code 유지. | Releasekit Studio 수정 없음. Studio Next 는 게시 기록 판독·킷 새 프로젝트 인식을 추가(1dc809c, 2.0.0-alpha.3). 구 킷 프로젝트(DECISIONS·PUBLISH-LOG 없음)도 종전대로 읽는다. | 2026-11-27: 77 tests PASS. 1.4.0 패키지 → 현재 업그레이드 34개 보존·신규 3트랙(+6팩) ALL GREEN. Releasekit Studio be177ef `verify-studio.mjs` 통과. Studio Next alpha.3 신규 3트랙: 빠진 기본 문서 0·첫 요건·공유 '해당 없음'. RELEASE-1.4.1.md 참조. |
| 1.4.0 | **교차 검증 필요** | `kit.json` 에 선택 키 `layout` 추가(Studio 와 공유하는 구조 선언 v1) 및 관리 외 키 보존. 선언 시 도메인 우선 ID·도메인 폴더를 읽는다. `check-docs.sh` 출력: `✓ CHECKLIST.md` 줄 제거, FEAT 가드 오판 해소, 선언 시 도메인별 줄 추가 — 줄 머리 `✓/!/✗`·마지막 요약·exit code 계약은 유지. 신규 세팅에서 `CHECKLIST.md`·`SHARE.md` 제외(Studio `REQUIRED_PATHS` 아님). | Studio 수정 없음 — 구조 선언 판독은 Studio be177ef 까지 이미 구현. 신규 3트랙·1.3.1 업그레이드 픽스처를 실제 Studio 파서로 교차 검증, 도메인 우선 사본에서 Plugin 이 보존한 `layout` 을 Studio 가 `source: kit` 로 읽음. | 2026-11-25: 전체 자동 테스트 통과(신규 12건), verify-upgrade.py 사용자 파일 35개 보존, verify-studio.mjs 통과, 도메인 우선 사본 Studio 요건 76·화면 19 = 기준서 수치. Plugin 소스 be47800·dee0fcd, Studio be177ef. RELEASE-1.4.0.md 참조. |
| 1.3.1 | **영향 없음** | 기준서 내부 HTML/manifest/CLI만 변경. §3의 JSON·문서 구조·상태·팩 ID·검증 출력 유지. | Studio 수정 없음. Plugin 단독 검증. | 2026-11-02: 전체 62 tests PASS. 변경과 기준서 CLI 호환 주의사항은 RELEASE-1.3.1.md 참조. |
| 1.3.0 (미배포) | **교차 검증 필요** | 기존 외부 JSON·팩 ID·상태·검증 출력 유지. 기준서 HTML/manifest/개정 이력 파생본 및 매뉴얼 내부 자산 추가·개선. | 신규 3트랙/1.2.2 업그레이드 실제 Studio 파서 및 기준서 추가 후 집계 확인. Studio 수정 없음. | 2026-10-26: 58 unit tests, verify-upgrade.py 사용자 파일 35개 보존, verify-studio.mjs 및 doctor/check-docs 통과. RELEASE-1.3.0.md 참조. 공식 패키지 해시 승인·공개 배포는 미수행. |
| 1.1.0 | **교차 검증 필요** | 기존 JSON·ID·상태·check-docs 출력 유지. 팝업 규칙·선택 검사 목록·별도 검사 명령·빌드 기록 추가. 팩 재설치 안내/설정 보존. | Studio 실제 파서로 신규 3트랙 및 기존 업그레이드 교차 검증. 공식 패키지 해시 승인 등록은 배포 전 별도. | `tests/verify-upgrade.py`, `tests/verify-studio.mjs`, `tests/test_designspec_*.py`. 결과는 docs/RELEASE-1.1.0.md 참조. |
| 1.0.1 | **영향 없음** | §3의 JSON·Markdown·상태값·팩 ID·검증 출력은 1.0.0과 동일. `handoff-spec` 스킬의 누락된 버전 메타데이터를 복구하고, 설치기가 평가하지 않는 6개 팩의 `requires` 선언을 제거. | Studio 수정·교차 검증 불필요. Plugin 단독 검증. | 2026-08-29: `build-plugin --check` 112개 파일 조립 통과. 신규 standard 프로젝트에 core·선택 팩 6종 설치, `doctor` 6/6 및 `check-docs.sh` ALL GREEN. 기존 프로젝트 업그레이드 보존 검증과 1.0.1 최종 패키지 검증 완료. |
| 1.0.0 | **교차 검증 필요** | §3의 JSON·Markdown·상태값·팩 ID·검증 출력 의미는 0.8.3과 동일. 사용자-facing 제품명·기술 ID 구분을 정식화하고 제품 계약을 설치본 `docs/PRODUCT-CONTRACT.md`에 추가. | Releasekit Studio 0.0.1 호환성 게이트로 최종 설치 파일 교차 검증 **완료**. 외부 데이터 계약 변경이 없어 Studio 코드 수정 없이 호환 확인. | 2026-08-28: Plugin 자체 빌드·신규 설치·`doctor`·`check-docs.sh` 통과, 패키지 내 제품 계약 포함 확인. Studio 240 unit tests 및 실제 `.plugin` `verify:plugin` 통과. Plugin 릴리스 준비 `e539a58`; Studio 호환성 승인 `12b14b1`. |
| 0.8.3 | **Studio 수정 필요** | 신규 `REQ.md`·`INDEX.md`·`FEAT.md`·`TC.md`의 실제 행을 비우고 작성 예시를 fenced code block으로 이동. `check-docs.sh`의 FEAT 행·참조도 코드블록 제외. | Studio 파서가 예시를 실데이터로 세지 않도록 수정 필요. Plugin 0.8.3 신규 설치본과 Studio 교차 검증 **완료**. | 2026-08-28: 신규 설치본 `REQ=0`, `INDEX=0`, `FEAT=0`, `TC=0`; Studio는 첫 요구사항 정리를 제안하고 작업 지시서를 제안하지 않음; `doctor` 정상; `check-docs.sh` ALL GREEN; 예시 REQ만 근거로 둔 실제 FEAT는 끊긴 참조로 실패. Plugin 소스 `de37600`, `514535b`; 배포 `e97d42d`; Studio 호환성 게이트·0.8.3 대응 `b78cfc5`. |

후속 Studio 호환성 기록에 스크립트·Studio 커밋이 추가되면 이 행의 근거 칸에 연결한다. Plugin 측 판정은 이 문서가 계속 보관한다.

## 1.1 선택 검사 산출물
`docs/designspec-audit.json`은 프로젝트가 명시적으로 작성하는 팝업 대조 목록이며 Studio의 진척
집계 계약에 추가하지 않는다. `check-designspec.py`의 별도 출력은 기존 `check-docs.sh` 출력과 다르다.
일상 모드는 보완 사항을 보고하고 종료 0, `--release`는 미확인/불일치가 있으면 종료 1이다.
`<PDF>.build.json`은 입력·출력 해시의 빌드 근거다. 기존 승인 상태값을 대체하지 않는다.

## 1.2.0 선택팩 추가 영향

| Plugin 버전 | 영향 판정 | Studio 반영 및 검증 |
| --- | --- | --- |
| 1.2.0 | **Studio 수정 필요** | service-manual 타입·설정 진입점·스킬 표시·보존 범위 추가. 실제 패키지 설치 및 재설치 보존은 Studio 공식 호환성 검사로 확인. |
신규 팩 ID `service-manual`이 kit.json.packs에 추가될 수 있다. 기존 필드/타입/승인 상태/check-docs 출력은 유지한다. Studio 타입·설정의 설치 상태 및 코치 연결·스킬 표시를 보강했다. 설치·재설치·집계는 공식 호환성 검사로 확인한다. 매뉴얼은 별도 출력 디렉터리이고 기존 REQ/FEAT 집계에 추가하지 않는다. 공식 해시 승인 게이트를 통과하기 전 배포 승인으로 간주하지 않는다.

| Plugin 버전 | 영향 판정 | 검증 범위 |
| --- | --- | --- |
| 1.2.1 | 교차 검증 필요 | 매뉴얼 인덱스를 표지와 목차 사이로 이동. 기존 데이터 계약 유지. HTML 순서·Chrome 탐색·Studio 공식 패키지 검사. |

| 1.2.2 | 교차 검증 필요 | 팩 제거 변수 참조 오류 수정. 제거 시 사용자 문서·변경 설정 보존 및 구성 기록 정리. 기존 데이터 계약 유지. 신규 설치·1.0/1.2.1 업그레이드·재설치·제거와 Studio 호환성 검사. |
